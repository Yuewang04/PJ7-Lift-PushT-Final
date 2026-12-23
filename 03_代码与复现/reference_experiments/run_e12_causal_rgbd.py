#!/usr/bin/env python3
"""E12: Causal Modality-Decoupled Dual-Stream RGB-D ACT (CMD-RGBD-ACT).

Addresses Cross-Modal Shortcut Collapse (RGB dominance over 3D depth geometry in early-fusion
CNNs) with zero external pretraining, zero oracle (ZeroOracleEnvProxy), and the EXACT same 50
scripted RGB-D Lift demonstrations (seeds 5000-5049) used in E10:

  Architecture (CMD-RGBD-ACT, ~6.95M params — lighter than 7.58M early-fusion ACT):
    1) Orthogonal Dual-Stream Encoders:
       - Photometric Stream: [agentview_rgb(3), wrist_rgb(3), X, Y] (8ch) -> 36 tokens (6x6)
       - Geometric Stream:   [av_d, dx_av, dy_av, wr_d, dx_wr, dy_wr, X, Y] (8ch) -> 36 tokens (6x6)
    2) Stream Self-Reliability Gates (g_rgb, g_geo in (0,1)) computed strictly from each stream's
       own input energy and token norms, gating tokens before 4-layer Transformer fusion (73 tokens).
    3) Zero-CVAE Deterministic Decoding (no dead 1.08M posterior branch; immune to E10 KL shortcut).
  Training Objective (12,000 steps, seed=1111, EMA=0.996):
    - Depth-Plane-Aware Procedural Table/Background Texture & Full-Range Albedo DR (fixes E10 <0.88 mask gap)
    - Symmetric Modality Dropout + Cross-Modal Predictive Consistency Loss (L_cons):
        L = L1(pred_joint, a) + 0.65 * L1(pred_single, a) + 0.25 * L1(pred_single, stopgrad(pred_joint))

Controlled 5-Policy Benchmark on 7 Paired Sim-to-Real & Fault-Tolerance Suites (seeds 9600-9649,
n=50 per suite -> 350 paired rollouts/policy = 1,750 live MuJoCo rollouts):
  - frozen_e4         : Frozen E4 RGB-8ch (naive cube-color aug)
  - e10_dr_rgbd_10ch  : E10 Early-Fusion DR-RGBD-10ch (baseline)
  - e12a_depth_only   : Pure Geometric-ACT (8ch depth+slopes+coord, ZERO RGB)
  - e12b_early_moddrop: Early-Fusion 10ch + Enhanced TexDR + Symmetric ModDrop + L_cons (training-only ablation)
  - e12c_cmd_rgbd     : Full CMD-RGBD-ACT Dual-Stream + Gates + TexDR + ModDrop + L_cons (OURS)

Suites:
  s1_unseen_color_light | s2_cam_extrinsic | s3_table_albedo | s4_physics_shift | s5_combined_extreme
  s6_rgb_blackout (total 0.0x RGB failure) | s7_depth_dropout (total D=0 depth failure)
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
import torch.nn as nn
import torch.nn.functional as F

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "0")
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
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
    MAX_STEPS,
)
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.models import ACT, load_act_checkpoint  # noqa: E402
from pj7.train import compute_norm  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402
from run_e10_sim2real_dr_rgbd import (  # noqa: E402
    E10_COLOR_MAP,
    UNSEEN_COLORS,
    _FLOOR_PALETTES,
    _TABLE_PALETTES,
    _hsv_to_rgb_batch,
    _quat_mul,
    collect_rgbd_demos,
    depth_to_disparity_clip,
    load_rgbd_episodes,
    make_lift_env_rgbd,
    mcnemar_exact_p,
    train_lift_dr,
    wilson_ci,
)

E12_SUITES = (
    ("s1_unseen_color_light", 1),
    ("s2_cam_extrinsic", 2),
    ("s3_table_albedo", 3),
    ("s4_physics_shift", 4),
    ("s5_combined_extreme", 5),
    ("s6_rgb_blackout", 6),
    ("s7_depth_dropout", 7),
)

_W12: dict = {}


def depth_gradients_torch(d: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Compute bounded spatial surface slopes (dx, dy) from disparity map (B, 1, H, W)."""
    dp = F.pad(d, (1, 1, 1, 1), mode="replicate")
    gx = torch.clamp((dp[:, :, 1:-1, 2:] - dp[:, :, 1:-1, :-2]) * 6.0, -1.0, 1.0)
    gy = torch.clamp((dp[:, :, 2:, 1:-1] - dp[:, :, :-2, 1:-1]) * 6.0, -1.0, 1.0)
    return gx, gy


def build_geo8_torch(av_d: torch.Tensor, wr_d: torch.Tensor, coord: torch.Tensor) -> torch.Tensor:
    """Build 8ch pure photometric-invariant geometric tensor: [av_d, dx, dy, wr_d, dx, dy, X, Y]."""
    gx_av, gy_av = depth_gradients_torch(av_d)
    gx_wr, gy_wr = depth_gradients_torch(wr_d)
    return torch.cat([av_d, gx_av, gy_av, wr_d, gx_wr, gy_wr, coord], dim=1)


