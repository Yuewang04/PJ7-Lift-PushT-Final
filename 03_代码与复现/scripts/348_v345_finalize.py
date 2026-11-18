#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""348 - v3.45 documentation finalizer.  ZERO episodes.

Inserts report 10.44 (the ORB load-bearing-surface change and its ONE
pre-registered blind test), appends status 22, README bullet, append-only
version-consistency notes, bumps EXPECTED_SLIDES 57 -> 59 and the archive
docstring (the 57-page deck -> the 59-page deck, mechanism list + /ORB).
Every RESULT number is read from frozen v3.45 certificates; no result value
is typed by hand.

v3.44's asset-generation incident / offline bootstrap+teacher libraries /
gate-check-correction certificate DO NOT exist in v3.45.  Their narrative is
replaced by the REAL v345_probe_stat_incident.json disclosure (PROBE-only
activation-statistic scope defect, rev0 runner bytes preserved, rev1 = 7
asserted substitutions).  There is NO 337/338-style correction appendix.

Deliberately NOT idempotent (asserts sections absent).
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "05_report/CONTRIBUTION.md")
CHK = os.path.join(ROOT, "05_report/SUBMISSION_CHECKLIST.md")
AUD = os.path.join(ROOT, "scripts/118_final_audit.py")
ARCHS = [os.path.join(ROOT, "make_v321_archive.py"),
         os.path.join(ROOT, "scripts", "make_v321_archive.py")]
PDIR = os.path.join(ROOT, "06_pusht")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


