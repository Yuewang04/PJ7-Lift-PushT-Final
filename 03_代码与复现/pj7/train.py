#!/usr/bin/env python3
"""Train ACT / CoordConv-ACT from scratch (zero external pretraining)."""
from __future__ import annotations

import argparse
import copy
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .config import ACT_DIM, CAM_SIZE, CHUNK_LEN
from .models import ACT
from .vision import COORD2_NP, apply_lambertian_aug_v3


def load_episodes(demo_path: Path, task: str, n_demos: int, state_key: str = ""):
    import h5py

    eps = []
    with h5py.File(str(demo_path), "r") as f:
        keys = sorted(f["data"].keys())[:n_demos]
        for k in keys:
            g = f["data"][k]
            av = np.asarray(g["obs/agentview_image"][:], dtype=np.uint8).transpose(0, 3, 1, 2)
            wr = np.asarray(g["obs/wrist_image"][:], dtype=np.uint8).transpose(0, 3, 1, 2) if "obs/wrist_image" in g else None
            if state_key:
                if state_key not in g:
                    avail = ["obs/" + ok for ok in sorted(g["obs"].keys())] if "obs" in g else sorted(g.keys())
                    raise KeyError(f"State key {state_key!r} not found in {demo_path}:{k}; available: {avail}")
                st_key = state_key
            else:
                st_key = "obs/state_cal3" if (task == "lift_v456" and "obs/state_cal3" in g) else "obs/state"
            eps.append({
                "av": av,
                "wr": wr,
                "states": np.asarray(g[st_key][:], dtype=np.float32),
                "acts": np.asarray(g["actions"][:], dtype=np.float32),
                "state_key": st_key,
            })
    return eps


def compute_norm(eps):
    st = np.concatenate([e["states"] for e in eps], axis=0)
    ac = np.concatenate([e["acts"] for e in eps], axis=0)
    return {
        "state_mean": st.mean(axis=0).astype(np.float32),
        "state_std": np.maximum(st.std(axis=0), 1e-3).astype(np.float32),
        "act_mean": ac.mean(axis=0).astype(np.float32),
        "act_std": np.maximum(ac.std(axis=0), 1e-3).astype(np.float32),
    }


