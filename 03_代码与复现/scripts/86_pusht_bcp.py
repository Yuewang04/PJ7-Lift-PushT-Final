"""86 - BCP: Band-Climbing Planner with Counterfactual Contact Primitives (v3.14).

Falsifiable hypothesis, derived from a POST-HOC (read-only) diagnosis of
holdout-6, not from tuning on the confirmation seeds
-----------------------------------------------------------------------
In v313_holdout6_formal.json, every one of CAP_FROZEN's 13 failures was
"cannot reach r >= 0.90" (max reward 0.00-0.88).  All 7 episodes that DID
reach 0.90 were converted to success by the park action (7/7).  There were
ZERO overshoot failures and ZERO "in band but cannot dwell" failures.
Therefore the bottleneck is entirely CLIMBING to the band, not dwelling.

CAP's portfolio contains only TRANSLATED demonstration chunks.  A translation
cannot express a different CONTACT GEOMETRY, so when the initial pose differs
from every demonstration the whole episode stalls (observed: 12-13 open-loop
re-plans, 2-5 random restarts, coverage repeatedly collapsing to 0).

BCP tests five linked claims:
  UNIT A DIMENSIONAL ROOT CAUSE.  env.reward = clip(coverage_raw/0.95,0,1)
      and the env terminates at coverage_raw > 0.95, so the legal dwell band
      in REWARD units is [0.90, 1.0).  v3.13's branch_score instead compared
      sim._get_coverage() (RAW coverage) against the reward threshold 0.90 and
      the upper bound 0.95: the in-band threshold was silently raised by 0.045
      and perfectly legal reward in [0.95,1.0) was penalised as overshoot.
      v3.11's SFC fix made the STATE exact but did not unify the SCORE units.
      --no-unit reproduces the old behaviour as a single-variable ablation.
  GC  A GAIN-CENTRIC objective in the low-coverage regime.  CAP spends 0.45
      of its score on predicted dwell, which is IDENTICALLY ZERO below the
      band -- this explains why CAP_NO_DWELL tied CAP_FULL on DEV.  BCP scores
      predicted peak gain, end gain, pose-error drop, band arrival, and an
      explicit COLLAPSE penalty instead.
  CP  On STAGNATION, cascade to contact primitives SYNTHESISED FROM THE
      CURRENT ESTIMATED GEOMETRY (two-leg approach+push, tangential rotation)
      instead of CAP's random isotropic escape.  v3.11 used these primitives
      only in a PRIVILEGED-STATE teacher (71); the teacher probe here shows
      exact-branch gain prediction r=0.9933 but a low reachable ceiling, while
      the vision probe r=0.476 -- hence a CASCADE, not a replacement.
  MP  A MONOTONICITY GUARD aborts an executing open-loop plan the moment the
      real reward falls MP_DROP below the best reward seen since that plan,
      directly addressing the observed coverage collapses to 0.
  PK  Park on r >= 0.90 (carried over unchanged; verified 7/7 on holdout-6).

Falsifiability: predicted band-climb gain vs REALISED gain is logged per
executed segment and correlated (Pearson r).  Each component has ONE
single-variable ablation.  A teacher variant (live privileged state) is an
upper bound only and is excluded from every deployable comparison.

Deployability: reads ONLY 96x96 RGB + agent_pos + scalar reward.  A second
simulator performs counterfactual rollouts; the live env's ground-truth state
is NEVER read unless teacher=True.  Branch state comes from the frozen offline
SE(2) calibration (75) plus reward-based pi disambiguation.

DEV ONLY: 18000..18039, a never-used seed block.  No episode of any prior
holdout (10000..17019) is re-run, re-scored or merged.  Confirmation seeds
19000..19019 are reserved and MUST NOT be executed before the frozen
preregistration written by 88.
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
# env.reward = clip(coverage_raw / 0.95, 0, 1); the env TERMINATES when
# coverage_raw > 0.95, i.e. when reward == 1.0.  The legal dwell band in
# REWARD units is therefore [0.90, 1.0), NOT [0.90, 0.95).
# v3.13 CAP's branch_score compared sim._get_coverage() (RAW coverage) against
# reward thresholds, silently raising the in-band threshold by 0.045 and
# penalising perfectly legal reward in [0.95, 1.0).  BCP makes the branch and
# the live criterion dimensionally identical; --no-unit reproduces the old bug.
CLIFF = 1.0
COVERAGE_TERM = 0.95
GOAL = np.array([256.0, 256.0])
GOAL_TH = np.pi / 4.0
DEV_SEEDS = list(range(18000, 18040))
L = 32                 # same horizon/exec/knn as frozen CAP_REFINE, so the
EXEC = 24               # only differences are the components under test
KNN = 6
STAGNATION = 55
MP_DROP = 0.15


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b71 = load("bcp71", "71_pusht_sfc_bacs.py")
b58 = load("bcp58", "58_pusht_srh.py")
b73 = load("bcp73", "73_pusht_dcf.py")
b74 = load("bcp74", "74_pusht_dcf_vision.py")
b53 = load("bcp53", "53_pusht_geom_vse.py")
b81 = load("bcp81", "81_pusht_cap.py")

# Every independently loaded copy of 71 carries its own SFC_ON global.
for _m in (b71, b73.b71, b74.b71, b74.b73.b71,
           b81.b71, b81.b73.b71, b81.b74.b71, b81.b74.b73.b71):
    _m.SFC_ON = True

state_of, set_state, fast_step = b71.state_of, b71.set_state, b71.fast_step
phi, pose_err, wrap = b71.phi, b71.pose_err, b71.wrap
vision_state = b74.vision_state
retrieve = b58.retrieve
park_action = b81.park_action


def build():
    B = b58.build()
    S = np.load(os.path.join(PDIR, "v310_geom_dataset.npz"))["S"]
    return B, np.asarray(S[:, :2], np.float64) * 512.0


def contact_primitives(st, horizon=L):
    """Two-leg contact pushes synthesised from the CURRENT estimated geometry.

    Entirely independent of the demonstration library: the approach point is
    placed behind the block relative to the goal direction, the push point in
    front of it.  Tangential legs rotate the T by pushing one arm.
    """
    c = np.asarray(st[2:4], np.float64)
    d = GOAL - c
    n = float(np.linalg.norm(d))
    d = d / n if n > 5.0 else np.array([np.cos(st[4]), np.sin(st[4])])
    p = np.array([-d[1], d[0]])
    out = []
    for R1 in (70.0, 110.0):
        for off in (-55.0, 0.0, 55.0):
            p1 = np.clip(c - d * R1 + p * off, 0.0, 512.0)
            for R2 in (65.0, 100.0):
                p2 = np.clip(c + d * R2 + p * off * 0.5, 0.0, 512.0)
                seq = [p1] * 6 + [p2] * 10
                seq = seq + [seq[-1]] * (horizon - len(seq))
                out.append(("trans", np.asarray(seq[:horizon], np.float64)))
    for sgn in (-1.0, 1.0):
        for R in (60.0, 95.0):
            p1 = np.clip(c + p * sgn * R - d * 20.0, 0.0, 512.0)
            p2 = np.clip(c - p * sgn * R + d * 45.0, 0.0, 512.0)
            seq = [p1] * 6 + [p2] * 10
            seq = seq + [seq[-1]] * (horizon - len(seq))
            out.append(("rot", np.asarray(seq[:horizon], np.float64)))
    return out


def demo_candidates(B, DEMO_C, obs, st, k, horizon):
    """CAP's translated demonstration portfolio, kept as a controlled subset."""
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    _, idxs, _ = retrieve(B, im, agent, k=max(1, int(k)))
    _, c_live = b53.geom(im, agent)
    c_live = np.asarray(c_live, np.float64)
    v = GOAL - st[2:4]
    nv = float(np.linalg.norm(v))
    u_goal = v / nv if nv > 1e-6 else np.array([1.0, 0.0])
    out = []
    for j in np.atleast_1d(idxs).astype(int):
        j = int(j)
        end = min(j + horizon, int(B["ep_end"][j]))
        seq = np.asarray(B["acts"][j:end], np.float64).copy()
        if len(seq) == 0:
            continue
        if len(seq) < horizon:
            seq = np.concatenate(
                [seq, np.repeat(seq[-1:], horizon - len(seq), axis=0)], axis=0)
        seq = seq[:horizon]
        dc = DEMO_C[min(j, len(DEMO_C) - 1)]
        corr = np.clip(c_live - dc, -60.0, 60.0)
        out.append(("verbatim", np.clip(seq, 0.0, 512.0)))
        out.append(("ocvc", np.clip(seq + corr, 0.0, 512.0)))
        out.append(("goal", np.clip(seq + 16.0 * u_goal, 0.0, 512.0)))
    return out


