## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮之修正：撤回 10/10 声明，双臂接力权威数字 11/30）

> **重要更正（主动撤回，诚实性红线）**：本包此前多处出现的「双臂接力 **10/10（100%）**、平均 334.8 步」**已撤回**。
> 追查证据链发现：该 10/10 取自**人工挑选的 10 个 seed 子集**（60001/60005/60007/60009/60010/60011/60020/60023/60030/60034，其中 60030、60034 已跨出 60000–60029 评估带），属**种子选择偏差**；
> 用同一「12 阶段双闭环互锁」脚本（`handover_proven.py`）在完整评估带 60000–60029 上复跑，仅 **2/30**。证据：`05_关键证据/ext_twoarm_handover_proven_full30_retraction.json`（30 seed 逐条）。原 10/10 JSON（`ext_twoarm_handover_probe.json`）保留作历史留档，不再作为成绩引用。
>
> ① 双臂接力**权威数字为 11/30（36.7%）**：`handover_v15.py`（真抓 handle + 腕部轴向闭环 + 两段式交接 + 相对降落抓取）在 60000–60029 全带上按原生判据 **11/30 成功**，成功即稳定保持 30 步，h_rel≈0.29 m（阈值 0.10 m），证据 `05_关键证据/ext_twoarm_handover_v15_final30.json`；相对 v4 的 2/30 提升 **5.5 倍**，不挑 seed、可复现。
> ② 答辩版 PPT 为 **21 页**（P17 最终口径更正、P18 四大拓展全覆盖、P19 双臂成功轨迹、P20 自搭环境口径讲透）；P19 页内与讲稿中的成功率口径以本声明 **11/30** 为准。
> ③ 报告新增「拓展实验（老师鼓励方向）」完整章节，并追加第五十八轮（控制栈根因定位）与第五十九轮（真抓取 + 腕部姿态闭环突破）两轮分析。
> ④ 其余拓展数字不变：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）。
> ⑤ 权威主成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**；PushT TEST 零消耗（盲测账本保持 4）；v480 DEV GATE PASS 未消耗 TEST，v481/v482 诚实阴性。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字（含 0/4、2/30、10/10）仅作历史记录，以本声明为准。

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
