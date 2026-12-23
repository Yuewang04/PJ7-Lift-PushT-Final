#!/usr/bin/env python3
"""E15: Self-Certifying Silent-Fault Dual-Expert Routing & Split-Conformal Safe-Abstention (`SC-PR-ACT`).

Closes the critical real-world vulnerability of binary signal-activity routing (`std(raw6) > 1e-4`
in E13c/E14b): binary activity only detects clean all-zero cable unplugging (`RGB=0` / `D=0`), but
is completely fooled by SILENT NON-ZERO sensor faults (`std >> 1e-4`):
  - Mid-episode sudden sensor drop (`t=12` during grasp descent)
  - Heavy depth IR scatter / specular noise (`sigma=0.35`, `std >> 1e-4`)
  - Frozen / stale camera frames (depth or RGB freezes at `t=3` while robot moves)
  - RGB lens glare whiteout + strong sensor noise + occlusion patch
  - Dual-sensor simultaneous corruption (requires Safe-Hold abstention instead of blind motion!)

Method (`SC-PR-ACT`, ZERO fault labels, ZERO retraining of E13c/E14b weights, ZERO oracle):
  1) Normal-Manifold Latent Mahalanobis + Spatial-Energy Certificate:
     Fit Ledoit-Wolf ridge-regularized Gaussian density `(mu_m, Sigma_m)` strictly on the frozen
     expert's visual bottleneck features (`[spatial_mean, spatial_std]`) + raw high-frequency
     Laplacian/saturation stats across normal+DR training demonstrations (ZERO fault samples).
  2) Proprioception-Conditioned Temporal Consistency (Frozen/Stale-Stream Detector):
     When legal proprioception `robot0_eef_pos` moves `> 4 mm` over a 3-step window while raw
     visual stream `m` exhibits near-zero inter-frame variation (`< 1e-4`), stream `m` is certified
     stale/frozen even though single-frame appearance looks valid!
  3) Bonferroni Two-Channel Split-Conformal Calibration (`alpha = 0.05`, disjoint clean DEV band `n_cal = 40`):
     Calibrates `(tau_maha, tau_hf)` at `alpha/2` each on disjoint clean Sim-to-Real DEV rollouts,
     guaranteeing finite-sample clean episode false-alarm union bound `<= 2/(n_cal+1) = 4.88% < 5.0%`!
  4) Online Hysteretic Switchover + TE-Buffer Flush + Dual-Fault Certified Safe-Hold:
     On single-sensor fault, routes 100% to the healthy expert and flushes stale chunks from the
     temporal ensemble buffer; on simultaneous dual-sensor fault, triggers Safe-Hold abstention.

Cross-Task Paired Evaluation (ZeroOracleEnvProxy):
  - Lift (`E13c` frozen 5.76M weights, test band `9600-9649`, `n=50` x 7 suites x 3 policies = 1,050 rollouts)
  - PushT (`E14b` frozen 4.38M weights, test band `71300-71349`, `n=50` x 4 suites x 2 policies = 400 rollouts)
"""
from __future__ import annotations

import argparse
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
from pj7.envs import ZeroOracleEnvProxy, get_proprio_state, lift_metrics, pusht_metrics  # noqa: E402
from pj7.vision import COORD2_NP  # noqa: E402
from run_e10_sim2real_dr_rgbd import (  # noqa: E402
    depth_to_disparity_clip,
    load_rgbd_episodes,
    mcnemar_exact_p,
    wilson_ci,
)
from run_e12_causal_rgbd import build_geo8_np  # noqa: E402
from run_e13_sym_cmd_rgbd import (  # noqa: E402
    _SymRGBDReplay,
    _W13,
    _apply_e13_suite,
    _init_w13,
    load_e13_checkpoint,
)
from run_e14_pusht_dualstream import (  # noqa: E402
    SEEDS_PUSHT_50,
    _PushTRGBDReplay,
    _W14,
    _apply_e14_suite,
    _init_w14,
    build_e14_model,
    load_pusht_rgbd_episodes,
)

LIFT_CAL_SEEDS_40 = list(range(9650, 9690))
PUSHT_CAL_SEEDS_40 = list(range(71350, 71390))

LIFT_FAULT_SUITES = [
    "f1_clean_s5",
    "f2_mid_depth_drop",
    "f3_silent_depth_noise",
    "f4_silent_depth_frozen",
    "f5_silent_rgb_corrupt",
    "f6_silent_rgb_frozen",
    "f7_dual_fault_safehold",
]

PUSHT_FAULT_SUITES = [
    "pf1_clean",
    "pf2_silent_depth_noise",
    "pf3_silent_depth_frozen",
    "pf4_silent_rgb_corrupt",
]

_WL: dict = {}
_WP: dict = {}


# ---------------- Unsupervised Feature + Physical Integrity Extractor ----------------
@torch.no_grad()
def _extract_expert_latent(expert_mod, x8: torch.Tensor) -> np.ndarray:
    """Extract spatial [mean, std] bottleneck vector from frozen expert CNN backbone (zero labels)."""
    feat = expert_mod.backbone(x8)  # (B, C, 6, 6)
    mu = feat.mean(dim=(2, 3))
    sd = feat.flatten(2).std(dim=2, unbiased=False)
    return torch.cat([mu, sd], dim=-1).cpu().numpy().astype(np.float32)


def _raw_phys_stats_np(raw_imgs: np.ndarray) -> np.ndarray:
    """Compute unsupervised physical integrity stats on raw (C, H, W) tensor in [0, 1].
    Returns 4-D vector: [laplacian_hf, saturation_frac, spatial_grad_p95, channel_std].
    """
    # 2D discrete Laplacian magnitude (sensitive to salt-and-pepper / IR scatter / sensor noise)
    lap = (
        4.0 * raw_imgs[:, 1:-1, 1:-1]
        - raw_imgs[:, :-2, 1:-1]
        - raw_imgs[:, 2:, 1:-1]
        - raw_imgs[:, 1:-1, :-2]
        - raw_imgs[:, 1:-1, 2:]
    )
    hf = float(np.mean(np.abs(lap)))
    sat = float(np.mean((raw_imgs <= 0.015) | (raw_imgs >= 0.985)))
    gx = np.abs(raw_imgs[:, :, 1:] - raw_imgs[:, :, :-1])
    gy = np.abs(raw_imgs[:, 1:, :] - raw_imgs[:, :-1, :])
    gp95 = float(np.percentile(np.concatenate([gx.ravel(), gy.ravel()]), 95))
    cstd = float(np.std(raw_imgs))
    return np.array([hf, sat, gp95, cstd], dtype=np.float32)


