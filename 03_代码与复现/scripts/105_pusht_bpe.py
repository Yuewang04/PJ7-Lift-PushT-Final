#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.19 BPE: Bandit Portfolio of Experts for deployable PushT planning.

Why this mechanism exists (evidence, all READ-ONLY / zero new episodes)
-----------------------------------------------------------------------
On the frozen 40-seed v3.15 DEV pool:
  best SINGLE deployable config ........ 25/40  (62.5%)
  union of 5 deployable UAP configs .... 34/40  (85.0%)
  union of ALL conditions .............. 38/40  (95.0%)
  privileged UAP_TEACHER ............... 30/40  (75.0%)
The deployable union EXCEEDS the privileged-teacher single config.  So the
dominant deficit is NOT state estimation: it is that one fixed planner
configuration cannot cover all initial states.

v3.17 RHE mixed only the SCORING WEIGHTS (a convex combination).  It cannot
express "this replan must not use contact primitives at all", which is exactly
where UAP_NO_CP / UAP_NO_ROT get their complementary seeds.  That mismatch
is the reason RHE_FULL stayed at 10/16 on the probe pool.

BPE instead keeps M complete, FROZEN sub-planners alive:
  * each expert has its own 9-D scoring coefficient vector W_m
  * each expert has its own CANDIDATE-POOL MASK (allow_demo/cp/rot)
All experts share ONE exact SFC branch rollout per candidate, so M experts
cost only M dot products -- no extra simulator steps.
At every replan each expert picks its own top-1 action chunk.  An Exp3
bandit samples ONE expert and executes its chunk.  After the chunk the TRUE
scalar-reward gain is observed and the sampled expert's weight is updated
with the standard importance-weighted estimator  gamma * r / (M * p_m).
No episode outcome is ever consulted; no privileged state is used.

Single-variable ablations
-------------------------
  --no-bandit   fixed uniform weights, same sampling stream
  --no-mask     all experts see the full candidate pool (isolates the mask)
  --single NAME only one expert
  --greedy      argmax instead of Exp3 sampling
  --no-cliff    zero the terminal-cliff coefficient
  --full-horizon restore 32-step branch scoring
