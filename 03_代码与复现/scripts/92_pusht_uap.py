#!/usr/bin/env python
"""92 - UAP: Unified Action Portfolio with stall-adaptive pose weighting.

v3.14 (86/91) established, on the UNTOUCHED DEV pool 18000..18039:
  * the deployable ceiling is "can the policy push reward to 0.90 at all",
    not "can it dwell in the band" (17 reached090 -> 16 successes);
  * BCP's hard ARC switch (91) is MUTUALLY EXCLUSIVE with the demo/contact
    families.  Measured on 8 DEV seeds, different ARC switches solve
    DIFFERENT, COMPLEMENTARY seeds:
        no-ARC  -> 18000, 18006, 18007
        ARC.35  -> 18002, 18005, 18006, 18007
        ARC.60  -> 18000, 18004, 18006, 18007
        union   -> 6/8, but no single switch reaches more than 4/8.
  * on the ~0.72 plateau the block is within 42-58 px of the goal POSITION
    but mis-oriented by 100-118 deg; coverage has almost no position gradient
    there, so a purely coverage-greedy score is blind.

UAP therefore removes the switch and puts ALL THREE candidate families in
ONE portfolio at every re-plan, scored by ONE exact-branch objective whose
pose-error weight ADAPTS to measured stagnation:

  D  diverse demonstration chunks x 3 variants (verbatim / OCVC / goal)
  C  geometry-synthesised contact primitives (86)
  R  moment-arm rotation primitives (91), added only once stall >= 1

  score = 0.35*(peak-c_now) + 0.15*(end-c_now)
        + w_pose(stall)*(err0 - err_end)
        + 0.30*min(inband,5)/5
        - 0.80*collapse - 0.60*terminated
  w_pose(stall) = W_POSE0 + W_POSE1*min(stall,3)/3   (0.12 -> 0.72)

This is a genuine mechanism change, not a threshold search: v3.13 CAP
portfolio ranked chunks of ONE family; UAP ranks HETEROGENEOUS control
families under a single counterfactual objective and lets the exact branch
arbitrate between "keep pushing for coverage" and "rotate out of the pose
plateau" on the SAME episode.

Deployability is identical to 86/91: the policy reads ONLY 96x96 RGB,
agent_pos (2D) and the scalar reward.  The live privileged state is used
ONLY in the --teacher upper-bound arm, which is excluded from every
deployable comparison.  The second simulator is a MODEL for planning.

Falsifiable via single-variable ablations:
  --no-rot    drop R family          --no-cp      drop C family
  --no-adapt  freeze w_pose at W0    --rotgain   enable falsified angle term
  --no-mp      drop monotonicity guard
  --no-park   drop band parking      --no-polish  drop CEM refinement
  --no-dds    drop diverse sampling
"""

import os
import sys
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

# WHY A RELATIVE ANGLE SIGNAL IS NEEDED -------------------------------------
# 71's pose_err uses 1.2*abs(wrap(GOAL_TH - theta))/pi.  The vision SE(2)
# calibration of 75 leaves a ~175 deg ambiguity on several initial poses, so
# that term SATURATES and has the WRONG SIGN of gradient on the ~0.72
# plateau: rotating the block barely changes it.  Measured in v315_probe_uap,
# rotation candidates were present at 7-9 re-plans per failed episode yet
# were picked only 1-4 times.  The exact SFC-corrected branch instead gives
# us abs(wrap(theta_end - theta_start)): a RELATIVE angle change, in which the
# constant pi ambiguity CANCELS.  Rewarding predicted rotation on stagnation
# is a deployable, falsifiable way to break the orientation plateau.
#
# RESULT: on the 8-seed probe this term HURT (UAP 5/8 -> UAP+rotgain 3/8,
# mmr 0.8574 -> 0.8113).  It is therefore OFF BY DEFAULT and retained ONLY
# as the UAP_ROTGAIN ablation arm in the frozen v3.15 DEV spec, so the
# negative result is confirmed on all 40 DEV seeds rather than hidden.


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


plus = load("uap_plus91", "91_pusht_bcp_plus.py")
bcp = plus.bcp
# SFC_ON was already set for every nested module by 91 at import time.
state_of = plus.state_of
pose_err = plus.pose_err
vision_state = plus.vision_state
park_action = plus.park_action
contact_primitives = plus.contact_primitives
rotation_primitives = plus.rotation_primitives
demo_candidates_plus = plus.demo_candidates_plus
build = plus.build


