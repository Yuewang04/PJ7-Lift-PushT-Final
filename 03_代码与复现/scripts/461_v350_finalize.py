#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 documentation append. ZERO episodes. Idempotent.

Uses f-strings (never bare %-formatting: v3.48 418 incident) and stdlib
zipfile for the deck page count (python-pptx is absent in both venvs).
"""
import os
import json
import hashlib
import datetime
import zipfile
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RDIR = os.path.join(ROOT, "05_report")
P = os.path.join(ROOT, "06_pusht")
REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
README = os.path.join(RDIR, "README_v3.md")
CON = os.path.join(RDIR, "CONTRIBUTION.md")
SUB = os.path.join(RDIR, "SUBMISSION_CHECKLIST.md")
DECK = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")

J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
T = lambda p: open(p, encoding="utf-8").read()
W = lambda p, s: open(p, "w", encoding="utf-8", newline="\n").write(s)


def deck_pages():
    try:
        with zipfile.ZipFile(DECK) as z:
            return len([n for n in z.namelist()
                        if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    except Exception:
        return None


V = J("v350_verdict.json")
M = J("v350_meta_final.json")
L = J("v350_external_sources_certificate.json")
D = J("v350_bearing_diagnosis.json")
PB = J("v350_probe_verdict.json")
G = J("v350_stage2_gate.json")
q = V["primary"]
c = V["criteria"]
ac = V["mechanism_activation"]
mm = V["mechanism_level_metrics"]
pooled = M["pooled"]
npages = deck_pages()

if c["tier"].startswith("TIER-3"):
    if q["delta"] < 0 and c["results"]["C2"]:
        verdict_sentence = (
            f"Δ 为负且 C2 通过（p={q['mcnemar_exact_two_sided_p']:.6f}，"
            "95% CI 不跨 0）：这是**统计显著的变差（显著有害）**，不是提升；"
            f"C1–C5 {c['n_pass']}/5，裁决 {c['tier']}。")
    elif q["delta"] < 0:
        verdict_sentence = (
            "Δ 为负且 C2 未通过：数值方向偏负但不显著；"
            f"C1–C5 {c['n_pass']}/5，裁决 {c['tier']}，不构成效果提升。")
    elif q["delta"] > 0:
        verdict_sentence = (
            f"Δ 为正但 C1–C5 仅 {c['n_pass']}/5：数值方向为正 "
            "**≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**；"
            f"裁决 {c['tier']}。")
    else:
        verdict_sentence = (
            f"Δ=0，C1–C5 {c['n_pass']}/5，裁决 {c['tier']}：无方向差异。")
else:
    verdict_sentence = f"按事前规则判定为 {c['tier']}，仍须逐项核对 C1–C5 与 CI。"

pred = V["prediction_check"]
pred_wrong_sentence = (
    "本轮**盲测前预测错了**，按冻结的命中规则如实发布：预测未命中不是判据、"
    "不是提分，也不是回到 CAL/DEV 调常数、补 seed 或重跑盲测的理由。"
    if pred["prediction_hit"] is False else
    "本轮盲测前预测按冻结规则命中；命中只是报告项，不是判据、不是提分。")
cont_sentence = (
    f"机制级连续量（描述性、非判据）：OFF 边界跳变 L2 "
    f"{mm['off_mean_boundary_jump_l2']:.4f}、ON "
    f"{mm['on_mean_boundary_jump_l2']:.4f}（{mm['direction']}）。"
    "连续性改善 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升。")

REPORT_SEC = f"""

## 10.49 v3.50 TCA / Temporal Chunk Aggregation（外部源码驱动的新承重面）

### 10.49.1 这一轮为什么不一样

