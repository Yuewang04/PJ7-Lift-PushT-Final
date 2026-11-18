#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v449p: PushT 推理侧时间聚合 (temporal ensembling) —— 不重训, 不改协议。

动机 (来自 v448 一次性盲测): 唯一失败 seed 10005 的 final_dist=0.96cm、
final_ang=0.147rad 都在判据内, 但 cov=0.8335 卡在 0.85 门槛下 (max 0.9001),
即失败发生在「最后一点对齐的抖动」而不是「走不到」。

做法: ACT 在 replan=1 时每步产出一个 32 步动作块, 相邻块对同一时刻有多个重叠预测。
对当前时刻 t, 取最近 K 个块的预测做指数加权平均 (权重 exp(-m*(t-s))), 再反归一化执行。
每个 episode 的预算/判据/成功阈值全部不变 (MAX_STEPS=250, cov>=0.85, dist<=0.025,
ang<=0.25, hold=10)。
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


def run_agg(env, seed, model, norm, device, hist, K=1, m=0.01):
    set_seed(env, seed)
    obs = env.reset()
    buf = deque(maxlen=hist)
    pending = {}
    hold = 0
    max_cov = 0.0
    final_ok = False
    steps = 0
    for t in range(MAX_STEPS):
        st = get_state(obs)
        buf.append(get_image(obs))
        sn = (st - norm["state_mean"]) / norm["state_std"]
        with torch.no_grad():
            pred = model.predict(ev.stack_frames(buf, hist), sn, device)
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
        a = np.asarray(raw * norm["act_std"] + norm["act_mean"], dtype=np.float32).copy()
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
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
    return dict(seed=seed, success=bool(final_ok), steps=steps,
                max_cov=round(float(max_cov), 4), final_cov=round(float(cov), 4),
                final_dist=round(float(dist), 4), final_ang=round(float(ang), 4),
                hold=hold, K=K, m=m)


def unit(task):
    cfg, seeds = task
    torch.set_num_threads(1)
    device = "cpu"
    env = make_pusht_env()
    m_, n_, _, hist = ev.load_model(cfg["ckpt"], device)
    rows = []
    try:
        for s in seeds:
            r = run_agg(env, s, m_, n_, device, hist, K=cfg["K"], m=cfg.get("m", 0.01))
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
                             K=cfg["K"], m=cfg.get("m", 0.01), ckpt=cfg["ckpt"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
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
        print("  %-22s %d/%d cov=%.4f" % (k, v["n_success"], v["n_episodes"],
                                          v["mean_max_cov"]))


if __name__ == "__main__":
    main()
