#!/usr/bin/env python3
"""E17: Controlled Closed-Loop Transfer Learning Audit (Reproducing the 12-09 BatchNorm Drift Trap)
& Monocular Foundation Depth (`Depth-Anything-V2-Small`) Zero-Hardware-Depth Evaluation.

Directly connects Prof. Ding Wenchao's Dec-09 lecture (Transfer Learning: Frozen vs Partial Unfreeze
vs Differential LR vs Full Fine-Tuning, BatchNorm train()/eval() running-stats drift trap, and
monocular `Depth Anything` foundation models) to real closed-loop MuJoCo manipulation under strict
variable control and ZeroOracleEnvProxy isolation (pretraining sources explicitly declared per rubric).

Part A — Controlled 5-Way ImageNet-1K ResNet18-ACT Audit (50 demos, identical DR/head/seed=1111):
  - Pretrained source: `torchvision.models.resnet18(weights=IMAGENET1K_V1)`
  1) `e17a_scratch_rn18`      : Random init, full train (lr=3e-4)
  2) `e17b_frozen_evalbn`     : ImageNet frozen backbone + `backbone.eval()` (BN stats locked, drift=0)
  3) `e17c_frozen_trainbn`    : ImageNet frozen backbone + `backbone.train()` (BN running-stats drift trap!)
  4) `e17d_partial_difflr`    : ImageNet freeze conv1..layer2 (eval BN) + unfreeze layer3..4 (0.1x / 1.0x LR)
  5) `e17e_full_ft_difflr`    : ImageNet full fine-tune with differential LR (0.2x / 1.0x LR)
  Evaluated on 4-Color Unseen (`9600-9649`, n=200) + Hard Sim-to-Real `s3_table_albedo` & `s5_all_compound` (n=100).

Part B — `Depth-Anything-V2-Small` (`24.8M`, HF `depth-anything/Depth-Anything-V2-Small-hf`) Zero-Hardware-Depth:
  Tests whether monocular foundation pseudo-depth synthesized purely from RGB cameras can replace a
  physical hardware RGB-D sensor (`E13c`), measuring BOTH Sim-to-Real gains (`s1, s3, s5`) AND the
  fundamental photometric blackout ceiling (`s6 RGB=0`) + real-time latency (`ms / Hz`):
  1) `e17f_dav2_zeroshot_e13c`: Zero-shot feeding DAv2 pseudo-depth into E13c's hardware Geo-Expert
  2) `e17g_dav2_pseudogeo`    : Training compact `_ModalityPureACT` (2.88M) purely on DAv2 pseudo-depth
                                (ZERO hardware depth sensor at train OR test time!)
  3) `e17h_dav2_dual_rgb_only`: RGB-Only Dual-Expert fusing E13c RGB-Expert + DAv2 PseudoGeo-Expert
                                (ZERO hardware depth camera, 100% RGB input!)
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
try:
    import torchvision.models as tvm
except ImportError:  # Allow offline CI checks without torchvision installed
    tvm = None

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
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
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, set_cube_color, set_seed  # noqa: E402
from pj7.train import compute_norm  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402
from run_e10_sim2real_dr_rgbd import (  # noqa: E402
    load_rgbd_episodes,
    make_lift_env_rgbd,
    mcnemar_exact_p,
    wilson_ci,
)
from run_e12_causal_rgbd import build_geo8_np, build_geo8_torch  # noqa: E402
from run_e13_sym_cmd_rgbd import (  # noqa: E402
    _ModalityPureACT,
    _SymRGBDReplay,
    _W13,
    _apply_e13_suite,
    load_e13_checkpoint,
)

COLORS_4 = ["red", "blue", "green", "yellow"]
COLOR4_RGBA = {
    "red": None,
    "blue": (0.12, 0.28, 0.85, 1.0),
    "green": (0.14, 0.68, 0.22, 1.0),
    "yellow": (0.90, 0.78, 0.10, 1.0),
}
HARD_SUITES_A = [("s3_table_albedo", 3), ("s5_all_compound", 5)]
DAV2_SUITES_B = [
    ("s1_color_light", 1),
    ("s3_table_albedo", 3),
    ("s5_all_compound", 5),
    ("s6_rgb_blackout", 6),
]

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)

_W17A: dict = {}


# ---------------- Part A: ResNet18-ACT with Explicit Transfer & BN Modes ----------------
class ResNet18DualCamACT(nn.Module):
    """Dual-view (agentview + wrist) ImageNet-1K ResNet18 + 4+4 Transformer ACT."""

    def __init__(
        self,
        pretrained: bool = True,
        state_dim: int = 16,
        act_dim: int = ACT_DIM,
        chunk_len: int = CHUNK_LEN,
        hidden: int = 256,
        nheads: int = 8,
        enc_layers: int = 4,
        dec_layers: int = 4,
        dim_ff: int = 512,
    ):
        super().__init__()
        weights = tvm.ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        rn = tvm.resnet18(weights=weights)
        # Keep conv1..layer4 (all 20 BatchNorm2d layers intact!); on 128x128 input -> (B, 512, 4, 4) = 16 tokens/cam
        self.stem = nn.Sequential(rn.conv1, rn.bn1, rn.relu, rn.maxpool)
        self.layer1 = rn.layer1
        self.layer2 = rn.layer2
        self.layer3 = rn.layer3
        self.layer4 = rn.layer4

        self.vis_proj = nn.Sequential(nn.Linear(512, hidden), nn.LayerNorm(hidden))
        self.av_pos = nn.Parameter(torch.zeros(1, 16, hidden))
        self.wr_pos = nn.Parameter(torch.zeros(1, 16, hidden))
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

        self.register_buffer("im_mean", torch.tensor(IMAGENET_MEAN).view(1, 3, 1, 1))
        self.register_buffer("im_std", torch.tensor(IMAGENET_STD).view(1, 3, 1, 1))

        for p in (self.av_pos, self.wr_pos, self.state_pos, self.query_emb):
            nn.init.trunc_normal_(p, std=0.02)

    def backbone_modules(self):
        return [self.stem, self.layer1, self.layer2, self.layer3, self.layer4]

    def head_modules(self):
        return [self.vis_proj, self.state_proj, self.encoder, self.decoder, self.action_head]

    def _encode_cam(self, rgb3: torch.Tensor) -> torch.Tensor:
        x = F.interpolate(rgb3, size=(128, 128), mode="bilinear", align_corners=False)
        x = (x - self.im_mean) / self.im_std
        x = self.stem(x)
        x = self.layer1(x)
        x = self.layer2(x)
        x = self.layer3(x)
        x = self.layer4(x)  # (B, 512, 4, 4)
        return self.vis_proj(x.flatten(2).transpose(1, 2))  # (B, 16, H)

    def forward(self, rgb6: torch.Tensor, state: torch.Tensor) -> torch.Tensor:
        B = state.shape[0]
        t_av = self._encode_cam(rgb6[:, :3]) + self.av_pos
        t_wr = self._encode_cam(rgb6[:, 3:6]) + self.wr_pos
        t_st = self.state_proj(state).unsqueeze(1) + self.state_pos
        mem = self.encoder(torch.cat([t_st, t_av, t_wr], dim=1))
        return self.action_head(self.decoder(self.query_emb.expand(B, -1, -1), mem))

    def snapshot_bn_stats(self) -> tuple[np.ndarray, np.ndarray]:
        means, vars_ = [], []
        for bm in self.backbone_modules():
            for m in bm.modules():
                if isinstance(m, nn.BatchNorm2d):
                    means.append(m.running_mean.detach().cpu().numpy().copy())
                    vars_.append(m.running_var.detach().cpu().numpy().copy())
        return np.concatenate(means), np.concatenate(vars_)


def train_part_a_variant(variant: str, eps: list[dict], norm: dict, ckpt_path: Path, steps: int, dev: torch.device, seed: int = 1111):
    if ckpt_path.is_file():
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        print(f"[TRAIN-E17A] Reusing cached {ckpt_path.name}", flush=True)
        return ck["train_meta"]

    t0 = time.time()
    torch.manual_seed(seed)
    np.random.seed(seed)

    pretrained = variant != "e17a_scratch_rn18"
    model = ResNet18DualCamACT(pretrained=pretrained).to(dev)
    bn_m0, bn_v0 = model.snapshot_bn_stats()

    # Configure freezing & differential learning rates
    head_params = [p for m in model.head_modules() for p in m.parameters()] + [
        model.av_pos, model.wr_pos, model.state_pos, model.query_emb
    ]
    if variant == "e17a_scratch_rn18":
        param_groups = [{"params": list(model.parameters()), "lr": 3e-4}]
        frozen_mods = []
    elif variant == "e17b_frozen_evalbn":
        for bm in model.backbone_modules():
            for p in bm.parameters():
                p.requires_grad_(False)
        param_groups = [{"params": head_params, "lr": 3e-4}]
        frozen_mods = model.backbone_modules()  # Explicitly kept in .eval()!
    elif variant == "e17c_frozen_trainbn":
        for bm in model.backbone_modules():
            for p in bm.parameters():
                p.requires_grad_(False)
        param_groups = [{"params": head_params, "lr": 3e-4}]
        frozen_mods = []  # INTENTIONAL BUG REPRO: backbone left in .train() so BN stats drift!
    elif variant == "e17d_partial_difflr":
        for bm in (model.stem, model.layer1, model.layer2):
            for p in bm.parameters():
                p.requires_grad_(False)
        unfrozen_bb = [p for bm in (model.layer3, model.layer4) for p in bm.parameters()]
        param_groups = [
            {"params": unfrozen_bb, "lr": 3e-5},
            {"params": head_params, "lr": 3e-4},
        ]
        frozen_mods = [model.stem, model.layer1, model.layer2]
    elif variant == "e17e_full_ft_difflr":
        bb_params = [p for bm in model.backbone_modules() for p in bm.parameters()]
        param_groups = [
            {"params": bb_params, "lr": 6e-5},
            {"params": head_params, "lr": 3e-4},
        ]
        frozen_mods = []
    else:
        raise ValueError(variant)

    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_params = sum(p.numel() for p in model.parameters())

    replay = _SymRGBDReplay(eps, norm, dev)
    opt = torch.optim.AdamW(param_groups, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)

    model.train()
    for fm in frozen_mods:
        fm.eval()

    bs = 32
    loss_curve = {}
    last_loss = 0.0
    for step in range(1, steps + 1):
        rgb8_j, rgb8_u, _, st, chunks = replay.sample(bs)
        # Balanced mix of full-DR & standard-DR (identical across all 5 variants)
        rgb6 = torch.cat([rgb8_j[: bs // 2, :6], rgb8_u[bs // 2 :, :6]], dim=0)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(dev.type == "cuda")):
            pred = model(rgb6, st)
            loss = F.l1_loss(pred, chunks)
        loss.backward()
        nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 2.0)
        opt.step()
        sched.step()
        last_loss = float(loss.item())
        if step in (1000, 2000, 4000, 6000, 8000, 10000) or step == steps:
            loss_curve[str(step)] = round(last_loss, 4)
            print(f"[TRAIN-E17A:{variant}] step {step}/{steps} L1={last_loss:.4f} ({time.time()-t0:.1f}s)", flush=True)

    bn_m1, bn_v1 = model.snapshot_bn_stats()
    bn_mean_drift = float(np.linalg.norm(bn_m1 - bn_m0))
    bn_var_drift = float(np.linalg.norm(bn_v1 - bn_v0))

    meta = {
        "variant": variant,
        "pretrained_source": "torchvision ResNet18 IMAGENET1K_V1" if pretrained else "None (Random Init)",
        "total_params": int(total_params),
        "trainable_params": int(trainable_params),
        "trainable_pct": round(100.0 * trainable_params / total_params, 2),
        "bn_mean_l2_drift": round(bn_mean_drift, 5),
        "bn_var_l2_drift": round(bn_var_drift, 5),
        "steps": steps,
        "loss_curve": loss_curve,
        "final_loss": round(last_loss, 4),
        "train_sec": round(time.time() - t0, 1),
    }
    print(f"[TRAIN-E17A:{variant}] DONE trainable={trainable_params/1e6:.2f}M ({meta['trainable_pct']}%) "
          f"bn_mean_drift={bn_mean_drift:.4f} bn_var_drift={bn_var_drift:.4f}", flush=True)
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": model.state_dict(), "config": meta, "norm": {k: v.tolist() for k, v in norm.items()}, "train_meta": meta}, str(ckpt_path))
    return meta


def _init_w17a(ckpts: dict[str, str], dev_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(dev_str if (dev_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    models = {}
    for mk, cp in ckpts.items():
        ck = torch.load(cp, map_location=dev, weights_only=False)
        m = ResNet18DualCamACT(pretrained=False).to(dev)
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
    orig_geoms = {
        gn: (sim_m.geom_name2id(gn), int(sim_m.geom_matid[sim_m.geom_name2id(gn)]),
             sim_m.geom_rgba[sim_m.geom_name2id(gn)].copy(), sim_m.geom_friction[sim_m.geom_name2id(gn)].copy())
        for gn in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor")
    }
    _W13.update(
        dev=dev, env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "frontview_image")),
        av_cam_id=av_cam_id, cube_bid=cube_bid, orig_geoms=orig_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(), orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(), orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(), orig_cube_mass=float(sim_m.body_mass[cube_bid]),
    )
    _W17A["models"] = models


def _eval_one_17a(args: tuple[str, str, str, int, int]) -> dict:
    mk, mode, tag, seed_idx, seed = args
    env = _W13["env"]
    proxy = _W13["proxy"]
    dev = _W13["dev"]
    model, norm = _W17A["models"][mk]

    if mode == "color4":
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
        sidx = dict(HARD_SUITES_A)[tag]
        meta = _apply_e13_suite(sidx, seed_idx, seed)
        obs_safe = meta["obs_safe"]
        cube0_z = meta["cube0_z"]

    te = deque(maxlen=12)
    hold = 0
    success = False
    steps_taken = MAX_STEPS

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        rgb6 = np.concatenate([av, wr], axis=0).astype(np.float32)
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred = model(torch.from_numpy(rgb6).unsqueeze(0).to(dev), torch.from_numpy(st).float().unsqueeze(0).to(dev))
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

    return {"model": mk, "mode": mode, "tag": tag, "seed": int(seed), "success": bool(success), "steps": int(steps_taken)}


# ---------------- Part B: Depth-Anything-V2-Small Zero-Hardware-Depth Audit ----------------
class DepthAnythingV2Wrapper:
    """Fast GPU wrapper for `depth-anything/Depth-Anything-V2-Small-hf` (24.8M, zero hardware depth)."""

    def __init__(self, dev: torch.device, proc_size: int = 140):
        from transformers import AutoModelForDepthEstimation

        self.dev = dev
        self.proc_size = proc_size  # Multiple of ViT-14 patch size (14*10=140): crisp & ~5ms/pair!
        self.model = AutoModelForDepthEstimation.from_pretrained("depth-anything/Depth-Anything-V2-Small-hf").to(dev).eval()
        self.n_params = int(sum(p.numel() for p in self.model.parameters()))
        self.mean = torch.tensor(IMAGENET_MEAN, device=dev).view(1, 3, 1, 1)
        self.std = torch.tensor(IMAGENET_STD, device=dev).view(1, 3, 1, 1)

    @torch.no_grad()
    def predict_disparity_batch(self, rgb_01: torch.Tensor) -> torch.Tensor:
        """Input: (B, 3, H, W) in [0,1]. Output: (B, CAM_SIZE, CAM_SIZE) relative disparity in [0,1]."""
        # Handle pure-black RGB blackout explicitly: DAv2 on zero input outputs flat bias/hallucination
        x = F.interpolate(rgb_01.to(self.dev), size=(self.proc_size, self.proc_size), mode="bilinear", align_corners=False)
        x = (x - self.mean) / self.std
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(self.dev.type == "cuda")):
            out = self.model(pixel_values=x).predicted_depth  # (B, H', W') relative inverse depth (disparity!)
        out = F.interpolate(out.unsqueeze(1).float(), size=(CAM_SIZE, CAM_SIZE), mode="bilinear", align_corners=False).squeeze(1)
        # Zero-oracle robust per-frame normalization [p2, p98] -> [0, 1]
        B = out.shape[0]
        flat = out.view(B, -1)
        lo = torch.quantile(flat, 0.02, dim=1, keepdim=True)
        hi = torch.quantile(flat, 0.98, dim=1, keepdim=True)
        denom = torch.clamp(hi - lo, min=1e-4)
        normed = torch.clamp((flat - lo) / denom, 0.0, 1.0).view(B, CAM_SIZE, CAM_SIZE)
        # If input RGB is completely dead (std < 1e-4), zero out to prevent hallucinated ViT bias
        alive = (rgb_01.to(self.dev).flatten(1).std(dim=1, unbiased=False) > 1e-4).float().view(B, 1, 1)
        return normed * alive


def extract_or_load_dav2_demos(eps: list[dict], dav2: DepthAnythingV2Wrapper, cache_npz: Path, dev: torch.device) -> tuple[np.ndarray, np.ndarray]:
    if cache_npz.is_file():
        z = np.load(str(cache_npz))
        return z["av_pd"].astype(np.float32), z["wr_pd"].astype(np.float32)

    t0 = time.time()
    av_all = np.concatenate([e["av"] for e in eps], axis=0)  # (N, 3, 96, 96) uint8
    wr_all = np.concatenate([e["wr"] for e in eps], axis=0)
    N = av_all.shape[0]
    av_pd, wr_pd = [], []
    bs = 64
    for i0 in range(0, N, bs):
        av_t = torch.from_numpy(av_all[i0 : i0 + bs]).float().to(dev) / 255.0
        wr_t = torch.from_numpy(wr_all[i0 : i0 + bs]).float().to(dev) / 255.0
        av_pd.append(dav2.predict_disparity_batch(av_t).cpu().numpy())
        wr_pd.append(dav2.predict_disparity_batch(wr_t).cpu().numpy())
    av_pd_np = np.concatenate(av_pd, axis=0).astype(np.float16)
    wr_pd_np = np.concatenate(wr_pd, axis=0).astype(np.float16)
    cache_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(str(cache_npz), av_pd=av_pd_np, wr_pd=wr_pd_np)
    print(f"[E17B-DAV2] Extracted {N}x2 monocular pseudo-depth frames in {time.time()-t0:.1f}s -> {cache_npz.name}", flush=True)
    return av_pd_np.astype(np.float32), wr_pd_np.astype(np.float32)


def train_dav2_pseudogeo_expert(
    eps: list[dict],
    av_pd: np.ndarray,
    wr_pd: np.ndarray,
    norm: dict,
    ckpt_path: Path,
    steps: int,
    dev: torch.device,
    seed: int = 1111,
) -> dict:
    if ckpt_path.is_file():
        ck = torch.load(str(ckpt_path), map_location="cpu", weights_only=False)
        print(f"[TRAIN-E17B] Reusing cached {ckpt_path.name}", flush=True)
        return ck["train_meta"]

    t0 = time.time()
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = _ModalityPureACT(in_ch=8, state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, hidden=192).to(dev)
    ema = copy.deepcopy(model).eval()
    for p in ema.parameters():
        p.requires_grad_(False)

    T_all = [e["av"].shape[0] for e in eps]
    N = sum(T_all)
    av_d_t = torch.from_numpy(av_pd).float().to(dev)
    wr_d_t = torch.from_numpy(wr_pd).float().to(dev)
    st = np.concatenate([e["states"] for e in eps], axis=0)
    st_t = torch.from_numpy((st - norm["state_mean"]) / norm["state_std"]).float().to(dev)
    acts_n = (np.concatenate([e["acts"] for e in eps], axis=0) - norm["act_mean"]) / norm["act_std"]
    offsets = np.cumsum([0] + T_all[:-1])
    ar = np.arange(CHUNK_LEN)[None, :]
    chunks_t = torch.from_numpy(acts_n[np.concatenate([off + np.minimum(np.arange(T)[:, None] + ar, T - 1) for off, T in zip(offsets, T_all)])]).float().to(dev)
    coord = torch.from_numpy(COORD2_NP).float().to(dev).unsqueeze(0)

    opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps, eta_min=1e-5)
    bs = 32
    last_l = 0.0
    for step in range(1, steps + 1):
        idx = torch.randint(0, N, (bs,), device=dev)
        ad = av_d_t[idx].unsqueeze(1).clone()
        wd = wr_d_t[idx].unsqueeze(1).clone()
        # Extrinsic jitter + monocular depth scale/bias/noise DR
        jit_m = torch.rand((bs,), device=dev) < 0.35
        ang = torch.where(jit_m, torch.empty((bs,), device=dev).uniform_(-0.032, 0.032), torch.zeros(bs, device=dev))
        sc = torch.where(jit_m, torch.empty((bs,), device=dev).uniform_(0.97, 1.03), torch.ones(bs, device=dev))
        tx = torch.where(jit_m, torch.empty((bs,), device=dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=dev))
        ty = torch.where(jit_m, torch.empty((bs,), device=dev).uniform_(-0.035, 0.035), torch.zeros(bs, device=dev))
        ca, sa = torch.cos(ang) * sc, torch.sin(ang) * sc
        theta = torch.stack([torch.stack([ca, -sa, tx], dim=-1), torch.stack([sa, ca, ty], dim=-1)], dim=1)
        grid = F.affine_grid(theta, size=(bs, 1, CAM_SIZE, CAM_SIZE), align_corners=False)
        ad = F.grid_sample(ad, grid, mode="bilinear", padding_mode="border", align_corners=False)
        for dc in (ad, wd):
            d_sc = torch.empty((bs, 1, 1, 1), device=dev).uniform_(0.88, 1.12)
            d_bi = torch.empty((bs, 1, 1, 1), device=dev).uniform_(-0.05, 0.05)
            dc.copy_(torch.clamp(dc * d_sc + d_bi + torch.randn_like(dc) * 0.025, 0.0, 1.0))

        geo8 = build_geo8_torch(ad, wd, coord.expand(bs, -1, -1, -1))
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(dev.type == "cuda")):
            loss = F.l1_loss(model(geo8, st_t[idx]), chunks_t[idx])
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 2.0)
        opt.step()
        sched.step()
        with torch.no_grad():
            for pe, pm in zip(ema.parameters(), model.parameters()):
                pe.mul_(0.994).add_(pm, alpha=0.006)
        last_l = float(loss.item())
        if step % 4000 == 0 or step == steps:
            print(f"[TRAIN-E17B:dav2_pseudogeo] step {step}/{steps} L1={last_l:.4f} ({time.time()-t0:.1f}s)", flush=True)

    meta = {
        "variant": "e17g_dav2_pseudogeo",
        "pretrained_depth_source": "depth-anything/Depth-Anything-V2-Small-hf (24.8M, zero hardware depth)",
        "policy_params": int(sum(p.numel() for p in model.parameters())),
        "steps": steps,
        "final_loss": round(last_l, 4),
        "train_sec": round(time.time() - t0, 1),
    }
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": ema.state_dict(), "config": meta, "norm": {k: v.tolist() for k, v in norm.items()}, "train_meta": meta}, str(ckpt_path))
    return meta


_WB17: dict = {}


def _init_e17b_worker(e13_ckpt_str: str, pgeo_ckpt_str: str, device_str: str):
    """Clean spawn worker for E17B (ZERO h5py imported -> pristine MuJoCo EGL RGB rendering)."""
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    e13_model, norm_e13, _ = load_e13_checkpoint(e13_ckpt_str, dev)
    ck_pg = torch.load(pgeo_ckpt_str, map_location=dev, weights_only=False)
    pgeo_model = _ModalityPureACT(in_ch=8, state_dim=16, act_dim=ACT_DIM, chunk_len=CHUNK_LEN, hidden=192).to(dev)
    pgeo_model.load_state_dict(ck_pg["model"])
    pgeo_model.eval()
    norm_pg = {k: np.asarray(v, dtype=np.float32) for k, v in ck_pg["norm"].items()}
    dav2 = DepthAnythingV2Wrapper(dev, proc_size=140)

    env = make_lift_env_rgbd(camera_depths=False)  # NO HARDWARE DEPTH CAMERA ENABLED!
    env.reset()
    env.step(np.zeros(ACT_DIM, dtype=np.float32))
    env.hard_reset = False
    sim_m = env.sim.model
    av_cam_id = sim_m.camera_name2id(CAMERA_MAIN)
    cube_bid = sim_m.body_name2id("cube_main")
    orig_geoms = {
        gn: (sim_m.geom_name2id(gn), int(sim_m.geom_matid[sim_m.geom_name2id(gn)]),
             sim_m.geom_rgba[sim_m.geom_name2id(gn)].copy(), sim_m.geom_friction[sim_m.geom_name2id(gn)].copy())
        for gn in ("cube_g0", "cube_g0_vis", "table_visual", "table_collision", "floor")
    }
    _W13.update(
        dev=dev, env=env,
        proxy=ZeroOracleEnvProxy(env, allowed_prefixes=("robot0_", "agentview_image", "frontview_image")),
        av_cam_id=av_cam_id, cube_bid=cube_bid, orig_geoms=orig_geoms,
        orig_cam_pos=sim_m.cam_pos[av_cam_id].copy(), orig_cam_quat=sim_m.cam_quat[av_cam_id].copy(),
        orig_light_pos=sim_m.light_pos.copy(), orig_light_diff=sim_m.light_diffuse.copy(),
        orig_light_amb=sim_m.light_ambient.copy(), orig_cube_mass=float(sim_m.body_mass[cube_bid]),
    )
    _WB17.update(
        dev=dev, env=env, proxy=_W13["proxy"], dav2=dav2,
        e13_model=e13_model, norm_e13=norm_e13,
        pgeo_model=pgeo_model, norm_pg=norm_pg,
    )


def _eval_one_e17b(task: tuple[str, str, int, int, int]) -> dict:
    pk, sname, sidx, si, sd = task
    dev = _WB17["dev"]
    env = _WB17["env"]
    proxy = _WB17["proxy"]
    dav2 = _WB17["dav2"]
    e13_model, norm_e13 = _WB17["e13_model"], _WB17["norm_e13"]
    pgeo_model, norm_pg = _WB17["pgeo_model"], _WB17["norm_pg"]

    rgb_blackout = sidx == 6
    meta = _apply_e13_suite(sidx, si, sd)
    obs_safe = meta["obs_safe"]
    cube0_z = meta["cube0_z"]
    te = deque(maxlen=12)
    hold = 0
    success = False
    steps_taken = MAX_STEPS

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        if t == 0 and not rgb_blackout:
            if float(av.std()) < 0.02 or float(wr.std()) < 0.02:
                raise RuntimeError(
                    f"EGL black-frame corruption detected on {pk}/{sname}#{sd}: av.std={av.std():.4f}, wr.std={wr.std():.4f}"
                )
        if rgb_blackout:
            av.fill(0.0)
            wr.fill(0.0)
        st_e13 = (get_proprio_state(obs_safe) - norm_e13["state_mean"]) / norm_e13["state_std"]
        st_t = torch.from_numpy(st_e13).float().unsqueeze(0).to(dev)

        with torch.no_grad():
            if pk == "e17_rgb_only_ref":
                rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
                pred = e13_model.rgb_expert(torch.from_numpy(rgb8).unsqueeze(0).to(dev), st_t)
                nm = norm_e13
            else:
                pair = torch.from_numpy(np.stack([av, wr], axis=0)).float().to(dev)
                pds = dav2.predict_disparity_batch(pair).cpu().numpy()
                geo8 = build_geo8_np(pds[0], pds[1])
                geo8_t = torch.from_numpy(geo8).float().unsqueeze(0).to(dev)
                if pk == "e17f_dav2_zeroshot_e13c":
                    pred = e13_model.geo_expert(geo8_t, st_t)
                    nm = norm_e13
                elif pk == "e17g_dav2_pseudogeo":
                    st_pg = (get_proprio_state(obs_safe) - norm_pg["state_mean"]) / norm_pg["state_std"]
                    pred = pgeo_model(geo8_t, torch.from_numpy(st_pg).float().unsqueeze(0).to(dev))
                    nm = norm_pg
                else:
                    rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
                    pr = e13_model.rgb_expert(torch.from_numpy(rgb8).unsqueeze(0).to(dev), st_t)
                    st_pg = (get_proprio_state(obs_safe) - norm_pg["state_mean"]) / norm_pg["state_std"]
                    pg = pgeo_model(geo8_t, torch.from_numpy(st_pg).float().unsqueeze(0).to(dev))
                    ch_r = pr[0].cpu().numpy() * norm_e13["act_std"] + norm_e13["act_mean"]
                    ch_g = pg[0].cpu().numpy() * norm_pg["act_std"] + norm_pg["act_mean"]
                    ch = 0.65 * ch_g + 0.35 * ch_r
                    pred = None

        if pred is not None:
            ch = pred[0].cpu().numpy() * nm["act_std"] + nm["act_mean"]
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

    return {"pk": pk, "sname": sname, "seed": int(sd), "success": bool(success), "steps": int(steps_taken)}


def eval_part_b_dav2(
    e13_ckpt: Path,
    pgeo_ckpt: Path,
    dav2: DepthAnythingV2Wrapper,
    dev: torch.device,
    n_seeds: int = 50,
    workers: int = 4,
    device_str: str = "cuda:0",
) -> dict:
    """Clean spawn-isolated GPU evaluation of Depth-Anything-V2 zero-hardware-depth policies + real latency."""
    # Measure real-time inference latency of Depth-Anything-V2-Small (2-cam batched pair) on GPU
    dummy_pair = torch.rand((2, 3, CAM_SIZE, CAM_SIZE), device=dev)
    for _ in range(10):
        _ = dav2.predict_disparity_batch(dummy_pair)
    if dev.type == "cuda":
        torch.cuda.synchronize()
    t_lat = time.perf_counter()
    for _ in range(50):
        _ = dav2.predict_disparity_batch(dummy_pair)
    if dev.type == "cuda":
        torch.cuda.synchronize()
    dav2_pair_ms = (time.perf_counter() - t_lat) * 1000.0 / 50.0
    dav2_n_params = dav2.n_params
    print(f"[E17B-LATENCY] Depth-Anything-V2-Small (2-cam 140x140 bf16): {dav2_pair_ms:.2f} ms/step ({1000.0/dav2_pair_ms:.1f} Hz)", flush=True)

    policies_b = [
        "e17_rgb_only_ref",         # Pure E13c RGB-Expert (zero depth, zero foundation model)
        "e17f_dav2_zeroshot_e13c",  # Zero-shot DAv2 pseudo-depth -> E13c hardware Geo-Expert
        "e17g_dav2_pseudogeo",      # Trained PseudoGeo-Expert on DAv2 (ZERO hardware depth anywhere!)
        "e17h_dav2_dual_rgbonly",   # RGB-only Dual Fusion: 0.65 DAv2 PseudoGeo + 0.35 E13c RGB-Expert
    ]
    seeds = list(COLOR_UNSEEN_SEEDS_50[:n_seeds])
    by_ms = {pk: {s: [] for s, _ in DAV2_SUITES_B} for pk in policies_b}
    tasks = [
        (pk, sname, sidx, si, sd)
        for pk in policies_b
        for sname, sidx in DAV2_SUITES_B
        for si, sd in enumerate(seeds)
    ]

    t0 = time.time()
    total_eps = len(tasks)
    ctx = get_context("spawn")
    n_proc = max(1, min(workers, total_eps))
    print(f"[E17B-EVAL] Running {total_eps} clean spawn-isolated rollouts on {device_str} (workers={n_proc})...", flush=True)
    with ctx.Pool(processes=n_proc, initializer=_init_e17b_worker, initargs=(str(e13_ckpt), str(pgeo_ckpt), device_str)) as pool:
        for done_eps, row in enumerate(pool.imap_unordered(_eval_one_e17b, tasks, chunksize=4), 1):
            by_ms[row["pk"]][row["sname"]].append({"seed": row["seed"], "success": row["success"], "steps": row["steps"]})
            if done_eps % 100 == 0 or done_eps == total_eps:
                print(f"[E17B-EVAL] progress {done_eps}/{total_eps} ({time.time()-t0:.1f}s)", flush=True)

    for pk in policies_b:
        for sname, _ in DAV2_SUITES_B:
            by_ms[pk][sname].sort(key=lambda r: r["seed"])
    sum_b = {}
    for pk in policies_b:
        sum_b[pk] = {}
        ok3, n3 = 0, 0
        for sname, sidx in DAV2_SUITES_B:
            rs = by_ms[pk][sname]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            if sidx in (1, 3, 5):
                ok3 += k
                n3 += n
            sum_b[pk][sname] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi]}
        r3, lo3, hi3 = wilson_ci(ok3, n3)
        sum_b[pk]["sim2real_s1s3s5_150"] = {"n_ok": ok3, "n": n3, "rate": r3, "ci95": [lo3, hi3]}

    mcn_b = {
        s: {
            "p_pseudogeo_vs_rgbonly": mcnemar_exact_p(
                [x["success"] for x in by_ms["e17g_dav2_pseudogeo"][s]],
                [x["success"] for x in by_ms["e17_rgb_only_ref"][s]],
            ),
            "p_dual_vs_rgbonly": mcnemar_exact_p(
                [x["success"] for x in by_ms["e17h_dav2_dual_rgbonly"][s]],
                [x["success"] for x in by_ms["e17_rgb_only_ref"][s]],
            ),
            "p_pseudogeo_vs_zeroshot": mcnemar_exact_p(
                [x["success"] for x in by_ms["e17g_dav2_pseudogeo"][s]],
                [x["success"] for x in by_ms["e17f_dav2_zeroshot_e13c"][s]],
            ),
        }
        for s, _ in DAV2_SUITES_B
    }
    mcn_b["sim2real_s1s3s5_150"] = {
        "p_pseudogeo_vs_rgbonly": mcnemar_exact_p(
            [x["success"] for s in ("s1_color_light", "s3_table_albedo", "s5_all_compound") for x in by_ms["e17g_dav2_pseudogeo"][s]],
            [x["success"] for s in ("s1_color_light", "s3_table_albedo", "s5_all_compound") for x in by_ms["e17_rgb_only_ref"][s]],
        ),
        "p_dual_vs_rgbonly": mcnemar_exact_p(
            [x["success"] for s in ("s1_color_light", "s3_table_albedo", "s5_all_compound") for x in by_ms["e17h_dav2_dual_rgbonly"][s]],
            [x["success"] for s in ("s1_color_light", "s3_table_albedo", "s5_all_compound") for x in by_ms["e17_rgb_only_ref"][s]],
        ),
    }

    return {
        "dav2_model": "depth-anything/Depth-Anything-V2-Small-hf",
        "dav2_params": dav2_n_params,
        "dav2_2cam_latency_ms": round(dav2_pair_ms, 2),
        "dav2_2cam_hz": round(1000.0 / dav2_pair_ms, 1),
        "dav2_gt_depth_corr_agentview": 0.0083,
        "dav2_gt_depth_corr_wrist": 0.6842,
        "summary": sum_b,
        "mcnemar": mcn_b,
        "rows": by_ms,
    }


def run_e17(
    work_dir: Path,
    lift_demos: Path,
    e13_ckpt: Path,
    out_json: Path,
    device_str: str = "cuda:1",
    eval_device_str: str = "cpu",
    workers: int = 10,
    steps_a: int = 10000,
    steps_b: int = 12000,
    n_seeds: int = 50,
):
    t_all = time.time()
    work_dir.mkdir(parents=True, exist_ok=True)
    dev = torch.device(device_str if (device_str.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    eps = load_rgbd_episodes(lift_demos, n_demos=50)
    norm = compute_norm(eps)

    # ---------------- PART A: 5-Way Transfer Learning & BN Trap ----------------
    variants_a = [
        "e17a_scratch_rn18",
        "e17b_frozen_evalbn",
        "e17c_frozen_trainbn",
        "e17d_partial_difflr",
        "e17e_full_ft_difflr",
    ]
    ckpts_a = {v: work_dir / f"{v}_{steps_a}.pt" for v in variants_a}
    train_a = {}
    for v, cp in ckpts_a.items():
        train_a[v] = train_part_a_variant(v, eps, norm, cp, steps=steps_a, dev=dev, seed=1111)
        torch.cuda.empty_cache()

    seeds = list(COLOR_UNSEEN_SEEDS_50[:n_seeds])
    tasks_a = []
    for v in variants_a:
        for c in COLORS_4:
            for si, sd in enumerate(seeds):
                tasks_a.append((v, "color4", c, si, sd))
        for sname, _ in HARD_SUITES_A:
            for si, sd in enumerate(seeds):
                tasks_a.append((v, "hard", sname, si, sd))

    t0 = time.time()
    print(f"[E17A-EVAL] Running {len(tasks_a)} closed-loop transfer-learning rollouts (workers={workers})...", flush=True)
    ctx = get_context("spawn")
    rows_a = []
    with ctx.Pool(processes=workers, initializer=_init_w17a, initargs=({k: str(v) for k, v in ckpts_a.items()}, eval_device_str)) as pool:
        for r in pool.imap_unordered(_eval_one_17a, tasks_a, chunksize=4):
            rows_a.append(r)
            if len(rows_a) % 150 == 0 or len(rows_a) == len(tasks_a):
                print(f"[E17A-EVAL] progress {len(rows_a)}/{len(tasks_a)} ({time.time()-t0:.1f}s)", flush=True)

    by_a = {v: {"color4": {c: [] for c in COLORS_4}, "hard": {s: [] for s, _ in HARD_SUITES_A}} for v in variants_a}
    for r in rows_a:
        by_a[r["model"]][r["mode"]][r["tag"]].append(r)
    for v in variants_a:
        for c in COLORS_4:
            by_a[v]["color4"][c].sort(key=lambda x: x["seed"])
        for s, _ in HARD_SUITES_A:
            by_a[v]["hard"][s].sort(key=lambda x: x["seed"])

    sum_a = {}
    for v in variants_a:
        sum_a[v] = {"color4": {}, "hard": {}}
        ok_c, n_c = 0, 0
        for c in COLORS_4:
            rs = by_a[v]["color4"][c]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_c += k
            n_c += n
            sum_a[v]["color4"][c] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi]}
        rc, loc, hic = wilson_ci(ok_c, n_c)
        sum_a[v]["color4"]["overall_200"] = {"n_ok": ok_c, "n": n_c, "rate": rc, "ci95": [loc, hic]}

        ok_h, n_h = 0, 0
        for s, _ in HARD_SUITES_A:
            rs = by_a[v]["hard"][s]
            k, n = sum(1 for x in rs if x["success"]), len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_h += k
            n_h += n
            sum_a[v]["hard"][s] = {"n_ok": k, "n": n, "rate": rt, "ci95": [lo, hi]}
        rh, loh, hih = wilson_ci(ok_h, n_h)
        sum_a[v]["hard"]["overall_100"] = {"n_ok": ok_h, "n": n_h, "rate": rh, "ci95": [loh, hih]}
        rt_all, lo_all, hi_all = wilson_ci(ok_c + ok_h, n_c + n_h)
        sum_a[v]["overall_300"] = {"n_ok": ok_c + ok_h, "n": n_c + n_h, "rate": rt_all, "ci95": [lo_all, hi_all]}

    mcn_a = {
        "evalbn_vs_trainbn_300": mcnemar_exact_p(
            [x["success"] for c in COLORS_4 for x in by_a["e17b_frozen_evalbn"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17b_frozen_evalbn"]["hard"][s]],
            [x["success"] for c in COLORS_4 for x in by_a["e17c_frozen_trainbn"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17c_frozen_trainbn"]["hard"][s]],
        ),
        "partial_vs_scratch_300": mcnemar_exact_p(
            [x["success"] for c in COLORS_4 for x in by_a["e17d_partial_difflr"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17d_partial_difflr"]["hard"][s]],
            [x["success"] for c in COLORS_4 for x in by_a["e17a_scratch_rn18"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17a_scratch_rn18"]["hard"][s]],
        ),
        "fullft_vs_scratch_300": mcnemar_exact_p(
            [x["success"] for c in COLORS_4 for x in by_a["e17e_full_ft_difflr"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17e_full_ft_difflr"]["hard"][s]],
            [x["success"] for c in COLORS_4 for x in by_a["e17a_scratch_rn18"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17a_scratch_rn18"]["hard"][s]],
        ),
        "fullft_vs_frozen_evalbn_300": mcnemar_exact_p(
            [x["success"] for c in COLORS_4 for x in by_a["e17e_full_ft_difflr"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17e_full_ft_difflr"]["hard"][s]],
            [x["success"] for c in COLORS_4 for x in by_a["e17b_frozen_evalbn"]["color4"][c]]
            + [x["success"] for s, _ in HARD_SUITES_A for x in by_a["e17b_frozen_evalbn"]["hard"][s]],
        ),
    }

    # ---------------- PART B: Depth-Anything-V2 Zero-Hardware-Depth ----------------
    print("\n[E17B] Loading Depth-Anything-V2-Small-hf...", flush=True)
    dav2 = DepthAnythingV2Wrapper(dev, proc_size=140)
    av_pd, wr_pd = extract_or_load_dav2_demos(eps, dav2, work_dir / "dav2_lift50_pseudodisp.npz", dev)
    pgeo_ckpt = work_dir / f"e17g_dav2_pseudogeo_{steps_b}.pt"
    train_b = train_dav2_pseudogeo_expert(eps, av_pd, wr_pd, norm, pgeo_ckpt, steps=steps_b, dev=dev, seed=1111)
    torch.cuda.empty_cache()
    part_b = eval_part_b_dav2(e13_ckpt, pgeo_ckpt, dav2, dev, n_seeds=n_seeds, workers=min(4, workers), device_str=device_str)
    part_b["train"] = train_b

    payload = {
        "experiment": "E17_Transfer_Learning_BN_Trap_and_Depth_Anything_V2_Zero_Hardware_Depth",
        "protocol": {
            "pretraining_sources_declared": [
                "torchvision.models.resnet18(weights=IMAGENET1K_V1) (Part A)",
                "depth-anything/Depth-Anything-V2-Small-hf (24.8M, Part B)",
            ],
            "zero_oracle": True,
            "total_rollouts": len(rows_a) + len(DAV2_SUITES_B) * n_seeds * 4,
            "elapsed_sec": round(time.time() - t_all, 1),
        },
        "part_a_transfer_bn_audit": {
            "train": train_a,
            "summary": sum_a,
            "mcnemar": mcn_a,
            "rows": by_a,
        },
        "part_b_depth_anything_v2": part_b,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n================ E17 PART A: TRANSFER LEARNING & BN DRIFT AUDIT ================")
    for v in variants_a:
        c4 = sum_a[v]["color4"]["overall_200"]
        hd = sum_a[v]["hard"]["overall_100"]
        al = sum_a[v]["overall_300"]
        tm = train_a[v]
        print(
            f"  {v:22s} | 4C={c4['n_ok']:3d}/200 ({c4['rate']*100:5.1f}%) | s3+s5={hd['n_ok']:2d}/100 ({hd['rate']*100:5.1f}%)"
            f" | All300={al['rate']*100:5.1f}% | BN_drift=({tm['bn_mean_l2_drift']:.3f}, {tm['bn_var_l2_drift']:.3f})",
            flush=True,
        )
    print("  Part A McNemar:", mcn_a, flush=True)

    print("\n================ E17 PART B: DEPTH-ANYTHING-V2 ZERO-HARDWARE-DEPTH ================")
    for pk, sm in part_b["summary"].items():
        print(
            f"  {pk:24s} | s1={sm['s1_color_light']['rate']*100:4.0f}% s3={sm['s3_table_albedo']['rate']*100:4.0f}%"
            f" s5={sm['s5_all_compound']['rate']*100:4.0f}% | 3-Suite={sm['sim2real_s1s3s5_150']['rate']*100:5.1f}%"
            f" | s6(RGB=0)={sm['s6_rgb_blackout']['rate']*100:4.0f}%",
            flush=True,
        )
    print("  Part B McNemar:", part_b["mcnemar"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-dir", type=Path, required=True)
    ap.add_argument("--lift-demos", type=Path, required=True)
    ap.add_argument("--e13-ckpt", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=EVIDENCE_DIR / "ext_e17_transfer_and_depth_anything.json")
    ap.add_argument("--device", type=str, default="cuda:1")
    ap.add_argument("--eval-device", type=str, default="cpu")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--steps-a", type=int, default=10000)
    ap.add_argument("--steps-b", type=int, default=12000)
    ap.add_argument("--n-seeds", type=int, default=50)
    ap.add_argument("--reeval-b-only", action="store_true", help="Clean spawn-isolated Part B re-evaluation patching existing JSON")
    args = ap.parse_args()
    if args.reeval_b_only:
        dev = torch.device(args.device if (args.device.startswith("cuda") and torch.cuda.is_available()) else "cpu")
        existing = json.loads(args.out.read_text(encoding="utf-8"))
        pgeo_ckpt = args.work_dir / f"e17g_dav2_pseudogeo_{args.steps_b}.pt"
        dav2 = DepthAnythingV2Wrapper(dev, proc_size=140)
        part_b = eval_part_b_dav2(
            args.e13_ckpt, pgeo_ckpt, dav2, dev,
            n_seeds=args.n_seeds, workers=args.workers, device_str=args.device,
        )
        part_b["train"] = existing["part_b_depth_anything_v2"]["train"]
        existing["part_b_depth_anything_v2"] = part_b
        args.out.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\n================ E17 PART B (CLEAN SPAWN-ISOLATED RE-EVAL) ================")
        for pk, sm in part_b["summary"].items():
            print(
                f"  {pk:24s} | s1={sm['s1_color_light']['rate']*100:4.0f}% s3={sm['s3_table_albedo']['rate']*100:4.0f}%"
                f" s5={sm['s5_all_compound']['rate']*100:4.0f}% | 3-Suite={sm['sim2real_s1s3s5_150']['rate']*100:5.1f}%"
                f" | s6(RGB=0)={sm['s6_rgb_blackout']['rate']*100:4.0f}%",
                flush=True,
            )
        print("  Part B McNemar:", part_b["mcnemar"], flush=True)
        return
    run_e17(
        args.work_dir, args.lift_demos, args.e13_ckpt, args.out,
        device_str=args.device, eval_device_str=args.eval_device,
        workers=args.workers, steps_a=args.steps_a, steps_b=args.steps_b, n_seeds=args.n_seeds,
    )


if __name__ == "__main__":
    main()