def score_uap(s, st, seq, c_now, err0, w_pose, w_rot=0.0):
    """ONE objective for all three families.  Reward units (unit=True)."""
    arr, term = bcp.rollout(s, st, seq, unit=True)
    if len(arr) == 0:
        return -1e9, {}
    st_end = state_of(s)
    err_drop = float(err0 - pose_err(st_end))
    dth = abs(float(bcp.wrap(float(st_end[4]) - float(st[4]))))
    rot_gain = min(dth / (np.pi / 2.0), 1.0)
    peak, end, mn = float(arr.max()), float(arr[-1]), float(arr.min())
    inband = int(((arr >= COV_TH) & (arr < 1.0)).sum())
    sc = (0.35 * (peak - c_now) + 0.15 * (end - c_now)
          + float(w_pose) * err_drop
          + float(w_rot) * rot_gain
          + 0.30 * min(inband, HOLD_STEPS) / float(HOLD_STEPS)
          - 0.80 * max(0.0, c_now - mn - 0.10)
          - (0.60 if term else 0.0))
    inf = dict(pred_gain=round(peak - c_now, 4),
               pred_peak=round(peak, 4), pred_inband=inband,
               pred_min=round(mn, 4), terminated=bool(term),
               pose_drop=round(err_drop, 4),
               pred_dth_deg=round(float(np.degrees(dth)), 2),
               w_pose=round(float(w_pose), 4),
               w_rot=round(float(w_rot), 4))
    return float(sc), inf


