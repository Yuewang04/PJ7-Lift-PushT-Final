#!/usr/bin/env python3
"""E9c++: Trajectory-Coherent Locked 3-Seed Consensus (Zero-Oracle DualCam).

In E9c/E9c+, both linear averaging (89.5%) and frame-by-frame geometric medoid
(88.5%) fell short of the single best seed / 3-seed single-model mean (92.0%) due
to multimodal averaging blur or step-wise hard switching across symmetric detour
modes. E9c++ resolves mode-jumping jitter while keeping multi-seed agreement for
failure risk estimation (`early_sigma16`) by testing 3 trajectory-coherent locking
rules strictly on DEV (9650-9669 x 4 colors, n=80), freezing the DEV winner, and
evaluating ONCE on unseen TEST (9600-9649 x 4 colors, n=200):
  1. `lock_w1`: lock the t=0 8-step chunk medoid seed for the full episode.
  2. `lock_w6`: execute t=0 medoid during t=0..5 while warming all 3 TE buffers,
                then lock the cumulative 6-step medoid at t=6 for t>=6.
  3. `hyst_medoid`: follow active leader and switch only if an alternate seed
                achieves < 0.65x pairwise chunk distance for 3 consecutive steps.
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
TEST_SEEDS_50 = list(COLOR_UNSEEN_SEEDS_50)
COLORS = ("red", "blue", "green", "yellow")
MAX_STEPS = 200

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


def _init_worker(coord_ckpts: list[str], device_str: str):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    torch.set_num_threads(1)
    dev = torch.device(device_str)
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


def _te_action(te_buf: deque, t: int) -> np.ndarray:
    acts_k = [c[t - st_t] for st_t, c in te_buf if 0 <= t - st_t < CHUNK_LEN]
    ws_k = [math.exp(-0.025 * (t - st_t)) for st_t, c in te_buf if 0 <= t - st_t < CHUNK_LEN]
    ws = np.asarray(ws_k, dtype=np.float32)
    ws /= ws.sum()
    return (np.stack(acts_k, axis=0) * ws[:, None]).sum(axis=0)


def _run_locked_task(task: tuple) -> dict:
    seed, color_name, mode = task
    env = _WORKER["env"]
    dev = _WORKER["dev"]
    models = _WORKER["coord_models"]
    n_models = len(models)

    set_seed(env, seed)
    env.reset()
    obs = _apply_cube_color(env, color_name)
    z0 = float(np.asarray(obs["cube_pos"])[2])
    hold = 0
    tes = [deque(maxlen=12) for _ in range(n_models)]

    leader: int | None = None
    locked_final = False
    cum_dist = np.zeros(n_models, dtype=np.float64)
    cand_leader: int | None = None
    cand_streak = 0
    switches = 0
    early_sigmas = []
    acts_hist = []
    success = False
    steps = 0

    for t in range(MAX_STEPS):
        need_all = (t < 16) or (not locked_final)
        img = dual_cam_coord_8ch(obs)
        st_raw = get_proprio_state(obs)
        im_t = torch.from_numpy(img).float().unsqueeze(0).to(dev)

        indices = range(n_models) if need_all else (leader,)
        chunks: dict[int, np.ndarray] = {}
        te_acts: dict[int, np.ndarray] = {}
        for mi in indices:
            m, norm, _ = models[mi]
            st = (st_raw - norm["state_mean"]) / norm["state_std"]
            with torch.no_grad():
                pr, _ = m(im_t, torch.from_numpy(st).float().unsqueeze(0).to(dev), training=False)
            ch = pr[0].cpu().numpy() * norm["act_std"] + norm["act_mean"]
            chunks[mi] = ch
            tes[mi].append((t, ch))
            te_acts[mi] = _te_action(tes[mi], t)

        if len(chunks) == n_models:
            # 8-step xyz chunk pairwise distance across the 3 seeds
            c_xyz = np.stack([chunks[i][:8, :3] for i in range(n_models)], axis=0)
            dist_row = np.zeros(n_models, dtype=np.float64)
            for i in range(n_models):
                for j in range(n_models):
                    if i != j:
                        dist_row[i] += float(np.linalg.norm(c_xyz[i] - c_xyz[j]))
            if t < 16:
                a_stack = np.stack([te_acts[i] for i in range(n_models)], axis=0)
                early_sigmas.append(float(np.linalg.norm(a_stack.std(axis=0)[:3])))

            if mode == "lock_w1":
                if t == 0:
                    leader = int(np.argmin(dist_row))
                    locked_final = True
            elif mode == "lock_w6":
                cum_dist += dist_row
                if t == 0:
                    leader = int(np.argmin(dist_row))
                elif t == 6:
                    new_l = int(np.argmin(cum_dist))
                    if new_l != leader:
                        switches += 1
                    leader = new_l
                    locked_final = True
            elif mode == "hyst_medoid":
                best_now = int(np.argmin(dist_row))
                if leader is None:
                    leader = best_now
                elif best_now != leader and dist_row[best_now] < 0.65 * dist_row[leader]:
                    if best_now == cand_leader:
                        cand_streak += 1
                    else:
                        cand_leader = best_now
                        cand_streak = 1
                    if cand_streak >= 3:
                        leader = best_now
                        switches += 1
                        cand_leader = None
                        cand_streak = 0
                else:
                    cand_leader = None
                    cand_streak = 0
            else:
                raise ValueError(f"Unknown mode: {mode}")

        assert leader is not None
        a = np.clip(te_acts[leader], -1.0, 1.0)
        acts_hist.append(a)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        success, hold, _, _ = lift_metrics(obs, z0, hold)
        if success:
            break

    da = np.diff(np.stack(acts_hist, axis=0), axis=0) if len(acts_hist) > 1 else np.zeros((1, 7), dtype=np.float32)
    jerk = float(np.linalg.norm(da[:, :3], axis=1).mean())
    return {
        "seed": int(seed),
        "color": color_name,
        "mode": mode,
        "success": bool(success),
        "steps": int(steps),
        "jerk": round(jerk, 4),
        "switches": int(switches),
        "final_leader": int(leader if leader is not None else 0),
        "early_sigma16": round(float(np.mean(early_sigmas)) if early_sigmas else 0.0, 5),
    }


def _summarize(rows: list[dict]) -> dict:
    n = len(rows)
    n_ok = sum(1 for r in rows if r["success"])
    rate, lo, hi = wilson_ci(n_ok, n)
    ok_steps = [r["steps"] for r in rows if r["success"]]
    hist = [sum(1 for r in rows if r["final_leader"] == i) for i in range(3)]
    return {
        "n_ok": n_ok,
        "n": n,
        "rate": rate,
        "ci_lo": lo,
        "ci_hi": hi,
        "mean_steps": round(float(np.mean(ok_steps)), 2) if ok_steps else None,
        "mean_jerk": round(float(np.mean([r["jerk"] for r in rows])), 4) if rows else None,
        "mean_switches": round(float(np.mean([r["switches"] for r in rows])), 3) if rows else None,
        "chosen_leader_hist": hist,
    }


def _resolve_ckpts(explicit: list[str]) -> list[str]:
    if explicit:
        assert len(explicit) == 3, f"Need 3 CoordConv-ACT checkpoints, got {explicit}"
        return explicit
    data_root = Path(os.environ["PJ7_DATA_ROOT"]) if "PJ7_DATA_ROOT" in os.environ else REPO_ROOT
    c_list = [str(CKPT_LIFT_COORDCONV)]
    for sd in (2222, 3333):
        p1 = CODE_DIR / "checkpoints" / f"lift_colrand_v3_coord8_s{sd}_step12000.pt"
        p2 = data_root / "results" / "redo_v80" / f"lift_colrand_v3_coord8_s{sd}_step12000.pt"
        if p1.is_file():
            c_list.append(str(p1))
        elif p2.is_file():
            c_list.append(str(p2))
    assert len(c_list) == 3, f"Need 3 CoordConv-ACT checkpoints, found {c_list}"
    return c_list


def main() -> int:
    ap = argparse.ArgumentParser(description="E9c++: Trajectory-Coherent Locked 3-Seed Consensus.")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--device", type=str, default="cpu", choices=("cpu", "cuda"))
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e9c_locked_consensus.json"))
    ap.add_argument("--coord-ckpts", nargs="+", default=[])
    args = ap.parse_args()

    ckpts = _resolve_ckpts(list(args.coord_ckpts))
    e9_base = json.loads((EVIDENCE_DIR / "ext_e9_robustness_and_ensemble.json").read_text(encoding="utf-8"))
    e4_base = json.loads((EVIDENCE_DIR / "ext_lift_color_v3_coord_3seed.json").read_text(encoding="utf-8"))

    t0 = time.time()
    modes = ("lock_w1", "lock_w6", "hyst_medoid")
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.workers, initializer=_init_worker, initargs=(ckpts, args.device)) as pool:
        # 1. DEV comparison (9650-9669 x 4 colors = 80 per mode)
        dev_tasks = [(s, col, md) for md in modes for col in COLORS for s in DEV_SEEDS_20]
        dev_rows = pool.map(_run_locked_task, dev_tasks)
        dev_tbl = {}
        best_mode = None
        best_key = (-1, -1.0, -1.0)
        for md in modes:
            sub = [r for r in dev_rows if r["mode"] == md]
            summ = _summarize(sub)
            dev_tbl[md] = summ
            score = (summ["n_ok"], -summ["mean_jerk"], -summ["mean_switches"])
            if score > best_key:
                best_key = score
                best_mode = md
        print(f"[E9c++ DEV n=80] winner={best_mode} -> { {m: (d['n_ok'], d['mean_jerk'], d['mean_switches']) for m, d in dev_tbl.items()} }", flush=True)

        # 2. Blind TEST once with frozen DEV winner (9600-9649 x 4 colors = 200)
        assert best_mode is not None
        test_tasks = [(s, col, best_mode) for col in COLORS for s in TEST_SEEDS_50]
        test_rows = sorted(pool.map(_run_locked_task, test_tasks), key=lambda x: (x["color"], x["seed"]))

    per_col = {col: _summarize([r for r in test_rows if r["color"] == col]) for col in COLORS}
    overall = _summarize(test_rows)
    locked_ok = [r["success"] for r in test_rows]

    mean_ok = [
        r["success"]
        for r in sorted(e9_base["e9c_ensemble_and_uncertainty_200"]["rows"], key=lambda x: (x["color"], x["seed"]))
    ]
    overall["p_vs_linear_mean"] = round(mcnemar_exact_p(locked_ok, mean_ok), 6)

    for sd_key in ("s1111", "s2222", "s3333"):
        sd_ok = []
        for col in COLORS:
            col_rows = sorted(e4_base["details"][sd_key]["evals"][col]["rows"], key=lambda x: x["seed"])
            sd_ok.extend([bool(x["success"]) for x in col_rows])
        overall[f"n_ok_{sd_key}"] = sum(1 for x in sd_ok if x)
        overall[f"p_vs_{sd_key}"] = round(mcnemar_exact_p(locked_ok, sd_ok), 6)

    overall["auroc_early_sigma16"] = compute_auroc(
        [0 if r["success"] else 1 for r in test_rows],
        [r["early_sigma16"] for r in test_rows],
    )

    ranked = sorted(test_rows, key=lambda r: r["early_sigma16"])
    sel_tbl = {}
    for pct in (100, 95, 90, 85, 80):
        m = int(round(len(ranked) * pct / 100.0))
        sub_s = ranked[:m]
        k_s = sum(1 for r in sub_s if r["success"])
        rt_s, lo_s, hi_s = wilson_ci(k_s, m)
        sel_tbl[f"{pct}%"] = {"n": m, "n_ok": k_s, "acc": rt_s, "ci_lo": lo_s, "ci_hi": hi_s}

    print(f"[E9c++ TEST n=200] {best_mode} -> {overall} per_color={ {c: d['n_ok'] for c, d in per_col.items()} }", flush=True)

    payload = {
        "protocol": {
            "env": "Lift DualCam 8ch CoordConv-ACT v3 (Zero-Oracle)",
            "dev_seeds": "9650-9669 x 4 colors (n=80 per candidate)",
            "test_seeds": "9600-9649 x 4 colors (n=200, evaluated once with DEV winner)",
            "device": args.device,
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "dev_selection": dev_tbl,
        "selected_mode": best_mode,
        "test_200": {
            "overall_200": overall,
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
