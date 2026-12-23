#!/usr/bin/env python3
"""E10: Full-Spectrum Domain Randomization & 3D RGB-D Geometry for Sim-to-Real Lift.

Compares three strictly zero-oracle policies built from the EXACT same 50 scripted Lift
demonstrations (seeds 5000-5049) and 16D pure proprioception, evaluated on 5 unseen
Sim-to-Real stress-test suites (seeds 9600-9649, n=50 each -> 250 rollouts/policy):
  1) Frozen E4 (`CoordConv-ACT v3`, 8ch): trained on naive cube-color/grayscale aug only.
  2) DR-CoordConv-ACT (8ch): trained 16K steps with Full-Spectrum Visual + Geometric DR
     (Lambertian cube recolor + background/table albedo tint + directional lighting/gamma
     + paired continuous affine camera extrinsic jitter), without depth.
  3) DR-RGBD-CoordConv-ACT (10ch): identical 16K training + identical Full-Spectrum DR,
     adding normalized real metric disparity from `agentview_depth` and `wrist_depth`
     (plus depth scale/bias/noise/dropout sensor augmentation).

All MuJoCo observations at evaluation time pass through `ZeroOracleEnvProxy` (no `.sim`
or privileged `cube_pos` access during inference) and use external pretrained weights = 0.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import sys
import time
from collections import deque
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "1")
for _env_k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_env_k] = "1"

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pj7.config import (  # noqa: E402
    ACT_DIM,
    CAM_SIZE,
    CAMERA_MAIN,
    CAMERA_WRIST,
    CHUNK_LEN,
    CKPT_LIFT_COORDCONV,
    COLOR_MAP,
    COLOR_UNSEEN_SEEDS_50,
    CONTROL_FREQ,
    EVIDENCE_DIR,
    HORIZON,
    MAX_STEPS,
    ROBOT,
)
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.models import ACT, load_act_checkpoint  # noqa: E402
from pj7.policies import ScriptedLift  # noqa: E402
from pj7.train import compute_norm  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402

SUITES = (
    ("s1_unseen_color_light", 1),
    ("s2_cam_extrinsic", 2),
    ("s3_table_albedo", 3),
    ("s4_physics_shift", 4),
    ("s5_combined_extreme", 5),
)

UNSEEN_COLORS = ("red", "blue", "green", "yellow", "gray")
E10_COLOR_MAP = {**COLOR_MAP, "gray": [0.45, 0.45, 0.47, 1.0]}

_TABLE_PALETTES = np.array([
    [0.18, 0.20, 0.23, 1.0],  # dark slate
    [0.16, 0.34, 0.22, 1.0],  # forest green
    [0.20, 0.31, 0.45, 1.0],  # steel blue
    [0.58, 0.31, 0.22, 1.0],  # terracotta clay
    [0.64, 0.62, 0.58, 1.0],  # cool concrete
    [0.26, 0.23, 0.28, 1.0],  # dark plum-gray
], dtype=np.float32)

_FLOOR_PALETTES = np.array([
    [0.40, 0.42, 0.45, 1.0],
    [0.22, 0.24, 0.27, 1.0],
    [0.52, 0.48, 0.42, 1.0],
    [0.30, 0.36, 0.32, 1.0],
], dtype=np.float32)

_EW: dict = {}


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    return round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def mcnemar_exact_p(a_ok: list[bool], b_ok: list[bool]) -> float:
    n10 = sum(1 for a, b in zip(a_ok, b_ok) if a and not b)
    n01 = sum(1 for a, b in zip(a_ok, b_ok) if (not a) and b)
    n = n10 + n01
    if n == 0:
        return 1.0
    k = min(n10, n01)
    p = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return float(min(1.0, 2.0 * p))


def make_lift_env_rgbd(camera_depths: bool = True):
    """Instantiate official robosuite Lift environment with metric depth enabled."""
    import robosuite as suite

    kwargs = dict(
        env_name="Lift",
        robots=[ROBOT],
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        camera_names=[CAMERA_MAIN, CAMERA_WRIST],
        camera_heights=CAM_SIZE,
        camera_widths=CAM_SIZE,
        camera_depths=camera_depths,
        control_freq=CONTROL_FREQ,
        horizon=HORIZON,
        ignore_done=True,
        reward_shaping=False,
    )
    if "MUJOCO_EGL_DEVICE_ID" in os.environ:
        kwargs["render_gpu_device_id"] = int(os.environ["MUJOCO_EGL_DEVICE_ID"])
    return suite.make(**kwargs)


def depth_to_disparity_clip(depth_raw: np.ndarray, cam_name: str, near: float, far: float) -> np.ndarray:
    """Convert raw MuJoCo z-buffer depth to bounded [0, 1] metric disparity using cached (near, far)."""
    d2 = depth_raw[..., 0] if depth_raw.ndim == 3 else depth_raw
    d_m = (near / (1.0 - d2.astype(np.float32) * (1.0 - near / far))).astype(np.float32)
    if cam_name == CAMERA_MAIN:
        return np.clip((1.30 - d_m) / 0.85, 0.0, 1.0).astype(np.float32)
    return np.clip((0.40 - d_m) / 0.36, 0.0, 1.0).astype(np.float32)


def depth_to_disparity(sim, depth_raw: np.ndarray, cam_name: str) -> np.ndarray:
    """Convert raw MuJoCo z-buffer depth to bounded [0, 1] metric nearness disparity."""
    m = sim.model
    extent = float(m.stat.extent)
    return depth_to_disparity_clip(
        depth_raw, cam_name, float(m.vis.map.znear) * extent, float(m.vis.map.zfar) * extent
    )


def collect_rgbd_demos(out_path: Path, n_demos: int = 50, seed0: int = 5000) -> Path:
    """Collect 50 clean Lift RGB-D demos using ScriptedLift if not already cached."""
    import h5py

    if out_path.is_file():
        with h5py.File(str(out_path), "r") as f:
            if "data" in f and len(f["data"]) >= n_demos:
                k0 = sorted(f["data"].keys())[0]
                if "agentview_disp" in f["data"][k0]["obs"]:
                    print(f"[COLLECT] reused cached {len(f['data'])} RGB-D demos at {out_path}", flush=True)
                    return out_path

    out_path.parent.mkdir(parents=True, exist_ok=True)
    env = make_lift_env_rgbd(camera_depths=True)
    n_ok = 0
    max_attempts = max(n_demos * 3, n_demos + 20)
    with h5py.File(str(out_path), "w") as f:
        f.create_group("data")
        for i in range(max_attempts):
            if n_ok >= n_demos:
                break
            seed = seed0 + i
            set_seed(env, seed)
            obs = env.reset()
            cube0 = np.asarray(obs["cube_pos"], dtype=np.float64).copy()
            policy = ScriptedLift()
            policy.reset(cube0)
            av_imgs, wr_imgs, av_disps, wr_disps, states, acts = [], [], [], [], [], []
            hold = 0
            success = False
            for _ in range(MAX_STEPS):
                av_imgs.append(np.asarray(obs["agentview_image"], dtype=np.uint8))
                wr_imgs.append(np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.uint8))
                av_disps.append(depth_to_disparity(env.sim, obs["agentview_depth"], CAMERA_MAIN).astype(np.float16))
                wr_disps.append(depth_to_disparity(env.sim, obs["robot0_eye_in_hand_depth"], CAMERA_WRIST).astype(np.float16))
                states.append(get_proprio_state(obs))
                a = policy.act(obs)
                acts.append(a)
                obs, _, _, _ = env.step(a)
                success, hold, _, _ = lift_metrics(obs, float(cube0[2]), hold)
                if success:
                    break
            if success:
                g = f.create_group(f"data/demo_{n_ok:03d}")
                g.create_dataset("obs/agentview_image", data=np.stack(av_imgs), compression="gzip", compression_opts=2)
                g.create_dataset("obs/wrist_image", data=np.stack(wr_imgs), compression="gzip", compression_opts=2)
                g.create_dataset("obs/agentview_disp", data=np.stack(av_disps), compression="gzip", compression_opts=2)
                g.create_dataset("obs/wrist_disp", data=np.stack(wr_disps), compression="gzip", compression_opts=2)
                g.create_dataset("obs/state", data=np.stack(states))
                g.create_dataset("actions", data=np.stack(acts))
                g.attrs["seed"] = int(seed)
                g.attrs["length"] = len(acts)
                n_ok += 1
    env.close()
    if n_ok < n_demos:
        raise RuntimeError(f"Collected only {n_ok}/{n_demos} RGB-D Lift demos.")
    print(f"[COLLECT] saved {n_ok} RGB-D Lift demos -> {out_path}", flush=True)
    return out_path


def load_rgbd_episodes(demo_path: Path, n_demos: int = 50) -> list[dict]:
    import h5py

    eps = []
    with h5py.File(str(demo_path), "r") as f:
        keys = sorted(f["data"].keys())[:n_demos]
        for k in keys:
            g = f["data"][k]
            av = np.asarray(g["obs/agentview_image"], dtype=np.uint8).transpose(0, 3, 1, 2)
            wr = np.asarray(g["obs/wrist_image"], dtype=np.uint8).transpose(0, 3, 1, 2)
            av_d = np.asarray(g["obs/agentview_disp"], dtype=np.float16)
            wr_d = np.asarray(g["obs/wrist_disp"], dtype=np.float16)
            eps.append({
                "av": av,
                "wr": wr,
                "av_d": av_d,
                "wr_d": wr_d,
                "states": np.asarray(g["obs/state"], dtype=np.float32),
                "acts": np.asarray(g["actions"], dtype=np.float32),
            })
    return eps


def _hsv_to_rgb_batch(h: torch.Tensor, s: torch.Tensor, v: torch.Tensor) -> torch.Tensor:
    """Branchless vectorized HSV [0,1] -> RGB (B, 3) on CUDA (zero CPU-GPU sync)."""
    h6 = (h % 1.0) * 6.0
    i = torch.floor(h6).long() % 6
    f = h6 - torch.floor(h6)
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    cands = torch.stack([
        torch.stack([v, t, p], dim=-1),
        torch.stack([q, v, p], dim=-1),
        torch.stack([p, v, t], dim=-1),
        torch.stack([p, q, v], dim=-1),
        torch.stack([t, p, v], dim=-1),
        torch.stack([v, p, q], dim=-1),
    ], dim=1)  # (B, 6, 3)
    return cands[torch.arange(h.shape[0], device=h.device), i]


class _FlatLiftDRReplay:
    """Vectorized GPU replay with Full-Spectrum Visual, Table-Albedo, Extrinsic & Depth DR."""

    def __init__(self, eps: list[dict], norm: dict, dev: torch.device):
        self.dev = dev
        self.norm = norm
        T_all = [e["av"].shape[0] for e in eps]
        self.N = sum(T_all)
        self.av = torch.from_numpy(np.concatenate([e["av"] for e in eps], axis=0)).to(dev)
        self.wr = torch.from_numpy(np.concatenate([e["wr"] for e in eps], axis=0)).to(dev)
        self.av_d = torch.from_numpy(np.concatenate([e["av_d"] for e in eps], axis=0)).to(dev)
        self.wr_d = torch.from_numpy(np.concatenate([e["wr_d"] for e in eps], axis=0)).to(dev)

        st = np.concatenate([e["states"] for e in eps], axis=0)
        self.st = torch.from_numpy((st - norm["state_mean"]) / norm["state_std"]).float().to(dev)

        acts_raw = np.concatenate([e["acts"] for e in eps], axis=0)
        acts_n = (acts_raw - norm["act_mean"]) / norm["act_std"]
        offsets = np.cumsum([0] + T_all[:-1])
        chunk_idx = []
        ar = np.arange(CHUNK_LEN)[None, :]
        for off, T in zip(offsets, T_all):
            idx = off + np.minimum(np.arange(T)[:, None] + ar, T - 1)
            chunk_idx.append(idx)
        chunk_idx = np.concatenate(chunk_idx, axis=0)
        self.chunks = torch.from_numpy(acts_n[chunk_idx]).float().to(dev)

        coord = torch.from_numpy(COORD2_NP).float().to(dev)  # (2, 84, 84)
        self.coord = coord.unsqueeze(0)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)  # (1, 1, 84, 84)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    def sample(self, bs: int, use_depth: bool):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        av = self.av[idx].float() / 255.0  # (B, 3, 84, 84)
        wr = self.wr[idx].float() / 255.0  # (B, 3, 84, 84)

        # Extract native red-cube soft masks before recoloring
        def _red_mask(c: torch.Tensor) -> torch.Tensor:
            red_ex = c[:, 0] - torch.maximum(c[:, 1], c[:, 2])
            return torch.clamp((red_ex - 0.06) / 0.13, 0.0, 1.0).unsqueeze(1)

        w_av = _red_mask(av)
        w_wr = _red_mask(wr)

        # 1) Background / Table / Floor albedo tint (50% prob, neutral table/floor pixels excluding bright arm)
        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.50).float()
        bg_tint = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.28, 1.18)
        for cam, wc in ((av, w_av), (wr, w_wr)):
            c_max = cam.max(dim=1, keepdim=True).values
            c_min = cam.min(dim=1, keepdim=True).values
            sat = (c_max - c_min) / (c_max + 1e-4)
            bg_mask = (
                torch.clamp((0.34 - sat) / 0.14, 0.0, 1.0)
                * (1.0 - wc)
                * (c_max > 0.16).float()
                * (c_max < 0.88).float()
            )
            tinted = torch.clamp(cam * bg_tint, 0.0, 1.0)
            cam.copy_(cam * (1.0 - bg_mask * bg_apply) + tinted * (bg_mask * bg_apply))

        # 2) Full-spectrum Lambertian cube recolor (28% red / 56% HSV / 16% gray) - branchless
        p_col = torch.rand((bs,), device=self.dev)
        m_hsv = ((p_col >= 0.28) & (p_col < 0.84)).view(bs, 1, 1, 1)
        m_gray = (p_col >= 0.84).view(bs, 1, 1, 1)
        h = torch.rand((bs,), device=self.dev)
        s = torch.empty((bs,), device=self.dev).uniform_(0.55, 1.0)
        v = torch.empty((bs,), device=self.dev).uniform_(0.52, 0.98)
        rgb_t = _hsv_to_rgb_batch(h, s, v).view(bs, 3, 1, 1)
        for cam, wc in ((av, w_av), (wr, w_wr)):
            shade = torch.clamp(cam[:, 0:1] / 0.55, 0.18, 1.15)
            recol = torch.clamp(rgb_t * shade + 0.02, 0.0, 1.0)
            cam_hsv = cam * (1.0 - wc) + recol * wc
            lum = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).expand(-1, 3, -1, -1)
            cam.copy_(torch.where(m_gray, lum, torch.where(m_hsv, cam_hsv, cam)))

        # 3) Calibrated lighting exposure, color temp, gamma & ramp (55% DR / 45% clean anchor)
        lt_mask = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.55).float()
        exp = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.72, 1.28)
        temp = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.88, 1.12)
        gamma = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.85, 1.18)
        gx = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.16, 0.16)
        gy = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.16, 0.16)
        ramp = 1.0 + gx * self.xx + gy * self.yy
        av_lt = torch.clamp((av.clamp(1e-4, 1.0) ** gamma) * exp * temp * ramp + torch.randn_like(av) * 0.012, 0.0, 1.0)
        wr_lt = torch.clamp((wr.clamp(1e-4, 1.0) ** gamma) * exp * temp * ramp + torch.randn_like(wr) * 0.012, 0.0, 1.0)
        av = av * (1.0 - lt_mask) + av_lt * lt_mask
        wr = wr * (1.0 - lt_mask) + wr_lt * lt_mask

        av_d = self.av_d[idx].float().unsqueeze(1)  # (B, 1, 84, 84)
        wr_d = self.wr_d[idx].float().unsqueeze(1)

        # 4) Gentle paired camera extrinsic jitter on agentview (25% prob, +/-1.25 px & +/-1.5 deg; 75% clean alignment)
        jit_mask = torch.rand((bs,), device=self.dev) < 0.25
        ang = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.026, 0.026), torch.zeros(bs, device=self.dev))
        sc = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(0.98, 1.02), torch.ones(bs, device=self.dev))
        tx = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.030, 0.030), torch.zeros(bs, device=self.dev))
        ty = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.030, 0.030), torch.zeros(bs, device=self.dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([
            torch.stack([ca, -sa, tx], dim=-1),
            torch.stack([sa, ca, ty], dim=-1),
        ], dim=1)
        grid = F.affine_grid(theta, size=(bs, 4, CAM_SIZE, CAM_SIZE), align_corners=False)
        av_warped = F.grid_sample(torch.cat([av, av_d], dim=1), grid, mode="bilinear", padding_mode="border", align_corners=False)
        av = av_warped[:, :3]
        av_d = av_warped[:, 3:4]

        coord = self.coord.expand(bs, -1, -1, -1)
        if not use_depth:
            im = torch.cat([av, wr, coord], dim=1)
        else:
            # 5) Realistic metric depth sensor augmentation (50% prob, scale/bias/noise + 2% hole dropout)
            d_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.50).float()
            for d_ch in (av_d, wr_d):
                d_sc = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.95, 1.05)
                d_bi = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.020, 0.020)
                d_noise = torch.randn_like(d_ch) * 0.010
                keep = (torch.rand_like(d_ch) >= 0.02).float()
                d_aug = torch.clamp(d_ch * d_sc + d_bi + d_noise, 0.0, 1.0) * keep
                d_ch.copy_(d_ch * (1.0 - d_apply) + d_aug * d_apply)
            im = torch.cat([av, wr, av_d, wr_d, coord], dim=1)

        return im, self.st[idx], self.chunks[idx]


def train_lift_dr(eps: list[dict], norm: dict, ckpt_path: Path, use_depth: bool,
                  steps: int, dev: torch.device, seed: int = 1111) -> dict:
    if ckpt_path.is_file():
        print(f"[TRAIN] loaded existing {ckpt_path}", flush=True)
        return {"skipped_existing": True, "ckpt": str(ckpt_path)}

    torch.manual_seed(seed)
    np.random.seed(seed)
    in_ch = 10 if use_depth else 8
    tag = "dr_rgbd_10ch" if use_depth else "dr_rgb_8ch"

    replay = _FlatLiftDRReplay(eps, norm, dev)
    model = ACT(state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, img_channels=in_ch).to(dev)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    use_bf16 = dev.type == "cuda"

    t0 = time.time()
    last_loss = 0.0
    for step in range(1, steps + 1):
        im, st, ac = replay.sample(32, use_depth=use_depth)
        cos_lr = 3e-4 * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1)))
        for pg in opt.param_groups:
            pg["lr"] = max(cos_lr, 1.5e-5)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            # Keep z=0 deterministic (model.train() Dropout active) to block CVAE latent-shortcut collapse under DR
            pred, _ = model(im, st, actions=None, training=False)
            loss = F.l1_loss(pred, ac)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        with torch.no_grad():
            for pe, p in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.996).add_(p, alpha=0.004)
        if step == 1 or step % 1000 == 0 or step == steps:
            last_loss = float(loss.detach().cpu())
            print(f"[{tag}] step {step}/{steps} loss={last_loss:.4f} elapsed={time.time() - t0:.1f}s", flush=True)

    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model": ema.state_dict(),
        "config": {
            "task": tag,
            "state_dim": 16,
            "act_dim": ACT_DIM,
            "chunk_len": CHUNK_LEN,
            "img_channels": in_ch,
            "seed": seed,
            "steps": steps,
            "n_demos": len(eps),
        },
        "norm": {k: v.tolist() for k, v in norm.items()},
    }, str(ckpt_path))
    elapsed = round(time.time() - t0, 2)
    return {
        "tag": tag,
        "img_channels": in_ch,
        "steps": steps,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "final_loss": round(last_loss, 4),
        "train_sec": elapsed,
        "ckpt": str(ckpt_path),
    }


def _quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    """Multiply two wxyz quaternions."""
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    return np.array([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ], dtype=np.float64)


def _init_eval_worker(ckpt_e4: str, ckpt_dr8: str, ckpt_rgbd10: str, dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    m_e4, n_e4, _ = load_act_checkpoint(ckpt_e4, dev)
    m_dr8, n_dr8, _ = load_act_checkpoint(ckpt_dr8, dev)
    m_rgbd, n_rgbd, _ = load_act_checkpoint(ckpt_rgbd10, dev)
    env = make_lift_env_rgbd(camera_depths=True)
    env.hard_reset = False
    m = env.sim.model
    av_cam_id = m.camera_name2id(CAMERA_MAIN)
    cube_bid = m.body_name2id("cube_main")

    orig_geoms = {}
    for gname in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor"):
        gid = m.geom_name2id(gname)
        orig_geoms[gname] = (
            gid,
            int(m.geom_matid[gid]),
            m.geom_rgba[gid].copy(),
            m.geom_friction[gid].copy(),
        )

    _EW.update(
        dev=dev,
        env=env,
        proxy=ZeroOracleEnvProxy(
            env,
            allowed_prefixes=("robot0_", "robot1_", "agentview_image", "agentview_depth", "frontview_image"),
        ),
        models={
            "frozen_e4": (m_e4, n_e4, False),
            "dr_rgb_8ch": (m_dr8, n_dr8, False),
            "dr_rgbd_10ch": (m_rgbd, n_rgbd, True),
        },
        av_cam_id=av_cam_id,
        cube_bid=cube_bid,
        orig_geoms=orig_geoms,
        orig_cam_pos=m.cam_pos[av_cam_id].copy(),
        orig_cam_quat=m.cam_quat[av_cam_id].copy(),
        orig_light_pos=m.light_pos.copy(),
        orig_light_diff=m.light_diffuse.copy(),
        orig_light_amb=m.light_ambient.copy(),
        orig_cube_mass=float(m.body_mass[cube_bid]),
        znear=float(m.vis.map.znear) * float(m.stat.extent),
        zfar=float(m.vis.map.zfar) * float(m.stat.extent),
    )


def _apply_suite_perturbations(suite_idx: int, seed_idx: int, seed: int) -> dict:
    env = _EW["env"]
    m = env.sim.model
    # Restore pristine physics, visual styles, lighting, and camera extrinsics
    for gname, (gid, mid, rg, fr) in _EW["orig_geoms"].items():
        m.geom_matid[gid] = mid
        m.geom_rgba[gid] = rg
        m.geom_friction[gid] = fr
    m.cam_pos[_EW["av_cam_id"]] = _EW["orig_cam_pos"]
    m.cam_quat[_EW["av_cam_id"]] = _EW["orig_cam_quat"]
    m.light_pos[:] = _EW["orig_light_pos"]
    m.light_diffuse[:] = _EW["orig_light_diff"]
    m.light_ambient[:] = _EW["orig_light_amb"]
    m.body_mass[_EW["cube_bid"]] = _EW["orig_cube_mass"]
    env.sim.forward()

    set_seed(env, seed)
    obs = env.reset()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

    rng = np.random.default_rng(seed * 97 + suite_idx * 1009)
    cname = UNSEEN_COLORS[seed_idx % len(UNSEEN_COLORS)]
    if E10_COLOR_MAP[cname] is not None:
        set_cube_color(env, E10_COLOR_MAP[cname])

    do_light = suite_idx in (1, 5)
    do_cam = suite_idx in (2, 5)
    do_table = suite_idx in (3, 5)
    do_phys = suite_idx in (4, 5)

    if do_light:
        m.light_pos[0] = _EW["orig_light_pos"][0] + rng.uniform([-0.70, -0.70, -0.25], [0.70, 0.70, 0.45])
        m.light_diffuse[0] = np.clip(rng.uniform(0.38, 1.15, size=3), 0.25, 1.2)
        m.light_ambient[0] = rng.uniform(0.0, 0.22, size=3)

    if do_cam:
        dpos = rng.uniform([-0.030, -0.030, -0.022], [0.030, 0.030, 0.022])
        m.cam_pos[_EW["av_cam_id"]] = _EW["orig_cam_pos"] + dpos
        axis = rng.normal(size=3)
        axis /= max(np.linalg.norm(axis), 1e-8)
        ang = float(rng.uniform(-np.deg2rad(3.8), np.deg2rad(3.8)))
        dq = np.array([math.cos(ang / 2.0), *(math.sin(ang / 2.0) * axis)], dtype=np.float64)
        q_new = _quat_mul(dq, _EW["orig_cam_quat"])
        q_new /= max(np.linalg.norm(q_new), 1e-8)
        m.cam_quat[_EW["av_cam_id"]] = q_new

    if do_table:
        t_col = _TABLE_PALETTES[int(rng.integers(0, len(_TABLE_PALETTES)))].copy()
        t_col[:3] = np.clip(t_col[:3] + rng.uniform(-0.04, 0.04, size=3), 0.06, 0.92)
        f_col = _FLOOR_PALETTES[int(rng.integers(0, len(_FLOOR_PALETTES)))].copy()
        for gname, col in (("table_visual", t_col), ("floor", f_col)):
            gid = _EW["orig_geoms"][gname][0]
            m.geom_matid[gid] = -1
            m.geom_rgba[gid] = col

    if do_phys:
        mass_scale = float(rng.uniform(0.45, 2.50))
        fric_scale = float(rng.uniform(0.40, 1.60))
        m.body_mass[_EW["cube_bid"]] = _EW["orig_cube_mass"] * mass_scale
        for gname in ("cube_g0", "table_collision"):
            gid, _, _, fr = _EW["orig_geoms"][gname]
            m.geom_friction[gid] = fr * fric_scale

    env.sim.forward()
    obs = env._get_observations(force_update=True)
    return {"obs": obs, "cube0_z": cube0_z, "color": cname}


def _eval_one_task(task: tuple[str, int, str, int, int]) -> dict:
    model_key, suite_idx, suite_name, seed_idx, seed = task
    model, norm, use_depth = _EW["models"][model_key]
    dev, proxy, env = _EW["dev"], _EW["proxy"], _EW["env"]
    znear, zfar = _EW["znear"], _EW["zfar"]

    meta = _apply_suite_perturbations(suite_idx, seed_idx, seed)
    obs = proxy._filter(meta["obs"])
    cube0_z = meta["cube0_z"]

    hold = max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    te_buf = deque(maxlen=12)

    for t in range(MAX_STEPS):
        av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
        wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
        parts = [av.transpose(2, 0, 1), wr.transpose(2, 0, 1)]
        if use_depth:
            parts.append(depth_to_disparity_clip(obs["agentview_depth"], CAMERA_MAIN, znear, zfar)[None, :, :])
            parts.append(depth_to_disparity_clip(obs["robot0_eye_in_hand_depth"], CAMERA_WRIST, znear, zfar)[None, :, :])
        parts.append(COORD2_NP)
        img = np.ascontiguousarray(np.concatenate(parts, axis=0))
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

        obs, _, _, _ = proxy.step(a)
        ref_obs = env._get_observations(force_update=False)
        done_10, hold, lift, _ = lift_metrics(ref_obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        max_lift = max(max_lift, lift)
        steps = t + 1
        if done_10:
            success = True
            break

    return {
        "model": model_key,
        "suite": suite_name,
        "seed": seed,
        "color": meta["color"],
        "success": bool(success),
        "steps": int(steps),
        "max_lift": round(float(max_lift), 4),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="E10 Full-Spectrum Domain Randomization & 3D RGB-D Lift benchmark.")
    ap.add_argument("--n-demos", type=int, default=50)
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--workdir", type=str, default="")
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e10_sim2real_dr_rgbd.json"))
    args = ap.parse_args()

    t0 = time.time()
    data_root = Path(os.environ.get("PJ7_DATA_ROOT", str(REPO_ROOT)))
    workdir = Path(args.workdir) if args.workdir else (data_root / "results" / "redo_v82")
    workdir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(args.device if (args.device.startswith("cuda") and torch.cuda.is_available()) else "cpu")

    ckpt_e4 = Path(CKPT_LIFT_COORDCONV)
    if not ckpt_e4.is_file():
        ckpt_e4 = CODE_DIR / "checkpoints" / "lift_coordconv_v3_s1111_12k.pt"
    assert ckpt_e4.is_file(), f"Missing frozen E4 ckpt: {ckpt_e4}"

    demo_path = collect_rgbd_demos(workdir / "lift_demos_rgbd_50.hdf5", n_demos=args.n_demos, seed0=5000)
    eps = load_rgbd_episodes(demo_path, n_demos=args.n_demos)
    norm = compute_norm(eps)

    ckpt_dr8 = workdir / f"lift_dr_rgb_8ch_v3_s1111_{args.steps}.pt"
    ckpt_rgbd10 = workdir / f"lift_dr_rgbd_10ch_v3_s1111_{args.steps}.pt"

    info_dr8 = train_lift_dr(eps, norm, ckpt_dr8, use_depth=False, steps=args.steps, dev=dev, seed=1111)
    info_rgbd10 = train_lift_dr(eps, norm, ckpt_rgbd10, use_depth=True, steps=args.steps, dev=dev, seed=1111)
    if dev.type == "cuda":
        torch.cuda.empty_cache()

    tasks = []
    for model_key in ("frozen_e4", "dr_rgb_8ch", "dr_rgbd_10ch"):
        for suite_name, suite_idx in SUITES:
            for si, seed in enumerate(COLOR_UNSEEN_SEEDS_50):
                tasks.append((model_key, suite_idx, suite_name, si, seed))

    eval_dev = "cuda" if dev.type == "cuda" else "cpu"
    ctx = get_context("spawn")
    t_eval = time.time()
    with ctx.Pool(
        processes=args.workers,
        initializer=_init_eval_worker,
        initargs=(str(ckpt_e4), str(ckpt_dr8), str(ckpt_rgbd10), eval_dev),
    ) as pool:
        rows = pool.map(_eval_one_task, tasks, chunksize=5)
    eval_sec = round(time.time() - t_eval, 2)

    by_model_suite: dict[str, dict[str, dict]] = {}
    rows_lookup: dict[tuple[str, str], list[dict]] = {}
    for mk in ("frozen_e4", "dr_rgb_8ch", "dr_rgbd_10ch"):
        by_model_suite[mk] = {}
        for suite_name, _ in SUITES:
            sub = sorted([r for r in rows if r["model"] == mk and r["suite"] == suite_name], key=lambda x: x["seed"])
            rows_lookup[(mk, suite_name)] = sub
            n_ok = sum(1 for r in sub if r["success"])
            rate, lo, hi = wilson_ci(n_ok, len(sub))
            succ_steps = [r["steps"] for r in sub if r["success"]]
            by_model_suite[mk][suite_name] = {
                "n_ok": n_ok,
                "n": len(sub),
                "rate": rate,
                "ci95": [lo, hi],
                "mean_steps_succ": round(float(np.mean(succ_steps)), 2) if succ_steps else None,
            }
        all_m = [r for r in rows if r["model"] == mk]
        n_ok_all = sum(1 for r in all_m if r["success"])
        r_all, lo_all, hi_all = wilson_ci(n_ok_all, len(all_m))
        by_model_suite[mk]["overall_250"] = {
            "n_ok": n_ok_all,
            "n": len(all_m),
            "rate": r_all,
            "ci95": [lo_all, hi_all],
        }

    mcnemar = {}
    for suite_name, _ in SUITES:
        e4_ok = [bool(r["success"]) for r in rows_lookup[("frozen_e4", suite_name)]]
        d8_ok = [bool(r["success"]) for r in rows_lookup[("dr_rgb_8ch", suite_name)]]
        d10_ok = [bool(r["success"]) for r in rows_lookup[("dr_rgbd_10ch", suite_name)]]
        mcnemar[suite_name] = {
            "p_rgbd10_vs_e4": round(mcnemar_exact_p(d10_ok, e4_ok), 6),
            "p_rgbd10_vs_dr8": round(mcnemar_exact_p(d10_ok, d8_ok), 6),
            "p_dr8_vs_e4": round(mcnemar_exact_p(d8_ok, e4_ok), 6),
        }
    e4_all = [bool(r["success"]) for mk_s, _ in SUITES for r in rows_lookup[("frozen_e4", mk_s)]]
    d8_all = [bool(r["success"]) for mk_s, _ in SUITES for r in rows_lookup[("dr_rgb_8ch", mk_s)]]
    d10_all = [bool(r["success"]) for mk_s, _ in SUITES for r in rows_lookup[("dr_rgbd_10ch", mk_s)]]
    mcnemar["overall_250"] = {
        "p_rgbd10_vs_e4": round(mcnemar_exact_p(d10_all, e4_all), 6),
        "p_rgbd10_vs_dr8": round(mcnemar_exact_p(d10_all, d8_all), 6),
        "p_dr8_vs_e4": round(mcnemar_exact_p(d8_all, e4_all), 6),
    }

    for suite_name, _ in SUITES:
        print(
            f"[E10 {suite_name}] E4={by_model_suite['frozen_e4'][suite_name]['n_ok']}/50 | "
            f"DR-8ch={by_model_suite['dr_rgb_8ch'][suite_name]['n_ok']}/50 | "
            f"DR-RGBD-10ch={by_model_suite['dr_rgbd_10ch'][suite_name]['n_ok']}/50 "
            f"(p_vs_e4={mcnemar[suite_name]['p_rgbd10_vs_e4']}, p_vs_dr8={mcnemar[suite_name]['p_rgbd10_vs_dr8']})",
            flush=True,
        )
    print(
        f"[E10 OVERALL 250] E4={by_model_suite['frozen_e4']['overall_250']['n_ok']}/250 | "
        f"DR-8ch={by_model_suite['dr_rgb_8ch']['overall_250']['n_ok']}/250 | "
        f"DR-RGBD-10ch={by_model_suite['dr_rgbd_10ch']['overall_250']['n_ok']}/250",
        flush=True,
    )

    payload = {
        "protocol": {
            "env": "robosuite Lift (ZeroOracleEnvProxy, unseen 5 cube colors on all suites)",
            "demos": f"{demo_path.name} (seeds 5000..{5000 + args.n_demos - 1}, n={args.n_demos})",
            "test_seeds": "9600..9649 (n=50 per suite, 250 total per policy)",
            "train_steps": args.steps,
            "ema": 0.996,
            "cvae_z_shortcut_ablation": {
                "v2_cvae_kl01_dr8_250": 52,
                "v2_cvae_kl01_rgbd10_250": 45,
                "v2_kl_at_t0": 0.541,
                "e4_kl_at_t0": 0.0,
            },
            "eval_sec": eval_sec,
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "training": {
            "dr_rgb_8ch": info_dr8,
            "dr_rgbd_10ch": info_rgbd10,
        },
        "summary": by_model_suite,
        "mcnemar": mcnemar,
        "rows": rows,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] {out_p} in {payload['protocol']['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
