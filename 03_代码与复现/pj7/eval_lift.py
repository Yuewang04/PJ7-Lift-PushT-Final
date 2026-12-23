#!/usr/bin/env python3
"""Live MuJoCo closed-loop evaluation for Lift (v456 20/20 & pure-RGB CoordConv-ACT v3 4-color)."""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import time
from collections import deque
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import torch

from .config import (
    CHUNK_LEN,
    CKPT_LIFT_COORDCONV,
    CKPT_LIFT_V456,
    COLOR_MAP,
    COLOR_UNSEEN_SEEDS_50,
    LIFT_TEST_SEEDS,
    MAX_STEPS,
)
from .envs import get_proprio_state, lift_metrics, make_lift_env, set_cube_color, set_seed
from .models import load_act_checkpoint
from .vision import CalLatchTracker, CalStaticTrackerV3, dual_cam_6ch, dual_cam_coord_8ch, single_cam_3ch

_WORKER = {}


def _init_worker(ckpt_path: str, mode: str, color_name: str, device_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    model, norm, cfg = load_act_checkpoint(ckpt_path, dev)
    img_ch = int(cfg.get("img_channels", 8 if mode == "coordconv" else 6))
    st_key = cfg.get("state_key", "")
    dual_cam = (mode == "coordconv") or (img_ch > 3)
    tracker = CalLatchTracker() if (mode == "call" or st_key == "obs/state_call") else CalStaticTrackerV3()
    _WORKER.update(
        model=model,
        norm=norm,
        cfg=cfg,
        device=dev,
        mode=mode,
        img_ch=img_ch,
        dual_cam=dual_cam,
        rgba=COLOR_MAP[color_name],
        env=make_lift_env(dual_cam=dual_cam),
        tracker=tracker,
    )


def _rollout(seed: int) -> dict:
    model, norm, dev = _WORKER["model"], _WORKER["norm"], _WORKER["device"]
    mode, rgba, env, tracker = _WORKER["mode"], _WORKER["rgba"], _WORKER["env"], _WORKER["tracker"]

    set_seed(env, seed)
    obs = env.reset()
    if rgba is not None:
        set_cube_color(env, rgba)
        obs = env._get_observations(force_update=True)
    tracker.reset()

    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    te_buf = deque(maxlen=12)

    for t in range(MAX_STEPS):
        if mode == "coordconv":
            img = dual_cam_coord_8ch(obs)
            st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te_buf.append((t, ch))
            acts_k, ws_k = [], []
            for st_t, c in te_buf:
                idx = t - st_t
                if 0 <= idx < CHUNK_LEN:
                    acts_k.append(c[idx])
                    ws_k.append(math.exp(-0.025 * idx))
            ws = np.asarray(ws_k, dtype=np.float32)
            ws /= ws.sum()
            a = (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)
        else:
            cfg = _WORKER.get("cfg", {})
            img = single_cam_3ch(obs) if _WORKER.get("img_ch", 6) == 3 else dual_cam_6ch(obs)
            st_key = cfg.get("state_key", "")
            if mode == "aug" or st_key == "obs/state_aug":
                raw_st = np.concatenate([get_proprio_state(obs), np.asarray(obs["gripper_to_cube_pos"], dtype=np.float32).ravel()])
            elif cfg.get("state_dim") == 16 or st_key == "obs/state":
                raw_st = get_proprio_state(obs)
            else:
                raw_st = tracker.state(obs)
            st = (raw_st - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            a = pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"]

        a = np.clip(np.asarray(a, dtype=np.float32), -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, lift, _ = lift_metrics(obs, cube0_z, hold)
        max_lift = max(max_lift, lift)
        max_hold = max(max_hold, hold)
        if success:
            break

    return {
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps),
        "max_lift": round(float(max_lift), 4),
        "max_hold": int(max_hold),
    }


def evaluate_lift(mode: str, seeds: list[int], color: str = "red", ckpt: Path | None = None,
                  workers: int = 4, device: str = "cpu") -> dict:
    if mode in ("call", "aug") and ckpt is None:
        raise ValueError(f"--ckpt is required when mode={mode!r}")
    ckpt_path = ckpt or (CKPT_LIFT_COORDCONV if mode == "coordconv" else CKPT_LIFT_V456)
    t0 = time.time()
    if workers <= 1:
        _init_worker(str(ckpt_path), mode, color, device)
        rows = []
        for idx, s in enumerate(seeds):
            if idx > 0 and idx % 5 == 0:
                _WORKER["env"].close()
                _WORKER["env"] = None
                gc.collect()
                _WORKER["env"] = make_lift_env(dual_cam=_WORKER.get("dual_cam", True))
            rows.append(_rollout(s))
            gc.collect()
        _WORKER["env"].close()
        _WORKER["env"] = None
        gc.collect()
    else:
        with get_context("spawn").Pool(workers, initializer=_init_worker, initargs=(str(ckpt_path), mode, color, device)) as pool:
            rows = pool.map(_rollout, seeds)

    n_ok = sum(1 for r in rows if r["success"])
    succ_steps = [r["steps"] for r in rows if r["success"]]
    return {
        "mode": mode,
        "color": color,
        "ckpt": str(ckpt_path),
        "n_ok": n_ok,
        "n_total": len(rows),
        "success_rate": round(n_ok / max(len(rows), 1), 4),
        "mean_steps_succ": round(float(np.mean(succ_steps)), 2) if succ_steps else None,
        "elapsed_sec": round(time.time() - t0, 2),
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser(description="Live MuJoCo closed-loop evaluation for Lift.")
    ap.add_argument("--mode", choices=["v456", "coordconv", "call", "aug"], default="v456")
    ap.add_argument("--ckpt", default="")
    ap.add_argument("--colors", default="red")
    ap.add_argument("--seed0", type=int, default=-1)
    ap.add_argument("--n", type=int, default=-1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if args.seed0 >= 0:
        seeds = list(range(args.seed0, args.seed0 + (args.n if args.n > 0 else 20)))
    elif args.mode in ("call", "aug"):
        e2_seeds = list(range(9500, 9520))
        seeds = e2_seeds[: args.n] if args.n > 0 else e2_seeds
    elif args.mode == "v456":
        seeds = LIFT_TEST_SEEDS[: args.n] if args.n > 0 else LIFT_TEST_SEEDS
    else:
        seeds = COLOR_UNSEEN_SEEDS_50[: args.n] if args.n > 0 else COLOR_UNSEEN_SEEDS_50

    colors = [c.strip() for c in args.colors.split(",") if c.strip()]
    ckpt = Path(args.ckpt) if args.ckpt else None
    results = {}
    for c in colors:
        res = evaluate_lift(args.mode, seeds, color=c, ckpt=ckpt, workers=args.workers, device=args.device)
        results[c] = res
        print(
            f"[LIVE Lift:{args.mode} color={c}] {res['n_ok']}/{res['n_total']} "
            f"({res['success_rate'] * 100:.1f}%) mean_steps={res['mean_steps_succ']} ({res['elapsed_sec']}s)",
            flush=True,
        )
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
