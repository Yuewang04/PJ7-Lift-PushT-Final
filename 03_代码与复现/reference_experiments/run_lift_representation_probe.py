#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 81B: Mechanistic Representation Probe & GPU Latency/Params Profiling for 7 Lift Architectures.

1. GPU Efficiency Profiling: exact parameter count, single-call latency, amortized per-step latency
   (accounting for exec_steps=4 chunk execution in Diffusion DDIM-10 and Flow Matching ODE-6), and Control Hz.
2. Frozen Visual Encoder 3D Cube Localization Linear Probe (Dual Trace-Normalized Ridge Regression):
   - Collects 400 unseen frames (100 Red, 100 Blue, 100 Green, 100 Yellow) from disjoint seeds 9650-9669.
   - Fits linear probe ONLY on 80 Native Red frames to predict ground-truth 3D cube_pos (x, y, z).
   - Evaluates 3D Euclidean localization error (mm) on 20 held-out Native Red + 300 OOD colors (Blue/Green/Yellow).
   - Computes color-shift localization degradation & Pearson correlation with closed-loop 4-color success.
"""
import json
import os
import sys
import time

import numpy as np
import torch

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

ROOT = os.environ.get("PJ7_DATA_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _compat  # noqa: F401
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v4xx"))

from common import CAM_SIZE, CONTROL_FREQ, HORIZON, ROBOT, get_state, set_seed  # noqa: E402
from run_lift_arch_benchmark import (  # noqa: E402
    COLOR_MAP,
    R80_CKPT,
    _COORD2_NP,
    _set_cube_color,
    build_model,
)

OUT_DIR = os.path.join(ROOT, "results", "redo_v81")
STEPS = 12000

ARCH_SPECS = [
    ("bc_spatial_mlp", "BC-SpatialMLP (2016/21)", "Feedforward", os.path.join(OUT_DIR, f"lift_arch_bc_spatial_mlp_s1111_step{STEPS}.pt")),
    ("bc_lstm_gmm", "BC-LSTM-GMM (CoRL 2021)", "Recurrent GMM", os.path.join(OUT_DIR, f"lift_arch_bc_lstm_gmm_s1111_step{STEPS}.pt")),
    ("vit_act", "ViT-ACT (Patch 12x12)", "ViT + CVAE", os.path.join(OUT_DIR, f"lift_arch_vit_act_s1111_step{STEPS}.pt")),
    ("resnet18_act", "ResNet18-ACT (RSS 2023)", "ResNet18 + CVAE", os.path.join(OUT_DIR, f"lift_arch_resnet18_act_s1111_step{STEPS}.pt")),
    ("diffusion_unet", "Diffusion Policy (RSS 2023)", "DDIM-10 UNet", os.path.join(OUT_DIR, f"lift_arch_diffusion_unet_s1111_step{STEPS}.pt")),
    ("flow_matching", "Flow Matching (CFM ODE-6)", "OT-CFM UNet", os.path.join(OUT_DIR, f"lift_arch_flow_matching_s1111_step{STEPS}.pt")),
    ("coordconv_act_v3", "CoordConv-ACT v3 (Ours R80)", "Coord8 + CVAE", R80_CKPT),
]


def collect_probe_frames(egl_gpu=0):
    import robosuite as suite
    env = suite.make(
        env_name="Lift", robots=[ROBOT],
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=CAM_SIZE, camera_widths=CAM_SIZE, render_gpu_device_id=int(egl_gpu),
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True, reward_shaping=False,
    )
    rng = np.random.default_rng(9650)
    data = {}
    probe_seeds = list(range(9650, 9670))  # 20 disjoint seeds x 5 random steps = 100 frames per color

    for color, rgba in COLOR_MAP.items():
        imgs6, states, cube_xyz = [], [], []
        for s in probe_seeds:
            set_seed(env, s)
            obs = env.reset()
            if rgba is not None:
                _set_cube_color(env, rgba)
                obs = env._get_observations(force_update=True)
            for k in range(5):
                av = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
                wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
                imgs6.append(np.concatenate([av, wr], axis=0))
                states.append(get_state(obs))
                cube_xyz.append(np.asarray(obs["cube_pos"], dtype=np.float32).copy())
                if k < 4:
                    a = rng.uniform(-0.35, 0.35, size=7).astype(np.float32)
                    a[6] = -1.0
                    obs, _, _, _ = env.step(a)
        data[color] = {
            "imgs6": np.stack(imgs6, axis=0),     # (100, 6, 84, 84)
            "states": np.stack(states, axis=0),   # (100, 16)
            "cube_pos": np.stack(cube_xyz, axis=0),  # (100, 3)
        }
    env.close()
    print(f"[ProbeData] Collected {len(probe_seeds)*5} frames/color x {len(data)} colors", flush=True)
    return data


@torch.no_grad()
def extract_visual_features(arch, model, imgs6_np, device):
    im6_t = torch.from_numpy(imgs6_np).float().to(device)
    B = im6_t.shape[0]
    c2 = torch.from_numpy(_COORD2_NP).to(device).unsqueeze(0).expand(B, -1, -1, -1)
    im8_t = torch.cat([im6_t, c2], dim=1)

    if arch in ("bc_spatial_mlp", "bc_lstm_gmm"):
        feat = model.encode_visual(im6_t)
    elif arch in ("diffusion_unet", "flow_matching"):
        feat = model.encode_visual(im8_t)
    elif arch == "resnet18_act":
        feat = (model.encode_visual(im6_t) + model.img_pos).reshape(B, -1)
    elif arch == "vit_act":
        cams = torch.cat([im6_t[:, :3], im6_t[:, 3:]], dim=0)
        p = model.patch_embed(cams).flatten(2).transpose(1, 2).reshape(2, B, 49, -1)
        p = (p + model.cam_emb.reshape(2, 1, 1, -1)).transpose(0, 1).reshape(B, 98, -1)
        v = model.vit_norm(model.vit_enc(p + model.vit_pos))
        # Downsample 98 tokens spatially to keep representation compact (mean over 7 width cols -> 14 tokens)
        feat = v.reshape(B, 14, 7, -1).mean(dim=2).reshape(B, -1)
    elif arch == "coordconv_act_v3":
        f = model.backbone(im8_t).flatten(2).transpose(1, 2)
        tok = model.img_proj(f) + model.img_pos[:, :f.shape[1]]
        feat = tok.reshape(B, -1)
    else:
        raise ValueError(arch)
    return feat.cpu().numpy().astype(np.float64)


def dual_ridge_probe(X_tr, Y_tr, X_eval, alpha_frac=0.05):
    """Dimension-invariant dual Ridge regression: fits purely on Native Red training frames."""
    mu_x = X_tr.mean(axis=0, keepdims=True)
    sd_x = np.maximum(X_tr.std(axis=0, keepdims=True), 1e-4)
    X_tr_n = (X_tr - mu_x) / sd_x
    X_ev_n = (X_eval - mu_x) / sd_x

    mu_y = Y_tr.mean(axis=0, keepdims=True)
    Y_tr_c = Y_tr - mu_y

    N = X_tr_n.shape[0]
    K = X_tr_n @ X_tr_n.T  # (N, N)
    lam = alpha_frac * (np.trace(K) / max(N, 1))
    dual_w = np.linalg.solve(K + lam * np.eye(N), Y_tr_c)
    pred = (X_ev_n @ X_tr_n.T) @ dual_w + mu_y
    return pred


@torch.no_grad()
def profile_latency_and_params(arch, model, norm, device):
    model.eval()
    n_params = int(sum(p.numel() for p in model.parameters()))
    use_coord = arch in ("diffusion_unet", "flow_matching", "coordconv_act_v3")
    c = 8 if use_coord else 6
    im = torch.rand(1, c, CAM_SIZE, CAM_SIZE, device=device)
    st = torch.zeros(1, 16, device=device)
    gen = torch.Generator(device=device)
    gen.manual_seed(1111)

    def _step():
        if arch == "bc_spatial_mlp":
            _ = model(im, st)
        elif arch == "bc_lstm_gmm":
            _ = model(im.unsqueeze(1), st.unsqueeze(1))
        elif arch in ("resnet18_act", "vit_act", "coordconv_act_v3"):
            _ = model(im, st, training=False)
        elif arch == "diffusion_unet":
            _ = model.sample(im, st, ddim_steps=10, gen=gen)
        elif arch == "flow_matching":
            _ = model.sample(im, st, ode_steps=6, gen=gen)

    for _ in range(25):
        _step()
    if device.type == "cuda":
        torch.cuda.synchronize()

    n_iters = 100
    times_ms = []
    for _ in range(n_iters):
        t0 = time.perf_counter()
        _step()
        if device.type == "cuda":
            torch.cuda.synchronize()
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    exec_steps = 4 if arch in ("diffusion_unet", "flow_matching") else 1
    call_ms_mean = float(np.mean(times_ms))
    call_ms_p95 = float(np.percentile(times_ms, 95))
    amort_ms = call_ms_mean / exec_steps
    return {
        "n_params": n_params,
        "params_m": round(n_params / 1e6, 3),
        "exec_steps": exec_steps,
        "call_latency_ms": round(call_ms_mean, 3),
        "call_latency_p95_ms": round(call_ms_p95, 3),
        "amortized_step_ms": round(amort_ms, 3),
        "control_hz": round(1000.0 / max(amort_ms, 1e-4), 1),
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    dev = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    bench_path = os.path.join(OUT_DIR, "ext_lift_arch_benchmark_7models.json")
    bench = json.load(open(bench_path, "r", encoding="utf-8"))["models"] if os.path.exists(bench_path) else {}

    probe_data = collect_probe_frames(egl_gpu=0)
    results = {}

    for arch, label, paradigm, ckpt in ARCH_SPECS:
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        model, _, _ = build_model(arch)
        model.load_state_dict(ck["model"])
        model = model.to(dev).eval()
        norm = {k: np.asarray(v, dtype=np.float32) for k, v in ck["norm"].items()}

        eff = profile_latency_and_params(arch, model, norm, dev)

        feats = {c: extract_visual_features(arch, model, probe_data[c]["imgs6"], dev) for c in COLOR_MAP}
        X_red_tr = feats["red"][:80]
        Y_red_tr = probe_data["red"]["cube_pos"][:80]

        probe_err = {}
        # Evaluate held-out Native Red (indices 80..99)
        pred_red_val = dual_ridge_probe(X_red_tr, Y_red_tr, feats["red"][80:])
        err_red_val = np.linalg.norm(pred_red_val - probe_data["red"]["cube_pos"][80:], axis=-1) * 1000.0
        probe_err["red_val_mm"] = round(float(err_red_val.mean()), 2)

        ood_vals = []
        for c in ("blue", "green", "yellow"):
            pred_c = dual_ridge_probe(X_red_tr, Y_red_tr, feats[c])
            err_c = np.linalg.norm(pred_c - probe_data[c]["cube_pos"], axis=-1) * 1000.0
            probe_err[f"{c}_mm"] = round(float(err_c.mean()), 2)
            ood_vals.append(float(err_c.mean()))

        probe_err["ood_mean_mm"] = round(float(np.mean(ood_vals)), 2)
        probe_err["color_shift_gap_mm"] = round(probe_err["ood_mean_mm"] - probe_err["red_val_mm"], 2)

        b = bench.get(arch, {})
        results[arch] = {
            "label": label,
            "paradigm": paradigm,
            "efficiency": eff,
            "linear_probe_3d_cube": probe_err,
            "closed_loop": {
                "red_50": b.get("red_50"),
                "ood_mean_50": b.get("ood_mean_50"),
                "all_4color_mean_50": b.get("all_4color_mean_50"),
                "total_ok_200": b.get("total_ok_200"),
                "mean_jerk": b.get("mean_jerk"),
                "failure_taxonomy_200": b.get("failure_taxonomy_200"),
            },
        }
        print(
            f"[PROBE {arch:17s}] params={eff['params_m']:.2f}M amort={eff['amortized_step_ms']:.2f}ms "
            f"red={probe_err['red_val_mm']:.1f}mm ood={probe_err['ood_mean_mm']:.1f}mm "
            f"succ={100*(b.get('all_4color_mean_50') or 0):.1f}%",
            flush=True,
        )

    # Pearson correlation between OOD localization error (mm) and closed-loop OOD success rate
    xs, ys = [], []
    for arch in results:
        mm = results[arch]["linear_probe_3d_cube"]["ood_mean_mm"]
        sr = results[arch]["closed_loop"]["ood_mean_50"]
        if sr is not None:
            xs.append(mm)
            ys.append(sr * 100.0)
    corr = round(float(np.corrcoef(xs, ys)[0, 1]), 4) if len(xs) >= 3 else None

    out_p = os.path.join(OUT_DIR, "ext_lift_representation_probe_7models.json")
    with open(out_p, "w", encoding="utf-8") as f:
        json.dump({
            "probe_seeds": "9650-9669 (80 Red train / 20 Red val / 300 OOD Blue+Green+Yellow)",
            "pearson_r_ood_probe_mm_vs_succ_pct": corr,
            "models": results,
        }, f, indent=2)
    print(f"[SAVED] {out_p} | Pearson r(OOD mm, OOD succ) = {corr}", flush=True)


if __name__ == "__main__":
    main()
