#!/usr/bin/env python
"""97 - ACE: Ambiguity-Clearing Exact-branch SE(2) control (v3.16).

WHY THIS IS A NEW MECHANISM, NOT A TUNING PASS
----------------------------------------------
Frozen v3.15 DEV (40 seeds, evaluator 93) says, unambiguously:
    UAP_FULL       24/40  mmr 0.8346
    UAP_NO_ADAPT   15/40  mmr 0.7790   <- stall-adaptive POSE weight is the
                                          single most load-bearing component
    UAP_NO_ROT     21/40               <- rotation family is load-bearing
    UAP_NO_CP      25/40               <- geometry family HURTS (negative)
    UAP_ROTGAIN    25/40  mmr 0.8460  <- relative-angle term HELPS on 40
                                          seeds, although the 8-seed probe
                                          said it hurt (small-n lesson kept)
Every load-bearing component is about ORIENTATION.  The ~0.72 plateau is a
pose plateau: 42-58 px position error but 100-118 deg angle error.

74's vision_state already does SINGLE-FRAME scalar-reward pi disambiguation:
it picks whichever of {theta, theta+pi} makes the analytic coverage match
0.95*reward best, and only switches when that channel is informative.  A
read-only diagnostic found ~175 deg errors on several initial poses, i.e. the
single-frame test picks the wrong branch and then sticks to it.

ACE replaces the single-frame test with TWO coupled, falsifiable mechanisms:

  TD  TEMPORAL DISAMBIGUATION.  Both orientation hypotheses are kept alive.
      After each executed open-loop chunk, the SFC-exact branch replays THAT
      SAME action chunk from BOTH hypothesized states and compares the two
      predicted reward curves with the actually observed reward curve.  A
      decaying log-likelihood accumulates over the whole trajectory.  A
      single uninformative frame can no longer lock in a wrong pi branch.
      This uses the exact branch as a TEMPORAL SENSOR, not just a planner.
      Falsifiable: --no-td reverts to 74's single-frame test; the true
      orientation is read ONLY for an offline diagnostic (--diagnose) and
      NEVER enters action computation.

  AA  ANALYTIC ANGLE ALIGNMENT.  With a (now more reliable) orientation,
      score every candidate by the PREDICTED DROP IN |wrap(pi/4 - theta)|
      measured at the exact-branch rollout endpoint, with a stall-adaptive
      weight.  This differs from UAP_ROTGAIN's "reward any large rotation":
      AA rewards rotation TOWARD THE GOAL orientation, and can be negative.
      Falsifiable: --no-aa.

Deployability is unchanged from 86/91/92: the policy reads ONLY 96x96 RGB,
agent_pos (2D) and the scalar reward.  The second simulator is a MODEL.  The
live privileged state is used ONLY in --teacher (upper bound) and, when
--diagnose is given, for an AFTER-THE-FACT accuracy log that is never fed
back into control.

All other UAP components (three-family portfolio, monotonicity guard, park,
CEM polish, diverse demo sampling) are inherited unchanged so that TD/AA are
genuine single-variable additions.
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
W_ANG0, W_ANG1 = 0.00, 0.55
GOAL_TH = np.pi / 4.0
TD_DECAY = 0.72
TD_SCALE = 0.030


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


uap = load("ace_uap92", "92_pusht_uap.py")
plus, bcp = uap.plus, uap.bcp
b74 = bcp.b74
b75 = b74.b75
state_of = uap.state_of
pose_err = uap.pose_err
park_action = uap.park_action
contact_primitives = uap.contact_primitives
rotation_primitives = uap.rotation_primitives
demo_candidates_plus = uap.demo_candidates_plus
build = uap.build
wrap = bcp.wrap
BIAS, COG_D, rot = b74.BIAS, b74.COG_D, b74.rot
SUCCESS_COVERAGE = b74.SUCCESS_COVERAGE


def angle_err(th):
    return abs(float(wrap(GOAL_TH - float(th))))


def estimate(im, agent, flip, prev=None, use_vel=True):
    """Vision state with an EXPLICIT, caller-controlled pi branch.

    Same frozen calibration as 74; no live simulator state is read.
    """
    vp = b75.visual_pose(np.asarray(im, np.uint8))
    if vp is None:
        c_vis, p = np.array([256.0, 256.0]), 0.0
    else:
        c_vis, p = np.array([vp[0], vp[1]], np.float64), float(vp[2])
    c0 = float(wrap(p + BIAS))
    cands = [c0, float(wrap(c0 + np.pi))]
    th = cands[int(flip)]
    pc = c_vis + rot(th) @ COG_D
    st = np.array([float(agent[0]), float(agent[1]),
                   float(pc[0]), float(pc[1]), th,
                   0, 0, 0, 0, 0], np.float64)
    if use_vel and prev is not None and int(prev["flip"]) == int(flip):
        dt = 0.1
        st[5:7] = np.clip((np.asarray(agent) - prev["agent"]) / dt,
                          -1500.0, 1500.0)
        st[7:9] = np.clip((pc - prev["pc"]) / dt, -800.0, 800.0)
        st[9] = float(np.clip(wrap(th - prev["theta"]) / dt, -15.0, 15.0))
    return st, c_vis, cands, pc


def alt_state(st, c_vis, cands, flip):
    """The OTHER pi hypothesis, holding the estimated velocities fixed."""
    a = st.copy()
    a[4] = cands[1 - int(flip)]
    pc = c_vis + rot(a[4]) @ COG_D
    a[2:4] = pc
    return a


def single_frame_flip(s, c_vis, cands, agent, r_obs, flip):
    """74's original disambiguation (the --no-td control)."""
    if r_obs is None:
        return int(flip)
    target = float(r_obs) * SUCCESS_COVERAGE
    errs = []
    for th in cands:
        pc = c_vis + rot(th) @ COG_D
        q = np.array([float(agent[0]), float(agent[1]),
                      float(pc[0]), float(pc[1]), th,
                      0, 0, 0, 0, 0], np.float64)
        bcp.set_state(s, q)
        errs.append(abs(float(s._get_coverage()) - target))
    if abs(errs[0] - errs[1]) <= 1e-4:
        return int(flip)
    return 0 if errs[0] < errs[1] else 1


