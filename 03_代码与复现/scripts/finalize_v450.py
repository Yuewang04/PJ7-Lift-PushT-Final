#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v450 / v449p 闭合: 生成 closure JSON、轮次说明与披露文档。"""
import hashlib
import json
import os
from datetime import datetime, timezone
from math import comb

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT450 = os.path.join(ROOT, "results/v450")
OUT449P = os.path.join(ROOT, "results/v449p")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def load(p):
    return json.load(open(p, encoding="utf-8"))


def exact_mcnemar(only_b, only_a):
    n = only_b + only_a
    if n == 0:
        return 1.0
    k = min(only_b, only_a)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


# ---------------------------------------------------------------- v450 (Lift)
dev = load(os.path.join(ROOT, "04_eval/v450_dev_screen.json"))
test = load(os.path.join(ROOT, "04_eval/v450_blind_test.json"))
old = load(os.path.join(ROOT, "04_eval/v449_ab_test20.json"))

by = {}
for r in dev["rollouts"]:
    by.setdefault(r["method"], {})[r["seed"]] = r
a, b = by["ANCHOR_call_s1111"], by["cal3_s1111"]
both = sum(1 for s in a if a[s]["success"] and b[s]["success"])
only_b = sum(1 for s in a if not a[s]["success"] and b[s]["success"])
only_a = sum(1 for s in a if a[s]["success"] and not b[s]["success"])
none = sum(1 for s in a if not a[s]["success"] and not b[s]["success"])
p_lift = exact_mcnemar(only_b, only_a)

dev_sum = {k: v for k, v in dev["summaries"].items()}
rank = sorted(dev_sum.items(), key=lambda kv: (-kv[1]["n_success"], -kv[1]["mean_max_lift"]))
winner = rank[0][0]

new_rows = {r["seed"]: r for r in test["rollouts"]}
old_rows = {r["seed"]: r for r in old["rollouts"] if r["method"] == "A_call_r1"}
fixed = sorted([s for s in new_rows if new_rows[s]["success"] and not old_rows[s]["success"]])
regressed = sorted([s for s in new_rows if not new_rows[s]["success"] and old_rows[s]["success"]])
n_new = sum(1 for r in new_rows.values() if r["success"])
n_old = sum(1 for r in old_rows.values() if r["success"])
pairs_new = sum(1 for s in new_rows if new_rows[s]["success"] and old_rows[s]["success"])
p_test = exact_mcnemar(len(fixed), len(regressed))

closure = {
    "round": "v450",
    "kind": "LIFT CALIBRATION-FIX ONE-SHOT TEST (DEV-selected winner)",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "prereg_sha256": open(os.path.join(OUT450, "v450_frozen_preregistration_SHA256.txt")
                          ).read().split()[0],
    "dev": {
        "band": [9140, 9171],
        "summaries": dev_sum,
        "winner_by_prereg_rule": winner,
        "paired_vs_anchor": {"both": both, "only_cal3": only_b,
                             "only_anchor": only_a, "neither": none,
                             "exact_binomial_p": round(p_lift, 4)},
    },
    "test": {
        "seeds": [9000, 9019],
        "n_episodes": len(new_rows), "n_ok": n_new, "rate": n_new / len(new_rows),
        "mean_max_lift": round(sum(r["max_lift"] for r in new_rows.values()) / len(new_rows), 4),
        "baseline_v3c_n_ok": n_old,
        "fixed_seeds": fixed, "regressed_seeds": regressed,
        "both_success": pairs_new,
        "exact_binomial_p_paired": round(p_test, 4),
        "failures": {str(s): new_rows[s]["failure"] for s in new_rows
                     if not new_rows[s]["success"]},
        "one_shot": True, "no_test_tuning": True,
    },
    "verdict": ("ROBUST_IMPROVEMENT" if n_new >= 18
                else ("IMPROVEMENT_OBSERVED" if n_new > 16 else "NO_IMPROVEMENT")),
    "capability_claim": False,
    "boundary": ("n=20 固定测试集, 置信区间宽; 标定只用训练侧 seed 5000-5199 拟合, "
                 "DEV/TEST 未参与; 未做 test-set 调参; 4 个提升 seed 与 v449 诊断的 +x 簇完全一致, "
                 "2 个新失败 seed 属另一侧残差, 说明修正有效但非完美"),
    "evidence": {
        "dev_screen": "04_eval/v450_dev_screen.json",
        "blind_test": "04_eval/v450_blind_test.json",
        "cal_fit": "results/v449/v449_cal_fit.json",
        "cal_diag": "04_eval/v449_cal_diag.json",
        "v449_ab": "04_eval/v449_ab_test20.json",
    },
    "hashes": {p: sha(os.path.join(ROOT, p)) for p in [
        "04_eval/v450_dev_screen.json", "04_eval/v450_blind_test.json",
        "results/v449/v449_cal_fit.json", "02_demos/lift_demos_cal3.hdf5",
        "03_act/act_v450_cal3_n50_seed1111_s4000.pt"]},
}
os.makedirs(OUT450, exist_ok=True)
json.dump(closure, open(os.path.join(OUT450, "v450_closure.json"), "w"),
          indent=2, ensure_ascii=False)

