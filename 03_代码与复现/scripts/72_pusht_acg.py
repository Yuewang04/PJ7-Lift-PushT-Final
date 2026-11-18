"""72 · ACG-SFC — Analytic Coverage-Gradient Guided Counterfactual Servoing.

Why 71 stalled (falsifiable diagnosis)
--------------------------------------
71 searched two-leg primitives aimed at the GOAL CENTROID.  Near the goal,
coverage is a highly non-radial function of the T pose: moving the centroid
towards (256,256) can DECREASE coverage when the angle is wrong.  Reward
stalls in 0.57..0.84 because the primitive generator has no pose gradient.

Mechanism added here
--------------------
gym_pusht exposes an exact analytic coverage function:

    coverage = area(goal_T ∩ block_T) / area(goal_T)

Because 71's SFC branch restore is now exact, we can evaluate coverage at
perturbed poses WITHOUT any physics step and obtain a finite-difference
gradient d(coverage)/d(x, y, theta).  That gradient tells us exactly which
translation AND which rotation the T needs.  The primitive generator then
uses

    push direction  d   = normalise(grad_xy)
    contact offset  off = clip(k * grad_theta, -off_max, off_max)

where a non-zero tangential contact offset generates the torque needed to
fix the angle.  Coarse primitives are used at low reward and fine (shorter,
smaller) primitives once r >= FINE_AT, so the search does not overshoot the
narrow legal band.  Top-3 primitives are locally refined by deterministic
Gaussian perturbations (a one-round CEM on primitive parameters).

Three single-variable switches: --no-grad (goal-centroid direction, = 71),
--no-fine, --no-refine.  --no-sfc inherited from 71 reproduces the historical
branch-state bug.

PRIVILEGED-STATE TEACHER, DEV only.  Not a deployable vision-only policy.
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
GOAL = np.array([256.0, 256.0])
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
SUCCESS_COVERAGE = 0.95
BAND_TOP = 0.94
DEV_SEEDS = list(range(15000, 15060))
FINE_AT = 0.60

spec = importlib.util.spec_from_file_location(
    "b71", os.path.join(SDIR, "71_pusht_sfc_bacs.py"))
b71 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b71)

state_of, set_state, fast_step = (b71.state_of, b71.set_state, b71.fast_step)
pose_err, phi, wrap = b71.pose_err, b71.phi, b71.wrap


def coverage_grad(s, st, dp=3.0, da=0.035):
    """Finite-difference d(coverage)/d(pose), ZERO physics steps."""
    set_state(s, st)
    c0 = float(s._get_coverage())
    q = st.copy()
    q[2] += dp
    set_state(s, q)
    cx1 = float(s._get_coverage())
    q = st.copy()
    q[2] -= dp
    set_state(s, q)
    cx0 = float(s._get_coverage())
    q = st.copy()
    q[3] += dp
    set_state(s, q)
    cy1 = float(s._get_coverage())
    q = st.copy()
    q[3] -= dp
    set_state(s, q)
    cy0 = float(s._get_coverage())
    q = st.copy()
    q[4] += da
    set_state(s, q)
    ca1 = float(s._get_coverage())
    q = st.copy()
    q[4] -= da
    set_state(s, q)
    ca0 = float(s._get_coverage())
    set_state(s, st)
    return (np.array([(cx1 - cx0) / (2 * dp), (cy1 - cy0) / (2 * dp)]),
            (ca1 - ca0) / (2 * da), c0)


def make_prims(st, gxy, gth, fine=False, use_grad=True):
    c, agent = st[2:4], st[:2]
    n = float(np.linalg.norm(gxy))
    if use_grad and n > 1e-5:
        d = gxy / n
    else:
        v = GOAL - c
        nv = float(np.linalg.norm(v))
        d = v / nv if nv > 1e-6 else np.array([1.0, 0.0])
    p = np.array([-d[1], d[0]])
    off0 = float(np.clip(900.0 * gth, -55.0, 55.0)) if use_grad else 0.0
    if fine:
        r1s, r2s, offs, h1, h2 = (48.0, 75.0), (40.0, 70.0), \
            (off0 - 28, off0, off0 + 28), 4, 6
    else:
        r1s, r2s, offs, h1, h2 = (70.0, 110.0), (60.0, 100.0), \
            (off0 - 50, off0 - 25, off0, off0 + 25, off0 + 50), 5, 9
    out = []
    for R1 in r1s:
        for off in offs:
            p1 = c - d * R1 + p * off
            for R2 in r2s:
                p2 = c + d * R2 + p * off * 0.45
                out.append([(np.clip(p1, 0, 512), h1),
                            (np.clip(p2, 0, 512), h2)])
    for sgn in (-1.0, 1.0):
        R = 55.0 if fine else 85.0
        p1 = c + p * sgn * R - d * 18.0
        p2 = c - p * sgn * R + d * 35.0
        out.append([(np.clip(p1, 0, 512), h1),
                    (np.clip(p2, 0, 512), h2)])
    out.append([(np.clip(agent, 0, 512), h1 + h2)])
    return out


def eval_legs(s, st, legs, band, err0):
    set_state(s, st)
    vals = []
    for point, nsteps in legs:
        for _ in range(nsteps):
            fast_step(s, point, s.n_sub)
        vals.append(phi(s._get_coverage(), band))
    st_end = state_of(s)
    sc = (0.55 * vals[-1] + 0.45 * max(vals)
          + 0.20 * (err0 - pose_err(st_end)))
    return sc


def plan(s, st, reward, use_grad=True, fine_on=True, refine=True,
         band=True, seed=0, cem_n=12, cem_iters=1, cem_sigma=12.0):
    gxy, gth, c0 = coverage_grad(s, st)
    fine = fine_on and reward >= FINE_AT
    prims = make_prims(st, gxy, gth, fine=fine, use_grad=use_grad)
    err0 = pose_err(st)
    scored = [(eval_legs(s, st, lg, band, err0), lg) for lg in prims]
    scored.sort(key=lambda x: -x[0])
    if refine:
        rng = np.random.default_rng(int(seed))
        sigma = float(cem_sigma)
        pool = scored[:3]
        for _it in range(int(cem_iters)):
            extra = []
            for _sc, lg in pool:
                for _j in range(int(cem_n)):
                    v = []
                    for point, nsteps in lg[:-1]:
                        q = (np.asarray(point, np.float64)
                             + rng.normal(0, sigma, size=2))
                        v.append((np.clip(q, 0, 512), nsteps))
                    v.append((lg[-1][0], lg[-1][1]))
                    extra.append((eval_legs(s, st, v, band, err0), v))
            pool = sorted(pool + extra, key=lambda x: -x[0])[:3]
            sigma *= 0.65
        scored = pool
    set_state(s, st)
    return scored[0][1], float(scored[0][0]), c0


def run(env, sim, seed, use_grad=True, fine_on=True, refine=True,
        band=True, park=True, restart=True, verbose=False,
        cem_n=12, cem_iters=1, cem_sigma=12.0):
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    queue = []
    hold = max_hold = 0
    max_r = r = 0.0
    official = success = False
    t_best, best_seen = 0, -1.0
    n_plan = n_restart = n_park = 0
    n_fine = 0
    curve = []
    plan_idx = 0

    for t in range(MAX_STEPS):
        st = state_of(u)
        if not queue:
            if park and r >= COV_TH and hold < HOLD_STEPS:
                v = st[:2] - st[2:4]
                if np.linalg.norm(v) < 1e-6:
                    v = np.array([1.0, 0.0])
                park_a = np.clip(st[2:4] + v / np.linalg.norm(v) * 190.0,
                                 0.0, 512.0)
                queue = [park_a] * (HOLD_STEPS + 2)
                n_park += 1
            else:
                legs, sc, c0 = plan(s, st, r, use_grad=use_grad,
                                    fine_on=fine_on, refine=refine,
                                    band=band, seed=seed * 1000 + plan_idx,
                                    cem_n=cem_n, cem_iters=cem_iters,
                                    cem_sigma=cem_sigma)
                plan_idx += 1
                n_plan += 1
                if r >= FINE_AT:
                    n_fine += 1
                queue = []
                for point, nsteps in legs:
                    queue.extend([point] * nsteps)
                if verbose and t % 40 == 0:
                    print(f"    t={t:3d} r={r:.3f} cov={c0:.3f} "
                          f"score={sc:.3f} fine={n_fine}", flush=True)
        a = queue.pop(0)
        obs, r, term, trunc, info = env.step(np.clip(a, 0, 512).astype(np.float32))
        curve.append(round(float(r), 4))
        max_r = max(max_r, float(r))
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best = max_r, t
        if restart and r < COV_TH and (t - t_best) >= 45 and not queue:
            al = float(rng.uniform(0, 2 * np.pi))
            esc = np.clip(st[2:4] + 150 * np.array([np.cos(al), np.sin(al)]),
                          0.0, 512.0)
            queue = [esc] * 14
            t_best, n_restart = t, n_restart + 1
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_r, 4), final_coverage=round(float(r), 4),
                max_hold=int(max_hold), official_success=bool(official),
                n_plans=n_plan, n_restarts=n_restart, n_parks=n_park,
                n_fine_plans=n_fine,
                reached_090=bool(max_r >= COV_TH), cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--no-grad", action="store_true")
    ap.add_argument("--no-fine", action="store_true")
    ap.add_argument("--no-refine", action="store_true")
    ap.add_argument("--no-band", action="store_true")
    ap.add_argument("--no-sfc", action="store_true")
    ap.add_argument("--cem-n", type=int, default=12)
    ap.add_argument("--cem-iters", type=int, default=1)
    ap.add_argument("--cem-sigma", type=float, default=12.0)
    ap.add_argument("--label", default="ACG")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    b71.SFC_ON = not args.no_sfc
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, sd, use_grad=not args.no_grad,
                  fine_on=not args.no_fine, refine=not args.no_refine,
                  band=not args.no_band, verbose=args.verbose,
                  cem_n=args.cem_n, cem_iters=args.cem_iters,
                  cem_sigma=args.cem_sigma)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} fine={row['n_fine_plans']} "
              f"{time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.11", script="scripts/72_pusht_acg.py",
               label=args.label,
               kind="DEV-only privileged-state teacher upper bound",
               config=dict(sfc=not args.no_sfc, grad=not args.no_grad,
                           fine=not args.no_fine, refine=not args.no_refine,
                           band=not args.no_band, cem_n=args.cem_n,
                           cem_iters=args.cem_iters, cem_sigma=args.cem_sigma),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v311_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"=== {args.label} {ns}/{len(rows)} reached090={n090} "
          f"mmr={out['mean_max_reward']} elapsed={out['elapsed_s']}s "
          f"-> {path} ===", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
