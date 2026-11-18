"""33: 跨种子动作集成 / 验证集模型选择 —— 针对「训练种子方差」这一最大局限的新方法。

预注册见 04_eval/ensemble_preregistration.json（评测前写死，评测后不修改）。

条件（推理侧单变量改动，训练权重、评测口径、成功阈值、20 个测试初态一律不动）：
  ENSE_MEAN : 3 个独立训练种子的策略，每步输出 action chunk 逐维平均
  ENSE_MED  : 同上，逐维中位数（对异常种子更稳健）
  VALSEL    : 只用训练初态 5000..5019 做闭环验证，选成功率最高的种子再测测试初态
  RANDOM    : 每个测试初态按固定 RNG 随机抽一个种子（从已存逐 episode 结果复现，零额外 rollout）
  SINGLE_*  : 3 个单种子基线（直接引用 eval_v3_multiseed.json，不重跑）
  ORACLE    : 逐 episode 事后取最好种子，仅作上界，明确不声称可实现
另测机制量：每个测试初态首帧 3 策略的 action-chunk 两两 L1 分歧，与「该初态失败数」算 AUROC。

输出 04_eval/eval_v3_ensemble.json。
"""
import os
import sys
import json
import time
import math
import argparse

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (make_env, set_seed, get_state_by_mode, reset_all_trackers,
                    get_image, cube_lift, grasp_dist, is_success,
                    TEST_SEEDS, MAX_STEPS, ACT_DIR, EVAL_DIR, LIFT_MARGIN,
                    HOLD_STEPS)
from importlib.machinery import SourceFileLoader

_eval = SourceFileLoader("eval_mod", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "03_eval_act.py")).load_module()

VAL_SEEDS = list(range(5000, 5020))   # 训练示范初态，用于模型选择；绝不碰 TEST_SEEDS
TRAIN_SEEDS = (1111, 2222, 3333)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exact(b, c):
    """精确双侧 McNemar：b/c 为两个不一致方向的计数。"""
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2.0 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n))


def auc_score(scores, labels):
    """Mann-Whitney AUROC，labels=1 视为正类（失败）。"""
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int32)
    n1, n0 = int(y.sum()), int((1 - y).sum())
    if n1 == 0 or n0 == 0:
        return None
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s), dtype=np.float64)
    ranks[order] = np.arange(1, len(s) + 1)
    # 处理并列：取平均秩
    _, inv, cnt = np.unique(s, return_inverse=True, return_counts=True)
    sums = np.zeros(len(cnt))
    np.add.at(sums, inv, ranks)
    ranks = (sums / cnt)[inv]
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def load_models(device):
    out = []
    for s in TRAIN_SEEDS:
        p = os.path.join(ACT_DIR, f"act_call_n50_seed{s}.pt")
        m, n, ck = _eval.load_model(p, device)
        assert ck["config"].get("mode") == "call", p
        out.append((s, m, n))
    return out


def first_frame_disagreement(env, models, seeds, device):
    """每个测试初态首帧：3 策略 action chunk 两两 L1（只需 reset，不做 rollout）。"""
    out = {}
    for sd in seeds:
        set_seed(env, sd)
        obs = env.reset()
        reset_all_trackers()
        img = get_image(obs)
        st = get_state_by_mode(obs, "call")
        preds = []
        for _, m, n in models:
            st_n = (st - n["state_mean"]) / n["state_std"]
            with torch.no_grad():
                preds.append(m.predict(img, st_n, device)[:, :6])
        ps = [float(np.mean(np.abs(preds[i] - preds[j])))
              for i in range(3) for j in range(i + 1, 3)]
        out[str(sd)] = dict(pair_l1=ps, mean_pair_l1=float(np.mean(ps)),
                            grip_sign=[int(np.sign(p[:, 6].mean()))
                                       if p.shape[1] > 6 else 0 for p in preds])
    return out