"""
import os
import json
import time
import argparse
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(18000, 18040))
L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6
STAGNATION, MP_DROP = 55, 0.15
W_POSE0, W_POSE1 = 0.12, 0.60
W_ROT0, W_ROT1 = 0.00, 0.45
W_ANG0, W_ANG1 = 0.00, 0.55

EXP3_GAMMA = 0.25
EXP3_WMIN = 0.02
REWARD_LO, REWARD_SPAN = -0.20, 0.60

# --- Frozen expert portfolio, declared BEFORE any evaluation --------------
# W[2] / W[3] / W[4] are 0 placeholders: they are replaced at each replan
# by the shared stall-adaptive coefficients (pose / rotgain / angle), which
# v3.15 proved to be the load-bearing term (UAP_NO_ADAPT 15/40 vs 25/40).
EXPERT_SPECS = [
    dict(name="FULL", W=[.35, .15, 0, 0, 0, .30, .80, .60, .25],
         allow_cp=True, allow_rot=True, rot=False, ang=False,
         pose_mult=1.0),
    dict(name="NO_ROT", W=[.35, .15, 0, 0, 0, .30, .80, .60, .25],
         allow_cp=True, allow_rot=False, rot=False, ang=False,
         pose_mult=1.0),
    dict(name="NO_CP", W=[.35, .15, 0, 0, 0, .30, .80, .60, .25],
         allow_cp=False, allow_rot=True, rot=False, ang=False,
         pose_mult=1.0),
    dict(name="ROTG", W=[.35, .15, 0, 0, 0, .30, .80, .60, .25],
         allow_cp=True, allow_rot=True, rot=True, ang=False,
         pose_mult=1.0),
    dict(name="ANG", W=[.35, .15, 0, 0, 0, .30, .80, .60, .25],
         allow_cp=True, allow_rot=True, rot=False, ang=True,
         pose_mult=0.8),
    dict(name="BAND", W=[.25, .20, 0, 0, 0, .60, .90, .70, .55],
         allow_cp=True, allow_rot=True, rot=False, ang=False,
         pose_mult=0.8),
]
EXPERT_NAMES = [x["name"] for x in EXPERT_SPECS]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


rhe = load("bpe_rhe101", "101_pusht_rhe.py")
ace = rhe.ace
uap = rhe.uap
bcp = rhe.bcp
b75 = rhe.b75
state_of = rhe.state_of
pose_err = rhe.pose_err
park_action = rhe.park_action
contact_primitives = rhe.contact_primitives
rotation_primitives = rhe.rotation_primitives
demo_candidates_plus = rhe.demo_candidates_plus
single_frame_flip = rhe.single_frame_flip
estimate = rhe.estimate
build = rhe.build
wrap = rhe.wrap
BIAS = rhe.BIAS
phi_of = rhe.phi_of
polish_rhe = rhe.polish_rhe


def expert_W(spec, g, cliff=True):
    W = np.asarray(spec["W"], np.float64).copy()
    W[2] = (W_POSE0 + W_POSE1 * g) * float(spec["pose_mult"])
    W[3] = (W_ROT0 + W_ROT1 * g) if spec["rot"] else W_ROT0
    W[4] = (W_ANG0 + W_ANG1 * g) if spec["ang"] else W_ANG0
    if not cliff:
        W[8] = 0.0
    return W


def run(env, sim, B_demo, DEMO_C, seed,
        dds=True, polish=True, div=True, mp=True, park=True,
        adapt=True, bandit=True, mask=True, greedy=False, cliff=True,
        full_horizon=False, single=None, diagnose=False, teacher=False,
        gamma=EXP3_GAMMA, knn=KNN, m_diverse=M_DIVERSE, horizon=L,
        exec_steps=EXEC, rot_stall=1, polish_n=10, polish_iters=1,
        polish_sigma=24.0, verbose=False):
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)

    idxs = ([EXPERT_NAMES.index(single)] if single is not None
            else list(range(len(EXPERT_SPECS))))
    specs = [EXPERT_SPECS[i] for i in idxs]
    names = [x["name"] for x in specs]
    M = len(specs)
    a = np.ones(M, np.float64) / M
    bandit_on = bool(bandit) and M > 1 and not teacher

    queue = []
    hold = max_hold = 0
    max_r = r = 0.0
    r_obs = None
    official = success = False
    t_best, best_seen = 0, -1.0
    n_plan = n_abort = n_park = n_escape = n_polish_win = 0
    stall = 0
    flip = 0
    n_diag = n_diag_ok = 0
    ang_err_sum = 0.0
    prev = None
    curve, picks, pairs = [], [], []
    cur_start, cur_rs = None, []
    cur_expert = cur_prob = None
    cur_pred = None
    best_since = None
    recent = []
    n_bandit = 0
    expert_picks = {n: 0 for n in names}
    weight_trace = []

    def flush():
        nonlocal cur_start, cur_rs, cur_expert, cur_prob, cur_pred, a, n_bandit
        if cur_start is not None and cur_rs and cur_expert is not None:
            g = float(np.max(cur_rs) - cur_start)
            if cur_pred is not None:
                pairs.append((float(cur_pred), round(g, 4)))
            if bandit_on:
                rew = float(np.clip((g - REWARD_LO) / REWARD_SPAN, 0.0, 1.0))
                m = int(cur_expert)
                pm = max(float(cur_prob), 1e-9)
                a[m] *= float(np.exp(float(gamma) * rew / (M * pm)))
                a = np.maximum(a, EXP3_WMIN)
                a = a / a.sum()
                weight_trace.append([round(float(x), 4) for x in a])
                n_bandit += 1
        cur_start, cur_rs = None, []
        cur_expert = cur_prob = cur_pred = None

    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        if teacher:
            st = state_of(u)
        else:
            vp = b75.visual_pose(im)
            cv = (np.array([vp[0], vp[1]], np.float64)
                  if vp is not None else np.array([256.0, 256.0]))
            pp = float(vp[2]) if vp is not None else 0.0
            c0 = float(wrap(pp + BIAS))
            cd = [c0, float(wrap(c0 + np.pi))]
            use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)
            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)
            flip = int(use_flip)
            prev = dict(pc=pc.copy(), agent=agent.copy(),
                        theta=float(st[4]), flip=int(flip))
        if diagnose:
            th_true = float(state_of(u)[4])
            n_diag += 1
            e = abs(float(wrap(th_true - st[4])))
            ang_err_sum += e
            if e < np.pi / 2:
                n_diag_ok += 1

        if park and r >= COV_TH and hold < HOLD_STEPS:
            flush()
            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
        elif not queue:
            flush()
            c_now = float(r)
            g = min(stall, 3) / 3.0 if adapt else 0.0
            Ws = [expert_W(x, g, cliff=cliff) for x in specs]
            cands = []
            dc = demo_candidates_plus(B_demo, DEMO_C, obs, st, knn,
                                      m_diverse if dds else 0,
                                      horizon, rng, dds=dds)
            cands += [(tag, seq, j, "demo") for tag, seq, j in dc]
            cands += [(tag, seq, None, "cp")
                      for tag, seq in contact_primitives(st, horizon)]
            if stall >= int(rot_stall):
                cands += [(tag, seq, j, "rot")
                          for tag, seq, j in rotation_primitives(st, horizon)]
            if not cands:
                cands = [(tag, seq, j, "demo") for tag, seq, j in
                         demo_candidates_plus(B_demo, DEMO_C, obs, st,
                                             knn, 0, horizon, rng,
                                             dds=False)]
            err0 = pose_err(st)
            # ONE branch rollout per candidate; every expert reuses it.
            feas = []
            for tag, seq, j, fam in cands:
                phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps,
                                  full_horizon)
                if phi is None:
                    continue
                feas.append(dict(tag=tag, seq=seq, j=j, fam=fam,
                                 phi=phi, inf=inf))
            if not feas:
                feas = [dict(tag="park", seq=[st[:2]] * exec_steps,
                             j=None, fam="demo",
                             phi=np.zeros(9, np.float64), inf={})]
            per_expert = []
            for mi, (spec, W) in enumerate(zip(specs, Ws)):
                allow = (lambda fam: (fam == "demo"
                                      or (fam == "cp" and
                                          (spec["allow_cp"] or not mask))
                                      or (fam == "rot" and
                                          (spec["allow_rot"] or not mask))))
                pool = [c for c in feas if allow(c["fam"])]
                if not pool:
                    pool = [c for c in feas if c["fam"] == "demo"]
                best = None
                for c in pool:
                    sc = float(np.dot(W, c["phi"]))
                    if div and c["j"] is not None and c["j"] in recent:
                        sc -= 0.06
                    if best is None or sc > best[0]:
                        best = (sc, c)
                per_expert.append(best)

            if bandit_on and not greedy:
                p = (1.0 - float(gamma)) * a + float(gamma) / M
                p = p / p.sum()
                mi = int(rng.choice(M, p=p))
                pm = float(p[mi])
            elif greedy:
                mi = int(np.argmax(a))
                pm = float(a[mi])
            else:
                mi = int(rng.integers(M))
                pm = 1.0 / M
            sc, cand = per_expert[mi]
            seq = cand["seq"]
            W = Ws[mi]
            if polish and cand["inf"]:
                pmod, psc, pinf, _pphi = polish_rhe(
                    s, st, seq, c_now, err0, W, rng, exec_steps,
                    full_horizon=full_horizon, n=polish_n,
                    iters=polish_iters, sigma=polish_sigma)
                if psc > sc + 1e-6:
                    seq, sc, cand = pmod, psc, dict(cand, inf=pinf)
                    n_polish_win += 1
            queue = [np.asarray(x, np.float64) for x in seq[:exec_steps]]
            cur_start, cur_rs = c_now, []
            cur_expert, cur_prob = mi, pm
            cur_pred = cand["inf"].get("pred_gain")
            best_since = c_now
            picks.append(cand["tag"])
            expert_picks[names[mi]] += 1
            if cand["j"] is not None:
                recent = (recent + [int(cand["j"])])[-3:]
            n_plan += 1

        act = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
            np.clip(act, 0, 512).astype(np.float32))
        r_obs = float(r)
        curve.append(round(r_obs, 4))
        if cur_rs is not None:
            cur_rs.append(r_obs)
        max_r = max(max_r, r_obs)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r_obs >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best, stall = max_r, t, 0
        best_since = r_obs if best_since is None else max(best_since, r_obs)

        if mp and queue and best_since is not None \
                and r_obs < best_since - MP_DROP:
            flush()
            queue = []
            best_since = None
            n_abort += 1
        if r_obs < COV_TH and (t - t_best) >= STAGNATION and not queue:
            flush()
            stall += 1
            t_best, n_escape = t, n_escape + 1
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    flush()

    if len(pairs) >= 2:
        pa = np.asarray([x[0] for x in pairs])
        qa = np.asarray([x[1] for x in pairs])
        corr = (float(np.corrcoef(pa, qa)[0, 1])
                if pa.std() > 1e-9 and qa.std() > 1e-9 else None)
    else:
        corr = None
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_r, 4),
                final_coverage=round(float(r), 4),
                max_hold=int(max_hold), official_success=bool(official),
                reached_090=bool(max_r >= COV_TH),
                n_plans=n_plan, n_aborts=n_abort, n_parks=n_park,
                n_escapes=n_escape, n_polish_wins=n_polish_win,
                n_bandit_updates=n_bandit,
                expert_names=list(names),
                expert_picks=expert_picks,
                final_expert_weights=[round(float(x), 4) for x in a],
                expert_weight_trace=weight_trace[:40],
                family_picks={tg: picks.count(tg)
                              for tg in sorted(set(picks))},
                final_flip=int(flip),
                diagnosis=dict(enabled=bool(diagnose), n_frames=n_diag,
                               pi_branch_accuracy=round(
                                   n_diag_ok / max(1, n_diag), 4),
                               mean_angle_error_rad=round(
                                   ang_err_sum / max(1, n_diag), 4),
                               note="live true angle AFTER the fact, "
                                    "diagnostics ONLY; never used in control"),
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    for f in ("dds", "polish", "div", "mp", "park", "adapt", "bandit",
              "mask", "cliff"):
        ap.add_argument("--no-" + f, action="store_true")
    ap.add_argument("--greedy", action="store_true")
    ap.add_argument("--full-horizon", action="store_true")
    ap.add_argument("--single", default=None, choices=EXPERT_NAMES)
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--gamma", type=float, default=EXP3_GAMMA)
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--m-diverse", type=int, default=M_DIVERSE)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--rot-stall", type=int, default=1)
    ap.add_argument("--label", default="BPE")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t0 = time.time()
    B_demo, DEMO_C = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, B_demo, DEMO_C, sd,
                  dds=not args.no_dds, polish=not args.no_polish,
                  div=not args.no_div, mp=not args.no_mp,
                  park=not args.no_park, adapt=not args.no_adapt,
                  bandit=not args.no_bandit, mask=not args.no_mask,
                  greedy=args.greedy, cliff=not args.no_cliff,
                  full_horizon=args.full_horizon, single=args.single,
                  diagnose=args.diagnose, teacher=args.teacher,
                  gamma=args.gamma, knn=args.knn,
                  m_diverse=args.m_diverse, horizon=args.horizon,
                  exec_steps=args.exec, rot_stall=args.rot_stall,
                  verbose=args.verbose)
        rows.append(row)
        print("[%s] seed=%d %s maxr=%.3f %.1fs"
              % (args.label, sd, "OK " if row["success"] else "-- ",
                 row["max_coverage"], time.time() - t1), flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    acc = [x["diagnosis"]["pi_branch_accuracy"] for x in rows
           if x["diagnosis"]["enabled"]]
    picks = {}
    for x in rows:
        for k, v in x["expert_picks"].items():
            picks[k] = picks.get(k, 0) + v
    out = dict(version="v3.19", script="scripts/105_pusht_bpe.py",
               label=args.label,
               kind=("DEV-only PRIVILEGED TEACHER (upper bound only)"
                     if args.teacher else "DEV-only VISION-STATE policy"),
               deployable=not args.teacher,
               config=dict(dds=not args.no_dds, polish=not args.no_polish,
                           div=not args.no_div, mp=not args.no_mp,
                           park=not args.no_park, adapt=not args.no_adapt,
                           bandit=not args.no_bandit, mask=not args.no_mask,
                           greedy=args.greedy, cliff=not args.no_cliff,
                           full_horizon=args.full_horizon,
                           single=args.single, diagnose=args.diagnose,
                           teacher=args.teacher, gamma=args.gamma,
                           knn=args.knn, m_diverse=args.m_diverse,
                           horizon=args.horizon, exec=args.exec,
                           rot_stall=args.rot_stall),
               expert_names=([args.single] if args.single else EXPERT_NAMES),
               expert_specs=EXPERT_SPECS,
               honesty=dict(
                   no_outcome_peeking=True,
                   bandit_feedback="realised scalar-reward gain of the "
                                   "executed chunk ONLY (Exp3 importance "
                                   "weighting); other experts get no update",
                   one_shared_branch_rollout_per_candidate=True,
                   teacher_not_deployable=True,
                   historical_results_not_modified=True),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               mean_pi_branch_accuracy=round(float(np.mean(acc)), 4)
               if acc else None,
               aggregate_expert_picks=picks,
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v319_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("=== %s %d/%d reached090=%d mmr=%s elapsed=%.1fs -> %s ==="
          % (args.label, ns, len(rows), n090, out["mean_max_reward"],
             out["elapsed_s"], path), flush=True)


if __name__ == "__main__":
    main()
