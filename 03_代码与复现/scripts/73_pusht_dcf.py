"""73 · DCF — Demonstration-Conditioned Counterfactual Fitting (v3.11).

Closes the loop opened by the v3.8 diagnosis
---------------------------------------------
v3.8 found that SR-H's absolute-action replay is systematically offset when
the retrieved demonstration frame's T pose differs from the live T pose.
v3.9 falsified agent-relative correction (DAR).  v3.10 tested a linear
centroid correction (OCVC-SR) and gained, but could not close the gap.
The missing ingredient was an EXACT counterfactual simulator: 70/71 proved
that every previous planner used a corrupted branch state (SFC bug), and that
correcting the CoG/angle write order makes branch==real to 0.00000.

DCF therefore does not synthesise long-horizon pushing from scratch (which
71/72 showed stalls at r~0.6-0.84).  It WARM-STARTS from a retrieved
32-step human demonstration chunk -- a complete, contact-rich push -- and
uses the exact counterfactual rollout only to FIT a small additive offset:

    a_i = clip(a_demo[idx+i] + delta_{segment(i)})

with 4 segments (8 real parameters).  A 2-round CEM optimises a
TERMINATION-AWARE DWELL objective (tail of phi(coverage)), not peak coverage.
Reaching r>=0.90 immediately CLEARS the pending action queue and withdraws
the agent from contact (fixing the queue-latency defect found in 72).

Single-variable controls: --no-cem (pure 32-step replay, same retrieval),
--no-sfc (historical corrupted branch), --no-band (coverage maximisation),
--no-park.  All DEV, no test / confirmation seed.

PRIVILEGED-STATE TEACHER (upper bound): exact branch state comes from
env.unwrapped.  Retrieval itself uses only RGB + agent_pos.  The gap to a
vision-only deployment is reported explicitly, never hidden.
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
L = 32
NSEG = 4
EXEC = L


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


b71 = load("b71", "71_pusht_sfc_bacs.py")
srh = load("srh58", "58_pusht_srh.py")
state_of, set_state, fast_step = (b71.state_of, b71.set_state, b71.fast_step)
pose_err, phi = b71.pose_err, b71.phi


def build():
    B = srh.build()
    return B


def get_chunk(B, obs, horizon=L):
    im = np.asarray(obs["pixels"], np.uint8)
    agent = np.asarray(obs["agent_pos"], np.float64)
    idx, idxs, ds = srh.retrieve(B, im, agent, k=1)
    end = min(int(idx) + horizon, int(B["ep_end"][idx]))
    seq = np.asarray(B["acts"][int(idx):end], np.float64).copy()
    if len(seq) < horizon:
        pad = np.repeat(seq[-1:], horizon - len(seq), axis=0)
        seq = np.concatenate([seq, pad], axis=0)
    return int(idx), seq[:horizon]


def cem_fit(s, st, seq, band=True, n=24, iters=2, sigma=22.0, seed=0):
    Lc = len(seq)
    seg = max(1, Lc // NSEG)
    rng = np.random.default_rng(int(seed))
    mu = np.zeros(2 * NSEG, np.float64)
    sig = float(sigma)
    err0 = pose_err(st)

    def roll(delta):
        set_state(s, st)
        vals = []
        for i, a in enumerate(seq):
            j = min(i // seg, NSEG - 1)
            aa = np.clip(np.asarray(a, np.float64)
                         + delta[2 * j:2 * j + 2], 0.0, 512.0)
            fast_step(s, aa, s.n_sub)
            if (i + 1) % 4 == 0 or i == Lc - 1:
                vals.append(phi(s._get_coverage(), band))
        st_end = state_of(s)
        tail = float(np.mean(vals[-3:]))
        sc = (0.45 * tail + 0.35 * vals[-1] + 0.20 * max(vals)
              + 0.20 * (err0 - pose_err(st_end)))
        return sc

    best, best_d = roll(mu), mu.copy()
    for _ in range(int(iters)):
        cand = [mu + rng.normal(0, sig, size=2 * NSEG) for _ in range(int(n))]
        scored = [(roll(d), d) for d in cand]
        scored.append((best, best_d))
        scored.sort(key=lambda x: -x[0])
        elite = scored[:4]
        if elite[0][0] > best:
            best, best_d = elite[0][0], elite[0][1]
        mu = np.mean([d for _, d in elite], axis=0)
        sig *= 0.6
    set_state(s, st)
    return best_d, float(best)


def actions_of(seq, delta):
    seg = max(1, len(seq) // NSEG)
    out = []
    for i, a in enumerate(seq):
        j = min(i // seg, NSEG - 1)
        out.append(np.clip(np.asarray(a, np.float64)
                           + delta[2 * j:2 * j + 2], 0.0, 512.0))
    return out


def run(env, sim, B, seed, cem=True, band=True, park=True, restart=True,
        n=24, iters=2, sigma=22.0, verbose=False):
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
    fits, curve = [], []

    for t in range(MAX_STEPS):
        st = state_of(u)
        # IMMEDIATE band dwell: clear whatever is queued, withdraw the agent.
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
                print(f"    t={t:3d} r={r:.3f} idx={idx} score={sc:.3f} "
                      f"plans={n_plan}", flush=True)

        a = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(np.clip(a, 0, 512).astype(np.float32))
        curve.append(round(float(r), 4))
        max_r = max(max_r, float(r))
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best = max_r, t
        if restart and r < COV_TH and (t - t_best) >= 55:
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
                reached_090=bool(max_r >= COV_TH), cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    ap.add_argument("--no-cem", action="store_true")
    ap.add_argument("--no-band", action="store_true")
    ap.add_argument("--no-park", action="store_true")
    ap.add_argument("--no-sfc", action="store_true")
    ap.add_argument("--cem-n", type=int, default=24)
    ap.add_argument("--cem-iters", type=int, default=2)
    ap.add_argument("--cem-sigma", type=float, default=22.0)
    ap.add_argument("--label", default="DCF")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    b71.SFC_ON = not args.no_sfc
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
                  verbose=args.verbose)
        rows.append(row)
        print(f"[{args.label}] seed={sd} {'OK ' if row['success'] else '-- '} "
              f"steps={row['steps']:3d} maxr={row['max_coverage']:.3f} "
              f"hold={row['max_hold']} park={row['n_parks']} "
              f"fit={row['mean_fit']} {time.time()-t1:.1f}s", flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    out = dict(version="v3.11", script="scripts/73_pusht_dcf.py",
               label=args.label,
               kind="DEV-only privileged-state teacher upper bound",
               config=dict(sfc=not args.no_sfc, cem=not args.no_cem,
                           band=not args.no_band, park=not args.no_park,
                           cem_n=args.cem_n, cem_iters=args.cem_iters,
                           cem_sigma=args.cem_sigma, horizon=L, exec=EXEC),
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
