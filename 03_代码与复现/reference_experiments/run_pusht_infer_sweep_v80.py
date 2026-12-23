#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Round 80: PushT strictly single-episode, zero-reset inference-side sweep on a fresh DEV band.

Frozen before running: checkpoint set, seed band, action transforms, replan schedules.
No fixed TEST band (10000-10019) and no previous DEV band (71300-71499) is touched.
CPU only: does not touch the user's GPU training jobs.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from collections import deque
from multiprocessing import Pool

import numpy as np
import torch

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

ROOT = os.environ.get("PJ7_DATA_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _compat  # noqa: F401
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))
sys.path.insert(0, os.path.join(ROOT, "scripts_v454"))

from common import MAX_STEPS  # noqa: E402
from common_single import PUSHT_HOLD_STEPS, get_state, set_seed  # noqa: E402
import eval_pusht_avtemp as epa  # noqa: E402

CKPTS = {
    "v448": os.path.join(os.path.dirname(__file__), "..", "checkpoints", "pusht_v448_temporal_h2_48k.pt"),
    "v462b": os.path.join(ROOT, "results/v462/pusht_avtemp48k_s2222.pt"),
    "v462c": os.path.join(ROOT, "results/v462/pusht_avtemp48k_s3333.pt"),
    "v461a": os.path.join(ROOT, "results/v461/pusht_avtemp192k_s1111.pt"),
}

# name -> (models, replan, xy_scale, xyz_scale, adaptive)
CONFIGS = {
    "anchor_R1":            (["v448"], 1, 1.0, 1.0, None),
    "static_R2":            (["v448"], 2, 1.0, 1.0, None),
    "static_R3":            (["v448"], 3, 1.0, 1.0, None),
    "static_R6":            (["v448"], 6, 1.0, 1.0, None),
    "xy_0p90":              (["v448"], 1, 0.90, 1.0, None),
    "xy_1p10":              (["v448"], 1, 1.10, 1.0, None),
    "xyz_0p95":             (["v448"], 1, 1.0, 0.95, None),
    "xyz_1p05":             (["v448"], 1, 1.0, 1.05, None),
    "ens_448_462b":         (["v448", "v462b"], 1, 1.0, 1.0, None),
    "ens_448_462bc":        (["v448", "v462b", "v462c"], 1, 1.0, 1.0, None),
    "ens_448_461":          (["v448", "v461a"], 1, 1.0, 1.0, None),
    "covplateau_R4":        (["v448"], 1, 1.0, 1.0, "cov_plateau"),
}

_W = {}


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _init(name):
    torch.set_num_threads(1)
    models, norms = [], []
    for key in CONFIGS[name][0]:
        m, norm, _cfg = epa.load_model(CKPTS[key], torch.device("cpu"))
        models.append(m)
        norms.append(norm)
    _W.update(name=name, models=models, norms=norms, env=epa.make_env())


def _infer(st, buf):
    sn = (st - _W["norms"][0]["state_mean"]) / _W["norms"][0]["state_std"]
    img = epa.stack_av(buf, 2)
    im = torch.from_numpy(img).float().unsqueeze(0)
    sv = torch.from_numpy(np.asarray(sn, dtype=np.float32)).unsqueeze(0)
    out = []
    with torch.no_grad():
        for m, norm in zip(_W["models"], _W["norms"]):
            pred, _ = m(im, sv, training=False)
            out.append(pred[0].cpu().numpy() * norm["act_std"] + norm["act_mean"])
    return np.mean(out, axis=0)


def rollout(seed):
    name = _W["name"]
    _models, base_r, sxy, sxyz, adaptive = CONFIGS[name]
    env = _W["env"]
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=2)
    pred = None
    chunk_anchor = 0
    cur_r = base_r
    switched = False
    cov_hist = deque(maxlen=20)
    hold = 0
    max_cov = 0.0
    final_ok = False
    steps = 0

    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(epa.av_chw(obs))
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        cov_hist.append(float(cov))

        if adaptive == "cov_plateau" and (not switched) and t >= 60 and len(cov_hist) == 20:
            if max(cov_hist) - min(cov_hist) < 0.002:
                switched = True
                cur_r = 4
                chunk_anchor = t

        offset = t - chunk_anchor
        if pred is None or offset >= cur_r:
            pred = _infer(st, buf)
            chunk_anchor = t
            offset = 0
        a = np.asarray(pred[offset], dtype=np.float32).copy()
        a[:2] *= sxy
        a[:3] *= sxyz
        a[:7] = np.clip(a[:7], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        hold = hold + 1 if ok else 0
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            break

    cov, dist, ang = env.coverage()
    return dict(seed=seed, success=final_ok, steps=steps,
                max_cov=round(float(max_cov), 4),
                final_cov=round(float(cov), 4),
                final_dist=round(float(dist), 4),
                final_ang=round(float(ang), 4),
                switched=switched)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=71500)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--configs", default="", help="comma-separated subset of CONFIGS")
    ap.add_argument("--out", default=os.path.join(ROOT, "results/redo_v80/pusht_infer_sweep_dev.json"))
    args = ap.parse_args()
    active = [c for c in CONFIGS if (not args.configs or c in args.configs.split(","))]

    out_dir = os.path.dirname(args.out)
    os.makedirs(out_dir, exist_ok=True)
    script_sha = _sha(os.path.abspath(__file__))
    prereg = {
        "experiment": "round80_pusht_single_episode_inference_sweep",
        "script_sha256": script_sha,
        "ckpt_sha256": {k: _sha(v) for k, v in CKPTS.items()},
        "seed_band": f"{args.start}-{args.start + args.n - 1}",
        "n": args.n,
        "zero_reset": True,
        "max_steps": MAX_STEPS,
        "hold_steps": PUSHT_HOLD_STEPS,
        "configs": {k: {"models": v[0], "replan": v[1], "xy_scale": v[2],
                        "xyz_scale": v[3], "adaptive": v[4]} for k, v in CONFIGS.items()},
        "excluded_bands": ["10000-10019 (fixed TEST)", "71300-71499 (round77 DEV)"],
        "device": "cpu",
    }
    with open(os.path.join(out_dir, "prereg_pusht_infer_sweep.json"), "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)

    seeds = list(range(args.start, args.start + args.n))
    results = {}
    for name in active:
        t0 = time.time()
        with Pool(args.workers, initializer=_init, initargs=(name,)) as pool:
            rows = pool.map(rollout, seeds)
        n_ok = sum(r["success"] for r in rows)
        succ_steps = [r["steps"] for r in rows if r["success"]]
        summary = {
            "n_ok": n_ok,
            "n_total": len(rows),
            "success_rate": round(n_ok / len(rows), 4),
            "mean_steps_succ": round(float(np.mean(succ_steps)), 2) if succ_steps else None,
            "mean_max_cov": round(float(np.mean([r["max_cov"] for r in rows])), 4),
            "n_switched": sum(r["switched"] for r in rows),
            "elapsed_sec": round(time.time() - t0, 2),
        }
        results[name] = {"summary": summary, "rows": rows}
        print(f"[{name}] {n_ok}/{len(rows)} ({n_ok/len(rows)*100:.1f}%) "
              f"steps={summary['mean_steps_succ']} cov={summary['mean_max_cov']:.4f} "
              f"t={summary['elapsed_sec']}s", flush=True)

    with open(args.out, "w") as f:
        json.dump({"prereg": prereg,
                   "summary": {k: v["summary"] for k, v in results.items()},
                   "full": results}, f, indent=2, ensure_ascii=False)
    print("DONE ->", args.out, flush=True)


if __name__ == "__main__":
    main()
