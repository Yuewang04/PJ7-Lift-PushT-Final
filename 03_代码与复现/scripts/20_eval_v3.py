"""v3 推理侧原创机制: AAR 自适应动作块重规划 + TE 时序动作集成。

动机
----
v1/v2 把「动作块执行长度」当成固定超参 (r32 开环 / r1 每步重规划)。但 Lift
任务的不同阶段对闭环频率的需求不同: 远距离接近时开环即可, 抓取/接触阶段必须
密集闭环。固定 r1 精度高但要 ~120 次推理/episode, r32 省算力却几乎全败。

AAR (Adaptive Action-chunk Replanning)
    用**纯视觉目标误差范数** ||VGE|| 作为阶段信号, 动态决定下一次重规划前执行
    多少步。两个 profile 都在评测前定义, 阈值全部来自训练数据的特征范数分位数
    (02_demos/cal_variants_meta.json), 测试集完全不参与, 不按测试结果挑选:
      aar  (激进): 误差 <q25 -> 1 步; <q75 -> 4 步; 否则 8 步
      aar2 (保守): 误差 <q75 -> 1 步; 否则 2 步
    指标: 成功率 + 平均推理次数 + compute_ratio = n_replans/steps。

TE (Temporal Ensemble)
    ACT 原论文的推理技巧, v1/v2 精简实现未采用。每次重规划把动作块按 exp(-k*w)
    加权累积到绝对时间轴, 执行时取加权平均, 平滑动作抖动。

公平性
------
所有条件共用同一 checkpoint / 同一批固定测试初态 / 同一评测口径,
只有推理调度不同; 每个 episode 开始时清空所有视觉估计器状态。
"""
import os
import sys
import json
import time
import argparse
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_image, get_state_by_mode, reset_all_trackers,
                    is_success, cube_lift, grasp_dist, TEST_SEEDS, MAX_STEPS,
                    CHUNK_LEN, ACT_DIM, EVAL_DIR, DEMO_DIR, LIFT_MARGIN, HOLD_STEPS,
                    mode_of_config)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()
load_model = _eval.load_model
classify_fail = _eval.classify_fail

K_EXP = 0.01          # TE 指数衰减系数 (ACT 原论文默认 0.01)
CONDS = {
    "r32":   dict(replan="fixed", r=32, te=False),
    "r8":    dict(replan="fixed", r=8,  te=False),
    "r4":    dict(replan="fixed", r=4,  te=False),
    "r1":    dict(replan="fixed", r=1,  te=False),
    "aar":   dict(replan="aar",   r=None, te=False),
    "aar2":  dict(replan="aar2",  r=None, te=False),
    "te":    dict(replan="fixed", r=1,  te=True),
    "aarte": dict(replan="aar",   r=None, te=True),
}


def load_aar_thresholds(mode):
    """阈值只来自训练数据统计, 测试集完全不参与。"""
    paths = [os.path.join(DEMO_DIR, "cal_variants_meta.json"),
             os.path.join(DEMO_DIR, "cal_meta.json")]
    for p in paths:
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        key = ("feat_norm_quantiles_call" if mode == "call"
               else "feat_norm_quantiles_cals" if mode == "cals"
               else "feat_norm_quantiles")
        q = d.get(key)
        if q:
            return float(q[1]), float(q[3]), key
    return 0.03, 0.09, "fallback"


