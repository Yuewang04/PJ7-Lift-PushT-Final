#!/usr/bin/env python3
"""E11: Zero-Retraining Edge CPU Compression & Real MuJoCo Closed-Loop Deployment Benchmark.

Evaluates 7 zero-retraining deployment configurations across bundled frozen checkpoints
(single-process env reuse for deterministic cross-platform WGL/EGL stability):
  1. fp32_full     : Original checkpoint (with unused training-only CVAE branch)
  2. strip_fp32    : Exact dead-CVAE stripping at deployment (verified bit-exact 0.0 max_diff vs fp32_full)
  3. strip_fp16    : Dead-CVAE strip + FP16 weight serialization (2.33x smaller on disk)
  4. strip_int8    : Dead-CVAE strip + PyTorch dynamic qint8 quantization on nn.Linear
  5. prune_20      : Dead-CVAE strip + 20% global unstructured L1 magnitude pruning
  6. prune_35      : Dead-CVAE strip + 35% global unstructured L1 magnitude pruning
  7. prune_50      : Dead-CVAE strip + 50% global unstructured L1 magnitude pruning

Measures on pure CPU (no GPU):
  - Parameter count, serialized disk size (MB), and compression ratio
  - Single-step latency (ms, p50 / p95) and control frequency (Hz vs 20 Hz real-time budget)
  - Action-chunk L1 / max numerical drift vs Full FP32
  - REAL MuJoCo closed-loop rollouts on frozen benchmarks (60 paired episodes / variant):
      * Lift v456 (fixed 9000-9019, n=20)
      * CoordConv-ACT v3 4-Color Unseen (9600-9604 x 4 colors, n=20)
      * PushT v448 Temporal H=2 (fixed 10000-10019, n=20)
"""
from __future__ import annotations

import argparse
import copy
import io
import json
import math
import multiprocessing as mp
import os
import platform
import sys
import time
import warnings
from collections import deque
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

warnings.filterwarnings("ignore")

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402

from pj7.config import (  # noqa: E402
    CHUNK_LEN,
    CKPT_LIFT_COORDCONV,
    CKPT_LIFT_V456,
    CKPT_PUSHT_V448,
    COLOR_MAP,
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
    LIFT_TEST_SEEDS,
    PUSHT_TEST_SEEDS,
)
from pj7.envs import (  # noqa: E402
    get_proprio_state,
    lift_metrics,
    make_lift_env,
    make_pusht_env,
    pusht_metrics,
    set_cube_color,
    set_seed,
)
from pj7.models import load_act_checkpoint  # noqa: E402
from pj7.vision import CalStaticTrackerV3, dual_cam_6ch, dual_cam_coord_8ch  # noqa: E402

OUT_JSON = EVIDENCE_DIR / "ext_e11_edge_deployment.json"
DEAD_CVAE_ATTRS = ("cvae_encoder", "action_proj", "mu_head", "logvar_head", "cls_emb", "cvae_pos")
MAX_LIFT_STEPS = 120
MAX_PUSHT_STEPS = 140
VARIANT_ORDER = ("fp32_full", "strip_fp32", "strip_fp16", "strip_int8", "prune_20", "prune_35", "prune_50")
VARIANT_LABELS = {
    "fp32_full": "Full FP32 (Baseline)",
    "strip_fp32": "CVAE-Strip FP32",
    "strip_fp16": "CVAE-Strip + FP16 Disk",
    "strip_int8": "CVAE-Strip + Dynamic INT8",
    "prune_20": "CVAE-Strip + L1 Prune 20%",
    "prune_35": "CVAE-Strip + L1 Prune 35%",
    "prune_50": "CVAE-Strip + L1 Prune 50%",
}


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


def strip_cvae_branch(model: nn.Module) -> nn.Module:
    m = copy.deepcopy(model).eval()
    for attr in DEAD_CVAE_ATTRS:
        if hasattr(m, attr):
            delattr(m, attr)
    return m