def run_episode(env, models, norms, device, seed, agg, replan=1):
    set_seed(env, seed)
    obs = env.reset()
    reset_all_trackers()
    cube0_z = float(np.asarray(obs["cube_pos"])[2])
    am = np.mean([n["act_mean"] for n in norms], axis=0)
    ast = np.mean([n["act_std"] for n in norms], axis=0)
    hold, max_hold, max_lift, success, steps = 0, 0, 0.0, False, 0
    pred = None
    for t in range(MAX_STEPS):
        img = get_image(obs)
        st = get_state_by_mode(obs, "call")
        if t % replan == 0:
            ps = []
            for (_, m, n) in models:
                st_n = (st - n["state_mean"]) / n["state_std"]
                with torch.no_grad():
                    ps.append(m.predict(img, st_n, device))
            P = np.stack(ps, axis=0)
            pred = np.mean(P, axis=0) if agg == "mean" else np.median(P, axis=0)
        a = np.asarray(pred[t % replan] * ast + am, dtype=np.float32)
        a[:6] = np.clip(a[:6], -1.0, 1.0)
        a[6] = np.clip(a[6], -1.0, 1.0)
        obs, _, _, _ = env.step(a)
        steps = t + 1
        max_lift = max(max_lift, cube_lift(obs, cube0_z))
        success, hold = is_success(obs, cube0_z, hold)
        max_hold = max(max_hold, hold)
        if success:
            break
    return dict(seed=int(seed), success=bool(success), steps=steps,
                max_lift=round(max_lift, 4), max_hold=int(max_hold),
                final_grasp_dist=round(grasp_dist(obs), 4),
                failure=_eval.classify_fail(max_lift, max_hold,
                                            float(np.sum(np.abs(np.asarray(
                                                obs["robot0_gripper_qpos"])))),
                                            grasp_dist(obs), success))


