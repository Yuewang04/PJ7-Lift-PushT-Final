"""进阶选做: 推 T 闭环评测。

评测口径(预先固定, 与 Lift 一样写死在脚本里):
  - 主成功判据: 目标覆盖率 >= 0.90 且连续保持 >= 5 步
  - 单 episode 上限 300 步, 20 个固定测试初态 seed 10000–10019
  - 同时报告环境自带 is_success、最终/最大覆盖率(连续指标)与 >=0.80 触发率
对照: 示范数量 20 / 50 条 + 动作块执行长度 32 / 1 步, 另加随机策略下界。
"""
import os
import sys
import csv
import json
import glob
import time
import argparse
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import torch
import cv2
import gymnasium as gym
import gym_pusht

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from act_model import ACT

ROOT = os.path.dirname(HERE)
PDIR = os.path.join(ROOT, "06_pusht")
TEST_SEEDS = list(range(10000, 10020))
COV_TH, HOLD_STEPS, MAX_STEPS, CAM = 0.90, 5, 300, 96


def load_model(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"]).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
    return m, norm, ck


def pixels_of(obs):
    im = np.asarray(obs["pixels"], dtype=np.uint8)
    if im.shape[:2] != (CAM, CAM):
        im = cv2.resize(im, (CAM, CAM), interpolation=cv2.INTER_AREA)
    return im


def classify(max_cov, max_hold, success):
    if success:
        return "success"
    if max_cov < 0.30:
        return "未接触/推动不足"
    if max_cov < 0.60:
        return "推动但未接近目标"
    if max_cov < COV_TH:
        return "接近但对齐不足"
    return "到位但未稳定保持"


def run_episode(env, model, norm, device, seed, replan, kind):
    obs, info = env.reset(seed=seed)
    pred = None
    hold = max_hold = 0
    max_cov = 0.0
    cov80 = False
    official = False
    success = False
    steps = 0
    for t in range(MAX_STEPS):
        if kind == "random":
            a = env.action_space.sample()
        else:
            if t % replan == 0:
                st = (np.asarray(obs["agent_pos"], np.float32) - norm["state_mean"]) / norm["state_std"]
                pred = model.predict(pixels_of(obs), st, device)
            a = pred[t % replan] * norm["act_std"] + norm["act_mean"]
            a = np.clip(np.asarray(a, np.float32), 0.0, 512.0)
        obs, r, term, trunc, info = env.step(a)
        cov = float(r)
        steps = t + 1
        max_cov = max(max_cov, cov)
        cov80 = cov80 or cov >= 0.80
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if cov >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    return dict(seed=seed, success=bool(success), steps=steps,
                final_coverage=round(cov, 4), max_coverage=round(max_cov, 4),
                max_hold=max_hold, coverage80=bool(cov80), official_success=bool(official),
                failure=classify(max_cov, max_hold, success))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="*", default=None)
    ap.add_argument("--replan-list", nargs="*", type=int, default=[32, 1])
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out", default=os.path.join(PDIR, "eval_pusht.json"))
    args = ap.parse_args()
    seeds = args.seeds if args.seeds else TEST_SEEDS
    ckpts = args.ckpts if args.ckpts else sorted(glob.glob(os.path.join(PDIR, "act_pusht_*.pt")))
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos", render_mode="rgb_array")
    o, _ = env.reset(seed=seeds[0])
    print(f"[pusht-eval] pixels={np.asarray(o['pixels']).shape} "
          f"agent_pos={np.asarray(o['agent_pos']).shape}", flush=True)

    jobs = [("random", None, None, 1)]
    for p in ckpts:
        m, n, ck = load_model(p, device)
        for rp in args.replan_list:
            jobs.append((f"ACT_pusht_n{ck['config']['n_demos']}_r{rp}", m, n, rp))

    all_rows, summaries = [], {}
    t0 = time.time()
    for label, model, norm, replan in jobs:
        rows = []
        print(f"=== {label} ===", flush=True)
        for seed in seeds:
            r = run_episode(env, model, norm, device, seed, replan,
                            "random" if label == "random" else "act")
            r["method"] = label
            rows.append(r)
            all_rows.append(r)
            print(f"  seed={seed} {'OK ' if r['success'] else 'FAIL'} steps={r['steps']:3d} "
                  f"max_cov={r['max_coverage']:.3f} final={r['final_coverage']:.3f} "
                  f"hold={r['max_hold']} {r['failure']}", flush=True)
        k = sum(r["success"] for r in rows)
        ss = [r["steps"] for r in rows if r["success"]]
        summaries[label] = dict(
            n_episodes=len(rows), n_success=k, success_rate=k / len(rows),
            mean_steps_to_success=float(np.mean(ss)) if ss else None,
            mean_final_coverage=round(float(np.mean([r["final_coverage"] for r in rows])), 4),
            mean_max_coverage=round(float(np.mean([r["max_coverage"] for r in rows])), 4),
            coverage80_rate=round(float(np.mean([r["coverage80"] for r in rows])), 4),
            official_success_rate=round(float(np.mean([r["official_success"] for r in rows])), 4),
            failure_counts={x: sum(1 for r in rows if r["failure"] == x)
                            for x in sorted(set(r["failure"] for r in rows))})
        print(f"  -> {label}: {k}/{len(rows)} = {k/len(rows):.3f} "
              f"mean_max_cov={summaries[label]['mean_max_coverage']}\n", flush=True)
    env.close()
    out = dict(config=dict(test_seeds=seeds, cov_threshold=COV_TH,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           official="env info['is_success']",
                           demo_source="LeRobot lerobot/pusht v3, 206 human demos"),
               summaries=summaries, rollouts=all_rows, elapsed_sec=time.time() - t0)
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(args.out.replace(".json", ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    print("[done]", json.dumps({k: v["success_rate"] for k, v in summaries.items()},
                               indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
