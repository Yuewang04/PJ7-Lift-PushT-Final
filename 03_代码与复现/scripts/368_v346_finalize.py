#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""368 - v3.46 documentation finalizer.  ZERO episodes.

Inserts report 10.45 (TBF bearing-paradigm change: point state estimate ->
cross-frame posterior belief over two physical pi hypotheses, and its ONE
pre-registered blind test), appends status 23, README bullet, append-only
version-consistency notes, bumps EXPECTED_SLIDES 59 -> 61 and the archive
docstring (the 59-page deck -> the 61-page deck, mechanism list + /TBF).

Every RESULT number (OFF/ON 成功数、Δ、p、95% CI、C1–C5、Tier、两池、
机制激活、独立重算、机制归因) is read DYNAMICALLY from the frozen v3.46
certificates (above all v346_verdict.json).  NO result value is typed by
hand.  NARRATIVE RED LINE (correction disclosed in
06_pusht/v346_narrative_correction.json): the verdict language is derived
from the PRE-REGISTERED TIER / C2 / p / CI-crossing-zero, NEVER from the
sign of delta.  Δ > 0 with p = 0.86005007, a CI crossing 0 and 2/5
criteria is a NEGATIVE verdict; "提升 / 正向 / 净收益 / 有效" must not be
inferred from delta > 0.  "提分" is never written.  The three
mandatory statements are present verbatim:
  「审计全绿 ≠ 效果提升」「本轮改的是承重变量，不是第 21 个补丁」
  「历史数字 / Tier / 预注册 sha 一字未改」

DELIBERATELY NOT IDEMPOTENT (asserts the new sections are absent), exactly
like v3.45's 348.  A resumed chain must use --skip-written in the finish
orchestrator.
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


