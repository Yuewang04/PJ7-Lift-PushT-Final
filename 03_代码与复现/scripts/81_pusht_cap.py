"""81 · CAP — Counterfactual Action Portfolio with Dwell Prediction (v3.13).

The falsifiable hypothesis
--------------------------
v3.11 fixed the SFC root cause: the counterfactual branch now reproduces the
real reward to 0.00000.  But DCF (73/74) still spends that *exact* branch on a
single retrieved demonstration chunk, fitting an 8-parameter offset by CEM.
If the retrieval picks a chunk whose push is wrong for this initial pose, the
whole episode stalls -- the branch is exact but the search space is wrong.

CAP uses the exact branch for what it is actually good at: RANKING A PORTFOLIO
OF COMPLETE PUSHES.  At every re-planning point it

  1. retrieves the top-K visual neighbours (K independent demonstration chunks),
  2. builds 3 variants per chunk: verbatim replay, object-centric visual
     correction (OCVC, frozen w=1 from v3.10), and a goal-directed offset,
  3. rolls EVERY candidate through the SFC-corrected branch and scores it with
     a TERMINATION-AWARE DWELL predictor (fraction of steps predicted inside
     [0.90, 0.95), plus tail/end/peak band score and pose-error improvement),
  4. executes only the first EXEC steps of the winner (receding horizon),
  5. parks immediately on r>=0.90 and re-plans on stagnation.

Two things make this falsifiable rather than just "another ensemble":
  * Predicted dwell vs REALISED dwell is logged per executed segment, so the
    claim "the branch can predict band dwell" is directly measurable.
  * --no-dwell, --k 1 and --no-park are single-variable ablations.

Deployability (same level as DCF-V, 74)
--------------------------------------
Reads ONLY 96x96 RGB + agent_pos + scalar reward.  A second simulator instance
performs model-based planning; the live env's ground-truth state is NEVER read.
The branch state comes from the frozen offline SE(2) calibration (75) plus
reward-based pi disambiguation.  No privileged teacher score is ever reported
as a deployable result.

DEV ONLY in this script: 16000..16039, a never-used seed block.  No test,
no holdout-1..5, no confirmation seed is touched.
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
SUCCESS_COVERAGE = 0.95
GOAL = np.array([256.0, 256.0])
DEV_SEEDS = list(range(16000, 16040))
L = 32
EXEC = 24
KNN = 6
STAGNATION = 55


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b71 = load("cap71", "71_pusht_sfc_bacs.py")
b58 = load("cap58", "58_pusht_srh.py")
b73 = load("cap73", "73_pusht_dcf.py")
b74 = load("cap74", "74_pusht_dcf_vision.py")
b53 = load("cap53", "53_pusht_geom_vse.py")

# Every independently loaded copy of 71 carries its own SFC_ON global.
for _m in (b71, b73.b71, b74.b71, b74.b73.b71):
    _m.SFC_ON = True
assert all(m.SFC_ON for m in (b71, b73.b71, b74.b71, b74.b73.b71))

state_of, set_state, fast_step = b71.state_of, b71.set_state, b71.fast_step
phi, pose_err, wrap = b71.phi, b71.pose_err, b71.wrap
vision_state = b74.vision_state
retrieve = b58.retrieve


def build():
    B = b58.build()
    S = np.load(os.path.join(PDIR, "v310_geom_dataset.npz"))["S"]
    return B, np.asarray(S[:, :2], np.float64) * 512.0


def branch_score(s, st, seq, err0, dwell_on=True):
    """Exact SFC branch rollout of ONE candidate action sequence.

    Returns (score, predicted_dwell, predicted_peak_coverage).
    'dwell' is the predicted fraction of control steps inside the legal band
    [0.90, 0.95); coverage > 0.95 terminates the real env immediately.
    """
    set_state(s, st)
    cs = []
    for a in seq:
        fast_step(s, np.asarray(a, np.float64), s.n_sub)
        c = float(s._get_coverage())
        cs.append(c)
        if c > SUCCESS_COVERAGE:
            break
    if not cs:
        return -1e9, 0.0, 0.0
    arr = np.asarray(cs, np.float64)
    dwell = float(((arr >= COV_TH) & (arr < SUCCESS_COVERAGE)).mean())
    tail = float(np.mean([phi(c) for c in arr[-8:]]))
    end = float(phi(arr[-1]))
    peak = float(phi(arr.max()))
    imp = float(err0 - pose_err(state_of(s)))
    pen = 0.6 if arr[-1] > SUCCESS_COVERAGE else 0.0
    sc = ((0.45 * dwell) if dwell_on else 0.0) \
        + 0.25 * tail + 0.20 * end + 0.10 * peak + 0.15 * imp - pen
    return float(sc), dwell, float(arr.max())


def refine_seq(s, st, seq, err0, dwell_on, rng,
               n=12, iters=1, sigma=14.0):
    """Discrete portfolio winner -> continuous 8-parameter refinement.

    Same EXACT branch and SAME score as portfolio(), so refined and unrefined
    candidates are directly comparable.  Only the 4-segment additive offset is
    searched; the demonstration chunk itself is kept.
    """
    NSEG = 4
    Lc = len(seq)
    seg = max(1, Lc // NSEG)
    base = np.asarray(seq, np.float64)

    def roll(delta):
        off = np.zeros((Lc, 2), np.float64)
        for i in range(Lc):
            j = min(i // seg, NSEG - 1)
            off[i] = delta[2 * j:2 * j + 2]
        mod = np.clip(base + off, 0.0, 512.0)
        sc, pd, _ = branch_score(s, st, mod, err0, dwell_on)
        return sc, pd, mod

    mu = np.zeros(2 * NSEG, np.float64)
    best_sc, best_pd, best_mod = roll(mu)
    sg = float(sigma)
    for _ in range(int(iters)):
        cand = [mu + rng.normal(0, sg, size=2 * NSEG) for _ in range(int(n))]
        scored = [roll(d) for d in cand]
        scored.sort(key=lambda x: -x[0])
        if scored[0][0] > best_sc:
            best_sc, best_pd, best_mod = scored[0]
        order = sorted(range(len(cand)), key=lambda i: -scored[i][0])
        mu = np.mean(np.asarray([cand[i] for i in order[:4]]), axis=0)
        sg *= 0.6
    return best_mod, float(best_sc), float(best_pd)


def ocvc_fallback_seq(B, DEMO_C, obs, H=40):
    """Stagnation fallback: v3.10 OCVC object-centric corrected replay.

    Purely vision-based, no branch and no privileged state; executed inline
    WITHOUT resetting the environment, so it is a deployable cascade.
    """
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    idx, idxs, ds = retrieve(B, im, agent, k=1)
    seq = b58.chunk_at(B, idx, H, 1, idxs, ds)
    _, c_live = b53.geom(im, agent)
    c_live = np.asarray(c_live, np.float64)
    out = []
    for i, a in enumerate(seq):
        j = min(int(idx) + i, len(DEMO_C) - 1)
        out.append(np.clip(np.asarray(a, np.float64)
                           + (c_live - DEMO_C[j]), 0.0, 512.0))
    return out


def portfolio(B, DEMO_C, obs, st, k, horizon):
    """Top-K visual neighbours x 3 frozen action variants = 3K candidates."""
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
        out.append((j, "verbatim", np.clip(seq, 0.0, 512.0)))
        out.append((j, "ocvc", np.clip(seq + corr, 0.0, 512.0)))
        out.append((j, "goal", np.clip(seq + 16.0 * u_goal, 0.0, 512.0)))
    return out


def park_action(st, mode):
    v = st[:2] - st[2:4]
    nv = float(np.linalg.norm(v))
    u = v / nv if nv > 1e-6 else np.array([1.0, 0.0])
    if mode == "hold":
        a = st[:2]
    elif mode == "soft":
        a = st[:2] + 60.0 * u
    else:                       # "withdraw": v3.11 DCF behaviour
        a = st[2:4] + 190.0 * u
    return np.clip(np.asarray(a, np.float64), 0.0, 512.0)


def run(env, sim, B, DEMO_C, seed, k=KNN, dwell=True, park=True,
        park_mode="withdraw", restart=True, horizon=L, exec_steps=EXEC,
        refine=False, fallback=False, patience=3,
        refine_n=12, refine_iters=1, refine_sigma=14.0,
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
    n_plan = n_restart = n_park = 0
    n_refines = n_refine_wins = n_fallbacks = 0
    stall_plans, last_plan_maxr = 0, -1.0
    flip, prev = 0, None
    curve = []
    chosen_tags, chosen_idx = [], []
    pairs = []                     # (predicted_dwell, realised_dwell)
    cur_pred, cur_rs = None, []

    def flush():
        nonlocal cur_pred, cur_rs
        if cur_pred is not None and cur_rs:
            arr = np.asarray(cur_rs, np.float64)
            real = float(((arr >= COV_TH) & (arr < SUCCESS_COVERAGE)).mean())
            pairs.append((round(float(cur_pred), 4), round(real, 4)))
        cur_pred, cur_rs = None, []

    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        st, theta_now, flip, _, pc_now, agent_now = vision_state(
            s, im, agent, r_obs=r_obs, flip=flip, prev=prev, use_vel=True)
        prev = dict(pc=pc_now.copy(), agent=agent_now.copy(),
                    theta=float(theta_now), flip=int(flip))

        if park and r >= COV_TH and hold < HOLD_STEPS:
            flush()
            queue = [park_action(st, park_mode)] * (HOLD_STEPS + 3)
            n_park += 1
        elif fallback and stall_plans >= int(patience) and not queue:
            flush()
            queue = [a for a in ocvc_fallback_seq(B, DEMO_C, obs)[:40]]
            stall_plans, n_fallbacks = 0, n_fallbacks + 1
        elif not queue:
            flush()
            cands = portfolio(B, DEMO_C, obs, st, k, horizon)
            err0 = pose_err(st)
            recent = set(chosen_idx[-3:])
            scored = []
            for j, tag, seq in cands:
                sc, pd, _ = branch_score(s, st, seq, err0, dwell_on=dwell)
                if j in recent:
                    sc -= 0.06       # discourage re-selecting the same chunk
                scored.append((sc, j, tag, seq, pd))
            scored.sort(key=lambda x: -x[0])
            sc, j, tag, seq, pd = scored[0]
            if refine:
                rmod, rsc, rpd = refine_seq(
                    s, st, seq, err0, dwell, rng, n=refine_n,
                    iters=refine_iters, sigma=refine_sigma)
                n_refines += 1
                if rsc > sc + 1e-6:
                    seq, sc, pd = rmod, rsc, rpd
                    n_refine_wins += 1
            queue = [np.asarray(a, np.float64) for a in seq[:exec_steps]]
            cur_pred, cur_rs = pd, []
            n_plan += 1
            if max_r > last_plan_maxr + 0.02:
                stall_plans = 0
            else:
                stall_plans += 1
            last_plan_maxr = max(last_plan_maxr, max_r)
            chosen_tags.append(tag)
            chosen_idx.append(int(j))
            if verbose and t % 48 == 0:
                print(f"    t={t:3d} r={r:.3f} best={tag}@{j} "
                      f"score={sc:.3f} pdwell={pd:.2f} plans={n_plan}",
                      flush=True)

        a = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
            np.clip(a, 0, 512).astype(np.float32))
        r_obs = float(r)
        curve.append(round(r_obs, 4))
        if cur_pred is not None:
            cur_rs.append(r_obs)
        max_r = max(max_r, r_obs)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r_obs >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best = max_r, t
        if restart and r_obs < COV_TH and (t - t_best) >= STAGNATION:
            flush()
            al = float(rng.uniform(0, 2 * np.pi))
            esc = np.clip(st[2:4] + 150 * np.array(
                [np.cos(al), np.sin(al)]), 0.0, 512.0)
            queue = [esc] * 16
            t_best, n_restart = t, n_restart + 1
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    flush()

    if len(pairs) >= 2:
        p = np.asarray([x[0] for x in pairs])
        q = np.asarray([x[1] for x in pairs])
        corr = float(np.corrcoef(p, q)[0, 1]) if p.std() > 1e-9 and \
            q.std() > 1e-9 else None
        mean_pred = float(p.mean())
        mean_real = float(q.mean())
    else:
        corr, mean_pred, mean_real = None, None, None
    tag_count = {t: chosen_tags.count(t) for t in sorted(set(chosen_tags))}
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_r, 4), final_coverage=round(float(r), 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_plans=n_plan, n_restarts=n_restart, n_parks=n_park,
                n_refines=n_refines, n_refine_wins=n_refine_wins,
                n_fallbacks=n_fallbacks,
                reached_090=bool(max_r >= COV_TH),
                n_distinct_chunks=len(set(chosen_idx)),
                variant_counts=tag_count,
                dwell_prediction=dict(n_segments=len(pairs),
                                      pearson_r=round(corr, 4) if corr is not None else None,
                                      mean_predicted_dwell=round(mean_pred, 4) if mean_pred is not None else None,
                                      mean_realised_dwell=round(mean_real, 4) if mean_real is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--k", type=int, default=KNN)
    ap.add_argument("--no-dwell", action="store_true")
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--no-restart", action="store_true")
    ap.add_argument("--park-mode", default="withdraw",
                    choices=["withdraw", "hold", "soft"])
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--refine", action="store_true")
    ap.add_argument("--fallback", action="store_true")
    ap.add_argument("--patience", type=int, default=3)
    ap.add_argument("--refine-n", type=int, default=12)
    ap.add_argument("--refine-iters", type=int, default=1)
    ap.add_argument("--refine-sigma", type=float, default=14.0)
    ap.add_argument("--label", default="CAP_FULL")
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
        row = run(env, sim, B, DEMO_C, sd, k=args.k,
                  dwell=not args.no_dwell, park=not args.no_park,
                  park_mode=args.park_mode, restart=not args.no_restart,
                  horizon=args.horizon, exec_steps=args.exec,
                  refine=args.refine, fallback=args.fallback,
                  patience=args.patience, refine_n=args.refine_n,
                  refine_iters=args.refine_iters,
                  refine_sigma=args.refine_sigma,
                  verbose=args.verbose)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} plans={row['n_plans']} "
              f"chunks={row['n_distinct_chunks']} "
              f"{time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    pr = [x["dwell_prediction"]["pearson_r"] for x in rows
          if x["dwell_prediction"]["pearson_r"] is not None]
    out = dict(version="v3.13", script="scripts/81_pusht_cap.py",
               label=args.label,
               method="CAP: counterfactual action portfolio with dwell prediction",
               hypothesis="exact SFC branch can RANK complete push candidates "
                          "by predicted band dwell; multi-chunk portfolio beats "
                          "single-chunk CEM fitting",
               kind="DEV-only VISION-STATE policy (no privileged live state)",
               reads="96x96 RGB + agent_pos + scalar reward; second simulator "
                     "for model-based planning; frozen SE(2) calibration (75)",
               deployable=True,
               config=dict(k=args.k, dwell=not args.no_dwell,
                           park=not args.no_park, park_mode=args.park_mode,
                           restart=not args.no_restart,
                           horizon=args.horizon, exec=args.exec,
                           stagnation=STAGNATION,
                           refine=args.refine, fallback=args.fallback,
                           patience=args.patience,
                           refine_n=args.refine_n,
                           refine_iters=args.refine_iters,
                           refine_sigma=args.refine_sigma),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               mean_dwell_pearson_r=round(float(np.mean(pr)), 4) if pr else None,
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v313_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"=== {args.label} {ns}/{len(rows)} reached090={n090} "
          f"mmr={out['mean_max_reward']} dwell_r={out['mean_dwell_pearson_r']} "
          f"elapsed={out['elapsed_s']}s -> {path} ===", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
