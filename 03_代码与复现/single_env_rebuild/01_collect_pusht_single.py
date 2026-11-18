#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collect successful PushT demos in the SAME robosuite/MuJoCo environment."""
import os, sys, json, time, argparse
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np, h5py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_single import (make_pusht_env, set_seed, get_state, DEMO_DIR,
                           DEMO_SEED0, MAX_STEPS, ACT_DIM)
from pusht_policy import ScriptedPushT

OUT_DEFAULT = "/personal/wy/13_PJ7_Lift_ACT/single_env_rebuild/pusht_demos.hdf5"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--max-attempts", type=int, default=120)
    ap.add_argument("--seed0", type=int, default=5000)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()
    env = make_pusht_env()
    pol = ScriptedPushT(verbose=args.probe)
    rec = {"args": vars(args), "success": [], "fail": []}
    n_ok = 0
    t0 = time.time()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with h5py.File(args.out, "w") as f:
        dg = f.create_group("data")
        for attempt in range(args.max_attempts):
            if n_ok >= args.n: break
            seed = args.seed0 + attempt
            set_seed(env, seed)
            pol.reset()
            obs = env.reset()
            imgs, states, acts = [], [], []
            cov_best = 0.0
            for t in range(MAX_STEPS):
                imgs.append(np.asarray(obs["agentview_image"], dtype=np.uint8))
                states.append(get_state(obs).astype(np.float32))
                a = pol.act(obs, env)
                acts.append(a.astype(np.float32))
                obs, r, done, info = env.step(a)
                cov, dist, ang = env.coverage()
                cov_best = max(cov_best, cov)
            ok = bool(env._check_success())
            (rec["success"] if ok else rec["fail"]).append(
                {"seed": seed, "steps": len(acts), "best_cov": cov_best,
                 "final_cov": env.coverage()[0]})
            if ok:
                g = dg.create_group("demo_%03d" % n_ok)
                g.create_dataset("obs/agentview_image", data=np.asarray(imgs, np.uint8))
                g.create_dataset("obs/state", data=np.asarray(states, np.float32))
                g.create_dataset("actions", data=np.asarray(acts, np.float32))
                g.attrs["seed"] = seed
                n_ok += 1
                print("OK %d/%d seed=%d best=%.3f" % (n_ok, args.n, seed, cov_best), flush=True)
            elif attempt % 10 == 0:
                print("attempt=%d seed=%d best=%.3f" % (attempt, seed, cov_best), flush=True)
    rec["n_ok"] = n_ok
    rec["elapsed"] = time.time() - t0
    json.dump(rec, open(args.out.replace(".hdf5", "_meta.json"), "w"), indent=1)
    print("COLLECT_DONE", n_ok, "elapsed", rec["elapsed"])
    env.close()

if __name__ == "__main__":
    main()