def _apply_img_aug(im: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    im = np.clip(im * float(rng.uniform(0.85, 1.15)) + float(rng.uniform(-0.06, 0.06)), 0.0, 1.0)
    dy, dx = int(rng.integers(-3, 4)), int(rng.integers(-3, 4))
    if dy or dx:
        sh = np.zeros_like(im)
        ys0, ys1 = max(0, dy), min(CAM_SIZE, CAM_SIZE + dy)
        xs0, xs1 = max(0, dx), min(CAM_SIZE, CAM_SIZE + dx)
        yd0, xd0 = max(0, -dy), max(0, -dx)
        sh[:, ys0:ys1, xs0:xs1] = im[:, yd0:yd0 + (ys1 - ys0), xd0:xd0 + (xs1 - xs0)]
        im = sh
    return im


def sample_batch(eps, norm, task: str, batch_size: int, rng: np.random.Generator, img_aug: bool = False):
    imgs, sts, acts = [], [], []
    for _ in range(batch_size):
        e = eps[int(rng.integers(0, len(eps)))]
        T = len(e["acts"])
        t = int(rng.integers(0, T))
        if task == "pusht_h2":
            t_prev = max(0, t - 1)
            im = np.concatenate([e["av"][t_prev], e["av"][t]], axis=0).astype(np.float32) / 255.0
            if img_aug:
                im = _apply_img_aug(im, rng)
        elif e["wr"] is None:
            if task == "lift_coordconv":
                raise ValueError(
                    "task='lift_coordconv' requires dual-camera demos containing 'obs/wrist_image'. "
                    "Collect dual-camera demos first via `python -m pj7.collect_demos --task lift --n 50 --out ./demos/lift_50.hdf5` "
                    "(bundled `02_demos/lift_demos*.hdf5` are single-camera E2 demos)."
                )
            im = e["av"][t].astype(np.float32) / 255.0
            if img_aug:
                im = _apply_img_aug(im, rng)
        else:
            im6 = np.concatenate([e["av"][t], e["wr"][t]], axis=0).astype(np.float32) / 255.0
            if task == "lift_coordconv":
                im6 = apply_lambertian_aug_v3(im6, rng)
                im = np.concatenate([im6, COORD2_NP], axis=0)
            else:
                im = _apply_img_aug(im6, rng) if img_aug else im6
        st = (e["states"][t] - norm["state_mean"]) / norm["state_std"]
        idx = np.minimum(np.arange(t, t + CHUNK_LEN), T - 1)
        ac = (e["acts"][idx] - norm["act_mean"]) / norm["act_std"]
        imgs.append(im)
        sts.append(st)
        acts.append(ac)
    return (
        torch.from_numpy(np.stack(imgs)).float(),
        torch.from_numpy(np.stack(sts)).float(),
        torch.from_numpy(np.stack(acts)).float(),
    )


def train(task: str, demo_path: Path, out_path: Path, n_demos: int = 50, steps: int = 12000,
          batch_size: int = 32, lr: float = 3e-4, seed: int = 1111, device_str: str = "cuda:0",
          state_key: str = "", img_aug: bool = False) -> dict:
    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    device = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")

    eps = load_episodes(demo_path, task, n_demos, state_key=state_key)
    has_wrist = eps[0]["wr"] is not None
    if task == "lift_coordconv" and not has_wrist:
        raise ValueError(
            "task='lift_coordconv' requires dual-camera demos containing 'obs/wrist_image'. "
            "Collect dual-camera demos first via `python -m pj7.collect_demos --task lift --n 50 --out ./demos/lift_50.hdf5` "
            "(bundled `02_demos/lift_demos*.hdf5` are single-camera E2 demos)."
        )
    norm = compute_norm(eps)
    state_dim = int(eps[0]["states"].shape[1])
    img_channels = 8 if task == "lift_coordconv" else (6 if (task == "pusht_h2" or has_wrist) else 3)

    model = ACT(state_dim=state_dim, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, img_channels=img_channels).to(device)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    t0 = time.time()
    last_loss = 0.0
    for step in range(1, steps + 1):
        im, st, ac = sample_batch(eps, norm, task, batch_size, rng, img_aug=img_aug)
        im, st, ac = im.to(device), st.to(device), ac.to(device)
        cos_lr = lr * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1)))
        for pg in opt.param_groups:
            pg["lr"] = max(cos_lr, lr * 0.05)

        pred, aux = model(im, st, actions=ac, kl_weight=1e-2, training=True)
        loss = F.l1_loss(pred, ac) + aux["kl_loss"]
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

        decay = 0.996 if task == "lift_coordconv" else 0.995
        with torch.no_grad():
            for p_e, p in zip(ema.parameters(), model.parameters()):
                p_e.mul_(decay).add_(p, alpha=1.0 - decay)

        last_loss = float(loss.detach().cpu())
        if step == 1 or step % max(1, steps // 5) == 0 or step == steps:
            print(f"[train:{task}] step {step}/{steps} loss={last_loss:.4f} elapsed={time.time() - t0:.1f}s", flush=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    save_model = ema if task == "lift_coordconv" else model
    torch.save({
        "model": save_model.state_dict(),
        "config": {
            "task": task,
            "state_dim": state_dim,
            "act_dim": ACT_DIM,
            "chunk_len": CHUNK_LEN,
            "img_channels": img_channels,
            "seed": seed,
            "steps": steps,
            "n_demos": len(eps),
            "state_key": eps[0]["state_key"],
            "img_aug": bool(img_aug),
        },
        "norm": {k: v.tolist() for k, v in norm.items()},
    }, str(out_path))
    return {"task": task, "steps": steps, "final_loss": round(last_loss, 4), "out": str(out_path)}


def main():
    ap = argparse.ArgumentParser(description="Train PJ7 ACT / CoordConv-ACT policies from scratch.")
    ap.add_argument("--task", choices=["lift_v456", "lift_coordconv", "pusht_h2"], required=True)
    ap.add_argument("--demos", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n-demos", type=int, default=50)
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--seed", type=int, default=1111)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--state-key", default="", help="Override HDF5 state key (e.g. obs/state_call, obs/state_aug, obs/state_cal3, obs/state).")
    ap.add_argument("--img-aug", action="store_true", help="Enable E2 photometric jitter + random [-3,3] px shift augmentation.")
    args = ap.parse_args()
    train(
        args.task,
        Path(args.demos),
        Path(args.out),
        args.n_demos,
        args.steps,
        args.batch_size,
        3e-4,
        args.seed,
        args.device,
        state_key=args.state_key,
        img_aug=args.img_aug,
    )


if __name__ == "__main__":
    main()
