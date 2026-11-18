"""91 - BCP+ : diverse demonstration sampling + strong counterfactual polish.

Motivation (all from v3.14 DEV / holdout-6, never from confirmation seeds)
-------------------------------------------------------------------------
BCP (86) reached 16/40 on DEV 18000..18039, with reached090 = 17: i.e. 16 of
the 17 episodes that entered the band succeeded.  The bottleneck is therefore
CLIMBING to reward 0.90, and the diagnosis of the 23 failures is dominated by
two modes: (a) the agent never establishes contact (max reward 0), and
(b) the block stalls around 0.5-0.75, often with coverage collapsing to 0.
Both point at a SEARCH problem, not a perception or a dwell problem:
v3.13/v3.14 retrieve only the top-K VISUAL NEIGHBOURS, which frequently all
come from the same phase of the same demonstration trajectory.  If that phase
is wrong for the current initial pose, every re-plan replays the same wrong
contact.  v3.13's refine searched only 8 offset parameters for 1 CEM round.

Three new, separately ablatable components
------------------------------------------
  DDS  Diverse Demonstration Sampling: in addition to top-K visual neighbours,
       sample M demonstration chunks UNIFORMLY ACROSS DEMONSTRATION TIME, so
       the portfolio always covers contact-establishment, transport and final
       alignment phases.  Falsifiable: --no-dds.
  SRP  Strong Rollout Polishing: CEM over 16 additive offset parameters
       (8 segments), 2 rounds x 12 samples, sigma 28 -> 17, using the SAME
       dimensionally-correct exact-branch gain objective as the portfolio.
       Falsifiable: --no-polish.
  DIV  Diversity penalty on recently chosen chunk indices (v3.13 had it,
       v3.14 BCP dropped it); prevents replaying the same wrong chunk.
       Falsifiable: --no-div.
  CUR  Curriculum gating: in the low-reward regime (r < 0.35) also admit
       geometry-synthesised contact primitives, because that is exactly where
       "never established contact" failures live.  Falsifiable: --no-cur.
  SHORT exec=16 instead of 24: shorter open loop -> faster replanning, so a
       bad chunk wastes fewer of the 300 steps.  Falsifiable via --exec.
  ARC  Angle-Resolved Correction for the 0.72 PLATEAU.  A read-only pose
       audit of stalled episodes showed position error only 42-58 px but
       ANGLE error 100-118 deg (successful episodes: 5.8 px / 4.6 deg).
       Coverage has almost no gradient w.r.t. position on that plateau, so
       every coverage-greedy planner stalls.  On stagnation, ARC enumerates
       32 moment-arm tangential pushes (8 axes x 2 radii x 2 senses) and
       scores them by POSE-ERROR drop instead of coverage gain.
       Falsifiable: --no-arc and --no-pose (coverage-gain objective instead).
       ARC deliberately does NOT read the estimated angle sign: SE(2)
       calibration has a pi ambiguity (measured 173-176 deg on 3/6 DEV
       seeds), so both rotation senses must be enumerated.

Deployability is identical to 86: reads ONLY 96x96 RGB + agent_pos + scalar
reward; a second simulator performs model-based planning; live privileged
state is read ONLY when --teacher, which is an upper bound excluded from all
deployable comparisons.

DEV ONLY: 18000..18039.  Confirmation seeds 19000..19019 are reserved and
MUST NOT be executed before the frozen preregistration written by 88.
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
COVERAGE_TERM = 0.95
GOAL = np.array([256.0, 256.0])
DEV_SEEDS = list(range(18000, 18040))
L = 32
EXEC = 16
KNN = 6
M_DIVERSE = 6
STAGNATION = 55
MP_DROP = 0.15
CUR_TH = 0.35
ARC_TH = 0.60          # only treat as an orientation plateau once reward
                       # has climbed into the measured 0.70 band


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


bcp = load("bcpplus86", "86_pusht_bcp.py")
for _m in (bcp.b71, bcp.b73.b71, bcp.b74.b71, bcp.b74.b73.b71,
           bcp.b81.b71, bcp.b81.b73.b71, bcp.b81.b74.b71,
           bcp.b81.b74.b73.b71):
    _m.SFC_ON = True

state_of, set_state, fast_step = bcp.state_of, bcp.set_state, bcp.fast_step
pose_err, phi = bcp.pose_err, bcp.phi
vision_state = bcp.vision_state
retrieve = bcp.retrieve
park_action = bcp.park_action
score = bcp.score
contact_primitives = bcp.contact_primitives
GOAL_C = bcp.GOAL


def build():
    B = bcp.build()
    return B[0], B[1]


def demo_candidates_plus(B, DEMO_C, obs, st, k, m, horizon, rng, dds=True):
    """(tag, sequence, chunk_index) triples; chunk_index enables DIV."""
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    _, idxs, _ = retrieve(B, im, agent, k=max(1, int(k)))
    _, c_live = bcp.b53.geom(im, agent)
    c_live = np.asarray(c_live, np.float64)
    v = GOAL_C - st[2:4]
    nv = float(np.linalg.norm(v))
    u_goal = v / nv if nv > 1e-6 else np.array([1.0, 0.0])
    js = [int(j) for j in np.atleast_1d(idxs).astype(int)]
    if dds and m > 0:
        n = len(B["acts"])
        grid = np.linspace(0, max(1, n - horizon - 1), m + 2)[1:-1]
        js += [int(j) for j in np.clip(grid, 0, n - horizon - 1).astype(int)]
    out = []
    for j in js:
        end = min(j + horizon, int(B["ep_end"][j]), len(B["acts"]))
        seq = np.asarray(B["acts"][j:end], np.float64).copy()
        if len(seq) == 0:
            continue
        if len(seq) < horizon:
            seq = np.concatenate(
                [seq, np.repeat(seq[-1:], horizon - len(seq), axis=0)], axis=0)
        seq = seq[:horizon]
        dc = DEMO_C[min(j, len(DEMO_C) - 1)]
        corr = np.clip(c_live - dc, -60.0, 60.0)
        out.append(("verbatim", np.clip(seq, 0.0, 512.0), j))
        out.append(("ocvc", np.clip(seq + corr, 0.0, 512.0), j))
        out.append(("goal", np.clip(seq + 16.0 * u_goal, 0.0, 512.0), j))
    return out


def polish_seq(s, st, seq, c_now, err0, gain, unit, rng,
               n=12, iters=2, sigma=28.0, nseg=8):
    """CEM over 16 additive offset parameters, SAME exact-branch score."""
    Lc = len(seq)
    seg = max(1, Lc // nseg)
    base = np.asarray(seq, np.float64)

    def roll(delta):
        off = np.zeros((Lc, 2), np.float64)
        for i in range(Lc):
            j = min(i // seg, nseg - 1)
            off[i] = delta[2 * j:2 * j + 2]
        mod = np.clip(base + off, 0.0, 512.0)
        sc, inf = score(s, st, mod, c_now, err0, gain=gain, unit=unit)
        return sc, inf, mod

    mu = np.zeros(2 * nseg, np.float64)
    sg = float(sigma)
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


def rotation_primitives(st, horizon=L):
    """Tangential pushes with an explicit moment arm about the block CoG.

    Deliberately does NOT read the estimated block angle: v3.11's SE(2)
    calibration leaves a pi ambiguity on some initial poses (measured
    173-176 deg on 3 of 6 DEV seeds), so an angle-signed controller would be
    undeployable.  Instead we enumerate BOTH rotation senses and eight push
    axes and let the exact branch pick by POSE-ERROR drop.
    """
    c = np.asarray(st[2:4], np.float64)
    out = []
    for alpha in np.linspace(0.0, 2 * np.pi, 8, endpoint=False):
        w = np.array([np.cos(alpha), np.sin(alpha)])
        q = np.array([-w[1], w[0]])
        for R in (55.0, 85.0):
            for sgn in (-1.0, 1.0):
                p1 = np.clip(c - w * R + q * sgn * 35.0, 0.0, 512.0)
                p2 = np.clip(c + w * R + q * sgn * 35.0, 0.0, 512.0)
                seq = [p1] * 8 + [p2] * 18
                seq = seq + [seq[-1]] * (horizon - len(seq))
                out.append(("rot", np.asarray(seq[:horizon], np.float64),
                            None))
    return out


def score_arc(s, st, seq, c_now, err0, pose_on=True):
    """Pose-error-dominant objective for the rotation plateau.

    On the ~0.72 plateau the block is already near the goal POSITION but
    mis-oriented by 90-120 deg; coverage has almost no gradient w.r.t.
    position there, so a coverage-gain objective is blind.  pose_err contains
    an explicit angle term, hence it still has gradient.
    """
    if not pose_on:
        return score(s, st, seq, c_now, err0, gain=True, unit=True)
    arr, term = bcp.rollout(s, st, seq, unit=True)
    if len(arr) == 0:
        return -1e9, {}
    st_end = state_of(s)
    err_drop = float(err0 - pose_err(st_end))
    peak = float(arr.max())
    inband = int(((arr >= COV_TH) & (arr < 1.0)).sum())
    sc = (0.60 * err_drop + 0.30 * (peak - c_now)
          + 0.10 * min(inband, HOLD_STEPS) / float(HOLD_STEPS))
    if term:
        sc -= 0.60
    inf = dict(pred_gain=round(peak - c_now, 4), pred_peak=round(peak, 4),
               pred_inband=inband, pred_min=round(float(arr.min()), 4),
               terminated=bool(term), pose_drop=round(err_drop, 4))
    return float(sc), inf


def run(env, sim, B, DEMO_C, seed, dds=True, polish=True, div=True, cur=True,
        cp=True, gain=True, mp=True, park=True, unit=True,
        arc=True, pose_on=True, arc_th=ARC_TH,
        knn=KNN, m_diverse=M_DIVERSE, horizon=L, exec_steps=EXEC,
        polish_n=12, polish_iters=2, polish_sigma=28.0,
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
    n_plan = n_abort = n_park = n_escape = n_cascade = n_polish_win = n_arc = 0
    stall = 0
    flip, prev = 0, None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_rs = []
    best_since = None
    recent = []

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
            stalled = stall >= 2
            cands = []
            use_arc = bool(arc and stall >= 1 and c_now >= float(arc_th))
            if use_arc:
                # Plateau: the block is near the goal but mis-oriented.
                # Enumerate moment-arm pushes and score by POSE-ERROR drop.
                cands = rotation_primitives(st, horizon)
                n_arc += 1
            elif cp and stalled:
                cands = [(tg, sq, None)
                         for tg, sq in contact_primitives(st, horizon)]
                n_cascade += 1
            else:
                cands = demo_candidates_plus(
                    B, DEMO_C, obs, st, knn,
                    m_diverse if dds else 0, horizon, rng, dds=dds)
                if cur and c_now < CUR_TH:
                    cands += [(tg, sq, None)
                              for tg, sq in contact_primitives(st, horizon)]
            if not cands:
                cands = demo_candidates_plus(
                    B, DEMO_C, obs, st, knn, 0, horizon, rng, dds=False)
            err0 = pose_err(st)
            scored = []
            for tag, seq, j in cands:
                if use_arc:
                    sc, inf = score_arc(s, st, seq, c_now, err0,
                                        pose_on=pose_on)
                else:
                    sc, inf = score(s, st, seq, c_now, err0,
                                    gain=gain, unit=unit)
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf))
            scored.sort(key=lambda x: -x[0])
            sc, tag, seq, j, inf = scored[0]
            if polish and not use_arc:
                pmod, psc, pinf = polish_seq(
                    s, st, seq, c_now, err0, gain, unit, rng,
                    n=polish_n, iters=polish_iters, sigma=polish_sigma)
                if psc > sc + 1e-6:
                    seq, sc, inf = pmod, psc, pinf
                    n_polish_win += 1
            queue = [np.asarray(a, np.float64) for a in seq[:exec_steps]]
            cur_pred, cur_start, cur_rs = inf.get("pred_gain"), c_now, []
            best_since = c_now
            picks.append(tag)
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1
            if verbose and t % 48 == 0:
                print("    t=%3d r=%.3f tag=%s j=%s sc=%.3f plans=%d"
                      % (t, r, tag, j, sc, n_plan), flush=True)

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
            if not cp:
                al = float(rng.uniform(0, 2 * np.pi))
                esc = np.clip(st[2:4] + 150 * np.array(
                    [np.cos(al), np.sin(al)]), 0.0, 512.0)
                queue = [esc] * 14
                best_since = None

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
                n_escapes=n_escape, n_cascades=n_cascade,
                n_polish_wins=n_polish_win, n_arc_plans=n_arc,
                n_geom_picks=sum(1 for x in picks if x in ("trans", "rot")),
                variant_counts={tg: picks.count(tg) for tg in sorted(set(picks))},
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    for f in ("dds", "polish", "div", "cur", "cp", "gain", "mp", "park",
              "unit", "arc", "pose"):
        ap.add_argument("--no-" + f, action="store_true")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--m-diverse", type=int, default=M_DIVERSE)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--arc-th", type=float, default=ARC_TH)
    ap.add_argument("--label", default="BCP_PLUS")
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
                  div=not args.no_div, cur=not args.no_cur,
                  cp=not args.no_cp, gain=not args.no_gain,
                  mp=not args.no_mp, park=not args.no_park,
                  unit=not args.no_unit, knn=args.knn,
                  arc=not args.no_arc, pose_on=not args.no_pose,
                  arc_th=args.arc_th,
                  m_diverse=args.m_diverse, horizon=args.horizon,
                  exec_steps=args.exec, teacher=args.teacher,
                  verbose=args.verbose)
        rows.append(row)
        print("[%s] seed=%d %s maxr=%.3f steps=%d plans=%d polish=%d %.1fs"
              % (args.label, sd, "OK " if row["success"] else "-- ",
                 row["max_coverage"], row["steps"], row["n_plans"],
                 row["n_polish_wins"], time.time() - t1), flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.15", script="scripts/91_pusht_bcp_plus.py",
               label=args.label, kind="DEV-only VISION-STATE policy",
               deployable=not args.teacher,
               config=dict(dds=not args.no_dds, polish=not args.no_polish,
                           div=not args.no_div, cur=not args.no_cur,
                           cp=not args.no_cp, gain=not args.no_gain,
                           mp=not args.no_mp, park=not args.no_park,
                           unit=not args.no_unit, knn=args.knn,
                           arc=not args.no_arc, pose_on=not args.no_pose,
                           arc_th=args.arc_th,
                           m_diverse=args.m_diverse, horizon=args.horizon,
                           exec=args.exec, teacher=args.teacher),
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
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
