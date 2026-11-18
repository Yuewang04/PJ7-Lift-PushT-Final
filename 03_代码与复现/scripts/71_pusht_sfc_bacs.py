"""71 · SFC-BACS — State-Fidelity-Corrected / Band-Aware Counterfactual Servoing.

Three falsifiable components, each with a SINGLE-VARIABLE ablation
-----------------------------------------------------------------
C1  SFC   : gym_pusht sets body.center_of_gravity=(0,45), so assigning
            body.angle AFTER body.position silently moves the CoG. Its own
            _set_state uses that legacy order; copying a live state back in
            the same order shifts the T a SECOND time.  Every historical
            counterfactual planner (41/48/51) therefore searched a WRONG
            simulator.  Fix: write angle first, CoG position last.  Verified
            in 70: branch/real reward max abs error 0.24379 -> 0.00000.

C2  PRIM  : a candidate is a two-LEG action primitive (approach point,
            push point) instead of one fixed target point.  Single-point
            rollouts cannot express "go around the T, then push it".

C3  BAND  : the objective is a termination-aware SATURATING band score
            phi(c)=min(c,0.94)-8*max(0,c-0.95), not coverage maximisation.
            gym_pusht terminates at coverage>0.95, so the course criterion
            (5 consecutive r>=0.90) can only be met by PARKING inside
            coverage in [0.855,0.95).  On reaching the band the controller
            actively WITHDRAWS the agent from contact.

Status: PRIVILEGED-STATE TEACHER / upper bound.  Reads block pose and
velocities from env.unwrapped and uses a second identical pymunk space for
counterfactual rollouts.  NEVER reported as a deployable vision-only policy;
the vision-only counterpart is 72 and its gap is reported explicitly.

DEV only.  No test / confirmation seed is evaluated here.
"""
import os
import sys
import json
import time
import argparse

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht
from pymunk import Vec2d

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
GOAL = np.array([256.0, 256.0])
GOAL_TH = np.pi / 4.0
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
SUCCESS_COVERAGE = 0.95
BAND_TOP = 0.94
DEV_SEEDS = list(range(15000, 15040))

SFC_ON = True


def state_of(u):
    a, b = u.agent, u.block
    return np.array([
        a.position.x, a.position.y, b.position.x, b.position.y, b.angle,
        a.velocity.x, a.velocity.y, b.velocity.x, b.velocity.y,
        b.angular_velocity], np.float64)


def set_state(u, s):
    if SFC_ON:
        u.agent.position = Vec2d(float(s[0]), float(s[1]))
        u.block.angle = float(s[4])                 # angle FIRST (corrected)
        u.block.position = Vec2d(float(s[2]), float(s[3]))
    else:
        u.agent.position = Vec2d(float(s[0]), float(s[1]))
        u.block.position = Vec2d(float(s[2]), float(s[3]))
        u.block.angle = float(s[4])                 # legacy buggy order
    u.agent.velocity = Vec2d(float(s[5]), float(s[6]))
    u.block.velocity = Vec2d(float(s[7]), float(s[8]))
    u.block.angular_velocity = float(s[9])


def fast_step(u, action, n_sub):
    kp, kv, dt = u.k_p, u.k_v, u.dt
    act = Vec2d(float(action[0]), float(action[1]))
    for _ in range(n_sub):
        acc = kp * (act - u.agent.position) + kv * (Vec2d(0, 0) - u.agent.velocity)
        u.agent.velocity += acc * dt
        u.space.step(dt)


def phi(c, band=True):
    if not band:
        return float(c)
    return min(float(c), BAND_TOP) - 8.0 * max(0.0, float(c) - SUCCESS_COVERAGE)


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def pose_err(st):
    c, th = st[2:4], st[4]
    return (float(np.linalg.norm(GOAL - c)) / 256.0
            + 1.2 * abs(wrap(GOAL_TH - th)) / np.pi)


def primitives(st, primitives_on=True):
    """Return a list of action legs; each leg is a (point, n_steps) pair."""
    c, agent = st[2:4], st[:2]
    d = GOAL - c
    n = float(np.linalg.norm(d))
    if n < 5.0:
        d = np.array([np.cos(st[4]), np.sin(st[4])])
    else:
        d = d / n
    p = np.array([-d[1], d[0]])
    out = []
    if primitives_on:
        for R1 in (70.0, 110.0):
            for off in (-60.0, -30.0, 0.0, 30.0, 60.0):
                p1 = c - d * R1 + p * off
                for R2 in (60.0, 100.0):
                    p2 = c + d * R2 + p * off * 0.5
                    out.append([(np.clip(p1, 0, 512), 6),
                                (np.clip(p2, 0, 512), 10)])
        # rotation primitives: tangential push on one arm of the T
        for sgn in (-1.0, 1.0):
            for R in (60.0, 95.0):
                p1 = c + p * sgn * R - d * 20.0
                p2 = c - p * sgn * R + d * 45.0
                out.append([(np.clip(p1, 0, 512), 6),
                            (np.clip(p2, 0, 512), 10)])
        out.append([(np.clip(agent, 0, 512), 16)])       # hold still
    else:
        # legacy single-point rollout, same total horizon (16 steps)
        for R in (36.0, 58.0, 85.0, 115.0):
            for j in range(8):
                al = 2.0 * np.pi * j / 8
                q = np.clip(c + R * np.array([np.cos(al), np.sin(al)]), 0, 512)
                out.append([(q, 16)])
        out.append([(np.clip(agent, 0, 512), 16)])
    return out


def plan(s, st, band=True, prim=True):
    n_sub = s.n_sub
    prims = primitives(st, prim)
    err0 = pose_err(st)
    best, best_legs = -1e18, prims[0]
    for legs in prims:
        set_state(s, st)
        vals = []
        for point, nsteps in legs:
            for _ in range(nsteps):
                fast_step(s, point, n_sub)
            vals.append(phi(s._get_coverage(), band))
        st_end = state_of(s)
        sc = (0.55 * vals[-1] + 0.45 * max(vals)
              + 0.30 * (err0 - pose_err(st_end))
              - 0.05 * float(np.linalg.norm(st_end[:2] - st[:2])) / 256.0)
        if sc > best:
            best, best_legs = sc, legs
    set_state(s, st)
    return best_legs, float(best)


def run(env, sim, seed, band=True, prim=True, park=True, restart=True,
        verbose=False):
    global SFC_ON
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
    curve = []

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
                legs, sc = plan(s, st, band=band, prim=prim)
                queue = []
                for point, nsteps in legs:
                    queue.extend([point] * nsteps)
                n_plan += 1
                if verbose and t % 40 == 0:
                    print(f"    t={t:3d} r={r:.3f} score={sc:.3f} "
                          f"plan={n_plan}", flush=True)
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
                reached_090=bool(max_r >= COV_TH), cov_curve=curve)


def main():
    global SFC_ON
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--no-sfc", action="store_true")
    ap.add_argument("--no-band", action="store_true")
    ap.add_argument("--no-prim", action="store_true")
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--label", default="SFC_BACS")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    SFC_ON = not args.no_sfc
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, sd, band=not args.no_band,
                  prim=not args.no_prim, park=not args.no_park,
                  verbose=args.verbose)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} park={row['n_parks']} "
              f"{time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.11", script="scripts/71_pusht_sfc_bacs.py",
               label=args.label,
               kind="DEV-only privileged-state teacher upper bound",
               config=dict(sfc=not args.no_sfc, band=not args.no_band,
                           primitives=not args.no_prim, park=not args.no_park),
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
