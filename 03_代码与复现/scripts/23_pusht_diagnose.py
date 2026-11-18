"""推 T v3 深层机理诊断 + 时序集成改进尝试 (不重新训练)。

v2 已如实报告「20/50/206 条 × 32/1 执行长度 + 随机下界, 七组全 0/20」,
并用 16_pusht_imgcheck.py 排除了「训练/评测图像分布不一致」。v3 再往前走一步,
区分两种剩余解释:

  H1 欠拟合: 模型连**开环**单步动作都预测不准 (预测塌缩到动作均值)
  H2 闭环漂移: 开环动作准, 但小误差在 300 步接触动力学里累积放大

做法:
  1) 在官方人类示范的 500 个随机帧上, 计算模型 chunk[0] 与真值动作(归一化)
     的 L1 与相关系数; 与「常量预测 = 动作均值」基线对比。
  2) 比较预测动作与真值动作的分布 (均值/标准差), 检查是否塌缩。
  3) 推理侧加 ACT 原论文的 temporal ensemble (每步重规划 + 指数加权平均),
     在同一批 20 个固定测试初态上评测, 看平滑能否修复闭环。
  4) 另跑一个 600 步上限的**诊断性**长 horizon (不计入正式指标, 正式口径仍是
     300 步), 判断「只是时间不够」是否成立。

正式评测口径不变: coverage >= 0.90 连续 5 步, 300 步, seed 10000..10019。
"""
import os
import sys
import json
import time
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import torch
import cv2
import h5py
import gymnasium as gym
import gym_pusht

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from act_model import ACT

ROOT = os.path.dirname(HERE)
PDIR = os.path.join(ROOT, "06_pusht")
TEST_SEEDS = list(range(10000, 10020))
COV_TH, HOLD_STEPS, MAX_STEPS, CAM = 0.90, 5, 300, 96
K_EXP = 0.01


def pixels_of(obs):
    im = np.asarray(obs["pixels"], dtype=np.uint8)
    if im.shape[:2] != (CAM, CAM):
        im = cv2.resize(im, (CAM, CAM), interpolation=cv2.INTER_AREA)
    return im


def load_model(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)
    cfg = ck["config"]
    m = ACT(cfg["state_dim"], cfg["act_dim"], chunk_len=cfg["chunk_len"]).to(device)
    m.load_state_dict(ck["model"])
    m.eval()
    norm = {k: np.asarray(v, np.float32) for k, v in ck["norm"].items()}
    return m, norm, ck, device


def open_loop_error(model, norm, ck, device, n=500):
    p = os.path.join(PDIR, "pusht_demos.hdf5")
    with h5py.File(p, "r") as f:
        G = "data/"                      # 数据集都在 data/ group 下
        N = int(f[G + "actions"].shape[0])
        rng = np.random.default_rng(20261106)
        idx = np.sort(rng.choice(N, size=min(n, N), replace=False))
        imgs = f[G + "images"][idx]
        states = f[G + "states"][idx].astype(np.float32)
        acts = f[G + "actions"][idx].astype(np.float32)
    am, ast = norm["act_mean"], norm["act_std"]
    sm, ss = norm["state_mean"], norm["state_std"]
    a_n = (acts - am) / ast
    preds = []
    for im, st in zip(imgs, states):
        s = (st - sm) / ss
        chunk = model.predict(im, s, device)
        preds.append(chunk[0])
    P = np.asarray(preds, dtype=np.float64)
    A = a_n.astype(np.float64)
    l1 = float(np.abs(P - A).mean())
    l1_const = float(np.abs(A).mean())          # 预测恒为动作均值 (归一化后 0)
    per_dim_corr = [round(float(np.corrcoef(P[:, j], A[:, j])[0, 1]), 4)
                    for j in range(A.shape[1])]
    return dict(
        n_samples=len(idx), source="LeRobot lerobot/pusht v3 official human demos",
        l1_model=round(l1, 5), l1_constant_baseline=round(l1_const, 5),
        l1_ratio_vs_constant=round(l1 / max(l1_const, 1e-9), 4),
        per_dim_corr_pred_vs_gt=per_dim_corr,
        pred_norm_mean=P.mean(0).round(4).tolist(),
        pred_norm_std=P.std(0).round(4).tolist(),
        gt_norm_mean=A.mean(0).round(4).tolist(),
        gt_norm_std=A.std(0).round(4).tolist(),
        interpretation=("l1_ratio 接近 1 且 pred_std 远小于 gt_std -> 预测塌缩到均值, H1 欠拟合主导"
                        if l1 / max(l1_const, 1e-9) > 0.85 else
                        "模型学到了部分动作信息, 需结合闭环表现判断 H2"))


