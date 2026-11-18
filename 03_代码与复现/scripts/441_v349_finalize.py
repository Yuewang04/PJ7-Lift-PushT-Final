#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""441 - v3.49 documentation finalisation.  ZERO episodes.

Append / insert only; never rewrites historical sections, numbers, Tiers or
pre-registration.  Uses plain f-strings (NO %-formatting) so a literal '%'
in a number can never raise TypeError -- the v3.48 414 incident is not
repeated.  Idempotent: if the v3.49 marker already exists, sections are
verified but NOT rewritten.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "05_report/CONTRIBUTION.md")
SUB = os.path.join(ROOT, "05_report/SUBMISSION_CHECKLIST.md")
DECK = os.path.join(ROOT, "05_report/PJ7_v3_Pre_CAC.pptx")
OUT = os.path.join(PDIR, "v349_finalize.json")


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def verdict_sentence(V):
    """Short, dynamically derived sentence.  NEVER spin a Delta sign."""
    prm, c = V["primary"], V["criteria"]
    d, p = prm["delta"], prm["mcnemar_exact_two_sided_p"]
    if c["tier"].startswith("TIER-3"):
        if d < 0 and p < 0.05:
            return ("**统计显著的变差（显著有害）**：C2 通过但 Δ 为负，"
                    "p<0.05 且 95% CI 不跨 0，绝不是提分、绝不是 Tier-1/2。")
        if d < 0:
            return ("Δ 为负但 C2 未通过（p≥0.05）：方向偏负、不显著，"
                    "裁决为 TIER-3，不构成效果提升。")
        if d > 0:
            return ("Δ 为正但 C1–C5 未过事前门槛：Δ 为正 ≠ 显著性 ≠ "
                    "Tier-1/2 ≠ 效果提升，裁决为 TIER-3。")
        return "Δ = 0：无净方向变化，裁决为 TIER-3，不构成效果提升。"
    return "以事前 Tier 规则为准，仍需完整复核，不写成已证实的提升。"


