#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v450p: PushT 推理侧组合拳 DEV 筛选 (不重训, 不改判据)。

v448 的唯一失败 10005 与 v449p 的新失败 10014 是同一种病: 覆盖率曾冲到
0.90 / 0.8756 (高于 0.85), 但没能在门槛上连续保持 10 步 —— 末端在目标附近抖动。
v449p 的时间聚合只换了失败 seed, 说明单一平滑不够。

本轮同时测三种**可部署**的推理侧手段 (都不读环境真值):
  1) 多检查点动作平均 (TEMP2 + TEMP4 / TEMP2 + 锚点): 降低单模型的系统性偏置;
  2) 时间聚合深度 K (8 / 16);
  3) 执行端一阶低通 (EMA): a_exec = b*a_prev + (1-b)*a_pred, 抑制极限环。

预算/判据/成功阈值全部不变: MAX_STEPS=250, cov>=0.85, dist<=0.025, ang<=0.25, hold=10。
"""
import argparse
import json
import os
import sys
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("MUJOCO_GL", "egl")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS",
           "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import torch  # noqa: E402

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "single_env_rebuild"))

import eval_pusht_temporal as ev  # noqa: E402
from common_single import (PUSHT_HOLD_STEPS, get_state, make_pusht_env,  # noqa: E402
                           set_seed)
from common import MAX_STEPS, get_image  # noqa: E402


def run_arm(env, seed, models, norms, device, hist, cfg):
    K = cfg.get("K", 8)
    m = cfg.get("m", 0.02)
    beta = cfg.get("ema", 0.0)
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=hist)
    pending = {}
    hold = 0
    max_cov = 0.0
    ok_hist = []
    final_ok = False
    steps = 0
    a_prev = None
    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(get_image(obs))
        frames = ev.stack_frames(buf, hist)
        with torch.no_grad():
            raw_list = []
            for mdl, nm in zip(models, norms):
                sn = (st - nm["state_mean"]) / nm["state_std"]
                p = mdl.predict(frames, sn, device)
                raw_list.append(np.asarray(p * nm["act_std"] + nm["act_mean"],
                                           dtype=np.float32))
        pred = np.mean(np.stack(raw_list), 0)
        for j in range(pred.shape[0]):
            pending.setdefault(t + j, []).append((t, pred[j]))
        items = [(s, a) for (s, a) in pending.get(t, []) if t - s < max(K, 1)]
        if not items:
            raise RuntimeError("no pending action at t=%d" % t)
        if K <= 1:
            raw = items[-1][1]
        else:
            w = np.array([np.exp(-m * (t - s)) for s, _ in items], dtype=np.float32)
            A = np.stack([a for _, a in items]).astype(np.float32)
            raw = (A * w[:, None]).sum(0) / w.sum()
        pending.pop(t, None)
        a = np.asarray(raw, dtype=np.float32).copy()
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        if beta > 0.0 and a_prev is not None:
            a = (beta * a_prev + (1.0 - beta) * a).astype(np.float32)
        a_prev = a
        obs, _, _, _ = env.step(a)
        steps = t + 1
        cov, dist, ang = env.coverage()
        max_cov = max(max_cov, cov)
        ok = bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
        ok_hist.append(ok)
        hold = hold + 1 if ok else 0
        if hold >= PUSHT_HOLD_STEPS:
            final_ok = True
            break
    cov, dist, ang = env.coverage()
    tail = ok_hist[-40:]
    return dict(seed=seed, success=bool(final_ok), steps=steps,
                max_cov=round(float(max_cov), 4), final_cov=round(float(cov), 4),
                final_dist=round(float(dist), 4), final_ang=round(float(ang), 4),
                hold=hold, in_region_tail=int(sum(tail)), tail_len=len(tail),
                K=K, m=m, ema=beta)


def unit(task):
    cfg, seeds = task
    torch.set_num_threads(1)
    device = "cpu"
    env = make_pusht_env()
    models = []
    norms = []
    hist = 1
    for ck in cfg["ckpts"]:
        mdl, nm, _, h = ev.load_model(ck, device)
        models.append(mdl)
        norms.append(nm)
        hist = h
    rows = []
    try:
        for s in seeds:
            r = run_arm(env, s, models, norms, device, hist, cfg)
            r["arm"] = cfg["name"]
            rows.append(r)
    finally:
        if hasattr(env, "close"):
            env.close()
    n_ok = sum(r["success"] for r in rows)
    return dict(name=cfg["name"], rows=rows,
                summary=dict(n_episodes=len(rows), n_success=n_ok,
                             success_rate=n_ok / len(rows),
                             mean_max_cov=float(np.mean([r["max_cov"] for r in rows])),
                             mean_tail_in_region=float(np.mean([r["in_region_tail"] for r in rows])),
                             K=cfg.get("K", 8), m=cfg.get("m", 0.02),
                             ema=cfg.get("ema", 0.0), ckpts=cfg["ckpts"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    cfgs = json.load(open(args.configs))
    seeds = cfgs["seeds"]
    tasks = [(c, seeds) for c in cfgs["arms"]]
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(unit, tasks))
    out = dict(config=dict(seeds=seeds, workers=args.workers, max_steps=MAX_STEPS,
                           hold_steps=PUSHT_HOLD_STEPS,
                           criteria="cov>=0.85 and dist<=0.025 and ang<=0.25, hold 10"),
               summaries={}, rollouts=[], elapsed_sec=round(time.time() - t0, 1))
    for r in results:
        out["summaries"][r["name"]] = r["summary"]
        out["rollouts"].extend(r["rows"])
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[done] %.1fs -> %s" % (time.time() - t0, args.out))
    for k, v in out["summaries"].items():
        print("  %-16s %2d/%d cov=%.4f tail_in=%.1f" % (
            k, v["n_success"], v["n_episodes"], v["mean_max_cov"],
            v["mean_tail_in_region"]))


if __name__ == "__main__":
    main()