def run_episode(env, model, norm, device, seed, mode, max_steps=MAX_STEPS):
    obs, _ = env.reset(seed=seed)
    L = max_steps + 48
    acc = np.zeros((L, 2), dtype=np.float64)
    wacc = np.zeros((L, 1), dtype=np.float64)
    pred = None
    hold = max_hold = 0
    max_cov = 0.0
    cov80 = official = success = False
    steps = 0
    cov = 0.0
    for t in range(max_steps):
        if mode == "te":
            st = (np.asarray(obs["agent_pos"], np.float32) - norm["state_mean"]) / norm["state_std"]
            pred = model.predict(pixels_of(obs), st, device)
            for k in range(pred.shape[0]):
                j = min(t + k, L - 1)
                w = float(np.exp(-k * K_EXP))
                acc[j] += pred[k] * w
                wacc[j, 0] += w
            a_n = acc[t] / wacc[t, 0] if wacc[t, 0] > 1e-6 else pred[0]
        else:                                   # 固定 r1, 与 v2 口径一致
            if t % 1 == 0:
                st = (np.asarray(obs["agent_pos"], np.float32) - norm["state_mean"]) / norm["state_std"]
                pred = model.predict(pixels_of(obs), st, device)
            a_n = pred[0]
        a = np.clip(np.asarray(a_n * norm["act_std"] + norm["act_mean"], np.float32),
                    0.0, 512.0)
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
                max_hold=max_hold, coverage80=bool(cov80),
                official_success=bool(official))


def eval_condition(env, model, norm, device, mode, seeds, max_steps, label):
    rows = []
    print(f"=== {label} ===", flush=True)
    for s in seeds:
        r = run_episode(env, model, norm, device, s, mode, max_steps)
        r["method"] = label
        rows.append(r)
        print(f"  seed={s} {'OK ' if r['success'] else 'FAIL'} steps={r['steps']:3d} "
              f"max_cov={r['max_coverage']:.3f} hold={r['max_hold']}", flush=True)
    k = sum(r["success"] for r in rows)
    summ = dict(n_episodes=len(rows), n_success=k, success_rate=k / len(rows),
                mean_max_coverage=round(float(np.mean([r["max_coverage"] for r in rows])), 4),
                mean_final_coverage=round(float(np.mean([r["final_coverage"] for r in rows])), 4),
                coverage80_rate=round(float(np.mean([r["coverage80"] for r in rows])), 4),
                max_hold_best=int(max(r["max_hold"] for r in rows)),
                max_steps=max_steps)
    print(f"  -> {label}: {k}/{len(rows)} mean_max_cov={summ['mean_max_coverage']}\n", flush=True)
    return summ, rows


def main():
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    ckpt = os.path.join(PDIR, "act_pusht_n206_seed1111.pt")
    model, norm, ck, device = load_model(ckpt, device)
    print(f"[pusht-v3] ckpt={os.path.basename(ckpt)} n_demos={ck['config']['n_demos']} "
          f"steps={ck['config']['steps']}", flush=True)

    err = open_loop_error(model, norm, ck, device)
    print("=== OPEN LOOP ===", json.dumps(err, indent=2), flush=True)

    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    summaries, all_rows = {}, []
    for label, mode, steps in [("pusht_r1", "plain", MAX_STEPS),
                               ("pusht_te", "te", MAX_STEPS),
                               ("pusht_r1_600steps_diagnostic", "plain", 600)]:
        s, rows = eval_condition(env, model, norm, device, mode, TEST_SEEDS, steps, label)
        summaries[label] = s
        all_rows.extend(rows)
    env.close()

    out = dict(config=dict(ckpt=os.path.basename(ckpt), test_seeds=TEST_SEEDS,
                           cov_threshold=COV_TH, hold_steps=HOLD_STEPS,
                           official_max_steps=MAX_STEPS, k_exp=K_EXP,
                           note="600 步仅为诊断性长 horizon, 不计入正式指标"),
               open_loop_action_error=err, summaries=summaries, rollouts=all_rows)
    with open(os.path.join(PDIR, "diagnose_v3.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("=== SUMMARY ===", json.dumps(
        {k: dict(rate=v["success_rate"], max_cov=v["mean_max_coverage"])
         for k, v in summaries.items()}, indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
