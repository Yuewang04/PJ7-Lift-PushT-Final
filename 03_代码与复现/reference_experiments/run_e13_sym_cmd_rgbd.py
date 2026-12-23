#!/usr/bin/env python3
"""E13: Symmetric Bidirectional Fault-Tolerant Dual-Stream RGB-D ACT (`Sym-CMD-RGBD-ACT`).

Resolves the exact Reverse Modality Starvation & zero-fill token poisoning bottleneck identified in
E12 (`E12c` achieved 91.6% on Sim-to-Real s1-s5 and 94.0% on s6 RGB blackout, but dropped to 34.0%
on s7 depth dropout; supervised BCE gating `E12d/e` collapsed to 23.4-24.6% under low-data
multi-task interference).

Architecture & Objective (`SymCausalDualStreamRGBDACT`, ~6.94M params < 7.58M early-fusion ACT,
ZERO external pretraining, ZERO BCE head, ZERO oracle via ZeroOracleEnvProxy):
  1) Physics-Exact Zero-Parameter Sensor Activity Routing:
       v_rgb = (std(rgb_raw) > 1e-4), v_geo = (std(geo_raw) > 1e-4)
     Eliminates trainable BCE gating gradient interference on 50 demos.
  2) Learnable Missing-Modality Tokens (`mask_rgb_tok`, `mask_geo_tok`):
     When a sensor drops out (v_m == 0), replaces all 36 poisoned `[0..0, X, Y]` CNN activations
     with clean learned missing-modality tokens before Transformer fusion.
  3) Three-Path Balanced Shared-Decoder Supervision + Stop-Grad Cross-Modal Distillation:
     Every training step updates the SAME shared Transformer Decoder on:
       - Path 1 (Joint):    full extreme DR RGB + DR Geo -> L1(pred_joint, a)
       - Path 2 (RGB-Only): balanced DR RGB + [MASK_GEO] -> 0.90 * L1(pred_rgb, a)
       - Path 3 (Geo-Only): [MASK_RGB] + DR Geo          -> 0.85 * L1(pred_geo, a)
       - Stop-Grad Alignment: 0.10 * (1 - cos(pool(t_rgb), sg(pool(t_geo))))
                            + 0.20 * L1(pred_rgb, sg(pred_geo))
                            + 0.15 * L1(pred_geo, sg(pred_joint))

Evaluates controlled ablations on the EXACT frozen 7 suites (s1-s7, seeds 9600-9649, n=350/policy)
paired bit-for-bit against archived E12 baselines (`ext_e12_causal_rgbd.json`):
  - e13a_sym_zerofill : 3-Path Balanced WITHOUT Learnable Mask Tokens or Cross-Modal Alignment
  - e13b_sym_cmd_full : Full Sym-CMD-RGBD-ACT (OURS)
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
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
    MAX_STEPS,
)
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, set_cube_color, set_seed  # noqa: E402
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
    wilson_ci,
)
from run_e12_causal_rgbd import (  # noqa: E402
    E12_SUITES,
    build_geo8_np,
    build_geo8_torch,
)

_W13: dict = {}


class SymCausalDualStreamRGBDACT(nn.Module):
    """Symmetric Fault-Tolerant Dual-Stream RGB-D ACT with Learnable [MASK] Tokens & Zero-Param Routing."""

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
        use_mask_tokens: bool = True,
    ):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.use_mask_tokens = bool(use_mask_tokens)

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

        self.rgb_gate = nn.Sequential(nn.Linear(4, 32), nn.ReLU(inplace=True), nn.Linear(32, 1))
        self.geo_gate = nn.Sequential(nn.Linear(4, 32), nn.ReLU(inplace=True), nn.Linear(32, 1))

        self.rgb_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.geo_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.mod_emb = nn.Parameter(torch.zeros(1, 2, hidden))
        # Clean missing-modality tokens (replaces poisoned [0..0, X, Y] CNN tokens upon sensor loss)
        self.mask_rgb_tok = nn.Parameter(torch.zeros(1, 36, hidden))
        self.mask_geo_tok = nn.Parameter(torch.zeros(1, 36, hidden))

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
        for p in (
            self.rgb_pos, self.geo_pos, self.mod_emb,
            self.mask_rgb_tok, self.mask_geo_tok,
            self.state_pos, self.query_emb,
        ):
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

    def encode_streams(self, rgb8: torch.Tensor, geo8: torch.Tensor):
        f_rgb = self.rgb_backbone(rgb8).flatten(2).transpose(1, 2)
        f_geo = self.geo_backbone(geo8).flatten(2).transpose(1, 2)
        t_rgb = self.rgb_proj(f_rgb)
        t_geo = self.geo_proj(f_geo)
        g_rgb = torch.sigmoid(self.rgb_gate(self._stream_stats(rgb8[:, :6], t_rgb)))
        g_geo = torch.sigmoid(self.geo_gate(self._stream_stats(geo8[:, :6], t_geo)))
        return t_rgb, t_geo, g_rgb, g_geo

    def decode_from_streams(
        self,
        t_rgb: torch.Tensor,
        t_geo: torch.Tensor,
        g_rgb: torch.Tensor,
        g_geo: torch.Tensor,
        v_rgb: torch.Tensor,
        v_geo: torch.Tensor,
        state: torch.Tensor,
        return_attn: bool = False,
    ):
        B = state.shape[0]
        if self.use_mask_tokens:
            vr = v_rgb.view(B, 1, 1)
            vg = v_geo.view(B, 1, 1)
            tok_rgb = (
                vr * (t_rgb * g_rgb.unsqueeze(-1))
                + (1.0 - vr) * self.mask_rgb_tok.expand(B, -1, -1)
                + self.rgb_pos[:, : t_rgb.shape[1]]
                + self.mod_emb[:, 0:1]
            )
            tok_geo = (
                vg * (t_geo * g_geo.unsqueeze(-1))
                + (1.0 - vg) * self.mask_geo_tok.expand(B, -1, -1)
                + self.geo_pos[:, : t_geo.shape[1]]
                + self.mod_emb[:, 1:2]
            )
        else:
            tok_rgb = t_rgb * g_rgb.unsqueeze(-1) + self.rgb_pos[:, : t_rgb.shape[1]] + self.mod_emb[:, 0:1]
            tok_geo = t_geo * g_geo.unsqueeze(-1) + self.geo_pos[:, : t_geo.shape[1]] + self.mod_emb[:, 1:2]

        tok_st = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([tok_st, tok_rgb, tok_geo], dim=1))
        q = self.query_emb.expand(B, -1, -1)

        if not return_attn:
            pred = self.action_head(self.decoder(q, mem))
            return pred, {
                "g_rgb": g_rgb * v_rgb.view(B, 1),
                "g_geo": g_geo * v_geo.view(B, 1),
                "v_rgb": v_rgb,
                "v_geo": v_geo,
            }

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
                attn_w = ca_w
            x = x + layer.dropout2(ca_out)
            x_norm3 = layer.norm3(x)
            ff = layer.linear2(layer.dropout(layer.activation(layer.linear1(x_norm3))))
            x = x + layer.dropout3(ff)
        if self.decoder.norm is not None:
            x = self.decoder.norm(x)
        pred = self.action_head(x)
        return pred, {
            "g_rgb": g_rgb * v_rgb.view(B, 1),
            "g_geo": g_geo * v_geo.view(B, 1),
            "v_rgb": v_rgb,
            "v_geo": v_geo,
            "attn_proprio": attn_w[:, :, 0].mean(dim=1),
            "attn_rgb": attn_w[:, :, 1:37].sum(dim=-1).mean(dim=1),
            "attn_geo": attn_w[:, :, 37:73].sum(dim=-1).mean(dim=1),
        }

    def forward(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor, return_attn: bool = False):
        # Physics-exact zero-parameter sensor activity detector (std > 1e-4 on raw non-coord channels)
        v_rgb = (rgb8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        v_geo = (geo8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        t_rgb, t_geo, g_rgb, g_geo = self.encode_streams(rgb8, geo8)
        return self.decode_from_streams(t_rgb, t_geo, g_rgb, g_geo, v_rgb, v_geo, state, return_attn=return_attn)


class _ModalityPureACT(nn.Module):
    """Compact ~3.4M parameter-budgeted modality-pure ACT expert (hidden=192, 6 heads, 3+3 layers)."""

    def __init__(self, in_ch: int = 8, state_dim: int = 16, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN,
                 hidden: int = 192, nheads: int = 6, enc_layers: int = 3, dec_layers: int = 3, dim_ff: int = 384):
        super().__init__()
        self.backbone = nn.Sequential(
            nn.Conv2d(in_ch, 48, 7, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(48, 96, 5, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(96, 192, 3, 2, padding=0), nn.ReLU(inplace=True),
            nn.Conv2d(192, hidden, 3, 1, padding=0), nn.ReLU(inplace=True),
        )
        self.img_pos = nn.Parameter(torch.zeros(1, 36, hidden))
        self.state_proj = nn.Linear(state_dim, hidden)
        self.state_pos = nn.Parameter(torch.zeros(1, 1, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            enc_layers,
            enable_nested_tensor=False,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            dec_layers,
        )
        self.action_head = nn.Linear(hidden, act_dim)
        for p in (self.img_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def forward(self, x8: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        B = state.shape[0]
        tok = self.backbone(x8).flatten(2).transpose(1, 2) + self.img_pos
        st_tok = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([st_tok, tok], dim=1))
        return self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))


class PhysicsRoutedDualExpertRGBDACT(nn.Module):
    """E13c: Physics-Routed Causal Dual-Expert RGB-D ACT (`PR-CMD-RGBD-ACT`, ~6.8M < 7.58M early-fusion).

    Directly resolves the shared-decoder cross-attention hijacking discovered in E13a/b (`a_g=86.5%` on D=0)
    by decoupling BOTH CNN stems AND Transformer attention/gradient pathways into two modality-pure compact
    experts (`Geo-Expert` + `RGB-Expert`) with zero-parameter physics activity routing (`std(raw6) > 1e-4`)
    and lightweight geo-anchored consistency fusion when both sensors are live (ZERO BCE head!).
    """

    def __init__(self, state_dim: int = 16, act_dim: int = ACT_DIM, chunk_len: int = CHUNK_LEN, hidden: int = 192):
        super().__init__()
        self.rgb_expert = _ModalityPureACT(8, state_dim, act_dim, chunk_len, hidden=hidden)
        self.geo_expert = _ModalityPureACT(8, state_dim, act_dim, chunk_len, hidden=hidden)
        self.joint_fuse = nn.Sequential(nn.Linear(5, 32), nn.ReLU(inplace=True), nn.Linear(32, 1))
        nn.init.constant_(self.joint_fuse[-1].bias, 1.4)

    def forward(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor, return_attn: bool = False):
        B = state.shape[0]
        rgb_std = rgb8[:, :6].flatten(1).std(dim=1, unbiased=False)
        geo_std = geo8[:, :6].flatten(1).std(dim=1, unbiased=False)
        v_rgb = (rgb_std > 1e-4).to(state.dtype)
        v_geo = (geo_std > 1e-4).to(state.dtype)

        pred_rgb = self.rgb_expert(rgb8, state) if bool(v_rgb.max().item() > 0.5) else torch.zeros(
            B, self.rgb_expert.query_emb.shape[1], self.rgb_expert.action_head.out_features, device=state.device, dtype=state.dtype
        )
        pred_geo = self.geo_expert(geo8, state) if bool(v_geo.max().item() > 0.5) else torch.zeros_like(pred_rgb)

        diff = (pred_geo - pred_rgb).abs()
        fuse_in = torch.stack([
            diff.mean(dim=(1, 2)),
            diff.amax(dim=(1, 2)),
            rgb_std,
            geo_std,
            rgb8[:, :6].mean(dim=(1, 2, 3)),
        ], dim=-1)
        alpha_joint = 0.68 + 0.30 * torch.sigmoid(self.joint_fuse(fuse_in)).squeeze(-1)

        both = v_rgb * v_geo
        w_geo = both * alpha_joint + (1.0 - v_rgb) * v_geo
        w_rgb = both * (1.0 - alpha_joint) + v_rgb * (1.0 - v_geo)
        pred = w_geo.view(B, 1, 1) * pred_geo + w_rgb.view(B, 1, 1) * pred_rgb

        aux = {"g_rgb": w_rgb.view(B, 1), "g_geo": w_geo.view(B, 1), "v_rgb": v_rgb, "v_geo": v_geo}
        if return_attn:
            aux.update({"attn_proprio": torch.zeros(B, device=state.device, dtype=state.dtype), "attn_rgb": w_rgb, "attn_geo": w_geo})
        return pred, aux


def load_e13_checkpoint(path: str | Path, device: torch.device):
    ck = torch.load(str(path), map_location=device, weights_only=False)
    cfg = ck["config"]
    if cfg.get("arch") == "pr_dual_expert_rgbd":
        model = PhysicsRoutedDualExpertRGBDACT(
            state_dim=int(cfg["state_dim"]),
            act_dim=int(cfg["act_dim"]),
            chunk_len=int(cfg["chunk_len"]),
            hidden=int(cfg.get("hidden", 192)),
        ).to(device)
    else:
        model = SymCausalDualStreamRGBDACT(
            state_dim=int(cfg["state_dim"]),
            act_dim=int(cfg["act_dim"]),
            chunk_len=int(cfg["chunk_len"]),
            use_mask_tokens=bool(cfg.get("use_mask_tokens", True)),
        ).to(device)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    return model, norm, cfg


class _SymRGBDReplay:
    """Dual-view GPU Replay providing BOTH full-DR RGB (for Joint) and balanced RGB-DR (for RGB-only)."""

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
        self.coord = coord.unsqueeze(0)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    def _augment_rgb_geo(self, av, wr, av_d, wr_d, bs: int, bg_prob: float):
        def _red_mask(c: torch.Tensor) -> torch.Tensor:
            red_ex = c[:, 0] - torch.maximum(c[:, 1], c[:, 2])
            return torch.clamp((red_ex - 0.06) / 0.13, 0.0, 1.0).unsqueeze(1)

        w_av = _red_mask(av)
        w_wr = _red_mask(wr)

        # 1) Depth-plane-aware background/table albedo + procedural texture DR
        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < bg_prob).float()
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

        # 3) Directional lighting, exposure, color temp, gamma & noise (60%)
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

        # 4) Paired camera extrinsic jitter (30%)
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

        # 5) Depth sensor augmentation (55%)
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
        return rgb8, geo8

    def sample(self, bs: int):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        av0 = self.av[idx].float() / 255.0
        wr0 = self.wr[idx].float() / 255.0
        avd0 = self.av_d[idx].float().unsqueeze(1)
        wrd0 = self.wr_d[idx].float().unsqueeze(1)

        # Heavy table DR (70%) for Joint & Geo-only robustness on s3/s5
        rgb8_joint, geo8 = self._augment_rgb_geo(av0.clone(), wr0.clone(), avd0.clone(), wrd0.clone(), bs, bg_prob=0.70)
        # Balanced table DR (35%) + full 5-color/lighting DR for Path 2 (RGB-only) so photometric stream masters s7 cleanly
        rgb8_uni, _ = self._augment_rgb_geo(av0.clone(), wr0.clone(), avd0.clone(), wrd0.clone(), bs, bg_prob=0.35)
        return rgb8_joint, rgb8_uni, geo8, self.st[idx], self.chunks[idx]


def train_e13_variant(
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
        return {
            "skipped_existing": True,
            "ckpt": str(ckpt_path),
            "n_params": sum(v.numel() for v in ck["model"].values()),
        }

    torch.manual_seed(seed)
    np.random.seed(seed)
    replay = _SymRGBDReplay(eps, norm, dev)

    if variant == "e13c_pr_dual_expert":
        model = PhysicsRoutedDualExpertRGBDACT(state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, hidden=192).to(dev)
        ema = copy.deepcopy(model).eval()
        use_bf16 = dev.type == "cuda"
        t0 = time.time()
        bs = 32
        opt_g = torch.optim.AdamW(model.geo_expert.parameters(), lr=3e-4, weight_decay=1e-4)
        opt_r = torch.optim.AdamW(model.rgb_expert.parameters(), lr=3e-4, weight_decay=1e-4)
        last_loss = 0.0
        for step in range(1, steps + 1):
            idx = torch.randint(0, replay.N, (bs,), device=dev)
            av0 = replay.av[idx].float() / 255.0
            wr0 = replay.wr[idx].float() / 255.0
            avd0 = replay.av_d[idx].float().unsqueeze(1)
            wrd0 = replay.wr_d[idx].float().unsqueeze(1)
            # Geo-Expert: full 70% Sim2Real DR; RGB-Expert: clean Lambertian 5-color + directional lighting + mild 15% table DR (zero depth interference!)
            _, geo8 = replay._augment_rgb_geo(av0.clone(), wr0.clone(), avd0.clone(), wrd0.clone(), bs, bg_prob=0.70)
            rgb8_clean, _ = replay._augment_rgb_geo(av0.clone(), wr0.clone(), avd0.clone(), wrd0.clone(), bs, bg_prob=0.15)
            st, ac = replay.st[idx], replay.chunks[idx]

            cos_lr = max(3e-4 * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1))), 1.5e-5)
            for pg in opt_g.param_groups:
                pg["lr"] = cos_lr
            for pg in opt_r.param_groups:
                pg["lr"] = cos_lr

            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                lg = F.l1_loss(model.geo_expert(geo8, st), ac)
                lr_l = F.l1_loss(model.rgb_expert(rgb8_clean, st), ac)
            opt_g.zero_grad(set_to_none=True)
            lg.backward()
            torch.nn.utils.clip_grad_norm_(model.geo_expert.parameters(), 1.0)
            opt_g.step()

            opt_r.zero_grad(set_to_none=True)
            lr_l.backward()
            torch.nn.utils.clip_grad_norm_(model.rgb_expert.parameters(), 1.0)
            opt_r.step()

            with torch.no_grad():
                for pe, p in zip(ema.parameters(), model.parameters()):
                    pe.mul_(0.996).add_(p, alpha=0.004)
            if step == 1 or step % 2000 == 0 or step == steps:
                last_loss = float((lg + lr_l).detach().cpu())
                print(f"[{variant}] step {step}/{steps} geo_l1={float(lg.detach()):.4f} rgb_l1={float(lr_l.detach()):.4f} elapsed={time.time()-t0:.1f}s", flush=True)

        ema.eval()
        model.load_state_dict(ema.state_dict())
        for p in list(model.geo_expert.parameters()) + list(model.rgb_expert.parameters()):
            p.requires_grad_(False)
        opt_f = torch.optim.AdamW(model.joint_fuse.parameters(), lr=1e-3, weight_decay=1e-4)
        for _ in range(1500):
            rgb_j, _, geo8, st, ac = replay.sample(bs)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
                pred_f, _ = model(rgb_j, geo8, st, return_attn=False)
                lf = F.l1_loss(pred_f, ac)
            opt_f.zero_grad(set_to_none=True)
            lf.backward()
            opt_f.step()
        ckpt_path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            "model": model.state_dict(),
            "config": {
                "task": variant, "arch": "pr_dual_expert_rgbd", "hidden": 192,
                "state_dim": 16, "act_dim": ACT_DIM, "chunk_len": CHUNK_LEN,
                "img_channels": 16, "seed": seed, "steps": steps, "n_demos": len(eps),
            },
            "norm": {k: v.tolist() for k, v in norm.items()},
        }, str(ckpt_path))
        return {
            "variant": variant, "arch": "pr_dual_expert_rgbd",
            "n_params": int(sum(p.numel() for p in model.parameters())),
            "steps": steps, "final_loss": round(last_loss, 4),
            "train_sec": round(time.time() - t0, 2), "ckpt": str(ckpt_path),
        }

    use_mask = variant == "e13b_sym_cmd_full"
    use_align = variant == "e13b_sym_cmd_full"
    model = SymCausalDualStreamRGBDACT(
        state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, use_mask_tokens=use_mask
    ).to(dev)
    ema = copy.deepcopy(model).eval()
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    use_bf16 = dev.type == "cuda"
    t0 = time.time()
    last_loss = 0.0
    bs = 32
    ones_v = torch.ones(bs, device=dev)
    zeros_v = torch.zeros(bs, device=dev)

    for step in range(1, steps + 1):
        rgb_j, rgb_u, geo8, st, ac = replay.sample(bs)
        cos_lr = 3e-4 * 0.5 * (1.0 + math.cos(math.pi * step / max(steps, 1)))
        for pg in opt.param_groups:
            pg["lr"] = max(cos_lr, 1.5e-5)

        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=use_bf16):
            # Encode Joint streams once
            t_rgb_j, t_geo, g_rgb_j, g_geo = model.encode_streams(rgb_j, geo8)
            # Encode Balanced RGB-Only stream for Path 2
            f_rgb_u = model.rgb_backbone(rgb_u).flatten(2).transpose(1, 2)
            t_rgb_u = model.rgb_proj(f_rgb_u)
            g_rgb_u = torch.sigmoid(model.rgb_gate(model._stream_stats(rgb_u[:, :6], t_rgb_u)))

            if use_mask:
                # 3 balanced paths through shared Transformer Decoder (clean [MASK] tokens on missing stream)
                t_rgb_cat = torch.cat([t_rgb_j, t_rgb_u, t_rgb_j], dim=0)
                t_geo_cat = torch.cat([t_geo, t_geo, t_geo], dim=0)
                g_rgb_cat = torch.cat([g_rgb_j, g_rgb_u, g_rgb_j], dim=0)
                g_geo_cat = torch.cat([g_geo, g_geo, g_geo], dim=0)
                v_rgb_cat = torch.cat([ones_v, ones_v, zeros_v], dim=0)
                v_geo_cat = torch.cat([ones_v, zeros_v, ones_v], dim=0)
                pred_all, _ = model.decode_from_streams(
                    t_rgb_cat, t_geo_cat, g_rgb_cat, g_geo_cat,
                    v_rgb_cat, v_geo_cat, torch.cat([st, st, st], dim=0), return_attn=False
                )
            else:
                # Zero-fill ablation: raw zeroed non-coord channels passed through CNN (retains [0, X, Y])
                rgb_z = rgb_j.clone()
                rgb_z[:, :6] = 0.0
                geo_z = geo8.clone()
                geo_z[:, :6] = 0.0
                pred_all, _ = model(
                    torch.cat([rgb_j, rgb_u, rgb_z], dim=0),
                    torch.cat([geo8, geo_z, geo8], dim=0),
                    torch.cat([st, st, st], dim=0),
                    return_attn=False,
                )

            pred_j, pred_rgb, pred_geo = pred_all[:bs], pred_all[bs : 2 * bs], pred_all[2 * bs :]
            l_joint = F.l1_loss(pred_j, ac)
            l_rgb = F.l1_loss(pred_rgb, ac)
            l_geo = F.l1_loss(pred_geo, ac)
            loss = l_joint + 0.90 * l_rgb + 0.85 * l_geo

            if use_align:
                # Stop-grad cross-modal latent alignment + predictive distillation (strong geo guides RGB)
                f_rp = t_rgb_j.mean(dim=1)
                f_gp = t_geo.mean(dim=1).detach()
                l_feat = (1.0 - F.cosine_similarity(f_rp, f_gp, dim=-1)).mean()
                l_distill = 0.20 * F.l1_loss(pred_rgb, pred_geo.detach()) + 0.15 * F.l1_loss(pred_geo, pred_j.detach())
                loss = loss + 0.10 * l_feat + l_distill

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
            print(
                f"[{variant}] step {step}/{steps} loss={last_loss:.4f} "
                f"(j={float(l_joint):.3f} rgb={float(l_rgb):.3f} geo={float(l_geo):.3f}) "
                f"elapsed={time.time() - t0:.1f}s",
                flush=True,
            )

    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model": ema.state_dict(),
        "config": {
            "task": variant,
            "arch": "sym_causal_dualstream_rgbd",
            "use_mask_tokens": use_mask,
            "state_dim": 16,
            "act_dim": ACT_DIM,
            "chunk_len": CHUNK_LEN,
            "img_channels": 16,
            "seed": seed,
            "steps": steps,
            "n_demos": len(eps),
        },
        "norm": {k: v.tolist() for k, v in norm.items()},
    }, str(ckpt_path))
    return {
        "variant": variant,
        "arch": "sym_causal_dualstream_rgbd",
        "use_mask_tokens": use_mask,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "steps": steps,
        "final_loss": round(last_loss, 4),
        "train_sec": round(time.time() - t0, 2),
        "ckpt": str(ckpt_path),
    }


def _init_w13(ckpt_paths: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpt_paths.items():
        m, nm, cfg = load_e13_checkpoint(cp, dev)
        models[mk] = (m, nm, cfg)

    env = make_lift_env_rgbd(camera_depths=True)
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

    _W13.update(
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


def _apply_e13_suite(suite_idx: int, seed_idx: int, seed: int) -> dict:
    env = _W13["env"]
    m = env.sim.model
    for gname, (gid, mid, rg, fr) in _W13["orig_geoms"].items():
        m.geom_matid[gid] = mid
        m.geom_rgba[gid] = rg
        m.geom_friction[gid] = fr
    m.cam_pos[_W13["av_cam_id"]] = _W13["orig_cam_pos"]
    m.cam_quat[_W13["av_cam_id"]] = _W13["orig_cam_quat"]
    m.light_pos[:] = _W13["orig_light_pos"]
    m.light_diffuse[:] = _W13["orig_light_diff"]
    m.light_ambient[:] = _W13["orig_light_amb"]
    m.body_mass[_W13["cube_bid"]] = _W13["orig_cube_mass"]
    env.sim.forward()

    set_seed(env, seed)
    obs = env.reset()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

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
        m.light_pos[0] = _W13["orig_light_pos"][0] + rng.uniform([-0.70, -0.70, -0.25], [0.70, 0.70, 0.45])
        m.light_diffuse[0] = np.clip(rng.uniform(0.38, 1.15, size=3), 0.25, 1.2)
        m.light_ambient[0] = rng.uniform(0.0, 0.22, size=3)

    if do_cam:
        dpos = rng.uniform([-0.030, -0.030, -0.022], [0.030, 0.030, 0.022])
        m.cam_pos[_W13["av_cam_id"]] = _W13["orig_cam_pos"] + dpos
        axis = rng.normal(size=3)
        axis /= max(np.linalg.norm(axis), 1e-8)
        ang = float(rng.uniform(-np.deg2rad(3.8), np.deg2rad(3.8)))
        dq = np.array([math.cos(ang / 2.0), *(math.sin(ang / 2.0) * axis)], dtype=np.float64)
        q_new = _quat_mul(dq, _W13["orig_cam_quat"])
        q_new /= max(np.linalg.norm(q_new), 1e-8)
        m.cam_quat[_W13["av_cam_id"]] = q_new

    if do_table:
        t_col = _TABLE_PALETTES[int(rng.integers(0, len(_TABLE_PALETTES)))].copy()
        t_col[:3] = np.clip(t_col[:3] + rng.uniform(-0.04, 0.04, size=3), 0.06, 0.92)
        f_col = _FLOOR_PALETTES[int(rng.integers(0, len(_FLOOR_PALETTES)))].copy()
        for gname, col in (("table_visual", t_col), ("floor", f_col)):
            gid = _W13["orig_geoms"][gname][0]
            m.geom_matid[gid] = -1
            m.geom_rgba[gid] = col

    if do_phys:
        mass_scale = float(rng.uniform(0.45, 2.50))
        fric_scale = float(rng.uniform(0.40, 1.60))
        m.body_mass[_W13["cube_bid"]] = _W13["orig_cube_mass"] * mass_scale
        for gname in ("cube_g0", "table_collision"):
            gid, _, _, fr = _W13["orig_geoms"][gname]
            m.geom_friction[gid] = fr * fric_scale

    env.sim.forward()
    obs_raw = env._get_observations(force_update=True)
    return {"cube0_z": cube0_z, "color": cname, "obs_safe": _W13["proxy"]._filter(obs_raw)}


def _eval_one_e13(args: tuple[str, str, int, int, int]) -> dict:
    model_key, suite_name, suite_idx, seed_idx, seed = args
    env = _W13["env"]
    proxy = _W13["proxy"]
    dev = _W13["dev"]
    model, norm, _ = _W13["models"][model_key]
    zn, zf = _W13["znear"], _W13["zfar"]

    meta = _apply_e13_suite(suite_idx, seed_idx, seed)
    obs_safe = meta["obs_safe"]
    cube0_z = meta["cube0_z"]
    rgb_blackout = suite_idx == 6
    depth_dropout = suite_idx == 7

    te = deque(maxlen=12)
    hold = 0
    max_lift = 0.0
    success = False
    steps_taken = MAX_STEPS
    g_rgb_vals, g_geo_vals = [], []
    a_rgb_vals, a_geo_vals = [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        if rgb_blackout:
            av.fill(0.0)
            wr.fill(0.0)

        if depth_dropout:
            av_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
            wr_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
        else:
            av_d = depth_to_disparity_clip(
                np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
            )
            wr_d = depth_to_disparity_clip(
                np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf
            )

        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
        rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(av_d, wr_d)

        with torch.no_grad():
            want_attn = (t % 10 == 0)
            pred, aux = model(
                torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                st_t,
                return_attn=want_attn,
            )
            g_rgb_vals.append(float(aux["g_rgb"].item()))
            g_geo_vals.append(float(aux["g_geo"].item()))
            if want_attn:
                a_rgb_vals.append(float(aux["attn_rgb"].item()))
                a_geo_vals.append(float(aux["attn_geo"].item()))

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

        obs_safe, _, _, _ = proxy.step(a)
        raw_obs = env._get_observations(force_update=False)
        ok, hold, lift, _ = lift_metrics(raw_obs, cube0_z, hold)
        if lift > max_lift:
            max_lift = lift
        if ok:
            success = True
            steps_taken = t + 1
            break

    return {
        "model": model_key,
        "suite": suite_name,
        "seed": int(seed),
        "color": meta["color"],
        "success": bool(success),
        "steps": int(steps_taken),
        "max_lift": round(float(max_lift), 4),
        "mean_g_rgb": round(float(np.mean(g_rgb_vals)), 4),
        "mean_g_geo": round(float(np.mean(g_geo_vals)), 4),
        "mean_attn_rgb": round(float(np.mean(a_rgb_vals)), 4) if a_rgb_vals else 0.0,
        "mean_attn_geo": round(float(np.mean(a_geo_vals)), 4) if a_geo_vals else 0.0,
    }


def run_e13(
    work_dir: Path,
    out_json: Path,
    steps: int = 14000,
    workers: int = 8,
    device_str: str = "cuda:0",
    n_seeds: int = 50,
    demo_path: Path | None = None,
    eval_device_str: str = "cpu",
) -> dict:
    work_dir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    demo_hdf5 = demo_path if (demo_path is not None and demo_path.is_file()) else (work_dir / "lift_rgbd_demos50.hdf5")

    t_all = time.time()
    collect_meta = collect_rgbd_demos(demo_hdf5, n_demos=50, seed0=5000)
    eps = load_rgbd_episodes(demo_hdf5, n_demos=50)
    norm = compute_norm(eps)

    ckpts = {
        "e13a_sym_zerofill": work_dir / f"e13a_sym_zerofill_{steps}.pt",
        "e13b_sym_cmd_full": work_dir / f"e13b_sym_cmd_full_{steps}.pt",
        "e13c_pr_dual_expert": work_dir / f"e13c_pr_dual_expert_{steps}.pt",
    }
    train_meta = {}
    for mk, cp in ckpts.items():
        train_meta[mk] = train_e13_variant(mk, eps, norm, cp, steps=steps, dev=dev, seed=1111)

    # Reuse already-evaluated rows from existing out_json (e.g. e13a/e13b) to avoid redundant rollouts!
    existing_rows: dict[str, dict[str, list[dict]]] = {}
    if out_json.is_file():
        try:
            prev = json.loads(out_json.read_text(encoding="utf-8"))
            if isinstance(prev.get("rows"), dict):
                for mk_p, smap in prev["rows"].items():
                    if mk_p in ckpts and all(len(smap.get(s, [])) == n_seeds for s, _ in E12_SUITES):
                        existing_rows[mk_p] = smap
                        print(f"[EVAL-E13] Reusing {n_seeds*7} cached rollouts for {mk_p}", flush=True)
        except Exception:
            pass

    seeds = list(COLOR_UNSEEN_SEEDS_50[:n_seeds])
    tasks = []
    for mk in ckpts:
        if mk in existing_rows:
            continue
        for sname, sidx in E12_SUITES:
            for si, sd in enumerate(seeds):
                tasks.append((mk, sname, sidx, si, sd))

    t_ev = time.time()
    rows = []
    if tasks:
        print(f"[EVAL-E13] Running {len(tasks)} paired zero-oracle MuJoCo rollouts (workers={workers})...", flush=True)
        ckpt_strs = {k: str(v) for k, v in ckpts.items() if k not in existing_rows}
        if workers <= 1:
            _init_w13(ckpt_strs, eval_device_str)
            rows = [_eval_one_e13(t) for t in tasks]
            _W13["env"].close()
        else:
            ctx = get_context("spawn")
            with ctx.Pool(processes=workers, initializer=_init_w13, initargs=(ckpt_strs, eval_device_str)) as pool:
                for r in pool.imap_unordered(_eval_one_e13, tasks, chunksize=4):
                    rows.append(r)
                    if len(rows) % 70 == 0 or len(rows) == len(tasks):
                        print(f"[EVAL-E13] progress {len(rows)}/{len(tasks)} ({time.time() - t_ev:.1f}s)", flush=True)

    by_ms: dict[str, dict[str, list[dict]]] = {mk: (existing_rows[mk] if mk in existing_rows else {s: [] for s, _ in E12_SUITES}) for mk in ckpts}
    for r in rows:
        by_ms[r["model"]][r["suite"]].append(r)
    for mk in ckpts:
        for s, _ in E12_SUITES:
            by_ms[mk][s].sort(key=lambda x: x["seed"])

    summary = {}
    for mk in ckpts:
        summary[mk] = {}
        ok_5, n_5 = 0, 0
        ok_7, n_7 = 0, 0
        for s, sidx in E12_SUITES:
            rs = by_ms[mk][s]
            k = sum(1 for x in rs if x["success"])
            n = len(rs)
            p, lo, hi = wilson_ci(k, n)
            ok_7 += k
            n_7 += n
            if sidx <= 5:
                ok_5 += k
                n_5 += n
            summary[mk][s] = {
                "n_ok": k,
                "n": n,
                "rate": p,
                "ci95": [lo, hi],
                "mean_steps_ok": round(float(np.mean([x["steps"] for x in rs if x["success"]])), 2) if k else 0.0,
                "mean_g_rgb": round(float(np.mean([x["mean_g_rgb"] for x in rs])), 4),
                "mean_g_geo": round(float(np.mean([x["mean_g_geo"] for x in rs])), 4),
                "mean_attn_rgb": round(float(np.mean([x["mean_attn_rgb"] for x in rs])), 4),
                "mean_attn_geo": round(float(np.mean([x["mean_attn_geo"] for x in rs])), 4),
            }
        p5, lo5, hi5 = wilson_ci(ok_5, n_5)
        p7, lo7, hi7 = wilson_ci(ok_7, n_7)
        summary[mk]["e10_5suites_250"] = {"n_ok": ok_5, "n": n_5, "rate": p5, "ci95": [lo5, hi5]}
        summary[mk]["overall_350"] = {"n_ok": ok_7, "n": n_7, "rate": p7, "ci95": [lo7, hi7]}

    # Paired exact McNemar vs E13a and vs archived E12 baselines (E10, E12a, E12b, E12c)
    e12_ref_path = EVIDENCE_DIR / "ext_e12_causal_rgbd.json"
    e12_ref = json.loads(e12_ref_path.read_text(encoding="utf-8")) if e12_ref_path.is_file() else None
    e12_by_ms: dict[str, dict[str, list[dict]]] = {}
    if e12_ref:
        raw_rows = e12_ref["rows"]
        if isinstance(raw_rows, list):
            for x in raw_rows:
                e12_by_ms.setdefault(x["model"], {}).setdefault(x["suite"], []).append(x)
            for mk_r in e12_by_ms:
                for sk_r in e12_by_ms[mk_r]:
                    e12_by_ms[mk_r][sk_r].sort(key=lambda r: r["seed"])
        else:
            e12_by_ms = raw_rows

    mcnemar = {}
    for s, _ in E12_SUITES:
        b_c = [x["success"] for x in by_ms["e13c_pr_dual_expert"][s]]
        b_full = [x["success"] for x in by_ms["e13b_sym_cmd_full"][s]]
        b_zf = [x["success"] for x in by_ms["e13a_sym_zerofill"][s]]
        entry = {
            "p_e13c_vs_e13a": mcnemar_exact_p(b_c, b_zf),
            "p_e13c_vs_e13b": mcnemar_exact_p(b_c, b_full),
            "p_e13b_vs_e13a": mcnemar_exact_p(b_full, b_zf),
        }
        if e12_by_ms and n_seeds == 50:
            for ref_k in ("e10_dr_rgbd_10ch", "e12a_depth_only", "e12b_early_moddrop", "e12c_cmd_rgbd"):
                ref_ok = [x["success"] for x in e12_by_ms[ref_k][s]]
                entry[f"p_e13c_vs_{ref_k}"] = mcnemar_exact_p(b_c, ref_ok)
                entry[f"p_e13b_vs_{ref_k}"] = mcnemar_exact_p(b_full, ref_ok)
        mcnemar[s] = entry

    all_c = [x["success"] for s, _ in E12_SUITES for x in by_ms["e13c_pr_dual_expert"][s]]
    all_full = [x["success"] for s, _ in E12_SUITES for x in by_ms["e13b_sym_cmd_full"][s]]
    all_zf = [x["success"] for s, _ in E12_SUITES for x in by_ms["e13a_sym_zerofill"][s]]
    mcnemar["overall_350"] = {
        "p_e13c_vs_e13a": mcnemar_exact_p(all_c, all_zf),
        "p_e13c_vs_e13b": mcnemar_exact_p(all_c, all_full),
        "p_e13b_vs_e13a": mcnemar_exact_p(all_full, all_zf),
    }
    if e12_by_ms and n_seeds == 50:
        for ref_k in ("e10_dr_rgbd_10ch", "e12a_depth_only", "e12b_early_moddrop", "e12c_cmd_rgbd"):
            ref_all = [x["success"] for s, _ in E12_SUITES for x in e12_by_ms[ref_k][s]]
            mcnemar["overall_350"][f"p_e13c_vs_{ref_k}"] = mcnemar_exact_p(all_c, ref_all)
            mcnemar["overall_350"][f"p_e13b_vs_{ref_k}"] = mcnemar_exact_p(all_full, ref_all)

    payload = {
        "experiment": "E13_Sym_CMD_RGBD_ACT",
        "protocol": {
            "zero_oracle": True,
            "zero_pretraining": True,
            "zero_bce_head": True,
            "train_demos": "seeds 5000-5049 (n=50 identical RGB-D scripted Lift demos)",
            "eval_seeds": f"{seeds[0]}-{seeds[-1]} (n={n_seeds} x 7 suites = {n_seeds * 7}/policy)",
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
    print(f"[DONE-E13] Saved -> {out_json}", flush=True)
    for mk in ckpts:
        s5 = summary[mk]["e10_5suites_250"]
        s7 = summary[mk]["overall_350"]
        s6 = summary[mk]["s6_rgb_blackout"]
        sd = summary[mk]["s7_depth_dropout"]
        print(
            f"  {mk:20s}: 5-suite={s5['n_ok']}/{s5['n']} ({s5['rate']*100:.1f}%), "
            f"s6(RGB=0)={s6['n_ok']}/{s6['n']} ({s6['rate']*100:.0f}%), "
            f"s7(D=0)={sd['n_ok']}/{sd['n']} ({sd['rate']*100:.0f}%), "
            f"7-suite={s7['n_ok']}/{s7['n']} ({s7['rate']*100:.1f}%)",
            flush=True,
        )
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="E13: Sym-CMD-RGBD-ACT Symmetric Fault-Tolerant Benchmark.")
    ap.add_argument("--work-dir", type=Path, default=REPO_ROOT / "_work_e13")
    ap.add_argument("--demo-path", type=Path, default=None)
    ap.add_argument("--out-json", type=Path, default=EVIDENCE_DIR / "ext_e13_sym_cmd_rgbd.json")
    ap.add_argument("--steps", type=int, default=14000)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--eval-device", default="cpu")
    ap.add_argument("--n-seeds", type=int, default=50)
    args = ap.parse_args()
    run_e13(args.work_dir, args.out_json, args.steps, args.workers, args.device, args.n_seeds, args.demo_path, args.eval_device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