用户反馈「创新性太差、看看别人的 GitHub 和文章怎么做」后，本轮**没有再造一个
缩写机制**，而是先做真实外部源码调研：检索工具连接失败，改走 GitHub API +
raw 源码直取，下载 {L['n_source_files']} 份源码（{L['source_bytes']} 字节，
逐文件 sha256 存 `06_pusht/v350_external_sources_manifest.json`），并核对
arXiv:2506.07339（RTC, NeurIPS 2025）摘要。三个仓库：`real-stanford/diffusion_policy`
(4720★)、`tonyzhaozh/act` (2333★)、`huggingface/lerobot` (28772★，2026-11-09
仍在更新)。

- Diffusion Policy：`diffusion_unet_hybrid_image_policy.py:196,210` 每个去噪步
  `trajectory[condition_mask] = condition_data[condition_mask]`，用 inpainting
  钉死已知前缀，让生成模型补全其余动作。
- ACT：`imitate_episodes.py:250-259` 的 `all_time_actions[[t], t:t+num_queries]`
  与 `exp(-0.01·age)` 加权，让同一时刻由多个重叠 chunk 共同决定。
- RTC / LeRobot：`freezing actions guaranteed to execute and inpainting the
  rest`（no re-training）；`ExecutionMode`、`ChunkPolicySpec(prediction_steps,
  execution_steps)`、`a queue pop commits a policy endpoint`、`chunk_settings`
  的 `aligned + blend_steps/blend_weight`、`examples/rtc/eval_dataset.py` 的
  机制级一致性评估。

结构性诊断：v3.22–v3.47（26 轮）在 `PLANNING`，v3.48 在
`ACTION_VALUE_UNCONDITIONAL`，v3.49 在 `INTERVENTION_SELECTIVITY`；**28 轮改的
都是「在已生成的动作上外挂标量或向量补丁」**，从不改变动作序列的时间结构、
从无承诺边界契约、从无机制级连续量度量。这解释了为什么 28 轮全部
`TIER-3 NEGATIVE`，也解释了「创新性太差」不是措辞问题而是承重面问题。
代码级扫描 {D['scanned_code_files']} 个历史 `.py`，`TEMPORAL_COMPOSITION`
命中 {len(D['prior_temporal_composition_hits_code_level'])} 个，`ORTHOGONAL True`。

### 10.49.2 机制与冻结常数

冻结 `110` 是「队列耗尽才重规划」的全消耗式 receding horizon
（:331 `elif not queue:`、:410 `queue = list(seq_exec)` 直接覆盖、:420
`queue.pop(0)`），chunk 边界没有任何连续性约束。TCA 从冻结 `110` 断言式派生
（10 处 exact substitution，冻结 sha 未变）：

1. 每 `STRIDE=8` 步重规划，产生重叠 chunk（ACT 的 `query_frequency < num_queries`
   定性结构）；
2. 新 chunk 对齐到当前 commitment cursor，**已 pop 送进 `env.step` 的动作
   绝不修改**；
3. 仅对 eligible future 的前 `BLEND_STEPS=4` 步做
   `q <- (1-BLEND_WEIGHT)*q_old + BLEND_WEIGHT*q_new`，`BLEND_WEIGHT=0.5`
   取 LeRobot 文档区间 (0,1] 中点；
4. 记录机制级度量：边界相邻动作 L2 跳变、融合幅度、重规划次数。

所有常数来自公开源码的**定性结构**，事前冻结，**未扫描、未拟合、未由
v3.48/v3.49 的 Δ、p、CI 或任何 CAL/DEV 结果反推**。零训练、零特权状态、
零额外视觉调用；`estimate()` / `phi_of` / hedge / 判据一字未改。
ON 与 OFF 的差异是**整个时间组合结构（重叠重规划 + aligned blend）**，
不是 blend 单独的效果，这一点已写入预注册。

### 10.49.3 合规设计与唯一盲测

