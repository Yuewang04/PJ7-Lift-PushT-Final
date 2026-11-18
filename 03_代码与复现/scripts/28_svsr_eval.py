"""v3.1 原创机制: SVSR (Selective Visual Servoing Residual)
===========================================================
动机
----
6.3 节发现训练种子方差 >> 方法间差异; 27 号诊断把失败拆成「末端跑偏」与
「到位却不抓取」。既然种子敏感性至少部分来自接近阶段的定位漂移, 一个自然
的问题是: 能否用一个**与训练种子完全无关**的推理侧闭环信号, 把接近阶段拉回,
同时不碰接触阶段 (抓取/抬升) 的精细时序?

设计 (全部参数只来自训练示范, 测试集不参与)
-------------------------------------------
1) 逐轴可辨识性检验。对训练示范的纯视觉相对向量 feat = p_target - eef 与
   示范动作 a_xyz 做逐轴最小二乘与相关:
       K_i = <F_i, A_i> / <F_i, F_i>,  corr_i = corr(F_i, A_i)
   实测 x/y 相关 +0.57/+0.87, z 只有 -0.015 且 K_z<0 —— 因为 Lift 的垂直
   运动是「先抬到物体上方再下降」的阶段切换, 不是比例控制。
   预先定规则 |corr_i| >= CORR_MIN(0.5) 才启用该轴的伺服, 否则完全交回 ACT。
   这就是 S(elective): 不对不可辨识的轴强行伺服。

2) 增益与饱和上界同样来自训练数据:
       resid_i = clip(K_i * feat_i, -cap_i, cap_i),
       cap_i   = quantile(|A_i|, 0.90)。

3) 自适应混合权重: 误差大 (远距离接近) 时介入, 误差小 (接触阶段) 时退出。
       w(e) = W_MAX * clip((e - q25) / (q75 - q25), 0, 1)
   q25/q75 取训练示范 feat 范数分位数 (02_demos/cal_variants_meta.json,
   与 AAR 用同一份统计), 不是测试集分位数。
       a_i = (1-w) * a_ACT_i + w * resid_i     (仅启用轴)
   旋转 3 维、夹爪 1 维、未启用轴一律不动。

4) 伺服信号来自一个**独立的、不锁存的** _CalStaticTracker 实例, 与策略输入
   call 的锁存特征物理隔离: 锁存后策略仍看到恒定目标, 伺服仍看到真实末端误差。

公平性 / 可证伪性
-----------------
- 3 个独立训练种子共用**同一套** K / cap / q25 / q75 / W_MAX, 不按种子调参。
- 同一批 20 个固定测试初态、同一成功判据、同一 r1 重规划、同一 checkpoint。
- 条件覆盖 w=0 (纯 ACT) / 自适应 / 恒定 / w=1, 避免「挑了一个好权重」的质疑。
- svsr_randdir 把 feat 换成同范数随机方向: 若它和真方向一样有效, 说明起作用
  的是「注入扰动」而不是视觉方向信息, 机制解释就不成立 (可证伪)。
- 本机制是 ACT + 显式视觉反馈的混合策略, 报告中不得写成「纯 ACT 提升」。
"""
import os
import sys
import json
import time
import glob
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch
import h5py

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, get_state_by_mode,
                    reset_all_trackers, is_success, cube_lift, grasp_dist,
                    TEST_SEEDS, MAX_STEPS, LIFT_MARGIN, HOLD_STEPS,
                    ACT_DIR, EVAL_DIR, DEMO_DIR, mode_of_config,
                    _CalStaticTracker)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()
load_model = _eval.load_model
classify_fail = _eval.classify_fail

# --- 评测前固定的唯一超参; 其余全部来自训练数据 -------------------------------
CORR_MIN = 0.50       # 逐轴可辨识性门槛
CAP_Q = 0.90          # 伺服饱和上界分位数
W_MAX = 0.60          # 自适应/恒定条件的最大混合权重
CONDS = ["act_only", "svsr", "svsr_constw", "svsr_randdir", "svsr_fullw"]
DEMO_FILE = "lift_demos.hdf5"
N_DEMOS = 50          # 与训练 --n 50 完全一致