# --------------------------------------------------------------- v449p (PushT)
p_dev = load(os.path.join(ROOT, "results/v449p/v449p_dev_screen.json"))
p_test = load(os.path.join(ROOT, "results/v449p/v449p_blind_test.json"))
v448 = load(os.path.join(ROOT, "results/v448/v448_blind_verdict.json"))
pdev_sum = p_dev["summaries"]
prank = sorted(pdev_sum.items(), key=lambda kv: (-kv[1]["n_success"], -kv[1]["mean_max_cov"]))
pwinner = prank[0][0]
pt = {r["seed"]: r for r in p_test["rollouts"]}
o448 = {r["seed"]: r for r in v448["rows"]}
p_fixed = sorted([s for s in pt if pt[s]["success"] and not o448[s]["success"]])
p_reg = sorted([s for s in pt if not pt[s]["success"] and o448[s]["success"]])
p_n = sum(1 for r in pt.values() if r["success"])

pclosure = {
    "round": "v449p",
    "kind": "PUSHT TEMPORAL-ENSEMBLING ONE-SHOT TEST (DEV-selected winner)",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "prereg_sha256": open(os.path.join(OUT449P, "v449p_frozen_preregistration_SHA256.txt")
                          ).read().split()[0],
    "dev": {"band": [59500000, 59500031], "summaries": pdev_sum,
            "winner_by_prereg_rule": pwinner},
    "test": {"seeds": [10000, 10019], "n_episodes": len(pt), "n_ok": p_n,
             "baseline_v448_n_ok": sum(1 for r in o448.values() if r["success"]),
             "fixed_seeds": p_fixed, "regressed_seeds": p_reg,
             "failures": {str(s): {"cov": pt[s]["final_cov"], "dist": pt[s]["final_dist"],
                                   "ang": pt[s]["final_ang"]}
                          for s in pt if not pt[s]["success"]},
             "one_shot": True, "no_test_tuning": True},
    "verdict": "NO_IMPROVEMENT" if p_n <= 19 else "IMPROVEMENT_OBSERVED",
    "capability_claim": False,
    "reading": ("时间聚合在 DEV 上 +4 seeds (27/32 -> 31/32), 盲测中把被诊断的 10005 修好, "
                "但 10014 同时倒退, 净成功率不变。说明 PushT 的剩余瓶颈不是单个坏 seed, "
                "而是多个 seed 上的边缘对齐抖动; 单一推理侧平滑不足以跨过 20/20。"),
    "evidence": {"dev_screen": "results/v449p/v449p_dev_screen.json",
                 "blind_test": "results/v449p/v449p_blind_test.json"},
}
json.dump(pclosure, open(os.path.join(OUT449P, "v449p_closure.json"), "w"),
          indent=2, ensure_ascii=False)