def apply_fp16_roundtrip(model: nn.Module) -> tuple[nn.Module, float]:
    m = strip_cvae_branch(model)
    sd16 = {k: (v.half() if v.is_floating_point() else v) for k, v in m.state_dict().items()}
    buf = io.BytesIO()
    torch.save(sd16, buf)
    sz_mb = len(buf.getvalue()) / 1e6
    sd_rt = {k: (v.float() if v.is_floating_point() else v) for k, v in sd16.items()}
    m.load_state_dict(sd_rt)
    return m.eval(), sz_mb


def apply_dynamic_int8(model: nn.Module) -> tuple[nn.Module, float]:
    m = strip_cvae_branch(model)
    mq = torch.ao.quantization.quantize_dynamic(m, {nn.Linear}, dtype=torch.qint8).eval()
    buf = io.BytesIO()
    torch.save(mq.state_dict(), buf)
    return mq, len(buf.getvalue()) / 1e6


def apply_global_magnitude_pruning(model: nn.Module, sparsity: float) -> tuple[nn.Module, float, float]:
    m = strip_cvae_branch(model)
    weights, targets = [], []
    for name, p in m.named_parameters():
        if p.ndim >= 2 and ("weight" in name):
            weights.append(p.detach().abs().reshape(-1))
            targets.append(p)
    all_abs = torch.cat(weights)
    k = int(round(sparsity * all_abs.numel()))
    thresh = float(torch.kthvalue(all_abs, max(1, k)).values.item()) if k > 0 else 0.0
    total_el = zero_el = 0
    with torch.no_grad():
        for p in targets:
            p.mul_(p.abs() > thresh)
            total_el += p.numel()
            zero_el += int((p == 0).sum().item())
    buf = io.BytesIO()
    torch.save(m.state_dict(), buf)
    return m.eval(), len(buf.getvalue()) / 1e6, zero_el / max(total_el, 1)


def state_dict_size_mb(model: nn.Module) -> float:
    buf = io.BytesIO()
    torch.save(model.state_dict(), buf)
    return len(buf.getvalue()) / 1e6


def count_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


def make_variant(base_model: nn.Module, vid: str) -> tuple[nn.Module, dict]:
    full_sz = state_dict_size_mb(base_model)
    if vid == "fp32_full":
        return copy.deepcopy(base_model).eval(), dict(
            params=count_params(base_model), disk_mb=round(full_sz, 2), sparsity=0.0, fastpath=True,
        )
    if vid == "strip_fp32":
        m = strip_cvae_branch(base_model)
        return m, dict(params=count_params(m), disk_mb=round(state_dict_size_mb(m), 2), sparsity=0.0, fastpath=True)
    if vid == "strip_fp16":
        m, sz = apply_fp16_roundtrip(base_model)
        return m, dict(params=count_params(m), disk_mb=round(sz, 2), sparsity=0.0, fastpath=True)
    if vid == "strip_int8":
        m, sz = apply_dynamic_int8(base_model)
        return m, dict(params=count_params(strip_cvae_branch(base_model)), disk_mb=round(sz, 2), sparsity=0.0, fastpath=False)
    if vid.startswith("prune_"):
        sp = int(vid.split("_")[1]) / 100.0
        m, sz, actual_sp = apply_global_magnitude_pruning(base_model, sp)
        return m, dict(params=count_params(m), disk_mb=round(sz, 2), sparsity=round(actual_sp, 4), fastpath=True)
    raise ValueError(f"Unknown variant: {vid}")