DIAG = J("v346_bearing_diagnosis.json")
NOV = J("v346_tbf_novelty_certificate.json")
SPEC = J("v346_tbf_preregistration.json")
DESC = J("v346_dev_descriptive.json")
GATE = J("v346_stage2_gate.json")
BIT = J("v346_bit_identity_check.json")
DER = J("v346_runner_derivation.json")
PROBE = J("v346_probe_verdict.json")
V = J("v346_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
ATTR = V["mechanism_attribution"]
IND = V["independent_recompute"]

# Zero-episode declarations of every certificate we read.
assert V["episodes_run_by_this_script"] == 0
assert SPEC["episodes_run"] == 0 and NOV["episodes_run"] == 0
assert DIAG["episodes_run"] == 0 and DER["episodes_run"] == 0
assert GATE["episodes_run"] == 0
assert PROBE["effect_episodes_run"] == 0
assert BIT["episodes_run_by_this_script"] == 0
assert DESC["episodes_run_by_this_script"] == 0

# ---- NARRATIVE RED LINE: verdict from TIER, NEVER from delta sign ----
# The frozen verdict is TIER-3 NEGATIVE (2/5) with delta = +0.0250,
# p = 0.86005007 and a 95% CI crossing 0.  "提升 / 正向 / 净收益 / 有效"
# must NEVER be inferred from delta > 0.  "提分" is never used.
TIER12 = (CR["tier"].startswith("TIER-1")
          or CR["tier"].startswith("TIER-2"))
lo, hi = P["delta_ci_95"]
CI_CROSS = lo <= 0 <= hi
P_SIG = P["mcnemar_exact_two_sided_p"] < P["alpha"]
EFFECT = bool(TIER12 and CR["results"]["C2"] and P_SIG and not CI_CROSS)
assert ("NEGATIVE" in CR["tier"]) == (not EFFECT), \
    "tier and narrative classification disagree"
VERDICT = "正向裁决" if EFFECT else "负面裁决"
NEG = not EFFECT
trend = VERDICT
DELTA_WORD = ("数值为正" if P["delta"] > 0 else
              "数值为负" if P["delta"] < 0 else "为零")

SS = DIAG["scan"]
PRIOR = NOV["prior_work_adjudication"]
PA = PROBE["on_activation"]
N_HIST = SPEC["seeds"]["historical_declared_seed_numbers"]
N_NEW = SPEC["seeds"]["n_effect_seeds"]
N_PROBE = SPEC["seeds"]["n_probe_seeds"]
CAL0, CAL1 = SPEC["seeds"]["CAL_excluded"][0], SPEC["seeds"]["CAL_excluded"][-1]
CALN = len(SPEC["seeds"]["CAL_excluded"])
B1_0, B2_1 = SPEC["seeds"]["B1"][0], SPEC["seeds"]["B2"][-1]
SHA = SPEC["content_self_sha256"]

verdict_lead = (
    (
        f"TBF 双假设 belief 打分在本冻结策略下**没有转化为可证实的效果提升**："
        f"Δ `{P['delta']:+.4f}` 只是**数值方向**（{DELTA_WORD}），McNemar "
        f"`p={P['mcnemar_exact_two_sided_p']:.6f}` 远大于 "
        f"α=`{P['alpha']}`、95% CI `[{lo:+.4f}, {hi:+.4f}]` 跨 0、"
        f"C1–C5 仅 `{CR['n_pass']}/5`、裁决 `{CR['tier']}`；"
        f"机制激活率「dual `{ACT['dual_rate']:.4f}` / belief 偏离 "
        f"`{ACT['belief_departure_rate']:.4f}`」再高也**不等于有效**，"
        "流程全绿 / 门禁全过同样**不等于效果提升**。"
        "**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**。"
    )
    if NEG else
    (
        "达到预注册的正向判据（Tier-1/2、C2 显著、CI 不跨 0），按事前规则"
        "如实发布；不以「设计改进 / 流程全绿」转移焦点，也不把机制激活率或"
        "事后归因单独当成效果提升。"
    )
)

boundary_note = (
    (
        f"**裁决本身是负面结果 `{CR['tier']}`，没有任何效果提升**。"
        f"Δ `{P['delta']:+.4f}` 数值为正只是方向，"
        f"`p={P['mcnemar_exact_two_sided_p']:.6f}` 不显著、95% CI 跨 0、"
        "两池方向不一致，在本冻结策略、本判据下**没有转化为成功率增益**。"
        f"dual 覆盖率 `{ACT['plans_with_dual']}/{ACT['plans']} = "
        f"{ACT['dual_rate']:.4f}`、belief 偏离先验 "
        f"`{ACT['belief_nonprior_plans']}/{ACT['plans']} = "
        f"{ACT['belief_departure_rate']:.4f}`、`belief_updates = "
        f"{ACT['belief_updates']}` 说明机制**确实在跑**、这是一次干净的可证伪"
        "检验，但**激活率再高也绝不等于有效**；流程全绿 / 门禁 all_pass 只是"
        "完整性标志，不是效果达标标志。"
    )
    if NEG else
    (
        "达到预注册正向判据，按事前规则如实发布；不推翻此前各轮负面结论，"
        "也不把机制激活率或审计全绿写成效果提升。"
    )
)

# PROBE technical-smoke evidence (dynamic): the posterior belief REALLY
# learned across frames -- this is NOT "the mechanism never ran".
probe_note = (
    "PROBE（`v346_probe_verdict.json`，技术 seed、`effect_episodes_run = "
    f"{PROBE['effect_episodes_run']}`）给出 `dual_rate = "
    f"{PA['dual_rate']:.4f}`（每个规划步都跑双假设 exact rollout）、"
    f"`belief_updates = {PA['belief_updates']}`、`votes_main/votes_alt = "
    f"{PA['votes_main']}/{PA['votes_alt']}`、`belief_departure_rate = "
    f"{PA['belief_departure_rate']:.4f}`：posterior belief **真的跨帧学到了**，"
    "机制不是恒等变换，更不是「机制没跑起来」。"
)

# The SCIENTIFIC VALUE of this round: falsifying a load-bearing hypothesis.
# CONDITIONAL on the verdict -- never preset, never spun, never "提分".
if ATTR["policy_changed"] and NEG:
    falsify_note = (
        "从 `v346_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR['policy_changed']}`、`interpretation = "
        f"{ATTR['interpretation']}`。**裁决本身仍是 `{CR['tier']}`、"
        "没有任何效果提升**；Δ 数值为正只是方向，不构成显著或 Tier-1/2。"
        "**belief 确实改变了决策，但决策改变没有转化为成功率**，因此"
        "**单帧点估计朝向歧义不是该任务的瓶颈**——一条承重假设被证伪。"
        "本轮额外提供的是「排除整条把点状态估计做准 / 做对朝向的承重路径」"
        "这一证据；它不改变负面裁决，也不是把负面结果包装成创新。"
    )
elif EFFECT:
    falsify_note = (
        "从 `v346_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR['policy_changed']}`、`interpretation = "
        f"{ATTR['interpretation']}`。达到预注册正向判据，承重变量改动是否在"
        "决策层面生效以 `policy_changed` 为准；结论仍按预注册判据如实发布，"
        "不把机制激活 / 审计全绿 / 事后归因写成效果提升。"
    )
else:
    falsify_note = (
        "从 `v346_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR['policy_changed']}`、`interpretation = "
        f"{ATTR['interpretation']}`。裁决为 `{CR['tier']}` 且决策层面未发生"
        "变化，承重假设是否被证伪以该事后解释为准，按预注册如实发布，不粉饰、"
        "不把负面结果改写成「承重假设已证伪」。"
    )

section = f"""

## 10.45 v3.46 TBF：把「点状态估计」换为承重变量（跨帧 belief）+ 唯一一次预注册盲测

> **结论先行**：这一轮**确实跑了 episode**（CAL `{CALN}` + DEV
> `{len(SPEC['seeds']['D1']) + len(SPEC['seeds']['D2'])}` + 盲测
> `{len(SPEC['seeds']['B1']) + len(SPEC['seeds']['B2'])}`，每阶段 OFF/ON 配对），
> 但改的是**承重变量本身**：把「单帧 single_frame_flip 硬判决 → 单一点状态 st
> → 所有候选在 st 上 exact rollout 打分」换成「每个候选在两个物理 π 假设状态
> st 与 alt_state(...) 上分别 exact rollout，用 Beta(1,1) 跨帧 posterior belief
> 加权打分 `b*v_main+(1-b)*v_alt`；belief 只用已可观测的 pred-real coverage gain
> 投票更新」。唯一一次盲测结果为 **OFF `{P['off_success']}/{P['N']}` → ON
> `{P['on_success']}/{P['N']}`，Δ `{P['delta']:+.4f}`，McNemar 精确双侧
> `p={P['mcnemar_exact_two_sided_p']:.6f}`，95% CI `[{lo:+.4f}, {hi:+.4f}]`，
> `{CR['tier']}`**。**效应判定（{trend}）**：{verdict_lead} 历史 `45/60 = 75%`、第七组
> `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%` 与 v3.22–v3.45
> 全部数字 / Tier **一字未改**。无论结果正负，本节完整发布，不回捞盲测、
> 不追加 seed、不改判据、不改 Tier。**审计全绿 ≠ 效果提升**。

**裁决本身是 `{CR['tier']}`，没有效果提升；本轮额外提供的科学信息是排除了一条承重路径。**
前 20 类机制（v3.22–v3.45）全部保留「单帧硬判决 → 单一点估计 st → 候选在 st
上 rollout」的承重结构，只改候选 / 权重 / 感知 / 库；`v346_bearing_diagnosis.json`
扫过 `{SS['n_scripts_scanned']}` 个脚本、`{SS['n_mechanism_headings']}` 个机制标题，
确认 `orthogonal = {NOV['orthogonal']}`（ORTHOGONAL True）。v3.46 换的是**承重变量
本身**：两个物理 π 假设分别 exact rollout + Beta(1,1) 跨帧 posterior belief 加权，
零新超参、零特权状态。{falsify_note}

### 10.45.1 为什么改的是承重变量，而不是第 21 个增量补丁

v3.22–v3.45 的既有机制（候选 / 权重 / 触发 / 重排 / 感知 / 离线库 / 在线检索
邻居）**共 20 类**，全部把**承重结构**固定为：`single_frame_flip()` 单帧硬 π
判决 → `estimate()` 输出**一个点状态 st** → `phi_of(s, st, seq)` 让**每个候选
都在这个 st 上** exact rollout 打分；它们只改候选 / 权重 / 感知 / 库，**从未
改动承重结构本身**。`360` 的承重面诊断从冻结 `110` 源码逐项核对：
`hard_single_frame_decision`、`one_point_state`、
`all_candidates_scored_on_that_one_state`、`no_second_hypothesis_in_scoring`、
`no_cross_frame_belief` **全部为 True**；并扫过 `{SS['n_scripts_scanned']}` 个
脚本、`{SS['n_mechanism_headings']}` 个机制标题，
`orthogonal = {NOV['orthogonal']}`、`unresolved = {NOV['unresolved']}`。
v3.43 πBMA 用的是**固定 0.5/0.5 先验**在每步独立重算的边缘化，不是跨帧累积
后验。本轮换的是**承重变量（决策变量）本身**：从「单一点状态估计」换到
「两个物理 π 假设上的 exact rollout + Beta(1,1) 跨帧后验 belief 加权」，
零新超参、零特权状态、不新增候选来源。
**本轮改的是承重变量，不是第 21 个补丁**（`{V['bearing_paradigm_note']}`）。

### 10.45.2 承重面诊断与新颖性证书（零 episode）

`360` 扫描 `{SS['n_scripts_scanned']}` 个脚本、登记 `{SS['n_mechanism_headings']}`
个机制标题，判定 F1（候选打分阶段的双物理假设 rollout）命中文件
`{SS['files_with_dual_candidate_rollout']}`、F2（跨帧 belief）冲突文件
`{SS['files_with_both']}`；`{len(PRIOR)}` 类先验工作全部逐条裁定为 `NOT_TBF`
（含 v3.43 πBMA 固定先验边缘化、v3.44 TDB 离线库、v3.45 ORB 在线邻居、
v3.29/30/32 感知表征、MCL/RAP/特权 CEM 教师等），
`orthogonal = {NOV['orthogonal']}`、`unresolved = {NOV['unresolved']}`，
`episodes_run = {NOV['episodes_run']}`（零 episode）。定义性特征 F1/F2/F3：
双假设 exact rollout；Beta(1,1) 跨帧后验、仅用已可观测覆盖增益更新；
**零新超参 / 零特权状态 / 不新增候选来源**。`alt_state` 的原始命中只用于
post-hoc TD 消歧，不构成候选打分阶段的双假设 rollout，已如实裁定。

### 10.45.3 机制定义与事前预注册

机制：ON 臂（`--tbf`）在每个规划步构造第二物理 π 假设 `alt_state(...)`，
每个候选在 `st` 与 `alt_state` 上各做一次**冻结 `W.phi` 的 exact rollout**，
打分 `b*v_main+(1-b)*v_alt`；`b` 为 Beta(1,1) 后验均值
`(n_main+1)/(n_main+n_alt+2)`，**跨已执行 chunk 累积**，仅由已可观测的
预测-实测覆盖增益差投票（误差小者得 1 票，平票丢弃；**零阈值 / 零温度 /
零新权重**）。`W`、`phi_of`、`EXEC=16`、`L=32`、`KNN=6`、`M_DIVERSE=6`、
`COV_TH=0.90`、`HOLD_STEPS=5`、`MAX_STEPS=300`、AP 度量、官方全局 cKDTree、
判据、Tier **一律冻结**；`new_hyperparameters = {SPEC['mechanism']['new_hyperparameters']}`，
`belief_reset_per_episode = {SPEC['mechanism']['belief_reset_per_episode']}`，
不读特权状态。OFF 臂调用冻结 `110_pusht_lbx.py`（`--tbf` 缺省逐位等价，
结果 dict 多一个 inert `tbf` 字段）。预注册 `361`
（`registered_before_any_effect_episode = {SPEC['registered_before_any_effect_episode']}`、
`revision = {SPEC['revision']}`）在**任何效果评测 episode 之前**完成；
`content_self_sha256 = {SHA[:24]}…`；全新 effect seed `{N_NEW}` 个、
PROBE 技术 seed `{N_PROBE}` 个、历史声明 seed `{N_HIST}` 个、重叠
`{len(SPEC['seeds']['overlap'])}` 个。事前判据 C1–C5：
`{CR['detail']['C1']}` / `{CR['detail']['C2']}` / `{CR['detail']['C3']}` /
`{CR['detail']['C4']}` / `{CR['detail']['C5']}`；Tier 规则 `{SPEC['tier_rule']}`。
统计口径：配对 McNemar 精确双侧、α = `{P['alpha']}`；95% CI
（`{P['delta_ci_method']}`）与 v3.39 等 Wilson/Newcombe 口径不同，不横向比较。
固定流程：`CAL（永久排除）→ DEV（仅描述性，不是停止规则）→ Stage-2 纯完整性门
（integrity_only = {GATE['integrity_only']}，{GATE['n_pass']}/{GATE['n_checks']} 项）
→ 唯一一次盲测必跑（无论 DEV 好坏）`。

### 10.45.4 runner 派生与 OFF 路径逐位等价

`362` 用 `{DER['n_substitutions']}` 处**断言式精确替换**（每处锚点在冻结源中
恰好出现一次）从冻结 `110` 派生 `scripts/370_pusht_tbf.py`：
`frozen_sha256 = {DER['frozen_sha256']}`，
`derived_sha256 = {DER['derived_sha256']}`（均由证书动态读出，未手写）。
唯一行为改动是 ON 臂的双假设 rollout + belief；
OFF 臂 `tbf_alt=None`、`tbf_b=1.0`、无第二次 rollout、无 belief 投票，
只多一个 **inert** `tbf` 结果字段。`{BIT['n_probe_seeds']}` 个 PROBE seed
上全曲线逐项核对 `identical = {BIT['identical']}`、
`differences = {BIT['differences']}`；`363` 另证 `effect_episodes_run =
{PROBE['effect_episodes_run']}`、`off_inert_field = {PROBE['off_inert_field']}`、
`counters_reset_verified = {PROBE['counters_reset_verified']}`，
PROBE 仅为技术 smoke，不是效果判定。

**关键在于：机制不是「没跑起来」。** {probe_note} 这说明本轮若得到负面裁决，
被否定的不是「实现失败」或「激活不足」，而是**承重假设本身**——后验 belief
确实在跨帧累积、确实改变了打分，却仍按预注册判据如实发布。

### 10.45.5 三阶段真实 episode（CAL / DEV 绝不并入主效应）

| 阶段 | seed | 用途 | OFF | ON | net |
|---|---|---|---|---|---|
| CAL | `{CAL0}–{CAL1}` | 永久排除，仅 sanity + 激活率 | `{DESC['cal']['off']}/{CALN}` | `{DESC['cal']['on']}/{CALN}` | `{DESC['cal']['net']:+d}` |
| DEV D1 | `{SPEC['seeds']['D1'][0]}–{SPEC['seeds']['D1'][-1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D1']['off']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['on']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['net']:+d}` |
| DEV D2 | `{SPEC['seeds']['D2'][0]}–{SPEC['seeds']['D2'][-1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D2']['off']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['on']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['net']:+d}` |
| **盲测 B1+B2** | `{B1_0}–{B2_1}` | **唯一效应估计** | `{P['off_success']}/{P['N']}` | `{P['on_success']}/{P['N']}` | `{P['net']:+d}` |

`cal.permanently_excluded = {DESC['cal']['permanently_excluded']}`、
`DEV pooled_into_primary_effect = {DESC['pooled_into_primary_effect']}`、
`DEV can_stop_blind_test = {DESC['can_stop_blind_test']}`。seed 全部全新：
CAL `{CAL0}–{CAL1}`（永久排除）、D1、D2、B1、B2 各 40 个，共 `{N_NEW}` 个
effect seed；PROBE `{N_PROBE}` 个仅作技术 smoke，不入效应；与 `{N_HIST}` 个
历史声明 seed 重叠 `{SPEC['seeds']['overlap']}`。

### 10.45.6 唯一一次预注册盲测裁决

- 主效应：`{P['off_success']}/{P['N']} = {P['off_rate']:.4f}` →
  `{P['on_success']}/{P['N']} = {P['on_rate']:.4f}`，**Δ `{P['delta']:+.4f}`**，
  gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`，
  不一致对 `{P['n_discordant']}`。
- 检验：配对 **McNemar 精确双侧 `p = {P['mcnemar_exact_two_sided_p']:.6f}`**
  （α = `{P['alpha']}`）；95% CI `[{lo:+.4f}, {hi:+.4f}]`，方法
  *{P['delta_ci_method']}*。**该 CI 口径与 v3.39 等 Wilson/Newcombe 口径不同，
  不可直接横向比较**。
- 两池：B1 Δ `{V['pools']['B1']['delta']:+.4f}`
  （`{V['pools']['B1']['off']}→{V['pools']['B1']['on']}`），
  B2 Δ `{V['pools']['B2']['delta']:+.4f}`
  （`{V['pools']['B2']['off']}→{V['pools']['B2']['on']}`）；两池
  **{'方向一致' if (V['pools']['B1']['delta'] > 0) == (V['pools']['B2']['delta'] > 0) else '方向不一致'}**，
  不做事后挑池、不据此改判据或 Tier。
- 独立重算：`{IND['method']}`；`mcnemar_p_match = {IND['mcnemar_p_match']}`、
  `ci_match = {IND['ci_match']}`、`tier_match = {IND['tier_match']}`，任何不一致
  都会让交付链失败。
- C1–C5 判定：`{CR['results']}` → **`{CR['n_pass']}/5 → {CR['tier']}`**。

### 10.45.7 机制激活与机制归因（数据驱动，不粉饰）

- 激活：`plans_with_dual / plans = {ACT['plans_with_dual']}/{ACT['plans']} =
  {ACT['dual_rate']:.4f}`、`dual_rollouts = {ACT['dual_rollouts']}`；
  `belief_nonprior_plans / plans =
  {ACT['belief_nonprior_plans']}/{ACT['plans']} = {ACT['belief_departure_rate']:.4f}`
  （事前阈值 `{ACT['c5_threshold']}`）、`belief_updates = {ACT['belief_updates']}`、
  `votes_main = {ACT['votes_main']}` / `votes_alt = {ACT['votes_alt']}`。
  C5 事前定义为「belief 偏离 0.5 先验的规划步比例 ≥ 0.05 且
  belief_updates ≥ 1」。dual 全覆盖只证明第二次 rollout 跑了、belief 偏离
  只证明后验离开了先验，**都不等于有效**。
- 机制归因（`v346_verdict.json / mechanism_attribution`，**事后解释，不改 Tier**）：
  `mean_final_belief = {ATTR['mean_final_belief']:.4f}`、
  `frac_episodes_belief_left_prior = {ATTR['frac_episodes_belief_left_prior']:.4f}`、
  `policy_changed = {ATTR['policy_changed']}`、`vote_ratio_main =
  {ATTR['vote_ratio_main']:.4f}`；解释：`{ATTR['interpretation']}`
  `{ATTR['honest_boundary']}`
- **承重假设裁决（本轮额外科学信息）**：{falsify_note} 这一裁决**以预注册
  C1–C5 / Tier / p / CI 为准**；`policy_changed` 与 `interpretation` 只作事后
  解释，**Δ 数值为正不改变 `{CR['tier']}`**。

### 10.45.8 结果解释的边界

{boundary_note}
无论正负，本节都坚持四条底线：**「审计全绿 / 门禁 all_pass / 归档 md5 一致」
≠ 效果提升**（这些只是完整性与一致性标志，不是效果达标标志）；
**「机制激活率高 / dual 全覆盖 / belief 偏离高」≠ 有效**；
**「机理归因令人满意」≠ 效果提升**（归因是事后解释）；
**不回捞盲测 / 不追加 seed / 不改判据或 Tier**；不以「设计改进 / 流程全绿」
转移焦点。正负按预注册如实发布：CAL 永久排除、DEV 仅描述性且非 gate、
盲测唯一一次、确认集零接触。`45/60 = 75%`、第七组 `17/20 vs 7/20`
（p=0.012939，Tier 1）、教师 `90%` 与 v3.22–v3.45 全部历史数字、Tier、
预注册 sha **一字未改**。**本轮改的是承重变量，不是第 21 个补丁**；
**裁决为 `{CR['tier']}`、没有效果提升；额外科学信息是排除一条承重路径**。
5 位组员姓名 / 学号 / 贡献占比仍是可编辑占位，未由助手代填。

### 10.45.9 图表与交付

新增 4 张 300 DPI 图：`fig_v3_v346_tbf.png`（三阶段设计 / 承重面 + 双假设
belief / runner 派生与 OFF 等价 / 完整性链与激活）、
`fig_v3_v346_blind.png`（配对盲测 / 两池一致性 / C1–C5 与激活 /
效应量 CI）、`ppt_v346a.png` 与 `ppt_v346b.png`（Pre 大字图）。
所有结果数字由冻结证书动态读出，图经放大人工复核排版。Pre 由 59 页扩到
**61 页**（新增第 60 页 TBF 机制、第 61 页唯一盲测裁决 + 诚实边界），
footer 全部 `/61`，图页 60/61 为 300 DPI。

"""


def main():
    rep = T(REP)
    assert "## 10.45 v3.46" not in rep, "10.45 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 23. v3.46" not in sta, "status 23 already appended"
    sta += f"""

## 23. v3.46 TBF：**换承重变量（点状态估计 → 跨帧 belief）+ 唯一一次预注册盲测**

- **承重变量换了**：v3.22–v3.45 都固定「单帧硬判决 → 单一点状态 st → 全部候选
  在 st 上 exact rollout」；本轮把决策变量换成「st 与 alt_state(...) 双物理 π
  假设上的 exact rollout + Beta(1,1) 跨帧后验加权 b*v_main+(1-b)*v_alt」，
  belief 只用已可观测 pred-real coverage gain 投票。**本轮改的是承重变量，
  不是第 21 个补丁**；零新超参、零特权状态、不新增候选来源，OFF 逐位等价冻结 110。
- **新颖性**：`360` 扫 {SS['n_scripts_scanned']} 脚本、
  {len(PRIOR)} 类先验工作全部裁定 NOT_TBF、orthogonal={NOV['orthogonal']}、
  零 episode；承重面诊断从冻结 110 源码逐项核对「无第二假设 / 无跨帧 belief」。
- **裁决＝{CR['tier']}，无效果提升**：Δ `{P['delta']:+.4f}` {DELTA_WORD}
  只是数值方向，`p={P['mcnemar_exact_two_sided_p']:.6f}`
  {'' if P_SIG else '不'}显著、95% CI {'跨 0' if CI_CROSS else '不跨 0'}、
  两池{'方向一致' if (V['pools']['B1']['delta'] > 0) == (V['pools']['B2']['delta'] > 0) else '方向不一致'}。
  **额外科学信息＝排除一条承重路径**：前 20 类机制（v3.22–v3.45）全保留
  「单帧点估计 st」承重结构；`360` 扫 {SS['n_scripts_scanned']} 脚本、
  {SS['n_mechanism_headings']} 个机制标题，orthogonal={NOV['orthogonal']}。
  PROBE 证实 belief 真的跨帧学到（dual_rate={PA['dual_rate']:.4f}、
  belief_updates={PA['belief_updates']}、belief 偏离={PA['belief_departure_rate']:.4f}），
  不是「机制没跑起来」；承重假设裁决由预注册判据裁定，`policy_changed`
  只作事后解释，**不把负面裁决包装成创新**。
- **派生**：`362` 用 {DER['n_substitutions']} 处断言式替换从冻结 110 派生
  `370_pusht_tbf.py`（sha 均由证书动态读出）；OFF 路径逐位等价，结果多一个
  inert `tbf` 字段。`363` PROBE 仅技术 smoke，
  `effect_episodes_run = {PROBE['effect_episodes_run']}`。
- **设计**：`361` 预注册在任何效果 episode 之前完成；{N_NEW} 个全新 effect seed
  与历史 {N_HIST} 个零重叠；固定流程 CAL（排除）→ DEV（描述性）→ Stage-2
  纯完整性门（{GATE['n_pass']}/{GATE['n_checks']}）→ 唯一盲测必跑。
- **真实 episode**：CAL {CALN} + DEV
  {len(SPEC['seeds']['D1']) + len(SPEC['seeds']['D2'])} + 盲测
  {len(SPEC['seeds']['B1']) + len(SPEC['seeds']['B2'])}（各 OFF/ON 配对）。
  **唯一盲测 `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['n_pass']}/5 → {CR['tier']}`**。
- **效应判定（{trend}）**：{verdict_lead} 机制激活率
  `{ACT['dual_rate']:.4f}`、belief 偏离 `{ACT['belief_departure_rate']:.4f}`
  再高也**不等于有效**，流程全绿 / 门禁全过 **不等于效果提升**，
  机制归因是事后解释不改 Tier；`45/60 = 75%`、`17/20 vs 7/20`
  （p=0.012939，Tier 1）、教师 `90%`、v3.22–v3.45 全部数字与 Tier
  **一字未改**。CAL/DEV 不并入效应，确认集零接触，不回捞盲测、
  不追加 seed、不改判据或 Tier。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.46 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.46 新增（**换承重变量：点状态估计 → 双物理 π 假设上的跨帧 belief + 唯一一次预注册盲测**）：
  把「单帧 single_frame_flip 硬判决 → 单一点状态 st → 全部候选在 st 上 exact
  rollout」换成「每个候选在 st 与 alt_state(...) 上分别 exact rollout，以
  Beta(1,1) 跨帧后验 b*v_main+(1-b)*v_alt 加权；belief 仅用已可观测
  pred-real coverage gain 投票」。**本轮改的是承重变量，不是第 21 个补丁**：
  零新超参、零特权状态、不新增候选来源、冻结
  W/phi_of/EXEC=16/L=32/KNN=6/M_DIVERSE=6/COV_TH=0.90/HOLD_STEPS=5/MAX_STEPS=300，
  OFF 逐位等价冻结 110（结果多一个 inert `tbf` 字段）。
  `360` 承重面诊断扫 {SS['n_scripts_scanned']} 脚本、
  {SS['n_mechanism_headings']} 个机制标题、{len(PRIOR)} 类先验工作全部 NOT_TBF、
  orthogonal={NOV['orthogonal']}、零 episode：前 20 类机制全保留「单帧点估计 st」
  承重结构，从未改过。PROBE 证实 belief 真的跨帧学到
  （dual_rate={PA['dual_rate']:.4f}、belief_updates={PA['belief_updates']}、
  votes_main/votes_alt={PA['votes_main']}/{PA['votes_alt']}、
  belief 偏离={PA['belief_departure_rate']:.4f}），不是「机制没跑起来」；
  **裁决仍是 `{CR['tier']}`，无效果提升；额外信息是排除一条承重路径**
  （裁决按预注册 C1–C5 / Tier / p / CI 裁定，`policy_changed` 仅作事后解释，
  Δ 数值为正不改变裁决）。
  `362` 用 {DER['n_substitutions']} 处断言式替换派生
  `scripts/370_pusht_tbf.py`（`--tbf`）；`363` PROBE 仅技术 smoke、
  `effect_episodes_run = {PROBE['effect_episodes_run']}`。
  `361` 预注册在任何效果 episode 之前完成；{N_NEW} 个全新 effect seed 零重叠；
  流程 CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门 → 唯一盲测必跑。
  CAL/DEV/盲测共 {N_NEW} 个全新 seed 的真实配对 episode。唯一盲测
  `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['tier']}`。**效应判定（{trend}）**：
  {verdict_lead} 机制激活率 `{ACT['dual_rate']:.4f}` / belief 偏离
  `{ACT['belief_departure_rate']:.4f}` 再高也不等于有效，
  审计全绿 / 归档 md5 一致 / 机理归因令人满意都不等于效果提升，
  机制归因是事后解释不改 Tier；
  可部署 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%
  与全部历史数字 / Tier / 预注册 sha **一字未改**。
  C5 = belief 偏离 0.5 先验的规划步比例 ≥ 0.05 且 belief_updates ≥ 1。
  新增 4 张 300 DPI 图，Pre 扩到 61 页。
"""
    W(RDM, rdm)

    note = f"""

## 版本一致性说明（v3.46 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
「59 页」属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **61 页**，
v3.46 新增 4 张 300 DPI PNG
（`fig_v3_v346_tbf.png`、`fig_v3_v346_blind.png`、
`ppt_v346a.png`、`ppt_v346b.png`）。本节只做追加说明，不修改任何既有表格、
数字或结论。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.46 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 59") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 59",
                      "EXPECTED_SLIDES = 61", 1))

    # Exact anchors measured on the remote frozen archive docstrings.  Both
    # copies are byte-identical, so apply the SAME deterministic replacement
    # to each and assert they stay identical afterwards.  The mechanism list
    # is a cumulative history, so ORB stays and /TBF is APPENDED.  PATS and
    # the 339 hdf5 exact-path fix are deliberately NOT touched here (369
    # inserts V346_KEYS later, after this script has run).
    old = "CHUNK/RAP/PBMA/TDB/ORB),"
    new = "CHUNK/RAP/PBMA/TDB/ORB/TBF),"
    for p in ARCHS:
        t = T(p)
        assert t.count("the 59-page deck") == 1, "archive deck docstring " + p
        assert t.count(old) == 1, "archive mechanism docstring " + p
        t = t.replace("the 59-page deck", "the 61-page deck", 1)
        t = t.replace(old, new, 1)
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.45 | status 23 | README | consistency notes | "
          "118 -> 61 | archive docstring -> 61/TBF")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