# ------------------------------------------------------------------- 文档
doc450 = f"""# 第四十五轮探索：必做 Lift 视觉标定的位置相关偏差修正

**结论：必做成绩从 16/20（80%）提升到 18/20（90%）。**
本轮不使用任何测试集信息做设计：标定只用训练侧 seed 5000–5199 拟合，DEV 带 9140–9171 选臂，
固定测试集 9000–9019 只盲测一次。预注册 sha `{closure['prereg_sha256'][:16]}…`。

## 1. 问题是怎么被定位的

第四十四轮之后必做的 4 个失败 seed（9000 / 9001 / 9016 / 9017）全部是「未接近目标、末端跑偏」，
最后夹爪空夹（gw→0.001）后原地不动。三条独立证据把它们指向同一处：

1. **位置聚集**：4 个失败 seed 的真实方块位置全部落在 +x 一侧（x≈0.022–0.027）。
2. **统计检验**：32 个 DEV 局上「真实方块 x」与成功率的点二列相关 r=−0.611（p<0.001），
   而「首帧估计误差」与成功率的相关只有 r=−0.308（p=0.087）——方位比误差大小更致命。
3. **特权对照**：把 3 维视觉特征换成环境真值 `gripper_to_cube_pos` 的对照模型，
   在同样这 4 个 seed 上**全部成功**（它失败的是另外 5 个 seed）。这排除了策略容量与示范覆盖，
   把矛头锁定在视觉目标点的估计环节。

同期先证伪了一个更直观的假设：v3-c 的「抓取锁存冻结」。
实现了解锁+连续帧确认的 call2 版本后，20 个测试 seed 的结果与 v3-c **逐位相同**（16/20），
失败 seed 全程没有触发锁存 —— 锁存不是病因，记录下来作为负面结论。

## 2. 修的是什么

既有标定把目标点写成 `p = CAM_POS + t·d + CAL_BIAS`，其中偏置是**常量**。
实测残差（= 估计点 − 真值）随像面位置系统变化，本质是相机外参近似带来的位置相关偏差。

修正做法：在训练侧 seed 5000–5199 的 reset 首帧（200 条，与 DEV/TEST 完全不相交）上，
对残差 `Δ = p_true − p_raw(u, v, area)` 做二次多项式岭回归（10 项，λ=1e-3）。

| 指标 | 修正前 | 修正后（5 折交叉验证） |
|---|---|---|
| 平均 3D 误差 | 3.41 cm | **0.66 cm** |
| p90 误差 | — | 1.03 cm |
| +x 区域平均误差 | 4.26 cm | **0.33 cm** |

修正后特征仍是「16 维本体 + 3 维(目标点 − 末端位置)」，与 v3-b/v3-c 结构完全相同，
只换了目标点的来源；推理时不读取任何物体状态。同时移除 v3-c 的锁存（上一步已证明它从不触发），
回到 v3-b 的静态目标结构，使本轮成为**单变量对照**。

## 3. 选臂与盲测

DEV（32 局，新带 9140–9171，同一批初态下配对比较）：

| 候选 | DEV 成功 | 平均最大抬升 |
|---|---|---|
| **cal3 (seed 1111)** | **28/32** | 0.193 |
| cal3 (seed 3333) | 12/32 | 0.082 |
| v3-c 锚点 (同 seed) | 19/32 | 0.128 |
| v3-d 锚点 (seed 2222) | 10/32 | 0.073 |
| cal3 (seed 2222 / 4444) | 1/32 · 2/32 | — |

配对检验：12 个 seed 由失败转成功、3 个反向，精确二项检验 **p=0.035**。

固定测试集（seed 9000–9019）**一次盲测：18/20（90%）**，平均最大抬升 0.198。

逐 seed 归因：

- **修好 4 个**：9000、9001、9016、9017 —— 正好是第四十四轮全部失败的那 4 个，
  抬升分别达到 0.225 / 0.222 / 0.219 / 0.215。
- **新增 2 个失败**：9003、9010（均为抓取时夹空，max_lift=0），位于 −x 一侧，
  属修正后的残余偏差，说明这次修正有效但不完美。
- 其余 14 个 seed 保持成功。

## 4. 边界

- 固定测试集只有 20 局，18/20 的置信区间仍然很宽，本轮**不作总体能力宣称**（capability_claim=False）。
- 标定数据只取训练侧 seed，DEV/TEST 均未参与；测试集只跑一次，没有 best-of-N。
- 仍有 2 个失败 seed 未被解决，说明位置相关残差只是被压小、没有归零。
- 必做与选做共用同一套 robosuite 1.5.2 + MuJoCo 环境，本轮未改动任何评测判据
  （抬升 ≥0.10 m 且夹爪仍贴近物体、连续保持 10 步、上限 250 步）。
"""
open(os.path.join(ROOT, "results/PJ7_第四十五轮探索_v450_标定修正涨分.md"), "w").write(doc450)

