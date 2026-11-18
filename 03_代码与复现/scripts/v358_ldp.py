#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v358_ldp.py - conditional DDPM action-chunk policy.

SINGLE source of truth for BOTH training (741) and inference (520 runner),
so the archived model definition is byte-identical to the executed one.

Deployability: propose() reads ONLY a 96x96 RGB frame and agent_pos.
It never reads privileged block state, coverage, reward, success, a teacher,
or any second simulator.
"""
import math

import numpy as np
import torch
import torch.nn as nn

T = 1000
CHUNK = 32
ADIM = 2
XDIM = CHUNK * ADIM          # 64
IMG_DIM = 128
T_DIM = 32
COND_DIM = IMG_DIM + 2 + T_DIM   # 162
IN_DIM = XDIM + COND_DIM         # 226


def schedule():
    beta = torch.linspace(1e-4, 0.02, T, dtype=torch.float64)
    alpha = 1.0 - beta
    ab = torch.cumprod(alpha, dim=0)
    return ab.float()


AB = schedule()


def t_embed(t, d=T_DIM):
    half = d // 2
    freq = torch.exp(-math.log(10000.0)
                     * torch.arange(half, dtype=torch.float32,
                                    device=t.device) / half)
    ang = t.float().view(-1, 1) * freq.view(1, -1)
    return torch.cat([ang.sin(), ang.cos()], dim=-1)


class ImgEnc(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(3, 32, 5, stride=2, padding=2), nn.ReLU(),
            nn.Conv2d(32, 64, 5, stride=2, padding=2), nn.ReLU(),
            nn.Conv2d(64, 64, 3, stride=2, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool2d((4, 4)))
        self.fc = nn.Linear(64 * 4 * 4, IMG_DIM)

    def forward(self, im):
        # im: (B,3,96,96) float in [0,1]
        h = self.conv(im).flatten(1)
        return torch.relu(self.fc(h))


class NoiseNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.mlp = nn.Sequential(
            nn.Linear(IN_DIM, 256), nn.ReLU(),
            nn.Linear(256, 256), nn.ReLU(),
            nn.Linear(256, XDIM))

    def forward(self, x, img_emb, pos, t):
        b = x.shape[0]
        te = t_embed(t, T_DIM).to(x.device)
        if img_emb.shape[0] == 1 and b > 1:
            img_emb = img_emb.expand(b, -1)
        if pos.shape[0] == 1 and b > 1:
            pos = pos.expand(b, -1)
        cond = torch.cat([img_emb, pos, te], dim=-1)
        return self.mlp(torch.cat([x, cond], dim=-1))


class LDP(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = ImgEnc()
        self.net = NoiseNet()

    def loss_on(self, x0, im, pos, generator=None):
        b = x0.shape[0]
        t = torch.randint(0, T, (b,), device=x0.device)
        eps = torch.randn(x0.shape, device=x0.device)
        ab_t = AB[t.cpu()].view(b, 1).to(x0.device)
        xt = torch.sqrt(ab_t) * x0 + torch.sqrt(1.0 - ab_t) * eps
        pred = self.net(xt, self.enc(im), pos, t)
        return torch.mean((pred - eps) ** 2)

    @torch.no_grad()
    def sample(self, im, pos, z, steps=20):
        """DDIM eta=0. im:(1,3,96,96) float, pos:(1,2), z:(M,64) float32."""
        m = z.shape[0]
        img_emb = self.enc(im)
        x = z.clone()
        ts = np.linspace(T - 1, 0, steps).astype(np.int64)
        for i, tt in enumerate(ts):
            t = torch.full((m,), int(tt), dtype=torch.long)
            eps = self.net(x, img_emb, pos, t)
            ab_t = float(AB[int(tt)])
            x0 = (x - math.sqrt(1.0 - ab_t) * eps) / math.sqrt(ab_t)
            if i + 1 < len(ts):
                ab_p = float(AB[int(ts[i + 1])])
                x = (math.sqrt(ab_p) * x0
                     + math.sqrt(1.0 - ab_p) * eps)
            else:
                x = x0
        return x.clamp(-1.0, 1.0)


def load_model(ckpt_path, device="cpu"):
    """Load the frozen trained checkpoint."""
    obj = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = LDP().to(device)
    model.load_state_dict(obj["state_dict"])
    model.eval()
    return model, obj


def propose(model, im_uint8, agent_pos, base_seed, replan_idx,
            m=6, steps=20, device="cpu"):
    """Return m action chunks, each (32,2) float64 in [0,512].

    Independent deterministic RNG keyed by (episode seed, replan index),
    so it NEVER consumes the frozen runner's rng state -> OFF bit-equivalence
    is preserved even when LDP is enabled.
    """
    rng = np.random.default_rng(int(base_seed) * 100003 + int(replan_idx) * 7919)
    z = torch.from_numpy(
        rng.normal(size=(m, XDIM)).astype(np.float32)).to(device)
    imt = torch.from_numpy(
        np.asarray(im_uint8, np.uint8).copy()
    ).permute(2, 0, 1).float().unsqueeze(0).div_(255.0).to(device)
    post = torch.from_numpy(
        (np.asarray(agent_pos, np.float64) / 512.0).reshape(1, 2).astype(
            np.float32)).to(device)
    with torch.no_grad():
        x = model.sample(imt, post, z, steps=steps)
    chunks = (x.reshape(m, CHUNK, ADIM).cpu().numpy().astype(np.float64)
              + 1.0) * 256.0
    return [np.clip(c, 0.0, 512.0) for c in chunks]