def rollout(s, st, seq, unit=True):
    """Exact SFC branch rollout, returned in REWARD units (unit=True).

    unit=False intentionally reproduces the v3.13 dimensional bug by returning
    raw coverage; used only by the --no-unit ablation.
    """
    set_state(s, st)
    cs = []
    term = False
    for a in seq:
        fast_step(s, np.asarray(a, np.float64), s.n_sub)
        cov = float(s._get_coverage())
        cs.append(min(cov / COVERAGE_TERM, 1.0) if unit else cov)
        if cov > COVERAGE_TERM:
            term = True
            break
    return np.asarray(cs, np.float64), term


def score(s, st, seq, c_now, err0, gain=True, unit=True):
    arr, term = rollout(s, st, seq, unit=unit)
    if len(arr) == 0:
        return -1e9, {}
    st_end = state_of(s)
    err_drop = float(err0 - pose_err(st_end))
    peak, end, mn = float(arr.max()), float(arr[-1]), float(arr.min())
    # When --no-unit is active the branch is in raw coverage but c_now is a
    # live reward; convert the reference into the same (wrong) units so the
    # ablation reproduces v3.13 EXACTLY rather than failing trivially.
    ref = c_now if unit else c_now * COVERAGE_TERM
    top = CLIFF if unit else COVERAGE_TERM
    lo = COV_TH if unit else COV_TH
    inband = int(((arr >= lo) & (arr < top)).sum())
    if gain:
        sc = (0.60 * (peak - ref) + 0.20 * (end - ref)
              + 0.20 * err_drop)
        sc += 0.50 * min(inband, HOLD_STEPS) / float(HOLD_STEPS)
        sc -= 0.80 * max(0.0, ref - mn - 0.10)
        if term:
            sc -= 0.60
    else:
        dwell = float(((arr >= lo) & (arr < top)).mean())
        sc = (0.45 * dwell
              + 0.25 * float(np.mean([phi(x) for x in arr[-8:]]))
              + 0.20 * phi(end) + 0.10 * phi(peak) + 0.15 * err_drop)
        if term:
            sc -= 0.60
    info = dict(pred_gain=round(peak - ref, 4), pred_peak=round(peak, 4),
                pred_inband=inband, pred_min=round(mn, 4),
                terminated=bool(term))
    return float(sc), info