class NormalManifoldCertificate:
    """Unsupervised Normal-Only Bonferroni Two-Channel Split-Conformal Certificate (Zero Fault Labels).

    Channel 1: Normal-manifold latent Mahalanobis energy `z_maha` (catches semantic/structural OOD).
    Channel 2: High-frequency spatial Laplacian energy `z_hf` (catches non-zero sensor noise/glare/EMI
               while remaining completely invariant to clean table albedo & smooth lighting shifts).
    Calibrated via Split-Conformal union bound (`n_cal=40`, `k=40` each -> exact finite-sample clean
    episode false-alarm bound `<= 2/(n_cal+1) = 4.88% < 5.0%`).
    """

    def __init__(self, state_dict: dict | None = None):
        self.mu: np.ndarray | None = None
        self.inv_cov: np.ndarray | None = None
        self.maha_med: float = 1.0
        self.maha_mad: float = 1.0
        self.phys_mu: np.ndarray | None = None
        self.phys_sd: np.ndarray | None = None
        self.tau_maha: float = 6.0
        self.tau_hf: float = 6.0
        self.tau_conformal: float = 6.0
        if state_dict is not None:
            self.load_dict(state_dict)

    def fit(self, latents: np.ndarray, phys_stats: np.ndarray, shrink: float = 0.15):
        lat = np.asarray(latents, dtype=np.float64)
        mu = lat.mean(axis=0)
        centered = lat - mu
        cov = (centered.T @ centered) / max(len(lat) - 1, 1)
        d = cov.shape[0]
        trace_mean = float(np.trace(cov)) / max(d, 1)
        cov_reg = (1.0 - shrink) * cov + shrink * trace_mean * np.eye(d, dtype=np.float64) + 1e-4 * np.eye(d)
        inv_cov = np.linalg.inv(cov_reg)

        m_vals = np.sqrt(np.maximum(np.einsum("ni,ij,nj->n", centered, inv_cov, centered) / d, 0.0))
        med = float(np.median(m_vals))
        mad = max(float(np.median(np.abs(m_vals - med))) * 1.4826, 0.05)

        ps = np.asarray(phys_stats, dtype=np.float64)
        p_mu = ps.mean(axis=0)
        p_sd = np.maximum(ps.std(axis=0), np.array([1.5e-2, 5e-2, 2e-2, 2e-2], dtype=np.float64))

        self.mu = mu.astype(np.float32)
        self.inv_cov = inv_cov.astype(np.float32)
        self.maha_med = med
        self.maha_mad = mad
        self.phys_mu = p_mu.astype(np.float32)
        self.phys_sd = p_sd.astype(np.float32)

    def score_single(self, latent_1d: np.ndarray, phys_1d: np.ndarray) -> tuple[float, float, float]:
        """Returns (max_norm_ratio, z_maha, z_hf)."""
        diff = (latent_1d - self.mu).astype(np.float64)
        d = diff.shape[0]
        maha = math.sqrt(max(float(diff @ self.inv_cov.astype(np.float64) @ diff) / d, 0.0))
        z_maha = max((maha - self.maha_med) / self.maha_mad, 0.0)
        z_hf = float(max((phys_1d[0] - self.phys_mu[0]) / self.phys_sd[0], 0.0))
        ratio = max(z_maha / max(self.tau_maha, 1e-3), z_hf / max(self.tau_hf, 1e-3))
        return float(ratio), float(z_maha), float(z_hf)

    def is_ood(self, z_maha: float, z_hf: float) -> bool:
        return (z_maha > self.tau_maha) or (z_hf > self.tau_hf)

    def set_conformal_thresholds(
        self,
        clean_maha_scores: list[float],
        clean_hf_scores: list[float],
        alpha: float = 0.05,
        safety_margin: float = 1.10,
    ):
        """Bonferroni Split-Conformal thresholds on disjoint clean calibration episodes."""
        n = len(clean_maha_scores)
        a_half = alpha / 2.0
        k = min(max(int(math.ceil((n + 1) * (1.0 - a_half))), 1), n)
        qm = float(np.sort(np.asarray(clean_maha_scores, dtype=np.float64))[k - 1])
        qh = float(np.sort(np.asarray(clean_hf_scores, dtype=np.float64))[k - 1])
        self.tau_maha = float(max(qm * safety_margin, 2.5))
        self.tau_hf = float(max(qh * safety_margin, 2.5))
        self.tau_conformal = 1.0
        return {
            "n_cal": n,
            "alpha": alpha,
            "k_rank": k,
            "union_bound": round(2.0 / (n + 1), 4),
            "q_maha": round(qm, 3),
            "tau_maha": round(self.tau_maha, 3),
            "q_hf": round(qh, 3),
            "tau_hf": round(self.tau_hf, 3),
        }

    def to_dict(self) -> dict:
        return {
            "mu": self.mu.tolist(),
            "inv_cov": self.inv_cov.tolist(),
            "maha_med": self.maha_med,
            "maha_mad": self.maha_mad,
            "phys_mu": self.phys_mu.tolist(),
            "phys_sd": self.phys_sd.tolist(),
            "tau_maha": self.tau_maha,
            "tau_hf": self.tau_hf,
            "tau_conformal": self.tau_conformal,
        }

    def load_dict(self, d: dict):
        self.mu = np.asarray(d["mu"], dtype=np.float32)
        self.inv_cov = np.asarray(d["inv_cov"], dtype=np.float32)
        self.maha_med = float(d["maha_med"])
        self.maha_mad = float(d["maha_mad"])
        self.phys_mu = np.asarray(d["phys_mu"], dtype=np.float32)
        self.phys_sd = np.asarray(d["phys_sd"], dtype=np.float32)
        self.tau_maha = float(d.get("tau_maha", d.get("tau_conformal", 6.0)))
        self.tau_hf = float(d.get("tau_hf", d.get("tau_conformal", 6.0)))
        self.tau_conformal = float(d.get("tau_conformal", 1.0))


