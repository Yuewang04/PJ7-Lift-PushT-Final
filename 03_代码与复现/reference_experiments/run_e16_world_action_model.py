#!/usr/bin/env python3
"""E16: Self-Supervised Latent World-Action Model (`WAM-ACT`) — Prediction-Decision Coupling.

Bridges Behavior Cloning (ACT) with World Action Models (JEPA-style latent dynamics + future
proprioceptive contact prediction + Inverse Dynamics Consistency) using ZERO privileged object
states and ZERO external pretraining:
  1) EMA Target Visual Encoder (`m = 0.992`): produces collapse-free future latent targets
     `z_{t+h}^{tgt}` for multi-horizon `h in {4, 8}`.
  2) Forward Latent & Contact-Proprioception World Model:
       f_world(z_t, q_t, a_{t:t+h}) -> (z_hat_{t+h}, q_hat_{t+h})
     Forces the visual encoder to represent physics-causal 3D contact geometry instead of static
     appearance shortcuts.
  3) Inverse Dynamics Regularizer (`IDM`):
       g_inv(z_t, z_{t+h}, q_t, q_{t+h}) -> a_hat_{t:t+4}
     Further aligns latent transitions with physical actions AND enables zero-oracle test-time
     Forward-Inverse Cycle-Consistency reranking (`WAM-Cycle-Rerank`).

Controlled Experiments (strict single-variable ablations, ZeroOracleEnvProxy):
  - Track A (Low-Data Lift, n=20 demos only, 12K steps, seed=1111, RGB-only 8ch CoordConv):
      * e16a_act_20d         : Pure CoordConv-ACT baseline (NO world model)
      * e16b_wam_act_20d     : Ours WAM-ACT (same backbone/demos/DR/steps + JEPA-EMA World Model + IDM)
      * e16c_wam_act_rerank  : Same e16b ckpt + Test-Time Cycle-Consistency Reranking (M=5)
      * Evaluated on 4-color unseen (9600-9649, n=200) + Sim-to-Real s1-s5 (n=250) + 3D Linear Probe!
  - Track B (Contact-Rich PushT Hard Sim-to-Real p2 Breakthrough, 120 demos, 14K steps, seed=1111):
      * e16d_pusht_pr_act_dr : PR-Dual-ACT with upgraded camera-extrinsic DR ONLY (NO world model)
      * e16e_pusht_wam_pr    : Ours WAM-PR-Dual-ACT (same DR + World Model + IDM on Geo & RGB experts)
      * Evaluated on PushT p1-p4 (71300-71349, n=200 strict single-episode zero-reset rollouts)!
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
    CAMERA_WRIST,
    CHUNK_LEN,
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
    MAX_STEPS,
)
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, pusht_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.train import compute_norm  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402
from run_e10_sim2real_dr_rgbd import (  # noqa: E402
    E10_COLOR_MAP,
    UNSEEN_COLORS,
    _hsv_to_rgb_batch,
    depth_to_disparity_clip,
    load_rgbd_episodes,
    make_lift_env_rgbd,
    mcnemar_exact_p,
    wilson_ci,
)
from run_e12_causal_rgbd import build_geo8_np, build_geo8_torch  # noqa: E402
from run_e13_sym_cmd_rgbd import _W13, _apply_e13_suite  # noqa: E402
from run_e14_pusht_dualstream import (  # noqa: E402
    E14_SUITES,
    SEEDS_PUSHT_50,
    STATE_DIM,
    _ConvStream,
    _W14,
    _apply_e14_suite,
    compute_pusht_norm,
    load_pusht_rgbd_episodes,
    make_pusht_env_rgbd,
)

COLORS_4 = ["red", "blue", "green", "yellow"]
COLOR4_RGBA = {
    "red": None,
    "blue": (0.12, 0.28, 0.85, 1.0),
    "green": (0.14, 0.68, 0.22, 1.0),
    "yellow": (0.90, 0.78, 0.10, 1.0),
}
S5_SUITES = [
    ("s1_color_light", 1),
    ("s2_cam_extrinsic", 2),
    ("s3_table_albedo", 3),
    ("s4_phys_mass_fric", 4),
    ("s5_all_compound", 5),
]

_WL16: dict = {}
_WP16: dict = {}


# ---------------- Track A Model: WAM-CoordConv-ACT (Lift RGB-only) ----------------
class WAMCoordConvACT(nn.Module):
    """CoordConv-ACT with optional Self-Supervised Latent World Model + Inverse Dynamics Head."""

    def __init__(
        self,
        in_ch: int = 8,
        state_dim: int = 16,
        act_dim: int = ACT_DIM,
        chunk_len: int = CHUNK_LEN,
        hidden: int = 256,
        nheads: int = 8,
        enc_layers: int = 4,
        dec_layers: int = 4,
        dim_ff: int = 512,
        dropout: float = 0.1,
        use_world_model: bool = True,
    ):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.use_world_model = bool(use_world_model)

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
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True),
            enc_layers,
            enable_nested_tensor=False,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, nheads, dim_ff, dropout, activation="relu", batch_first=True, norm_first=True),
            dec_layers,
        )
        self.action_head = nn.Linear(hidden, act_dim)

        # World Model heads (only active when use_world_model=True; tiny ~0.45M overhead)
        if self.use_world_model:
            self.fwd_h4 = nn.Sequential(
                nn.Linear(hidden + state_dim + 4 * act_dim, hidden),
                nn.LayerNorm(hidden),
                nn.GELU(),
                nn.Linear(hidden, hidden + state_dim),
            )
            self.fwd_h8 = nn.Sequential(
                nn.Linear(hidden + state_dim + 8 * act_dim, hidden),
                nn.LayerNorm(hidden),
                nn.GELU(),
                nn.Linear(hidden, hidden + state_dim),
            )
            self.idm_h4 = nn.Sequential(
                nn.Linear(hidden * 2 + state_dim * 2, hidden),
                nn.LayerNorm(hidden),
                nn.GELU(),
                nn.Linear(hidden, 4 * act_dim),
            )

        for p in (self.img_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def encode_scene(self, img8: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        tok = self.backbone(img8).flatten(2).transpose(1, 2) + self.img_pos
        st_tok = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([st_tok, tok], dim=1))
        z_vis = mem[:, 1:, :].mean(dim=1)  # Pooled visual latent (B, hidden)
        return mem, z_vis

    def forward(self, img8: torch.Tensor, state: torch.Tensor, return_latent: bool = False):
        B = state.shape[0]
        mem, z_vis = self.encode_scene(img8, state)
        pred = self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))
        if return_latent:
            return pred, z_vis
        return pred

    def predict_world(self, z_t: torch.Tensor, st_t: torch.Tensor, a_chunk: torch.Tensor):
        a4 = a_chunk[:, :4, :].reshape(z_t.shape[0], -1)
        a8 = a_chunk[:, :8, :].reshape(z_t.shape[0], -1)
        out4 = self.fwd_h4(torch.cat([z_t, st_t, a4], dim=-1))
        out8 = self.fwd_h8(torch.cat([z_t, st_t, a8], dim=-1))
        return (out4[:, : self.hidden], out4[:, self.hidden :]), (out8[:, : self.hidden], out8[:, self.hidden :])

    def predict_idm(self, z_t: torch.Tensor, z_next: torch.Tensor, st_t: torch.Tensor, st_next: torch.Tensor):
        return self.idm_h4(torch.cat([z_t, z_next, st_t, st_next], dim=-1)).view(z_t.shape[0], 4, self.act_dim)

    @torch.no_grad()
    def act_with_cycle_rerank(self, img8: torch.Tensor, state: torch.Tensor, n_cand: int = 5) -> tuple[torch.Tensor, float]:
        """Test-time World-Model Forward-Inverse Cycle-Consistency Reranking (M=5 candidates)."""
        # Candidate 0: deterministic eval chunk
        self.eval()
        mem_det, z_t = self.encode_scene(img8, state)
        pred_det = self.action_head(self.decoder(self.query_emb, mem_det))
        if not self.use_world_model or n_cand <= 1:
            return pred_det, 0.0

        # Candidates 1..M-1: stochastic dropout passes in 1 batched decoder call
        self.decoder.train()
        mem_rep = mem_det.expand(n_cand - 1, -1, -1)
        q_rep = self.query_emb.expand(n_cand - 1, -1, -1)
        pred_sto = self.action_head(self.decoder(q_rep, mem_rep))
        self.decoder.eval()

        cands = torch.cat([pred_det, pred_sto], dim=0)  # (M, K, A)
        z_rep = z_t.expand(n_cand, -1)
        st_rep = state.expand(n_cand, -1)
        (z4_hat, q4_hat), _ = self.predict_world(z_rep, st_rep, cands)
        a4_inv = self.predict_idm(z_rep, z4_hat, st_rep, q4_hat)
        cycle_err = (a4_inv - cands[:, :4, :]).abs().mean(dim=(1, 2))
        # Tiny anchor penalty toward deterministic mean to reject noisy outliers
        dev_pen = 0.15 * (cands[:, :4, :] - pred_det[:, :4, :]).abs().mean(dim=(1, 2))
        scores = cycle_err + dev_pen
        best_i = int(torch.argmin(scores).item())
        return cands[best_i : best_i + 1], float(cycle_err[best_i].item())


# ---------------- Track B Model: WAM-PR-Dual-ACT (PushT RGB-D) ----------------
class _PushTWAMExpertACT(nn.Module):
    def __init__(self, in_ch: int = 8, state_dim: int = STATE_DIM, act_dim: int = ACT_DIM,
                 chunk_len: int = CHUNK_LEN, hidden: int = 176, use_world_model: bool = True):
        super().__init__()
        self.hidden = hidden
        self.act_dim = act_dim
        self.use_world_model = bool(use_world_model)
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
        if self.use_world_model:
            self.fwd_h4 = nn.Sequential(
                nn.Linear(hidden + state_dim + 4 * act_dim, hidden),
                nn.LayerNorm(hidden),
                nn.GELU(),
                nn.Linear(hidden, hidden + state_dim),
            )
            self.idm_h4 = nn.Sequential(
                nn.Linear(hidden * 2 + state_dim * 2, hidden),
                nn.LayerNorm(hidden),
                nn.GELU(),
                nn.Linear(hidden, 4 * act_dim),
            )
        for p in (self.img_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def encode_scene(self, x8: torch.Tensor, state: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        tok = self.backbone(x8).flatten(2).transpose(1, 2) + self.img_pos
        st_tok = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([st_tok, tok], dim=1))
        return mem, mem[:, 1:, :].mean(dim=1)

    def forward(self, x8: torch.Tensor, state: torch.Tensor, return_latent: bool = False):
        B = state.shape[0]
        mem, z_vis = self.encode_scene(x8, state)
        pred = self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))
        if return_latent:
            return pred, z_vis
        return pred

    def world_losses(self, z_t, z_tgt_h4, st_t, st_h4, a_chunk):
        a4 = a_chunk[:, :4, :].reshape(z_t.shape[0], -1)
        out4 = self.fwd_h4(torch.cat([z_t, st_t, a4], dim=-1))
        z4_hat, q4_hat = out4[:, : self.hidden], out4[:, self.hidden :]
        l_lat = (1.0 - F.cosine_similarity(z4_hat, z_tgt_h4.detach(), dim=-1)).mean() + 0.5 * F.smooth_l1_loss(z4_hat, z_tgt_h4.detach())
        l_pro = F.smooth_l1_loss(q4_hat, st_h4)
        a4_inv = self.idm_h4(torch.cat([z_t, z_tgt_h4.detach(), st_t, st_h4], dim=-1)).view(z_t.shape[0], 4, self.act_dim)
        l_idm = F.l1_loss(a4_inv, a_chunk[:, :4, :])
        return l_lat, l_pro, l_idm


class PushTWAMDualACT(nn.Module):
    def __init__(self, hidden: int = 176, use_world_model: bool = True):
        super().__init__()
        self.use_world_model = bool(use_world_model)
        self.rgb_expert = _PushTWAMExpertACT(8, STATE_DIM, ACT_DIM, CHUNK_LEN, hidden=hidden, use_world_model=use_world_model)
        self.geo_expert = _PushTWAMExpertACT(8, STATE_DIM, ACT_DIM, CHUNK_LEN, hidden=hidden, use_world_model=use_world_model)

    def forward(self, rgb8: torch.Tensor, geo8: torch.Tensor, state: torch.Tensor):
        B = state.shape[0]
        v_rgb = (rgb8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        v_geo = (geo8[:, :6].flatten(1).std(dim=1, unbiased=False) > 1e-4).to(state.dtype)
        pred_r = self.rgb_expert(rgb8, state) if bool(v_rgb.max().item() > 0.5) else torch.zeros(
            B, CHUNK_LEN, ACT_DIM, device=state.device, dtype=state.dtype
        )
        pred_g = self.geo_expert(geo8, state) if bool(v_geo.max().item() > 0.5) else torch.zeros_like(pred_r)
        both = v_rgb * v_geo
        w_g = both * 0.78 + (1.0 - v_rgb) * v_geo
        w_r = both * 0.22 + v_rgb * (1.0 - v_geo)
        return w_g.view(B, 1, 1) * pred_g + w_r.view(B, 1, 1) * pred_r, {"w_rgb": w_r, "w_geo": w_g}


# ---------------- Track A: Multi-Horizon Lift Replay (n=20 demos) ----------------
class _LiftWAMReplay:
    def __init__(self, eps: list[dict], norm: dict, dev: torch.device):
        self.dev = dev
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
        chunk_idx, idx_h4, idx_h8 = [], [], []
        ar = np.arange(CHUNK_LEN)[None, :]
        for off, T in zip(offsets, T_all):
            base = np.arange(T)
            chunk_idx.append(off + np.minimum(base[:, None] + ar, T - 1))
            idx_h4.append(off + np.minimum(base + 4, T - 1))
            idx_h8.append(off + np.minimum(base + 8, T - 1))
        self.chunks = torch.from_numpy(acts_n[np.concatenate(chunk_idx, axis=0)]).float().to(dev)
        self.idx_h4 = torch.from_numpy(np.concatenate(idx_h4, axis=0)).long().to(dev)
        self.idx_h8 = torch.from_numpy(np.concatenate(idx_h8, axis=0)).long().to(dev)

        coord = torch.from_numpy(COORD2_NP).float().to(dev)
        self.coord = coord.unsqueeze(0)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    def _aug_pair(self, av_list, wr_list, avd_list, wrd_list, bs: int):
        """Apply IDENTICAL episode-consistent DR across (t, t+4, t+8) so world model predicts physics, not aug noise!"""
        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.40).float()
        bg_col = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.10, 0.95)

        p_col = torch.rand((bs,), device=self.dev)
        m_hsv = ((p_col >= 0.25) & (p_col < 0.85)).view(bs, 1, 1, 1)
        m_gray = (p_col >= 0.85).view(bs, 1, 1, 1)
        rgb_t = _hsv_to_rgb_batch(
            torch.rand((bs,), device=self.dev),
            torch.empty((bs,), device=self.dev).uniform_(0.45, 1.0),
            torch.empty((bs,), device=self.dev).uniform_(0.42, 0.98),
        ).view(bs, 3, 1, 1)

        lt_mask = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.55).float()
        exp = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.58, 1.32)
        temp = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.86, 1.14)
        gamma = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.84, 1.20)

        jit_mask = torch.rand((bs,), device=self.dev) < 0.30
        ang = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.032, 0.032), torch.zeros(bs, device=self.dev))
        sc = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(0.975, 1.025), torch.ones(bs, device=self.dev))
        tx = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=self.dev))
        ty = torch.where(jit_mask, torch.empty((bs,), device=self.dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=self.dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([torch.stack([ca, -sa, tx], dim=-1), torch.stack([sa, ca, ty], dim=-1)], dim=1)
        grid = F.affine_grid(theta, size=(bs, 3, CAM_SIZE, CAM_SIZE), align_corners=False)

        coord = self.coord.expand(bs, -1, -1, -1)
        outs = []
        for av, wr, av_d, wr_d in zip(av_list, wr_list, avd_list, wrd_list):
            av = av.clone()
            wr = wr.clone()
            for cam, dc, d_cut in ((av, av_d, 0.90), (wr, wr_d, 0.82)):
                red_ex = cam[:, 0] - torch.maximum(cam[:, 1], cam[:, 2])
                wc = torch.clamp((red_ex - 0.06) / 0.13, 0.0, 1.0).unsqueeze(1)
                c_max = cam.max(dim=1, keepdim=True).values
                c_min = cam.min(dim=1, keepdim=True).values
                sat = (c_max - c_min) / (c_max + 1e-4)
                bg_m = torch.clamp((0.30 - sat) / 0.12, 0.0, 1.0) * (1.0 - wc) * (c_max > 0.12).float() * (dc < d_cut).float() * bg_apply
                lum_bg = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).clamp(0.15, 1.0)
                cam.copy_(cam * (1.0 - bg_m) + torch.clamp((lum_bg / 0.75) * bg_col, 0.03, 0.98) * bg_m)

                shade = torch.clamp(cam[:, 0:1] / 0.55, 0.18, 1.15)
                cam_hsv = cam * (1.0 - wc) + torch.clamp(rgb_t * shade + 0.02, 0.0, 1.0) * wc
                lum = (0.299 * cam[:, 0:1] + 0.587 * cam[:, 1:2] + 0.114 * cam[:, 2:3]).expand(-1, 3, -1, -1)
                cam.copy_(torch.where(m_gray, lum, torch.where(m_hsv, cam_hsv, cam)))

                cam_lt = torch.clamp((cam.clamp(1e-4, 1.0) ** gamma) * exp * temp + torch.randn_like(cam) * 0.012, 0.0, 1.0)
                cam.copy_(cam * (1.0 - lt_mask) + cam_lt * lt_mask)
            av = F.grid_sample(av, grid, mode="bilinear", padding_mode="border", align_corners=False)
            outs.append(torch.cat([av, wr, coord], dim=1))
        return outs

    def sample(self, bs: int):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        i4 = self.idx_h4[idx]
        i8 = self.idx_h8[idx]
        avs = [self.av[k].float() / 255.0 for k in (idx, i4, i8)]
        wrs = [self.wr[k].float() / 255.0 for k in (idx, i4, i8)]
        avds = [self.av_d[k].float().unsqueeze(1) for k in (idx, i4, i8)]
        wrds = [self.wr_d[k].float().unsqueeze(1) for k in (idx, i4, i8)]
        img0, img4, img8 = self._aug_pair(avs, wrs, avds, wrds, bs)
        return img0, img4, img8, self.st[idx], self.st[i4], self.st[i8], self.chunks[idx]


# ---------------- Track B: Upgraded Extrinsic-DR PushT Replay (with h=4 future) ----------------
class _PushTWAMReplay:
    def __init__(self, eps: list[dict], norm: dict, dev: torch.device):
        self.dev = dev
        T_all = [e["av"].shape[0] for e in eps]
        self.N = sum(T_all)
        self.av = torch.from_numpy(np.concatenate([e["av"] for e in eps], axis=0)).to(dev)
        self.av_d = torch.from_numpy(np.concatenate([e["av_d"] for e in eps], axis=0)).to(dev)
        st = np.concatenate([e["states"] for e in eps], axis=0)
        self.st = torch.from_numpy((st - norm["state_mean"]) / norm["state_std"]).float().to(dev)
        acts_raw = np.concatenate([e["acts"] for e in eps], axis=0)
        acts_n = (acts_raw - norm["act_mean"]) / norm["act_std"]

        offsets = np.cumsum([0] + T_all[:-1])
        prev_idx, chunk_idx, idx_h4 = [], [], []
        ar = np.arange(CHUNK_LEN)[None, :]
        for off, T in zip(offsets, T_all):
            base = np.arange(T)
            prev_idx.append(off + np.maximum(base - 1, 0))
            chunk_idx.append(off + np.minimum(base[:, None] + ar, T - 1))
            idx_h4.append(off + np.minimum(base + 4, T - 1))
        self.prev_idx = torch.from_numpy(np.concatenate(prev_idx, axis=0)).long().to(dev)
        self.chunks = torch.from_numpy(acts_n[np.concatenate(chunk_idx, axis=0)]).float().to(dev)
        self.idx_h4 = torch.from_numpy(np.concatenate(idx_h4, axis=0)).long().to(dev)

        coord = torch.from_numpy(COORD2_NP).float().to(dev)
        self.coord = coord.unsqueeze(0)
        self.xx = coord[0].unsqueeze(0).unsqueeze(0)
        self.yy = coord[1].unsqueeze(0).unsqueeze(0)

    def _aug_temporal(self, idx: torch.Tensor, bs: int, strong_cam: bool = True):
        """Episode-consistent strong table/lighting + upgraded camera extrinsic jitter (±5.5% / ±4.5°)."""
        pidx = self.prev_idx[idx]
        i4 = self.idx_h4[idx]
        p4 = self.prev_idx[i4]

        bg_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.72).float()
        bg_col = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.06, 0.94)
        lt_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.65).float()
        exp = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.48, 1.38)
        temp = torch.empty((bs, 3, 1, 1), device=self.dev).uniform_(0.85, 1.15)
        gamma = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.80, 1.25)

        # Upgraded extrinsic shift DR directly targeting p2 (±2.5cm/±3.2° compound shift)
        jit_prob = 0.65 if strong_cam else 0.30
        jit_m = torch.rand((bs,), device=self.dev) < jit_prob
        ang = torch.where(jit_m, torch.empty((bs,), device=self.dev).uniform_(-0.075, 0.075), torch.zeros(bs, device=self.dev))
        sc = torch.where(jit_m, torch.empty((bs,), device=self.dev).uniform_(0.945, 1.055), torch.ones(bs, device=self.dev))
        tx = torch.where(jit_m, torch.empty((bs,), device=self.dev).uniform_(-0.062, 0.062), torch.zeros(bs, device=self.dev))
        ty = torch.where(jit_m, torch.empty((bs,), device=self.dev).uniform_(-0.062, 0.062), torch.zeros(bs, device=self.dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([torch.stack([ca, -sa, tx], dim=-1), torch.stack([sa, ca, ty], dim=-1)], dim=1)
        grid = F.affine_grid(theta, size=(bs, 4, CAM_SIZE, CAM_SIZE), align_corners=False)

        d_apply = (torch.rand((bs, 1, 1, 1), device=self.dev) < 0.55).float()
        d_sc = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(0.93, 1.07)
        d_bi = torch.empty((bs, 1, 1, 1), device=self.dev).uniform_(-0.030, 0.030)

        def _proc(frame_idx):
            rgb = self.av[frame_idx].float() / 255.0
            d = self.av_d[frame_idx].float().unsqueeze(1)
            # Table/floor albedo mask (low-saturation neutral pixels, excludes colored T-block & target)
            c_max = rgb.max(dim=1, keepdim=True).values
            c_min = rgb.min(dim=1, keepdim=True).values
            sat = (c_max - c_min) / (c_max + 1e-4)
            bg_m = torch.clamp((0.26 - sat) / 0.10, 0.0, 1.0) * (c_max > 0.14).float() * (d < 0.88).float() * bg_apply
            lum = (0.299 * rgb[:, 0:1] + 0.587 * rgb[:, 1:2] + 0.114 * rgb[:, 2:3]).clamp(0.15, 1.0)
            rgb = rgb * (1.0 - bg_m) + torch.clamp((lum / 0.75) * bg_col, 0.03, 0.96) * bg_m
            rgb_lt = torch.clamp((rgb.clamp(1e-4, 1.0) ** gamma) * exp * temp + torch.randn_like(rgb) * 0.015, 0.0, 1.0)
            rgb = rgb * (1.0 - lt_apply) + rgb_lt * lt_apply

            w = F.grid_sample(torch.cat([rgb, d], dim=1), grid, mode="bilinear", padding_mode="border", align_corners=False)
            rgb, d = w[:, :3], w[:, 3:4]
            d_aug = torch.clamp(d * d_sc + d_bi + torch.randn_like(d) * 0.012, 0.0, 1.0)
            d = d * (1.0 - d_apply) + d_aug * d_apply
            return rgb, d

        r_p, d_p = _proc(pidx)
        r_c, d_c = _proc(idx)
        r_p4, d_p4 = _proc(p4)
        r_c4, d_c4 = _proc(i4)
        coord = self.coord.expand(bs, -1, -1, -1)
        rgb8_t = torch.cat([r_p, r_c, coord], dim=1)
        geo8_t = build_geo8_torch(d_p, d_c, coord)
        rgb8_4 = torch.cat([r_p4, r_c4, coord], dim=1)
        geo8_4 = build_geo8_torch(d_p4, d_c4, coord)
        return rgb8_t, geo8_t, rgb8_4, geo8_4

    def sample(self, bs: int):
        idx = torch.randint(0, self.N, (bs,), device=self.dev)
        rgb8_t, geo8_t, rgb8_4, geo8_4 = self._aug_temporal(idx, bs, strong_cam=True)
        return rgb8_t, geo8_t, rgb8_4, geo8_4, self.st[idx], self.st[self.idx_h4[idx]], self.chunks[idx]


# ---------------- Training Loops ----------------
def train_track_a(variant: str, eps20: list[dict], norm: dict, ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111):
    use_wm = variant == "e16b_wam_act_20d"
    if ckpt_path.is_file():
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        print(f"[TRAIN-E16A] Reusing cached {ckpt_path.name}", flush=True)
        return ck.get("train_meta", {"variant": variant, "reused": True})

    t0 = time.time()
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = WAMCoordConvACT(use_world_model=use_wm).to(dev)
    ema = copy.deepcopy(model).eval()
    for p in ema.parameters():
        p.requires_grad_(False)

    replay = _LiftWAMReplay(eps20, norm, dev)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    bs = 32
    last_a, last_w = 0.0, 0.0
    for step in range(1, steps + 1):
        img0, img4, img8, st0, st4, st8, chunks = replay.sample(bs)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(dev.type == "cuda")):
            pred, z0 = model(img0, st0, return_latent=True)
            loss_act = F.l1_loss(pred, chunks)
            loss_wm = torch.tensor(0.0, device=dev)
            if use_wm:
                with torch.no_grad():
                    _, z4_tgt = ema.encode_scene(img4, st4)
                    _, z8_tgt = ema.encode_scene(img8, st8)
                (z4_h, q4_h), (z8_h, q8_h) = model.predict_world(z0, st0, chunks)
                l_lat = (
                    (1.0 - F.cosine_similarity(z4_h, z4_tgt, dim=-1)).mean()
                    + (1.0 - F.cosine_similarity(z8_h, z8_tgt, dim=-1)).mean()
                    + 0.35 * (F.smooth_l1_loss(z4_h, z4_tgt) + F.smooth_l1_loss(z8_h, z8_tgt))
                ) * 0.5
                l_pro = 0.5 * (F.smooth_l1_loss(q4_h, st4) + F.smooth_l1_loss(q8_h, st8))
                a4_inv = model.predict_idm(z0, z4_tgt, st0, st4)
                l_idm = F.l1_loss(a4_inv, chunks[:, :4, :])
                loss_wm = 0.20 * l_lat + 0.25 * l_pro + 0.15 * l_idm
            loss = loss_act + loss_wm

        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        sched.step()
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.994).add_(pm, alpha=0.006)
        last_a = float(loss_act.item())
        last_w = float(loss_wm.item())
        if step % 3000 == 0 or step == steps:
            print(f"[TRAIN-E16A:{variant}] step {step}/{steps} act_L1={last_a:.4f} wm={last_w:.4f} ({time.time()-t0:.1f}s)", flush=True)

    meta = {
        "variant": variant,
        "use_world_model": use_wm,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "n_demos": len(eps20),
        "steps": steps,
        "final_act_l1": round(last_a, 4),
        "final_wm_loss": round(last_w, 4),
        "train_sec": round(time.time() - t0, 1),
    }
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": ema.state_dict(), "config": meta, "norm": {k: v.tolist() for k, v in norm.items()}, "train_meta": meta}, str(ckpt_path))
    return meta


def train_track_b(variant: str, eps120: list[dict], norm: dict, ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111):
    use_wm = variant == "e16e_pusht_wam_pr"
    if ckpt_path.is_file():
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        print(f"[TRAIN-E16B] Reusing cached {ckpt_path.name}", flush=True)
        return ck.get("train_meta", {"variant": variant, "reused": True})

    t0 = time.time()
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = PushTWAMDualACT(hidden=176, use_world_model=use_wm).to(dev)
    ema = copy.deepcopy(model).eval()
    for p in ema.parameters():
        p.requires_grad_(False)

    replay = _PushTWAMReplay(eps120, norm, dev)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    bs = 32
    last_a, last_w = 0.0, 0.0
    for step in range(1, steps + 1):
        rgb_t, geo_t, rgb_4, geo_4, st_t, st_4, chunks = replay.sample(bs)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(dev.type == "cuda")):
            pred_r, zr_t = model.rgb_expert(rgb_t, st_t, return_latent=True)
            pred_g, zg_t = model.geo_expert(geo_t, st_t, return_latent=True)
            loss_act = F.l1_loss(pred_g, chunks) + F.l1_loss(pred_r, chunks) + 0.15 * F.l1_loss(pred_r, pred_g.detach())
            loss_wm = torch.tensor(0.0, device=dev)
            if use_wm:
                with torch.no_grad():
                    _, zr_tgt = ema.rgb_expert.encode_scene(rgb_4, st_4)
                    _, zg_tgt = ema.geo_expert.encode_scene(geo_4, st_4)
                lr_lat, lr_pro, lr_idm = model.rgb_expert.world_losses(zr_t, zr_tgt, st_t, st_4, chunks)
                lg_lat, lg_pro, lg_idm = model.geo_expert.world_losses(zg_t, zg_tgt, st_t, st_4, chunks)
                loss_wm = 0.18 * (lr_lat + lg_lat) + 0.22 * (lr_pro + lg_pro) + 0.12 * (lr_idm + lg_idm)
            loss = loss_act + loss_wm

        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        sched.step()
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.994).add_(pm, alpha=0.006)
        last_a = float(loss_act.item())
        last_w = float(loss_wm.item())
        if step % 3500 == 0 or step == steps:
            print(f"[TRAIN-E16B:{variant}] step {step}/{steps} act_L1={last_a:.4f} wm={last_w:.4f} ({time.time()-t0:.1f}s)", flush=True)

    meta = {
        "variant": variant,
        "use_world_model": use_wm,
        "n_params": int(sum(p.numel() for p in model.parameters())),
        "n_demos": len(eps120),
        "steps": steps,
        "final_act_l1": round(last_a, 4),
        "final_wm_loss": round(last_w, 4),
        "train_sec": round(time.time() - t0, 1),
    }
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": ema.state_dict(), "config": meta, "norm": {k: v.tolist() for k, v in norm.items()}, "train_meta": meta}, str(ckpt_path))
    return meta


# ---------------- Track A Evaluator + 3D Representation Probe ----------------
def _init_lift16(ckpts: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpts.items():
        ck = torch.load(cp, map_location=dev, weights_only=False)
        m = WAMCoordConvACT(use_world_model=bool(ck["config"]["use_world_model"])).to(dev)
        m.load_state_dict(ck["model"])
        m.eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        models[mk] = (m, norm)

    env = make_lift_env_rgbd(camera_depths=False)
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")
    orig_geoms = {}
    for gname in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor"):
        gid = sim_m.geom_name2id(gname)
        orig_geoms[gname] = (gid, int(sim_m.geom_matid[gid]), sim_m.geom_rgba[gid].copy(), sim_m.geom_friction[gid].copy())
    _W13.update(
        dev=dev, env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "frontview_image")),
        av_cam_id=av_cam_id, cube_bid=cube_bid, orig_geoms=orig_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(), orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(), orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(), orig_cube_mass=float(sim_m.body_mass[cube_bid]),
    )
    _WL16["models"] = models


def _eval_one_lift16(args: tuple[str, str, str, int, int]) -> dict:
    # args: (policy_key, mode, suite_or_color, seed_idx, seed)
    pol_key, mode, tag, seed_idx, seed = args
    env = _W13["env"]
    proxy = _W13["proxy"]
    dev = _W13["dev"]
    base_mk = "e16b_wam_act_20d" if pol_key == "e16c_wam_act_rerank" else pol_key
    model, norm = _WL16["models"][base_mk]

    if mode == "color4":
        # Clean table, 4 unseen colors (exact E4/E5 protocol)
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
        if COLOR4_RGBA[tag] is not None:
            set_cube_color(env, COLOR4_RGBA[tag])
        env.sim.forward()
        obs_safe = proxy._filter(env._get_observations(force_update=True))
    else:
        sidx = dict(S5_SUITES)[tag]
        meta = _apply_e13_suite(sidx, seed_idx, seed)
        obs_safe = meta["obs_safe"]
        cube0_z = meta["cube0_z"]

    te = deque(maxlen=12)
    hold = 0
    success = False
    steps_taken = MAX_STEPS
    cycle_errs = []
    use_rerank = pol_key == "e16c_wam_act_rerank"

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        rgb8_t = torch.from_numpy(rgb8).float().unsqueeze(0).to(dev)
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)

        with torch.no_grad():
            if use_rerank:
                pred, ce = model.act_with_cycle_rerank(rgb8_t, st_t, n_cand=5)
                cycle_errs.append(ce)
            else:
                pred = model(rgb8_t, st_t)

        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te.append((t, ch))
        acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
        ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
        ws_k /= ws_k.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)

        obs_safe, _, _, _ = proxy.step(a)
        ok, hold, _, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
        if ok:
            success = True
            steps_taken = t + 1
            break

    return {
        "policy": pol_key,
        "mode": mode,
        "tag": tag,
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps_taken),
        "mean_cycle_err": round(float(np.mean(cycle_errs)), 4) if cycle_errs else 0.0,
    }


def run_3d_representation_probe(ckpts: dict[str, Path], dev: torch.device) -> dict:
    """Mechanistic 3D Linear Probe (like E5): freeze encoders, regress 3D cube pos on 4 colors (unseen seeds)."""
    env = make_lift_env_rgbd(camera_depths=False)
    env.reset()
    env.hard_reset = False

    # Collect 400 unseen frames across 4 colors (train probe on 240, test on 160 disjoint seeds)
    imgs, sts, ys = [], [], []
    for ci, cname in enumerate(COLORS_4):
        for sd in range(9700, 9800):
            set_seed(env, sd)
            obs = env.reset()
            if COLOR4_RGBA[cname] is not None:
                set_cube_color(env, COLOR4_RGBA[cname])
                env.sim.forward()
                obs = env._get_observations(force_update=True)
            av = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            imgs.append(np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32))
            sts.append(get_proprio_state(obs))
            ys.append(np.asarray(obs["cube_pos"], dtype=np.float32))
    env.close()

    imgs_np = np.asarray(imgs, dtype=np.float32)
    sts_np = np.asarray(sts, dtype=np.float32)
    ys_np = np.asarray(ys, dtype=np.float32)
    # Disjoint seed split: first 60 seeds/color train, last 40 seeds/color test
    tr_mask = np.array([(i % 100) < 60 for i in range(len(ys_np))])
    te_mask = ~tr_mask

    probe_out = {}
    for mk, cp in ckpts.items():
        ck = torch.load(str(cp), map_location=dev, weights_only=False)
        m = WAMCoordConvACT(use_world_model=bool(ck["config"]["use_world_model"])).to(dev)
        m.load_state_dict(ck["model"])
        m.eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        feats = []
        with torch.no_grad():
            for i0 in range(0, len(imgs_np), 64):
                x = torch.from_numpy(imgs_np[i0 : i0 + 64]).to(dev)
                s = torch.from_numpy((sts_np[i0 : i0 + 64] - norm["state_mean"]) / norm["state_std"]).float().to(dev)
                _, z = m.encode_scene(x, s)
                feats.append(z.cpu().numpy())
        X = np.concatenate(feats, axis=0)
        # Closed-form Ridge regression (alpha=1.0)
        Xtr, Ytr = X[tr_mask], ys_np[tr_mask]
        Xte, Yte = X[te_mask], ys_np[te_mask]
        mu = Xtr.mean(axis=0, keepdims=True)
        sd = np.maximum(Xtr.std(axis=0, keepdims=True), 1e-4)
        Xtr_n = (Xtr - mu) / sd
        Xte_n = (Xte - mu) / sd
        A = Xtr_n.T @ Xtr_n + 10.0 * np.eye(Xtr_n.shape[1])
        W = np.linalg.solve(A, Xtr_n.T @ (Ytr - Ytr.mean(axis=0, keepdims=True)))
        pred = Xte_n @ W + Ytr.mean(axis=0, keepdims=True)
        err_mm = np.linalg.norm(pred - Yte, axis=1) * 1000.0
        probe_out[mk] = {
            "mean_3d_err_mm": round(float(np.mean(err_mm)), 2),
            "median_3d_err_mm": round(float(np.median(err_mm)), 2),
            "per_color_mm": {
                COLORS_4[c]: round(float(np.mean(err_mm[c * 40 : (c + 1) * 40])), 2) for c in range(4)
            },
        }
    return probe_out


# ---------------- Track B PushT Evaluator ----------------
def _init_pusht16(ckpts: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpts.items():
        ck = torch.load(cp, map_location=dev, weights_only=False)
        m = PushTWAMDualACT(hidden=176, use_world_model=bool(ck["config"]["use_world_model"])).to(dev)
        m.load_state_dict(ck["model"])
        m.eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
        models[mk] = (m, norm)

    env = make_pusht_env_rgbd(camera_depths=True)
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")
    orig_geoms = {
        gn: (sim_m.geom_name2id(gn), int(sim_m.geom_matid[sim_m.geom_name2id(gn)]),
             sim_m.geom_rgba[sim_m.geom_name2id(gn)].copy(), sim_m.geom_friction[sim_m.geom_name2id(gn)].copy())
        for gn in ("table_visual", "table_collision", "floor")
    }
    t_geoms = [(sim_m.geom_name2id(gn), sim_m.geom_friction[sim_m.geom_name2id(gn)].copy())
               for gn in sim_m.geom_names if ("t_bar" in gn or "t_stem" in gn)]
    _W14.update(
        dev=dev, env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "agentview_depth")),
        av_cam_id=av_cam_id, cube_bid=cube_bid, orig_geoms=orig_geoms, t_geoms=t_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(), orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(), orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(), orig_cube_mass=float(sim_m.body_mass[cube_bid]),
        znear=float(sim_m.vis.map.znear) * float(sim_m.stat.extent),
        zfar=float(sim_m.vis.map.zfar) * float(sim_m.stat.extent),
    )
    _WP16["models"] = models
    _WP16["ckpts"] = ckpts
    _WP16["dev_str"] = dev_str


def _eval_one_pusht16(args: tuple[str, str, int, int]) -> dict:
    for attempt in range(3):
        try:
            return _eval_one_pusht16_once(args)
        except AssertionError:
            if attempt == 2:
                raise
            try:
                _W14["env"].close()
            except Exception:
                pass
            _init_pusht16(_WP16["ckpts"], _WP16["dev_str"])
    raise RuntimeError("Unreachable")


def _eval_one_pusht16_once(args: tuple[str, str, int, int]) -> dict:
    mk, sname, sidx, seed = args
    env = _W14["env"]
    proxy = _W14["proxy"]
    dev = _W14["dev"]
    model, norm = _WP16["models"][mk]
    zn, zf = _W14["znear"], _W14["zfar"]

    obs_safe = _apply_e14_suite(sidx, seed)
    rgb_blackout = sidx == 3
    depth_dropout = sidx == 4
    prev_av, prev_d = None, None
    te = deque(maxlen=12)
    hold = 0
    best_cov = 0.0
    success = False
    steps_taken = MAX_STEPS

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        if rgb_blackout:
            av.fill(0.0)
        if depth_dropout:
            av_d = np.zeros((CAM_SIZE, CAM_SIZE), dtype=np.float32)
        else:
            raw_ad = np.asarray(obs_safe["agentview_depth"], dtype=np.float32)
            if not (np.isfinite(raw_ad).all() and float(raw_ad.min()) >= -0.05 and float(raw_ad.max()) <= 1.05):
                # Re-render once if concurrent GPU load caused a transient EGL depth glitch
                obs_safe = proxy._filter(env._get_observations(force_update=True))
                raw_ad = np.asarray(obs_safe["agentview_depth"], dtype=np.float32)
            assert np.isfinite(raw_ad).all() and float(raw_ad.min()) >= -0.05 and float(raw_ad.max()) <= 1.05, (
                f"Corrupted EGL depth buffer in PushT eval: [{raw_ad.min()}, {raw_ad.max()}]"
            )
            av_d = depth_to_disparity_clip(np.nan_to_num(raw_ad, nan=1.0), CAMERA_MAIN, zn, zf)
        if prev_av is None:
            prev_av, prev_d = av.copy(), av_d.copy()
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(prev_d, av_d)
        with torch.no_grad():
            pred, _ = model(
                torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                torch.from_numpy(st).float().unsqueeze(0).to(dev),
            )
        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te.append((t, ch))
        acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
        ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
        ws_k /= ws_k.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
        prev_av, prev_d = av, av_d
        obs_safe, _, _, _ = proxy.step(a)
        done, hold, cov, _, _ = pusht_metrics(env, hold)
        if cov > best_cov:
            best_cov = cov
        if done:
            success = True
            steps_taken = t + 1
            break

    return {"model": mk, "suite": sname, "seed": int(seed), "success": bool(success), "steps": int(steps_taken), "best_cov": round(float(best_cov), 4)}


def run_e16(
    work_dir: Path,
    lift_demos: Path,
    pusht_demos: Path,
    out_json: Path,
    device_str: str = "cuda:1",
    eval_device_str: str = "cpu",
    workers: int = 10,
    steps_a: int = 12000,
    steps_b: int = 14000,
    n_seeds: int = 50,
):
    t_all = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    ctx = get_context("spawn")

    # ---- Track A: Low-Data Lift (n=20 demos) ----
    eps20 = load_rgbd_episodes(lift_demos, n_demos=20)
    norm_a = compute_norm(eps20)
    ckpts_a = {
        "e16a_act_20d": work_dir / f"e16a_act_20d_{steps_a}.pt",
        "e16b_wam_act_20d": work_dir / f"e16b_wam_act_20d_{steps_a}.pt",
    }
    train_a = {}
    for mk, cp in ckpts_a.items():
        train_a[mk] = train_track_a(mk, eps20, norm_a, cp, steps=steps_a, dev=dev, seed=1111)
        torch.cuda.empty_cache()

    print("[E16-PROBE] Running 3D Linear Representation Probe on frozen e16a vs e16b...", flush=True)
    probe_3d = run_3d_representation_probe(ckpts_a, dev)
    print("[E16-PROBE] Results:", probe_3d, flush=True)
    torch.cuda.empty_cache()

    seeds_l = list(COLOR_UNSEEN_SEEDS_50[:n_seeds])
    pols_a = ["e16a_act_20d", "e16b_wam_act_20d", "e16c_wam_act_rerank"]
    tasks_a = []
    for pk in pols_a:
        for c in COLORS_4:
            for si, sd in enumerate(seeds_l):
                tasks_a.append((pk, "color4", c, si, sd))
        for sname, _ in S5_SUITES:
            for si, sd in enumerate(seeds_l):
                tasks_a.append((pk, "s5", sname, si, sd))

    t0 = time.time()
    print(f"[E16-EVAL-A] Running {len(tasks_a)} low-data Lift rollouts (workers={workers})...", flush=True)
    rows_a = []
    with ctx.Pool(processes=workers, initializer=_init_lift16, initargs=({k: str(v) for k, v in ckpts_a.items()}, eval_device_str)) as pool:
        for r in pool.imap_unordered(_eval_one_lift16, tasks_a, chunksize=4):
            rows_a.append(r)
            if len(rows_a) % 150 == 0 or len(rows_a) == len(tasks_a):
                print(f"[E16-EVAL-A] progress {len(rows_a)}/{len(tasks_a)} ({time.time()-t0:.1f}s)", flush=True)

    by_a = {pk: {"color4": {c: [] for c in COLORS_4}, "s5": {s: [] for s, _ in S5_SUITES}} for pk in pols_a}
    for r in rows_a:
        by_a[r["policy"]][r["mode"]][r["tag"]].append(r)
    for pk in pols_a:
        for c in COLORS_4:
            by_a[pk]["color4"][c].sort(key=lambda x: x["seed"])
        for s, _ in S5_SUITES:
            by_a[pk]["s5"][s].sort(key=lambda x: x["seed"])

    sum_a = {}
    for pk in pols_a:
        sum_a[pk] = {"color4": {}, "s5": {}}
        ok_c, n_c = 0, 0
        for c in COLORS_4:
            rs = by_a[pk]["color4"][c]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_c += k
            n_c += n
            sum_a[pk]["color4"][c] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi]}
        rc, loc, hic = wilson_ci(ok_c, n_c)
        sum_a[pk]["color4"]["overall_200"] = {"n_ok": ok_c, "n": n_c, "rate": rc, "ci95": [loc, hic]}

        ok_s, n_s = 0, 0
        for s, _ in S5_SUITES:
            rs = by_a[pk]["s5"][s]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_s += k
            n_s += n
            sum_a[pk]["s5"][s] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi]}
        rs5, los5, his5 = wilson_ci(ok_s, n_s)
        sum_a[pk]["s5"]["overall_250"] = {"n_ok": ok_s, "n": n_s, "rate": rs5, "ci95": [los5, his5]}

    mcn_a = {
        "color4_200": {
            "p_wam_vs_act": mcnemar_exact_p(
                [x["success"] for c in COLORS_4 for x in by_a["e16b_wam_act_20d"]["color4"][c]],
                [x["success"] for c in COLORS_4 for x in by_a["e16a_act_20d"]["color4"][c]],
            ),
            "p_rerank_vs_act": mcnemar_exact_p(
                [x["success"] for c in COLORS_4 for x in by_a["e16c_wam_act_rerank"]["color4"][c]],
                [x["success"] for c in COLORS_4 for x in by_a["e16a_act_20d"]["color4"][c]],
            ),
        },
        "s5_250": {
            "p_wam_vs_act": mcnemar_exact_p(
                [x["success"] for s, _ in S5_SUITES for x in by_a["e16b_wam_act_20d"]["s5"][s]],
                [x["success"] for s, _ in S5_SUITES for x in by_a["e16a_act_20d"]["s5"][s]],
            ),
            "p_rerank_vs_act": mcnemar_exact_p(
                [x["success"] for s, _ in S5_SUITES for x in by_a["e16c_wam_act_rerank"]["s5"][s]],
                [x["success"] for s, _ in S5_SUITES for x in by_a["e16a_act_20d"]["s5"][s]],
            ),
        },
    }

    # ---- Track B: PushT Hard Sim-to-Real p2 Breakthrough ----
    eps120 = load_pusht_rgbd_episodes(pusht_demos, n_demos=120)
    norm_b = compute_pusht_norm(eps120)
    ckpts_b = {
        "e16d_pusht_pr_act_dr": work_dir / f"e16d_pusht_pr_act_dr_{steps_b}.pt",
        "e16e_pusht_wam_pr": work_dir / f"e16e_pusht_wam_pr_{steps_b}.pt",
    }
    train_b = {}
    for mk, cp in ckpts_b.items():
        train_b[mk] = train_track_b(mk, eps120, norm_b, cp, steps=steps_b, dev=dev, seed=1111)
        torch.cuda.empty_cache()

    seeds_p = list(SEEDS_PUSHT_50[:n_seeds])
    tasks_b = [(mk, sname, sidx, sd) for mk in ckpts_b for sname, sidx in E14_SUITES for sd in seeds_p]
    t1 = time.time()
    print(f"[E16-EVAL-B] Running {len(tasks_b)} zero-reset PushT rollouts (workers={workers})...", flush=True)
    rows_b = []
    with ctx.Pool(processes=workers, initializer=_init_pusht16, initargs=({k: str(v) for k, v in ckpts_b.items()}, eval_device_str)) as pool:
        for r in pool.imap_unordered(_eval_one_pusht16, tasks_b, chunksize=4):
            rows_b.append(r)
            if len(rows_b) % 80 == 0 or len(rows_b) == len(tasks_b):
                print(f"[E16-EVAL-B] progress {len(rows_b)}/{len(tasks_b)} ({time.time()-t1:.1f}s)", flush=True)

    by_b = {mk: {s: [] for s, _ in E14_SUITES} for mk in ckpts_b}
    for r in rows_b:
        by_b[r["model"]][r["suite"]].append(r)
    for mk in ckpts_b:
        for s, _ in E14_SUITES:
            by_b[mk][s].sort(key=lambda x: x["seed"])

    sum_b = {}
    for mk in ckpts_b:
        sum_b[mk] = {}
        ok_a, n_a = 0, 0
        for s, _ in E14_SUITES:
            rs = by_b[mk][s]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_a += k
            n_a += n
            sum_b[mk][s] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi], "mean_cov": round(float(np.mean([x["best_cov"] for x in rs])), 4)}
        ra, loa, hia = wilson_ci(ok_a, n_a)
        sum_b[mk]["overall_200"] = {"n_ok": ok_a, "n": n_a, "rate": ra, "ci95": [loa, hia]}

    mcn_b = {
        s: {
            "p_wam_vs_dr": mcnemar_exact_p(
                [x["success"] for x in by_b["e16e_pusht_wam_pr"][s]],
                [x["success"] for x in by_b["e16d_pusht_pr_act_dr"][s]],
            )
        }
        for s, _ in E14_SUITES
    }
    mcn_b["overall_200"] = {
        "p_wam_vs_dr": mcnemar_exact_p(
            [x["success"] for s, _ in E14_SUITES for x in by_b["e16e_pusht_wam_pr"][s]],
            [x["success"] for s, _ in E14_SUITES for x in by_b["e16d_pusht_pr_act_dr"][s]],
        )
    }

    payload = {
        "experiment": "E16_Self_Supervised_Latent_World_Action_Model_WAM_ACT",
        "protocol": {
            "zero_pretraining": True,
            "zero_oracle": True,
            "world_model_signals": "JEPA-EMA future visual latent (h=4,8) + future 16D proprioceptive contact state + Inverse Dynamics Consistency (IDM)",
            "total_rollouts": len(rows_a) + len(rows_b),
            "elapsed_sec": round(time.time() - t_all, 1),
        },
        "track_a_lift_20demos": {
            "train": train_a,
            "probe_3d_unseen_4colors": probe_3d,
            "summary": sum_a,
            "mcnemar": mcn_a,
            "rows": by_a,
        },
        "track_b_pusht_sim2real": {
            "train": train_b,
            "summary": sum_b,
            "mcnemar": mcn_b,
            "rows": by_b,
        },
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n================ E16 TRACK A: LOW-DATA LIFT (20 DEMOS) ================")
    for pk in pols_a:
        c4 = sum_a[pk]["color4"]["overall_200"]
        s5 = sum_a[pk]["s5"]["overall_250"]
        print(f"  {pk:22s} | 4-Color={c4['n_ok']:3d}/200 ({c4['rate']*100:5.1f}%) | Sim2Real-s1..5={s5['n_ok']:3d}/250 ({s5['rate']*100:5.1f}%)", flush=True)
    print("  3D Probe:", probe_3d, "| McNemar:", mcn_a, flush=True)

    print("\n================ E16 TRACK B: PUSHT HARD SIM2REAL (120 DEMOS) ================")
    for mk in ckpts_b:
        sb = sum_b[mk]
        print(
            f"  {mk:22s} | All4={sb['overall_200']['n_ok']:3d}/200 ({sb['overall_200']['rate']*100:5.1f}%)"
            f" | p1={sb['p1_clean']['rate']*100:4.0f}% p2={sb['p2_sim2real_dark_table']['rate']*100:4.0f}%(cov={sb['p2_sim2real_dark_table']['mean_cov']*100:4.1f}%)"
            f" p3={sb['p3_rgb_blackout']['rate']*100:4.0f}% p4={sb['p4_depth_dropout']['rate']*100:4.0f}%",
            flush=True,
        )
    print("  PushT McNemar:", mcn_b, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, required=True)
    ap.add_argument("--lift-demos", type=Path, required=True)
    ap.add_argument("--pusht-demos", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=EVIDENCE_DIR / "ext_e16_world_action_model.json")
    ap.add_argument("--device", type=str, default="cuda:1")
    ap.add_argument("--eval-device", type=str, default="cpu")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--steps-a", type=int, default=12000)
    ap.add_argument("--steps-b", type=int, default=14000)
    ap.add_argument("--n-seeds", type=int, default=50)
    ap.add_argument("--reeval-b-only", action="store_true")
    args = ap.parse_args()
    if args.reeval_b_only:
        d = json.loads(args.out.read_text(encoding="utf-8"))
        ckpts_b = {
            "e16d_pusht_pr_act_dr": args.work_dir / f"e16d_pusht_pr_act_dr_{args.steps_b}.pt",
            "e16e_pusht_wam_pr": args.work_dir / f"e16e_pusht_wam_pr_{args.steps_b}.pt",
        }
        ctx = get_context("spawn")
        seeds_p = list(SEEDS_PUSHT_50[: args.n_seeds])
        tasks_b = [(mk, sname, sidx, sd) for mk in ckpts_b for sname, sidx in E14_SUITES for sd in seeds_p]
        t1 = time.time()
        print(f"[E16-REEVAL-B] Running {len(tasks_b)} clean depth-verified PushT rollouts (workers={args.workers})...", flush=True)
        rows_b = []
        with ctx.Pool(processes=args.workers, initializer=_init_pusht16, initargs=({k: str(v) for k, v in ckpts_b.items()}, args.eval_device)) as pool:
            for r in pool.imap_unordered(_eval_one_pusht16, tasks_b, chunksize=4):
                rows_b.append(r)
                if len(rows_b) % 80 == 0 or len(rows_b) == len(tasks_b):
                    print(f"[E16-REEVAL-B] progress {len(rows_b)}/{len(tasks_b)} ({time.time()-t1:.1f}s)", flush=True)
        by_b = {mk: {s: [] for s, _ in E14_SUITES} for mk in ckpts_b}
        for r in rows_b:
            by_b[r["model"]][r["suite"]].append(r)
        for mk in ckpts_b:
            for s, _ in E14_SUITES:
                by_b[mk][s].sort(key=lambda x: x["seed"])
        sum_b = {}
        for mk in ckpts_b:
            sum_b[mk] = {}
            ok_a, n_a = 0, 0
            for s, _ in E14_SUITES:
                rs = by_b[mk][s]
                k, n = sum(1 for x in rs if x["success"]), len(rs)
                rt, lo, hi = wilson_ci(k, n)
                ok_a += k; n_a += n
                sum_b[mk][s] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi], "mean_cov": round(float(np.mean([x["best_cov"] for x in rs])), 4)}
            ra, loa, hia = wilson_ci(ok_a, n_a)
            sum_b[mk]["overall_200"] = {"n_ok": ok_a, "n": n_a, "rate": ra, "ci95": [loa, hia]}
        mcn_b = {
            s: {"p_wam_vs_dr": mcnemar_exact_p([x["success"] for x in by_b["e16e_pusht_wam_pr"][s]], [x["success"] for x in by_b["e16d_pusht_pr_act_dr"][s]])}
            for s, _ in E14_SUITES
        }
        mcn_b["overall_200"] = {"p_wam_vs_dr": mcnemar_exact_p([x["success"] for s, _ in E14_SUITES for x in by_b["e16e_pusht_wam_pr"][s]], [x["success"] for s, _ in E14_SUITES for x in by_b["e16d_pusht_pr_act_dr"][s]])}
        d["track_b_pusht_sim2real"]["summary"] = sum_b
        d["track_b_pusht_sim2real"]["mcnemar"] = mcn_b
        d["track_b_pusht_sim2real"]["rows"] = by_b
        args.out.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\n================ E16 TRACK B CLEAN RE-EVAL (n=50/suite) ================")
        for mk in ckpts_b:
            sb = sum_b[mk]
            print(f"  {mk:22s} | All4={sb['overall_200']['n_ok']:3d}/200 ({sb['overall_200']['rate']*100:5.1f}%) | p1={sb['p1_clean']['rate']*100:4.0f}% p2={sb['p2_sim2real_dark_table']['rate']*100:4.0f}%(cov={sb['p2_sim2real_dark_table']['mean_cov']*100:4.1f}%) p3={sb['p3_rgb_blackout']['rate']*100:4.0f}% p4={sb['p4_depth_dropout']['rate']*100:4.0f}%", flush=True)
        print("  PushT McNemar:", mcn_b, flush=True)
        return
    run_e16(
        args.work_dir, args.lift_demos, args.pusht_demos, args.out,
        device_str=args.device, eval_device_str=args.eval_device,
        workers=args.workers, steps_a=args.steps_a, steps_b=args.steps_b, n_seeds=args.n_seeds,
    )


if __name__ == "__main__":
    main()