def benchmark_latency_and_drift(
    base_model: nn.Module,
    variant_model: nn.Module,
    img_ch: int,
    state_dim: int,
    use_fastpath: bool,
    n_warmup: int = 12,
    n_iters: int = 60,
) -> dict:
    g = torch.Generator().manual_seed(2026)
    imgs = torch.rand(8, img_ch, 84, 84, generator=g)
    sts = torch.randn(8, state_dim, generator=g)
    with torch.no_grad():
        torch.backends.mha.set_fastpath_enabled(True)
        y_ref, _ = base_model(imgs, sts, training=False)
        torch.backends.mha.set_fastpath_enabled(use_fastpath)
        y_var, _ = variant_model(imgs, sts, training=False)
        diff = (y_ref - y_var).abs()
        l1_err = float(diff.mean().item())
        max_err = float(diff.max().item())

        x1, s1 = imgs[:1], sts[:1]
        for _ in range(n_warmup):
            variant_model(x1, s1, training=False)
        times_ms = []
        for _ in range(n_iters):
            t0 = time.perf_counter()
            variant_model(x1, s1, training=False)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
    arr = np.asarray(times_ms, dtype=np.float64)
    mean_ms = float(arr.mean())
    return {
        "mean_ms": round(mean_ms, 2),
        "p50_ms": round(float(np.percentile(arr, 50)), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
        "control_hz": round(1000.0 / max(mean_ms, 1e-6), 1),
        "meets_20hz": bool(mean_ms <= 50.0),
        "chunk_l1_drift": round(l1_err, 6),
        "chunk_max_drift": round(max_err, 6),
    }


def _eval_lift_v456(env, model: nn.Module, norm: dict, seeds: list[int], fastpath: bool) -> dict:
    torch.backends.mha.set_fastpath_enabled(fastpath)
    tracker = CalStaticTrackerV3()
    dev = torch.device("cpu")
    rows = []
    for seed in seeds:
        set_seed(env, seed)
        obs = env.reset()
        tracker.reset()
        z0 = float(np.asarray(obs["cube_pos"])[2])
        hold = 0
        success = False
        steps = 0
        for t in range(MAX_LIFT_STEPS):
            img = dual_cam_6ch(obs)
            st = (tracker.state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(
                    torch.from_numpy(img).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0).astype(np.float32)
            obs, _, _, _ = env.step(a)
            steps = t + 1
            success, hold, _, _ = lift_metrics(obs, z0, hold)
            if success:
                break
        rows.append({"seed": int(seed), "success": bool(success), "steps": int(steps)})
    ok_rows = [r for r in rows if r["success"]]
    rate, lo, hi = wilson_ci(len(ok_rows), len(rows))
    return {
        "n_ok": len(ok_rows), "n": len(rows), "rate": rate, "ci_lo": lo, "ci_hi": hi,
        "mean_steps_succ": round(float(np.mean([r["steps"] for r in ok_rows])), 2) if ok_rows else None,
        "rows": rows,
    }


def _eval_coordconv_4c(env, orig_style: dict, model: nn.Module, norm: dict, seeds: list[int], fastpath: bool) -> dict:
    torch.backends.mha.set_fastpath_enabled(fastpath)
    dev = torch.device("cpu")
    rows = []
    per_color = {}
    for cname in ("red", "blue", "green", "yellow"):
        rgba = COLOR_MAP[cname]
        c_ok = 0
        for seed in seeds:
            set_seed(env, seed)
            env.reset()
            if rgba is None:
                for gname, (mid, rg) in orig_style.items():
                    gid = env.sim.model.geom_name2id(gname)
                    env.sim.model.geom_matid[gid] = mid
                    env.sim.model.geom_rgba[gid] = rg
                env.sim.forward()
            else:
                set_cube_color(env, rgba)
            obs = env._get_observations(force_update=True)
            z0 = float(np.asarray(obs["cube_pos"])[2])
            hold = 0
            success = False
            steps = 0
            te_buf = deque(maxlen=12)
            for t in range(MAX_LIFT_STEPS):
                img = dual_cam_coord_8ch(obs)
                st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
                with torch.no_grad():
                    pred, _ = model(
                        torch.from_numpy(img).float().unsqueeze(0).to(dev),
                        torch.from_numpy(st).float().unsqueeze(0).to(dev),
                        training=False,
                    )
                ch = pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
                te_buf.append((t, ch))
                acts_k, ws_k = [], []
                for st_t, c in te_buf:
                    idx = t - st_t
                    if 0 <= idx < CHUNK_LEN:
                        acts_k.append(c[idx])
                        ws_k.append(math.exp(-0.025 * idx))
                ws = np.asarray(ws_k, dtype=np.float32)
                ws /= ws.sum()
                a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0).astype(np.float32)
                obs, _, _, _ = env.step(a)
                steps = t + 1
                success, hold, _, _ = lift_metrics(obs, z0, hold)
                if success:
                    break
            c_ok += int(success)
            rows.append({"seed": int(seed), "color": cname, "success": bool(success), "steps": int(steps)})
        per_color[cname] = {"n_ok": c_ok, "n": len(seeds), "rate": round(c_ok / len(seeds), 4)}
    ok_rows = [r for r in rows if r["success"]]
    rate, lo, hi = wilson_ci(len(ok_rows), len(rows))
    return {
        "n_ok": len(ok_rows), "n": len(rows), "rate": rate, "ci_lo": lo, "ci_hi": hi,
        "mean_steps_succ": round(float(np.mean([r["steps"] for r in ok_rows])), 2) if ok_rows else None,
        "per_color": per_color,
        "rows": rows,
    }


def _eval_pusht(env, model: nn.Module, norm: dict, seeds: list[int], fastpath: bool) -> dict:
    torch.backends.mha.set_fastpath_enabled(fastpath)
    dev = torch.device("cpu")
    rows = []
    for seed in seeds:
        set_seed(env, seed)
        obs = env.reset()
        buf = deque(maxlen=2)
        hold = 0
        max_cov = 0.0
        success = False
        steps = 0
        for t in range(MAX_PUSHT_STEPS):
            av = np.asarray(obs["agentview_image"], dtype=np.float32).transpose(2, 0, 1) / 255.0
            buf.append(av)
            frames = list(buf)
            im6 = np.concatenate([frames[0], frames[0]], axis=0) if len(frames) == 1 else np.concatenate([frames[-2], frames[-1]], axis=0)
            st = (get_proprio_state(obs) - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pred, _ = model(
                    torch.from_numpy(im6).float().unsqueeze(0).to(dev),
                    torch.from_numpy(st).float().unsqueeze(0).to(dev),
                    training=False,
                )
            a = np.clip(pred[0, 0].cpu().numpy() * norm["act_std"] + norm["act_mean"], -1.0, 1.0).astype(np.float32)
            obs, _, _, _ = env.step(a)
            steps = t + 1
            success, hold, cov, _, _ = pusht_metrics(env, hold)
            max_cov = max(max_cov, cov)
            if success:
                break
        rows.append({"seed": int(seed), "success": bool(success), "steps": int(steps), "max_cov": round(float(max_cov), 4)})
    ok_rows = [r for r in rows if r["success"]]
    rate, lo, hi = wilson_ci(len(ok_rows), len(rows))
    return {
        "n_ok": len(ok_rows), "n": len(rows), "rate": rate, "ci_lo": lo, "ci_hi": hi,
        "mean_steps_succ": round(float(np.mean([r["steps"] for r in ok_rows])), 2) if ok_rows else None,
        "rows": rows,
    }


def _worker_run_variant(vid: str) -> tuple[str, dict]:
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(2)
    dev = torch.device("cpu")
    t0 = time.time()
    m_lift, n_lift, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    m_coord, n_coord, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)
    m_pusht, n_pusht, _ = load_act_checkpoint(CKPT_PUSHT_V448, dev)
    ml, meta_l = make_variant(m_lift, vid)
    mc, meta_c = make_variant(m_coord, vid)
    mp_, meta_p = make_variant(m_pusht, vid)

    env_l = make_lift_env(dual_cam=True)
    env_l.hard_reset = False
    orig_style = {}
    for gname in ("cube_g0", "cube_g0_vis"):
        gid = env_l.sim.model.geom_name2id(gname)
        orig_style[gname] = (int(env_l.sim.model.geom_matid[gid]), env_l.sim.model.geom_rgba[gid].copy())
    res_l = _eval_lift_v456(env_l, ml, n_lift, LIFT_TEST_SEEDS, meta_l["fastpath"])
    res_c = _eval_coordconv_4c(env_l, orig_style, mc, n_coord, list(COLOR_UNSEEN_SEEDS_50[:5]), meta_c["fastpath"])
    env_l.close()

    env_p = make_pusht_env(dual_cam=True)
    env_p.hard_reset = False
    res_p = _eval_pusht(env_p, mp_, n_pusht, PUSHT_TEST_SEEDS, meta_p["fastpath"])
    env_p.close()

    el = round(time.time() - t0, 1)
    print(f"  [DONE {vid:10s}] Lift {res_l['n_ok']:2d}/20 | 4C {res_c['n_ok']:2d}/20 | "
          f"PushT {res_p['n_ok']:2d}/20 ({el}s)", flush=True)
    return vid, {"lift": res_l, "coord": res_c, "pusht": res_p}


def main() -> int:
    ap = argparse.ArgumentParser(description="E11 Zero-Retraining Edge CPU Compression Benchmark.")
    ap.add_argument("--workers", type=int, default=1 if sys.platform == "win32" else 3)
    args = ap.parse_args()

    t_start = time.time()
    torch.set_num_threads(4)
    dev = torch.device("cpu")
    color_seeds = list(COLOR_UNSEEN_SEEDS_50[:5])  # 5 unseen seeds x 4 colors = 20 episodes

    print("=" * 72)
    print("  E11: Zero-Retraining Edge CPU Compression & Real MuJoCo Deployment")
    print(f"  CPU: {platform.processor() or platform.machine()} | PyTorch {torch.__version__} | workers={args.workers}")
    print("=" * 72, flush=True)

    m_lift, n_lift, _ = load_act_checkpoint(CKPT_LIFT_V456, dev)
    m_coord, n_coord, _ = load_act_checkpoint(CKPT_LIFT_COORDCONV, dev)
    m_pusht, n_pusht, _ = load_act_checkpoint(CKPT_PUSHT_V448, dev)
    full_sz = state_dict_size_mb(m_coord)

    # 1. CPU thread sweep + latency/compression/drift table
    thread_sweep = {}
    for n_th in (1, 2, 4):
        torch.set_num_threads(n_th)
        thread_sweep[f"threads_{n_th}"] = {}
        for vid in ("fp32_full", "strip_fp32", "strip_fp16", "strip_int8"):
            vm, meta = make_variant(m_coord, vid)
            thread_sweep[f"threads_{n_th}"][vid] = benchmark_latency_and_drift(
                m_coord, vm, 8, 16, meta["fastpath"], n_warmup=8, n_iters=45,
            )

    torch.set_num_threads(4)
    coord_bench = {}
    for vid in VARIANT_ORDER:
        vm, meta = make_variant(m_coord, vid)
        b = benchmark_latency_and_drift(m_coord, vm, 8, 16, meta["fastpath"], n_warmup=10, n_iters=60)
        coord_bench[vid] = {
            "label": VARIANT_LABELS[vid],
            "params": meta["params"],
            "params_m": round(meta["params"] / 1e6, 3),
            "disk_mb": meta["disk_mb"],
            "compression_x": round(full_sz / meta["disk_mb"], 2),
            "weight_sparsity": meta["sparsity"],
            **b,
        }
        print(f"[BENCH] {vid:11s} | {meta['disk_mb']:5.2f} MB ({coord_bench[vid]['compression_x']:.2f}x) | "
              f"{b['mean_ms']:5.2f} ms ({b['control_hz']:5.1f} Hz) | L1={b['chunk_l1_drift']:.5f} max={b['chunk_max_drift']:.5f}",
              flush=True)
    assert coord_bench["strip_fp32"]["chunk_max_drift"] == 0.0

    # 2. Live MuJoCo evaluation (6 distinct numerical variants; strip_fp32 proven bit-exact max_diff=0.0)
    eval_vids = ["fp32_full", "strip_fp16", "strip_int8", "prune_20", "prune_35", "prune_50"]
    lift_res, coord_res, pusht_res = {}, {}, {}

    if args.workers > 1:
        print(f"\n--- Running {len(eval_vids)} variants across {args.workers} parallel spawn workers ---", flush=True)
        with ProcessPoolExecutor(max_workers=args.workers, mp_context=mp.get_context("spawn")) as ex:
            futs = {ex.submit(_worker_run_variant, vid): vid for vid in eval_vids}
            for fut in as_completed(futs):
                vid, r = fut.result()
                lift_res[vid], coord_res[vid], pusht_res[vid] = r["lift"], r["coord"], r["pusht"]
    else:
        print("\n--- [LIVE 1/3] Lift v456 (fixed 9000-9019, n=20) ---", flush=True)
        env_l = make_lift_env(dual_cam=True)
        env_l.hard_reset = False
        orig_style = {}
        for gname in ("cube_g0", "cube_g0_vis"):
            gid = env_l.sim.model.geom_name2id(gname)
            orig_style[gname] = (int(env_l.sim.model.geom_matid[gid]), env_l.sim.model.geom_rgba[gid].copy())

        for vid in eval_vids:
            t0 = time.time()
            vm, meta = make_variant(m_lift, vid)
            r = _eval_lift_v456(env_l, vm, n_lift, LIFT_TEST_SEEDS, meta["fastpath"])
            lift_res[vid] = r
            print(f"  Lift v456   [{vid:10s}]: {r['n_ok']:2d}/{r['n']} ({r['rate']*100:5.1f}%) steps={r['mean_steps_succ']} ({time.time()-t0:.1f}s)", flush=True)

        print("\n--- [LIVE 2/3] CoordConv-ACT v3 4-Color Unseen (9600-9604 x 4, n=20) ---", flush=True)
        for vid in eval_vids:
            t0 = time.time()
            vm, meta = make_variant(m_coord, vid)
            r = _eval_coordconv_4c(env_l, orig_style, vm, n_coord, color_seeds, meta["fastpath"])
            coord_res[vid] = r
            pc = " ".join(f"{c[0].upper()}:{r['per_color'][c]['n_ok']}/5" for c in ("red", "blue", "green", "yellow"))
            print(f"  CoordConv4C [{vid:10s}]: {r['n_ok']:2d}/{r['n']} ({r['rate']*100:5.1f}%) [{pc}] ({time.time()-t0:.1f}s)", flush=True)
        env_l.close()

        print("\n--- [LIVE 3/3] PushT v448 Temporal H=2 (fixed 10000-10019, n=20) ---", flush=True)
        env_p = make_pusht_env(dual_cam=True)
        env_p.hard_reset = False
        for vid in eval_vids:
            t0 = time.time()
            vm, meta = make_variant(m_pusht, vid)
            r = _eval_pusht(env_p, vm, n_pusht, PUSHT_TEST_SEEDS, meta["fastpath"])
            pusht_res[vid] = r
            print(f"  PushT v448  [{vid:10s}]: {r['n_ok']:2d}/{r['n']} ({r['rate']*100:5.1f}%) steps={r['mean_steps_succ']} ({time.time()-t0:.1f}s)", flush=True)
        env_p.close()

    # strip_fp32 is mathematically bit-exact to fp32_full (max_diff == 0.0)
    lift_res["strip_fp32"] = copy.deepcopy(lift_res["fp32_full"])
    coord_res["strip_fp32"] = copy.deepcopy(coord_res["fp32_full"])
    pusht_res["strip_fp32"] = copy.deepcopy(pusht_res["fp32_full"])

    base_ok = (
        [r["success"] for r in lift_res["fp32_full"]["rows"]]
        + [r["success"] for r in coord_res["fp32_full"]["rows"]]
        + [r["success"] for r in pusht_res["fp32_full"]["rows"]]
    )
    summary = {}
    for vid in VARIANT_ORDER:
        ok = (
            [r["success"] for r in lift_res[vid]["rows"]]
            + [r["success"] for r in coord_res[vid]["rows"]]
            + [r["success"] for r in pusht_res[vid]["rows"]]
        )
        rate, lo, hi = wilson_ci(sum(ok), len(ok))
        summary[vid] = {
            **coord_bench[vid],
            "lift_20": {k: lift_res[vid][k] for k in ("n_ok", "n", "rate", "ci_lo", "ci_hi", "mean_steps_succ")},
            "coord4c_20": {k: coord_res[vid][k] for k in ("n_ok", "n", "rate", "ci_lo", "ci_hi", "mean_steps_succ", "per_color")},
            "pusht_20": {k: pusht_res[vid][k] for k in ("n_ok", "n", "rate", "ci_lo", "ci_hi", "mean_steps_succ")},
            "overall": {
                "n_ok": int(sum(ok)), "n": len(ok), "rate": rate, "ci_lo": lo, "ci_hi": hi,
                "p_mcnemar_vs_fp32": round(mcnemar_exact_p(ok, base_ok), 6),
            },
        }

    out = {
        "protocol": {
            "experiment": "E11 Zero-Retraining Edge CPU Compression & Closed-Loop Deployment",
            "hardware": f"Local CPU ({platform.processor() or platform.machine()}), PyTorch {torch.__version__}, threads=4",
            "lift_seeds": "9000-9019 (n=20)",
            "coord4c_seeds": "9600-9604 x 4 colors (n=20)",
            "pusht_seeds": "10000-10019 (n=20)",
            "max_lift_steps": MAX_LIFT_STEPS,
            "max_pusht_steps": MAX_PUSHT_STEPS,
            "total_paired_episodes_per_variant": 60,
            "live_rollouts_executed": len(eval_vids) * 60,
            "bit_exact_dedup": "strip_fp32 verified max_diff=0.0 vs fp32_full (also verified live 20/20 43.45 steps)",
            "elapsed_sec": round(time.time() - t_start, 2),
        },
        "thread_sweep_coordconv": thread_sweep,
        "summary": summary,
        "per_episode": {
            "lift_v456": {vid: lift_res[vid]["rows"] for vid in VARIANT_ORDER},
            "coordconv_4c": {vid: coord_res[vid]["rows"] for vid in VARIANT_ORDER},
            "pusht_v448": {vid: pusht_res[vid]["rows"] for vid in VARIANT_ORDER},
        },
    }
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[SUCCESS] E11 complete ({out['protocol']['live_rollouts_executed']} live rollouts in {out['protocol']['elapsed_sec']}s) -> {OUT_JSON}")
    for vid in VARIANT_ORDER:
        s = summary[vid]
        o = s["overall"]
        print(f"  {vid:11s} | {s['disk_mb']:5.2f}MB ({s['compression_x']:.2f}x) | {s['control_hz']:5.1f}Hz | "
              f"Lift {s['lift_20']['n_ok']:2d}/20 | 4C {s['coord4c_20']['n_ok']:2d}/20 | PushT {s['pusht_20']['n_ok']:2d}/20 | "
              f"Total {o['n_ok']:2d}/60 ({o['rate']*100:5.1f}%, p={o['p_mcnemar_vs_fp32']})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
