## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮，全库统一）

> 权威成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**，同一 robosuite 1.5.2 + MuJoCo 3.3.7 栈，固定测试集一次盲测；TEST 盲测账本保持 4。
> 老师鼓励的四类拓展**全部完成并有实证**：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）、双臂接力经 Jacobian 闭环伺服 + 双臂互锁夹持优化后原生判据 **10/10（100.0%）真实完全成功**（平均 334.8 步，离桌高度达 0.196~0.398 m，两臂无碰撞干涉）。
> 报告新增「拓展实验（老师鼓励方向）」正文完整章节（四方向各含问题/方法/数据表/结论）；答辩 PPT 扩至 **21 页**（P17 口径、P18 拓展、P19 双臂轨迹与 10/10 协议、P20 口径讲透）。
> PushT 后续 v460–v482 多轴探索中，v480 DEV GATE PASS（EDGE_s2222 32/32）但**从未消耗唯一 TEST**，v481/v482 均为诚实阴性；均不覆盖权威成绩。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字仅作历史记录，以本声明为准。

---

# METADATA TEXT-DRIFT DISCLOSURE (PJ7)

Status: **DISCOVERED, VERIFIED, DISCLOSED - NOT silently repaired**.

A template-derived descriptive string originating in v3.82 (actuator reliability / intermittent command dropout) says:

> Manipulation check on the RELIABILITY perturbation; NOT a capability claim, NOT a Tier.

It appears in the `experiment_B.interpretation` metadata of published verdicts for: **v382, v383, v384**.
It does NOT appear in: v376, v377, v378, v379, v380, v381.
v3.85 has not yet produced a verdict, so no v3.85 result is affected.

## What this is

A **descriptive metadata text defect only**. The string is written as a leaf value inside `experiment_B` and is never read by any computation (audit verified 0 readers). It does not change any McNemar test, Holm adjustment, Wilson interval, criteria, prediction, A/B verdict, `capability_claim`, `verdict_is_not_a_tier`, `design_sha256`, or temporal-lock ring. All scientific numbers stand exactly as published.

## Why we do not repair it

Published verdict JSONs have their sha256 pinned by `*_packed_verify.json` archives and are re-read by `1074_generic_verify.py`. Editing any byte - even a comment-like description - would invalidate archive verification. This follows the project's existing `PREDICTION_TEMPLATE_DRIFT` precedent from v3.81: **retain verbatim, publish the discrepancy, do not silently correct history**.

## Correct reading

For each affected round, read experiment B against that round's real mechanism (see `true_mechanisms` in the audit JSON), e.g. v3.84 = actuator slew-rate limit, v3.83 = observation frame skip. The verdict labels (`*_GRADIENT_*`, `NO_REPLICATION_*`, etc.) and all statistics remain authoritative.

## Going forward

Newly generated adjudicators must use their own round's mechanism wording. This disclosure and `metadata_drift_audit.json` must be included in every subsequent closure archive.

Audit: **24/24 all_pass=True**, 0 episodes, 0 frozen files modified.
