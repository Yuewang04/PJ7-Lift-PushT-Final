#!/usr/bin/env python3
"""E9+ Research Upgrades: Continuous Soft-Adaptive-TE & 3-Seed Geometric Medoid Consensus.

Fixes two minor boundaries discovered in E9:
  1) E9a+ (`Soft-Adaptive-TE`): replaces hard TE-buffer clearing (which slightly lowered
     1.5 cm micro-push accuracy from 96.7% to 86.7%) with continuous innovation-modulated
     exponential forgetting exp(-gamma * max(0, s_xy - tau0)) on buffer age weights.
  2) E9c+ (`3-Seed Geometric Medoid`): replaces linear mean action averaging across
     multimodal seeds (which dipped 89.5% < 92.0%) with pairwise-distance medoid action
     selection, always executing an in-distribution physically valid seed trajectory.

100% Zero-Oracle (`DualCam + 16D Proprio`), strictly disjoint DEV (9650-9669) vs
unseen TEST (9600-9649 / 9600-9629), Wilson 95% CI & exact paired McNemar p-values.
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
    COLOR_MAP,
    COLOR_UNSEEN_SEEDS_50,
    EVIDENCE_DIR,
)
from pj7.envs import get_proprio_state, lift_metrics, make_lift_env, set_cube_color, set_seed  # noqa: E402
from pj7.models import load_act_checkpoint  # noqa: E402
from pj7.vision import dual_cam_coord_8ch  # noqa: E402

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


def compute_auroc(fail_labels: list[int], scores: list[float]) -> float:
    pairs = sorted(zip(scores, fail_labels), key=lambda x: x[0], reverse=True)
    n_pos = sum(fail_labels)
    n_neg = len(fail_labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    tp = fp = 0
    roc = [(0.0, 0.0)]
    prev_s = None
    for sc, lb in pairs:
        if prev_s is not None and sc != prev_s:
            roc.append((fp / n_neg, tp / n_pos))
        if lb == 1:
            tp += 1
        else:
            fp += 1
        prev_s = sc
    roc.append((1.0, 1.0))
    auc = 0.0
    for (x0, y0), (x1, y1) in zip(roc[:-1], roc[1:]):
        auc += (x1 - x0) * (y0 + y1) * 0.5
    return round(float(auc), 4)


def _init_worker(coord_ckpts: list[str]):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device("cpu")
    coord_models = [load_act_checkpoint(p, dev) for p in coord_ckpts]
    env = make_lift_env(dual_cam=True)
    orig_cube_style = {}
    for gname in ("cube_g0", "cube_g0_vis"):
        gid = env.sim.model.geom_name2id(gname)
        orig_cube_style[gname] = (int(env.sim.model.geom_matid[gid]), env.sim.model.geom_rgba[gid].copy())
    env.hard_reset = False
    _WORKER.update(dev=dev, coord_models=coord_models, env=env, orig_cube_style=orig_cube_style)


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


def _run_soft_te_task(task: tuple) -> dict:
    seed, color_name, push_cm, t_push, tau0, gamma = task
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

    hold = 0
    max_lift = 0.0
    # Store [start_t, chunk, accum_innovation_weight]
    te: deque[list] = deque(maxlen=12)
    prev_ch = None
    acts_hist = []
    min_forget = 1.0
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
        with torch.no_grad():
            pr, _ = model(
                torch.from_numpy(img).float().unsqueeze(0).to(dev),
                torch.from_numpy(st).float().unsqueeze(0).to(dev),
                training=False,
            )
        ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]

        if prev_ch is not None and len(te) > 0:
            s_xy = float(np.linalg.norm(ch[0, :2] - prev_ch[1, :2]))
            forget = math.exp(-gamma * max(0.0, s_xy - tau0))
            min_forget = min(min_forget, forget)
            if forget < 0.999:
                for entry in te:
                    entry[2] *= forget
        prev_ch = ch
        te.append([t, ch, 1.0])

        acts_k = []
        ws_k = []
        for st_t, c, aw in te:
            idx = t - st_t
            if 0 <= idx < CHUNK_LEN:
                acts_k.append(c[idx])
                ws_k.append(max(1e-6, aw) * math.exp(-0.025 * idx))
        ws = np.asarray(ws_k, dtype=np.float32)
        ws /= ws.sum()
        a = np.clip((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0), -1.0, 1.0)
        acts_hist.append(a)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, lift, _ = lift_metrics(obs, z0, hold)
        max_lift = max(max_lift, lift)
        if success:
            break

    da = np.diff(np.stack(acts_hist, axis=0), axis=0) if len(acts_hist) > 1 else np.zeros((1, 7), dtype=np.float32)
    jerk = float(np.linalg.norm(da[:, :3], axis=1).mean())
    return {
        "seed": int(seed),
        "push_cm": float(push_cm),
        "tau0": float(tau0),
        "gamma": float(gamma),
        "success": bool(success),
        "steps": int(steps),
        "max_lift": round(float(max_lift), 4),
        "jerk": round(jerk, 4),
        "min_forget": round(float(min_forget), 4),
    }


def _run_medoid_task(task: tuple) -> dict:
    seed, color_name = task
    env = _WORKER["env"]
    dev = _WORKER["dev"]
    models = _WORKER["coord_models"]

    set_seed(env, seed)
    env.reset()
    obs = _apply_cube_color(env, color_name)
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    tes = [deque(maxlen=12) for _ in range(len(models))]
    early_sigmas = []
    chosen_counts = [0] * len(models)
    success = False
    steps = 0

    for t in range(MAX_E9_STEPS):
        img = dual_cam_coord_8ch(obs)
        st_raw = get_proprio_state(obs)
        im_t = torch.from_numpy(img).float().unsqueeze(0).to(dev)
        seed_acts = []
        for mi, (m, norm, _) in enumerate(models):
            st = (st_raw - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pr, _ = m(im_t, torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
            ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            tes[mi].append((t, ch))
            acts_k = [c[t - st_t] for st_t, c in tes[mi] if 0 <= t - st_t < CHUNK_LEN]
            ws_k = [math.exp(-0.025 * (t - st_t)) for st_t, c in tes[mi] if 0 <= t - st_t < CHUNK_LEN]
            ws = np.asarray(ws_k, dtype=np.float32)
            ws /= ws.sum()
            seed_acts.append((np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0))

        stack = np.stack(seed_acts, axis=0)  # (3, 7)
        dmat = np.linalg.norm(stack[:, None, :3] - stack[None, :, :3], axis=-1)
        m_star = int(np.argmin(dmat.sum(axis=1)))
        chosen_counts[m_star] += 1
        a = np.clip(stack[m_star], -1.0, 1.0)
        if t < 16:
            early_sigmas.append(float(np.linalg.norm(stack.std(axis=0)[:3])))

        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, _, _ = lift_metrics(obs, z0, hold)
        if success:
            break

    return {
        "seed": int(seed),
        "color": color_name,
        "success": bool(success),
        "steps": int(steps),
        "early_sigma16": round(float(np.mean(early_sigmas)) if early_sigmas else 0.0, 5),
        "chosen_counts": chosen_counts,
    }


def _summarize(rows: list[dict]) -> dict:
    n = len(rows)
    n_ok = sum(1 for r in rows if r["success"])
    rate, lo, hi = wilson_ci(n_ok, n)
    ok_steps = [r["steps"] for r in rows if r["success"]]
    out = {"n_ok": n_ok, "n": n, "rate": rate, "ci_lo": lo, "ci_hi": hi, "mean_steps": round(float(np.mean(ok_steps)), 2) if ok_steps else None}
    if rows and "jerk" in rows[0]:
        out["mean_jerk"] = round(float(np.mean([r["jerk"] for r in rows])), 4)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="E9+ Research Upgrades: Soft-Adaptive-TE & 3-Seed Medoid Consensus.")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e9_plus_soft_te_and_medoid.json"))
    ap.add_argument("--coord-ckpts", nargs="+", default=[])
    args = ap.parse_args()

    ckpts = list(args.coord_ckpts)
    if not ckpts:
        data_root = Path(os.environ["PJ7_DATA_ROOT"]) if "PJ7_DATA_ROOT" in os.environ else REPO_ROOT
        c_list = [str(CKPT_LIFT_COORDCONV)]
        for sd in (2222, 3333):
            p1 = REPO_ROOT / "03_代码与复现" / "checkpoints" / f"lift_colrand_v3_coord8_s{sd}_step12000.pt"
            p2 = data_root / "results" / "redo_v80" / f"lift_colrand_v3_coord8_s{sd}_step12000.pt"
            if p1.is_file():
                c_list.append(str(p1))
            elif p2.is_file():
                c_list.append(str(p2))
        ckpts = c_list
    assert len(ckpts) == 3, f"Need 3 CoordConv-ACT checkpoints, found {ckpts}"

    # Load frozen E9 & E4 baselines for exact paired McNemar comparison
    e9_base = json.loads((EVIDENCE_DIR / "ext_e9_robustness_and_ensemble.json").read_text(encoding="utf-8"))
    e4_base = json.loads((EVIDENCE_DIR / "ext_lift_color_v3_coord_3seed.json").read_text(encoding="utf-8"))

    t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.workers, initializer=_init_worker, initargs=(ckpts,)) as pool:
        # 1. DEV calibration of Soft-Adaptive-TE (9650-9669, n=20)
        cands = [(0.30, 8.0), (0.34, 8.0), (0.38, 10.0), (0.42, 12.0)]
        dev_tasks = [(s, "blue", amp, 8, t0_, gm) for (t0_, gm) in cands for amp in (0.0, 3.5) for s in DEV_SEEDS_20]
        dev_res = pool.map(_run_soft_te_task, dev_tasks)
        dev_tbl = {}
        best_cfg, best_score = None, (-1, -1.0)
        for t0_, gm in cands:
            r0 = [r for r in dev_res if r["tau0"] == t0_ and r["gamma"] == gm and r["push_cm"] == 0.0]
            r35 = [r for r in dev_res if r["tau0"] == t0_ and r["gamma"] == gm and r["push_cm"] == 3.5]
            k0 = sum(1 for r in r0 if r["success"])
            k35 = sum(1 for r in r35 if r["success"])
            jk0 = round(float(np.mean([r["jerk"] for r in r0])), 4)
            key = f"tau0_{t0_}_g_{int(gm)}"
            dev_tbl[key] = {"tau0": t0_, "gamma": gm, "ok_0cm": k0, "ok_3.5cm": k35, "sum": k0 + k35, "jerk_0cm": jk0}
            sc = (k0 + k35, -jk0)
            if sc > best_score:
                best_score = sc
                best_cfg = (t0_, gm)
        print(f"[E9a+ DEV] selected={best_cfg} -> {dev_tbl}", flush=True)

        # 2. Unseen clean 50-seed test (9600-9649) + Multi-amplitude push test (9600-9629, n=30 x 5)
        tau0_s, gamma_s = best_cfg
        clean_tasks = [(s, "blue", 0.0, 8, tau0_s, gamma_s) for s in TEST_SEEDS_50]
        clean_rows = sorted(pool.map(_run_soft_te_task, clean_tasks), key=lambda x: x["seed"])
        clean_sum = _summarize(clean_rows)

        amps = [0.0, 1.5, 2.5, 3.5, 4.2]
        pt_tasks = [(s, "blue", amp, 8, tau0_s, gamma_s) for amp in amps for s in TEST_SEEDS_30]
        pt_rows = pool.map(_run_soft_te_task, pt_tasks)
        pt_sum = {}
        for amp in amps:
            ak = f"{amp:.1f}cm"
            sub = sorted([r for r in pt_rows if r["push_cm"] == amp], key=lambda x: x["seed"])
            d = _summarize(sub)
            soft_ok = [r["success"] for r in sub]
            # Pairwise vs E9 hard adaptive_TE & fixed_TE12 on exact same TEST_SEEDS_30
            te12_ok = [r["success"] for r in sorted([x for x in e9_base["raw_e9a_perturbation"] if x["push_cm"] == amp and x["policy"] == "fixed_TE12"], key=lambda z: z["seed"])]
            hard_ok = [r["success"] for r in sorted([x for x in e9_base["raw_e9a_perturbation"] if x["push_cm"] == amp and x["policy"] == "adaptive_TE"], key=lambda z: z["seed"])]
            d["p_soft_vs_te12"] = round(mcnemar_exact_p(soft_ok, te12_ok), 6)
            d["p_soft_vs_hard_adp"] = round(mcnemar_exact_p(soft_ok, hard_ok), 6)
            pt_sum[ak] = d
        print("[E9a+ PERT n=30]", {a: f"{d['n_ok']}/30" for a, d in pt_sum.items()}, flush=True)

        # 3. E9c+ 3-Seed Geometric Medoid Consensus (4 colors x 50 = 200)
        med_tasks = [(s, col) for col in ("red", "blue", "green", "yellow") for s in TEST_SEEDS_50]
        med_rows = pool.map(_run_medoid_task, med_tasks)
        per_col = {}
        for col in ("red", "blue", "green", "yellow"):
            per_col[col] = _summarize([r for r in med_rows if r["color"] == col])
        med_all = _summarize(med_rows)
        med_ok = [r["success"] for r in sorted(med_rows, key=lambda x: (x["color"], x["seed"]))]

        mean_ok = [r["success"] for r in sorted(e9_base["e9c_ensemble_and_uncertainty_200"]["rows"], key=lambda x: (x["color"], x["seed"]))]
        s1111_ok = []
        for col in ("red", "blue", "green", "yellow"):
            col_rows = sorted(e4_base["details"]["s1111"]["evals"][col]["rows"], key=lambda x: x["seed"])
            s1111_ok.extend([bool(x["success"]) for x in col_rows])

        med_all["p_medoid_vs_linear_mean"] = round(mcnemar_exact_p(med_ok, mean_ok), 6)
        med_all["p_medoid_vs_s1111"] = round(mcnemar_exact_p(med_ok, s1111_ok), 6)
        med_all["auroc_early_sigma16"] = compute_auroc([0 if r["success"] else 1 for r in med_rows], [r["early_sigma16"] for r in med_rows])

        ranked = sorted(med_rows, key=lambda r: r["early_sigma16"])
        sel_tbl = {}
        for pct in (100, 95, 90, 85, 80):
            m = int(round(len(ranked) * pct / 100.0))
            sub_s = ranked[:m]
            k_s = sum(1 for r in sub_s if r["success"])
            rt_s, lo_s, hi_s = wilson_ci(k_s, m)
            sel_tbl[f"{pct}%"] = {"n": m, "n_ok": k_s, "acc": rt_s, "ci_lo": lo_s, "ci_hi": hi_s}
        print("[E9c+ MEDOID n=200]", med_all, {c: d["n_ok"] for c, d in per_col.items()}, flush=True)

    payload = {
        "protocol": {
            "env": "Lift DualCam 8ch CoordConv-ACT v3",
            "dev_seeds": "9650-9669 (n=20)",
            "test_seeds_30": "9600-9629 (n=30)",
            "test_seeds_50": "9600-9649 (n=50)",
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "e9a_plus_soft_te": {
            "dev_calibration": dev_tbl,
            "best_cfg": {"tau0": tau0_s, "gamma": gamma_s},
            "clean_50": clean_sum,
            "perturbation_30": pt_sum,
        },
        "e9c_plus_medoid_200": {
            "overall_200": med_all,
            "per_color": per_col,
            "selective_execution": sel_tbl,
        },
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] {out_p} in {payload['protocol']['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