def run_v3(env, model, norm, device, seed, mode, cond, q25, q75):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])

    L = MAX_STEPS + CHUNK_LEN + 4
    acc = np.zeros((L, ACT_DIM), dtype=np.float64)
    wacc = np.zeros((L, 1), dtype=np.float64)
    chunk = None
    since = 0
    next_r = 1
    n_replans = 0
    intervals = []
    hold = max_hold = 0
    max_lift = 0.0
    official = False
    success = False
    steps = 0

    for t in range(MAX_STEPS):
        img = get_image(obs)
        st_raw = get_state_by_mode(obs, mode)
        feat = st_raw[16:19] if len(st_raw) >= 19 else np.zeros(3, dtype=np.float32)
        e = float(np.linalg.norm(feat))
        st_n = (st_raw - norm["state_mean"]) / norm["state_std"]

        if chunk is None or since >= next_r:
            chunk = model.predict(img, st_n, device)
            n_replans += 1
            if cond["replan"] == "aar":
                next_r = 1 if e < q25 else (4 if e < q75 else 8)
            elif cond["replan"] == "aar2":
                next_r = 1 if e < q75 else 2
            else:
                next_r = int(cond["r"])
            intervals.append(next_r)
            if cond["te"]:
                for k in range(CHUNK_LEN):
                    idx = min(t + k, L - 1)
                    w = float(np.exp(-k * K_EXP))
                    acc[idx] += chunk[k] * w
                    wacc[idx, 0] += w
            since = 0

        if cond["te"] and wacc[t, 0] > 1e-6:
            a_n = acc[t] / wacc[t, 0]
        else:
            a_n = chunk[min(since, CHUNK_LEN - 1)]
        a = np.asarray(a_n * norm["act_std"] + norm["act_mean"], dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        since += 1

        obs, _, _, _ = env.step(a)
        steps = t + 1
        lift = cube_lift(obs, cube0_z)
        max_lift = max(max_lift, lift)
        if hasattr(env, "_check_success") and env._check_success():
            official = True
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break

    gwidth = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"]))))
    gdist = grasp_dist(obs)
    rec = dict(seed=seed, success=bool(success), steps=steps,
               max_lift=round(max_lift, 4),
               final_lift=round(cube_lift(obs, cube0_z), 4),
               max_hold=max_hold, official_success=bool(official),
               final_gripper_width=round(gwidth, 4),
               final_grasp_dist=round(gdist, 4),
               n_replans=n_replans,
               compute_ratio=round(n_replans / max(steps, 1), 4),
               mean_replan_interval=round(float(np.mean(intervals)), 3),
               failure=classify_fail(max_lift, max_hold, gwidth, gdist, success))
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--conds", default="r32,r1,aar,aar2,te,aarte")
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out-prefix", default="eval_v3_adaptive")
    args = ap.parse_args()

    os.makedirs(EVAL_DIR, exist_ok=True)
    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    seeds = args.seeds if args.seeds else TEST_SEEDS
    model, norm, ck = load_model(args.ckpt, device)
    mode = mode_of_config(ck["config"])
    q25, q75, qsrc = load_aar_thresholds(mode)
    conds = [c.strip() for c in args.conds.split(",") if c.strip() in CONDS]
    print(f"[v3] ckpt={args.ckpt} mode={mode} conds={conds} "
          f"AAR q25={q25} q75={q75} from={qsrc} seeds={len(seeds)}", flush=True)

    env = make_env()
    summaries, all_rows = {}, []
    t0 = time.time()
    for cname in conds:
        cond = CONDS[cname]
        label = f"{cname}_{mode}"
        rows = []
        print(f"=== {label} ===", flush=True)
        for seed in seeds:
            rec = run_v3(env, model, norm, device, seed, mode, cond, q25, q75)
            rec["method"] = label
            rows.append(rec)
            all_rows.append(rec)
            print(f"  seed={seed} {'OK ' if rec['success'] else 'FAIL'} "
                  f"steps={rec['steps']:3d} replans={rec['n_replans']:3d} "
                  f"max_lift={rec['max_lift']:+.3f} {rec['failure']}", flush=True)
        n_ok = sum(r["success"] for r in rows)
        succ_steps = [r["steps"] for r in rows if r["success"]]
        summaries[label] = dict(
            n_episodes=len(rows), n_success=n_ok, success_rate=n_ok / len(rows),
            mean_steps_to_success=float(np.mean(succ_steps)) if succ_steps else None,
            mean_steps=float(np.mean([r["steps"] for r in rows])),
            mean_max_lift=float(np.mean([r["max_lift"] for r in rows])),
            official_success_rate=float(np.mean([r["official_success"] for r in rows])),
            mean_n_replans=float(np.mean([r["n_replans"] for r in rows])),
            mean_compute_ratio=round(float(np.mean([r["compute_ratio"] for r in rows])), 4),
            mean_replan_interval=round(float(np.mean(
                [r["mean_replan_interval"] for r in rows])), 3),
            failure_counts={k: sum(1 for r in rows if r["failure"] == k)
                            for k in sorted(set(r["failure"] for r in rows))},
            condition=cond)
        print(f"  -> {label}: {n_ok}/{len(rows)} = {n_ok/len(rows):.3f} "
              f"replans={summaries[label]['mean_n_replans']:.1f} "
              f"ratio={summaries[label]['mean_compute_ratio']:.3f}\n", flush=True)
    env.close()

    out = dict(config=dict(ckpt=args.ckpt, mode=mode, conds=conds,
                           test_seeds=seeds, lift_margin=LIFT_MARGIN,
                           hold_steps=HOLD_STEPS, max_steps=MAX_STEPS,
                           chunk_len=CHUNK_LEN, k_exp=K_EXP,
                           aar_q25=q25, aar_q75=q75, aar_threshold_source=qsrc,
                           aar_profiles="aar: q25/q75 -> 1/4/8; aar2: q75 -> 1/2 (both pre-defined)"),
               summaries=summaries, rollouts=all_rows, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.json"), "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("[done]", json.dumps({k: v["success_rate"] for k, v in summaries.items()},
                               indent=2), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