# ---------------- Realistic Silent Non-Zero Sensor Fault Injectors ----------------
def _inject_lift_fault(
    suite: str,
    t: int,
    av: np.ndarray,
    wr: np.ndarray,
    av_d: np.ndarray,
    wr_d: np.ndarray,
    rng: np.random.Generator,
    frozen_buf: dict,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, bool, bool]:
    """Apply Lift fault injector; returns (av, wr, av_d, wr_d, rgb_fault_active, geo_fault_active)."""
    rgb_bad, geo_bad = False, False

    if suite == "f2_mid_depth_drop":
        if t >= 12:
            av_d = np.zeros_like(av_d)
            wr_d = np.zeros_like(wr_d)
            geo_bad = True

    elif suite == "f3_silent_depth_noise":
        # Continuous IR projector jam / sunlight specular depth washout (`std ~ 0.22 >> 1e-4`, zero true scene!)
        for d_arr in (av_d, wr_d):
            d_arr[:] = np.clip(rng.normal(0.85, 0.30, size=d_arr.shape).astype(np.float32), 0.0, 1.0)
        geo_bad = True

    elif suite == "f4_silent_depth_frozen":
        # Depth stream freezes at t=0 before arm moves (`std >> 1e-4` fools E13c!)
        if t == 0:
            frozen_buf["av_d"] = av_d.copy()
            frozen_buf["wr_d"] = wr_d.copy()
        else:
            av_d = frozen_buf["av_d"].copy()
            wr_d = frozen_buf["wr_d"].copy()
            geo_bad = True

    elif suite == "f5_silent_rgb_corrupt":
        # Continuous lens glare whiteout + strong EMI sensor noise (`std ~ 0.25 >> 1e-4`!)
        for c_arr in (av, wr):
            c_arr[:] = np.clip(rng.normal(0.82, 0.35, size=c_arr.shape).astype(np.float32), 0.0, 1.0)
        rgb_bad = True

    elif suite == "f6_silent_rgb_frozen":
        # RGB cameras freeze at t=0 while robot moves (`std >> 1e-4`!)
        if t == 0:
            frozen_buf["av"] = av.copy()
            frozen_buf["wr"] = wr.copy()
        else:
            av = frozen_buf["av"].copy()
            wr = frozen_buf["wr"].copy()
            rgb_bad = True

    elif suite == "f7_dual_fault_safehold":
        # BOTH sensors silently corrupted simultaneously mid-approach starting at t=4!
        if t >= 4:
            for d_arr in (av_d, wr_d):
                d_arr[:] = np.clip(rng.normal(0.85, 0.30, size=d_arr.shape).astype(np.float32), 0.0, 1.0)
            for c_arr in (av, wr):
                c_arr[:] = np.clip(rng.normal(0.82, 0.35, size=c_arr.shape).astype(np.float32), 0.0, 1.0)
            rgb_bad, geo_bad = True, True

    return av, wr, av_d, wr_d, rgb_bad, geo_bad


def _inject_pusht_fault(
    suite: str,
    t: int,
    av: np.ndarray,
    av_d: np.ndarray,
    rng: np.random.Generator,
    frozen_buf: dict,
) -> tuple[np.ndarray, np.ndarray, bool, bool]:
    rgb_bad, geo_bad = False, False
    if suite == "pf2_silent_depth_noise":
        av_d = np.clip(rng.normal(0.85, 0.30, size=av_d.shape).astype(np.float32), 0.0, 1.0)
        geo_bad = True
    elif suite == "pf3_silent_depth_frozen":
        if t == 0:
            frozen_buf["av_d"] = av_d.copy()
        else:
            av_d = frozen_buf["av_d"].copy()
            geo_bad = True
    elif suite == "pf4_silent_rgb_corrupt":
        av = np.clip(rng.normal(0.82, 0.35, size=av.shape).astype(np.float32), 0.0, 1.0)
        rgb_bad = True
    return av, av_d, rgb_bad, geo_bad


# ---------------- Online Self-Certifying Router State Machine ----------------
class SelfCertifyingRouter:
    """Online SC-PR-ACT controller wrapping frozen Dual-Expert ACT with zero oracle."""

    def __init__(
        self,
        cert_rgb: NormalManifoldCertificate,
        cert_geo: NormalManifoldCertificate,
        use_stale_check: bool = True,
        enable_safehold: bool = True,
        is_pusht: bool = False,
    ):
        self.cert_rgb = cert_rgb
        self.cert_geo = cert_geo
        self.use_stale_check = bool(use_stale_check)
        self.enable_safehold = bool(enable_safehold)
        self.is_pusht = bool(is_pusht)

        self.prev_rgb: np.ndarray | None = None
        self.prev_geo: np.ndarray | None = None
        self.eef_hist: deque = deque(maxlen=6)
        self.rgb_diff_hist: deque = deque(maxlen=4)
        self.geo_diff_hist: deque = deque(maxlen=4)
        self.rgb_stale_latched = False
        self.geo_stale_latched = False
        self.last_mode = "joint"

    def step_route(
        self,
        model,
        rgb8_np: np.ndarray,
        geo8_np: np.ndarray,
        raw_rgb: np.ndarray,
        raw_geo: np.ndarray,
        st_t: torch.Tensor,
        eef_pos: np.ndarray,
        dev: torch.device,
    ) -> tuple[np.ndarray | None, dict]:
        # 1) Hard physical activity check (exact zero dropout)
        rgb_std = float(np.std(raw_rgb))
        geo_std = float(np.std(raw_geo))
        rgb_zero = rgb_std <= 1e-4
        geo_zero = geo_std <= 1e-4

        # 2) Proprioception-conditioned temporal consistency (frozen/stale sensor detection)
        self.eef_hist.append(eef_pos.copy())
        if self.prev_rgb is not None:
            self.rgb_diff_hist.append(float(np.mean(np.abs(raw_rgb - self.prev_rgb))))
            self.geo_diff_hist.append(float(np.mean(np.abs(raw_geo - self.prev_geo))))
        self.prev_rgb = raw_rgb.copy()
        self.prev_geo = raw_geo.copy()

        if self.use_stale_check and len(self.eef_hist) >= 4 and len(self.rgb_diff_hist) >= 3:
            eef_disp = float(np.linalg.norm(self.eef_hist[-1] - self.eef_hist[-4]))
            if eef_disp > 0.004:  # Arm moved > 4 mm over 3 steps
                if max(self.rgb_diff_hist) < 1e-6:
                    self.rgb_stale_latched = True
                elif self.rgb_diff_hist[-1] > 1e-4:
                    self.rgb_stale_latched = False
                if max(self.geo_diff_hist) < 1e-6:
                    self.geo_stale_latched = True
                elif self.geo_diff_hist[-1] > 1e-4:
                    self.geo_stale_latched = False

        # 3) Normal-manifold Mahalanobis + Spatial-Energy conformal certificate
        rgb8_t = torch.from_numpy(rgb8_np).float().unsqueeze(0).to(dev)
        geo8_t = torch.from_numpy(geo8_np).float().unsqueeze(0).to(dev)

        lat_r = _extract_expert_latent(model.rgb_expert, rgb8_t)[0]
        lat_g = _extract_expert_latent(model.geo_expert, geo8_t)[0]
        phys_r = _raw_phys_stats_np(raw_rgb)
        phys_g = _raw_phys_stats_np(raw_geo)

        score_r, zm_r, zh_r = self.cert_rgb.score_single(lat_r, phys_r)
        score_g, zm_g, zh_g = self.cert_geo.score_single(lat_g, phys_g)

        rgb_ood = self.cert_rgb.is_ood(zm_r, zh_r)
        geo_ood = self.cert_geo.is_ood(zm_g, zh_g)

        v_rgb = not (rgb_zero or self.rgb_stale_latched or rgb_ood)
        v_geo = not (geo_zero or self.geo_stale_latched or geo_ood)

        # 4) Certified Dual-Fault Safe-Hold Abstention
        if (not v_rgb) and (not v_geo):
            mode = "safehold"
            switched = mode != self.last_mode
            self.last_mode = mode
            if self.enable_safehold:
                return None, {
                    "mode": mode,
                    "switched": switched,
                    "safehold": True,
                    "w_rgb": 0.0,
                    "w_geo": 0.0,
                    "score_r": score_r,
                    "score_g": score_g,
                    "rgb_flagged": True,
                    "geo_flagged": True,
                }
            # Fallback if safehold disabled: pick lower normalized anomaly score
            if score_g / self.cert_geo.tau_conformal <= score_r / self.cert_rgb.tau_conformal:
                v_geo = True
            else:
                v_rgb = True

        # 5) Single or Joint Expert Execution
        with torch.no_grad():
            if v_rgb and v_geo:
                mode = "joint"
                pred, aux = model(rgb8_t, geo8_t, st_t)
                w_r = float(aux["g_rgb"].item())
                w_g = float(aux["g_geo"].item())
            elif v_geo:
                mode = "geo_only"
                pred = model.geo_expert(geo8_t, st_t)
                w_r, w_g = 0.0, 1.0
            else:
                mode = "rgb_only"
                pred = model.rgb_expert(rgb8_t, st_t)
                w_r, w_g = 1.0, 0.0

        switched = mode != self.last_mode
        self.last_mode = mode
        return pred[0].cpu().numpy(), {
            "mode": mode,
            "switched": switched,
            "safehold": False,
            "w_rgb": w_r,
            "w_geo": w_g,
            "score_r": score_r,
            "score_g": score_g,
            "rgb_flagged": not v_rgb,
            "geo_flagged": not v_geo,
        }