def build_geo8_np(av_d: np.ndarray, wr_d: np.ndarray) -> np.ndarray:
    """Numpy single-frame equivalent of build_geo8_torch -> (8, 84, 84) float32."""
    def _grad(d2: np.ndarray):
        dp = np.pad(d2, ((1, 1), (1, 1)), mode="edge")
        gx = np.clip((dp[1:-1, 2:] - dp[1:-1, :-2]) * 6.0, -1.0, 1.0)
        gy = np.clip((dp[2:, 1:-1] - dp[:-2, 1:-1]) * 6.0, -1.0, 1.0)
        return gx, gy

    gx_av, gy_av = _grad(av_d)
    gx_wr, gy_wr = _grad(wr_d)
    return np.concatenate(
        [av_d[None], gx_av[None], gy_av[None], wr_d[None], gx_wr[None], gy_wr[None], COORD2_NP],
        axis=0,
    ).astype(np.float32)


class CausalDualStreamRGBDACT(nn.Module):
    """Orthogonal Dual-Stream Photometric/Geometric ACT with Self-Reliability Gates (Zero CVAE)."""

    def __init__(
        self,
        state_dim: int = 16,
        act_dim: int = 7,
        chunk_len: int = 32,
        hidden: int = 256,
        nheads: int = 8,
        enc_layers: int = 4,
        dec_layers: int = 4,
        dim_ff: int = 512,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim

        def _make_stream():
            return nn.Sequential(
                nn.Conv2d(8, 48, 7, 2, padding=0), nn.ReLU(inplace=True),
                nn.Conv2d(48, 96, 5, 2, padding=0), nn.ReLU(inplace=True),
                nn.Conv2d(96, 192, 3, 2, padding=0), nn.ReLU(inplace=True),
                nn.Conv2d(192, 256, 3, 1, padding=0), nn.ReLU(inplace=True),
            )

        self.rgb_backbone = _make_stream()
        self.geo_backbone = _make_stream()
        self.rgb_proj = nn.Sequential(nn.Linear(256, hidden), nn.LayerNorm(hidden))
        self.geo_proj = nn.Sequential(nn.Linear(256, hidden), nn.LayerNorm(hidden))

        # Per-stream self-reliability gate from raw input energy (mean, std, l1) + feature norm
        self.rgb_gate = nn.Sequential(nn.Linear(4, 32), nn.ReLU(inplace=True), nn.Linear(32, 1))
        self.geo_gate = nn.Sequential(nn.Linear(4, 32), nn.ReLU(inplace=True), nn.Linear(32, 1))

        self.rgb_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.geo_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.mod_emb = nn.Parameter(torch.zeros(1, 2, hidden))
        self.state_proj = nn.Linear(state_dim, hidden)
        self.state_pos = nn.Parameter(torch.zeros(1, 1, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))

        enc_layer = nn.TransformerEncoderLayer(
            hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True
        )
        self.encoder = nn.TransformerEncoder(enc_layer, enc_layers, enable_nested_tensor=False)
        dec_layer = nn.TransformerDecoderLayer(
            hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True
        )
        self.decoder = nn.TransformerDecoder(dec_layer, dec_layers)
        self.action_head = nn.Linear(hidden, act_dim)

        self.apply(self._init_weights)
        for p in (self.rgb_pos, self.geo_pos, self.mod_emb, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    @staticmethod
    def _init_weights(m):
        if isinstance(m, nn.Linear):
            nn.init.xavier_uniform_(m.weight)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        elif isinstance(m, nn.Conv2d):
            nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            if m.bias is not None:
                nn.init.zeros_(m.bias)

    @staticmethod
    def _stream_stats(raw6: torch.Tensor, tok: torch.Tensor) -> torch.Tensor:
        mean_v = raw6.mean(dim=(1, 2, 3))
        std_v = raw6.flatten(1).std(dim=1, unbiased=False)
        abs_v = raw6.abs().mean(dim=(1, 2, 3))
        tok_n = tok.norm(dim=-1).mean(dim=1) / 16.0
        return torch.stack([mean_v, std_v, abs_v, tok_n], dim=-1)

    def forward(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor, return_attn: bool = False):
        B = state.shape[0]
        f_rgb = self.rgb_backbone(rgb8).flatten(2).transpose(1, 2)
        f_geo = self.geo_backbone(geo8).flatten(2).transpose(1, 2)
        t_rgb = self.rgb_proj(f_rgb)
        t_geo = self.geo_proj(f_geo)

        g_rgb = torch.sigmoid(self.rgb_gate(self._stream_stats(rgb8[:, :6], t_rgb)))  # (B, 1)
        g_geo = torch.sigmoid(self.geo_gate(self._stream_stats(geo8[:, :6], t_geo)))  # (B, 1)

        tok_rgb = t_rgb * g_rgb.unsqueeze(-1) + self.rgb_pos[:, : t_rgb.shape[1]] + self.mod_emb[:, 0:1]
        tok_geo = t_geo * g_geo.unsqueeze(-1) + self.geo_pos[:, : t_geo.shape[1]] + self.mod_emb[:, 1:2]
        tok_st = self.state_proj(state).unsqueeze(1) + self.state_pos

        # Memory tokens: [0]=proprio(1), [1:37]=photometric RGB(36), [37:73]=geometric Depth(36)
        mem = self.encoder(torch.cat([tok_st, tok_rgb, tok_geo], dim=1))
        q = self.query_emb.expand(B, -1, -1)

        if not return_attn:
            pred = self.action_head(self.decoder(q, mem))
            return pred, {"g_rgb": g_rgb, "g_geo": g_geo}

        # Extract exact final-layer decoder cross-attention over the 73 memory tokens
        x = q
        attn_w = None
        for li, layer in enumerate(self.decoder.layers):
            x_norm = layer.norm1(x)
            sa_out, _ = layer.self_attn(x_norm, x_norm, x_norm, need_weights=False)
            x = x + layer.dropout1(sa_out)
            x_norm2 = layer.norm2(x)
            need_w = li == (len(self.decoder.layers) - 1)
            ca_out, ca_w = layer.multihead_attn(
                x_norm2, mem, mem, need_weights=need_w, average_attn_weights=True
            )
            if need_w:
                attn_w = ca_w  # (B, 32, 73)
            x = x + layer.dropout2(ca_out)
            x_norm3 = layer.norm3(x)
            ff = layer.linear2(layer.dropout(layer.activation(layer.linear1(x_norm3))))
            x = x + layer.dropout3(ff)
        if self.decoder.norm is not None:
            x = self.decoder.norm(x)
        pred = self.action_head(x)
        # Partition attention mass: [0]=proprio, [1:37]=rgb, [37:73]=geo
        attn_prop = attn_w[:, :, 0].mean(dim=1)
        attn_rgb = attn_w[:, :, 1:37].sum(dim=-1).mean(dim=1)
        attn_geo = attn_w[:, :, 37:73].sum(dim=-1).mean(dim=1)
        return pred, {
            "g_rgb": g_rgb,
            "g_geo": g_geo,
            "attn_proprio": attn_prop,
            "attn_rgb": attn_rgb,
            "attn_geo": attn_geo,
            "attn_rgb_grid": attn_w[:, :, 1:37].mean(dim=1).reshape(B, 6, 6),
            "attn_geo_grid": attn_w[:, :, 37:73].mean(dim=1).reshape(B, 6, 6),
        }


def load_e12_checkpoint(path: str | Path, device: torch.device):
    ck = torch.load(str(path), map_location=device, weights_only=False)
    cfg = ck["config"]
    if cfg.get("arch") == "causal_dualstream_rgbd":
        model = CausalDualStreamRGBDACT(
            state_dim=int(cfg["state_dim"]),
            act_dim=int(cfg["act_dim"]),
            chunk_len=int(cfg["chunk_len"]),
        ).to(device)
    else:
        model = ACT(
            int(cfg["state_dim"]),
            int(cfg["act_dim"]),
            chunk_len=int(cfg["chunk_len"]),
            img_channels=int(cfg.get("img_channels", 10)),
        ).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return model, norm, cfg


class _CausalRGBDReplay:
    """GPU Replay with Depth-Plane Procedural Table-Texture DR + Lambertian Color + Extrinsic + Depth DR."""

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
            chunk_idx.append(off + np.minimum(np.arange(T)[:, None] + ar, T - 1))
        self.chunks = torch.from_numpy(acts_n[np.concatenate(chunk_idx, axis=0)]).float().to(dev)

        coord = torch.from_numpy(COORD2_NP).float().to(dev)
        self.coord = coord.unsqueeze(0)  # (1, 2, 84, 84)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    def sample(self, bs: int):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        av = self.av[idx].float() / 255.0
        wr = self.wr[idx].float() / 255.0
        av_d = self.av_d[idx].float().unsqueeze(1)
        wr_d = self.wr_d[idx].float().unsqueeze(1)

        # Red-cube soft mask before recoloring (offline training aug on scripted demos only)
        def _red_mask(c: torch.Tensor) -> torch.Tensor:
            red_ex = c[:, 0] - torch.maximum(c[:, 1], c[:, 2])
            return torch.clamp((red_ex - 0.06) / 0.13, 0.0, 1.0).unsqueeze(1)

        w_av = _red_mask(av)
        w_wr = _red_mask(wr)

        # 1) Full-range Background / Table Albedo + Procedural Texture DR (70% prob; NO <0.88 cutoff!)
        # Uses depth-plane separation so bright white table pixels are fully randomized (dark slate, wood,
        # forest green, checkerboard, stripes) without corrupting the cube.
        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.70).float()
        tex_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.45).float()
        bg_col = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.08, 0.96)
        freq_x = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(3.0, 14.0)
        freq_y = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(3.0, 14.0)
        phase = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.0, 6.283)
        tex_pat = 0.72 + 0.28 * torch.sin(freq_x * self.xx + phase) * torch.cos(freq_y * self.yy - phase)
        tex_gain = 1.0 - tex_apply + tex_apply * tex_pat

        for cam, wc, dc, d_cut in ((av, w_av, av_d, 0.90), (wr, w_wr, wr_d, 0.82)):
            c_max = cam.max(dim=1, keepdim=True).values
            c_min = cam.min(dim=1, keepdim=True).values
            sat = (c_max - c_min) / (c_max + 1e-4)
            # Low-saturation pixels outside cube and below near-arm depth cutoff (covers bright white table!)
            bg_mask = (
                torch.clamp((0.30 - sat) / 0.12, 0.0, 1.0)
                * (1.0 - wc)
                * (c_max > 0.12).float()
                * (dc < d_cut).float()
            )
            lum_bg = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).clamp(0.15, 1.0)
            recolored_bg = torch.clamp((lum_bg / 0.75) * bg_col * tex_gain, 0.03, 0.98)
            m = bg_mask * bg_apply
            cam.copy_(cam * (1.0 - m) + recolored_bg * m)

        # 2) Full-spectrum Lambertian cube recolor (22% red / 60% HSV / 18% gray)
        p_col = torch.rand((bs,), device=self.dev)
        m_hsv = ((p_col >= 0.22) & (p_col < 0.82)).view(bs, 1, 1, 1)
        m_gray = (p_col >= 0.82).view(bs, 1, 1, 1)
        h = torch.rand((bs,), device=self.dev)
        s = torch.empty((bs,), device=self.dev).uniform_(0.45, 1.0)
        v = torch.empty((bs,), device=self.dev).uniform_(0.42, 0.98)
        rgb_t = _hsv_to_rgb_batch(h, s, v).view(bs, 3, 1, 1)
        for cam, wc in ((av, w_av), (wr, w_wr)):
            shade = torch.clamp(cam[:, 0:1] / 0.55, 0.18, 1.15)
            recol = torch.clamp(rgb_t * shade + 0.02, 0.0, 1.0)
            cam_hsv = cam * (1.0 - wc) + recol * wc
            lum = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).expand(-1, 3, -1, -1)
            cam.copy_(torch.where(m_gray, lum, torch.where(m_hsv, cam_hsv, cam)))

        # 3) Directional lighting, exposure, color temp, gamma & sensor noise (60% prob)
        lt_mask = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.60).float()
        exp = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.55, 1.35)
        temp = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.85, 1.15)
        gamma = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.82, 1.22)
        gx = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.18, 0.18)
        gy = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.18, 0.18)
        ramp = 1.0 + gx * self.xx + gy * self.yy
        av_lt = torch.clamp((av.clamp(1e-4, 1.0) ** gamma) * exp * temp * ramp + torch.randn_like(av) * 0.015, 0.0, 1.0)
        wr_lt = torch.clamp((wr.clamp(1e-4, 1.0) ** gamma) * exp * temp * ramp + torch.randn_like(wr) * 0.015, 0.0, 1.0)
        av = av * (1.0 - lt_mask) + av_lt * lt_mask
        wr = wr * (1.0 - lt_mask) + wr_lt * lt_mask

        # 4) Paired camera extrinsic jitter on agentview (30% prob, +/-1.4 px & +/-1.8 deg)
        jit_mask = torch.rand((bs,), device=self.dev) < 0.30
        ang = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.031, 0.031), torch.zeros(bs, device=self.dev))
        sc = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(0.975, 1.025), torch.ones(bs, device=self.dev))
        tx = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=self.dev))
        ty = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=self.dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([torch.stack([ca, -sa, tx], dim=-1), torch.stack([sa, ca, ty], dim=-1)], dim=1)
        grid = F.affine_grid(theta, size=(bs, 4, CAM_SIZE, CAM_SIZE), align_corners=False)
        av_w = F.grid_sample(torch.cat([av, av_d], dim=1), grid, mode="bilinear", padding_mode="border", align_corners=False)
        av, av_d = av_w[:, :3], av_w[:, 3:4]

        # 5) Realistic metric depth sensor augmentation (55% prob: scale/bias/noise + 2.5% holes)
        d_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.55).float()
        for d_ch in (av_d, wr_d):
            d_sc = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.94, 1.06)
            d_bi = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.025, 0.025)
            d_noise = torch.randn_like(d_ch) * 0.012
            keep = (torch.rand_like(d_ch) >= 0.025).float()
            d_aug = torch.clamp(d_ch * d_sc + d_bi + d_noise, 0.0, 1.0) * keep
            d_ch.copy_(d_ch * (1.0 - d_apply) + d_aug * d_apply)

        coord = self.coord.expand(bs, -1, -1, -1)
        rgb8 = torch.cat([av, wr, coord], dim=1)
        geo8 = build_geo8_torch(av_d, wr_d, coord)
        early10 = torch.cat([av, wr, av_d, wr_d, coord], dim=1)
        return rgb8, geo8, early10, self.st[idx], self.chunks[idx]


