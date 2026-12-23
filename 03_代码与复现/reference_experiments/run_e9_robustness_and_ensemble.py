#!/usr/bin/env python3
"""E9 Research Suite: Adaptive-TE Perturbation Recovery, Sim-to-Real Sensor Stress, & 3-Seed Uncertainty.

100% Zero-Oracle (`DualCam + 16D Proprio` for CoordConv-ACT v3; `CalStaticTrackerV3` for v456),
strictly disjoint DEV (9650-9669) vs frozen TEST (9600-9649) evaluation, Wilson 95% CI & McNemar p.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
import torch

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
    CHUNK_LEN,
    CKPT_LIFT_COORDCONV,
    CKPT_LIFT_V456,
    COLOR_MAP,
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
)
from pj7.envs import get_proprio_state, lift_metrics, make_lift_env, set_cube_color, set_seed  # noqa: E402
from pj7.models import load_act_checkpoint  # noqa: E402
from pj7.vision import COORD2_NP, CalStaticTrackerV3, dual_cam_6ch, dual_cam_coord_8ch  # noqa: E402

DEV_SEEDS_20 = list(range(9650, 9670))
TEST_SEEDS_30 = list(range(9600, 9630))
TEST_SEEDS_50 = list(COLOR_UNSEEN_SEEDS_50)
MAX_E9_STEPS = 200

_WORKER: dict = {}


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
    m = min(n10, n01)
    comb = 1
    s = 1
    for i in range(1, m + 1):
        comb = comb * (n - i + 1) // i
        s += comb
    return float(min(1.0, 2.0 * s * (0.5 ** n)))


def compute_auroc(fail_labels: list[int], scores: list[float]) -> tuple[float, list[tuple[float, float]]]:
    pairs = sorted(zip(scores, fail_labels), key=lambda x: x[0], reverse=True)
    n_pos = sum(fail_labels)
    n_neg = len(fail_labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5, [(0.0, 0.0), (1.0, 1.0)]
    tp = fp = 0
    roc = [(0.0, 0.0)]
    prev_s = None
    for sc, lb in pairs:
        if prev_s is not None and sc != prev_s:
            roc.append((round(fp / n_neg, 4), round(tp / n_pos, 4)))
        if lb == 1:
            tp += 1
        else:
            fp += 1
        prev_s = sc
    roc.append((1.0, 1.0))
    auc = 0.0
    for (x0, y0), (x1, y1) in zip(roc[:-1], roc[1:]):
        auc += (x1 - x0) * (y0 + y1) * 0.5
    return round(float(auc), 4), roc


def _corrupt_rgb(im: np.ndarray, mode: str, rng: np.random.Generator, tt_norm: bool, cam: str) -> np.ndarray:
    arr = np.asarray(im, dtype=np.float32)
    if mode == "dim_055":
        arr = np.clip(arr * 0.55, 0.0, 255.0)
    elif mode == "bright_145":
        arr = np.clip(arr * 1.45, 0.0, 255.0)
    elif mode == "noise_15":
        arr = np.clip(arr + rng.normal(0.0, 15.0, size=arr.shape), 0.0, 255.0)
    elif mode == "noise_30":
        arr = np.clip(arr + rng.normal(0.0, 30.0, size=arr.shape), 0.0, 255.0)
    elif mode == "wb_shift":
        arr = arr.copy()
        arr[..., 0] = np.clip(arr[..., 0] * 0.80, 0.0, 255.0)
        arr[..., 2] = np.clip(arr[..., 2] * 1.22, 0.0, 255.0)
    elif mode == "occ_agent20" and cam == "agentview":
        arr = arr.copy()
        arr[26:46, 26:46, :] = 0.0
    elif mode == "occ_wrist20" and cam == "wrist":
        arr = arr.copy()
        arr[32:52, 32:52, :] = 0.0

    if tt_norm:
        lum = float(arr.mean())
        if lum > 8.0:
            arr = np.clip(arr * (118.0 / lum), 0.0, 255.0)
    return arr.astype(np.uint8)


def _dual_cam_coord_8ch_custom(av_u8: np.ndarray, wr_u8: np.ndarray) -> np.ndarray:
    im_a = np.asarray(av_u8, dtype=np.float32).transpose(2, 0, 1) / 255.0
    im_w = np.asarray(wr_u8, dtype=np.float32).transpose(2, 0, 1) / 255.0
    return np.ascontiguousarray(np.concatenate([im_a, im_w, COORD2_NP], axis=0))


def _dual_cam_6ch_custom(av_u8: np.ndarray, wr_u8: np.ndarray) -> np.ndarray:
    im_a = np.asarray(av_u8, dtype=np.float32).transpose(2, 0, 1) / 255.0
    im_w = np.asarray(wr_u8, dtype=np.float32).transpose(2, 0, 1) / 255.0
    return np.ascontiguousarray(np.concatenate([im_a, im_w], axis=0))


def _init_worker(coord_ckpts: list[str], v456_ckpt: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device("cpu")
    coord_models = [load_act_checkpoint(p, dev) for p in coord_ckpts]
    m_v456, n_v456, _ = load_act_checkpoint(v456_ckpt, dev)
    env = make_lift_env(dual_cam=True)
    orig_cube_style = {}
    for gname in ("cube_g0", "cube_g0_vis"):
        gid = env.sim.model.geom_name2id(gname)
        orig_cube_style[gname] = (int(env.sim.model.geom_matid[gid]), env.sim.model.geom_rgba[gid].copy())
    env.hard_reset = False
    _WORKER.update(
        dev=dev,
        coord_models=coord_models,
        v456=(m_v456, n_v456),
        tracker=CalStaticTrackerV3(),
        env=env,
        orig_cube_style=orig_cube_style,
    )


def _apply_cube_color(env, color_name: str):
    rgba = COLOR_MAP[color_name]
    if rgba is None:
        for gname, (mid, rg) in _WORKER["orig_cube_style"].items():
            gid = env.sim.model.geom_name2id(gname)
            env.sim.model.geom_matid[gid] = mid
            env.sim.model.geom_rgba[gid] = rg
        env.sim.forward()
    else:
        set_cube_color(env, rgba)
    return env._get_observations(force_update=True)


def _run_pert_task(task: tuple) -> dict:
    seed, color_name, policy, push_cm, t_push, tau_xy = task
    env = _WORKER["env"]
    model, norm, _ = _WORKER["coord_models"][0]
    dev = _WORKER["dev"]

    set_seed(env, seed)
    env.reset()
    obs = _apply_cube_color(env, color_name)
    z0 = float(np.asarray(obs["cube_pos"])[2])
    qadr = env.sim.model.get_joint_qpos_addr(env.cube.joints[0])
    if isinstance(qadr, (tuple, list)):
        qadr = qadr[0]

    replan_period = {"open_R32": 32, "chunk_R16": 16, "chunk_R8": 8, "chunk_R4": 4}.get(policy, 1)
    hold = max_hold = 0
    max_lift = 0.0
    te = deque(maxlen=12)
    cur_ch = None
    prev_ch = None
    cooldown = 0
    flushes = 0
    acts_hist = []
    max_s_xy = 0.0
    success = False
    steps = 0

    for t in range(MAX_E9_STEPS):
        if push_cm > 0.0 and t == t_push:
            c0 = np.asarray(obs["cube_pos"][:2], dtype=np.float64)
            ux = 1.0 if c0[0] <= 0.0 else -1.0
            uy = 0.20 if c0[1] <= 0.0 else -0.20
            un = math.hypot(ux, uy)
            env.sim.data.qpos[qadr] += (push_cm / 100.0) * (ux / un)
            env.sim.data.qpos[qadr + 1] += (push_cm / 100.0) * (uy / un)
            env.sim.forward()
            obs = env._get_observations(force_update=True)

        img = dual_cam_coord_8ch(obs)
        st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]

        if replan_period > 1:
            if cur_ch is None or (t % replan_period == 0):
                with torch.no_grad():
                    pr, _ = model(
                        torch.from_numpy(img).float().unsqueeze(0).to(dev),
                        torch.from_numpy(st).float().unsqueeze(0).to(dev),
                        training=False,
                    )
                cur_ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            a = cur_ch[t % replan_period]
        else:
            with torch.no_grad():
                pr, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            if prev_ch is not None:
                s_xy = float(np.linalg.norm(ch[0, :2] - prev_ch[1, :2]))
                max_s_xy = max(max_s_xy, s_xy)
            else:
                s_xy = 0.0
            prev_ch = ch

            if policy == "closed_R1":
                a = ch[0]
            else:
                if policy == "adaptive_TE":
                    if cooldown > 0:
                        cooldown -= 1
                    elif s_xy > tau_xy and len(te) > 0:
                        te.clear()
                        flushes += 1
                        cooldown = 6
                te.append((t, ch))
                acts_k = [c[t - st_t] for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
                ws_k = [math.exp(-0.025 * (t - st_t)) for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
                ws = np.asarray(ws_k, dtype=np.float32)
                ws /= ws.sum()
                a = (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)

        a = np.clip(np.asarray(a, dtype=np.float32), -1.0, 1.0)
        acts_hist.append(a)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, lift, _ = lift_metrics(obs, z0, hold)
        max_lift = max(max_lift, lift)
        max_hold = max(max_hold, hold)
        if success:
            break

    da = np.diff(np.stack(acts_hist, axis=0), axis=0) if len(acts_hist) > 1 else np.zeros((1, 7), dtype=np.float32)
    jerk = float(np.linalg.norm(da[:, :3], axis=1).mean())
    return {
        "seed": int(seed),
        "policy": policy,
        "push_cm": float(push_cm),
        "tau_xy": float(tau_xy),
        "success": bool(success),
        "steps": int(steps),
        "max_lift": round(float(max_lift), 4),
        "jerk": round(jerk, 4),
        "flushes": int(flushes),
        "max_s_xy": round(max_s_xy, 4),
    }


def _run_sensor_task(task: tuple) -> dict:
    seed, model_key, color_name, regime, tt_norm = task
    env = _WORKER["env"]
    dev = _WORKER["dev"]
    tracker = _WORKER["tracker"]
    if model_key == "v456":
        model, norm = _WORKER["v456"]
    else:
        model, norm, _ = _WORKER["coord_models"][0]

    set_seed(env, seed)
    env.reset()
    obs = _apply_cube_color(env, color_name)
    tracker.reset()

    rng = np.random.default_rng(int(seed) * 131 + abs(hash(regime)) % 997)
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    te = deque(maxlen=12)
    success = False
    steps = 0
    for t in range(MAX_E9_STEPS):
        av_c = _corrupt_rgb(obs["agentview_image"], regime, rng, tt_norm, "agentview")
        wr_c = _corrupt_rgb(obs["robot0_eye_in_hand_image"], regime, rng, tt_norm, "wrist")
        if model_key == "v456":
            img = _dual_cam_6ch_custom(av_c, wr_c)
            feat, _ = tracker.estimate(av_c, obs["robot0_eef_pos"])
            st = (np.concatenate([get_proprio_state(obs), feat]) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pr, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            a = pr[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
        else:
            img = _dual_cam_coord_8ch_custom(av_c, wr_c)
            st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pr, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            te.append((t, ch))
            acts_k = [c[t - st_t] for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
            ws_k = [math.exp(-0.025 * (t - st_t)) for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
            ws = np.asarray(ws_k, dtype=np.float32)
            ws /= ws.sum()
            a = (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)

        obs, _, _, _ = env.step(np.clip(np.asarray(a, dtype=np.float32), -1.0, 1.0))
        steps = t + 1
        success, hold, _, _ = lift_metrics(obs, z0, hold)
        if success:
            break
    return {
        "seed": int(seed),
        "model_key": model_key,
        "color": color_name,
        "regime": regime,
        "tt_norm": bool(tt_norm),
        "success": bool(success),
        "steps": int(steps),
    }


def _run_ensemble_task(task: tuple) -> dict:
    seed, color_name = task
    env = _WORKER["env"]
    dev = _WORKER["dev"]
    models = _WORKER["coord_models"]

    set_seed(env, seed)
    env.reset()
    obs = _apply_cube_color(env, color_name)
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    te = deque(maxlen=12)
    sigmas = []
    success = False
    steps = 0

    for t in range(MAX_E9_STEPS):
        img_t = torch.from_numpy(dual_cam_coord_8ch(obs)).float().unsqueeze(0).to(dev)
        st_raw = get_proprio_state(obs)
        chs = []
        with torch.no_grad():
            for m, nm, _ in models:
                st_n = torch.from_numpy((st_raw - nm["state_mean"]) / nm["state_std"]).float().unsqueeze(0).to(dev)
                pr, _ = m(img_t, st_n, training=False)
                chs.append(pr[0].cpu().numpy() * nm["act_std"] + nm["act_mean"])
        stack = np.stack(chs, axis=0)  # (M, 32, 7)
        mean_ch = stack.mean(axis=0)
        # Epistemic chunk disagreement over next 8 XYZ actions
        sigma_t = float(np.sqrt(((stack[:, :8, :3] - mean_ch[None, :8, :3]) ** 2).sum(axis=-1).mean()))
        sigmas.append(sigma_t)

        te.append((t, mean_ch))
        acts_k = [c[t - st_t] for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
        ws_k = [math.exp(-0.025 * (t - st_t)) for st_t, c in te if 0 <= t - st_t < CHUNK_LEN]
        ws = np.asarray(ws_k, dtype=np.float32)
        ws /= ws.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, _, _ = lift_metrics(obs, z0, hold)
        if success:
            break

    early_seg = sigmas[: min(16, len(sigmas))]
    grasp_seg = sigmas[min(8, len(sigmas) - 1) : min(34, len(sigmas))]
    return {
        "seed": int(seed),
        "color": color_name,
        "success": bool(success),
        "steps": int(steps),
        "mean_sigma": round(float(np.mean(sigmas)), 5),
        "max_sigma": round(float(np.max(sigmas)), 5),
        "early_sigma": round(float(np.mean(early_seg)), 5),
        "grasp_sigma": round(float(np.mean(grasp_seg)) if grasp_seg else float(np.mean(sigmas)), 5),
    }


def _summarize_group(rows: list[dict]) -> dict:
    n = len(rows)
    k = sum(1 for r in rows if r["success"])
    rate, lo, hi = wilson_ci(k, n)
    ok_steps = [r["steps"] for r in rows if r["success"]]
    return {
        "n_ok": int(k),
        "n_total": int(n),
        "rate": rate,
        "ci_lo": lo,
        "ci_hi": hi,
        "mean_steps": round(float(np.mean(ok_steps)), 2) if ok_steps else None,
        "mean_jerk": round(float(np.mean([r["jerk"] for r in rows])), 4) if "jerk" in rows[0] else None,
        "mean_flushes": round(float(np.mean([r["flushes"] for r in rows])), 2) if "flushes" in rows[0] else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="E9 Robustness, Sim-to-Real Sensor Stress & 3-Seed Ensemble Benchmark.")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument(
        "--coord-ckpts",
        nargs="+",
        default=[str(CKPT_LIFT_COORDCONV)],
        help="1 or 3 CoordConv-ACT v3 checkpoints (e.g. s1111 s2222 s3333).",
    )
    ap.add_argument("--v456-ckpt", default=str(CKPT_LIFT_V456))
    ap.add_argument("--out", default=str(EVIDENCE_DIR / "ext_e9_robustness_and_ensemble.json"))
    args = ap.parse_args()

    t0 = time.time()
    ctx = mp.get_context("spawn")
    out_data: dict = {
        "protocol": {
            "dev_seeds": DEV_SEEDS_20,
            "test_seeds_30": TEST_SEEDS_30,
            "test_seeds_50": TEST_SEEDS_50,
            "max_steps": MAX_E9_STEPS,
            "t_push": 8,
            "coord_ckpts": [Path(p).name for p in args.coord_ckpts],
        }
    }

    with ctx.Pool(processes=args.workers, initializer=_init_worker, initargs=(args.coord_ckpts, args.v456_ckpt)) as pool:
        # 1. DEV threshold selection for Adaptive-TE
        dev_cands = [0.38, 0.42, 0.48, 0.56]
        dev_tasks = []
        for tau in dev_cands:
            for amp in (0.0, 3.5):
                for s in DEV_SEEDS_20:
                    dev_tasks.append((s, "blue", "adaptive_TE", amp, 8, tau))
        dev_res = pool.map(_run_pert_task, dev_tasks)
        dev_summary = {}
        best_tau, best_score = 0.42, (-1, -1, -99.0, -1.0)
        for tau in dev_cands:
            r0 = [r for r in dev_res if r["tau_xy"] == tau and r["push_cm"] == 0.0]
            r35 = [r for r in dev_res if r["tau_xy"] == tau and r["push_cm"] == 3.5]
            k0, k35 = sum(r["success"] for r in r0), sum(r["success"] for r in r35)
            fl0 = float(np.mean([r["flushes"] for r in r0]))
            jk0 = float(np.mean([r["jerk"] for r in r0]))
            dev_summary[str(tau)] = {"ok_0cm": k0, "ok_3.5cm": k35, "sum_ok": k0 + k35, "flushes_0cm": round(fl0, 3), "jerk_0cm": round(jk0, 4)}
            score = (k0 + k35, k0, -fl0, -jk0)
            if score > best_score:
                best_score, best_tau = score, tau
        print(f"[E9a-DEV] Selected tau_xy*={best_tau} -> {dev_summary}", flush=True)

        # 2. TEST Part 1: Horizon & TE Ablation (n=50, 0cm)
        pol_ab = ["open_R32", "chunk_R16", "chunk_R8", "chunk_R4", "closed_R1", "fixed_TE12", "adaptive_TE"]
        ab_tasks = [(s, "blue", pol, 0.0, 8, best_tau) for pol in pol_ab for s in TEST_SEEDS_50]
        ab_res = pool.map(_run_pert_task, ab_tasks)
        ab_summary = {}
        ab_ok_map = {}
        for pol in pol_ab:
            sub = [r for r in ab_res if r["policy"] == pol]
            ab_summary[pol] = _summarize_group(sub)
            ab_ok_map[pol] = [r["success"] for r in sorted(sub, key=lambda x: x["seed"])]
        ab_summary["mcnemar_te12_vs_r1_p"] = round(mcnemar_exact_p(ab_ok_map["fixed_TE12"], ab_ok_map["closed_R1"]), 6)
        ab_summary["mcnemar_adap_vs_r1_p"] = round(mcnemar_exact_p(ab_ok_map["adaptive_TE"], ab_ok_map["closed_R1"]), 6)
        print("[E9a-ABLATION n=50]", {k: f"{v['n_ok']}/50(jk={v['mean_jerk']})" for k, v in ab_summary.items() if isinstance(v, dict)}, flush=True)

        # 3. TEST Part 2: Quantitative Multi-Amplitude Perturbation Curve (n=30 x 5 amps)
        pol_pt = ["open_R32", "closed_R1", "fixed_TE12", "adaptive_TE"]
        amps = [0.0, 1.5, 2.5, 3.5, 4.2]
        pt_tasks = [(s, "blue", pol, amp, 8, best_tau) for amp in amps for pol in pol_pt for s in TEST_SEEDS_30]
        pt_res = pool.map(_run_pert_task, pt_tasks)
        pt_summary = {}
        for amp in amps:
            ak = f"{amp:.1f}cm"
            pt_summary[ak] = {}
            ok_by_pol = {}
            for pol in pol_pt:
                sub = [r for r in pt_res if r["push_cm"] == amp and r["policy"] == pol]
                pt_summary[ak][pol] = _summarize_group(sub)
                ok_by_pol[pol] = [r["success"] for r in sorted(sub, key=lambda x: x["seed"])]
            pt_summary[ak]["p_adap_vs_te12"] = round(mcnemar_exact_p(ok_by_pol["adaptive_TE"], ok_by_pol["fixed_TE12"]), 6)
            pt_summary[ak]["p_adap_vs_open32"] = round(mcnemar_exact_p(ok_by_pol["adaptive_TE"], ok_by_pol["open_R32"]), 6)
            pt_summary[ak]["p_te12_vs_open32"] = round(mcnemar_exact_p(ok_by_pol["fixed_TE12"], ok_by_pol["open_R32"]), 6)
        print("[E9a-PERT n=30]", {a: {p: d[p]["n_ok"] for p in pol_pt} for a, d in pt_summary.items()}, flush=True)

        # 4. E9b: Sim-to-Real 8-Regime Sensor & Lighting Degradation Stress (n=30)
        regimes = ["clean", "dim_055", "bright_145", "noise_15", "noise_30", "wb_shift", "occ_agent20", "occ_wrist20"]
        pairs = [("v456_red", "v456", "red"), ("coordconv_red", "coord", "red"), ("coordconv_blue", "coord", "blue")]
        s_tasks = [(s, mkey, col, reg, False) for _, mkey, col in pairs for reg in regimes for s in TEST_SEEDS_30]
        # TT-Norm test-time exposure normalization defense on dim & bright
        for mkey, col in [("v456", "red"), ("coord", "blue")]:
            for reg in ("dim_055", "bright_145"):
                for s in TEST_SEEDS_30:
                    s_tasks.append((s, mkey, col, reg, True))
        s_res = pool.map(_run_sensor_task, s_tasks)
        s_summary = {"models": {}, "tt_norm": {}}
        for label, mkey, col in pairs:
            s_summary["models"][label] = {}
            for reg in regimes:
                sub = [r for r in s_res if r["model_key"] == mkey and r["color"] == col and r["regime"] == reg and not r["tt_norm"]]
                s_summary["models"][label][reg] = _summarize_group(sub)
        for label, mkey, col in [("v456_red", "v456", "red"), ("coordconv_blue", "coord", "blue")]:
            s_summary["tt_norm"][label] = {}
            for reg in ("dim_055", "bright_145"):
                raw_sub = sorted([r for r in s_res if r["model_key"] == mkey and r["color"] == col and r["regime"] == reg and not r["tt_norm"]], key=lambda x: x["seed"])
                fix_sub = sorted([r for r in s_res if r["model_key"] == mkey and r["color"] == col and r["regime"] == reg and r["tt_norm"]], key=lambda x: x["seed"])
                g_fix = _summarize_group(fix_sub)
                g_fix["raw_n_ok"] = sum(1 for r in raw_sub if r["success"])
                g_fix["mcnemar_p"] = round(mcnemar_exact_p([r["success"] for r in fix_sub], [r["success"] for r in raw_sub]), 6)
                s_summary["tt_norm"][label][reg] = g_fix
        print("[E9b-SENSOR n=30]", {m: {r: d[r]["n_ok"] for r in regimes} for m, d in s_summary["models"].items()}, flush=True)

        # 5. E9c: 3-Seed Action-Chunk Ensemble & Epistemic Disagreement Failure-Risk AUROC (n=200)
        e9c_summary = None
        if len(args.coord_ckpts) >= 2:
            e_tasks = [(s, col) for col in ("red", "blue", "green", "yellow") for s in TEST_SEEDS_50]
            e_res = pool.map(_run_ensemble_task, e_tasks)
            per_col = {}
            for col in ("red", "blue", "green", "yellow"):
                per_col[col] = _summarize_group([r for r in e_res if r["color"] == col])
            overall = _summarize_group(e_res)
            fail_y = [0 if r["success"] else 1 for r in e_res]
            auc_max, roc_pts = compute_auroc(fail_y, [r["max_sigma"] for r in e_res])
            auc_early, roc_early = compute_auroc(fail_y, [r["early_sigma"] for r in e_res])
            auc_grasp, _ = compute_auroc(fail_y, [r["grasp_sigma"] for r in e_res])
            auc_mean, _ = compute_auroc(fail_y, [r["mean_sigma"] for r in e_res])
            best_score_key = "early_sigma" if auc_early >= max(auc_grasp, auc_mean) else ("grasp_sigma" if auc_grasp >= auc_mean else "mean_sigma")
            ranked = sorted(e_res, key=lambda r: r[best_score_key])
            sel_cov = {}
            for pct in (100, 95, 90, 85, 80):
                k_take = max(1, int(round(len(ranked) * (pct / 100.0))))
                sub_r = ranked[:k_take]
                k_ok = sum(1 for r in sub_r if r["success"])
                sel_cov[f"{pct}%"] = {"n_ok": k_ok, "n": k_take, "acc": round(k_ok / k_take, 4)}
            e9c_summary = {
                "n_models": len(args.coord_ckpts),
                "overall_200": overall,
                "per_color_50": per_col,
                "auroc_max_sigma": auc_max,
                "auroc_early_sigma": auc_early,
                "auroc_grasp_sigma": auc_grasp,
                "auroc_mean_sigma": auc_mean,
                "best_score_key": best_score_key,
                "roc_curve_best": roc_early if best_score_key == "early_sigma" else roc_pts,
                "selective_execution": sel_cov,
                "mean_sigma_success": round(float(np.mean([r[best_score_key] for r in e_res if r["success"]])), 5),
                "mean_sigma_failure": round(float(np.mean([r[best_score_key] for r in e_res if not r["success"]])), 5),
                "rows": e_res,
            }
            print(f"[E9c-ENSEMBLE n=200] overall={overall['n_ok']}/200 ({overall['rate']*100:.1f}%) auroc_early={auc_early} auroc_grasp={auc_grasp} auroc_mean={auc_mean}", flush=True)

    out_data.update({
        "elapsed_sec": round(time.time() - t0, 1),
        "e9a_dev_calibration": dev_summary,
        "e9a_selected_tau_xy": best_tau,
        "e9a_horizon_ablation_50": ab_summary,
        "e9a_perturbation_curve_30": pt_summary,
        "e9b_sensor_degradation_30": s_summary,
        "e9c_ensemble_and_uncertainty_200": e9c_summary,
        "raw_e9a_ablation": ab_res,
        "raw_e9a_perturbation": pt_res,
    })
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out_data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SUCCESS] Saved E9 benchmark JSON -> {out_path} in {out_data['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