def fit_servo():
    """只从训练示范拟合 K / corr / cap / 分位数。测试初态绝不参与。"""
    p = os.path.join(DEMO_DIR, DEMO_FILE)
    F, A = [], []
    with h5py.File(p, "r") as f:
        keys = sorted(f["data"].keys())[:N_DEMOS]
        for k in keys:
            d = f["data/" + k]
            F.append(d["obs/state_cals"][:][:, 16:19].astype(np.float64))
            A.append(d["actions"][:].astype(np.float64))
    F = np.concatenate(F, axis=0)
    A = np.concatenate(A, axis=0)[:, :3]
    K, corr, cap, enabled = [], [], [], []
    for i in range(3):
        k = float(np.dot(F[:, i], A[:, i]) / max(np.dot(F[:, i], F[:, i]), 1e-9))
        c = float(np.corrcoef(F[:, i], A[:, i])[0, 1])
        K.append(k)
        corr.append(c)
        cap.append(float(np.quantile(np.abs(A[:, i]), CAP_Q)))
        enabled.append(bool(abs(c) >= CORR_MIN))
    meta = os.path.join(DEMO_DIR, "cal_variants_meta.json")
    q = json.load(open(meta, encoding="utf-8")).get("feat_norm_quantiles_cals")
    q25, q75 = (float(q[1]), float(q[3])) if q else (0.0362, 0.1224)
    return dict(K=K, corr=[round(c, 4) for c in corr], cap=cap,
                enabled_axes=enabled, q25=q25, q75=q75,
                n_frames=int(F.shape[0]), n_demos=N_DEMOS,
                feat_norm_q=[round(float(x), 4) for x in
                             np.quantile(np.linalg.norm(F, axis=1),
                                         [0, .25, .5, .75, 1])],
                corr_min=CORR_MIN, cap_q=CAP_Q, w_max=W_MAX,
                quantile_source="feat_norm_quantiles_cals (training demos)",
                demo_file=DEMO_FILE)


def weight(cond, e, sv):
    if cond == "act_only":
        return 0.0
    if cond == "svsr_fullw":
        return 1.0
    if cond == "svsr_constw":
        return W_MAX
    lo, hi = sv["q25"], max(sv["q75"], sv["q25"] + 1e-6)
    return float(W_MAX * np.clip((e - lo) / (hi - lo), 0.0, 1.0))


