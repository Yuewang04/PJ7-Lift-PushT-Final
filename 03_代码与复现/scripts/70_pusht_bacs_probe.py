"""70 · BACS probe — Band-Aware Counterfactual Servoing (DEV probe, v3.11).

Falsifiable hypothesis
----------------------
Every PJ7 PushT method so far maximises coverage (or a pose-error surrogate).
That objective is WRONG for the course criterion: gym_pusht terminates as soon
as coverage > 0.95, so the only way to obtain 5 consecutive r>=0.90 steps is
to park the T inside the narrow band coverage in [0.855, 0.95).  Maximising
coverage actively pushes the block out of that band.

BACS replaces the objective with a termination-aware SATURATING band score

    phi(c) = min(c, 0.94) - 8 * max(0, c - 0.95)

and evaluates it with a SHORT-horizon counterfactual rollout in a separate,
identical physics instance (state copied exactly, including velocities).
It also PARKS by actively withdrawing the agent from contact, instead of
repeating the last action (which may still be touching the block).

Privileged-state teacher: reads block pose/velocities from the unwrapped env.
This is explicitly an UPPER-BOUND diagnostic, never reported as a deployable
vision-only policy.  A vision-only counterpart is developed in 71 if the
mechanism survives this probe.

This file is a PROBE: a handful of never-used DEV seeds, no test seed, no
confirmation claim.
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
COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
SUCCESS_COVERAGE = 0.95
BAND_TOP = 0.94
PROBE_SEEDS = list(range(15000, 15006))


def state_of(u):
    a, b = u.agent, u.block
    return np.array([
        a.position.x, a.position.y, b.position.x, b.position.y, b.angle,
        a.velocity.x, a.velocity.y, b.velocity.x, b.velocity.y,
        b.angular_velocity], np.float64)


def set_state(u, s):
    """State-fidelity-corrected branch restore.

    gym_pusht sets body.center_of_gravity = (0, 45); pymunk treats Body.position
    as the CoG WORLD position.  Setting body.angle AFTER body.position rotates
    the CoG around the body origin and SILENTLY MOVES body.position.  The
    environment's own _set_state does it in that (legacy) order, so a state
    read back from a live env is already the POST-rotation CoG position.
    Re-applying it in the same order shifts the block a second time, which is
    why every historical counterfactual planner (41/48/51) diverged from the
    real rollout.  Writing angle FIRST and the CoG position LAST makes the
    branch state identical to the live state (verified by _get_coverage()).
    """
    u.agent.position = Vec2d(float(s[0]), float(s[1]))
    u.block.angle = float(s[4])
    u.block.position = Vec2d(float(s[2]), float(s[3]))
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


def phi(c):
    return min(float(c), BAND_TOP) - 8.0 * max(0.0, float(c) - SUCCESS_COVERAGE)


def candidates(st, rad=(36, 58, 85, 115), nang=12):
    c, agent = st[2:4], st[:2]
    out = []
    for R in rad:
        for j in range(nang):
            al = 2.0 * np.pi * j / nang
            out.append(c + R * np.array([np.cos(al), np.sin(al)]))
    d = GOAL - c
    n = np.linalg.norm(d)
    if n > 1e-6:
        d = d / n
        p = np.array([-d[1], d[0]])
        for R in (55, 85):
            for off in (-40, 0, 40):
                out.append(c - d * R + p * off)
    out.append(agent.copy())                       # do nothing
    v = agent - c
    if np.linalg.norm(v) > 1e-6:
        out.append(c + v / np.linalg.norm(v) * 190.0)   # withdraw from contact
    return np.clip(np.asarray(out, np.float64), 0.0, 512.0)


def plan(u, st, H=6, rad=(36, 58, 85, 115), nang=12):
    n_sub = u.n_sub
    cands = candidates(st, rad=rad, nang=nang)
    best, best_a = -1e18, cands[0]
    half = max(1, H // 2)
    for a in cands:
        set_state(u, st)
        s_mid = 0.0
        for h in range(1, H + 1):
            fast_step(u, a, n_sub)
            if h == half:
                s_mid = phi(u._get_coverage())
        s_end = phi(u._get_coverage())
        score = 0.35 * s_mid + s_end
        if score > best:
            best, best_a = score, a
    set_state(u, st)
    return best_a, float(best)


def run(env, sim, seed, H=6, K=2, rad=(36, 58, 85, 115), nang=12,
        park=True, restart=True, verbose=False):
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)
    hold = max_hold = 0
    max_r = r = 0.0
    official = success = False
    t_best = 0
    best_seen = -1.0
    a = np.asarray(obs["agent_pos"], np.float64)
    park_left, esc_left, esc_a = 0, 0, None
    n_plan = n_restart = n_park = 0
    curve = []

    for t in range(MAX_STEPS):
        st = state_of(u)

        if park_left > 0:
            park_left -= 1
        elif esc_left > 0:
            a = esc_a
            esc_left -= 1
        elif (t % K) == 0:
            if park and r >= COV_TH and hold < HOLD_STEPS:
                v = st[:2] - st[2:4]
                if np.linalg.norm(v) < 1e-6:
                    v = np.array([1.0, 0.0])
                park_a = np.clip(st[2:4] + v / np.linalg.norm(v) * 190.0,
                                 0.0, 512.0)
                a = park_a
                park_left = HOLD_STEPS + 1
                n_park += 1
            else:
                a, _ = plan(s, st, H=H, rad=rad, nang=nang)
                n_plan += 1

        obs, r, term, trunc, info = env.step(np.clip(a, 0, 512).astype(np.float32))
        cov = float(info["coverage"])
        curve.append(round(float(r), 4))
        max_r = max(max_r, float(r))
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best = max_r, t
        if restart and r < COV_TH and (t - t_best) >= 30 and esc_left == 0:
            al = float(rng.uniform(0, 2 * np.pi))
            esc_a = np.clip(st[2:4] + 150 * np.array([np.cos(al), np.sin(al)]),
                            0.0, 512.0)
            esc_left, park_left, t_best, n_restart = 12, 0, t, n_restart + 1
        if verbose and t % 40 == 0:
            print(f"    t={t:3d} r={r:.3f} cov={cov:.3f} max={max_r:.3f} "
                  f"hold={hold} plan={n_plan} esc={n_restart}", flush=True)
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


def fidelity(env, sim, seed, H=6):
    """Branch prediction vs real execution, same state + same 6 actions."""
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    obs, _ = env.reset(seed=seed)
    st = state_of(u)
    rng = np.random.default_rng(seed + 777)
    acts = [np.clip(st[2:4] + rng.uniform(-90, 90, size=2), 0, 512)
            for _ in range(H)]
    set_state(s, st)
    pred = []
    for a in acts:
        fast_step(s, a, s.n_sub)
        pred.append(round(float(np.clip(s._get_coverage() / SUCCESS_COVERAGE,
                                        0, 1)), 5))
    real = []
    obs, _ = env.reset(seed=seed)
    for a in acts:
        obs, r, _, _, info = env.step(a.astype(np.float32))
        real.append(round(float(r), 5))
    return dict(seed=int(seed), predicted=pred, real=real,
                max_abs_error=round(float(np.max(np.abs(
                    np.array(pred) - np.array(real)))), 5))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=PROBE_SEEDS)
    ap.add_argument("--H", type=int, default=6)
    ap.add_argument("--K", type=int, default=2)
    ap.add_argument("--nang", type=int, default=12)
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=os.path.join(PDIR, "v311_bacs_probe.json"))
    args = ap.parse_args()
    t0 = time.time()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)          # build the second pymunk space (never stepped)
    fid = [fidelity(env, sim, s, H=args.H) for s in args.seeds[:2]]
    print("[fidelity]", json.dumps(fid), flush=True)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, sd, H=args.H, K=args.K, nang=args.nang,
                  park=not args.no_park, verbose=args.verbose)
        rows.append(row)
        print(f"[bacs] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} park={row['n_parks']} "
              f"esc={row['n_restarts']} {time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.11-probe", script="scripts/70_pusht_bacs_probe.py",
               kind="DEV probe, privileged-state upper bound, NOT deployable",
               hypothesis="termination-aware band score + short counterfactual "
                          "horizon + active contact withdrawal beat "
                          "coverage-maximising planners",
               args=vars(args), fidelity=fid, rows=rows,
               n_success=ns, n=len(rows), n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               elapsed_s=round(time.time() - t0, 1))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"=== BACS probe {ns}/{len(rows)} reached090={n090} "
          f"mmr={out['mean_max_reward']} elapsed={out['elapsed_s']}s ===",
          flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        traceback.print_exc()