def score_ace(s, st, seq, c_now, err0, w_pose, w_rot, w_ang):
    """UAP objective + the two new orientation terms."""
    arr, term = bcp.rollout(s, st, seq, unit=True)
    if len(arr) == 0:
        return -1e9, {}
    st_end = state_of(s)
    err_drop = float(err0 - pose_err(st_end))
    dth = abs(float(wrap(float(st_end[4]) - float(st[4]))))
    rot_gain = min(dth / (np.pi / 2.0), 1.0)
    ang_drop = (angle_err(st[4]) - angle_err(st_end[4])) / np.pi
    peak, end, mn = float(arr.max()), float(arr[-1]), float(arr.min())
    inband = int(((arr >= COV_TH) & (arr < 1.0)).sum())
    sc = (0.35 * (peak - c_now) + 0.15 * (end - c_now)
          + float(w_pose) * err_drop
          + float(w_rot) * rot_gain
          + float(w_ang) * ang_drop
          + 0.30 * min(inband, HOLD_STEPS) / float(HOLD_STEPS)
          - 0.80 * max(0.0, c_now - mn - 0.10)
          - (0.60 if term else 0.0))
    inf = dict(pred_gain=round(peak - c_now, 4),
               pred_peak=round(peak, 4), pred_inband=inband,
               pred_min=round(mn, 4), terminated=bool(term),
               pose_drop=round(err_drop, 4),
               pred_dth_deg=round(float(np.degrees(dth)), 2),
               pred_ang_drop=round(ang_drop, 4),
               w_pose=round(float(w_pose), 4),
               w_rot=round(float(w_rot), 4),
               w_ang=round(float(w_ang), 4))
    return float(sc), inf


