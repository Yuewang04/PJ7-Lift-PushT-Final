"""74 · DCF-V — Vision-state DCF (no privileged simulator state).

73 (DCF) is a PRIVILEGED-STATE TEACHER: its counterfactual branch copies the
exact block pose and velocities from env.unwrapped.  It is a valid upper bound
but cannot be called a deployable policy.  This script removes that privilege.

Only RGB(96x96) + agent_pos + the scalar step reward are used:
  * T centroid  : second-moment of the v3.7-validated T colour mask (53).
  * agent pos   : obs['agent_pos'] (exact, part of the observation).
  * T angle     : second-moment principal axis is defined only modulo pi and
                  has a fixed pi/2 offset vs block.angle (52).  We enumerate
                  the four admissible angles and DISAMBIGUATE them with the
                  observed scalar reward: for each candidate, set the branch
                  state and compute the analytic coverage, then keep the angle
                  whose coverage best matches 0.95 * observed_reward.
                  This is the first use of the reward channel for SE(2)
                  disambiguation in PJ7.
  * velocities  : unobservable -> zeros (declared approximation).

The policy still uses a SECOND simulator instance for counterfactual rollout
(model-based planning), but never reads the live env's ground-truth state.
Its state-estimation error is measured OFFLINE against the true pose for
diagnostics only; that diagnostic never enters the action computation.

Same criterion, same 300 steps, same DEV seeds as 73.  DEV only.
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
DEV_SEEDS = list(range(15000, 15060))
SUCCESS_COVERAGE = 0.95


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b71 = load("b71", "71_pusht_sfc_bacs.py")
b73 = load("b73", "73_pusht_dcf.py")
b75 = load("b75", "75_pusht_visual_se2_cal.py")
set_state, fast_step = b71.set_state, b71.fast_step
phi, pose_err, wrap = b71.phi, b71.pose_err, b71.wrap
cem_fit, actions_of, get_chunk, build = (
    b73.cem_fit, b73.actions_of, b73.get_chunk, b73.build)
L, NSEG, EXEC = b73.L, b73.NSEG, b73.EXEC
CAL_PATH = os.path.join(PDIR, "v311_visual_se2_cal.json")
with open(CAL_PATH, encoding="utf-8") as _f:
    _cal = json.load(_f)
BIAS = float(_cal["model"]["theta_bias_mod_pi_rad"])
COG_D = np.asarray(_cal["model"]["cog_offset_body_frame"], np.float64)


def rot(th):
    return np.array([[np.cos(th), -np.sin(th)],
                     [np.sin(th), np.cos(th)]])


def vision_state(sim, im, agent, r_obs=None, flip=0,
                 diagnose_pose=None, prev=None, use_vel=False):
    """Frozen offline SE(2) calibration + scalar-reward pi disambiguation.

    No live simulator state is read.  Only the 96x96 RGB, agent_pos and the
    observed scalar reward are used; velocities are the declared zero
    approximation.
    """
    vp = b75.visual_pose(np.asarray(im, np.uint8))
    if vp is None:
        c_vis, p = np.array([256.0, 256.0]), 0.0
    else:
        c_vis, p = np.array([vp[0], vp[1]]), float(vp[2])
    cands = [float(wrap(p + BIAS)), float(wrap(p + BIAS + np.pi))]
    if r_obs is not None:
        target = float(r_obs) * SUCCESS_COVERAGE
        errs = []
        for th in cands:
            pc = c_vis + rot(th) @ COG_D
            q = np.array([float(agent[0]), float(agent[1]),
                          float(pc[0]), float(pc[1]), th,
                          0, 0, 0, 0, 0], np.float64)
            set_state(sim, q)
            errs.append(abs(float(sim._get_coverage()) - target))
        # Only switch the pi branch when the reward channel is INFORMATIVE;
        # otherwise carry the previous orientation (the T cannot flip by pi
        # in one control step).
        if abs(errs[0] - errs[1]) > 1e-4:
            flip = 0 if errs[0] < errs[1] else 1
    theta = cands[int(flip)]
    pc = c_vis + rot(theta) @ COG_D
    st = np.array([float(agent[0]), float(agent[1]),
                   float(pc[0]), float(pc[1]), theta,
                   0, 0, 0, 0, 0], np.float64)
    # Velocities are unobservable in a single frame, but ESTIMABLE from two
    # consecutive vision states.  One env.step advances 10 physics substeps
    # of dt=0.01, i.e. 0.1 simulated seconds.  Declared explicitly as an
    # approximation; --no-vel reproduces the zero-velocity control.
    if use_vel and prev is not None and int(prev["flip"]) == int(flip):
        dt = 0.1
        st[5:7] = np.clip((np.asarray(agent) - prev["agent"]) / dt,
                          -1500.0, 1500.0)
        st[7:9] = np.clip((pc - prev["pc"]) / dt, -800.0, 800.0)
        st[9] = float(np.clip(wrap(theta - prev["theta"]) / dt,
                              -15.0, 15.0))
    set_state(sim, st)
    diag = None
    if diagnose_pose is not None:
        diag = dict(centroid_error_px=round(float(np.linalg.norm(
            pc - np.asarray(diagnose_pose[:2]))), 2),
            angle_error_rad=round(abs(float(wrap(
                theta - float(diagnose_pose[2])))), 4))
    return st, theta, int(flip), diag, pc, np.asarray(agent, np.float64)


def run(env, sim, B, seed, band=True, park=True, restart=True,
        cem=True, n=24, iters=2, sigma=22.0, diagnose=False,
        use_vel=False, verbose=False):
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
    fits, diag_all, curve = [], [], []
    flip = 0
    prev = None

    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        true_pose = None
        if diagnose:                       # offline diagnostic ONLY
            true_pose = np.array([u.block.position.x, u.block.position.y,
                                  u.block.angle])
        st, theta_now, flip, diag, pc_now, agent_now = vision_state(
            s, im, agent, r_obs=r_obs, flip=flip,
            diagnose_pose=true_pose, prev=prev, use_vel=use_vel)
        prev = dict(pc=pc_now.copy(), agent=agent_now.copy(),
                    theta=float(theta_now), flip=int(flip))
        if diag is not None:
            diag_all.append(diag)

        if park and r >= COV_TH and hold < HOLD_STEPS:
            v = st[:2] - st[2:4]
            if np.linalg.norm(v) < 1e-6:
                v = np.array([1.0, 0.0])
            park_a = np.clip(st[2:4] + v / np.linalg.norm(v) * 190.0,
                             0.0, 512.0)
            queue = [park_a] * (HOLD_STEPS + 3)
            n_park += 1
        elif not queue:
            idx, seq = get_chunk(B, obs, L)
            if cem:
                delta, sc = cem_fit(s, st, seq, band=band, n=n, iters=iters,
                                    sigma=sigma, seed=seed * 997 + n_plan)
                fits.append(round(float(np.linalg.norm(delta)), 2))
            else:
                delta, sc = np.zeros(2 * NSEG), float("nan")
            queue = actions_of(seq, delta)[:EXEC]
            n_plan += 1
            if verbose and t % 40 == 0:
                print(f"    t={t:3d} r={r:.3f} idx={idx} score={sc:.3f}",
                      flush=True)

        a = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(np.clip(a, 0, 512).astype(np.float32))
        r_obs = float(r)
        curve.append(round(r_obs, 4))
        max_r = max(max_r, r_obs)
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r_obs >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best = max_r, t
        if restart and r_obs < COV_TH and (t - t_best) >= 55:
            al = float(rng.uniform(0, 2 * np.pi))
            esc = np.clip(st[2:4] + 150 * np.array([np.cos(al), np.sin(al)]),
                          0.0, 512.0)
            queue = [esc] * 16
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
                mean_fit=round(float(np.mean(fits)), 2) if fits else 0.0,
                reached_090=bool(max_r >= COV_TH),
                mean_centroid_error_px=round(float(np.mean(
                    [d["centroid_error_px"] for d in diag_all])), 2)
                if diag_all else None,
                mean_angle_error_rad=round(float(np.mean(
                    [d["angle_error_rad"] for d in diag_all])), 4)
                if diag_all else None,
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--no-cem", action="store_true")
    ap.add_argument("--no-band", action="store_true")
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--vel", action="store_true",
                    help="estimate velocities from consecutive vision states")
    ap.add_argument("--cem-n", type=int, default=24)
    ap.add_argument("--cem-iters", type=int, default=2)
    ap.add_argument("--cem-sigma", type=float, default=22.0)
    ap.add_argument("--label", default="DCF_V")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    b71.SFC_ON = True
    b73.b71.SFC_ON = True
    t0 = time.time()
    B = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, B, sd, cem=not args.no_cem,
                  band=not args.no_band, park=not args.no_park,
                  n=args.cem_n, iters=args.cem_iters, sigma=args.cem_sigma,
                  diagnose=args.diagnose, use_vel=args.vel,
                  verbose=args.verbose)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"maxr={row['max_coverage']:.3f} hold={row['max_hold']} "
              f"angerr={row['mean_angle_error_rad']} "
              f"{time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.11", script="scripts/74_pusht_dcf_vision.py",
               label=args.label,
               kind="DEV-only VISION-STATE policy (no privileged live state)",
               reads="96x96 RGB + agent_pos + scalar reward; uses a SECOND "
                     "simulator instance for model-based planning",
               config=dict(cem=not args.no_cem, band=not args.no_band,
                           park=not args.no_park, vel=bool(args.vel),
                           cem_n=args.cem_n,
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