def deck_pages():
    """Count slides with stdlib zipfile (same as v3.48 415/416).

    Neither .venv nor .venv_pusht has python-pptx installed; the original
    pptx-based helper would silently report 'not read'.  This is a
    PRE-EXECUTION engineering fix made before 441 was ever run, ZERO
    episodes, and it cannot touch any verdict, Tier, criterion or constant.
    """
    try:
        import re
        import zipfile
        with zipfile.ZipFile(DECK) as z:
            return len([n for n in z.namelist()
                        if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    except Exception:
        return None


def main():
    for p in (REP, STA, RDM):
        assert os.path.isfile(p), "missing document " + p
    V = J("v349_verdict.json")
    M = J("v349_meta_final.json")
    LIT = J("v349_literature_certificate.json")
    DIA = J("v349_bearing_diagnosis.json")
    ORTH = J("v349_orthogonality_certificate.json")
    SPEC = J("v349_ibc_preregistration.json")
    PRED = J("v349_prediction.json")
    GATE = J("v349_stage2_gate.json")
    DEV = J("v349_dev_descriptive.json")
    PROBE = J("v349_probe_verdict.json")
    assert GATE["all_pass"] is True
    assert V["episodes_run"] == 0

    pr, crit = V["primary"], V["criteria"]
    tier = crit["tier"]
    d, p = pr["delta"], pr["mcnemar_exact_two_sided_p"]
    verdict_line = verdict_sentence(V)
    harm_note = ""
    if d < 0 and p < 0.05:
        harm_note = ("- **p<0.05 且 Δ<0 = 统计显著变差，同样 ≠ 效果提升 / "
                     "≠ Tier-1/2**；C2 通过只说明效应可检出，不说明效应是好的。\n")
    pred_note = ""
    if not V["prediction_check"]["prediction_hit"]:
        pred_note = "- 盲测前预测**错了，如实发布**，不改 Tier、不改判据。\n"
    ah = V["attribution_check"]
    attr_note = (
        "事前冻结的归因预测为 **{}**；按盲测前冻结的判定规则，命中 = **{}**。"
        " 该命中/未命中**仅作报告，不是判据、不是 Tier 规则、不影响 C1–C5**。"
        .format(ah["predicted_attribution"], ah["attribution_hit"]))
    if ah["attribution_hit"]:
        attr_conclusion = (
            "裁决为 TIER-3，支持 **H_B_signal**：v3.48 的变差更可能来自"
            "残差信号本身（精确 rollout 已隐含 T 质心运动，再叠加实际位移"
            "构成 DOUBLE-COUNT），而不是单纯的「触发太频繁」。"
            " 这**排除了在冻结 110 上直接做 c_vis 位移动作校正的整个机制族**，"
            "是一个结构性负面结论，不是调参失败。")
    else:
        attr_conclusion = (
            "裁决为 TIER-1/2，事前 H_B_signal 预测被证伪，"
            "**H_A_selectivity** 获得支持：变差主要来自无条件、稠密、"
            "恒等增益的干预方式，预算化 + 正则化后不再有害。"
            " 仍需完整复核，不写成已证实的普遍提升。")

    npages = deck_pages()
    deck_line = (
        "Pre deck 实测 **{} 页**；v3.48 与 v3.49 的 PPT 图页是否补入"
        "以本节与状态 §26 记录为准，不冒充完成。".format(
            npages if npages is not None else "未读取"))
    if npages is None:
        deck_line = ("Pre deck 页数未在本脚本中读取；v3.48 与 v3.49 的 "
                     "PPT 图页与 deck 构建状态在状态 §26 中如实记录，"
                     "不冒充完成。")

    surv = LIT["search_disclosure"]
    density_348 = DIA["v348_published_verdict_read_only"]["intervention_density"]
    density_349 = PROBE["v349_probe_intervention_per_step"]

    report = f"""

## 10.48 v3.49 IBC｜首个「已发布负面结果」的预注册机制归因实验

### 10.48.1 为什么不是第 24 个增量补丁

v3.22–v3.47 共 26 轮全部作用于 **PLANNING**（候选生成 / phi 打分 / 专家权重 /
状态假设 / 跨 episode 先验），评估协议与结论形态完全同构，全部 TIER-3。
v3.48 首次转向 **EXECUTION 的 ACTION VALUE**（16 步开环队列内加入无条件
视觉质心残差），唯一盲测 `OFF 58/80 → ON 46/80`、Δ `-0.1500`、
McNemar `p=0.04277395`、95% CI `[-0.264491, -0.004531]` 不跨 0，
是**统计显著的变差**，`TIER-3 NEGATIVE (2/5)`。

v3.49 **不发明第 24 个残差信号**：残差公式与 `D_CLIP=40` 完全沿用 v3.48，
只改变事前冻结的**干预选择性**（预算 / 触发门 / 增益），在**全新 seed 池**上
做一次可证伪的**机制归因实验**。第三个承重面
`INTERVENTION_SELECTIVITY` 由此与 `PLANNING` / `ACTION_VALUE` 正交。

### 10.48.2 第二轮外部文献调研（盲测前完成，零 episode）

{surv["n_searches"]} 组检索、{len(surv["full_text_fetches"])} 次全文抓取、
{surv["n_sources_recorded"]} 篇来源逐条记录 URL / arXiv id / venue / key claim /
可移植性裁定；{len(LIT["transplantable_ids"])} 篇结构可移植、
{len(LIT["rejected_ids"])} 篇拒绝。可移植者：
`ACPPO-Corr`（arXiv:2609.36250, NeurIPS 2026，corrector 需正则化，
不能压过规划）、`Agentic-TSV`（ICCVDM 2026，Push-T，冻结策略 +
条件触发 + 轨迹自验证）、`PHYS-GATE`（arXiv:2606.00089, LeRobot PushT，
reject / gate 且「通过不是成功证书」）、`GATE-EMPIRICAL`（公开技术博客，
**非同行评审、已标注**，无条件修复 = 0% 成功、fire too often 更糟）。
`PACE`（arXiv:2606.00537v4, NeurIPS 2026, 2026-11-03 修订）指出固定
执行 horizon 不可靠，但因默认阈值需训练示范标定而**不移植**；
`DREAM-Chunk` / `VERITAS` / `DSDyn-VLA` / `DVAC` / `VLA-Feedback` /
`AdaJEPA` / `EAPN` / `FlowBender` / `RECAP` 均因需训练或需 diffusion
去噪轨迹而拒绝，`DCDP` 重新裁定为「v3.48 只搬了标题结构，丢掉了训练好的
动态编码器」。

**关键诚实披露**：这些 2026 年 6–11 月的工作在 v3.48 盲测**之前就已公开**，
v3.48 只读了 DCDP 一篇而遗漏了它们；四篇独立来源共同预言了
「无条件、稠密、恒等增益校正会破坏本来能工作的计划」——
这正是 v3.48 的实证失败形态。遗漏如实披露，**不回填、不重写任何
v3.48 证书 / 裁决 / Tier / 章节**。

### 10.48.3 承重面诊断与三个正交面

只读扫描 {DIA["scanned_scripts"]} 个脚本：{DIA["derived_runners"]} 个派生 runner
执行行逐字相同，{DIA["pre_v321_ancestors"]} 个为 v3.21 之前祖先，
{DIA["text_only_references"]} 个为纯文本引用；
**历史「干预选择性」实现命中 = {len(DIA["prior_intervention_selectivity_hits"])}**，
`ORTHOGONAL=True`。v3.48 已发表的干预密度为
`{density_348:.4f}`（改动作 12246 / 应用 18425 步）。

### 10.48.4 IBC 机制与事前冻结常数

```
规划事件：cv0 = c_vis；prev_cv = cv0；budget_left = B_MAX
执行第 k 步：
  jump = ||c_vis_k - prev_cv||_1
  仅当 jump > GATE_TAU 且 budget_left > 0 且队列步 且锚点有效：
    act = clip(q + LAMBDA * clip(c_vis_k - cv0, ±D_CLIP), 0, 512)
    budget_left -= 1
  否则：act = q（完全等于冻结 110）
  prev_cv = c_vis_k
```

`LAMBDA=0.25`（corrector 正则化）、`B_MAX=1`（最小非零干预预算）、
`GATE_TAU=8.0`（纯观测单帧安全界）、`D_CLIP=40.0`（沿用 v3.48）、
`EXEC=16 / L=32`（承继冻结 110）。**全部常数来自文献的定性结构，
在盲测前冻结，未扫描、未拟合、未由 v3.48 的 Δ / p / CI 或任何
CAL / DEV 结果反推**。零训练、零特权状态、零额外视觉调用，
不碰 `estimate()` / 候选生成 / `phi_of` / hedge / park-abort / 判据。

### 10.48.5 前瞻预注册与数据分离

`210` 个全新 seed（`95000..95539`），TRAIN 0；扫描 `{SPEC["scanned_files"]}` 个文件、
历史显式声明 `{SPEC["historical_declared_seeds"]}` 个 seed，
`authoritative_overlap = []`、`coarse overlap = []`。
`CAL 95100..95139` **永久排除**；`D1/D2` **描述性、不是 stopping rule、
不并入主效应**；`B1 95400..95439 + B2 95500..95539` 为**唯一一次盲测**的
80 对。C1–C5、Tier 规则、McNemar exact 双侧 / Clopper-Pearson 口径
与 v3.43–v3.48 **完全一致**，保证七轮同口径。

### 10.48.6 runner 派生与 OFF 逐位等价

从冻结 `110_pusht_lbx.py`（sha `d7db4a55…`）断言式派生
`scripts/434_pusht_ibc.py`，10 处 exact substitutions，`compile OK`；
所有 IBC 逻辑在 `if IBC_ON:` 内。PROBE 技术 smoke：
**23 字段 × 5 seed 差异 0**，OFF 惰性字段全零；ON 门控触发
`{sum(PROBE["on_activation"]["gate_trigger_steps"])}` 步、实施
`{sum(PROBE["on_activation"]["applied_steps"])}` 步，
干预密度从 v3.48 的 `{density_348:.4f}` 降到 `{density_349:.4f}`。
**PROBE 计数不是结果、不是门，未据此改任何常数**。

### 10.48.7 Stage-2 门、盲测前预测与七轮元分析规则

`V349 STAGE-2 GATE {GATE["n_pass"]}/{GATE["n_checks"]} all_pass True`，
`blind_prior=0`。盲测前冻结**可证伪预测**：`predicted_no_robust_gain=True`、
`predicted_c2_pass=False`、`predicted_tier=TIER-3 NEGATIVE`、
`predicted_attribution=H_B_signal`，并冻结**事前归因命中判定规则**。
预测**不是门 / 不是 stopping rule / 不是判据**，唯一盲测必须照跑；
预测正确 ≠ 效果提升，预测错误如实发布。七轮（v3.43–v3.49，各 N=80）
同口径元分析规则在盲测前冻结，`DESCRIPTIVE ONLY`、不能改任何单轮 Tier。

### 10.48.8 描述性池（校准用，非门）

"""
    for pool in ("CAL", "D1", "D2"):
        q = DEV["pools"][pool]
        report += (
            f"- `{pool}` OFF {q['off_success']}/40 → ON {q['on_success']}/40，"
            f"gained {q['gained']} / lost {q['lost']}，"
            f"Δ {q['delta']:+.4f}｜{q['note']}。\n")
    report += f"""
`CAL` 永久排除；`D1/D2` 描述性 ONLY，不并入主效应。

### 10.48.9 唯一预注册盲测裁决（如实发布）

`OFF {pr['off_success']}/80 → ON {pr['on_success']}/80`，
**Δ {d:+.4f}**，gained `{pr['n_gained']}` / lost `{pr['n_lost']}`，
McNemar exact 双侧 **p = {p:.8f}**，
95% CI `[{pr['delta_ci_95'][0]:+.6f}, {pr['delta_ci_95'][1]:+.6f}]`
（跨 0 = `{pr['ci_crosses_zero']}`）。
C1–C5 = `{crit['results']}`，`{crit['n_pass']}/5` → **{tier}**。
第四套独立重算（`math.comb` 精确二项尾 + `brentq` 解 `betainc`）
p / CI 逐位一致。

{verdict_line}
{harm_note}{pred_note}- 机制确实激活（门控 `{V['mechanism_activation']['gate_trigger_steps']}` 步、
改动作 `{V['mechanism_activation']['action_changed_steps']}` 步、
policy 改变 `{V['mechanism_activation']['policy_changed_paired_episodes']}/80` 对、
纯观测输入），但**机制激活 ≠ 效果提升**。

### 10.48.10 归因结论

{attr_note}

{attr_conclusion}

### 10.48.11 七轮同口径元分析

合并 Δ `{M['pooled']['delta_pooled']:+.6f}`，
95% CI `[{M['pooled']['delta_ci_95'][0]:+.6f}, {M['pooled']['delta_ci_95'][1]:+.6f}]`，
p `{M['pooled']['mcnemar_exact_two_sided_p']:.8f}`，跨 0 = `{M['pooled']['ci_crosses_zero']}`；
Cochran Q `{M['pooled']['heterogeneity']['cochran_Q']:.4f}`、
df `{M['pooled']['heterogeneity']['df']}`、
I² `{M['pooled']['heterogeneity']['I2']:.4f}`。
**仅结构诊断，DESCRIPTIVE ONLY，不能改任何单轮 Tier，不是 stopping rule，
不是效果提升**。

### 10.48.12 诚实边界与交付状态

- **Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**；裁决只由事前 C1–C5 决定。
- **p<0.05 且 Δ<0 = 统计显著变差，同样 ≠ 效果提升 / ≠ Tier-1/2**。
- 审计全绿、门禁全绿、归档 md5 一致、机制激活、文献支撑、
  预测命中、归因命中、元分析，**均不等于效果提升**。
- 本轮**没有拿 v3.48 盲测结果调参**：全新 seed、新预注册、
  唯一一次盲测；未重跑 / 追加 / 回捞任何盲测，未改判据或 Tier。
- 历史 `17/20 vs 7/20`、`p=0.012939`、Tier 1、`45/60 = 75%`、
  教师 `90%` 及 v3.22–v3.48 全部裁决**一字未改**。
- 首次执行前的工程修正（如实披露）：`441` / `442` 的 deck 页数读取由
  `python-pptx` 改为标准库 `zipfile`，与 v3.48 的 `415` / `416` 同口径
  （本机两个 venv 均未安装 python-pptx）；零 episode，不触碰任何裁决、
  Tier、判据、常数、seed 或盲测数据。
- {deck_line}
- `CONTRIBUTION.md` 五人姓名 / 学号 / 占比仍是占位，用户未授权代填。
"""

    marker = "## 10.48 v3.49 IBC"
    rep = T(REP)
    if marker in rep:
        report_written = False
    else:
        W(REP, rep.rstrip("\n") + "\n" + report)
        report_written = True

    status = f"""

## 26. v3.49 IBC（首个负面结果机制归因实验）

- 第二轮外部文献调研：{surv["n_searches"]} 组检索 /
  {surv["n_sources_recorded"]} 篇来源 / {len(LIT["transplantable_ids"])} 篇
  结构可移植；四篇 2026 独立来源在 v3.48 盲测前已预言其失败形态，
  遗漏如实披露、不回填历史证书。
- 第三承重面 `INTERVENTION_SELECTIVITY`：`ORTHOGONAL=True`，
  历史实现命中 0；残差信号与 D_CLIP 沿用 v3.48，只改预算 / 触发门 / 增益。
- 前瞻预注册：`210` 全新 seed、TRAIN 0、历史零重叠；
  `CAL` 永久排除，`D1/D2` 描述性 ONLY，唯一盲测 80 对。
- `V349 STAGE-2 GATE {GATE["n_pass"]}/{GATE["n_checks"]}`、
  盲测前可证伪预测与七轮元分析规则均冻结；PROBE OFF 逐位等价
  （23 字段 × 5 seed 差异 0），干预密度 {density_348:.4f} → {density_349:.4f}。
- **唯一盲测**：`OFF {pr['off_success']}/80 → ON {pr['on_success']}/80`，
  Δ {d:+.4f}，p={p:.8f}，CI `[{pr['delta_ci_95'][0]:+.6f}, {pr['delta_ci_95'][1]:+.6f}]`，
  C1–C5 {crit['n_pass']}/5 → **{tier}**。
- {verdict_line}
{harm_note}{pred_note}- 归因：事前预测 `{ah['predicted_attribution']}`，
  冻结判定命中 = `{ah['attribution_hit']}`（仅报告，不影响 C1–C5 / Tier）。
- 七轮元分析合并 Δ `{M['pooled']['delta_pooled']:+.6f}`，仅结构诊断，
  不能改 Tier。
- {deck_line}
- 本轮**没有提分**，也没有拿 v3.48 结果调参；未碰确认集、未追加 seed、
  未重跑或回捞盲测、未改判据或 Tier。
- 首次执行前工程修正：`441` / `442` 改用标准库 `zipfile` 读取 deck 页数
  （两个 venv 均无 python-pptx），零 episode，不影响任何科学锚点。
- 诚实边界：Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；
  p<0.05 且 Δ<0 = 统计显著变差，同样 ≠ 效果提升；
  审计全绿 / 归档一致 / 机制激活均不等于效果提升。
"""
    sta = T(STA)
    if "## 26. v3.49 IBC" in sta:
        status_written = False
    else:
        W(STA, sta.rstrip("\n") + "\n" + status)
        status_written = True

    readme = f"""
- v3.49 新增：首个「已发布负面结果」的预注册机制归因实验（IBC /
  Intervention-Budgeted Correction）。第二轮外部文献调研
  {surv["n_searches"]} 组 / {surv["n_sources_recorded"]} 篇，
  逐条可移植性裁定；新承重面 INTERVENTION_SELECTIVITY 与
  PLANNING / ACTION_VALUE 正交。残差信号与 D_CLIP 沿用 v3.48，
  只改事前冻结的预算 B_MAX=1 / 观测门 GATE_TAU=8 / 增益 LAMBDA=0.25。
  全新 {SPEC["n_new_seeds"]} 个 seed、TRAIN 0、唯一盲测 80 对；
  OFF {pr['off_success']}/80 → ON {pr['on_success']}/80，
  Δ {d:+.4f}，p={p:.8f}，{tier}。{verdict_line}
  p<0.05 且 Δ<0 = 统计显著变差，≠ 效果提升；审计全绿 /
  归档一致 / 机制激活 / 文献支撑 / 预测命中 / 归因命中均不等于效果提升。
  报告 §10.48、状态 §26、4 张 300 DPI 图、裁决 / 七轮元分析 / 审计 /
  归档 tgz。本轮没有提分，也没有拿 v3.48 结果调参。
"""
    rdm = T(RDM)
    if "- v3.49 新增" in rdm:
        readme_written = False
    else:
        W(RDM, rdm.rstrip("\n") + "\n" + readme)
        readme_written = True

    note = ("\n[v3.49] 追加 IBC 归因实验证据链：4 张 300 DPI 图、"
            "报告 §10.48 / 状态 §26 / README、唯一盲测裁决、七轮元分析、"
            "独立审计与归档。本轮为负面/中性结果，如实发布；"
            "未拿 v3.48 结果调参。五人姓名/学号/占比仍为占位，"
            "未获授权不代填。\n")
    # rev1 (447): do NOT reuse the name `p` here -- it shadowed the numeric
    # p-value above and made the certificate record a file path instead of
    # the p-value.  Renamed to `doc_path`; ZERO episodes, science untouched.
    for doc_path in (CON, SUB):
        if os.path.isfile(doc_path):
            t = T(doc_path)
            if "[v3.49]" not in t:
                W(doc_path, t.rstrip("\n") + "\n" + note)

    doc = {
        "certificate": "v3.49 documentation finalisation",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "report_section_written": report_written,
        "status_section_written": status_written,
        "readme_entry_written": readme_written,
        "resume_mode_used": not (report_written and status_written
                                 and readme_written),
        "deck_pages_read": npages,
        "verdict": tier,
        "delta": d,
        "p": p,
        "verdict_sentence": verdict_line,
        "honest_boundary": (
            "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升; "
            "p<0.05 且 Δ<0 = 统计显著变差, 同样 ≠ 效果提升. "
            "审计全绿 / 归档一致 / 机制激活均不等于效果提升."),
        "document_sha256": {
            "report": hashlib.sha256(T(REP).encode("utf-8")).hexdigest(),
            "status": hashlib.sha256(T(STA).encode("utf-8")).hexdigest(),
            "readme": hashlib.sha256(T(RDM).encode("utf-8")).hexdigest(),
        },
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 FINALIZE ===")
    print("report §10.48 written", report_written,
          "| status §26 written", status_written,
          "| README written", readme_written)
    print("deck pages", npages)
    print("verdict", tier, "| delta", d, "| p", p)
    print("verdict sentence:", verdict_line)
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