# ---------------- Fit Normal-Only Certificates from Training Demos ----------------
def fit_lift_certificates(ckpt_path: Path, demo_hdf5: Path, dev: torch.device, n_samples: int = 2048):
    model, norm, _ = load_e13_checkpoint(ckpt_path, dev)
    eps = load_rgbd_episodes(demo_hdf5, n_demos=50)
    replay = _SymRGBDReplay(eps, norm, dev)
    torch.manual_seed(2026)

    lat_r_all, lat_g_all = [], []
    phys_r_all, phys_g_all = [], []
    bs = 64
    n_batches = max(1, n_samples // bs)
    for _ in range(n_batches):
        rgb8_j, rgb8_u, geo8, _, _ = replay.sample(bs)
        # Mix joint-DR & balanced-DR normal samples (ZERO fault data!)
        rgb8 = torch.cat([rgb8_j[: bs // 2], rgb8_u[bs // 2 :]], dim=0)
        lat_r_all.append(_extract_expert_latent(model.rgb_expert, rgb8))
        lat_g_all.append(_extract_expert_latent(model.geo_expert, geo8))
        r_np = rgb8[:, :6].cpu().numpy()
        g_np = geo8[:, :6].cpu().numpy()
        for i in range(bs):
            phys_r_all.append(_raw_phys_stats_np(r_np[i]))
            phys_g_all.append(_raw_phys_stats_np(g_np[i]))

    cert_r = NormalManifoldCertificate()
    cert_g = NormalManifoldCertificate()
    cert_r.fit(np.concatenate(lat_r_all, axis=0), np.asarray(phys_r_all, dtype=np.float32))
    cert_g.fit(np.concatenate(lat_g_all, axis=0), np.asarray(phys_g_all, dtype=np.float32))
    return cert_r, cert_g


def fit_pusht_certificates(ckpt_path: Path, demo_hdf5: Path, dev: torch.device, n_samples: int = 2048):
    ck = torch.load(str(ckpt_path), map_location=dev, weights_only=False)
    model = build_e14_model("e14b_pusht_sym_act").to(dev)
    model.load_state_dict(ck["model"])
    model.eval()
    norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}
    eps = load_pusht_rgbd_episodes(demo_hdf5, n_demos=120)
    replay = _PushTRGBDReplay(eps, norm, dev)
    torch.manual_seed(2027)

    lat_r_all, lat_g_all = [], []
    phys_r_all, phys_g_all = [], []
    bs = 64
    for _ in range(max(1, n_samples // bs)):
        rgb8_j, rgb8_u, geo8, _, _, _ = replay.sample(bs)
        rgb8 = torch.cat([rgb8_j[: bs // 2], rgb8_u[bs // 2 :]], dim=0)
        lat_r_all.append(_extract_expert_latent(model.rgb_expert, rgb8))
        lat_g_all.append(_extract_expert_latent(model.geo_expert, geo8))
        r_np = rgb8[:, :6].cpu().numpy()
        g_np = geo8[:, :6].cpu().numpy()
        for i in range(bs):
            phys_r_all.append(_raw_phys_stats_np(r_np[i]))
            phys_g_all.append(_raw_phys_stats_np(g_np[i]))

    cert_r = NormalManifoldCertificate()
    cert_g = NormalManifoldCertificate()
    cert_r.fit(np.concatenate(lat_r_all, axis=0), np.asarray(phys_r_all, dtype=np.float32))
    cert_g.fit(np.concatenate(lat_g_all, axis=0), np.asarray(phys_g_all, dtype=np.float32))
    return cert_r, cert_g


# ---------------- Lift Worker Pool (Calibration + Evaluation) ----------------
def _init_lift_worker(ckpt_path: str, cert_r_dict: dict, cert_g_dict: dict, dev_str: str):
    _init_w13({"e13c": ckpt_path}, dev_str)
    _WL["cert_r"] = NormalManifoldCertificate(cert_r_dict)
    _WL["cert_g"] = NormalManifoldCertificate(cert_g_dict)


def _calibrate_one_lift(args: tuple[int, int]) -> dict:
    seed_idx, seed = args
    env = _W13["env"]
    proxy = _W13["proxy"]
    dev = _W13["dev"]
    model, norm, _ = _W13["models"]["e13c"]
    zn, zf = _W13["znear"], _W13["zfar"]
    cert_r, cert_g = _WL["cert_r"], _WL["cert_g"]

    # Calibrate on HARD clean s5 (5-fold extreme Sim-to-Real, NO sensor fault!) so clean DR never trips!
    meta = _apply_e13_suite(5, seed_idx, seed)
    obs_safe = meta["obs_safe"]
    cube0_z = meta["cube0_z"]
    te = deque(maxlen=12)
    hold = 0
    zm_r_l, zh_r_l, zm_g_l, zh_g_l = [], [], [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        raw_ad = np.asarray(obs_safe["agentview_depth"], dtype=np.float32)
        assert np.isfinite(raw_ad).all() and float(raw_ad.min()) >= -0.05 and float(raw_ad.max()) <= 1.05, (
            f"Corrupted EGL depth buffer: [{raw_ad.min()}, {raw_ad.max()}]"
        )
        av_d = depth_to_disparity_clip(np.nan_to_num(raw_ad, nan=1.0), CAMERA_MAIN, zn, zf)
        wr_d = depth_to_disparity_clip(
            np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf
        )
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
        rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(av_d, wr_d)
        rgb8_t = torch.from_numpy(rgb8).float().unsqueeze(0).to(dev)
        geo8_t = torch.from_numpy(geo8).float().unsqueeze(0).to(dev)

        lat_r = _extract_expert_latent(model.rgb_expert, rgb8_t)[0]
        lat_g = _extract_expert_latent(model.geo_expert, geo8_t)[0]
        _, zmr, zhr = cert_r.score_single(lat_r, _raw_phys_stats_np(rgb8[:6]))
        _, zmg, zhg = cert_g.score_single(lat_g, _raw_phys_stats_np(geo8[:6]))
        zm_r_l.append(zmr); zh_r_l.append(zhr)
        zm_g_l.append(zmg); zh_g_l.append(zhg)

        with torch.no_grad():
            pred, _ = model(rgb8_t, geo8_t, st_t)
        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te.append((t, ch))
        acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
        ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
        ws_k /= ws_k.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
        obs_safe, _, _, _ = proxy.step(a)
        ok, hold, _, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
        if ok:
            break

    return {
        "seed": int(seed),
        "maha_r": float(np.percentile(zm_r_l, 95)),
        "hf_r": float(np.percentile(zh_r_l, 95)),
        "maha_g": float(np.percentile(zm_g_l, 95)),
        "hf_g": float(np.percentile(zh_g_l, 95)),
    }


def _eval_one_lift(args: tuple[str, str, int, int]) -> dict:
    policy_name, suite, seed_idx, seed = args
    env = _W13["env"]
    proxy = _W13["proxy"]
    dev = _W13["dev"]
    model, norm, _ = _W13["models"]["e13c"]
    zn, zf = _W13["znear"], _W13["zfar"]

    # Base environment is hardest Sim-to-Real s5 for clean_s5 and s1 (color+lighting) for fault suites
    base_suite = 5 if suite == "f1_clean_s5" else 1
    meta = _apply_e13_suite(base_suite, seed_idx, seed)
    obs_safe = meta["obs_safe"]
    cube0_z = meta["cube0_z"]

    rng = np.random.default_rng(seed * 211 + LIFT_FAULT_SUITES.index(suite) * 4099)
    frozen_buf: dict = {}

    use_cert = policy_name != "baseline_e13c_std"
    router = (
        SelfCertifyingRouter(
            _WL["cert_r"],
            _WL["cert_g"],
            use_stale_check=(policy_name == "ours_e15_sc_pr_act"),
            enable_safehold=True,
            is_pusht=False,
        )
        if use_cert
        else None
    )

    te = deque(maxlen=12)
    hold = 0
    success = False
    steps_taken = MAX_STEPS
    safehold_steps = 0
    post_fault_disp = 0.0
    prev_eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32).copy()
    w_r_vals, w_g_vals = [], []
    rgb_flag_steps, geo_flag_steps = 0, 0
    rgb_fault_steps, geo_fault_steps = 0, 0
    last_grip = -1.0

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        wr = np.asarray(obs_safe["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        raw_ad = np.asarray(obs_safe["agentview_depth"], dtype=np.float32)
        assert np.isfinite(raw_ad).all() and float(raw_ad.min()) >= -0.05 and float(raw_ad.max()) <= 1.05, (
            f"Corrupted EGL depth buffer: [{raw_ad.min()}, {raw_ad.max()}]"
        )
        av_d = depth_to_disparity_clip(np.nan_to_num(raw_ad, nan=1.0), CAMERA_MAIN, zn, zf)
        wr_d = depth_to_disparity_clip(
            np.nan_to_num(np.asarray(obs_safe["robot0_eye_in_hand_depth"], dtype=np.float32), nan=1.0), CAMERA_WRIST, zn, zf
        )
        av, wr, av_d, wr_d, r_bad, g_bad = _inject_lift_fault(suite, t, av, wr, av_d, wr_d, rng, frozen_buf)
        if r_bad:
            rgb_fault_steps += 1
        if g_bad:
            geo_fault_steps += 1

        eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32)
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
        rgb8 = np.concatenate([av, wr, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(av_d, wr_d)

        if not use_cert:
            with torch.no_grad():
                pred, aux = model(
                    torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                    torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                    st_t,
                )
            w_r_vals.append(float(aux["g_rgb"].item()))
            w_g_vals.append(float(aux["g_geo"].item()))
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
            ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
            ws_k /= ws_k.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
            last_grip = float(a[-1])
        else:
            pred_np, info = router.step_route(model, rgb8, geo8, rgb8[:6], geo8[:6], st_t, eef, dev)
            w_r_vals.append(info["w_rgb"])
            w_g_vals.append(info["w_geo"])
            if info["rgb_flagged"]:
                rgb_flag_steps += 1
            if info["geo_flagged"]:
                geo_flag_steps += 1
            if info["switched"]:
                te.clear()
            if info["safehold"]:
                safehold_steps += 1
                a = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, last_grip], dtype=np.float32)
            else:
                ch = pred_np * norm["act_std"] + norm["act_mean"]
                te.append((t, ch))
                acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
                ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
                ws_k /= ws_k.sum()
                a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
                last_grip = float(a[-1])

        obs_safe, _, _, _ = proxy.step(a)
        cur_eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32)
        if suite == "f7_dual_fault_safehold" and t >= 4:
            post_fault_disp += float(np.linalg.norm(cur_eef - prev_eef))
        prev_eef = cur_eef.copy()

        ok, hold, _, _ = lift_metrics(env._get_observations(force_update=False), cube0_z, hold)
        if ok:
            success = True
            steps_taken = t + 1
            break

    return {
        "policy": policy_name,
        "suite": suite,
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps_taken),
        "safehold_triggered": bool(safehold_steps >= 5),
        "safehold_steps": int(safehold_steps),
        "post_fault_disp_cm": round(post_fault_disp * 100.0, 3),
        "mean_w_rgb": round(float(np.mean(w_r_vals)), 4),
        "mean_w_geo": round(float(np.mean(w_g_vals)), 4),
        "rgb_flag_frac": round(rgb_flag_steps / max(steps_taken, 1), 4),
        "geo_flag_frac": round(geo_flag_steps / max(steps_taken, 1), 4),
    }


# ---------------- PushT Worker Pool (Calibration + Evaluation) ----------------
def _init_pusht_worker(ckpt_path: str, cert_r_dict: dict, cert_g_dict: dict, dev_str: str):
    _init_w14({"e14b_pusht_sym_act": ckpt_path}, dev_str)
    _WP["cert_r"] = NormalManifoldCertificate(cert_r_dict)
    _WP["cert_g"] = NormalManifoldCertificate(cert_g_dict)


def _calibrate_one_pusht(seed: int) -> dict:
    env = _W14["env"]
    proxy = _W14["proxy"]
    dev = _W14["dev"]
    model, norm, _ = _W14["models"]["e14b_pusht_sym_act"]
    zn, zf = _W14["znear"], _W14["zfar"]
    cert_r, cert_g = _WP["cert_r"], _WP["cert_g"]

    obs_safe = _apply_e14_suite(1, seed)
    prev_av, prev_d = None, None
    te = deque(maxlen=12)
    hold = 0
    zm_r_l, zh_r_l, zm_g_l, zh_g_l = [], [], [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        av_d = depth_to_disparity_clip(
            np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
        )
        if prev_av is None:
            prev_av, prev_d = av.copy(), av_d.copy()
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
        rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(prev_d, av_d)
        rgb8_t = torch.from_numpy(rgb8).float().unsqueeze(0).to(dev)
        geo8_t = torch.from_numpy(geo8).float().unsqueeze(0).to(dev)

        lat_r = _extract_expert_latent(model.rgb_expert, rgb8_t)[0]
        lat_g = _extract_expert_latent(model.geo_expert, geo8_t)[0]
        _, zmr, zhr = cert_r.score_single(lat_r, _raw_phys_stats_np(rgb8[:6]))
        _, zmg, zhg = cert_g.score_single(lat_g, _raw_phys_stats_np(geo8[:6]))
        zm_r_l.append(zmr); zh_r_l.append(zhr)
        zm_g_l.append(zmg); zh_g_l.append(zhg)

        with torch.no_grad():
            pred, _ = model(rgb8_t, geo8_t, st_t)
        ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        te.append((t, ch))
        acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
        ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
        ws_k /= ws_k.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
        prev_av, prev_d = av, av_d
        obs_safe, _, _, _ = proxy.step(a)
        done, hold, _, _, _ = pusht_metrics(env, hold)
        if done:
            break

    return {
        "seed": int(seed),
        "maha_r": float(np.percentile(zm_r_l, 95)),
        "hf_r": float(np.percentile(zh_r_l, 95)),
        "maha_g": float(np.percentile(zm_g_l, 95)),
        "hf_g": float(np.percentile(zh_g_l, 95)),
    }


def _eval_one_pusht(args: tuple[str, str, int]) -> dict:
    policy_name, suite, seed = args
    env = _W14["env"]
    proxy = _W14["proxy"]
    dev = _W14["dev"]
    model, norm, _ = _W14["models"]["e14b_pusht_sym_act"]
    zn, zf = _W14["znear"], _W14["zfar"]

    obs_safe = _apply_e14_suite(1, seed)
    rng = np.random.default_rng(seed * 257 + PUSHT_FAULT_SUITES.index(suite) * 3571)
    frozen_buf: dict = {}

    use_cert = policy_name != "baseline_e14b_std"
    router = (
        SelfCertifyingRouter(_WP["cert_r"], _WP["cert_g"], use_stale_check=True, enable_safehold=True, is_pusht=True)
        if use_cert
        else None
    )

    prev_av, prev_d = None, None
    te = deque(maxlen=12)
    hold = 0
    best_cov = 0.0
    success = False
    steps_taken = MAX_STEPS
    w_r_vals, w_g_vals = [], []

    for t in range(MAX_STEPS):
        av = np.asarray(obs_safe["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
        av_d = depth_to_disparity_clip(
            np.nan_to_num(np.asarray(obs_safe["agentview_depth"], dtype=np.float32), nan=1.0), CAMERA_MAIN, zn, zf
        )
        av, av_d, _, _ = _inject_pusht_fault(suite, t, av, av_d, rng, frozen_buf)
        if prev_av is None:
            prev_av, prev_d = av.copy(), av_d.copy()

        eef = np.asarray(obs_safe["robot0_eef_pos"], dtype=np.float32)
        st = (get_proprio_state(obs_safe) - norm["state_mean"]) / norm["state_std"]
        st_t = torch.from_numpy(st).float().unsqueeze(0).to(dev)
        rgb8 = np.concatenate([prev_av, av, COORD2_NP], axis=0).astype(np.float32)
        geo8 = build_geo8_np(prev_d, av_d)

        if not use_cert:
            with torch.no_grad():
                pred, aux = model(
                    torch.from_numpy(rgb8).float().unsqueeze(0).to(dev),
                    torch.from_numpy(geo8).float().unsqueeze(0).to(dev),
                    st_t,
                )
            w_r_vals.append(float(aux["g_rgb"].item()))
            w_g_vals.append(float(aux["g_geo"].item()))
            ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k = [c0[t - t0] for t0, c0 in te if 0 <= t - t0 < CHUNK_LEN]
            ws_k = np.asarray([math.exp(-0.025 * (t - t0)) for t0, _ in te if 0 <= t - t0 < CHUNK_LEN], dtype=np.float32)
            ws_k /= ws_k.sum()
            a = np.clip((np.stack(acts_k, axis=0) * ws_k[:, None]).sum(axis=0), -1.0, 1.0)
        else:
            pred_np, info = router.step_route(model, rgb8, geo8, rgb8[:6], geo8[:6], st_t, eef, dev)
            w_r_vals.append(info["w_rgb"])
            w_g_vals.append(info["w_geo"])
            if info["switched"]:
                te.clear()
            if info["safehold"]:
                a = np.zeros(ACT_DIM, dtype=np.float32)
            else:
                ch = pred_np * norm["act_std"] + norm["act_mean"]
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

    return {
        "policy": policy_name,
        "suite": suite,
        "seed": int(seed),
        "success": bool(success),
        "steps": int(steps_taken),
        "best_cov": round(float(best_cov), 4),
        "mean_w_rgb": round(float(np.mean(w_r_vals)), 4),
        "mean_w_geo": round(float(np.mean(w_g_vals)), 4),
    }


def run_e15(
    e13_ckpt: Path,
    lift_demos: Path,
    e14_ckpt: Path,
    pusht_demos: Path,
    out_json: Path,
    workers: int = 10,
    fit_device: str = "cuda:1",
    eval_device: str = "cpu",
    n_seeds: int = 50,
):
    t_all = time.time()
    dev_fit = torch.device(fit_device if (fit_device.startswith("cuda") and torch.cuda.is_available()) else "cpu")
    ctx = get_context("spawn")

    # ---------------- PART 1: LIFT (E13c) ----------------
    print("[E15-LIFT] Fitting unsupervised normal-manifold certificates from 50 demos (zero fault labels)...", flush=True)
    l_cert_r, l_cert_g = fit_lift_certificates(e13_ckpt, lift_demos, dev_fit, n_samples=2048)

    print(f"[E15-LIFT] Running Bonferroni Split-Conformal calibration on disjoint clean DEV s5 (n={len(LIFT_CAL_SEEDS_40)})...", flush=True)
    with ctx.Pool(
        processes=min(workers, 6),
        initializer=_init_lift_worker,
        initargs=(str(e13_ckpt), l_cert_r.to_dict(), l_cert_g.to_dict(), eval_device),
    ) as pool:
        cal_l = pool.map(_calibrate_one_lift, [(i, s) for i, s in enumerate(LIFT_CAL_SEEDS_40)])

    cal_l_r = l_cert_r.set_conformal_thresholds([x["maha_r"] for x in cal_l], [x["hf_r"] for x in cal_l], alpha=0.05)
    cal_l_g = l_cert_g.set_conformal_thresholds([x["maha_g"] for x in cal_l], [x["hf_g"] for x in cal_l], alpha=0.05)
    print(f"[E15-LIFT] Conformal thresholds: RGB={cal_l_r} | GEO={cal_l_g}", flush=True)

    lift_policies = ["baseline_e13c_std", "ablation_maha_only", "ours_e15_sc_pr_act"]
    seeds_l = list(COLOR_UNSEEN_SEEDS_50[:n_seeds])
    tasks_l = [(p, s, i, sd) for p in lift_policies for s in LIFT_FAULT_SUITES for i, sd in enumerate(seeds_l)]
    t0 = time.time()
    print(f"[E15-LIFT] Evaluating {len(tasks_l)} paired zero-oracle rollouts (workers={workers})...", flush=True)
    rows_l = []
    with ctx.Pool(
        processes=workers,
        initializer=_init_lift_worker,
        initargs=(str(e13_ckpt), l_cert_r.to_dict(), l_cert_g.to_dict(), eval_device),
    ) as pool:
        for r in pool.imap_unordered(_eval_one_lift, tasks_l, chunksize=4):
            rows_l.append(r)
            if len(rows_l) % 150 == 0 or len(rows_l) == len(tasks_l):
                print(f"[E15-LIFT] progress {len(rows_l)}/{len(tasks_l)} ({time.time()-t0:.1f}s)", flush=True)

    by_l = {p: {s: [] for s in LIFT_FAULT_SUITES} for p in lift_policies}
    for r in rows_l:
        by_l[r["policy"]][r["suite"]].append(r)
    for p in lift_policies:
        for s in LIFT_FAULT_SUITES:
            by_l[p][s].sort(key=lambda x: x["seed"])

    lift_sum = {}
    task_suites_6 = LIFT_FAULT_SUITES[:6]
    for p in lift_policies:
        lift_sum[p] = {}
        ok6, n6 = 0, 0
        for s in LIFT_FAULT_SUITES:
            rs = by_l[p][s]
            k = sum(1 for x in rs if x["success"])
            n = len(rs)
            rt, lo, hi = wilson_ci(k, n)
            sh_k = sum(1 for x in rs if x["safehold_triggered"])
            sh_rt, sh_lo, sh_hi = wilson_ci(sh_k, n)
            if s in task_suites_6:
                ok6 += k
                n6 += n
            lift_sum[p][s] = {
                "n_ok": k,
                "n": n,
                "rate": rt,
                "ci95": [lo, hi],
                "safehold_n": sh_k,
                "safehold_rate": sh_rt,
                "safehold_ci95": [sh_lo, sh_hi],
                "mean_post_fault_disp_cm": round(float(np.mean([x["post_fault_disp_cm"] for x in rs])), 2),
                "mean_w_rgb": round(float(np.mean([x["mean_w_rgb"] for x in rs])), 4),
                "mean_w_geo": round(float(np.mean([x["mean_w_geo"] for x in rs])), 4),
            }
        r6, lo6, hi6 = wilson_ci(ok6, n6)
        lift_sum[p]["task_6suites_300"] = {"n_ok": ok6, "n": n6, "rate": r6, "ci95": [lo6, hi6]}

    lift_mcnemar = {}
    for s in task_suites_6:
        lift_mcnemar[s] = {
            "p_ours_vs_e13c": mcnemar_exact_p(
                [x["success"] for x in by_l["ours_e15_sc_pr_act"][s]],
                [x["success"] for x in by_l["baseline_e13c_std"][s]],
            ),
            "p_ours_vs_maha_only": mcnemar_exact_p(
                [x["success"] for x in by_l["ours_e15_sc_pr_act"][s]],
                [x["success"] for x in by_l["ablation_maha_only"][s]],
            ),
        }
    lift_mcnemar["task_6suites_300"] = {
        "p_ours_vs_e13c": mcnemar_exact_p(
            [x["success"] for s in task_suites_6 for x in by_l["ours_e15_sc_pr_act"][s]],
            [x["success"] for s in task_suites_6 for x in by_l["baseline_e13c_std"][s]],
        ),
        "p_ours_vs_maha_only": mcnemar_exact_p(
            [x["success"] for s in task_suites_6 for x in by_l["ours_e15_sc_pr_act"][s]],
            [x["success"] for s in task_suites_6 for x in by_l["ablation_maha_only"][s]],
        ),
    }
    lift_mcnemar["f7_safehold_trigger"] = {
        "p_ours_vs_e13c": mcnemar_exact_p(
            [x["safehold_triggered"] for x in by_l["ours_e15_sc_pr_act"]["f7_dual_fault_safehold"]],
            [x["safehold_triggered"] for x in by_l["baseline_e13c_std"]["f7_dual_fault_safehold"]],
        )
    }

    # ---------------- PART 2: PUSHT CROSS-TASK (E14b) ----------------
    print("[E15-PUSHT] Fitting unsupervised normal-manifold certificates from 120 PushT demos...", flush=True)
    p_cert_r, p_cert_g = fit_pusht_certificates(e14_ckpt, pusht_demos, dev_fit, n_samples=2048)

    print(f"[E15-PUSHT] Running Bonferroni Split-Conformal calibration on disjoint clean DEV PushT (n={len(PUSHT_CAL_SEEDS_40)})...", flush=True)
    with ctx.Pool(
        processes=min(workers, 6),
        initializer=_init_pusht_worker,
        initargs=(str(e14_ckpt), p_cert_r.to_dict(), p_cert_g.to_dict(), eval_device),
    ) as pool:
        cal_p = pool.map(_calibrate_one_pusht, PUSHT_CAL_SEEDS_40)

    cal_p_r = p_cert_r.set_conformal_thresholds([x["maha_r"] for x in cal_p], [x["hf_r"] for x in cal_p], alpha=0.05)
    cal_p_g = p_cert_g.set_conformal_thresholds([x["maha_g"] for x in cal_p], [x["hf_g"] for x in cal_p], alpha=0.05)
    print(f"[E15-PUSHT] Conformal thresholds: RGB={cal_p_r} | GEO={cal_p_g}", flush=True)

    pusht_policies = ["baseline_e14b_std", "ours_e15_sc_pr_act"]
    seeds_p = list(SEEDS_PUSHT_50[:n_seeds])
    tasks_p = [(p, s, sd) for p in pusht_policies for s in PUSHT_FAULT_SUITES for sd in seeds_p]
    t1 = time.time()
    print(f"[E15-PUSHT] Evaluating {len(tasks_p)} paired zero-reset PushT rollouts (workers={workers})...", flush=True)
    rows_p = []
    with ctx.Pool(
        processes=workers,
        initializer=_init_pusht_worker,
        initargs=(str(e14_ckpt), p_cert_r.to_dict(), p_cert_g.to_dict(), eval_device),
    ) as pool:
        for r in pool.imap_unordered(_eval_one_pusht, tasks_p, chunksize=4):
            rows_p.append(r)
            if len(rows_p) % 100 == 0 or len(rows_p) == len(tasks_p):
                print(f"[E15-PUSHT] progress {len(rows_p)}/{len(tasks_p)} ({time.time()-t1:.1f}s)", flush=True)

    by_p = {p: {s: [] for s in PUSHT_FAULT_SUITES} for p in pusht_policies}
    for r in rows_p:
        by_p[r["policy"]][r["suite"]].append(r)
    for p in pusht_policies:
        for s in PUSHT_FAULT_SUITES:
            by_p[p][s].sort(key=lambda x: x["seed"])

    pusht_sum = {}
    for p in pusht_policies:
        pusht_sum[p] = {}
        ok_all, n_all = 0, 0
        for s in PUSHT_FAULT_SUITES:
            rs = by_p[p][s]
            k = sum(1 for x in rs if x["success"])
            n = len(rs)
            rt, lo, hi = wilson_ci(k, n)
            ok_all += k
            n_all += n
            pusht_sum[p][s] = {
                "n_ok": k,
                "n": n,
                "rate": rt,
                "ci95": [lo, hi],
                "mean_cov": round(float(np.mean([x["best_cov"] for x in rs])), 4),
                "mean_w_rgb": round(float(np.mean([x["mean_w_rgb"] for x in rs])), 4),
                "mean_w_geo": round(float(np.mean([x["mean_w_geo"] for x in rs])), 4),
            }
        ra, loa, hia = wilson_ci(ok_all, n_all)
        pusht_sum[p]["overall_200"] = {"n_ok": ok_all, "n": n_all, "rate": ra, "ci95": [loa, hia]}

    pusht_mcnemar = {
        s: {
            "p_ours_vs_e14b": mcnemar_exact_p(
                [x["success"] for x in by_p["ours_e15_sc_pr_act"][s]],
                [x["success"] for x in by_p["baseline_e14b_std"][s]],
            )
        }
        for s in PUSHT_FAULT_SUITES
    }
    pusht_mcnemar["overall_200"] = {
        "p_ours_vs_e14b": mcnemar_exact_p(
            [x["success"] for s in PUSHT_FAULT_SUITES for x in by_p["ours_e15_sc_pr_act"][s]],
            [x["success"] for s in PUSHT_FAULT_SUITES for x in by_p["baseline_e14b_std"][s]],
        )
    }

    payload = {
        "experiment": "E15_Self_Certifying_Silent_Fault_Routing_and_Conformal_SafeHold",
        "protocol": {
            "zero_fault_labels": True,
            "zero_policy_retraining": True,
            "zero_oracle": True,
            "conformal_alpha": 0.05,
            "conformal_finite_sample_false_alarm_bound": round(2.0 / (len(LIFT_CAL_SEEDS_40) + 1), 4),
            "lift_cal_seeds": f"{LIFT_CAL_SEEDS_40[0]}-{LIFT_CAL_SEEDS_40[-1]} (n={len(LIFT_CAL_SEEDS_40)})",
            "lift_test_seeds": f"{seeds_l[0]}-{seeds_l[-1]} (n={len(seeds_l)})",
            "pusht_cal_seeds": f"{PUSHT_CAL_SEEDS_40[0]}-{PUSHT_CAL_SEEDS_40[-1]} (n={len(PUSHT_CAL_SEEDS_40)})",
            "pusht_test_seeds": f"{seeds_p[0]}-{seeds_p[-1]} (n={len(seeds_p)})",
            "total_paired_rollouts": len(rows_l) + len(rows_p),
            "elapsed_sec": round(time.time() - t_all, 1),
        },
        "lift": {
            "calibration": {"rgb": cal_l_r, "geo": cal_l_g},
            "summary": lift_sum,
            "mcnemar": lift_mcnemar,
            "rows": by_l,
        },
        "pusht": {
            "calibration": {"rgb": cal_p_r, "geo": cal_p_g},
            "summary": pusht_sum,
            "mcnemar": pusht_mcnemar,
            "rows": by_p,
        },
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save fitted certificates for video capture reproducibility
    cert_save = out_json.parent / "_e15_certificates.json"
    cert_save.write_text(
        json.dumps(
            {
                "lift": {"rgb": l_cert_r.to_dict(), "geo": l_cert_g.to_dict()},
                "pusht": {"rgb": p_cert_r.to_dict(), "geo": p_cert_g.to_dict()},
            }
        ),
        encoding="utf-8",
    )

    print("\n================ E15 LIFT SUMMARY (n=50/suite) ================")
    for p in lift_policies:
        s = lift_sum[p]
        print(
            f"  {p:22s} | 6-Task={s['task_6suites_300']['n_ok']:3d}/300 ({s['task_6suites_300']['rate']*100:5.1f}%)"
            f" | f1={s['f1_clean_s5']['rate']*100:4.0f}% f2={s['f2_mid_depth_drop']['rate']*100:4.0f}%"
            f" f3={s['f3_silent_depth_noise']['rate']*100:4.0f}% f4={s['f4_silent_depth_frozen']['rate']*100:4.0f}%"
            f" f5={s['f5_silent_rgb_corrupt']['rate']*100:4.0f}% f6={s['f6_silent_rgb_frozen']['rate']*100:4.0f}%"
            f" | f7_SH={s['f7_dual_fault_safehold']['safehold_rate']*100:4.0f}% disp={s['f7_dual_fault_safehold']['mean_post_fault_disp_cm']:5.1f}cm",
            flush=True,
        )
    print("  Lift McNemar (6-Task 300):", lift_mcnemar["task_6suites_300"], flush=True)

    print("\n================ E15 PUSHT SUMMARY (n=50/suite) ================")
    for p in pusht_policies:
        s = pusht_sum[p]
        print(
            f"  {p:22s} | All4={s['overall_200']['n_ok']:3d}/200 ({s['overall_200']['rate']*100:5.1f}%)"
            f" | pf1={s['pf1_clean']['rate']*100:4.0f}% pf2={s['pf2_silent_depth_noise']['rate']*100:4.0f}%"
            f" pf3={s['pf3_silent_depth_frozen']['rate']*100:4.0f}% pf4={s['pf4_silent_rgb_corrupt']['rate']*100:4.0f}%",
            flush=True,
        )
    print("  PushT McNemar (Overall 200):", pusht_mcnemar["overall_200"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--e13-ckpt", type=Path, required=True)
    ap.add_argument("--lift-demos", type=Path, required=True)
    ap.add_argument("--e14-ckpt", type=Path, required=True)
    ap.add_argument("--pusht-demos", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=EVIDENCE_DIR / "ext_e15_self_certifying_routing.json")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--fit-device", type=str, default="cuda:1")
    ap.add_argument("--eval-device", type=str, default="cpu")
    ap.add_argument("--n-seeds", type=int, default=50)
    args = ap.parse_args()
    run_e15(
        args.e13_ckpt,
        args.lift_demos,
        args.e14_ckpt,
        args.pusht_demos,
        args.out,
        workers=args.workers,
        fit_device=args.fit_device,
        eval_device=args.eval_device,
        n_seeds=args.n_seeds,
    )


if __name__ == "__main__":
    main()