def train_e12_variant(
    variant: str,
    eps: list[dict],
    norm: dict,
    ckpt_path: Path,
    steps: int,
    dev: torch.device,
    seed: int = 1111,
) -> dict:
    if ckpt_path.is_file():
        print(f"[TRAIN] reused existing {variant} -> {ckpt_path}", flush=True)
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        return {"skipped_existing": True, "ckpt": str(ckpt_path), "n_params": sum(v.numel() for v in ck["model"].values())}

    torch.manual_seed(seed)
    np.random.seed(seed)
    replay = _CausalRGBDReplay(eps, norm, dev)

    if variant == "e12a_depth_only":
        model = ACT(state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, img_channels=8).to(dev)
        arch_tag, in_ch = "act_depth_geo8", 8
    elif variant == "e12b_early_moddrop":
        model = ACT(state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, img_channels=10).to(dev)
        arch_tag, in_ch = "act_early_10ch", 10
    elif variant == "e12c_cmd_rgbd":
        model = CausalDualStreamRGBDACT(state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN).to(dev)
        arch_tag, in_ch = "causal_dualstream_rgbd", 16
    else:
        raise ValueError(f"Unknown E12 variant: {variant}")

    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    use_bf16 = dev.type == "cuda"
    t0 = time.time()
    last_loss = 0.0
    bs = 32
    half = bs // 2

    for step in range(1, steps + 1):
        rgb8, geo8, early10, st, ac = replay.sample(bs)
        cos_lr = 3e-4 * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1)))
        for pg in opt.param_groups:
            pg["lr"] = max(cos_lr, 1.5e-5)

        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            if variant == "e12a_depth_only":
                pred, _ = model(geo8, st, actions=None, training=False)
                loss = F.l1_loss(pred, ac)
            elif variant == "e12b_early_moddrop":
                # Paired single-modality dropout: first half drops RGB (ch 0:6), second half drops Depth (ch 6:8)
                e_drop = early10.clone()
                e_drop[:half, :6] = 0.0
                e_drop[half:, 6:8] = 0.0
                pred_all, _ = model(torch.cat([early10, e_drop], dim=0), torch.cat([st, st], dim=0), actions=None, training=False)
                pred_j, pred_s = pred_all[:bs], pred_all[bs:]
                loss = F.l1_loss(pred_j, ac) + 0.65 * F.l1_loss(pred_s, ac) + 0.25 * F.l1_loss(pred_s, pred_j.detach())
            else:
                rgb_d = rgb8.clone()
                geo_d = geo8.clone()
                rgb_d[:half, :6] = 0.0  # pure geometric view
                geo_d[half:, :6] = 0.0  # pure photometric view
                pred_all, _ = model(
                    torch.cat([rgb8, rgb_d], dim=0),
                    torch.cat([geo8, geo_d], dim=0),
                    torch.cat([st, st], dim=0),
                    return_attn=False,
                )
                pred_j, pred_s = pred_all[:bs], pred_all[bs:]
                loss = F.l1_loss(pred_j, ac) + 0.65 * F.l1_loss(pred_s, ac) + 0.25 * F.l1_loss(pred_s, pred_j.detach())

        if step == 1 or step % 500 == 0:
            assert torch.isfinite(loss), f"Non-finite loss at {variant} step {step}: {loss}"
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        with torch.no_grad():
            for pe, p in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.996).add_(p, alpha=0.004)

        if step == 1 or step % 1500 == 0 or step == steps:
            last_loss = float(loss.detach().cpu())
            print(f"[{variant}] step {step}/{steps} loss={last_loss:.4f} elapsed={time.time() - t0:.1f}s", flush=True)

    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model": ema.state_dict(),
        "config": {
            "task": variant,
            "arch": arch_tag,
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
    return {
        "variant": variant,
        "arch": arch_tag,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "steps": steps,
        "final_loss": round(last_loss, 4),
        "train_sec": round(time.time() - t0, 2),
        "ckpt": str(ckpt_path),
    }


def _init_w12(ckpt_paths: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpt_paths.items():
        m, nm, cfg = load_e12_checkpoint(cp, dev)
        models[mk] = (m, nm, cfg)

    env = make_lift_env_rgbd(camera_depths=True)
    # Warm up EGL offscreen framebuffer once so frame-1 depth never emits cold-start NaNs
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")

    orig_geoms = {}
    for gname in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor"):
        gid = sim_m.geom_name2id(gname)
        orig_geoms[gname] = (
            gid,
            int(sim_m.geom_matid[gid]),
            sim_m.geom_rgba[gid].copy(),
            sim_m.geom_friction[gid].copy(),
        )

    _W12.update(
        dev=dev,
        env=env,
        proxy=ZeroOracleEnvProxy(
            env,
            allowed_prefixes=("robot0_", "robot1_", "agentview_image", "agentview_depth", "frontview_image"),
        ),
        models=models,
        av_cam_id=av_cam_id,
        cube_bid=cube_bid,
        orig_geoms=orig_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(),
        orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(),
        orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(),
        orig_cube_mass=float(sim_m.body_mass[cube_bid]),
        znear=float(sim_m.vis.map.znear) * float(sim_m.stat.extent),
        zfar=float(sim_m.vis.map.zfar) * float(sim_m.stat.extent),
    )


def _apply_e12_suite(suite_idx: int, seed_idx: int, seed: int) -> dict:
    env = _W12["env"]
    m = env.sim.model
    for gname, (gid, mid, rg, fr) in _W12["orig_geoms"].items():
        m.geom_matid[gid] = mid
        m.geom_rgba[gid] = rg
        m.geom_friction[gid] = fr
    m.cam_pos[_W12["av_cam_id"]] = _W12["orig_cam_pos"]
    m.cam_quat[_W12["av_cam_id"]] = _W12["orig_cam_quat"]
    m.light_pos[:] = _W12["orig_light_pos"]
    m.light_diffuse[:] = _W12["orig_light_diff"]
    m.light_ambient[:] = _W12["orig_light_amb"]
    m.body_mass[_W12["cube_bid"]] = _W12["orig_cube_mass"]
    env.sim.forward()

    set_seed(env, seed)
    obs = env.reset()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

    # Suites 1-5 match E10 bit-for-bit; Suite 6 = RGB blackout; Suite 7 = Depth dropout + s1 lighting
    eff_rng_idx = 1 if suite_idx == 7 else suite_idx
    rng = np.random.default_rng(seed * 97 + eff_rng_idx * 1009)
    cname = UNSEEN_COLORS[seed_idx % len(UNSEEN_COLORS)]
    if E10_COLOR_MAP[cname] is not None:
        set_cube_color(env, E10_COLOR_MAP[cname])

    do_light = suite_idx in (1, 5, 7)
    do_cam = suite_idx in (2, 5)
    do_table = suite_idx in (3, 5)
    do_phys = suite_idx in (4, 5)

    if do_light:
        m.light_pos[0] = _W12["orig_light_pos"][0] + rng.uniform([-0.70, -0.70, -0.25], [0.70, 0.70, 0.45])
        m.light_diffuse[0] = np.clip(rng.uniform(0.38, 1.15, size=3), 0.25, 1.2)
        m.light_ambient[0] = rng.uniform(0.0, 0.22, size=3)

    if do_cam:
        dpos = rng.uniform([-0.030, -0.030, -0.022], [0.030, 0.030, 0.022])
        m.cam_pos[_W12["av_cam_id"]] = _W12["orig_cam_pos"] + dpos
        axis = rng.normal(size=3)
        axis /= max(np.linalg.norm(axis), 1e-8)
        ang = float(rng.uniform(-np.deg2rad(3.8), np.deg2rad(3.8)))
        dq = np.array([math.cos(ang / 2.0), *(math.sin(ang / 2.0) * axis)], dtype=np.float64)
        q_new = _quat_mul(dq, _W12["orig_cam_quat"])
        q_new /= max(np.linalg.norm(q_new), 1e-8)
        m.cam_quat[_W12["av_cam_id"]] = q_new

    if do_table:
        t_col = _TABLE_PALETTES[int(rng.integers(0, len(_TABLE_PALETTES)))].copy()
        t_col[:3] = np.clip(t_col[:3] + rng.uniform(-0.04, 0.04, size=3), 0.06, 0.92)
        f_col = _FLOOR_PALETTES[int(rng.integers(0, len(_FLOOR_PALETTES)))].copy()
        for gname, col in (("table_visual", t_col), ("floor", f_col)):
            gid = _W12["orig_geoms"][gname][0]
            m.geom_matid[gid] = -1
            m.geom_rgba[gid] = col

    if do_phys:
        mass_scale = float(rng.uniform(0.45, 2.50))
        fric_scale = float(rng.uniform(0.40, 1.60))
        m.body_mass[_W12["cube_bid"]] = _W12["orig_cube_mass"] * mass_scale
        for gname in ("cube_g0", "table_collision"):
            gid, _, _, fr = _W12["orig_geoms"][gname]
            m.geom_friction[gid] = fr * fric_scale

    env.sim.forward()
    obs = env._get_observations(force_update=True)
    return {"obs": obs, "cube0_z": cube0_z, "color": cname}


def _eval_e12_task(task: tuple[str, int, str, int, int, bool]) -> dict:
    model_key, suite_idx, suite_name, seed_idx, seed, log_xai = task
    model, norm, cfg = _W12["models"][model_key]
    dev, proxy, env = _W12["dev"], _W12["proxy"], _W12["env"]
    znear, zfar = _W12["znear"], _W12["zfar"]
    arch = cfg.get("arch", "act")

    meta = _apply_e12_suite(suite_idx, seed_idx, seed)
    obs = proxy._filter(meta["obs"])
    cube0_z = meta["cube0_z"]

    hold = 0
    max_lift = 0.0
    success = False
    steps = 0
    te_buf = deque(maxlen=12)
    xai_rgb, xai_geo, xai_prop, xai_grgb, xai_ggeo = [], [], [], [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
        wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
        av_d = np.nan_to_num(depth_to_disparity_clip(obs["agentview_depth"], CAMERA_MAIN, znear, zfar), nan=0.0, posinf=1.0, neginf=0.0)
        wr_d = np.nan_to_num(depth_to_disparity_clip(obs["robot0_eye_in_hand_depth"], CAMERA_WRIST, znear, zfar), nan=0.0, posinf=1.0, neginf=0.0)

        # Suite 6: Total RGB sensor failure (pitch-black 0.0x)
        if suite_idx == 6:
            av = np.zeros_like(av)
            wr = np.zeros_like(wr)
        # Suite 7: Total Depth sensor failure (D = 0)
        if suite_idx == 7:
            av_d = np.zeros_like(av_d)
            wr_d = np.zeros_like(wr_d)

        st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)

        with torch.no_grad():
            if arch == "causal_dualstream_rgbd":
                rgb8 = np.ascontiguousarray(np.concatenate([av.transpose(2, 0, 1), wr.transpose(2, 0, 1), COORD2_NP], axis=0))
                geo8 = np.ascontiguousarray(build_geo8_np(av_d, wr_d))
                pred, aux = model(
                    torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                    torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                    st_t,
                    return_attn=log_xai,
                )
                if log_xai:
                    xai_rgb.append(float(aux["attn_rgb"][0].cpu()))
                    xai_geo.append(float(aux["attn_geo"][0].cpu()))
                    xai_prop.append(float(aux["attn_proprio"][0].cpu()))
                    xai_grgb.append(float(aux["g_rgb"][0, 0].cpu()))
                    xai_ggeo.append(float(aux["g_geo"][0, 0].cpu()))
            elif arch == "act_depth_geo8":
                geo8 = np.ascontiguousarray(build_geo8_np(av_d, wr_d))
                pred, _ = model(torch.from_numpy(geo8).float().unsqueeze(0).to(dev), st_t, training=False)
            else:
                in_ch = int(cfg.get("img_channels", 8))
                parts = [av.transpose(2, 0, 1), wr.transpose(2, 0, 1)]
                if in_ch == 10:
                    parts.extend([av_d[None, :, :], wr_d[None, :, :]])
                parts.append(COORD2_NP)
                im = np.ascontiguousarray(np.concatenate(parts, axis=0))
                pred, _ = model(torch.from_numpy(im).float().unsqueeze(0).to(dev), st_t, training=False)

        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te_buf.append((t, ch))
        acts_k, ws_k = [], []
        for st_t_i, c in te_buf:
            idx_k = t - st_t_i
            if 0 <= idx_k < CHUNK_LEN:
                acts_k.append(c[idx_k])
                ws_k.append(math.exp(-0.025 * idx_k))
        ws = np.asarray(ws_k, dtype=np.float32)
        ws /= ws.sum()
        a = (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)

        obs, _, _, _ = proxy.step(a)
        ref_obs = env._get_observations(force_update=False)
        done_10, hold, lift, _ = lift_metrics(ref_obs, cube0_z, hold)
        max_lift = max(max_lift, lift)
        steps = t + 1
        if done_10:
            success = True
            break

    out = {
        "model": model_key,
        "suite": suite_name,
        "seed": seed,
        "color": meta["color"],
        "success": bool(success),
        "steps": int(steps),
        "max_lift": round(float(max_lift), 4),
    }
    if log_xai and xai_rgb:
        out["xai"] = {
            "attn_rgb": round(float(np.mean(xai_rgb)), 4),
            "attn_geo": round(float(np.mean(xai_geo)), 4),
            "attn_proprio": round(float(np.mean(xai_prop)), 4),
            "g_rgb": round(float(np.mean(xai_grgb)), 4),
            "g_geo": round(float(np.mean(xai_ggeo)), 4),
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="E12 Causal Modality-Decoupled Dual-Stream RGB-D ACT benchmark.")
    ap.add_argument("--n-demos", type=int, default=50)
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--device", type=str, default="cuda")
    ap.add_argument("--workdir", type=str, required=True)
    ap.add_argument("--ckpt-e4", type=str, default="")
    ap.add_argument("--ckpt-e10", type=str, default="")
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e12_causal_rgbd.json"))
    args = ap.parse_args()

    t0 = time.time()
    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(args.device if (args.device.startswith("cuda") and torch.cuda.is_available()) else "cpu")

    ckpt_e4 = Path(args.ckpt_e4) if args.ckpt_e4 else Path(CKPT_LIFT_COORDCONV)
    ckpt_e10 = Path(args.ckpt_e10) if args.ckpt_e10 else (workdir / f"lift_dr_rgbd_10ch_v3_s1111_{args.steps}.pt")

    demo_path = collect_rgbd_demos(workdir / "lift_demos_rgbd_50.hdf5", n_demos=args.n_demos, seed0=5000)
    eps = load_rgbd_episodes(demo_path, n_demos=args.n_demos)
    norm = compute_norm(eps)

    ckpt_e12a = workdir / f"lift_e12a_depth_only_s1111_{args.steps}.pt"
    ckpt_e12b = workdir / f"lift_e12b_early_moddrop_s1111_{args.steps}.pt"
    ckpt_e12c = workdir / f"lift_e12c_cmd_rgbd_s1111_{args.steps}.pt"

    train_info = {}
    if not ckpt_e10.is_file():
        print(f"[TRAIN] E10 baseline not found at {ckpt_e10}; training E10 DR-RGBD-10ch from scratch for exact controlled pairing...", flush=True)
        train_info["e10_dr_rgbd_10ch"] = train_lift_dr(eps, norm, ckpt_e10, use_depth=True, steps=args.steps, dev=dev, seed=1111)
    train_info["e12a_depth_only"] = train_e12_variant("e12a_depth_only", eps, norm, ckpt_e12a, args.steps, dev, seed=1111)
    train_info["e12b_early_moddrop"] = train_e12_variant("e12b_early_moddrop", eps, norm, ckpt_e12b, args.steps, dev, seed=1111)
    train_info["e12c_cmd_rgbd"] = train_e12_variant("e12c_cmd_rgbd", eps, norm, ckpt_e12c, args.steps, dev, seed=1111)
    if dev.type == "cuda":
        torch.cuda.empty_cache()

    ckpt_map = {}
    model_order_list = []
    if ckpt_e4.is_file():
        ckpt_map["frozen_e4"] = str(ckpt_e4)
        model_order_list.append("frozen_e4")
    ckpt_map.update({
        "e10_dr_rgbd_10ch": str(ckpt_e10),
        "e12a_depth_only": str(ckpt_e12a),
        "e12b_early_moddrop": str(ckpt_e12b),
        "e12c_cmd_rgbd": str(ckpt_e12c),
    })
    model_order_list.extend(["e10_dr_rgbd_10ch", "e12a_depth_only", "e12b_early_moddrop", "e12c_cmd_rgbd"])
    model_order = tuple(model_order_list)

    tasks = []
    for mk in model_order:
        for suite_name, suite_idx in E12_SUITES:
            for si, seed in enumerate(COLOR_UNSEEN_SEEDS_50):
                log_xai = (mk == "e12c_cmd_rgbd") and (si < 20)
                tasks.append((mk, suite_idx, suite_name, si, seed, log_xai))

    eval_dev = "cuda" if dev.type == "cuda" else "cpu"
    ctx = get_context("spawn")
    t_eval = time.time()
    print(f"[EVAL] Launching {len(tasks)} live paired MuJoCo rollouts across {args.workers} workers ({eval_dev})...", flush=True)
    with ctx.Pool(processes=args.workers, initializer=_init_w12, initargs=(ckpt_map, eval_dev)) as pool:
        rows = pool.map(_eval_e12_task, tasks, chunksize=5)
    eval_sec = round(time.time() - t_eval, 2)

    summary: dict[str, dict] = {}
    lookup: dict[tuple[str, str], list[dict]] = {}
    for mk in model_order:
        summary[mk] = {}
        for suite_name, _ in E12_SUITES:
            sub = sorted([r for r in rows if r["model"] == mk and r["suite"] == suite_name], key=lambda x: x["seed"])
            lookup[(mk, suite_name)] = sub
            n_ok = sum(1 for r in sub if r["success"])
            rate, lo, hi = wilson_ci(n_ok, len(sub))
            succ_steps = [r["steps"] for r in sub if r["success"]]
            summary[mk][suite_name] = {
                "n_ok": n_ok,
                "n": len(sub),
                "rate": rate,
                "ci95": [lo, hi],
                "mean_steps_succ": round(float(np.mean(succ_steps)), 2) if succ_steps else None,
            }
        # E10-compatible s1..s5 total (n=250) + Fault-Tolerance s6..s7 (n=100) + Grand Total s1..s7 (n=350)
        for agg_name, s_keys in (
            ("e10_5suites_250", [s for s, idx in E12_SUITES if idx <= 5]),
            ("fault_2suites_100", [s for s, idx in E12_SUITES if idx >= 6]),
            ("overall_350", [s for s, _ in E12_SUITES]),
        ):
            sub_all = [r for sn in s_keys for r in lookup[(mk, sn)]]
            n_ok_a = sum(1 for r in sub_all if r["success"])
            ra, loa, hia = wilson_ci(n_ok_a, len(sub_all))
            summary[mk][agg_name] = {"n_ok": n_ok_a, "n": len(sub_all), "rate": ra, "ci95": [loa, hia]}

    # Paired McNemar exact tests: e12c vs e10, e12c vs e12b, e12c vs e12a, e12b vs e10
    mcnemar = {}
    for suite_name, _ in E12_SUITES:
        ok = {mk: [bool(r["success"]) for r in lookup[(mk, suite_name)]] for mk in model_order}
        mcnemar[suite_name] = {
            "p_e12c_vs_e10": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e10_dr_rgbd_10ch"]), 6),
            "p_e12c_vs_e12b": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e12b_early_moddrop"]), 6),
            "p_e12c_vs_e12a": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e12a_depth_only"]), 6),
            "p_e12b_vs_e10": round(mcnemar_exact_p(ok["e12b_early_moddrop"], ok["e10_dr_rgbd_10ch"]), 6),
        }
    for agg_name, s_keys in (
        ("e10_5suites_250", [s for s, idx in E12_SUITES if idx <= 5]),
        ("fault_2suites_100", [s for s, idx in E12_SUITES if idx >= 6]),
        ("overall_350", [s for s, _ in E12_SUITES]),
    ):
        ok = {mk: [bool(r["success"]) for sn in s_keys for r in lookup[(mk, sn)]] for mk in model_order}
        mcnemar[agg_name] = {
            "p_e12c_vs_e10": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e10_dr_rgbd_10ch"]), 6),
            "p_e12c_vs_e12b": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e12b_early_moddrop"]), 6),
            "p_e12c_vs_e12a": round(mcnemar_exact_p(ok["e12c_cmd_rgbd"], ok["e12a_depth_only"]), 6),
            "p_e12b_vs_e10": round(mcnemar_exact_p(ok["e12b_early_moddrop"], ok["e10_dr_rgbd_10ch"]), 6),
        }

    # Aggregate causal cross-modal attention & gate telemetry for E12c across all 7 suites (n=20 seeds each)
    causal_xai = {}
    for suite_name, _ in E12_SUITES:
        xs = [r["xai"] for r in lookup[("e12c_cmd_rgbd", suite_name)] if "xai" in r]
        if xs:
            causal_xai[suite_name] = {
                "n_episodes": len(xs),
                "attn_rgb_mean": round(float(np.mean([x["attn_rgb"] for x in xs])), 4),
                "attn_geo_mean": round(float(np.mean([x["attn_geo"] for x in xs])), 4),
                "attn_proprio_mean": round(float(np.mean([x["attn_proprio"] for x in xs])), 4),
                "g_rgb_mean": round(float(np.mean([x["g_rgb"] for x in xs])), 4),
                "g_geo_mean": round(float(np.mean([x["g_geo"] for x in xs])), 4),
            }

    print("\n================ E12 SUMMARY ================", flush=True)
    for suite_name, _ in E12_SUITES:
        vals = " | ".join(f"{mk}={summary[mk][suite_name]['n_ok']}/50" for mk in model_order)
        print(f"  {suite_name:24s}: {vals}  (p_c_vs_e10={mcnemar[suite_name]['p_e12c_vs_e10']})", flush=True)
    for agg in ("e10_5suites_250", "fault_2suites_100", "overall_350"):
        vals = " | ".join(f"{mk}={summary[mk][agg]['n_ok']}/{summary[mk][agg]['n']}" for mk in model_order)
        print(f"  [{agg:18s}]: {vals}", flush=True)
    print("  [CAUSAL XAI ATTENTION SHIFT (E12c)]", flush=True)
    for sn, xv in causal_xai.items():
        print(f"    {sn:24s}: RGB_attn={xv['attn_rgb_mean']*100:5.1f}% | GEO_attn={xv['attn_geo_mean']*100:5.1f}% | g_rgb={xv['g_rgb_mean']:.3f} | g_geo={xv['g_geo_mean']:.3f}", flush=True)

    payload = {
        "protocol": {
            "experiment": "E12 Causal Modality-Decoupled Dual-Stream RGB-D ACT (CMD-RGBD-ACT)",
            "demos": f"{demo_path.name} (seeds 5000..{5000 + args.n_demos - 1}, n={args.n_demos})",
            "test_seeds": "9600..9649 (n=50 x 7 suites = 350 paired rollouts/policy)",
            "live_rollouts_executed": len(rows),
            "train_steps": args.steps,
            "ema": 0.996,
            "eval_sec": eval_sec,
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "training": train_info,
        "summary": summary,
        "mcnemar": mcnemar,
        "causal_xai": causal_xai,
        "rows": rows,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] {out_p} in {payload['protocol']['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