NOV = J("v345_orb_novelty_certificate.json")
SPEC = J("v345_orb_preregistration.json")
DESC = J("v345_dev_descriptive.json")
GATE = J("v345_stage2_gate.json")
BIT = J("v345_bit_identity_check.json")
DER = J("v345_runner_derivation.json")
INC = J("v345_probe_stat_incident.json")
V = J("v345_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

assert V["episodes_run_by_this_script"] == 0
assert SPEC["episodes_run"] == 0 and NOV["episodes_run"] == 0
assert INC["effect_estimation_episodes_run_before_fix"] == 0
assert INC["episodes_run_by_this_script"] == 0

sign = "提升" if P["delta"] > 0 else ("下降" if P["delta"] < 0 else "持平")
NEG = P["delta"] <= 0
trend = "负向" if NEG else "正向"
lo, hi = P["delta_ci_95"]

SS = NOV["source_scan"]
N_HIST = SPEC["seeds"]["historical_declared_seed_numbers"]
N_NEW = SPEC["seeds"]["n_effect_seeds"]
N_PROBE = SPEC["seeds"]["n_probe_seeds"]
CAL0, CAL1 = SPEC["seeds"]["CAL_excluded"][0], SPEC["seeds"]["CAL_excluded"][-1]
CALN = len(SPEC["seeds"]["CAL_excluded"])
B1_0, B2_1 = SPEC["seeds"]["B1"][0], SPEC["seeds"]["B2"][-1]

verdict_lead = (
    (
        f"ORB 在线检索邻居注入在本冻结策略下**没有转化为成功率增益**"
        f"（Δ `{P['delta']:+.4f}`、`p={P['mcnemar_exact_two_sided_p']:.6f}`、"
        f"95% CI `[{lo:+.4f}, {hi:+.4f}]`、`{CR['n_pass']}/5`）；"
        f"机制激活率 `{ACT['activation_rate']:.4f}` 再高也**不等于有效**，"
        "流程全绿 / 门禁全过同样**不等于效果提升**。"
    )
    if NEG else
    "在全新 seed 上有净收益，但不以「设计改进 / 流程全绿」转移焦点。"
)

boundary_note = (
    (
        "在本冻结策略、本判据下**没有转化为成功率增益**。机制激活率 "
        f"`{ACT['activation_rate']:.4f}` 与 `plans_with_orb / plans = "
        f"{ACT['plans_with_orb']}/{ACT['plans']}`、"
        f"`orb_cands / total_cands = {ACT['orb_cands']}/{ACT['total_cands']}` "
        "说明机制**确实在跑**、这是一次干净的可证伪检验，但**激活率再高也绝不等于"
        "有效**；流程全绿 / 门禁 all_pass 只是完整性标志，不是效果达标标志。"
    )
    if NEG else
    "净收益只说明该在线检索邻居注入在全新 seed 上有效，不推翻此前各轮负面结论。"
)

section = f"""

## 10.44 v3.45 ORB：把「第一层检索邻居的来源」换为承重面 + 唯一一次预注册盲测

> **结论先行**：这一轮**确实跑了 episode**（CAL `{len(SPEC['seeds']['CAL_excluded'])}` +
> DEV `{len(SPEC['seeds']['D1']) + len(SPEC['seeds']['D2'])}` + 盲测
> `{len(SPEC['seeds']['B1']) + len(SPEC['seeds']['B2'])}`，每阶段 OFF/ON 配对），
> 不再用零 episode 诊断收尾。承重面从「怎么给候选打分」换到
> 「第一层检索**邻居来自哪里**」：在冻结全局库之外，于**同一 episode 内**把实测覆盖增益
> 严格为正的已执行片段写入在线 bank，后续规划步按冻结 AP 度量注入为额外候选。
> 唯一一次盲测结果为 **OFF `{P['off_success']}/{P['N']}` → ON
> `{P['on_success']}/{P['N']}`，Δ `{P['delta']:+.4f}`，McNemar 精确双侧
> `p={P['mcnemar_exact_two_sided_p']:.6f}`，95% CI `[{lo:+.4f}, {hi:+.4f}]`，
> `{CR['tier']}`**。**效果{sign}**：{verdict_lead} 历史 `45/60 = 75%`、第七组
> `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%` 与 v3.22–v3.44
> 全部数字 / Tier **一字未改**。无论结果正负，本节完整发布，不回捞盲测、
> 不追加 seed、不改判据、不改 Tier。

### 10.44.1 为什么换的是承重面，而不是第 19 个可插拔补丁

v3.22–v3.44 的既有机制全落在同一个平面：**怎么给候选打分 / 何时触发 /
怎么重排**。v3.44（TDB，把自举轨迹并入离线示范库）改的是候选的**离线来源**，
结果为 `{CR['tier']}` 的诚实裁决；它与更早的机制一样没有把承重面移到
**在线、episode 内**的检索邻居。报告 §6.9 SCGR 给出的关键约束仍然成立：
策略是与它自己那个**有偏估计器联合标定**出来的，把真值估计灌进感知反而让
成功率下降，因此「把感知做准」不是出路。本轮换承重面：**不动打分、不动触发、
不动重排、不动冻结全局 cKDTree**，只改第一层检索邻居的**来源**——在冻结全局库
之外，增加一个 episode 内、覆盖增益验证过的在线 bank。

### 10.44.2 新颖性证书：结构式扫描 + 先验工作逐条裁定

`340` 新颖性证书扫描 `{SS['files_scanned']}` 个脚本、保留 `{SS['raw_hits']}` 条
原始命中，**未裁定 `{SS['unresolved']}` 处**，`{len(NOV['prior_art'])}` 类先验工作
全部逐条裁定为 `NOT_ORB`（含 v3.44 TDB 离线库合并、MCL 宏拼接、特权 CEM 教师、
缩短 commit 前缀、π 分支边缘化、接触/旋转基元与深度-2 前瞻、JCAP/RFC/ASR/PAM
判据编译等），`orthogonal = {NOV['orthogonal']}`，`episodes_run = {NOV['episodes_run']}`
（零 episode）。新颖性严格收窄到：**把 episode 内实测覆盖增益为正的已执行片段
作为额外第一层检索邻居在线注入**这一承重面；`zero_new_hyperparameters =
{NOV['zero_new_hyperparameters']}`、`off_path_bit_identical_to_frozen_110 =
{NOV['off_path_bit_identical_to_frozen_110']}`，与打分 / 触发 / 重排平面正交。

### 10.44.3 机制定义与事前预注册

机制：ORB bank **每个 episode 起始为空、不跨 episode 持久化、不重建冻结全局
cKDTree**；已执行 16 步片段仅在实测覆盖增益严格为正时入库；后续规划步对 bank
做冻结 AP 度量下的全线性扫描，把命中片段作为**额外**第一层候选注入，由**未改动**
的冻结 `W.phi` 打分。`W`、`phi`、精确分支 rollout、`top_B=6`、`EXEC=16`、`L=32`、
`KNN=6`、AP 度量、`clip(±60)` OCVC、判据、Tier **一律不动**；**零个新超参**
（`new_hyperparameters = {SPEC['mechanism']['new_hyperparameters']}`）。
OFF 臂调用冻结 `110_pusht_lbx.py`，ON 臂加 `--orb` 调用派生
`350_pusht_orb.py`。预注册 `341`（`revision = {SPEC['revision']}`，
`registered_before_any_effect_episode = {SPEC['registered_before_any_effect_episode']}`）
在**任何效果评测 episode 之前**完成；C1–C5、Tier 规则、统计口径、效应 seed 池、
pipeline 与 honesty commitments 全部事前冻结：`content_self_sha256 =
{SPEC['content_self_sha256'][:24]}…`；全新 effect seed `{N_NEW}` 个、PROBE 技术
seed `{N_PROBE}` 个、历史声明 seed `{N_HIST}` 个、重叠
`{len(SPEC['seeds']['overlap'])}` 个。事前判据 C1–C5 逐字节冻结：
`{CR['detail']['C1']}` / `{CR['detail']['C2']}` / `{CR['detail']['C3']}` /
`{CR['detail']['C4']}` / `{CR['detail']['C5']}`；`5/5 → TIER-1`、
`4/5 且 C2 → TIER-2`、其余 `TIER-3 NEGATIVE`。固定流程事前写死：
`CAL（永久排除）→ DEV（仅描述性，不是停止规则，绝不并入效应）→ Stage-2 纯完整性门
（integrity_only = {GATE.get('integrity_only')}，{GATE.get('n_pass')}/{GATE.get('n_checks')} 项）
→ 唯一一次盲测必跑（无论 DEV 好坏）`。统计口径：配对 McNemar 精确双侧、
α = `{P['alpha']}`；95% CI 用不一致对上的 Clopper-Pearson 区间映射到配对差。

### 10.44.4 PROBE 统计口径事故与 rev1 runner 修订（如实披露，不是结果判定）

`343` 在任何效果评测 episode 之前发现并披露 `v345_probe_stat_incident.json`：
`kind = {INC['kind']}`。rev0 派生 runner 的 ORB 激活计数器是模块级变量、
**未在 episode 间重置**，导致每行报告的是**累积**计数而非该 episode 自身计数
（PROBE 输出中 `per_row_plans` 单调非降即为证据）；若进入盲测裁决会对激活率
重复求和。证据仅来自 **PROBE 技术 seed（{INC['discovered_on']}）**，
`effect_estimation_episodes_run_before_fix =
{INC['effect_estimation_episodes_run_before_fix']}`、
`episodes_run_by_this_script = {INC['episodes_run_by_this_script']}`、
`effect_result_files_present = {INC['effect_result_files_present']}`。
修复只重置 ORB_STAT 计数器，**控制动作、成功、覆盖曲线、seed、判据、Tier、
统计、机制本身一律未改**（`unchanged = {INC['unchanged']}`）；rev0 派生证书字节
完整保留为 `06_pusht/v345_runner_derivation_rev0_superseded.json`
（`sha256` 由事故证书记录），`342` 重跑派生 rev1
（`v345_runner_derivation.json`，`revision = {DER['revision']}`，
`{DER['n_substitutions']}` 处断言式替换）。**这是统计口径范围缺陷的披露，
不是结果判定、不是放宽判据**；`disclosure_timing = {INC['disclosure_timing']}`。

### 10.44.5 runner 派生与 OFF 路径逐位等价

`DER` 用 `{DER['n_substitutions']}` 处**断言式精确替换**从冻结 `110` 派生
`350_pusht_orb.py`（每处锚点在冻结源中恰好出现一次；
`frozen_sha256 = {DER['frozen_sha256'][:24]}…`，
`derived_sha256 = {DER['derived_sha256'][:24]}…`；
`off_control_path_bit_identical = {DER['off_control_path_bit_identical']}`）。
唯一的行为改动是 ON 臂的在线检索邻居注入；OFF 臂仍逐位等价冻结 110。
`{BIT.get('n_probe_seeds', 0)}` 个 CAL seed 上的全曲线逐项核对给出
`identical = {BIT.get('identical')}`、`differences = {BIT.get('differences')}`。
AST 选项集对比证明派生 runner 只多一个布尔开关 `--orb`、无缺失项、无数值旋钮。

### 10.44.6 三阶段真实 episode（CAL / DEV 绝不并入主效应）

| 阶段 | seed | 用途 | OFF | ON | net |
|---|---|---|---|---|---|
| CAL | `{CAL0}–{CAL1}` | 永久排除，仅 sanity + 激活率 | `{DESC['cal']['off']}/{CALN}` | `{DESC['cal']['on']}/{CALN}` | `{DESC['cal']['net']:+d}` |
| DEV D1 | `{SPEC['seeds']['D1'][0]}–{SPEC['seeds']['D1'][-1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D1']['off']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['on']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['net']:+d}` |
| DEV D2 | `{SPEC['seeds']['D2'][0]}–{SPEC['seeds']['D2'][-1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D2']['off']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['on']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['net']:+d}` |
| **盲测 B1+B2** | `{B1_0}–{B2_1}` | **唯一效应估计** | `{P['off_success']}/{P['N']}` | `{P['on_success']}/{P['N']}` | `{P['net']:+d}` |

`cal.permanently_excluded = {DESC['cal']['permanently_excluded']}`、
`DEV pooled_into_primary_effect = {DESC['pooled_into_primary_effect']}`、
`DEV can_stop_blind_test = {DESC['can_stop_blind_test']}`。seed 全部全新：
CAL `{CAL0}–{CAL1}`（永久排除）、D1、D2、B1、B2 各 40 个，共
`{N_NEW}` 个 effect seed；PROBE `{N_PROBE}` 个仅作技术 smoke，不入效应；
与 `{N_HIST}` 个历史声明 seed 重叠 `{SPEC['seeds']['overlap']}`。

### 10.44.7 唯一一次预注册盲测裁决

- 主效应：`{P['off_success']}/{P['N']} = {P['off_rate']:.4f}` →
  `{P['on_success']}/{P['N']} = {P['on_rate']:.4f}`，**Δ `{P['delta']:+.4f}`**，
  gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`，
  不一致对 `{P['n_discordant']}`。
- 检验：配对 **McNemar 精确双侧 `p = {P['mcnemar_exact_two_sided_p']:.6f}`**
  （α = `{P['alpha']}`）；95% CI `[{lo:+.4f}, {hi:+.4f}]`，方法为
  *{P['delta_ci_method']}*。**该 CI 口径与 v3.39 等旧块使用的
  Wilson/Newcombe 口径不同，不可直接横向比较**，此处明确标注避免误读。
- 两池：B1 Δ `{V['pools']['B1']['delta']:+.4f}`
  （`{V['pools']['B1']['off']}→{V['pools']['B1']['on']}`），
  B2 Δ `{V['pools']['B2']['delta']:+.4f}`
  （`{V['pools']['B2']['off']}→{V['pools']['B2']['on']}`）；两池
  **{'方向一致' if (V['pools']['B1']['delta'] > 0) == (V['pools']['B2']['delta'] > 0) else '方向不一致'}**，
  不做事后挑池、不据此改判据或 Tier。
- 机制激活：`plans_with_orb / plans =
  {ACT['plans_with_orb']}/{ACT['plans']} = {ACT['activation_rate']:.4f}`
  （事前阈值 `{ACT['threshold']}`）；另有 `orb_cands / total_cands =
  {ACT['orb_cands']}/{ACT['total_cands']}`。C5 为
  `plans_with_orb / plans >= 0.05`（至少 5% 规划步注入了 ORB 候选）。
  说明验证片段**真的进入并被检索为候选**，机制不是恒等变换；但
  **激活率高绝不等于有效**（见 10.44.8）。每行 ORB 计数按 episode 独立
  （rev1 runner 重置），裁决脚本对行求和一次，不重复累计。
- C1–C5 判定：`{CR['results']}` → **`{CR['n_pass']}/5 → {CR['tier']}`**。

### 10.44.8 结果解释的边界

{boundary_note}
无论正负，本节都坚持四条底线：**「流程全绿 / 门禁 all_pass」≠ 效果提升**
（门禁通过只是完整性标志，不是效果达标标志）；**「机制激活率高」≠ 有效**；
**不把 PROBE 统计口径事故 / rev1 runner 修订当成结果判定**，
也不以「设计改进 / 流程全绿」转移焦点；
**不回捞盲测 / 不追加 seed / 不改判据或 Tier**。
`45/60 = 75%`、第七组 `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%`
与 v3.22–v3.44 全部历史数字、Tier、预注册 sha **一字未改**。
5 位组员姓名 / 学号 / 贡献占比仍是可编辑占位，未由助手代填。

### 10.44.9 图表与交付

新增 4 张 300 DPI 图：`fig_v3_v345_orb.png`（三阶段设计 / 新颖性正交性 /
PROBE 事故与 rev1 runner / 完整性链与 ORB 激活）、
`fig_v3_v345_blind.png`（配对盲测 / 两池一致性 / C1–C5 与机制激活 /
效应量 CI）、`ppt_v345a.png` 与 `ppt_v345b.png`（Pre 大字图）。
所有结果数字由冻结证书动态读出，图经放大人工复核排版。
Pre 由 57 页扩到 **59 页**。

"""


def main():
    rep = T(REP)
    assert "## 10.44 v3.45" not in rep, "10.44 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 22. v3.45" not in sta, "status 22 already appended"
    sta += f"""

## 22. v3.45 ORB：**换承重面（第一层检索邻居的来源）+ 唯一一次预注册盲测**

- **承重面换了**：v3.22–v3.44 的机制全在「打分 / 触发 / 重排 / 离线库」上；
  本轮不动打分，只把第一层检索邻居来源换成「冻结全局库 + episode 内覆盖增益
  验证片段的在线 bank」，按冻结 AP 度量注入额外候选，**零个新超参**，
  OFF 逐位等价冻结 110。
- **新颖性**：`340` 扫 {SS['files_scanned']} 脚本、
  {len(NOV['prior_art'])} 类先验工作全部裁定 NOT_ORB、
  未裁定 {SS['unresolved']} 处、orthogonal={NOV['orthogonal']}、零 episode。
- **PROBE 事故如实披露**：`343` 在零效果 episode 前发现 rev0 runner 的 ORB
  计数器跨 episode 累积，`kind = {INC['kind']}`，
  `effect_estimation_episodes_run_before_fix =
  {INC['effect_estimation_episodes_run_before_fix']}`；仅重置计数器，
  **判据 / Tier / 统计 / 控制动作 / seed / 结果一字未改**，rev0 字节保留为
  `v345_runner_derivation_rev0_superseded.json`，`342` 重跑派生 rev1
  （{DER['n_substitutions']} 处断言式替换）。**这是统计口径缺陷，不是结果判定**。
- **设计**：`341` 预注册在任何效果 episode 之前完成；
  {N_NEW} 个全新 effect seed 与历史 {N_HIST} 个零重叠；固定流程
  CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门
  （{GATE.get('n_pass')}/{GATE.get('n_checks')}）→ 唯一盲测必跑。
- **真实 episode**：CAL {len(SPEC['seeds']['CAL_excluded'])} +
  DEV {len(SPEC['seeds']['D1']) + len(SPEC['seeds']['D2'])} +
  盲测 {len(SPEC['seeds']['B1']) + len(SPEC['seeds']['B2'])}（各 OFF/ON 配对）。
  **唯一盲测 `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['n_pass']}/5 → {CR['tier']}`**。
- **效果{sign}（{trend}）**：{verdict_lead} 机制激活率
  `{ACT['activation_rate']:.4f}` 再高也**不等于有效**，流程全绿 / 门禁全过
  **不等于效果提升**，不把 PROBE 事故当结果、不把设计改进当效果；
  `45/60 = 75%`、`17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%`、
  v3.22–v3.44 全部数字与 Tier **一字未改**。CAL/DEV 不并入效应，确认集零接触，
  不回捞盲测、不追加 seed、不改判据或 Tier。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.45 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.45 新增（**换承重面：第一层检索邻居的来源 + 唯一一次预注册盲测**）：
  不改打分 / 触发 / 重排，把 episode 内实测覆盖增益为正的已执行片段写入在线
  bank，后续规划步按冻结 AP 度量注入为额外第一层候选；库每 episode 起始为空、
  不跨 episode、不重建冻结全局 cKDTree，零新超参，OFF 逐位等价冻结 110。
  `340` 新颖性证书扫 {SS['files_scanned']} 脚本、
  {len(NOV['prior_art'])} 类先验工作全部 NOT_ORB、未裁定
  {SS['unresolved']} 处、orthogonal={NOV['orthogonal']}。
  **PROBE 统计口径事故如实披露**：`343` 在
  {INC['effect_estimation_episodes_run_before_fix']} 个效果 episode 前发现
  rev0 runner 激活计数跨 episode 累积（`kind = {INC['kind']}`），属统计口径缺陷、
  非结果判定；仅重置计数器，判据 / Tier / 统计 / 控制动作 / seed / 结果一字未改，
  rev0 派生字节保留为 `v345_runner_derivation_rev0_superseded.json`，
  `342` 派生 rev1（{DER['n_substitutions']} 处断言式替换）。
  `341` 预注册在任何效果 episode 之前完成；{N_NEW} 个全新 effect seed 零重叠；
  流程 CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门 → 唯一盲测必跑。
  CAL/DEV/盲测共 {N_NEW} 个全新 seed 的真实配对 episode。唯一盲测
  `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  `{CR['tier']}`。**效果{sign}（{trend}）**：{verdict_lead}
  机制激活率 `{ACT['activation_rate']:.4f}` 再高也不等于有效，
  流程全绿 / 门禁全过不等于效果提升，PROBE 事故不是结果，不把设计改进当效果；
  可部署 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%
  与全部历史数字一字未改。**
  C5 = 至少 5% 规划步注入 ORB 候选（plans_with_orb / plans >= 0.05）。
  新增 4 张 300 DPI 图，Pre 扩到 59 页。
"""
    W(RDM, rdm)

    note = f"""

## 版本一致性说明（v3.45 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **59 页**，
v3.45 新增 4 张 300 DPI PNG
（`fig_v3_v345_orb.png`、`fig_v3_v345_blind.png`、
`ppt_v345a.png`、`ppt_v345b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.45 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 57") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 57",
                      "EXPECTED_SLIDES = 59", 1))

    # Exact anchors measured on the remote frozen archive docstrings.  Both
    # copies are byte-identical, so apply the SAME deterministic replacement
    # to each and assert they stay identical afterwards.  NOTE: the mechanism
    # list is a cumulative history, so TDB stays and /ORB is APPENDED (this
    # one line is deliberately NOT subject to the global TDB->ORB rename).
    # The 339 hdf5 PATS fix is already present on the remote and is NOT
    # re-applied here; PATS is left untouched.
    old = "CHUNK/RAP/PBMA/TDB),"
    new = "CHUNK/RAP/PBMA/TDB/ORB),"
    for p in ARCHS:
        t = T(p)
        assert t.count("the 57-page deck") == 1, "archive deck docstring " + p
        assert t.count(old) == 1, "archive mechanism docstring " + p
        t = t.replace("the 57-page deck", "the 59-page deck", 1)
        t = t.replace(old, new, 1)
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.44 | status 22 | README | consistency notes | "
          "118 -> 59 | archive docstring -> 59/ORB")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