def run_episode(env, model, norm, device, seed, mode, cond, sv):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    servo = _CalStaticTracker()      # 独立未锁存估计器, 不受 call 锁存影响
    rng = np.random.default_rng(int(seed) * 977 + 13)   # randdir 可复现
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

    hold = max_hold = 0
    max_lift = 0.0
    official = success = False
    steps = 0
    ws, es = [], []

    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_by_mode(obs, mode)
        feat, detected = servo.estimate(img, obs["robot0_eef_pos"])
        feat = np.asarray(feat, dtype=np.float64)
        e = float(np.linalg.norm(feat))
        es.append(e)

        st_n = (st_raw - norm["state_mean"]) / norm["state_std"]
        pred = model.predict(img, st_n, device)
        a = np.asarray(pred[0] * norm["act_std"] + norm["act_mean"],
                       dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)

        w = weight(cond, e, sv)
        ws.append(w)
        if w > 0.0:
            if cond == "svsr_randdir":
                v = rng.normal(size=3)
                v = v / max(float(np.linalg.norm(v)), 1e-9) * e
            else:
                v = feat
            for i in range(3):
                if not sv["enabled_axes"][i]:
                    continue
                r = float(np.clip(sv["K"][i] * v[i],
                                  -sv["cap"][i], sv["cap"][i]))
                a[i] = np.float32((1.0 - w) * float(a[i]) + w * r)
            a[:6] = np.clip(a[:6], -1.0, 1.0)

        obs, _, _, _ = env.step(a)
        steps = t + 1
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        if hasattr(env, "_check_success") and env._check_success():
            official = True
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break

    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    return dict(seed=seed, method=cond, success=bool(success), steps=steps,
                max_lift=round(max_lift, 4),
                final_lift=round(cube_lift(obs, cube0_z), 4),
                max_hold=max_hold, official_success=bool(official),
                final_gripper_width=round(gwidth, 4),
                final_grasp_dist=round(gdist, 4),
                mean_w=round(float(np.mean(ws)), 4),
                mean_visual_err=round(float(np.mean(es)), 4),
                detected_last=bool(detected),
                failure=classify_fail(max_lift, max_hold, gwidth, gdist, success))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpts", nargs="*", default=None)
    ap.add_argument("--conds", default=",".join(CONDS))
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out-prefix", default="eval_v3_svsr")
    args = ap.parse_args()

    os.makedirs(EVAL_DIR, exist_ok=True)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    seeds = args.seeds if args.seeds else TEST_SEEDS
    ckpts = args.ckpts if args.ckpts else sorted(
        glob.glob(os.path.join(ACT_DIR, "act_call_n50_seed*.pt")))
    ckpts = [p for p in ckpts if "_ia" not in p]
    conds = [c.strip() for c in args.conds.split(",") if c.strip() in CONDS]
    sv = fit_servo()
    print(f"[svsr] ckpts={len(ckpts)} conds={conds} seeds={len(seeds)}", flush=True)
    print(f"[svsr] K={[round(k,3) for k in sv['K']]} corr={sv['corr']} "
          f"enabled={sv['enabled_axes']} cap={[round(c,3) for c in sv['cap']]} "
          f"q25/q75=({sv['q25']},{sv['q75']}) W_MAX={W_MAX}", flush=True)

    env = make_env()
    all_rows, summaries = [], {}
    t0 = time.time()
    for p in ckpts:
        model, norm, ck = load_model(p, device)
        mode = mode_of_config(ck["config"])
        tseed = int(ck["config"].get("seed", 1111))
        for cond in conds:
            label = f"{cond}_s{tseed}"
            rows = []
            print(f"=== {label} ({mode}, {os.path.basename(p)}) ===", flush=True)
            for seed in seeds:
                rec = run_episode(env, model, norm, device, seed, mode, cond, sv)
                rec["label"] = label
                rec["train_seed"] = tseed
                rec["state_mode"] = mode
                rec["ckpt"] = os.path.basename(p)
                rows.append(rec)
                all_rows.append(rec)
                print(f"  seed={seed} {'OK ' if rec['success'] else 'FAIL'} "
                      f"steps={rec['steps']:3d} w={rec['mean_w']:.3f} "
                      f"lift={rec['max_lift']:+.3f} {rec['failure']}", flush=True)
            n_ok = sum(r["success"] for r in rows)
            summaries[label] = dict(
                n_episodes=len(rows), n_success=n_ok,
                success_rate=n_ok / len(rows), train_seed=tseed,
                cond=cond, state_mode=mode, ckpt=os.path.basename(p),
                mean_max_lift=round(float(np.mean(
                    [r["max_lift"] for r in rows])), 4),
                mean_w=round(float(np.mean([r["mean_w"] for r in rows])), 4),
                mean_final_grasp_dist=round(float(np.mean(
                    [r["final_grasp_dist"] for r in rows])), 4),
                failure_counts={k: sum(1 for r in rows if r["failure"] == k)
                                for k in sorted(set(r["failure"] for r in rows))})
            print(f"  -> {label}: {n_ok}/{len(rows)} = {n_ok/len(rows):.3f}\n",
                  flush=True)
    env.close()

    out = dict(config=dict(test_seeds=seeds, lift_margin=LIFT_MARGIN,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           replan_every=1, conds=conds, n_ckpts=len(ckpts),
                           servo=sv,
                           note=("one shared servo parameter set for ALL training "
                                 "seeds; no test-set tuning; ACT+explicit visual "
                                 "feedback hybrid, not pure ACT")),
               summaries=summaries, rollouts=all_rows,
               elapsed_sec=round(time.time() - t0, 1))
    path = os.path.join(EVAL_DIR, f"{args.out_prefix}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: v["success_rate"] for k, v in summaries.items()},
                               indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