disc450 = f"""# v450 涨分披露（必做 Lift）

- 类型：视觉目标点标定的位置相关残差修正（cal3）
- 预注册：`results/v450/v450_frozen_preregistration.json`，sha256 `{closure['prereg_sha256']}`
- DEV：9140–9171（32 局），胜者 cal3/seed1111 = 28/32；配对 McNemar p=0.035
- TEST：9000–9019（20 局）**一次盲测 = {n_new}/20（{n_new*5}%）**，v3-c 对照 {n_old}/20
- 修好：{fixed}；新增失败：{regressed}；其余保持
- 判定：{closure['verdict']}，capability_claim=False
- 证据：`04_eval/v450_dev_screen.json`、`04_eval/v450_blind_test.json`、
  `results/v449/v449_cal_fit.json`、`04_eval/v449_cal_diag.json`
- 说明：标定仅用训练侧 seed 5000–5199 拟合；未调整任何评测判据；未做 test-set 调参。
"""
open(os.path.join(ROOT, "results/v450_标定修正涨分披露.md"), "w").write(disc450)

doc449p = f"""# 第四十六轮探索：选做 PushT 时间聚合（诚实阴性，仍 19/20）

## 动机

第四十四轮的唯一失败 seed 10005：`final_dist=0.96cm`、`final_ang=0.147rad` 都在判据内，
只有覆盖率 `0.8335` 卡在 0.85 门槛下（历史最高 0.9001）——失败发生在最后对齐的抖动，
不是走不到。因此尝试**推理侧时间聚合**：replan=1 时相邻动作块对同一时刻有重叠预测，
取最近 K 个块做指数加权平均后再执行。不重训、不改协议、不延长预算。

## 结果

DEV（新带 59500000–59500031，32 局）：

| 配置 | DEV 成功 | 平均最大覆盖率 |
|---|---|---|
| **TEMP2 / K=8 / m=0.02** | **31/32** | 0.9270 |
| TEMP2 / K=4 / m=0.01 | 31/32 | 0.9238 |
| v439 锚点 / K=4 | 29/32 | 0.9146 |
| TEMP2 / K=1（基线） | 27/32 | 0.9233 |
| TEMP4 / K=4 | 25/32 | 0.9074 |

盲测（10000–10019，一次）：**19/20**.

逐 seed：10005 被修好（这正是机制设计的靶点），但 10014 同时倒退（cov 0.8266、ang 0.173），
净成功率不变。

## 结论

时间聚合在 DEV 上确有 +4 seeds 的效应，也修好了被诊断的那个 seed，但**没有越过 20/20**。
这说明 PushT 的剩余瓶颈不是「某一个坏 seed」，而是多个 seed 上共同的边缘对齐抖动；
单一推理侧平滑把失败点在 seed 间搬移，而不是消除。选做对外成绩保持 **19/20（95%）**，
本轮作为诚实阴性记录，不替换已发布的最佳检查点。
"""
open(os.path.join(ROOT, "results/PJ7_第四十六轮探索_v449p_时间聚合诚实阴性.md"), "w").write(doc449p)

print(json.dumps({"v450": {"dev_winner": winner, "test": f"{n_new}/20",
                           "verdict": closure["verdict"], "mcnemar_dev_p": round(p_lift, 4),
                           "fixed": fixed, "regressed": regressed},
                  "v449p": {"dev_winner": pwinner, "test": f"{p_n}/20",
                            "fixed": p_fixed, "regressed": p_reg}},
                 ensure_ascii=False, indent=1))
