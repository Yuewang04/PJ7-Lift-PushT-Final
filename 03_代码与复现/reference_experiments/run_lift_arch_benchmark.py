#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 81A: Head-to-Head Benchmark of 7 Visuomotor Imitation Learning Architectures on Lift (4 Colors x 50 Seeds).

All models train on the exact same 50 pure dual-camera RGB demonstrations (lift_demos_cal3_wrist.hdf5)
with identical GPU-vectorized Lambertian-matched color-invariance augmentation (28% Red / 56% HSV / 16% Gray),
AdamW + Cosine LR, EMA=0.996, seed=1111, 12,000 steps (BC-MLP/LSTM-GMM/ResNet18-ACT/ViT-ACT/Diffusion-UNet/Flow-Matching)
and compare against Round 80 champion CoordConv-ACT v3.

Evaluated on unseen seeds 9600-9649 (n=50 each, plus 9600-9629 n=30 slice) across Red, Blue, Green, Yellow (200 rollouts/model),
logging success rate, step count, action jerk, and structured failure taxonomy (F1_reach_miss, F2_grasp_slip, F3_lift_short).
"""
import argparse
import copy
import json
import math
import os
import sys
import time
from collections import deque
from multiprocessing import Pool

import h5py
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as tv_models

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

ROOT = os.environ.get("PJ7_DATA_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _compat  # noqa: F401
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from act_model import ACT  # noqa: E402
from common import (  # noqa: E402
    ACT_DIM,
    CAM_SIZE,
    CHUNK_LEN,
    CONTROL_FREQ,
    GRASP_DIST_MAX,
    HOLD_STEPS,
    HORIZON,
    LIFT_MARGIN,
    MAX_STEPS,
    ROBOT,
    STATE_DIM,
    get_state,
    set_seed,
)

DEMO_PATH = os.path.join(ROOT, "02_demos", "lift_demos_cal3_wrist.hdf5")
OUT_DIR = os.path.join(ROOT, "results", "redo_v81")
R80_CKPT = os.path.join(os.path.dirname(__file__), "..", "checkpoints", "lift_coordconv_v3_s1111_12k.pt")
SEEDS_50 = list(range(9600, 9650))

COLOR_MAP = {
    "red": None,
    "blue": [0.06, 0.22, 0.88, 1.0],
    "green": [0.08, 0.72, 0.18, 1.0],
    "yellow": [0.90, 0.78, 0.08, 1.0],
}

_LIN = np.linspace(-1.0, 1.0, CAM_SIZE, dtype=np.float32)
_YY, _XX = np.meshgrid(_LIN, _LIN, indexing="ij")
_COORD2_NP = np.stack([_XX, _YY], axis=0)  # (2, 84, 84)


# ---------------------------------------------------------------------------
# Data loading & GPU-vectorized Lambertian Color-Invariance Augmentation
# ---------------------------------------------------------------------------
def load_demos_pure(path, n_demos=50):
    eps = []
    with h5py.File(path, "r") as f:
        keys = sorted(f["data"].keys())[:n_demos]
        for k in keys:
            g = f["data"][k]
            av = g["obs/agentview_image"][:]
            wr = g["obs/wrist_image"][:]
            imgs = np.concatenate(
                [av.transpose(0, 3, 1, 2), wr.transpose(0, 3, 1, 2)], axis=1
            )  # (T, 6, 84, 84) uint8
            eps.append({
                "seed": int(g.attrs["seed"]),
                "imgs": imgs,
                "states": np.asarray(g["obs/state"][:], dtype=np.float32),
                "acts": np.asarray(g["actions"][:], dtype=np.float32),
            })
    return eps


def compute_norm(eps):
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


def _hsv_to_rgb_torch(h, s, v):
    """Vectorized HSV -> RGB for tensors of shape (B,)."""
    h6 = (h * 6.0) % 6.0
    i = torch.floor(h6).long()
    f = h6 - i.float()
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    r = torch.where(i == 0, v, torch.where(i == 1, q, torch.where(i == 2, p, torch.where(i == 3, p, torch.where(i == 4, t, v)))))
    g = torch.where(i == 0, t, torch.where(i == 1, v, torch.where(i == 2, v, torch.where(i == 3, q, torch.where(i == 4, p, p)))))
    b = torch.where(i == 0, p, torch.where(i == 1, p, torch.where(i == 2, t, torch.where(i == 3, v, torch.where(i == 4, v, q)))))
    return torch.stack([r, g, b], dim=-1)  # (B, 3)


def _recolor_cam_batch(cam, target_rgb):
    """cam: (B, 3, H, W) float [0,1]; target_rgb: (B, 3)."""
    B = cam.shape[0]
    r_ch = cam[:, 0]
    red_ex = r_ch - torch.maximum(cam[:, 1], cam[:, 2])
    w = ((red_ex - 0.06) / 0.13).clamp(0.0, 1.0)
    mask = w > 0.25
    masked_vals = torch.where(mask, r_ch, torch.zeros_like(r_ch)).reshape(B, -1)
    cnt = mask.reshape(B, -1).sum(dim=-1)
    sorted_vals, _ = masked_vals.sort(dim=-1)
    N_pix = sorted_vals.shape[1]
    k_top = torch.clamp((cnt.float() * 0.08).long(), min=1)
    idx = N_pix - k_top
    p92 = sorted_vals.gather(1, idx.unsqueeze(1)).squeeze(1)
    ref_hi = torch.where(cnt > 0, torch.clamp(p92, min=0.35), torch.full_like(p92, 0.55))
    shade = (r_ch / ref_hi[:, None, None]).clamp(0.18, 1.15)
    recol = (target_rgb[:, :, None, None] * shade[:, None, :, :] + 0.02).clamp(0.0, 1.0)
    return cam * (1.0 - w[:, None, :, :]) + recol * w[:, None, :, :]


class GPUReplayDataset:
    """Stores all 50 Lift demos in GPU/pinned tensors for ultra-fast vectorized sampling (~10x faster)."""
    def __init__(self, eps, norm, device):
        self.device = device
        self.n_eps = len(eps)
        self.lengths = [len(e["acts"]) for e in eps]
        self.max_T = max(self.lengths)
        # Keep uint8 images on GPU (~210 MB total for 50 eps)
        self.imgs = [torch.from_numpy(e["imgs"]).to(device) for e in eps]
        self.states = [
            torch.from_numpy((e["states"] - norm["state_mean"]) / norm["state_std"]).to(device)
            for e in eps
        ]
        self.acts_std = [
            torch.from_numpy((e["acts"] - norm["act_mean"]) / norm["act_std"]).to(device)
            for e in eps
        ]
        self.acts_sym = [
            torch.from_numpy((e["acts"] - norm["act_center"]) / norm["act_scale"]).to(device)
            for e in eps
        ]
        self.coord2 = torch.from_numpy(_COORD2_NP).to(device)

    @torch.no_grad()
    def augment_images(self, im6, use_coord=False):
        """im6: (B, 6, 84, 84) float [0,1] on device."""
        B = im6.shape[0]
        p = torch.rand(B, device=self.device)
        m_hsv = (p >= 0.28) & (p < 0.84)
        m_gray = p >= 0.84

        if m_hsv.any():
            h = torch.rand(m_hsv.sum(), device=self.device)
            s = 0.58 + 0.40 * torch.rand_like(h)
            v = 0.48 + 0.47 * torch.rand_like(h)
            rgb = _hsv_to_rgb_torch(h, s, v)
            sub = im6[m_hsv]
            av = _recolor_cam_batch(sub[:, :3], rgb)
            wr = _recolor_cam_batch(sub[:, 3:], rgb)
            im6[m_hsv] = torch.cat([av, wr], dim=1)

        if m_gray.any():
            sub = im6[m_gray]
            av_l = (0.299 * sub[:, 0] + 0.587 * sub[:, 1] + 0.114 * sub[:, 2]).unsqueeze(1).expand(-1, 3, -1, -1)
            wr_l = (0.299 * sub[:, 3] + 0.587 * sub[:, 4] + 0.114 * sub[:, 5]).unsqueeze(1).expand(-1, 3, -1, -1)
            im6[m_gray] = torch.cat([av_l, wr_l], dim=1)

        gain = (0.92 + 0.16 * torch.rand(B, 1, 1, 1, device=self.device))
        bias = (-0.025 + 0.050 * torch.rand(B, 1, 1, 1, device=self.device))
        im6 = (im6 * gain + bias).clamp(0.0, 1.0)
        if use_coord:
            c2 = self.coord2.unsqueeze(0).expand(B, -1, -1, -1)
            return torch.cat([im6, c2], dim=1)
        return im6

    @torch.no_grad()
    def sample_chunk_batch(self, batch, chunk_len, use_coord=False, act_mode="std"):
        ep_ids = torch.randint(0, self.n_eps, (batch,), device="cpu").tolist()
        im_list, st_list, ac_list, mask_list = [], [], [], []
        act_src = self.acts_sym if act_mode == "sym" else self.acts_std
        for eid in ep_ids:
            T = self.lengths[eid]
            t = int(torch.randint(0, T, (1,)).item())
            im_list.append(self.imgs[eid][t])
            st_list.append(self.states[eid][t])
            end = min(t + chunk_len, T)
            L = end - t
            a_seg = act_src[eid][t:end]
            m = torch.zeros(chunk_len, device=self.device)
            m[:L] = 1.0
            if L < chunk_len:
                pad = a_seg[-1:].expand(chunk_len - L, -1)
                a_seg = torch.cat([a_seg, pad], dim=0)
            ac_list.append(a_seg)
            mask_list.append(m)
        im6 = torch.stack(im_list, dim=0).float() / 255.0
        imgs = self.augment_images(im6, use_coord=use_coord)
        return imgs, torch.stack(st_list, dim=0), torch.stack(ac_list, dim=0), torch.stack(mask_list, dim=0)

    @torch.no_grad()
    def sample_seq_batch(self, batch, seq_len=10):
        """Sample (B, seq_len, 6, 84, 84), (B, seq_len, S), (B, seq_len, A) with consistent episode aug."""
        ep_ids = torch.randint(0, self.n_eps, (batch,), device="cpu").tolist()
        im_list, st_list, ac_list = [], [], []
        for eid in ep_ids:
            T = self.lengths[eid]
            t_end = int(torch.randint(1, T + 1, (1,)).item())
            idx = [max(0, t_end - seq_len + j) for j in range(seq_len)]
            idx_t = torch.tensor(idx, device=self.device)
            im_list.append(self.imgs[eid][idx_t])
            st_list.append(self.states[eid][idx_t])
            ac_list.append(self.acts_std[eid][idx_t])
        im6 = torch.stack(im_list, dim=0).float() / 255.0  # (B, S, 6, H, W)
        # Apply consistent color augmentation across sequence steps of the same episode
        B, S = im6.shape[:2]
        flat = im6.reshape(B * S, 6, CAM_SIZE, CAM_SIZE)
        # Generate B random draws and repeat_interleave S times for temporal color consistency
        p = torch.rand(B, device=self.device).repeat_interleave(S)
        m_hsv = (p >= 0.28) & (p < 0.84)
        m_gray = p >= 0.84
        if m_hsv.any():
            h_ep = torch.rand(B, device=self.device)
            s_ep = 0.58 + 0.40 * torch.rand(B, device=self.device)
            v_ep = 0.48 + 0.47 * torch.rand(B, device=self.device)
            rgb_rep = _hsv_to_rgb_torch(h_ep, s_ep, v_ep).repeat_interleave(S, dim=0)[m_hsv]
            sub = flat[m_hsv]
            av = _recolor_cam_batch(sub[:, :3], rgb_rep)
            wr = _recolor_cam_batch(sub[:, 3:], rgb_rep)
            flat[m_hsv] = torch.cat([av, wr], dim=1)
        if m_gray.any():
            sub = flat[m_gray]
            av_l = (0.299 * sub[:, 0] + 0.587 * sub[:, 1] + 0.114 * sub[:, 2]).unsqueeze(1).expand(-1, 3, -1, -1)
            wr_l = (0.299 * sub[:, 3] + 0.587 * sub[:, 4] + 0.114 * sub[:, 5]).unsqueeze(1).expand(-1, 3, -1, -1)
            flat[m_gray] = torch.cat([av_l, wr_l], dim=1)
        gain = (0.92 + 0.16 * torch.rand(B, 1, 1, 1, device=self.device)).repeat_interleave(S, dim=0)
        bias = (-0.025 + 0.050 * torch.rand(B, 1, 1, 1, device=self.device)).repeat_interleave(S, dim=0)
        flat = (flat * gain + bias).clamp(0.0, 1.0)
        imgs = flat.reshape(B, S, 6, CAM_SIZE, CAM_SIZE)
        return imgs, torch.stack(st_list, dim=0), torch.stack(ac_list, dim=0)


# ---------------------------------------------------------------------------
# Shared Building Blocks & 6 External Literature Architectures
# ---------------------------------------------------------------------------
class SpatialSoftmax2D(nn.Module):
    def __init__(self, h=21, w=21, temp=0.5):
        super().__init__()
        ys = torch.linspace(-1.0, 1.0, h)
        xs = torch.linspace(-1.0, 1.0, w)
        yy, xx = torch.meshgrid(ys, xs, indexing="ij")
        self.register_buffer("xx", xx.reshape(-1))
        self.register_buffer("yy", yy.reshape(-1))
        self.temp = temp

    def forward(self, feat):
        B, C, H, W = feat.shape
        prob = F.softmax(feat.reshape(B, C, -1) / self.temp, dim=-1)
        ex = (prob * self.xx).sum(dim=-1)
        ey = (prob * self.yy).sum(dim=-1)
        return torch.cat([ex, ey], dim=-1)  # (B, 2*C)


def _replace_bn_with_gn(module):
    for name, child in module.named_children():
        if isinstance(child, nn.BatchNorm2d):
            c = child.num_features
            g = 8 if c % 8 == 0 else (4 if c % 4 == 0 else 1)
            setattr(module, name, nn.GroupNorm(g, c))
        else:
            _replace_bn_with_gn(child)


# 1) BC-SpatialMLP (Levine et al. 2016 / Robomimic BC baseline)
class BCSpatialMLP(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, img_channels=6):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(img_channels, 32, 5, stride=2, padding=2), nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 3, stride=1, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, stride=1, padding=1), nn.ReLU(inplace=True),
        )
        self.ssm = SpatialSoftmax2D(21, 21, temp=0.5)
        self.mlp = nn.Sequential(
            nn.Linear(256 + state_dim, 256), nn.ReLU(inplace=True),
            nn.Linear(256, 256), nn.ReLU(inplace=True),
            nn.Linear(256, act_dim),
        )

    def encode_visual(self, img):
        return self.ssm(self.conv(img))

    def forward(self, img, state):
        vis = self.encode_visual(img)
        return self.mlp(torch.cat([vis, state], dim=-1))


# 2) BC-LSTM-GMM (Mandlekar et al. CoRL 2021 - Robomimic flagship)
class BCLSTMGMM(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, img_channels=6, hidden=256, n_modes=5):
        super().__init__()
        self.n_modes = n_modes
        self.act_dim = act_dim
        self.conv = nn.Sequential(
            nn.Conv2d(img_channels, 32, 5, stride=2, padding=2), nn.ReLU(inplace=True),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(64, 128, 3, stride=1, padding=1), nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, stride=1, padding=1), nn.ReLU(inplace=True),
        )
        self.ssm = SpatialSoftmax2D(21, 21, temp=0.5)
        self.lstm = nn.LSTM(256 + state_dim, hidden, num_layers=2, batch_first=True)
        self.head_logits = nn.Linear(hidden, n_modes)
        self.head_means = nn.Linear(hidden, n_modes * act_dim)
        self.head_log_stds = nn.Linear(hidden, n_modes * act_dim)

    def encode_visual(self, img):
        return self.ssm(self.conv(img))

    def forward(self, img_seq, st_seq, hx=None):
        """img_seq: (B, T, 6, 84, 84); st_seq: (B, T, S)."""
        B, T = img_seq.shape[:2]
        vis = self.encode_visual(img_seq.reshape(B * T, *img_seq.shape[2:])).reshape(B, T, 256)
        x = torch.cat([vis, st_seq], dim=-1)
        out, hx_next = self.lstm(x, hx)
        logits = self.head_logits(out)
        means = self.head_means(out).reshape(B, T, self.n_modes, self.act_dim)
        stds = F.softplus(self.head_log_stds(out).reshape(B, T, self.n_modes, self.act_dim)) + 0.05
        log_stds = torch.log(stds)
        return logits, means, log_stds, hx_next

    def nll_loss(self, logits, means, log_stds, target):
        # target: (B, T, A)
        t = target.unsqueeze(2)  # (B, T, 1, A)
        inv_var = torch.exp(-2.0 * log_stds)
        log_gauss = -0.5 * (((t - means) ** 2) * inv_var + 2.0 * log_stds + math.log(2.0 * math.pi)).sum(dim=-1)
        log_mix = F.log_softmax(logits, dim=-1) + log_gauss
        return -torch.logsumexp(log_mix, dim=-1).mean()


# 3) ResNet18-ACT (Zhao et al. RSS 2023 official ACT backbone with GroupNorm fix)
class ResNet18ACT(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                 hidden=256, nheads=8, enc_layers=4, dec_layers=4, dim_ff=512, latent_dim=32):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.latent_dim = latent_dim

        rn = tv_models.resnet18(weights=None)
        _replace_bn_with_gn(rn)
        self.stem = nn.Sequential(rn.conv1, rn.bn1, rn.relu, rn.maxpool, rn.layer1, rn.layer2, rn.layer3, rn.layer4)
        self.img_proj = nn.Conv2d(512, hidden, kernel_size=1)
        # 84x84 -> 3x3 per camera => 18 spatial tokens
        self.img_pos = nn.Parameter(torch.zeros(1, 18, hidden))
        self.cam_emb = nn.Parameter(torch.zeros(1, 2, 1, hidden))

        self.state_proj = nn.Linear(state_dim, hidden)
        self.action_proj = nn.Linear(act_dim, hidden)
        self.latent_proj = nn.Linear(latent_dim, hidden)
        self.cls_emb = nn.Parameter(torch.zeros(1, 1, hidden))
        self.enc_pos = nn.Parameter(torch.zeros(1, 2, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.cvae_pos = nn.Parameter(torch.zeros(1, chunk_len + 2, hidden))

        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            enc_layers,
        )
        self.cvae_encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            2,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            dec_layers,
        )
        self.action_head = nn.Linear(hidden, act_dim)
        self.mu_head = nn.Linear(hidden, latent_dim)
        self.logvar_head = nn.Linear(hidden, latent_dim)
        for p in (self.img_pos, self.cam_emb, self.cls_emb, self.enc_pos, self.query_emb, self.cvae_pos):
            nn.init.trunc_normal_(p, std=0.02)

    def encode_visual(self, img6):
        B = img6.shape[0]
        cams = torch.cat([img6[:, :3], img6[:, 3:]], dim=0)  # (2B, 3, 84, 84)
        f = self.img_proj(self.stem(cams))  # (2B, H, 3, 3)
        f = f.flatten(2).transpose(1, 2).reshape(2, B, 9, self.hidden)
        f = (f + self.cam_emb.reshape(2, 1, 1, self.hidden)).transpose(0, 1).reshape(B, 18, self.hidden)
        return f

    def encode_cvae(self, state, actions):
        B = state.shape[0]
        x = torch.cat([self.cls_emb.expand(B, -1, -1), self.state_proj(state).unsqueeze(1), self.action_proj(actions)], dim=1)
        x = x + self.cvae_pos[:, :x.shape[1]]
        h = self.cvae_encoder(x)
        return self.mu_head(h[:, 0]), self.logvar_head(h[:, 0]).clamp(-8.0, 8.0)

    def forward(self, img6, state, actions=None, kl_weight=1.0, training=True):
        B = img6.shape[0]
        if training:
            mu, logvar = self.encode_cvae(state, actions)
            z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
            kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
            aux = {"kl": float(kl.detach().cpu()), "kl_loss": kl_weight * kl}
        else:
            z = torch.zeros(B, self.latent_dim, device=img6.device, dtype=img6.dtype)
            aux = {}
        img_tok = self.encode_visual(img6) + self.img_pos
        z_tok = self.latent_proj(z).unsqueeze(1) + self.enc_pos[:, :1]
        s_tok = self.state_proj(state).unsqueeze(1) + self.enc_pos[:, 1:2]
        mem = self.encoder(torch.cat([z_tok, s_tok, img_tok], dim=1))
        out = self.decoder(self.query_emb.expand(B, -1, -1), mem)
        return self.action_head(out), aux


# 4) ViT-ACT (Dosovitskiy et al. ICLR 2021 - Vision Transformer patch encoder + ACT)
class ViTACT(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, chunk_len=CHUNK_LEN,
                 vit_dim=192, hidden=256, nheads=8, dec_layers=4, dim_ff=512, latent_dim=32):
        super().__init__()
        self.hidden = hidden
        self.chunk_len = chunk_len
        self.latent_dim = latent_dim
        # 84x84 with 12x12 patch => 7x7 = 49 tokens per camera => 98 total
        self.patch_embed = nn.Conv2d(3, vit_dim, kernel_size=12, stride=12)
        self.vit_pos = nn.Parameter(torch.zeros(1, 98, vit_dim))
        self.cam_emb = nn.Parameter(torch.zeros(1, 2, 1, vit_dim))
        self.vit_enc = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(vit_dim, 6, 384, 0.1, activation="gelu", batch_first=True, norm_first=True),
            4,
        )
        self.vit_norm = nn.LayerNorm(vit_dim)
        self.img_proj = nn.Linear(vit_dim, hidden)

        self.state_proj = nn.Linear(state_dim, hidden)
        self.action_proj = nn.Linear(act_dim, hidden)
        self.latent_proj = nn.Linear(latent_dim, hidden)
        self.cls_emb = nn.Parameter(torch.zeros(1, 1, hidden))
        self.enc_pos = nn.Parameter(torch.zeros(1, 2, hidden))
        self.query_emb = nn.Parameter(torch.zeros(1, chunk_len, hidden))
        self.cvae_pos = nn.Parameter(torch.zeros(1, chunk_len + 2, hidden))
        self.encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            3,
        )
        self.cvae_encoder = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            2,
        )
        self.decoder = nn.TransformerDecoder(
            nn.TransformerDecoderLayer(hidden, nheads, dim_ff, 0.1, activation="relu", batch_first=True, norm_first=True),
            dec_layers,
        )
        self.action_head = nn.Linear(hidden, act_dim)
        self.mu_head = nn.Linear(hidden, latent_dim)
        self.logvar_head = nn.Linear(hidden, latent_dim)
        for p in (self.vit_pos, self.cam_emb, self.cls_emb, self.enc_pos, self.query_emb, self.cvae_pos):
            nn.init.trunc_normal_(p, std=0.02)

    def encode_visual(self, img6):
        B = img6.shape[0]
        cams = torch.cat([img6[:, :3], img6[:, 3:]], dim=0)
        p = self.patch_embed(cams).flatten(2).transpose(1, 2).reshape(2, B, 49, -1)
        p = (p + self.cam_emb.reshape(2, 1, 1, -1)).transpose(0, 1).reshape(B, 98, -1)
        v = self.vit_norm(self.vit_enc(p + self.vit_pos))
        return v

    def encode_cvae(self, state, actions):
        B = state.shape[0]
        x = torch.cat([self.cls_emb.expand(B, -1, -1), self.state_proj(state).unsqueeze(1), self.action_proj(actions)], dim=1)
        x = x + self.cvae_pos[:, :x.shape[1]]
        h = self.cvae_encoder(x)
        return self.mu_head(h[:, 0]), self.logvar_head(h[:, 0]).clamp(-8.0, 8.0)

    def forward(self, img6, state, actions=None, kl_weight=1.0, training=True):
        B = img6.shape[0]
        if training:
            mu, logvar = self.encode_cvae(state, actions)
            z = mu + torch.randn_like(mu) * torch.exp(0.5 * logvar)
            kl = -0.5 * torch.mean(1 + logvar - mu.pow(2) - logvar.exp())
            aux = {"kl": float(kl.detach().cpu()), "kl_loss": kl_weight * kl}
        else:
            z = torch.zeros(B, self.latent_dim, device=img6.device, dtype=img6.dtype)
            aux = {}
        img_tok = self.img_proj(self.encode_visual(img6))
        z_tok = self.latent_proj(z).unsqueeze(1) + self.enc_pos[:, :1]
        s_tok = self.state_proj(state).unsqueeze(1) + self.enc_pos[:, 1:2]
        mem = self.encoder(torch.cat([z_tok, s_tok, img_tok], dim=1))
        out = self.decoder(self.query_emb.expand(B, -1, -1), mem)
        return self.action_head(out), aux


# 5 & 6) Shared Conditional 1D U-Net + CoordConv+SpatialSoftmax Visual Encoder (Diffusion & Flow Matching)
class SinusoidalTimeEmb(nn.Module):
    def __init__(self, dim=128):
        super().__init__()
        self.dim = dim

    def forward(self, t):
        half = self.dim // 2
        freqs = torch.exp(-math.log(10000.0) * torch.arange(half, device=t.device, dtype=t.dtype) / max(half - 1, 1))
        args = t[:, None] * freqs[None, :]
        return torch.cat([torch.sin(args), torch.cos(args)], dim=-1)


class CondResBlock1D(nn.Module):
    def __init__(self, in_c, out_c, cond_dim, k=5):
        super().__init__()
        p = k // 2
        self.conv1 = nn.Conv1d(in_c, out_c, k, padding=p)
        self.gn1 = nn.GroupNorm(min(8, out_c), out_c)
        self.conv2 = nn.Conv1d(out_c, out_c, k, padding=p)
        self.gn2 = nn.GroupNorm(min(8, out_c), out_c)
        self.film = nn.Sequential(nn.Mish(), nn.Linear(cond_dim, out_c * 2))
        self.act = nn.Mish()
        self.skip = nn.Conv1d(in_c, out_c, 1) if in_c != out_c else nn.Identity()

    def forward(self, x, cond):
        h = self.act(self.gn1(self.conv1(x)))
        scale, shift = self.film(cond).chunk(2, dim=-1)
        h = h * (1.0 + scale[:, :, None]) + shift[:, :, None]
        h = self.act(self.gn2(self.conv2(h)))
        return h + self.skip(x)


class ConditionalUNet1D(nn.Module):
    def __init__(self, act_dim=ACT_DIM, obs_dim=256, t_dim=128):
        super().__init__()
        self.t_emb = nn.Sequential(SinusoidalTimeEmb(t_dim), nn.Linear(t_dim, t_dim), nn.Mish(), nn.Linear(t_dim, t_dim))
        c_dim = t_dim + obs_dim
        self.d0 = CondResBlock1D(act_dim, 128, c_dim)
        self.down1 = nn.Conv1d(128, 128, 3, stride=2, padding=1)  # 32 -> 16
        self.d1 = CondResBlock1D(128, 256, c_dim)
        self.down2 = nn.Conv1d(256, 256, 3, stride=2, padding=1)  # 16 -> 8
        self.d2 = CondResBlock1D(256, 512, c_dim)
        self.mid1 = CondResBlock1D(512, 512, c_dim)
        self.mid2 = CondResBlock1D(512, 512, c_dim)
        self.u1 = CondResBlock1D(512 + 256, 256, c_dim)
        self.u0 = CondResBlock1D(256 + 128, 128, c_dim)
        self.out = nn.Sequential(CondResBlock1D(128, 128, c_dim), nn.Conv1d(128, act_dim, 1))

    def forward(self, noisy_act, t_scalar, obs_cond):
        """noisy_act: (B, K, A), t_scalar: (B,) float, obs_cond: (B, obs_dim)."""
        cond = torch.cat([self.t_emb(t_scalar), obs_cond], dim=-1)
        x = noisy_act.transpose(1, 2)  # (B, A, K)
        h0 = self.d0(x, cond)
        h1 = self.d1(self.down1(h0), cond)
        h = self.d2(self.down2(h1), cond)
        h = self.mid2(self.mid1(h, cond), cond)
        h = F.interpolate(h, size=h1.shape[-1], mode="nearest")
        h = self.u1(torch.cat([h, h1], dim=1), cond)
        h = F.interpolate(h, size=h0.shape[-1], mode="nearest")
        h = self.u0(torch.cat([h, h0], dim=1), cond)
        # Apply final block and 1x1 conv
        h = self.out[0](h, cond)
        return self.out[1](h).transpose(1, 2)


class CoordVisualObsEncoder(nn.Module):
    def __init__(self, img_channels=8, state_dim=STATE_DIM, out_dim=256):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(img_channels, 32, 5, stride=2, padding=2), nn.GroupNorm(8, 32), nn.Mish(),
            nn.Conv2d(32, 64, 3, stride=2, padding=1), nn.GroupNorm(8, 64), nn.Mish(),
            nn.Conv2d(64, 128, 3, stride=1, padding=1), nn.GroupNorm(8, 128), nn.Mish(),
            nn.Conv2d(128, 128, 3, stride=1, padding=1), nn.GroupNorm(8, 128), nn.Mish(),
        )
        self.ssm = SpatialSoftmax2D(21, 21, temp=0.5)
        self.fuse = nn.Sequential(nn.Linear(256 + state_dim, out_dim), nn.Mish(), nn.Linear(out_dim, out_dim))

    def encode_visual(self, img8):
        return self.ssm(self.conv(img8))

    def forward(self, img8, state):
        return self.fuse(torch.cat([self.encode_visual(img8), state], dim=-1))


def _cosine_beta_schedule(T=100, s=0.008):
    steps = T + 1
    x = torch.linspace(0, T, steps)
    ac = torch.cos(((x / T) + s) / (1.0 + s) * math.pi * 0.5) ** 2
    ac = ac / ac[0]
    betas = 1.0 - (ac[1:] / ac[:-1])
    return betas.clamp(1e-4, 0.999)


class DiffusionUNetPolicy(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, T=100):
        super().__init__()
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.T = T
        self.obs_enc = CoordVisualObsEncoder(8, state_dim, 256)
        self.unet = ConditionalUNet1D(act_dim, 256, 128)
        betas = _cosine_beta_schedule(T)
        alphas = 1.0 - betas
        abar = torch.cumprod(alphas, dim=0)
        self.register_buffer("betas", betas)
        self.register_buffer("alphas", alphas)
        self.register_buffer("abar", abar)
        self.register_buffer("sqrt_abar", torch.sqrt(abar))
        self.register_buffer("sqrt_1m_abar", torch.sqrt(1.0 - abar))

    def encode_visual(self, img8):
        return self.obs_enc.encode_visual(img8)

    def loss(self, img8, state, act_sym, mask):
        B = img8.shape[0]
        t_idx = torch.randint(0, self.T, (B,), device=img8.device)
        noise = torch.randn_like(act_sym)
        sa = self.sqrt_abar[t_idx][:, None, None]
        s1 = self.sqrt_1m_abar[t_idx][:, None, None]
        noisy = sa * act_sym + s1 * noise
        cond = self.obs_enc(img8, state)
        pred_eps = self.unet(noisy, t_idx.float() / self.T, cond)
        per = ((pred_eps - noise) ** 2).mean(dim=-1)
        return (per * mask).sum() / mask.sum()

    @torch.no_grad()
    def sample(self, img8, state, ddim_steps=10, gen=None):
        B = img8.shape[0]
        cond = self.obs_enc(img8, state)
        x = torch.randn((B, self.chunk_len, self.act_dim), device=img8.device, generator=gen)
        ts = np.linspace(self.T - 1, 0, ddim_steps, dtype=int).tolist()
        for idx_i, t_val in enumerate(ts):
            t_f = torch.full((B,), float(t_val) / self.T, device=img8.device)
            eps = self.unet(x, t_f, cond)
            ab_t = self.abar[t_val]
            x0_pred = ((x - torch.sqrt(1.0 - ab_t) * eps) / torch.sqrt(ab_t)).clamp(-1.3, 1.3)
            if idx_i == len(ts) - 1:
                x = x0_pred.clamp(-1.0, 1.0)
            else:
                ab_prev = self.abar[ts[idx_i + 1]]
                x = torch.sqrt(ab_prev) * x0_pred + torch.sqrt(1.0 - ab_prev) * eps
        return x


class FlowMatchingPolicy(nn.Module):
    def __init__(self, state_dim=STATE_DIM, act_dim=ACT_DIM, chunk_len=CHUNK_LEN):
        super().__init__()
        self.chunk_len = chunk_len
        self.act_dim = act_dim
        self.obs_enc = CoordVisualObsEncoder(8, state_dim, 256)
        self.unet = ConditionalUNet1D(act_dim, 256, 128)

    def encode_visual(self, img8):
        return self.obs_enc.encode_visual(img8)

    def loss(self, img8, state, act_sym, mask):
        B = img8.shape[0]
        t = torch.rand(B, device=img8.device)
        x0 = torch.randn_like(act_sym)
        xt = (1.0 - t[:, None, None]) * x0 + t[:, None, None] * act_sym
        target_v = act_sym - x0
        cond = self.obs_enc(img8, state)
        pred_v = self.unet(xt, t, cond)
        per = ((pred_v - target_v) ** 2).mean(dim=-1)
        return (per * mask).sum() / mask.sum()

    @torch.no_grad()
    def sample(self, img8, state, ode_steps=6, gen=None):
        B = img8.shape[0]
        cond = self.obs_enc(img8, state)
        x = torch.randn((B, self.chunk_len, self.act_dim), device=img8.device, generator=gen)
        dt = 1.0 / ode_steps
        for k in range(ode_steps):
            t_cur = torch.full((B,), k * dt, device=img8.device)
            v1 = self.unet(x, t_cur, cond)
            x_mid = x + 0.5 * dt * v1
            t_mid = torch.full((B,), (k + 0.5) * dt, device=img8.device)
            v2 = self.unet(x_mid, t_mid, cond)
            x = x + dt * v2
        return x.clamp(-1.0, 1.0)


def build_model(arch_name):
    if arch_name == "bc_spatial_mlp":
        return BCSpatialMLP(), False, "std"
    if arch_name == "bc_lstm_gmm":
        return BCLSTMGMM(), False, "std"
    if arch_name == "resnet18_act":
        return ResNet18ACT(), False, "std"
    if arch_name == "vit_act":
        return ViTACT(), False, "std"
    if arch_name == "diffusion_unet":
        return DiffusionUNetPolicy(), True, "sym"
    if arch_name == "flow_matching":
        return FlowMatchingPolicy(), True, "sym"
    if arch_name == "coordconv_act_v3":
        return ACT(STATE_DIM, ACT_DIM, chunk_len=CHUNK_LEN, img_channels=8), True, "std"
    raise ValueError(f"Unknown arch: {arch_name}")


# ---------------------------------------------------------------------------
# Training Loop
# ---------------------------------------------------------------------------
def update_ema(ema_model, model, decay=0.996):
    with torch.no_grad():
        for ep, p in zip(ema_model.parameters(), model.parameters()):
            ep.data.mul_(decay).add_(p.data, alpha=1.0 - decay)
        for eb, b in zip(ema_model.buffers(), model.buffers()):
            eb.data.copy_(b.data)


def train_arch(arch_name, dataset, norm, steps=12000, mseed=1111, device_str="cuda:0"):
    ckpt_path = os.path.join(OUT_DIR, f"lift_arch_{arch_name}_s{mseed}_step{steps}.pt")
    if os.path.exists(ckpt_path):
        ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
        print(f"[{arch_name}] loaded existing {ckpt_path}", flush=True)
        return ckpt_path, ck.get("train_log", [])

    dev = torch.device(device_str if torch.cuda.is_available() else "cpu")
    torch.manual_seed(mseed)
    np.random.seed(mseed)
    if dev.type == "cuda":
        torch.cuda.manual_seed_all(mseed)

    model, use_coord, act_mode = build_model(arch_name)
    model = model.to(dev)
    ema_model = copy.deepcopy(model).eval()

    batch = 32 if arch_name in ("resnet18_act", "bc_lstm_gmm") else 64
    lr = 3e-4 if arch_name in ("bc_spatial_mlp", "bc_lstm_gmm", "diffusion_unet", "flow_matching") else 2.5e-4
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    t0 = time.time()
    logs = []
    model.train()
    for step in range(1, steps + 1):
        if arch_name == "bc_spatial_mlp":
            img, st, act, _ = dataset.sample_chunk_batch(batch, 1, use_coord=False, act_mode="std")
            pred = model(img, st)
            loss = F.l1_loss(pred, act[:, 0])
        elif arch_name == "bc_lstm_gmm":
            img_s, st_s, act_s = dataset.sample_seq_batch(batch, seq_len=10)
            logits, means, log_stds, _ = model(img_s, st_s)
            loss = model.nll_loss(logits, means, log_stds, act_s)
        elif arch_name in ("resnet18_act", "vit_act"):
            img, st, act, mask = dataset.sample_chunk_batch(batch, CHUNK_LEN, use_coord=False, act_mode="std")
            pred, aux = model(img, st, actions=act, kl_weight=1.0, training=True)
            per = F.l1_loss(pred, act, reduction="none").mean(dim=-1)
            loss = (per * mask).sum() / mask.sum() + aux["kl_loss"]
        elif arch_name in ("diffusion_unet", "flow_matching"):
            img, st, act, mask = dataset.sample_chunk_batch(batch, CHUNK_LEN, use_coord=True, act_mode="sym")
            loss = model.loss(img, st, act, mask)
        else:
            raise ValueError(arch_name)

        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()

        if step == 400:
            ema_model.load_state_dict(model.state_dict())
        elif step > 400:
            update_ema(ema_model, model, decay=0.996)

        if step % 2000 == 0 or step == 1 or step == steps:
            rec = {"step": step, "loss": round(float(loss.detach()), 5), "t_sec": round(time.time() - t0, 1)}
            logs.append(rec)
            print(f"[{arch_name}] step {step:5d}/{steps} loss={rec['loss']:.4f} t={rec['t_sec']:.0f}s", flush=True)

    n_params = sum(p.numel() for p in ema_model.parameters())
    torch.save({
        "model": {k: v.cpu() for k, v in ema_model.state_dict().items()},
        "norm": {k: v.tolist() for k, v in norm.items()},
        "config": {
            "arch": arch_name, "state_dim": STATE_DIM, "act_dim": ACT_DIM,
            "chunk_len": CHUNK_LEN if arch_name not in ("bc_spatial_mlp", "bc_lstm_gmm") else 1,
            "use_coord": use_coord, "act_mode": act_mode, "n_params": n_params,
            "steps": steps, "seed": mseed,
        },
        "train_log": logs,
    }, ckpt_path)
    return ckpt_path, logs


# ---------------------------------------------------------------------------
# Closed-Loop MuJoCo Evaluation with Failure Taxonomy & Action Jerk
# ---------------------------------------------------------------------------
_EW = {}


def _set_cube_color(env, rgba):
    if rgba is None:
        return
    for name in ("cube_g0", "cube_g0_vis"):
        gid = env.sim.model.geom_name2id(name)
        env.sim.model.geom_matid[gid] = -1
        env.sim.model.geom_rgba[gid] = rgba
    env.sim.forward()


def _eval_init(arch_name, ckpt_path, color_name, egl_gpu):
    for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[_k] = "1"
    torch.set_num_threads(1)
    import robosuite as suite
    dev = torch.device("cpu")
    ck = torch.load(ckpt_path, map_location=dev, weights_only=False)
    model, use_coord, act_mode = build_model(arch_name)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    env = suite.make(
        env_name="Lift", robots=[ROBOT],
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=CAM_SIZE, camera_widths=CAM_SIZE, render_gpu_device_id=int(egl_gpu),
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )
    _EW.update(
        arch=arch_name, model=model, use_coord=use_coord, act_mode=act_mode,
        norm=norm, device=dev, env=env, rgba=COLOR_MAP[color_name],
    )


def _eval_rollout(seed):
    arch = _EW["arch"]
    m, use_coord, act_mode = _EW["model"], _EW["use_coord"], _EW["act_mode"]
    norm, dev, env, rgba = _EW["norm"], _EW["device"], _EW["env"], _EW["rgba"]

    set_seed(env, seed)
    obs = env.reset()
    if rgba is not None:
        _set_cube_color(env, rgba)
        obs = env._get_observations(force_update=True)

    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    min_dist = 9.9
    hold = 0
    max_hold = 0
    max_lift = 0.0
    success = False
    steps = 0

    te_buf = deque(maxlen=12)
    lstm_hx = None
    exec_chunk = None
    exec_ptr = 0
    gen = torch.Generator(device=dev)
    gen.manual_seed(int(seed) + 777)
    actions_hist = []

    for t in range(MAX_STEPS):
        av = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        im = np.concatenate([av, wr, _COORD2_NP], axis=0) if use_coord else np.concatenate([av, wr], axis=0)
        st = (get_state(obs) - norm["state_mean"]) / norm["state_std"]

        with torch.no_grad():
            im_t = torch.from_numpy(np.ascontiguousarray(im)).float().unsqueeze(0).to(dev)
            st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)

            if arch == "bc_spatial_mlp":
                pred = m(im_t, st_t)[0].numpy()
                a = pred * norm["act_std"] + norm["act_mean"]
            elif arch == "bc_lstm_gmm":
                if t % 10 == 0:
                    lstm_hx = None
                logits, means, _, lstm_hx = m(im_t.unsqueeze(1), st_t.unsqueeze(1), lstm_hx)
                # Mode selection (low-noise eval per Robomimic)
                best_mode = int(torch.argmax(logits[0, 0]).item())
                pred = means[0, 0, best_mode].numpy()
                a = pred * norm["act_std"] + norm["act_mean"]
            elif arch in ("resnet18_act", "vit_act", "coordconv_act_v3"):
                pred, _ = m(im_t, st_t, training=False)
                ch_denorm = pred[0].numpy() * norm["act_std"] + norm["act_mean"]
                te_buf.append((t, ch_denorm))
                acts_k, ws_k = [], []
                for st_t0, ch in te_buf:
                    idx = t - st_t0
                    if 0 <= idx < CHUNK_LEN:
                        acts_k.append(ch[idx])
                        ws_k.append(math.exp(-0.025 * idx))
                ws_arr = np.asarray(ws_k, dtype=np.float32)
                ws_arr /= ws_arr.sum()
                a = (np.stack(acts_k, axis=0) * ws_arr[:, None]).sum(axis=0)
            elif arch in ("diffusion_unet", "flow_matching"):
                if exec_chunk is None or exec_ptr >= 4:
                    ch_sym = m.sample(im_t, st_t, gen=gen)[0].numpy()
                    exec_chunk = ch_sym * norm["act_scale"] + norm["act_center"]
                    exec_ptr = 0
                a = exec_chunk[exec_ptr]
                exec_ptr += 1
            else:
                raise ValueError(arch)

        a = np.clip(np.asarray(a, dtype=np.float32).copy(), -1.0, 1.0)
        actions_hist.append(a)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        lift = float(np.asarray(obs["cube_pos"])[2]) - cube0_z
        max_lift = max(max_lift, lift)
        gd = float(np.linalg.norm(np.asarray(obs["robot0_eef_pos"]) - np.asarray(obs["cube_pos"])))
        min_dist = min(min_dist, gd)
        hold = hold + 1 if (lift >= LIFT_MARGIN and gd <= GRASP_DIST_MAX) else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break

    if len(actions_hist) >= 3:
        ah = np.stack(actions_hist, axis=0)
        jerk = float(np.linalg.norm(ah[2:] - 2.0 * ah[1:-1] + ah[:-2], axis=-1).mean())
    else:
        jerk = 0.0

    if success:
        fmode = "ok"
    elif min_dist > 0.04:
        fmode = "F1_reach_miss"
    elif max_lift < 0.02:
        fmode = "F2_grasp_slip"
    else:
        fmode = "F3_lift_short"

    return {
        "seed": seed, "success": success, "steps": steps,
        "min_dist": round(float(min_dist), 4),
        "max_lift": round(float(max_lift), 4),
        "max_hold": max_hold,
        "action_jerk": round(jerk, 4),
        "failure_mode": fmode,
    }


def eval_arch(arch_name, ckpt_path, egl_gpu=0, workers=2):
    per_color = {}
    t_total = time.time()
    for color in ("red", "blue", "green", "yellow"):
        t0 = time.time()
        with Pool(workers, initializer=_eval_init, initargs=(arch_name, ckpt_path, color, egl_gpu)) as pool:
            rows = pool.map(_eval_rollout, SEEDS_50)
        n50 = sum(1 for r in rows if r["success"])
        n30 = sum(1 for r in rows[:30] if r["success"])
        s_steps = [r["steps"] for r in rows if r["success"]]
        jerks = [r["action_jerk"] for r in rows]
        tax = {k: sum(1 for r in rows if r["failure_mode"] == k)
               for k in ("ok", "F1_reach_miss", "F2_grasp_slip", "F3_lift_short")}
        per_color[color] = {
            "n_ok_50": n50, "n_total_50": 50, "rate_50": round(n50 / 50.0, 4),
            "n_ok_30": n30, "n_total_30": 30, "rate_30": round(n30 / 30.0, 4),
            "mean_steps_succ": round(float(np.mean(s_steps)), 2) if s_steps else None,
            "mean_jerk": round(float(np.mean(jerks)), 4),
            "failure_taxonomy": tax,
            "elapsed_sec": round(time.time() - t0, 2),
        }
        print(f"  [{arch_name} | {color:6s}] 50s={n50}/50 ({100*n50/50:.1f}%) 30s={n30}/30 jerk={per_color[color]['mean_jerk']:.4f} tax={tax}", flush=True)

    ood_rates_50 = [per_color[c]["rate_50"] for c in ("blue", "green", "yellow")]
    all_rates_50 = [per_color[c]["rate_50"] for c in ("red", "blue", "green", "yellow")]
    tot_tax = {k: sum(per_color[c]["failure_taxonomy"][k] for c in per_color)
               for k in ("ok", "F1_reach_miss", "F2_grasp_slip", "F3_lift_short")}
    summary = {
        "arch": arch_name,
        "ckpt": ckpt_path,
        "red_50": per_color["red"]["rate_50"],
        "ood_mean_50": round(float(np.mean(ood_rates_50)), 4),
        "all_4color_mean_50": round(float(np.mean(all_rates_50)), 4),
        "total_ok_200": sum(per_color[c]["n_ok_50"] for c in per_color),
        "mean_jerk": round(float(np.mean([per_color[c]["mean_jerk"] for c in per_color])), 4),
        "failure_taxonomy_200": tot_tax,
        "elapsed_total_sec": round(time.time() - t_total, 2),
        "per_color": per_color,
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="bc_spatial_mlp,bc_lstm_gmm,vit_act")
    ap.add_argument("--steps", type=int, default=12000)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--egl-gpu", type=int, default=0)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    torch.set_num_threads(args.threads)

    if args.merge:
        order = ["bc_spatial_mlp", "bc_lstm_gmm", "vit_act", "resnet18_act", "diffusion_unet", "flow_matching", "coordconv_act_v3"]
        merged = {}
        for name in order:
            p = os.path.join(OUT_DIR, f"arch_{name}.json")
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    merged[name] = json.load(f)
        out_all = os.path.join(OUT_DIR, "ext_lift_arch_benchmark_7models.json")
        with open(out_all, "w", encoding="utf-8") as f:
            json.dump({"seeds_50": "9600-9649", "seeds_30": "9600-9629", "models": merged}, f, indent=2)
        print(f"Merged {len(merged)} architectures -> {out_all}")
        return

    dev = torch.device(args.device if torch.cuda.is_available() else "cpu")
    eps = load_demos_pure(DEMO_PATH, n_demos=50)
    norm = compute_norm(eps)
    dataset = GPUReplayDataset(eps, norm, dev)

    for name in [m.strip() for m in args.models.split(",") if m.strip()]:
        if name == "coordconv_act_v3":
            ck = R80_CKPT
        else:
            ck, _ = train_arch(name, dataset, norm, steps=args.steps, mseed=1111, device_str=args.device)
        res = eval_arch(name, ck, egl_gpu=args.egl_gpu, workers=args.workers)
        out_p = os.path.join(OUT_DIR, f"arch_{name}.json")
        with open(out_p, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
        print(f"[SAVED] {out_p} | all_4color={100*res['all_4color_mean_50']:.1f}% ({res['total_ok_200']}/200)", flush=True)


if __name__ == "__main__":
    main()