新 seed 池 `96000..96539`（210 个，TRAIN 0），扫描 1387 个文件确认
`authoritative_overlap []`；`CAL` 永久排除，`D1/D2` 描述性、不是 stopping
rule、不并入主效应。`V350 STAGE-2 GATE {G['n_pass']}/{G['n_checks']}` 全绿后
冻结预测（`predicted_no_robust_gain=True`、`predicted_c2_pass=False`、
`predicted_tier=TIER-3 NEGATIVE`）与八轮同口径元分析规则，才写唯一盲测
启动标记。PROBE 技术 smoke 的 bit identity 为 {PB['bit_identity']}
（{PB['n_compared_fields']} 字段 × 5 seeds，差异 {len(PB['differences'])}）；
PROBE 的胜负计数**不是结果**，不得解读。

### 10.49.4 唯一盲测裁决（正负如实发布）

| 项 | 结果 |
|---|---|
| OFF → ON | {q['off_success']}/80 → {q['on_success']}/80 |
| Δ | {q['delta']:+.4f} |
| McNemar exact 双侧 | p = {q['mcnemar_exact_two_sided_p']:.8f} |
| 95% CI | [{q['delta_ci_95'][0]:+.6f}, {q['delta_ci_95'][1]:+.6f}]，跨 0 = {q['ci_crosses_zero']} |
| gained / lost | {q['n_gained']} / {q['n_lost']} |
| C1–C5 | {c['n_pass']}/5 |
| Tier | **{c['tier']}** |

{verdict_sentence}

第四套独立重算（`math.comb` 精确二项尾和 + `brentq` 解 `betainc`）与第五套
从 16 个 raw blind shard 重读重算一致。机制确实激活：重规划 {ac['n_replans']}
次、融合 {ac['n_blend_calls']} 步、policy 改变 {ac['policy_changed_paired_episodes']}/{ac['episodes']}
个配对 episode、纯观测、从未改已 pop 动作。**激活 ≠ 提分。**

{cont_sentence}

预测命中 = {pred['prediction_hit']}，仅是按盲测前冻结规则的**报告项**，
不是判据、不是 Tier 规则、不是提分。{pred_wrong_sentence}
八轮合并 Δ {pooled['delta_pooled']:+.6f}、
CI [{pooled['delta_ci_95'][0]:+.6f}, {pooled['delta_ci_95'][1]:+.6f}]、
p {pooled['mcnemar_exact_two_sided_p']:.8f}：`DESCRIPTIVE ONLY`，
**不能改任何单轮 Tier**，不是 stopping rule，不是效果提升。

### 10.49.5 诚实边界与未完成项

- 本轮**没有提分**；历史 `17/20 vs 7/20`、`p=0.012939`、Tier 1、
  `45/60 = 75%`、教师 `90%` 及 v3.22–v3.49 全部裁决**一字未改**。
- Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；`p<0.05 且 Δ<0` 是统计显著变差，
  同样 ≠ 效果提升 / ≠ Tier-1/2。
- 不同环境 / 判据 / 初态池的成功率**不可比**：DP README 的
  `test_mean_score=0.969`、RTC 的 Kinetix / 真机结果，严禁与 `58/80`、
  `63/80` 或本轮数字并列成对比表。
- 未碰确认集、未追加 seed、未重跑或回捞任何盲测、未改判据或 Tier。
- Pre 仍是 v3.47 的 {npages if npages is not None else 'N/A'} 页 deck；
  v3.48/v3.49/v3.50 的 PPT 图页嵌入与 65/67 页构建**尚未完成**，如实列为待办。
- `CONTRIBUTION.md` 五人姓名 / 学号 / 占比仍是占位，未获授权不代填。
- 外部源码仅作只读结构参考，未复制进交付代码、未入归档。
"""

STATUS_SEC = f"""

## 27. v3.50 TCA（外部源码驱动 · 零训练 · 第四承重面）

- 真实下载 {L['n_source_files']} 份 GitHub 源码（{L['source_bytes']} 字节）+ 核对
  RTC/NeurIPS 2025；诊断结论：前 28 轮全在「动作值外挂补丁」，
  本轮首次触及 `TEMPORAL_COMPOSITION`（历史代码级命中 0，ORTHOGONAL True）。