def run_single(env, model, norm, device, seed, mode="call"):
    rec, _ = _eval.run_policy(env, "act", model, norm, device, seed,
                              replan_every=1, state_mode=mode)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--out-prefix", default="eval_v3_ensemble")
    ap.add_argument("--quick", action="store_true", help="只跑机制分歧，跳过闭环（调试用）")
    args = ap.parse_args()

    device = torch.device(args.device if torch.cuda.is_available() else "cpu")
    models = load_models(device)
    norms = [n for _, _, n in models]
    env = make_env()
    t0 = time.time()

    print("[ens] first-frame cross-seed disagreement on 20 test seeds ...", flush=True)
    dis = first_frame_disagreement(env, models, TEST_SEEDS, device)

    # 已存的三单种子逐 episode 结果（同一批测试初态，口径完全相同）
    ms = json.load(open(os.path.join(EVAL_DIR, "eval_v3_multiseed.json"),
                        encoding="utf8"))
    by = {}
    for r in ms["rollouts"]:
        if r.get("train_seed") in TRAIN_SEEDS and r.get("state_mode") == "call" \
                and r.get("replan_every") == 1 and r["seed"] in TEST_SEEDS:
            by.setdefault(int(r["train_seed"]), {})[int(r["seed"])] = bool(r["success"])
    per_seed_fail = {}
    for sd in TEST_SEEDS:
        cnt = sum(1 for s in TRAIN_SEEDS if not by.get(s, {}).get(sd, False))
        per_seed_fail[str(sd)] = cnt
    # H1: 分歧能否预测「至少一个策略失败」
    scores = [dis[str(sd)]["mean_pair_l1"] for sd in TEST_SEEDS]
    labels_fail_any = [1 if per_seed_fail[str(sd)] >= 1 else 0 for sd in TEST_SEEDS]
    labels_all_fail = [1 if per_seed_fail[str(sd)] == 3 else 0 for sd in TEST_SEEDS]
    h1 = dict(auc_fail_any=auc_score(scores, labels_fail_any),
              auc_all_fail=auc_score(scores, labels_all_fail),
              corr_with_n_fail=float(np.corrcoef(
                  scores, [per_seed_fail[str(sd)] for sd in TEST_SEEDS])[0, 1]),
              n=len(TEST_SEEDS))

    rng = np.random.default_rng(20261106)
    random_pick = {str(sd): int(rng.choice(TRAIN_SEEDS)) for sd in TEST_SEEDS}
    random_recs = [dict(seed=int(sd), success=bool(by.get(random_pick[str(sd)], {})
                                                   .get(sd, False)),
                        chosen_train_seed=random_pick[str(sd)])
                   for sd in TEST_SEEDS]
    oracle_recs = [dict(seed=int(sd), success=any(by.get(s, {}).get(sd, False)
                                                 for s in TRAIN_SEEDS))
                   for sd in TEST_SEEDS]

    results, val = {}, {}
    if not args.quick:
        # ---- 验证集模型选择：只用训练初态 5000..5019 ----
        print("[ens] validation on TRAIN initial states 5000..5019 ...", flush=True)
        for ts, m, n in models:
            rows = [run_single(env, m, n, device, sd) for sd in VAL_SEEDS]
            k = sum(r["success"] for r in rows)
            val[str(ts)] = dict(n_success=k, n=len(rows), rate=k / len(rows),
                                seeds=VAL_SEEDS)
            print(f"  val seed{ts}: {k}/{len(rows)}", flush=True)
        best = max(val, key=lambda k: val[k]["rate"])
        print(f"[ens] VALSEL picks train seed {best}", flush=True)
        # 测试结果直接引用已存的单种子逐 episode 结果（不重跑，口径一致）
        valsel_recs = [dict(seed=int(sd), success=bool(by.get(int(best), {})
                                                      .get(sd, False)),
                            chosen_train_seed=int(best)) for sd in TEST_SEEDS]
        # ---- 集成闭环 ----
        for agg, label in [("mean", "ENSE_MEAN"), ("median", "ENSE_MED")]:
            rows = []
            for sd in TEST_SEEDS:
                r = run_episode(env, models, norms, device, sd, agg)
                r["method"] = label
                rows.append(r)
                print(f"  {label} seed={sd} {'OK' if r['success'] else 'FAIL'} "
                      f"steps={r['steps']} lift={r['max_lift']:.3f}", flush=True)
            results[label] = rows
        results["VALSEL"] = valsel_recs
        results["RANDOM"] = random_recs
        results["ORACLE"] = oracle_recs
        for ts in TRAIN_SEEDS:
            results[f"SINGLE_{ts}"] = [dict(seed=int(sd),
                                            success=bool(by.get(ts, {}).get(sd, False)))
                                       for sd in TEST_SEEDS]

    # ---- 汇总 + 配对检验 ----
    summaries = {}
    for label, rows in results.items():
        k = sum(r["success"] for r in rows)
        lo, hi = wilson(k, len(rows))
        summaries[label] = dict(n_success=k, n_episodes=len(rows),
                                success_rate=k / len(rows), wilson_lo=lo,
                                wilson_hi=hi,
                                mean_steps=float(np.mean([r.get("steps", 0)
                                                          for r in rows])))
    paired = []
    for a in ["ENSE_MEAN", "ENSE_MED", "VALSEL"]:
        if a not in results:
            continue
        for b in [f"SINGLE_{s}" for s in TRAIN_SEEDS] + ["RANDOM"]:
            if b not in results:
                continue
            ra = [r["success"] for r in results[a]]
            rb = [r["success"] for r in results[b]]
            only_a = sum(1 for x, y in zip(ra, rb) if x and not y)
            only_b = sum(1 for x, y in zip(ra, rb) if y and not x)
            paired.append(dict(method_a=a, method_b=b, rate_a=np.mean(ra),
                               rate_b=np.mean(rb), only_a=only_a, only_b=only_b,
                               p_mcnemar=mcnemar_exact(only_b, only_a)))

    single_mean = float(np.mean([summaries[f"SINGLE_{s}"]["success_rate"]
                                 for s in TRAIN_SEEDS])) if all(
        f"SINGLE_{s}" in summaries for s in TRAIN_SEEDS) else None
    criteria = {}
    if single_mean is not None:
        criteria = dict(
            C1_any_ensemble_beats_single_mean_by_20pp=any(
                summaries[a]["success_rate"] >= single_mean + 0.20
                for a in ["ENSE_MEAN", "ENSE_MED"] if a in summaries),
            C2_valsel_matches_best_single=(
                "VALSEL" in summaries and abs(
                    summaries["VALSEL"]["success_rate"] - max(
                        summaries[f"SINGLE_{s}"]["success_rate"]
                        for s in TRAIN_SEEDS)) < 1e-9),
            C3_disagreement_predicts_failure=(
                h1["auc_all_fail"] is not None and h1["auc_all_fail"] >= 0.70),
            single_mean=single_mean)

    env.close()
    out = dict(config=dict(test_seeds=TEST_SEEDS, val_seeds=VAL_SEEDS,
                           train_seeds=list(TRAIN_SEEDS), replan_every=1,
                           lift_margin=LIFT_MARGIN, hold_steps=HOLD_STEPS,
                           max_steps=MAX_STEPS, agg_note=
                           "aggregate normalized action chunks, then de-normalize "
                           "with the mean of the three checkpoint norms"),
               preregistered="ensemble_preregistration.json",
               disagreement=dis, per_seed_n_fail=per_seed_fail,
               mechanism_h1=h1, validation=val,
               valsel_chosen=int(best) if not args.quick else None,
               summaries=summaries, paired=paired, criteria=criteria,
               rollouts=results, elapsed_sec=time.time() - t0)
    with open(os.path.join(EVAL_DIR, f"{args.out_prefix}.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("[ens] summaries:", json.dumps(
        {k: v["success_rate"] for k, v in summaries.items()}, indent=2), flush=True)
    print("[ens] H1:", json.dumps(h1, ensure_ascii=False), flush=True)
    print("[ens] criteria:", json.dumps(criteria, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