def run(env, sim, B, DEMO_C, seed, cp=True, gain=True, mp=True, park=True,
        unit=True, knn=KNN, horizon=L, exec_steps=EXEC, teacher=False,
        verbose=False):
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
    n_plan = n_abort = n_park = n_escape = n_cascade = 0
    stall = 0
    flip, prev = 0, None
    curve = []
    picks = []
    pairs = []                      # (predicted gain, realised gain)
    cur_pred = cur_start = None
    cur_rs = []
    c_plan = best_since = None

    def flush():
        nonlocal cur_pred, cur_start, cur_rs
        if cur_pred is not None and cur_start is not None and cur_rs:
            real = float(np.max(cur_rs) - cur_start)
            pairs.append((float(cur_pred), round(real, 4)))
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
            c_plan = best_since = None
            n_park += 1
        elif not queue:
            flush()
            # MAIN: translated demonstration chunks (robust to vision-state
            # error, verified to reach 0.90 on 7/20 holdout-6 episodes).
            # CASCADE: only on stagnation do we switch to geometry-synthesised
            # contact primitives, whose exact-branch predictions are accurate
            # under privileged state (teacher probe r=0.9933) but degrade under
            # vision state (r=0.476).  This is a deliberate, testable split.
            stalled = stall >= 2
            if cp and stalled:
                cands = contact_primitives(st, horizon)
                n_cascade += 1
            else:
                cands = demo_candidates(B, DEMO_C, obs, st, knn, horizon)
            if not cands:
                cands = demo_candidates(B, DEMO_C, obs, st, knn, horizon)
            err0 = pose_err(st)
            c_now = float(r)
            scored = []
            for tag, seq in cands:
                sc, inf = score(s, st, seq, c_now, err0,
                                gain=gain, unit=unit)
                scored.append((sc, tag, seq, inf))
            scored.sort(key=lambda x: -x[0])
            sc, tag, seq, inf = scored[0]
            queue = [np.asarray(a, np.float64) for a in seq[:exec_steps]]
            cur_pred, cur_start, cur_rs = inf.get("pred_gain"), c_now, []
            c_plan, best_since = c_now, c_now
            picks.append(tag)
            n_plan += 1
            if verbose and t % 48 == 0:
                print(f"    t={t:3d} r={r:.3f} tag={tag} sc={sc:.3f} "
                      f"pg={inf.get('pred_gain')} plans={n_plan}", flush=True)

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
        if best_since is None:
            best_since = r_obs
        else:
            best_since = max(best_since, r_obs)

        if mp and queue and best_since is not None \
                and r_obs < best_since - MP_DROP:
            flush()
            queue = []
            c_plan = best_since = None
            n_abort += 1

        if r_obs < COV_TH and (t - t_best) >= STAGNATION and not queue:
            flush()
            stall += 1
            t_best, n_escape = t, n_escape + 1
            if not cp:                    # v3.13 random isotropic escape
                al = float(rng.uniform(0, 2 * np.pi))
                esc = np.clip(st[2:4] + 150 * np.array(
                    [np.cos(al), np.sin(al)]), 0.0, 512.0)
                queue = [esc] * 14
                c_plan = best_since = None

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
    tag_count = {tg: picks.count(tg) for tg in sorted(set(picks))}
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_r, 4),
                final_coverage=round(float(r), 4),
                max_hold=int(max_hold), official_success=bool(official),
                reached_090=bool(max_r >= COV_TH),
                n_plans=n_plan, n_aborts=n_abort, n_parks=n_park,
                n_escapes=n_escape, n_cascades=n_cascade,
                n_geom_picks=sum(v for k, v in tag_count.items()
                                 if k in ("trans", "rot")),
                n_demo_picks=sum(v for k, v in tag_count.items()
                                 if k in ("verbatim", "ocvc", "goal")),
                variant_counts=tag_count,
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--no-cp", action="store_true")
    ap.add_argument("--no-gain", action="store_true")
    ap.add_argument("--no-mp", action="store_true")
    ap.add_argument("--no-unit", action="store_true")
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--label", default="BCP_FULL")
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
                  cp=not args.no_cp, gain=not args.no_gain,
                  mp=not args.no_mp, park=not args.no_park,
                  unit=not args.no_unit, knn=args.knn,
                  horizon=args.horizon, exec_steps=args.exec,
                  teacher=args.teacher, verbose=args.verbose)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} plans={row['n_plans']} "
              f"geom={row['n_geom_picks']} abort={row['n_aborts']} "
              f"{time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    pr = [x["gain_prediction"]["pearson_r"] for x in rows
          if x["gain_prediction"]["pearson_r"] is not None]
    out = dict(version="v3.14", script="scripts/86_pusht_bcp.py",
               label=args.label,
               method="BCP: counterfactual contact primitives + gain-centric "
                      "band climbing + monotonicity guard",
               hypothesis="holdout-6 post-hoc diagnosis: failures were all "
                          "'cannot reach 0.90', park converts 7/7 reached "
                          "into success; geometry-synthesised contact pushes "
                          "should raise reached_090",
               kind=("PRIVILEGED-STATE TEACHER upper bound (excluded from "
                     "deployable comparisons)" if args.teacher else
                     "DEV-only VISION-STATE policy (no privileged live state)"),
               reads=("live env ground truth" if args.teacher else
                      "96x96 RGB + agent_pos + scalar reward; second simulator "
                      "for planning; frozen SE(2) calibration (75)"),
               deployable=not args.teacher,
               config=dict(cp=not args.no_cp, gain=not args.no_gain,
                           mp=not args.no_mp, park=not args.no_park,
                           unit=not args.no_unit, knn=args.knn,
                           horizon=args.horizon, exec=args.exec,
                           stagnation=STAGNATION, mp_drop=MP_DROP),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               mean_gain_pearson_r=round(float(np.mean(pr)), 4) if pr else None,
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v314_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"=== {args.label} {ns}/{len(rows)} reached090={n090} "
          f"mmr={out['mean_max_reward']} gain_r={out['mean_gain_pearson_r']} "
          f"elapsed={out['elapsed_s']}s -> {path} ===", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
