#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v453p: HOLD-EXTENDED PushT demos (保持段示范).

Difference from collect_pusht_success_term.py: after the official criterion
has been held for 10 consecutive steps, instead of truncating, the teacher
runs a TAIL=30 step "hold segment" using a privileged contact-follow
controller (eef target follows the cube at the stage-1 push pose with a low
gain, so it maintains contact without adding net push force).  The student
only ever sees observations; the privilege is used exactly like the scripted
teacher's own cube_pos usage.  This is the single DOF of v453p: the demo
distribution now contains "how to stay in the success region", which the
success-termination pool never shows (v448's only failure seed 10005 entered
the region, max_cov 0.9001, but could not hold).

ADDITIVE only: the authoritative TERM120 pool is untouched.  Prefix
consistency vs TERM120 is asserted afterwards by v453p_prefix_check.py.
"""
import os, sys, json, time, argparse
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, h5py
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_single import make_pusht_env, set_seed, get_state, MAX_STEPS, PUSHT_HOLD_STEPS
from pusht_policy import ScriptedPushT, TARGET, PUSH_Z, ACT_DIM

TAIL = 30
GAIN_HOLD = 1.0


def hold_action(obs):
    """Privileged contact-follow: eef tracks the stage-1 push pose of the
    *current* cube position with a low gain -> constant contact, no net push."""
    cube = np.asarray(obs["cube_pos"], dtype=np.float64)
    d = TARGET[:2] - cube[:2]
    n = np.linalg.norm(d)
    d = d / n if n > 1e-6 else np.array([1.0, 0.0])
    tgt = cube + np.array([d[0] * 0.035, d[1] * 0.035, -PUSH_Z])
    eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
    a = np.zeros(ACT_DIM, dtype=np.float32)
    a[:3] = np.clip((tgt - eef) / 0.05 * GAIN_HOLD, -1.0, 1.0)
    a[6] = -1.0
    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--max-attempts", type=int, required=True)
    ap.add_argument("--seed0", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    env = make_pusht_env()
    pol = ScriptedPushT()
    rec = {"args": vars(args), "TAIL": TAIL, "GAIN_HOLD": GAIN_HOLD,
           "success": [], "fail": []}
    n_ok = 0
    t0 = time.time()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with h5py.File(args.out, "w") as f:
        dg = f.create_group("data")
        for attempt in range(args.max_attempts):
            if n_ok >= args.n:
                break
            seed = args.seed0 + attempt
            set_seed(env, seed)
            pol.reset()
            obs = env.reset()
            imgs, states, acts = [], [], []
            cov_best = 0.0; hold = 0; stop_t = None
            tail_done = 0
            for t in range(MAX_STEPS):
                imgs.append(np.asarray(obs["agentview_image"], dtype=np.uint8))
                states.append(get_state(obs).astype(np.float32))
                if stop_t is None:
                    a = pol.act(obs, env)
                else:
                    a = hold_action(obs)          # hold segment
                    tail_done += 1
                acts.append(a.astype(np.float32))
                obs, _, _, _ = env.step(a)
                cov, dist, ang = env.coverage()
                cov_best = max(cov_best, cov)
                if stop_t is None:
                    ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
                    hold = hold + 1 if ok else 0
                    if hold >= PUSHT_HOLD_STEPS:
                        stop_t = t + 1           # criterion met; begin tail
                elif tail_done >= TAIL:
                    break
            total = len(acts)
            ok = stop_t is not None
            final_cov = env.coverage()[0]
            (rec["success"] if ok else rec["fail"]).append(
                {"seed": seed, "stop_t": stop_t, "steps": total,
                 "tail": tail_done, "best_cov": cov_best,
                 "final_cov": final_cov,
                 "still_ok_at_end": bool(final_cov >= 0.85)})
            if ok:
                g = dg.create_group("demo_%03d" % n_ok)
                g.create_dataset("obs/agentview_image", data=np.asarray(imgs, np.uint8))
                g.create_dataset("obs/state", data=np.asarray(states, np.float32))
                g.create_dataset("actions", data=np.asarray(acts, np.float32))
                g.attrs["seed"] = seed
                g.attrs["stop_t"] = stop_t
                n_ok += 1
                print("OK %d/%d seed=%d len=%d tail=%d final_cov=%.3f" % (
                    n_ok, args.n, seed, total, tail_done, final_cov), flush=True)
            elif attempt % 10 == 0:
                print("attempt=%d seed=%d best=%.3f" % (attempt, seed, cov_best), flush=True)
    rec["n_ok"] = n_ok
    rec["elapsed"] = time.time() - t0
    rec["mean_len"] = float(np.mean([r["steps"] for r in rec["success"]])) if rec["success"] else 0.0
    rec["tail_final_ok"] = sum(1 for r in rec["success"] if r["still_ok_at_end"])
    json.dump(rec, open(args.out.replace(".hdf5", "_meta.json"), "w"), indent=1)
    print("COLLECT_DONE", n_ok, "elapsed", rec["elapsed"], "mean_len", rec["mean_len"],
          "tail_final_ok", rec["tail_final_ok"], "/", n_ok, flush=True)
    env.close()


if __name__ == "__main__":
    main()
