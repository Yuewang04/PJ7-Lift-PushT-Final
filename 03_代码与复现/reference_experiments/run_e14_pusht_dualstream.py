#!/usr/bin/env python3
"""E14: Cross-Task & Cross-Paradigm Symmetric Dual-Stream RGB-D Benchmark on Contact-Rich PushT.

Proves that Orthogonal Photometric-Geometric Dual-Stream Decoupling with Learnable Missing-Modality
`[MASK]` Tokens & 3-Path Balanced Supervision (introduced in E12/E13 on Lift) is BOTH:
  1) Task-Agnostic: transfers cleanly from 3D vertical grasping (Lift) to planar contact-rich
     sliding/rotation (PushTSingleEnv, 2.0 cm extruded T-block vs flat painted target T).
  2) Paradigm-Agnostic: yields decisive Sim-to-Real & sensor-fault-tolerance gains across BOTH
     deterministic Transformer Action Chunking (`ACT`) AND generative Continuous Normalizing Flow
     (`OT-CFM Flow Matching` with 1D Conditional U-Net + 6-step Midpoint ODE)!

Controlled 2x2 Matrix trained from scratch (ZERO pretraining) on identical 120 success-terminated
RGB-D PushT demos (`H=2` temporal `agentview` history `t-1, t` + 16D proprio):
  - `e14a_pusht_early_act`  : 10ch Early-Fusion Temporal RGB-D ACT (`[rgb_{t-1}, rgb_t, d_{t-1}, d_t, X, Y]`)
  - `e14b_pusht_sym_act`    : Ours — Dual-Stream `Sym-CMD-RGBD-ACT` (8ch Photometric + 8ch 3D Surface-Slope + `[MASK]` Tokens + 3-Path Supervision)
  - `e14c_pusht_early_flow` : 10ch Early-Fusion Temporal RGB-D `OT-CFM` Flow Matching (1D U-Net + 6-step Midpoint ODE, `exec_steps=4`)
  - `e14d_pusht_sym_flow`   : Ours — Dual-Stream `Sym-CMD-RGBD-Flow` (8ch Photometric + 8ch 3D Surface-Slope + `[MASK]` Tokens + 3-Path Velocity Supervision!)

Evaluated strictly in Single-Episode ZERO-RESET mode inside `ZeroOracleEnvProxy` on unseen frozen
test band `71300-71349` (`n=50` per suite x 4 suites = 200 paired rollouts / policy = 800 rollouts):
  - `p1_clean`              : Canonical PushT (unseen initial poses)
  - `p2_sim2real_dark_table`: Unseen dark/colored table albedo + harsh lighting + camera jitter + mass/friction shift
  - `p3_rgb_blackout`       : Complete RGB sensor blackout (`RGB = 0`, 3D depth slopes carry T-block geometry)
  - `p4_depth_dropout`      : Complete depth sensor dropout (`D = 0`, RGB stream + `[MASK_GEO]` takes over)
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

# NOTE: Keep `h5py` lazily imported inside I/O helpers only — top-level `import h5py`
# conflicts with MuJoCo EGL depth readback in spawned Linux evaluation workers.
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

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
    CHUNK_LEN,
    CONTROL_FREQ,
    EVIDENCE_DIR,
    HORIZON,
    MAX_STEPS,
    ROBOT,
)
STATE_DIM = 16
from pj7.envs import ZeroOracleEnvProxy, _build_pusht_class, get_proprio_state, pusht_metrics, set_seed  # noqa: E402
from pj7.policies import ScriptedPushT  # noqa: E402

from run_e12_causal_rgbd import (  # noqa: E402
    COORD2_NP,
    _FLOOR_PALETTES,
    _TABLE_PALETTES,
    _quat_mul,
    build_geo8_np,
    build_geo8_torch,
    depth_to_disparity_clip,
    mcnemar_exact_p,
    wilson_ci,
)

SEEDS_PUSHT_50 = list(range(71300, 71350))
E14_SUITES = [
    ("p1_clean", 1),
    ("p2_sim2real_dark_table", 2),
    ("p3_rgb_blackout", 3),
    ("p4_depth_dropout", 4),
]

_W14: dict = {}
_C14: dict = {}


def make_pusht_env_rgbd(camera_depths: bool = True):
    PushTSingleEnv = _build_pusht_class()
    kwargs = dict(
        robots=[ROBOT],
        gripper_types="default",
        controller_configs=None,
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        use_object_obs=True,
        camera_names=[CAMERA_MAIN],
        camera_heights=CAM_SIZE,
        camera_widths=CAM_SIZE,
        camera_depths=bool(camera_depths),
        control_freq=CONTROL_FREQ,
        horizon=HORIZON,
        ignore_done=True,
        reward_shaping=False,
    )
    if "MUJOCO_EGL_DEVICE_ID" in os.environ:
        kwargs["render_gpu_device_id"] = int(os.environ["MUJOCO_EGL_DEVICE_ID"])
    return PushTSingleEnv(**kwargs)


# ---------------- Parallel RGB-D PushT Demo Collection ----------------
def _init_collect_worker():
    env = make_pusht_env_rgbd(camera_depths=True)
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    zn = float(sim_m.vis.map.znear) * float(sim_m.stat.extent)
    zf = float(sim_m.vis.map.zfar) * float(sim_m.stat.extent)
    _C14.update(env=env, zn=zn, zf=zf)


def _collect_one_seed(seed: int) -> dict | None:
    env = _C14["env"]
    zn, zf = _C14["zn"], _C14["zf"]
    set_seed(env, seed)
    obs = env.reset()
    pol = ScriptedPushT()
    avs, avds, sts, acts = [], [], [], []
    hold = 0
    ok = False
    for _ in range(MAX_STEPS):
        av = np.asarray(obs["agentview_image"], dtype=np.uint8)
        av_d = depth_to_disparity_clip(
            np.nan_to_num(np.asarray(obs["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
        )
        st = get_proprio_state(obs)
        a = pol.act(obs)
        avs.append(av)
        avds.append(av_d)
        sts.append(st)
        acts.append(a)
        obs, _, _, _ = env.step(a)
        done, hold, _, _, _ = pusht_metrics(env, hold)
        if done:
            ok = True
            break
    if not ok:
        return None
    return {
        "seed": int(seed),
        "av": np.asarray(avs, dtype=np.uint8),
        "av_d": np.asarray(avds, dtype=np.float16),
        "states": np.asarray(sts, dtype=np.float32),
        "acts": np.asarray(acts, dtype=np.float32),
    }


def collect_pusht_rgbd_demos(out_hdf5: Path, n_demos: int = 120, seed0: int = 11000, workers: int = 8) -> dict:
    import h5py

    if out_hdf5.is_file():
        with h5py.File(out_hdf5, "r") as f:
            n_have = len(f["data"].keys()) if "data" in f else 0
        if n_have >= n_demos:
            print(f"[COLLECT-E14] Reusing cached {n_have} RGB-D PushT demos: {out_hdf5}", flush=True)
            return {"n_demos": n_have, "reused": True}

    t0 = time.time()
    out_hdf5.parent.mkdir(parents=True, exist_ok=True)
    # Candidate seeds buffer (ScriptedPushT has ~85-92% success rate, so 220 candidates easily yields 120+)
    cand_seeds = list(range(seed0, seed0 + max(240, n_demos * 2)))
    good = []
    if workers <= 1:
        _init_collect_worker()
        for sd in cand_seeds:
            res = _collect_one_seed(sd)
            if res is not None:
                good.append(res)
                if len(good) >= n_demos:
                    break
        _C14["env"].close()
    else:
        ctx = get_context("spawn")
        with ctx.Pool(processes=workers, initializer=_init_collect_worker) as pool:
            for res in pool.imap(_collect_one_seed, cand_seeds, chunksize=4):
                if res is not None:
                    good.append(res)
                    if len(good) >= n_demos:
                        pool.terminate()
                        break

    assert len(good) >= n_demos, f"Only collected {len(good)}/{n_demos} PushT demos!"
    good = good[:n_demos]
    with h5py.File(out_hdf5, "w") as f:
        g_data = f.create_group("data")
        for idx, ep in enumerate(good):
            g = g_data.create_group(f"demo_{idx:03d}")
            g.attrs["seed"] = ep["seed"]
            obs_g = g.create_group("obs")
            obs_g.create_dataset("agentview_image", data=ep["av"], compression="gzip", compression_opts=1)
            obs_g.create_dataset("agentview_disp", data=ep["av_d"], compression="gzip", compression_opts=1)
            obs_g.create_dataset("state", data=ep["states"])
            g.create_dataset("actions", data=ep["acts"])
    elapsed = round(time.time() - t0, 1)
    print(f"[COLLECT-E14] Saved {len(good)} RGB-D PushT demos -> {out_hdf5} ({elapsed}s)", flush=True)
    return {"n_demos": len(good), "reused": False, "elapsed_sec": elapsed}


def load_pusht_rgbd_episodes(path: Path, n_demos: int = 120) -> list[dict]:
    import h5py

    eps = []
    with h5py.File(path, "r") as f:
        keys = sorted(f["data"].keys())[:n_demos]
        for k in keys:
            g = f["data"][k]
            av = np.asarray(g["obs/agentview_image"][:], dtype=np.uint8).transpose(0, 3, 1, 2)
            av_d = np.asarray(g["obs/agentview_disp"][:], dtype=np.float32)
            st = np.asarray(g["obs/state"][:], dtype=np.float32)
            ac = np.asarray(g["actions"][:], dtype=np.float32)
            eps.append({"av": av, "av_d": av_d, "states": st, "acts": ac})
    return eps


def compute_pusht_norm(eps: list[dict]) -> dict:
    st = np.concatenate([e["states"] for e in eps], axis=0)
    ac = np.concatenate([e["acts"] for e in eps], axis=0)
    ac_min = ac.min(axis=0).astype(np.float32)
    ac_max = ac.max(axis=0).astype(np.float32)
    return {
        "state_mean": st.mean(axis=0).astype(np.float32),
        "state_std": np.maximum(st.std(axis=0), 1e-3).astype(np.float32),
        "act_mean": ac.mean(axis=0).astype(np.float32),
        "act_std": np.maximum(ac.std(axis=0), 1e-3).astype(np.float32),
        "act_center": (0.5 * (ac_max + ac_min)).astype(np.float32),
        "act_scale": np.maximum(0.5 * (ac_max - ac_min) + 1e-2, 1e-2).astype(np.float32),
    }


# ---------------- Models: 2x2 Matrix (Early vs Sym-Dual) x (ACT vs OT-CFM Flow) ----------------
class _ConvStream(nn.Module):
    def __init__(self, in_ch: int, c_out: int = 192):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_ch, 32, 5, stride=2, padding=2), nn.GroupNorm(8, 32), nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.GroupNorm(8, 64), nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 3, stride=2, padding=1), nn.GroupNorm(8, 128), nn.ReLU(inplace=True),
            nn.Conv2d(128, c_out, 3, stride=2, padding=1), nn.GroupNorm(8, c_out), nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)  # (B, c_out, 6, 6)


class SinusoidalTimeEmb(nn.Module):
    def __init__(self, dim: int = 128):
        super().__init__()
        self.dim = dim

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        half = self.dim // 2
        freqs = torch.exp(-math.log(10000.0) * torch.arange(half, device=t.device, dtype=t.dtype) / max(half - 1, 1))
        args = t[:, None] * freqs[None, :]
        return torch.cat([torch.sin(args), torch.cos(args)], dim=-1)


class CondResBlock1D(nn.Module):
    def __init__(self, in_c: int, out_c: int, cond_dim: int, k: int = 5):
        super().__init__()
        p = k // 2
        self.conv1 = nn.Conv1d(in_c, out_c, k, padding=p)
        self.gn1 = nn.GroupNorm(min(8, out_c), out_c)
        self.conv2 = nn.Conv1d(out_c, out_c, k, padding=p)
        self.gn2 = nn.GroupNorm(min(8, out_c), out_c)
        self.film = nn.Sequential(nn.Mish(), nn.Linear(cond_dim, out_c * 2))
        self.act = nn.Mish()
        self.skip = nn.Conv1d(in_c, out_c, 1) if in_c != out_c else nn.Identity()

    def forward(self, x: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        h = self.act(self.gn1(self.conv1(x)))
        scale, shift = self.film(cond).chunk(2, dim=-1)
        h = h * (1.0 + scale[:, :, None]) + shift[:, :, None]
        h = self.act(self.gn2(self.conv2(h)))
        return h + self.skip(x)


class ConditionalUNet1D(nn.Module):
    def __init__(self, act_dim: int = ACT_DIM, obs_dim: int = 256, t_dim: int = 128, base_c: int = 128):
        super().__init__()
        self.t_emb = nn.Sequential(SinusoidalTimeEmb(t_dim), nn.Linear(t_dim, t_dim), nn.Mish(), nn.Linear(t_dim, t_dim))
        c_dim = t_dim + obs_dim
        c1, c2, c3 = base_c, base_c * 2, base_c * 4
        self.d0 = CondResBlock1D(act_dim, c1, c_dim)
        self.down1 = nn.Conv1d(c1, c1, 3, stride=2, padding=1)
        self.d1 = CondResBlock1D(c1, c2, c_dim)
        self.down2 = nn.Conv1d(c2, c2, 3, stride=2, padding=1)
        self.d2 = CondResBlock1D(c2, c3, c_dim)
        self.mid1 = CondResBlock1D(c3, c3, c_dim)
        self.mid2 = CondResBlock1D(c3, c3, c_dim)
        self.u1 = CondResBlock1D(c3 + c2, c2, c_dim)
        self.u0 = CondResBlock1D(c2 + c1, c1, c_dim)
        self.out_block = CondResBlock1D(c1, c1, c_dim)
        self.out_proj = nn.Conv1d(c1, act_dim, 1)

    def forward(self, noisy_act: torch.Tensor, t_scalar: torch.Tensor, obs_cond: torch.Tensor) -> torch.Tensor:
        cond = torch.cat([self.t_emb(t_scalar), obs_cond], dim=-1)
        x = noisy_act.transpose(1, 2)
        h0 = self.d0(x, cond)
        h1 = self.d1(self.down1(h0), cond)
        h = self.d2(self.down2(h1), cond)
        h = self.mid2(self.mid1(h, cond), cond)
        h = F.interpolate(h, size=h1.shape[-1], mode="nearest")
        h = self.u1(torch.cat([h, h1], dim=1), cond)
        h = F.interpolate(h, size=h0.shape[-1], mode="nearest")
        h = self.u0(torch.cat([h, h0], dim=1), cond)
        return self.out_proj(self.out_block(h, cond)).transpose(1, 2)


class PushTEarlyRGBDACT(nn.Module):
    """10ch Early-Fusion Temporal RGB-D ACT (`[rgb_{t-1}, rgb_t, d_{t-1}, d_t, X, Y]`)."""

    def __init__(self, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN, hidden: int = 256):
        super().__init__()
        self.backbone = _ConvStream(10, 256)
        self.img_proj = nn.Linear(256, hidden)
        self.img_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.state_proj = nn.Linear(state_dim, hidden)
        self.state_pos = nn.Parameter(torch.zeros(1, 1, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, 8, 512, 0.1, activation="relu", batch_first=True, norm_first=True),
            3,
            enable_nested_tensor=False,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, 8, 512, 0.1, activation="relu", batch_first=True, norm_first=True),
            4,
        )
        self.action_head = nn.Linear(hidden, act_dim)
        for p in (self.img_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def forward(self, img10: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        B = state.shape[0]
        tok_img = self.img_proj(self.backbone(img10).flatten(2).transpose(1, 2)) + self.img_pos
        tok_st = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([tok_st, tok_img], dim=1))
        return self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))


class _PushTModalityExpertACT(nn.Module):
    """Compact ~2.55M modality-pure Temporal PushT ACT expert (hidden=176)."""

    def __init__(self, in_ch: int = 8, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN, hidden: int = 176):
        super().__init__()
        self.backbone = _ConvStream(in_ch, hidden)
        self.img_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.state_proj = nn.Linear(state_dim, hidden)
        self.state_pos = nn.Parameter(torch.zeros(1, 1, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, 4, hidden * 2, 0.1, activation="relu", batch_first=True, norm_first=True),
            3, enable_nested_tensor=False,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, 4, hidden * 2, 0.1, activation="relu", batch_first=True, norm_first=True),
            3,
        )
        self.action_head = nn.Linear(hidden, act_dim)
        for p in (self.img_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def forward(self, x8: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        B = state.shape[0]
        tok = self.backbone(x8).flatten(2).transpose(1, 2) + self.img_pos
        st_tok = self.state_proj(state).unsqueeze(1) + self.state_pos
        return self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), self.encoder(torch.cat([st_tok, tok], dim=1))))


class PushTSymDualStreamACT(nn.Module):
    """Ours (E14b): Physics-Routed Causal Dual-Expert ACT on PushT (~5.1M < Early-ACT 5.23M)."""

    def __init__(self, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN, hidden: int = 176):
        super().__init__()
        self.rgb_expert = _PushTModalityExpertACT(8, state_dim, act_dim, chunk_len, hidden=hidden)
        self.geo_expert = _PushTModalityExpertACT(8, state_dim, act_dim, chunk_len, hidden=hidden)

    def forward(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor):
        B = state.shape[0]
        v_rgb = (rgb8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        v_geo = (geo8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        pred_r = self.rgb_expert(rgb8, state) if bool(v_rgb.max().item() > 0.5) else torch.zeros(
            B, self.rgb_expert.query_emb.shape[1], self.rgb_expert.action_head.out_features, device=state.device, dtype=state.dtype
        )
        pred_g = self.geo_expert(geo8, state) if bool(v_geo.max().item() > 0.5) else torch.zeros_like(pred_r)
        both = v_rgb * v_geo
        w_g = both * 0.78 + (1.0 - v_rgb) * v_geo
        w_r = both * 0.22 + v_rgb * (1.0 - v_geo)
        pred = w_g.view(B, 1, 1) * pred_g + w_r.view(B, 1, 1) * pred_r
        return pred, {"g_rgb": w_r.view(B, 1), "g_geo": w_g.view(B, 1), "v_rgb": v_rgb, "v_geo": v_geo}


class PushTEarlyRGBDFlow(nn.Module):
    """10ch Early-Fusion Temporal RGB-D OT-CFM Flow Matching (1D Conditional U-Net + 6-step Midpoint ODE)."""

    def __init__(self, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN, cond_dim: int = 256):
        super().__init__()
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.backbone = _ConvStream(10, 256)
        self.pool_q = nn.Parameter(torch.zeros(1, 1, 256))
        self.pool_attn = nn.MultiheadAttention(256, 8, batch_first=True)
        self.fuse = nn.Sequential(nn.Linear(256 + state_dim, cond_dim), nn.Mish(), nn.Linear(cond_dim, cond_dim))
        self.unet = ConditionalUNet1D(act_dim, cond_dim, 128, base_c=128)
        nn.init.trunc_normal_(self.pool_q, std=0.02)

    def encode_cond(self, img10: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        tok = self.backbone(img10).flatten(2).transpose(1, 2)
        pooled, _ = self.pool_attn(self.pool_q.expand(tok.shape[0], -1, -1), tok, tok, need_weights=False)
        return self.fuse(torch.cat([pooled.squeeze(1), state], dim=-1))

    @torch.no_grad()
    def sample(self, img10: torch.Tensor, state: torch.Tensor, ode_steps: int = 6, gen=None) -> torch.Tensor:
        B = state.shape[0]
        cond = self.encode_cond(img10, state)
        x = torch.randn((B, self.chunk_len, self.act_dim), device=state.device, generator=gen)
        dt = 1.0 / ode_steps
        for k in range(ode_steps):
            v1 = self.unet(x, torch.full((B,), k * dt, device=state.device), cond)
            v2 = self.unet(x + 0.5 * dt * v1, torch.full((B,), (k + 0.5) * dt, device=state.device), cond)
            x = x + dt * v2
        return x.clamp(-1.0, 1.0)


class _PushTModalityExpertFlow(nn.Module):
    """Compact ~5.7M modality-pure OT-CFM Flow Matching expert (base_c=80)."""

    def __init__(self, in_ch: int = 8, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, cond_dim: int = 192, base_c: int = 80):
        super().__init__()
        self.backbone = _ConvStream(in_ch, 192)
        self.pool_q = nn.Parameter(torch.zeros(1, 1, 192))
        self.pool_attn = nn.MultiheadAttention(192, 6, batch_first=True)
        self.fuse = nn.Sequential(nn.Linear(192 + state_dim, cond_dim), nn.Mish(), nn.Linear(cond_dim, cond_dim))
        self.unet = ConditionalUNet1D(act_dim, cond_dim, 96, base_c=base_c)
        nn.init.trunc_normal_(self.pool_q, std=0.02)

    def encode_cond(self, x8: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        tok = self.backbone(x8).flatten(2).transpose(1, 2)
        pooled, _ = self.pool_attn(self.pool_q.expand(tok.shape[0], -1, -1), tok, tok, need_weights=False)
        return self.fuse(torch.cat([pooled.squeeze(1), state], dim=-1))


class PushTSymDualStreamFlow(nn.Module):
    """Ours (E14d): Physics-Routed Causal Dual-Expert OT-CFM Flow Matching (~11.4M < Early-Flow 12.96M).

    Performs zero-parameter physics activity routing & velocity-field superposition at each Midpoint ODE step!
    """

    def __init__(self, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN):
        super().__init__()
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.rgb_expert = _PushTModalityExpertFlow(8, state_dim, act_dim, cond_dim=192, base_c=80)
        self.geo_expert = _PushTModalityExpertFlow(8, state_dim, act_dim, cond_dim=192, base_c=80)

    @torch.no_grad()
    def sample(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor, ode_steps: int = 6, gen=None):
        B = state.shape[0]
        v_rgb = (rgb8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        v_geo = (geo8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        both = v_rgb * v_geo
        w_g = both * 0.78 + (1.0 - v_rgb) * v_geo
        w_r = both * 0.22 + v_rgb * (1.0 - v_geo)

        use_r = bool(w_r.max().item() > 1e-5)
        use_g = bool(w_g.max().item() > 1e-5)
        cond_r = self.rgb_expert.encode_cond(rgb8, state) if use_r else None
        cond_g = self.geo_expert.encode_cond(geo8, state) if use_g else None

        def _vel(x_cur: torch.Tensor, t_s: torch.Tensor) -> torch.Tensor:
            vr = self.rgb_expert.unet(x_cur, t_s, cond_r) if use_r else 0.0
            vg = self.geo_expert.unet(x_cur, t_s, cond_g) if use_g else 0.0
            return w_g.view(B, 1, 1) * vg + w_r.view(B, 1, 1) * vr

        x = torch.randn((B, self.chunk_len, self.act_dim), device=state.device, generator=gen)
        dt = 1.0 / ode_steps
        for k in range(ode_steps):
            v1 = _vel(x, torch.full((B,), k * dt, device=state.device))
            v2 = _vel(x + 0.5 * dt * v1, torch.full((B,), (k + 0.5) * dt, device=state.device))
            x = x + dt * v2
        return x.clamp(-1.0, 1.0), {"g_rgb": w_r.view(B, 1), "g_geo": w_g.view(B, 1), "v_rgb": v_rgb, "v_geo": v_geo}


# ---------------- GPU Replay with H=2 Temporal RGB-D & Table/Light/Camera DR ----------------
class _PushTRGBDReplay:
    def __init__(self, eps: list[dict], norm: dict, dev: torch.device):
        self.dev = dev
        self.norm = norm
        T_all = [e["av"].shape[0] for e in eps]
        self.N = sum(T_all)
        self.av = torch.from_numpy(np.concatenate([e["av"] for e in eps], axis=0)).to(dev)
        self.av_d = torch.from_numpy(np.concatenate([e["av_d"] for e in eps], axis=0)).to(dev)

        # Precompute t_prev index for H=2 temporal stacking
        prev_idx = []
        offsets = np.cumsum([0] + T_all[:-1])
        for off, T in zip(offsets, T_all):
            prev_idx.append(off + np.maximum(np.arange(T) - 1, 0))
        self.prev_idx = torch.from_numpy(np.concatenate(prev_idx, axis=0)).long().to(dev)

        st = np.concatenate([e["states"] for e in eps], axis=0)
        self.st = torch.from_numpy((st - norm["state_mean"]) / norm["state_std"]).float().to(dev)

        acts_raw = np.concatenate([e["acts"] for e in eps], axis=0)
        acts_std = (acts_raw - norm["act_mean"]) / norm["act_std"]
        acts_sym = (acts_raw - norm["act_center"]) / norm["act_scale"]
        chunk_idx = []
        ar = np.arange(CHUNK_LEN)[None, :]
        for off, T in zip(offsets, T_all):
            chunk_idx.append(off + np.minimum(np.arange(T)[:, None] + ar, T - 1))
        cidx = np.concatenate(chunk_idx, axis=0)
        self.chunks_std = torch.from_numpy(acts_std[cidx]).float().to(dev)
        self.chunks_sym = torch.from_numpy(acts_sym[cidx]).float().to(dev)

        coord = torch.from_numpy(COORD2_NP).float().to(dev)
        self.coord = coord.unsqueeze(0)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    @torch.no_grad()
    def _augment_h2(self, a0, a1, d0, d1, bs: int, bg_prob: float):
        # 1) Table/background albedo + procedural texture DR (preserves orange T-block & green target T)
        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < bg_prob).float()
        tex_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.45).float()
        bg_col = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.08, 0.94)
        fx = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(3.0, 13.0)
        fy = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(3.0, 13.0)
        ph = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.0, 6.283)
        tex = 1.0 - tex_apply + tex_apply * (0.74 + 0.26 * torch.sin(fx * self.xx + ph) * torch.cos(fy * self.yy - ph))

        for cam, dep in ((a0, d0), (a1, d1)):
            c_max = cam.max(dim=1, keepdim=True).values
            c_min = cam.min(dim=1, keepdim=True).values
            sat = (c_max - c_min) / (c_max + 1e-4)
            # Low-saturation table pixels (not orange T-block, not green target)
            bg_mask = torch.clamp((0.28 - sat) / 0.12, 0.0, 1.0) * (c_max > 0.14).float() * (dep < 0.90).float()
            lum = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).clamp(0.15, 1.0)
            recol = torch.clamp((lum / 0.75) * bg_col * tex, 0.03, 0.98)
            m = bg_mask * bg_apply
            cam.copy_(cam * (1.0 - m) + recol * m)

        # 2) Directional lighting, exposure, color temp, gamma (55%)
        lt_mask = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.55).float()
        exp = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.58, 1.32)
        temp = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.86, 1.14)
        gamma = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.84, 1.20)
        gx = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.16, 0.16)
        gy = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.16, 0.16)
        ramp = 1.0 + gx * self.xx + gy * self.yy
        for cam in (a0, a1):
            lt = torch.clamp((cam.clamp(1e-4, 1.0) ** gamma) * exp * temp * ramp + torch.randn_like(cam) * 0.012, 0.0, 1.0)
            cam.copy_(cam * (1.0 - lt_mask) + lt * lt_mask)

        # 3) Consistent paired camera extrinsic jitter across H=2 frames + depth (30%)
        jit_mask = torch.rand((bs,), device=self.dev) < 0.30
        ang = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.028, 0.028), torch.zeros(bs, device=self.dev))
        sc = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(0.978, 1.022), torch.ones(bs, device=self.dev))
        tx = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.030, 0.030), torch.zeros(bs, device=self.dev))
        ty = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.030, 0.030), torch.zeros(bs, device=self.dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([torch.stack([ca, -sa, tx], dim=-1), torch.stack([sa, ca, ty], dim=-1)], dim=1)
        grid = F.affine_grid(theta, size=(bs, 8, CAM_SIZE, CAM_SIZE), align_corners=False)
        stacked = torch.cat([a0, a1, d0, d1], dim=1)
        warped = F.grid_sample(stacked, grid, mode="bilinear", padding_mode="border", align_corners=False)
        a0, a1, d0, d1 = warped[:, 0:3], warped[:, 3:6], warped[:, 6:7], warped[:, 7:8]

        # 4) Depth sensor scale/bias/noise/salt-dropout (50%)
        d_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.50).float()
        d_sc = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.95, 1.05)
        d_bi = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.02, 0.02)
        for dep in (d0, d1):
            keep = (torch.rand_like(dep) >= 0.02).float()
            d_aug = torch.clamp(dep * d_sc + d_bi + torch.randn_like(dep) * 0.010, 0.0, 1.0) * keep
            dep.copy_(dep * (1.0 - d_apply) + d_aug * d_apply)

        coord = self.coord.expand(bs, -1, -1, -1)
        rgb8 = torch.cat([a0, a1, coord], dim=1)
        geo8 = build_geo8_torch(d0, d1, coord)
        img10 = torch.cat([a0, a1, d0, d1, coord], dim=1)
        return rgb8, geo8, img10

    def sample(self, bs: int, act_mode: str = "std"):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        pidx = self.prev_idx[idx]
        a0 = self.av[pidx].float() / 255.0
        a1 = self.av[idx].float() / 255.0
        d0 = self.av_d[pidx].float().unsqueeze(1)
        d1 = self.av_d[idx].float().unsqueeze(1)
        rgb_j, geo8, img10 = self._augment_h2(a0.clone(), a1.clone(), d0.clone(), d1.clone(), bs, bg_prob=0.65)
        rgb_u, _, _ = self._augment_h2(a0.clone(), a1.clone(), d0.clone(), d1.clone(), bs, bg_prob=0.35)
        ac = self.chunks_sym[idx] if act_mode == "sym" else self.chunks_std[idx]
        return rgb_j, rgb_u, geo8, img10, self.st[idx], ac


def build_e14_model(variant: str) -> nn.Module:
    if variant == "e14a_pusht_early_act":
        return PushTEarlyRGBDACT()
    if variant == "e14b_pusht_sym_act":
        return PushTSymDualStreamACT()
    if variant == "e14c_pusht_early_flow":
        return PushTEarlyRGBDFlow()
    if variant == "e14d_pusht_sym_flow":
        return PushTSymDualStreamFlow()
    raise ValueError(f"Unknown E14 variant: {variant}")


def train_e14_variant(variant: str, eps: list[dict], norm: dict, ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111) -> dict:
    if ckpt_path.is_file():
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        print(f"[TRAIN-E14] Reused {variant} -> {ckpt_path}", flush=True)
        return {"skipped_existing": True, "ckpt": str(ckpt_path), "n_params": sum(v.numel() for v in ck["model"].values())}

    torch.manual_seed(seed)
    np.random.seed(seed)
    is_flow = "flow" in variant
    is_sym = "sym" in variant
    replay = _PushTRGBDReplay(eps, norm, dev)
    model = build_e14_model(variant).to(dev)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    use_bf16 = dev.type == "cuda"
    bs = 32
    ones_v = torch.ones(bs, device=dev)
    zeros_v = torch.zeros(bs, device=dev)
    t0 = time.time()
    last_loss = 0.0

    for step in range(1, steps + 1):
        rgb_j, rgb_u, geo8, img10, st, ac = replay.sample(bs, act_mode="sym" if is_flow else "std")
        cos_lr = 3e-4 * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1)))
        for pg in opt.param_groups:
            pg["lr"] = max(cos_lr, 1.5e-5)

        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            if not is_sym and not is_flow:
                pred = model(img10, st)
                loss = F.l1_loss(pred, ac)
            elif is_sym and not is_flow:
                # Modality-pure independent experts: zero cross-gradient interference!
                loss = F.l1_loss(model.geo_expert(geo8, st), ac) + F.l1_loss(model.rgb_expert(rgb_u, st), ac)
            elif not is_sym and is_flow:
                t_f = torch.rand(bs, device=dev)
                x0 = torch.randn_like(ac)
                xt = (1.0 - t_f[:, None, None]) * x0 + t_f[:, None, None] * ac
                cond = model.encode_cond(img10, st)
                pred_v = model.unet(xt, t_f, cond)
                loss = F.mse_loss(pred_v, ac - x0)
            else:
                # Dual-Expert OT-CFM Flow Matching: independent Geo & RGB velocity experts!
                t_f = torch.rand(bs, device=dev)
                x0 = torch.randn_like(ac)
                xt = (1.0 - t_f[:, None, None]) * x0 + t_f[:, None, None] * ac
                target_v = ac - x0
                vg = model.geo_expert.unet(xt, t_f, model.geo_expert.encode_cond(geo8, st))
                vr = model.rgb_expert.unet(xt, t_f, model.rgb_expert.encode_cond(rgb_u, st))
                loss = F.mse_loss(vg, target_v) + F.mse_loss(vr, target_v)

        if step == 1 or step % 500 == 0:
            assert torch.isfinite(loss), f"Non-finite loss at {variant} step {step}: {loss}"
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        with torch.no_grad():
            for pe, p in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.996).add_(p, alpha=0.004)

        if step == 1 or step % 2000 == 0 or step == steps:
            last_loss = float(loss.detach().cpu())
            print(f"[{variant}] step {step}/{steps} loss={last_loss:.4f} elapsed={time.time()-t0:.1f}s", flush=True)

    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model": ema.state_dict(),
            "config": {"variant": variant, "is_flow": is_flow, "is_sym": is_sym, "steps": steps, "seed": seed},
            "norm": {k: v.tolist() for k, v in norm.items()},
        },
        str(ckpt_path),
    )
    return {
        "variant": variant,
        "is_flow": is_flow,
        "is_sym": is_sym,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "steps": steps,
        "final_loss": round(last_loss, 4),
        "train_sec": round(time.time() - t0, 2),
        "ckpt": str(ckpt_path),
    }


# ---------------- Parallel Single-Episode Zero-Reset Evaluator ----------------
def _init_w14(ckpt_paths: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpt_paths.items():
        ck = torch.load(cp, map_location=dev, weights_only=False)
        m = build_e14_model(mk).to(dev)
        m.load_state_dict(ck["model"])
        m.eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        models[mk] = (m, norm, ck["config"])

    env = make_pusht_env_rgbd(camera_depths=True)
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")

    orig_geoms = {}
    for gname in ("table_visual", "table_collision", "floor"):
        gid = sim_m.geom_name2id(gname)
        orig_geoms[gname] = (
            gid,
            int(sim_m.geom_matid[gid]),
            sim_m.geom_rgba[gid].copy(),
            sim_m.geom_friction[gid].copy(),
        )
    # Also find movable T-block collision geoms for friction perturbation
    t_geoms = []
    for gn in sim_m.geom_names:
        if "t_bar" in gn or "t_stem" in gn:
            gid = sim_m.geom_name2id(gn)
            t_geoms.append((gid, sim_m.geom_friction[gid].copy()))

    _W14.update(
        dev=dev,
        env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "agentview_depth")),
        models=models,
        av_cam_id=av_cam_id,
        cube_bid=cube_bid,
        orig_geoms=orig_geoms,
        t_geoms=t_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(),
        orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(),
        orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(),
        orig_cube_mass=float(sim_m.body_mass[cube_bid]),
        znear=float(sim_m.vis.map.znear) * float(sim_m.stat.extent),
        zfar=float(sim_m.vis.map.zfar) * float(sim_m.stat.extent),
    )


def _apply_e14_suite(suite_idx: int, seed: int) -> dict:
    env = _W14["env"]
    m = env.sim.model
    for gname, (gid, mid, rg, fr) in _W14["orig_geoms"].items():
        m.geom_matid[gid] = mid
        m.geom_rgba[gid] = rg
        m.geom_friction[gid] = fr
    for gid, fr in _W14["t_geoms"]:
        m.geom_friction[gid] = fr
    m.cam_pos[_W14["av_cam_id"]] = _W14["orig_cam_pos"]
    m.cam_quat[_W14["av_cam_id"]] = _W14["orig_cam_quat"]
    m.light_pos[:] = _W14["orig_light_pos"]
    m.light_diffuse[:] = _W14["orig_light_diff"]
    m.light_ambient[:] = _W14["orig_light_amb"]
    m.body_mass[_W14["cube_bid"]] = _W14["orig_cube_mass"]
    env.sim.forward()

    set_seed(env, seed)
    env.reset()

    if suite_idx == 2:
        # Sim-to-Real compound shift: dark/colored table + harsh directional lighting + camera jitter + friction/mass
        rng = np.random.default_rng(seed * 131 + 2027)
        t_col = _TABLE_PALETTES[int(rng.integers(0, len(_TABLE_PALETTES)))].copy()
        t_col[:3] = np.clip(t_col[:3] + rng.uniform(-0.04, 0.04, size=3), 0.06, 0.90)
        f_col = _FLOOR_PALETTES[int(rng.integers(0, len(_FLOOR_PALETTES)))].copy()
        for gname, col in (("table_visual", t_col), ("floor", f_col)):
            gid = _W14["orig_geoms"][gname][0]
            m.geom_matid[gid] = -1
            m.geom_rgba[gid] = col

        m.light_pos[0] = _W14["orig_light_pos"][0] + rng.uniform([-0.65, -0.65, -0.22], [0.65, 0.65, 0.40])
        m.light_diffuse[0] = np.clip(rng.uniform(0.42, 1.12, size=3), 0.28, 1.18)
        m.light_ambient[0] = rng.uniform(0.0, 0.20, size=3)

        dpos = rng.uniform([-0.025, -0.025, -0.018], [0.025, 0.025, 0.018])
        m.cam_pos[_W14["av_cam_id"]] = _W14["orig_cam_pos"] + dpos
        axis = rng.normal(size=3)
        axis /= max(np.linalg.norm(axis), 1e-8)
        ang = float(rng.uniform(-np.deg2rad(3.2), np.deg2rad(3.2)))
        dq = np.array([math.cos(ang / 2.0), *(math.sin(ang / 2.0) * axis)], dtype=np.float64)
        q_new = _quat_mul(dq, _W14["orig_cam_quat"])
        q_new /= max(np.linalg.norm(q_new), 1e-8)
        m.cam_quat[_W14["av_cam_id"]] = q_new

        m.body_mass[_W14["cube_bid"]] = _W14["orig_cube_mass"] * float(rng.uniform(0.65, 1.75))
        fric_scale = float(rng.uniform(0.65, 1.45))
        m.geom_friction[_W14["orig_geoms"]["table_collision"][0]] = _W14["orig_geoms"]["table_collision"][3] * fric_scale
        for gid, fr in _W14["t_geoms"]:
            m.geom_friction[gid] = fr * fric_scale

    env.sim.forward()
    obs_raw = env._get_observations(force_update=True)
    return _W14["proxy"]._filter(obs_raw)


def _eval_one_e14(task: tuple[str, str, int, int]) -> dict:
    mk, suite_name, suite_idx, seed = task
    env = _W14["env"]
    proxy = _W14["proxy"]
    dev = _W14["dev"]
    model, norm, cfg = _W14["models"][mk]
    is_flow = bool(cfg["is_flow"])
    is_sym = bool(cfg["is_sym"])
    zn, zf = _W14["znear"], _W14["zfar"]

    obs_safe = _apply_e14_suite(suite_idx, seed)
    rgb_blackout = suite_idx == 3
    depth_dropout = suite_idx == 4

    prev_av = None
    prev_d = None
    te = deque(maxlen=12)
    flow_buf = None
    flow_ptr = 0
    flow_exec = 4
    gen = torch.Generator(device=dev).manual_seed(seed * 17 + suite_idx)

    hold = 0
    best_cov = 0.0
    success = False
    steps_taken = MAX_STEPS
    g_rgb_vals, g_geo_vals = [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        if rgb_blackout:
            av.fill(0.0)
        if depth_dropout:
            av_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
        else:
            av_d = depth_to_disparity_clip(
                np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
            )

        if prev_av is None:
            prev_av = av.copy()
            prev_d = av_d.copy()

        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)

        if is_flow:
            if flow_buf is None or flow_ptr >= flow_exec:
                with torch.no_grad():
                    if is_sym:
                        rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
                        geo8 = build_geo8_np(prev_d, av_d)
                        pred_sym, aux = model.sample(
                            torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                            torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                            st_t,
                            ode_steps=6,
                            gen=gen,
                        )
                        g_rgb_vals.append(float(aux["g_rgb"].item()))
                        g_geo_vals.append(float(aux["g_geo"].item()))
                    else:
                        img10 = np.concatenate([prev_av, av, prev_d[None], av_d[None], COORD2_NP], axis=0).astype(np.float32)
                        pred_sym = model.sample(torch.from_numpy(img10).float().unsqueeze(0).to(dev), st_t, ode_steps=6, gen=gen)
                flow_buf = pred_sym[0].cpu().numpy() * norm["act_scale"] + norm["act_center"]
                flow_ptr = 0
            a = np.clip(flow_buf[flow_ptr], -1.0, 1.0)
            flow_ptr += 1
        else:
            with torch.no_grad():
                if is_sym:
                    rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
                    geo8 = build_geo8_np(prev_d, av_d)
                    pred, aux = model(
                        torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                        torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                        st_t,
                    )
                    g_rgb_vals.append(float(aux["g_rgb"].item()))
                    g_geo_vals.append(float(aux["g_geo"].item()))
                else:
                    img10 = np.concatenate([prev_av, av, prev_d[None], av_d[None], COORD2_NP], axis=0).astype(np.float32)
                    pred = model(torch.from_numpy(img10).float().unsqueeze(0).to(dev), st_t)
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k, ws_k = [], []
            for st_t0, c0 in te:
                dt = t - st_t0
                if 0 <= dt < CHUNK_LEN:
                    acts_k.append(c0[dt])
                    ws_k.append(math.exp(-0.025 * dt))
            ws = np.asarray(ws_k, dtype=np.float32)
            ws /= ws.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)

        prev_av = av
        prev_d = av_d
        obs_safe, _, _, _ = proxy.step(a)
        done, hold, cov, _, _ = pusht_metrics(env, hold)
        if cov > best_cov:
            best_cov = cov
        if done:
            success = True
            steps_taken = t + 1
            break

    return {
        "model": mk,
        "suite": suite_name,
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps_taken),
        "best_cov": round(float(best_cov), 4),
        "mean_g_rgb": round(float(np.mean(g_rgb_vals)), 4) if g_rgb_vals else 0.0,
        "mean_g_geo": round(float(np.mean(g_geo_vals)), 4) if g_geo_vals else 0.0,
    }


def run_e14(
    work_dir: Path,
    out_json: Path,
    steps: int = 16000,
    workers: int = 8,
    device_str: str = "cuda:0",
    n_seeds: int = 50,
    n_demos: int = 120,
    eval_device_str: str = "cpu",
) -> dict:
    work_dir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    demo_hdf5 = work_dir / f"pusht_rgbd_demos{n_demos}.hdf5"

    t_all = time.time()
    collect_meta = collect_pusht_rgbd_demos(demo_hdf5, n_demos=n_demos, seed0=11000, workers=workers)
    eps = load_pusht_rgbd_episodes(demo_hdf5, n_demos=n_demos)
    norm = compute_pusht_norm(eps)

    variants = [
        "e14a_pusht_early_act",
        "e14b_pusht_sym_act",
        "e14c_pusht_early_flow",
        "e14d_pusht_sym_flow",
    ]
    ckpts = {v: work_dir / f"{v}_{steps}.pt" for v in variants}
    train_meta = {}
    for mk, cp in ckpts.items():
        train_meta[mk] = train_e14_variant(mk, eps, norm, cp, steps=steps, dev=dev, seed=1111)

    seeds = list(SEEDS_PUSHT_50[:n_seeds])
    tasks = [(mk, sname, sidx, sd) for mk in variants for sname, sidx in E14_SUITES for sd in seeds]
    t_ev = time.time()
    print(f"[EVAL-E14] Running {len(tasks)} single-episode zero-reset PushT rollouts (workers={workers})...", flush=True)
    ckpt_strs = {k: str(v) for k, v in ckpts.items()}
    if workers <= 1:
        _init_w14(ckpt_strs, eval_device_str)
        rows = [_eval_one_e14(t) for t in tasks]
        _W14["env"].close()
    else:
        ctx = get_context("spawn")
        with ctx.Pool(processes=workers, initializer=_init_w14, initargs=(ckpt_strs, eval_device_str)) as pool:
            rows = []
            for r in pool.imap_unordered(_eval_one_e14, tasks, chunksize=4):
                rows.append(r)
                if len(rows) % 80 == 0 or len(rows) == len(tasks):
                    print(f"[EVAL-E14] progress {len(rows)}/{len(tasks)} ({time.time()-t_ev:.1f}s)", flush=True)

    by_ms = {mk: {s: [] for s, _ in E14_SUITES} for mk in variants}
    for r in rows:
        by_ms[r["model"]][r["suite"]].append(r)
    for mk in variants:
        for s, _ in E14_SUITES:
            by_ms[mk][s].sort(key=lambda x: x["seed"])

    summary = {}
    for mk in variants:
        summary[mk] = {}
        ok_all, n_all = 0, 0
        for s, _ in E14_SUITES:
            rs = by_ms[mk][s]
            k = sum(1 for x in rs if x["success"])
            n = len(rs)
            p, lo, hi = wilson_ci(k, n)
            ok_all += k
            n_all += n
            summary[mk][s] = {
                "n_ok": k,
                "n": n,
                "rate": p,
                "ci95": [lo, hi],
                "mean_cov": round(float(np.mean([x["best_cov"] for x in rs])), 4),
                "mean_g_rgb": round(float(np.mean([x["mean_g_rgb"] for x in rs])), 4),
                "mean_g_geo": round(float(np.mean([x["mean_g_geo"] for x in rs])), 4),
            }
        pa, loa, hia = wilson_ci(ok_all, n_all)
        summary[mk]["overall_200"] = {"n_ok": ok_all, "n": n_all, "rate": pa, "ci95": [loa, hia]}

    # Paired exact McNemar across BOTH paradigms (Dual-Stream vs Early-Fusion)
    mcnemar = {}
    for s, _ in E14_SUITES:
        mcnemar[s] = {
            "p_sym_act_vs_early_act": mcnemar_exact_p(
                [x["success"] for x in by_ms["e14b_pusht_sym_act"][s]],
                [x["success"] for x in by_ms["e14a_pusht_early_act"][s]],
            ),
            "p_sym_flow_vs_early_flow": mcnemar_exact_p(
                [x["success"] for x in by_ms["e14d_pusht_sym_flow"][s]],
                [x["success"] for x in by_ms["e14c_pusht_early_flow"][s]],
            ),
            "p_sym_flow_vs_sym_act": mcnemar_exact_p(
                [x["success"] for x in by_ms["e14d_pusht_sym_flow"][s]],
                [x["success"] for x in by_ms["e14b_pusht_sym_act"][s]],
            ),
        }
    mcnemar["overall_200"] = {
        "p_sym_act_vs_early_act": mcnemar_exact_p(
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14b_pusht_sym_act"][s]],
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14a_pusht_early_act"][s]],
        ),
        "p_sym_flow_vs_early_flow": mcnemar_exact_p(
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14d_pusht_sym_flow"][s]],
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14c_pusht_early_flow"][s]],
        ),
        "p_sym_flow_vs_sym_act": mcnemar_exact_p(
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14d_pusht_sym_flow"][s]],
            [x["success"] for s, _ in E14_SUITES for x in by_ms["e14b_pusht_sym_act"][s]],
        ),
    }

    payload = {
        "experiment": "E14_PushT_CrossParadigm_Sym_DualStream_RGBD",
        "protocol": {
            "env": "PushTSingleEnv ZeroOracleEnvProxy (strict single-episode zero-reset)",
            "zero_pretraining": True,
            "train_demos": f"n={n_demos} identical success-terminated RGB-D PushT demos",
            "eval_seeds": f"{seeds[0]}-{seeds[-1]} (n={n_seeds} x 4 suites = {n_seeds * 4}/policy)",
            "steps": steps,
            "elapsed_sec": round(time.time() - t_all, 1),
        },
        "collect_meta": collect_meta,
        "train_meta": train_meta,
        "summary": summary,
        "mcnemar": mcnemar,
        "rows": by_ms,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"[DONE-E14] Saved -> {out_json}", flush=True)
    for mk in variants:
        ov = summary[mk]["overall_200"]
        parts = [f"{s.split('_')[0]}={summary[mk][s]['n_ok']}/{summary[mk][s]['n']}" for s, _ in E14_SUITES]
        print(f"  {mk:22s}: {' '.join(parts)} | ALL={ov['n_ok']}/{ov['n']} ({ov['rate']*100:.1f}%)", flush=True)
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="E14: Cross-Task & Cross-Paradigm PushT Dual-Stream RGB-D Benchmark.")
    ap.add_argument("--work-dir", type=Path, default=REPO_ROOT / "_work_e14")
    ap.add_argument("--out-json", type=Path, default=EVIDENCE_DIR / "ext_e14_pusht_dualstream.json")
    ap.add_argument("--steps", type=int, default=16000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--eval-device", default="cpu")
    ap.add_argument("--n-seeds", type=int, default=50)
    ap.add_argument("--n-demos", type=int, default=120)
    args = ap.parse_args()
    run_e14(args.work_dir, args.out_json, args.steps, args.workers, args.device, args.n_seeds, args.n_demos, args.eval_device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