def polish_uap(s, st, seq, c_now, err0, w_pose, w_rot, rng,
               n=10, iters=1, sigma=24.0, nseg=8):
    Lc = len(seq)
    seg = max(1, Lc // nseg)
    base = np.asarray(seq, np.float64)
    mu = np.zeros(2 * nseg, np.float64)
    sg = float(sigma)

    def roll(delta):
        off = np.zeros((Lc, 2), np.float64)
        for i in range(Lc):
            j = min(i // seg, nseg - 1)
            off[i] = delta[2 * j:2 * j + 2]
        mod = np.clip(base + off, 0.0, 512.0)
        sc, inf = score_uap(s, st, mod, c_now, err0, w_pose, w_rot)
        return sc, inf, mod

    best = roll(mu)
    for _ in range(int(iters)):
        cand = [mu + rng.normal(0, sg, size=2 * nseg) for _ in range(int(n))]
        scored = [roll(d) for d in cand]
        order = sorted(range(len(cand)), key=lambda i: -scored[i][0])
        if scored[order[0]][0] > best[0]:
            best = scored[order[0]]
        mu = np.mean(np.asarray([cand[i] for i in order[:4]]), axis=0)
        sg *= 0.6
    return best[2], float(best[0]), best[1]


def run(env, sim, B, DEMO_C, seed, dds=True, polish=True, div=True,
        cp=True, rot=True, adapt=True, rotgain=False, mp=True, park=True,
        knn=KNN, m_diverse=M_DIVERSE, horizon=L, exec_steps=EXEC,
        rot_stall=1, polish_n=10, polish_iters=1, polish_sigma=24.0,
        teacher=False, verbose=False):
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    queue = []
    hold = max_hold = 0
    max_r = r = 0.0
    r_obs = None
    official = success = False
    t_best, best_seen = 0, -1.0
    n_plan = n_abort = n_park = n_escape = n_polish_win = 0
    n_rot_cands = n_cp_cands = n_demo_cands = 0
    n_family = dict(verbatim=0, ocvc=0, goal=0, trans=0, rot=0)
    stall = 0
    flip, prev = 0, None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_rs = []
    best_since = None
    recent = []
    w_trace = []
    wr_trace = []

    def flush():
        nonlocal cur_pred, cur_start, cur_rs
        if cur_pred is not None and cur_start is not None and cur_rs:
            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
        cur_pred, cur_start, cur_rs = None, None, []

    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        if teacher:
            st = state_of(u)
            theta_now, flip = float(st[4]), 0
        else:
            st, theta_now, flip, _, pc_now, agent_now = vision_state(
                s, im, agent, r_obs=r_obs, flip=flip, prev=prev, use_vel=True)
            prev = dict(pc=pc_now.copy(), agent=agent_now.copy(),
                        theta=float(theta_now), flip=int(flip))

        if park and r >= COV_TH and hold < HOLD_STEPS:
            flush()
            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
        elif not queue:
            flush()
            c_now = float(r)
            w_pose = (W_POSE0 + W_POSE1 * min(stall, 3) / 3.0
                      if adapt else W_POSE0)
            w_rot = (W_ROT0 + W_ROT1 * min(stall, 3) / 3.0
                     if (rotgain and adapt) else W_ROT0)
            w_trace.append(round(float(w_pose), 4))
            wr_trace.append(round(float(w_rot), 4))
            cands = []
            dc = demo_candidates_plus(B, DEMO_C, obs, st, knn,
                                      m_diverse if dds else 0,
                                      horizon, rng, dds=dds)
            cands += dc
            n_demo_cands += 1
            if cp:
                gc = [(tg, sq, None)
                      for tg, sq in contact_primitives(st, horizon)]
                cands += gc
                n_cp_cands += 1
            if rot and stall >= int(rot_stall):
                rc = list(rotation_primitives(st, horizon))
                cands += rc
                n_rot_cands += 1
            if not cands:
                cands = demo_candidates_plus(B, DEMO_C, obs, st, knn, 0,
                                             horizon, rng, dds=False)
            err0 = pose_err(st)
            scored = []
            for tag, seq, j in cands:
                sc, inf = score_uap(s, st, seq, c_now, err0,
                                    w_pose, w_rot)
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf))
            scored.sort(key=lambda x: -x[0])
            sc, tag, seq, j, inf = scored[0]
            if polish:
                pmod, psc, pinf = polish_uap(
                    s, st, seq, c_now, err0, w_pose, w_rot, rng,
                    n=polish_n, iters=polish_iters, sigma=polish_sigma)
                if psc > sc + 1e-6:
                    seq, sc, inf = pmod, psc, pinf
                    n_polish_win += 1
            queue = [np.asarray(a, np.float64) for a in seq[:exec_steps]]
            cur_pred, cur_start, cur_rs = inf.get("pred_gain"), c_now, []
            best_since = c_now
            picks.append(tag)
            n_family[tag] = n_family.get(tag, 0) + 1
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1
            if verbose and t % 48 == 0:
                print("    t=%3d r=%.3f stall=%d w=%.2f tag=%s sc=%.3f "
                      "cands=%d" % (t, r, stall, w_pose, tag, sc, len(cands)),
                      flush=True)

        a = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
            np.clip(a, 0, 512).astype(np.float32))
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
                n_rot_replans=n_rot_cands, n_cp_replans=n_cp_cands,
                n_demo_replans=n_demo_cands,
                family_picks=n_family,
                w_pose_mean=round(float(np.mean(w_trace)), 4) if w_trace else None,
                w_pose_max=round(float(np.max(w_trace)), 4) if w_trace else None,
                w_rot_mean=round(float(np.mean(wr_trace)), 4) if wr_trace else None,
                w_rot_max=round(float(np.max(wr_trace)), 4) if wr_trace else None,
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    for f in ("dds", "polish", "div", "cp", "rot", "adapt", "mp", "park"):
        ap.add_argument("--no-" + f, action="store_true")
    ap.add_argument("--rotgain", action="store_true",
                    help="enable the DEV-falsified relative-angle term")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--m-diverse", type=int, default=M_DIVERSE)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--rot-stall", type=int, default=1)
    ap.add_argument("--label", default="UAP")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    t0 = time.time()
    B, DEMO_C = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, B, DEMO_C, sd,
                  dds=not args.no_dds, polish=not args.no_polish,
                  div=not args.no_div, cp=not args.no_cp,
                  rot=not args.no_rot, adapt=not args.no_adapt,
                  rotgain=args.rotgain,
                  mp=not args.no_mp, park=not args.no_park,
                  knn=args.knn, m_diverse=args.m_diverse,
                  horizon=args.horizon, exec_steps=args.exec,
                  rot_stall=args.rot_stall, teacher=args.teacher,
                  verbose=args.verbose)
        rows.append(row)
        print("[%s] seed=%d %s maxr=%.3f steps=%d plans=%d %.1fs"
              % (args.label, sd, "OK " if row["success"] else "-- ",
                 row["max_coverage"], row["steps"], row["n_plans"],
                 time.time() - t1), flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.15", script="scripts/92_pusht_uap.py",
               label=args.label, kind="DEV-only VISION-STATE policy",
               deployable=not args.teacher,
               config=dict(dds=not args.no_dds, polish=not args.no_polish,
                           div=not args.no_div, cp=not args.no_cp,
                           rot=not args.no_rot, adapt=not args.no_adapt,
                           rotgain=args.rotgain,
                           mp=not args.no_mp, park=not args.no_park,
                           knn=args.knn, m_diverse=args.m_diverse,
                           horizon=args.horizon, exec=args.exec,
                           rot_stall=args.rot_stall, teacher=args.teacher,
                           w_pose0=W_POSE0, w_pose1=W_POSE1,
                           w_rot0=W_ROT0, w_rot1=W_ROT1),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v315_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("=== %s %d/%d reached090=%d mmr=%s elapsed=%.1fs -> %s ==="
          % (args.label, ns, len(rows), n090, out["mean_max_reward"],
             out["elapsed_s"], path), flush=True)


if __name__ == "__main__":
    main()