- 冻结常数 `STRIDE=8 / BLEND_STEPS=4 / BLEND_WEIGHT=0.5`，来自 ACT 与
  LeRobot 的定性结构，事前冻结，未由任何已发布结果反推。
- `V350 STAGE-2 GATE {G['n_pass']}/{G['n_checks']}`；210 个全新 seed，
  `authoritative_overlap []`；CAL 永久排除，DEV 不是 gate。
- 唯一盲测：OFF {q['off_success']}/80 → ON {q['on_success']}/80，
  Δ {q['delta']:+.4f}，McNemar p {q['mcnemar_exact_two_sided_p']:.8f}，
  CI [{q['delta_ci_95'][0]:+.6f}, {q['delta_ci_95'][1]:+.6f}]，
  C1–C5 {c['n_pass']}/5 → **{c['tier']}**。**没有提分。**
- {verdict_sentence}
- {cont_sentence}
- 八轮元分析 DESCRIPTIVE ONLY，不能改任何单轮 Tier。
- 诚实边界：Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；p<0.05 且 Δ<0
  = 统计显著变差 ≠ 效果提升。历史数字与 Tier 一字未改。
- 未完成（未冒充）：deck 仍 {npages if npages is not None else 'N/A'} 页，
  PPT 图页嵌入未做；CONTRIBUTION 占位未填。
"""

README_LINE = (
    f"\n- v3.50 新增：`TCA / Temporal Chunk Aggregation`，首个由真实 GitHub 源码"
    f"（DP / ACT / LeRobot / RTC NeurIPS 2025）驱动的第四承重面 "
    f"`TEMPORAL_COMPOSITION`。唯一盲测 OFF {q['off_success']}/80 → ON "
    f"{q['on_success']}/80，Δ {q['delta']:+.4f}，p "
    f"{q['mcnemar_exact_two_sided_p']:.8f}，C1–C5 {c['n_pass']}/5 → "
    f"**{c['tier']}**，没有提分。报告 §10.49、状态 §27、4 张 300 DPI 图、"
    "八轮元分析（DESCRIPTIVE ONLY）。诚实边界：Δ 为正 ≠ 显著性 ≠ "
    "Tier-1/2 ≠ 效果提升；机制激活 / 连续性改善 / 预测命中 / 审计全绿 / "
    "归档一致都不是效果提升。\n")

note = (
    "\n[v3.50] TCA 轮：外部源码调研 + 第四承重面 + 唯一预注册盲测 "
    f"（{c['tier']}，无提分）。详细见报告 §10.49 / 状态 §27。"
    "五人姓名 / 学号 / 占比仍需本人确认后填写，本轮未代填。\n")


def append_once(path, marker, block):
    t = T(path) if os.path.isfile(path) else ""
    if marker in t:
        return "already"
    W(path, t.rstrip("\n") + "\n" + block)
    return "appended"


res = {
    "certificate": "V350 FINALIZE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "episodes_run": 0,
    "report": append_once(REPORT, "## 10.49 v3.50 TCA", REPORT_SEC),
    "status": append_once(STATUS, "## 27. v3.50 TCA", STATUS_SEC),
    "readme": append_once(README, "- v3.50 新增", README_LINE),
    "contribution": append_once(CON, "[v3.50]", note),
    "checklist": append_once(SUB, "[v3.50]", note),
    "deck_pages_read": npages,
    "verdict": c["tier"],
    "delta": q["delta"],
    "p": q["mcnemar_exact_two_sided_p"],
    "no_improvement_claim": True,
}
json.dump(res, open(os.path.join(P, "v350_finalize.json"), "w",
                    encoding="utf-8"), ensure_ascii=False, indent=1,
          sort_keys=True)

print("=== V350 FINALIZE ===")
for k in ("report", "status", "readme", "contribution", "checklist"):
    print(" ", k, res[k])
print("deck pages", npages, "| verdict", c["tier"],
      "| delta", q["delta"], "| p", q["mcnemar_exact_two_sided_p"])
print("episodes_run 0")
