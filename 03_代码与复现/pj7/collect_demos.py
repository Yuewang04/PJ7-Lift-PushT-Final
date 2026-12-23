#!/usr/bin/env python3
"""Collect successful Lift or PushT demonstrations in the unified robosuite/MuJoCo stack."""
from __future__ import annotations

import argparse
from pathlib import Path
import h5py
import numpy as np

from .config import MAX_STEPS
from .envs import get_proprio_state, lift_metrics, make_lift_env, make_pusht_env, pusht_metrics, set_seed
from .policies import ScriptedLift, ScriptedPushT
from .vision import CalStaticTrackerV3


def collect(task: str, n_demos: int, seed0: int, out_path: Path, max_attempts: int | None = None) -> dict:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    max_attempts = max_attempts or max(n_demos * 3, n_demos + 10)
    env = make_lift_env(dual_cam=True) if task == "lift" else make_pusht_env(dual_cam=True)
    tracker = CalStaticTrackerV3()
    n_ok = 0

    with h5py.File(str(out_path), "w") as f:
        f.create_group("data")
        for i in range(max_attempts):
            if n_ok >= n_demos:
                break
            seed = seed0 + i
            set_seed(env, seed)
            obs = env.reset()
            tracker.reset()
            if task == "lift":
                cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
                policy = ScriptedLift()
                policy.reset(cube0)
            else:
                cube0 = None
                policy = ScriptedPushT()
                policy.reset()

            av_imgs, wr_imgs, states, states_cal3, acts = [], [], [], [], []
            hold = 0
            success = False
            for _ in range(MAX_STEPS):
                av_imgs.append(np.asarray(obs["agentview_image"], dtype=np.uint8))
                wr_imgs.append(np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.uint8))
                states.append(get_proprio_state(obs))
                if task == "lift":
                    states_cal3.append(tracker.state(obs))
                a = policy.act(obs)
                acts.append(a)
                obs, _, _, _ = env.step(a)
                if task == "lift":
                    success, hold, _, _ = lift_metrics(obs, float(cube0[2]), hold)
                else:
                    success, hold, _, _, _ = pusht_metrics(env, hold)
                if success:
                    break

            if success:
                g = f.create_group(f"data/demo_{n_ok:03d}")
                g.create_dataset("obs/agentview_image", data=np.stack(av_imgs), compression="gzip", compression_opts=4)
                g.create_dataset("obs/wrist_image", data=np.stack(wr_imgs), compression="gzip", compression_opts=4)
                g.create_dataset("obs/state", data=np.stack(states))
                if task == "lift":
                    g.create_dataset("obs/state_cal3", data=np.stack(states_cal3))
                g.create_dataset("actions", data=np.stack(acts))
                g.attrs["seed"] = int(seed)
                g.attrs["length"] = len(acts)
                n_ok += 1
                print(f"[collect:{task}] demo_{n_ok - 1:03d} seed={seed} len={len(acts)} ({n_ok}/{n_demos})", flush=True)

    env.close()
    if n_ok < n_demos:
        raise RuntimeError(f"Only collected {n_ok}/{n_demos} successful {task} demos in {max_attempts} attempts.")
    return {"task": task, "n_demos": n_ok, "out": str(out_path)}


def main():
    ap = argparse.ArgumentParser(description="Collect Lift or PushT demonstrations.")
    ap.add_argument("--task", choices=["lift", "pusht"], required=True)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed0", type=int, default=5000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    collect(args.task, args.n, args.seed0, Path(args.out))


if __name__ == "__main__":
    main()
