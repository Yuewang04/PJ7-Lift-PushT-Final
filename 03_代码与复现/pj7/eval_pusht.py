#!/usr/bin/env python3
"""Live MuJoCo closed-loop evaluation for PushT (v448 19/20 & VisPushTNet zero-reset brake)."""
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

from .config import CKPT_PUSHT_V448, CKPT_PUSHT_VIS_BRAKE, MAX_STEPS, PUSHT_TEST_SEEDS
from .envs import get_proprio_state, make_pusht_env, pusht_metrics, set_seed
from .models import load_act_checkpoint, load_vis_pusht_net
from .vision import dual_cam_coord_8ch

_WORKER = {}


def _av_chw(obs: dict) -> np.ndarray:
    return np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0


def _stack_av(buf: deque) -> np.ndarray:
    frames = list(buf)
    while len(frames) < 2:
        frames.insert(0, frames[0])
    return np.ascontiguousarray(np.concatenate(frames, axis=0))


def _init_worker(ckpt_path: str, vis_ckpt_path: str, mode: str, replan: int, device_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    model, norm, _ = load_act_checkpoint(ckpt_path, dev)
    vnet, vst_mean, vst_std = (None, None, None)
    if mode == "vis_brake":
        vnet, vst_mean, vst_std = load_vis_pusht_net(vis_ckpt_path, dev)
    _WORKER.update(
        model=model,
        norm=norm,
        vnet=vnet,
        vst_mean=vst_mean,
        vst_std=vst_std,
        device=dev,
        mode=mode,
        replan=replan,
        env=make_pusht_env(dual_cam=True),
    )


def _vis_estimate(obs: dict, st: np.ndarray):
    dev = _WORKER["device"]
    im8 = torch.from_numpy(dual_cam_coord_8ch(obs)).unsqueeze(0).to(dev)
    sn = torch.from_numpy((st - _WORKER["vst_mean"]) / _WORKER["vst_std"]).unsqueeze(0).to(dev)
    with torch.no_grad():
        p = _WORKER["vnet"](im8, sn)[0].cpu().numpy()
    dx, dy, sy, cy, pcov = float(p[0]), float(p[1]), float(p[2]), float(p[3]), float(p[4])
    pdist = math.hypot(dx, dy)
    pang = abs(math.atan2(sy, cy))
    cov_geom = max(0.0, 1.0 - pdist / 0.12) * max(0.0, 1.0 - pang / 1.57)
    return pdist, pang, 0.5 * pcov + 0.5 * cov_geom


def _rollout(seed: int) -> dict:
    model, norm, dev = _WORKER["model"], _WORKER["norm"], _WORKER["device"]
    mode, replan, env = _WORKER["mode"], _WORKER["replan"], _WORKER["env"]

    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=2)
    pred = None
    hold = 0
    max_cov = 0.0
    success = False
    steps = 0
    consec_brake = 0
    brake_cooldown = 0
    braked_steps = 0

    for t in range(MAX_STEPS):
        st = get_proprio_state(obs)
        buf.append(_av_chw(obs))
        if brake_cooldown > 0:
            brake_cooldown -= 1

        use_brake = False
        if mode == "vis_brake" and brake_cooldown == 0:
            pdist, pang, pcov = _vis_estimate(obs, st)
            use_brake = (pcov >= 0.882 and pdist <= 0.0195 and pang <= 0.195)

        if use_brake:
            a = np.array([0.0, 0.0, 0.55, 0.0, 0.0, 0.0, 1.0], dtype=np.float32)
            braked_steps += 1
            consec_brake += 1
            if consec_brake >= 11:
                consec_brake = 0
                brake_cooldown = 25
        else:
            consec_brake = 0
            if pred is None or (t % replan == 0):
                sn = (st - norm["state_mean"]) / norm["state_std"]
                im6 = _stack_av(buf)
                with torch.no_grad():
                    p, _ = model(
                        torch.from_numpy(im6).float().unsqueeze(0).to(dev),
                        torch.from_numpy(sn).float().unsqueeze(0).to(dev),
                        training=False,
                    )
                pred = p[0].cpu().numpy()
            a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
            a = np.clip(np.asarray(a, dtype=np.float32), -1.0, 1.0)

        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, cov, dist, ang = pusht_metrics(env, hold)
        max_cov = max(max_cov, cov)
        if success:
            break

    cov, dist, ang = env.coverage()
    return {
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps),
        "max_cov": round(float(max_cov), 4),
        "final_cov": round(float(cov), 4),
        "final_dist": round(float(dist), 4),
        "final_ang": round(float(ang), 4),
        "braked_steps": int(braked_steps),
    }


def evaluate_pusht(mode: str, seeds: list[int], replan: int = 1, ckpt: Path | None = None,
                   vis_ckpt: Path | None = None, workers: int = 4, device: str = "cpu") -> dict:
    ckpt_path = ckpt or CKPT_PUSHT_V448
    vis_path = vis_ckpt or CKPT_PUSHT_VIS_BRAKE
    t0 = time.time()
    if workers <= 1:
        _init_worker(str(ckpt_path), str(vis_path), mode, replan, device)
        rows = []
        for idx, s in enumerate(seeds):
            if idx > 0 and idx % 5 == 0:
                _WORKER["env"].close()
                _WORKER["env"] = None
                gc.collect()
                _WORKER["env"] = make_pusht_env(dual_cam=True)
            rows.append(_rollout(s))
            gc.collect()
        _WORKER["env"].close()
        _WORKER["env"] = None
        gc.collect()
    else:
        with get_context("spawn").Pool(workers, initializer=_init_worker, initargs=(str(ckpt_path), str(vis_path), mode, replan, device)) as pool:
            rows = pool.map(_rollout, seeds)

    n_ok = sum(1 for r in rows if r["success"])
    succ_steps = [r["steps"] for r in rows if r["success"]]
    return {
        "mode": mode,
        "replan": replan,
        "ckpt": str(ckpt_path),
        "n_ok": n_ok,
        "n_total": len(rows),
        "success_rate": round(n_ok / max(len(rows), 1), 4),
        "mean_steps_succ": round(float(np.mean(succ_steps)), 2) if succ_steps else None,
        "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows])), 4),
        "elapsed_sec": round(time.time() - t0, 2),
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser(description="Live MuJoCo closed-loop evaluation for PushT.")
    ap.add_argument("--mode", choices=["v448", "vis_brake"], default="v448")
    ap.add_argument("--replan", type=int, default=1)
    ap.add_argument("--seed0", type=int, default=-1)
    ap.add_argument("--n", type=int, default=-1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if args.seed0 >= 0:
        seeds = list(range(args.seed0, args.seed0 + (args.n if args.n > 0 else 20)))
    else:
        seeds = PUSHT_TEST_SEEDS[: args.n] if args.n > 0 else PUSHT_TEST_SEEDS

    res = evaluate_pusht(args.mode, seeds, replan=args.replan, workers=args.workers, device=args.device)
    print(
        f"[LIVE PushT:{args.mode} R={args.replan}] {res['n_ok']}/{res['n_total']} "
        f"({res['success_rate'] * 100:.1f}%) mean_steps={res['mean_steps_succ']} "
        f"mean_max_cov={res['mean_max_cov']:.4f} ({res['elapsed_sec']}s)",
        flush=True,
    )
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