def polish_ace(s, st, seq, c_now, err0, w_pose, w_rot, w_ang, rng,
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
        sc, inf = score_ace(s, st, mod, c_now, err0, w_pose, w_rot, w_ang)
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
        cp=True, rot_fam=True, adapt=True, rotgain=False,
        td=True, aa=True, mp=True, park=True, diagnose=False,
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
    stall = 0
    flip = 0
    td_ll = np.zeros(2, np.float64)
    n_td_updates = n_flip_switch = 0
    n_diag = n_diag_ok = 0
    ang_err_sum = 0.0
    prev = None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_rs = []
    best_since = None
    recent = []
    w_trace = []
    exec_ctx = None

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
            c_vis, cands, pc = None, None, None
        else:
            if td:
                use_flip = int(flip)
            else:
                vp = b75.visual_pose(im)
                cv = (np.array([vp[0], vp[1]], np.float64)
                      if vp is not None else np.array([256.0, 256.0]))
                pp = float(vp[2]) if vp is not None else 0.0
                c0 = float(wrap(pp + BIAS))
                cd = [c0, float(wrap(c0 + np.pi))]
                use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)
            st, c_vis, cands, pc = estimate(im, agent, use_flip, prev)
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
            exec_ctx = None
        elif not queue:
            flush()
            c_now = float(r)
            w_pose = (W_POSE0 + W_POSE1 * min(stall, 3) / 3.0
                      if adapt else W_POSE0)
            w_rot = (W_ROT0 + W_ROT1 * min(stall, 3) / 3.0
                     if (rotgain and adapt) else W_ROT0)
            w_ang = (W_ANG0 + W_ANG1 * min(stall, 3) / 3.0
                     if (aa and adapt) else W_ANG0)
            w_trace.append((round(float(w_pose), 4),
                            round(float(w_rot), 4),
                            round(float(w_ang), 4)))
            cands_a = []
            dc = demo_candidates_plus(B, DEMO_C, obs, st, knn,
                                      m_diverse if dds else 0,
                                      horizon, rng, dds=dds)
            cands_a += dc
            if cp:
                cands_a += [(tg, sq, None)
                            for tg, sq in contact_primitives(st, horizon)]
            if rot_fam and stall >= int(rot_stall):
                cands_a += list(rotation_primitives(st, horizon))
            if not cands_a:
                cands_a = demo_candidates_plus(B, DEMO_C, obs, st, knn, 0,
                                               horizon, rng, dds=False)
            err0 = pose_err(st)
            scored = []
            for tag, seq, j in cands_a:
                sc, inf = score_ace(s, st, seq, c_now, err0,
                                    w_pose, w_rot, w_ang)
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf))
            scored.sort(key=lambda x: -x[0])
            sc, tag, seq, j, inf = scored[0]
            if polish:
                pmod, psc, pinf = polish_ace(
                    s, st, seq, c_now, err0, w_pose, w_rot, w_ang, rng,
                    n=polish_n, iters=polish_iters, sigma=polish_sigma)
                if psc > sc + 1e-6:
                    seq, sc, inf = pmod, psc, pinf
                    n_polish_win += 1
            seq_exec = [np.asarray(a, np.float64) for a in seq[:exec_steps]]
            queue = list(seq_exec)
            if td and not teacher and c_vis is not None:
                exec_ctx = (st.copy(), alt_state(st, c_vis, cands, flip),
                            list(seq_exec))
            else:
                exec_ctx = None
            cur_pred, cur_start, cur_rs = inf.get("pred_gain"), c_now, []
            best_since = c_now
            picks.append(tag)
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1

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

        # ---- TD: replay the executed chunk from BOTH pi hypotheses -------
        if exec_ctx is not None and not queue and len(cur_rs) >= 3:
            st_used, st_alt, seq_replay = exec_ctx
            real = np.asarray(cur_rs, np.float64)
            sse = []
            for hyp in (st_used, st_alt):
                arr, _ = bcp.rollout(s, hyp, seq_replay[:len(real)],
                                     unit=True)
                n = min(len(arr), len(real))
                if n == 0:
                    sse.append(1e3)
                else:
                    sse.append(float(np.mean((arr[:n] - real[:n]) ** 2)))
            td_ll *= TD_DECAY
            td_ll[flip] -= sse[0] / TD_SCALE
            td_ll[1 - flip] -= sse[1] / TD_SCALE
            new_flip = 0 if td_ll[0] >= td_ll[1] else 1
            if new_flip != flip:
                n_flip_switch += 1
                flip = new_flip
                prev = None          # velocity history invalid across a flip
            n_td_updates += 1
            exec_ctx = None

        if mp and queue and best_since is not None \
                and r_obs < best_since - MP_DROP:
            flush()
            queue = []
            best_since = None
            exec_ctx = None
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
                n_td_updates=n_td_updates, n_flip_switches=n_flip_switch,
                final_flip=int(flip),
                td_loglik=[round(float(x), 3) for x in td_ll],
                family_picks={tg: picks.count(tg) for tg in sorted(set(picks))},
                w_pose_mean=round(float(np.mean([x[0] for x in w_trace])), 4)
                if w_trace else None,
                w_ang_max=round(float(np.max([x[2] for x in w_trace])), 4)
                if w_trace else None,
                diagnosis=dict(enabled=bool(diagnose),
                               n_frames=n_diag,
                               pi_branch_accuracy=round(
                                   n_diag_ok / max(1, n_diag), 4),
                               mean_angle_error_rad=round(
                                   ang_err_sum / max(1, n_diag), 4),
                               note="live true angle read AFTER the fact for "
                                    "diagnostics ONLY; never used in control"),
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    for f in ("dds", "polish", "div", "cp", "rot", "adapt", "mp", "park",
              "td", "aa"):
        ap.add_argument("--no-" + f, action="store_true")
    ap.add_argument("--rotgain", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--m-diverse", type=int, default=M_DIVERSE)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--rot-stall", type=int, default=1)
    ap.add_argument("--label", default="ACE")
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
                  rot_fam=not args.no_rot, adapt=not args.no_adapt,
                  rotgain=args.rotgain, td=not args.no_td,
                  aa=not args.no_aa, mp=not args.no_mp,
                  park=not args.no_park, diagnose=args.diagnose,
                  knn=args.knn, m_diverse=args.m_diverse,
                  horizon=args.horizon, exec_steps=args.exec,
                  rot_stall=args.rot_stall, teacher=args.teacher,
                  verbose=args.verbose)
        rows.append(row)
        print("[%s] seed=%d %s maxr=%.3f flip%d td%d %.1fs"
              % (args.label, sd, "OK " if row["success"] else "-- ",
                 row["max_coverage"], row["final_flip"],
                 row["n_td_updates"], time.time() - t1), flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    acc = [x["diagnosis"]["pi_branch_accuracy"] for x in rows
           if x["diagnosis"]["enabled"]]
    out = dict(version="v3.16", script="scripts/97_pusht_ace.py",
               label=args.label, kind="DEV-only VISION-STATE policy",
               deployable=not args.teacher,
               config=dict(dds=not args.no_dds, polish=not args.no_polish,
                           div=not args.no_div, cp=not args.no_cp,
                           rot=not args.no_rot, adapt=not args.no_adapt,
                           rotgain=args.rotgain, td=not args.no_td,
                           aa=not args.no_aa, mp=not args.no_mp,
                           park=not args.no_park, diagnose=args.diagnose,
                           knn=args.knn, m_diverse=args.m_diverse,
                           horizon=args.horizon, exec=args.exec,
                           rot_stall=args.rot_stall, teacher=args.teacher,
                           w_ang0=W_ANG0, w_ang1=W_ANG1),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               mean_pi_branch_accuracy=round(float(np.mean(acc)), 4)
               if acc else None,
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v316_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("=== %s %d/%d reached090=%d mmr=%s pi_acc=%s elapsed=%.1fs -> %s ==="
          % (args.label, ns, len(rows), n090, out["mean_max_reward"],
             out["mean_pi_branch_accuracy"], out["elapsed_s"], path),
          flush=True)


if __name__ == "__main__":
    main()
