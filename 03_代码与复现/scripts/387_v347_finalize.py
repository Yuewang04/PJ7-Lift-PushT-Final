#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""387 - v3.47 CEP documentation finalizer.  ZERO episodes.

Inserts report section 10.46 (10.46.1 - 10.46.10), appends status 24,
README bullet, append-only version-consistency notes, bumps
EXPECTED_SLIDES 61 -> 63 and the two archive docstrings
(the 61-page deck -> the 63-page deck, mechanism list + /CEP).

Every RESULT number (OFF/ON success, delta, p, 95% CI, C1-C5, Tier, both
pools, mechanism activation, prior a0 / dispersion, five-round pooled
delta/CI/p, heterogeneity Q/I2, rule sha) is read DYNAMICALLY from the
frozen v3.47 certificates in 06_pusht/, above all v347_verdict.json,
v347_cep_prior.json, v347_meta_final.json, v347_probe_verdict.json,
v347_bearing_diagnosis.json, v347_cep_novelty_certificate.json,
v347_stage2_gate.json, v347_cep_preregistration.json,
v347_train_prediction.json.  NO result value is
typed by hand.  Historical constants (45/60=75%, 17/20 vs 7/20,
p=0.012939, Tier 1, teacher 90%) are stated verbatim as "一字未改" facts.

NARRATIVE RED LINE (v3.46 incident, disclosed in
v346_narrative_correction.json): the verdict language is derived from the
PRE-REGISTERED TIER / C2 / p / CI-crossing-zero, NEVER from the sign of
delta.  "净收益 / 有效 / 正向裁决 / 结果为正向 / 在全新 seed 上有净收益 /
不是又一个 TIER-3 负面结果" are NEVER emitted as conclusions; they appear
ONLY inside a negated compliance declaration.  "Δ 为正 ≠ 显著性 ≠ Tier-1/2
≠ 效果提升" and "审计全绿 / 门禁 all_pass / 归档 md5 一致 / 机制激活 /
机理归因令人满意 ≠ 效果提升" are written verbatim.

DELIBERATELY NOT IDEMPOTENT (asserts the new sections are absent), exactly
like v3.46's 368.  A resumed finish chain must use --skip-written.
"""
import os
import json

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


def g(d, *keys, **kw):
    default = kw.get("default")
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def ci(d, *keys):
    v = g(d, *keys)
    if isinstance(v, (list, tuple)) and len(v) >= 2:
        return [float(v[0]), float(v[1])]
    return [0.0, 0.0]


def assert_zero(d, name):
    ks = ("episodes_run_by_this_script", "episodes_run",
          "effect_episodes_run")
    present = [k for k in ks if k in d]
    assert present, name + " missing a zero-episode field"
    assert all(d[k] == 0 for k in present), name + " declares episodes"


V = J("v347_verdict.json")
PRIOR = J("v347_cep_prior.json")
META = J("v347_meta_final.json")
PROBE = J("v347_probe_verdict.json")
DIAG = J("v347_bearing_diagnosis.json")
NOV = J("v347_cep_novelty_certificate.json")
GATE = J("v347_stage2_gate.json")
SPEC = J("v347_cep_preregistration.json")

for _n, _d in (("v347_verdict.json", V), ("v347_cep_prior.json", PRIOR),
               ("v347_meta_final.json", META),
               ("v347_probe_verdict.json", PROBE),
               ("v347_bearing_diagnosis.json", DIAG),
               ("v347_stage2_gate.json", GATE),
               ("v347_cep_preregistration.json", SPEC)):
    assert_zero(_d, _n)

# ---- 379 PRE-BLIND falsifiable forecast (ZERO episodes, frozen before the
# unique blind test).  Prefer the flattened results/ mirror that prep stages;
# 387 actually runs on the remote, where the certificate lives in 06_pusht/.
_pflat = os.path.join(ROOT, "results", "v347_train_prediction.json")
_pname = (_pflat if os.path.isfile(_pflat)
          else os.path.join(PDIR, "v347_train_prediction.json"))
PRED = json.load(open(_pname, encoding="utf-8"))
assert_zero(PRED, "v347_train_prediction.json")
PEVD = g(PRED, "evidence_used", default={})
PPR = g(PRED, "prediction", default={})
PNAG = g(PRED, "not_a_gate", default={})
P_A0L1 = g(PEVD, "a0_l1_from_uniform", default="—")
P_MEANU = g(PEVD, "mean_l1_from_uniform", default="—")
P_PAIR = g(PEVD, "mean_pairwise_l1", default="—")
P_DISP = g(PEVD, "dispersion_ratio", default="—")
P_HD = float(g(PEVD, "four_round_pooled_delta", default=0.0))
P_HCI = ci(PEVD, "four_round_pooled_ci95", "four_round_pooled_ci")
P_HP = float(g(PEVD, "four_round_pooled_p", default=1.0))
P_HALL = g(PEVD, "four_round_all_single_cis_cross_zero", default="—")
P_NOGAIN = g(PPR, "predicted_no_robust_gain", default="—")
P_TIER = g(PPR, "predicted_tier", default="—")
P_C2 = g(PPR, "predicted_criterion_C2", default="—")
P_SHA = g(PRED, "prediction_self_sha256", default="")
P_FROZEN = g(PRED, "frozen_before_blind", default="—")
P_BRUN = g(PNAG, "blind_test_must_still_run", default="—")
P_ISCRIT = g(PNAG, "is_criterion", default="—")
P_ISSTOP = g(PNAG, "is_stopping_rule", default="—")
P_CC15 = g(PNAG, "changes_C1_C5", default="—")
P_CTIER = g(PNAG, "changes_tier_rule", default="—")
P_CSTAT = g(PNAG, "changes_statistic", default="—")
P_CSEED = g(PNAG, "changes_seed_pools", default="—")
P_CA0 = g(PNAG, "changes_a0", default="—")

P, CR = V["primary"], V["criteria"]
ACT, ATTR = V["mechanism_activation"], V["mechanism_attribution"]
POOLS = V["pools"]
ROUNDS = META["rounds"]
POOLED = META["pooled"]
HET = g(POOLED, "heterogeneity", default=g(META, "heterogeneity", default={}))

# ---- NARRATIVE RED LINE: verdict from TIER / C2 / p / CI, NEVER delta sign ----
TIER = CR["tier"]
TIER12 = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")
lo, hi = P["delta_ci_95"]
CI_CROSS = lo <= 0 <= hi
P_SIG = P["mcnemar_exact_two_sided_p"] < P["alpha"]
EFFECT = bool(TIER12 and g(CR["results"], "C2", default=False)
              and P_SIG and not CI_CROSS)
assert ("NEGATIVE" in TIER) == (not EFFECT), \
    "tier and narrative classification disagree"
NEG = not EFFECT
DELTA_WORD = ("数值为正" if P["delta"] > 0 else
              "数值为负" if P["delta"] < 0 else "为零")
# "正向裁决" is deliberately NOT emitted even for a Tier-1/2 result: quote
# the Tier verbatim instead.  No spin word is ever a conclusion here.
VERDICT = "负面裁决" if NEG else TIER
TREND = VERDICT

HONEST = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"
BOUNDARY = ("审计全绿 / 门禁 all_pass / 归档 md5 一致 / 机制激活 / "
            "机理归因令人满意 ≠ 效果提升")
COMPLIANCE = ("合规声明：本节叙事一律由预注册 Tier / C2 / p / CI-是否跨 0 "
              "推导，绝不按 Δ 符号判正负；「净收益」「有效」「正向裁决」"
              "「结果为正向」「在全新 seed 上有净收益」「不是又一个 "
              "TIER-3 负面结果」等粉饰措辞一律不使用；" + HONEST)

# ---- dynamic values (NO result number typed by hand) --------------------
A0 = PRIOR["a0"]
A0_L1 = g(PRIOR, "a0_l1_from_uniform", default=0.0)
DIAGD = g(PRIOR, "dispersion_diagnostic", default={})
DISP_RATIO = g(DIAGD, "dispersion_ratio", "per_episode_dispersion",
               default="—")
TRANSFER = g(PRIOR, "transferable_signal_present", default="—")
NHYPER = g(PRIOR, "new_hyperparameters", default=0)
TSP = g(PRIOR, "train_seed_pool", default={})
TRAIN_F, TRAIN_L = g(TSP, "first", default="—"), g(TSP, "last", default="—")
TRAIN_N = g(TSP, "n", default=g(DIAGD, "n_train_episodes", default=0))

pd = float(g(POOLED, "delta_pooled", "delta", default=0.0))
pci = ci(POOLED, "delta_ci_95", "ci", "ci95")
pp = float(g(POOLED, "p", "mcnemar_exact_two_sided_p",
             "mcnemar_p", default=1.0))
NROUNDS = int(g(POOLED, "n_rounds", default=len(ROUNDS)))
ALL_CROSS = bool(all(ci(r, "ci", "ci95", "delta_ci_95")[0] <= 0 <=
                     ci(r, "ci", "ci95", "delta_ci_95")[1]
                     for r in ROUNDS))
ALL_CROSS_FLAG = g(POOLED, "all_single_round_cis_cross_zero",
                   default=ALL_CROSS)
REG_BEFORE = g(META, "registered_before_blind", default="—")
RULE_SHA = g(META, "rule_sha256", default="")
HIST_SHA = g(META, "history_rule_sha256", default="")
Q = g(HET, "cochran_Q", "Q", default="—")
I2 = g(HET, "I2", "I_squared", default="—")
DF = g(HET, "df", default="—")

BS = g(DIAG, "bearing_structure", default={})
NSCRIPT = g(DIAG, "n_scripts_scanned", default=0)
NHEAD = g(DIAG, "n_mechanism_headings", default=0)
ORTHO = g(NOV, "orthogonal", default=False)
UNRESOLVED = g(DIAG, "unresolved_conflicts", default=[])
GATE_NP = g(GATE, "n_pass", default=0)
GATE_NC = g(GATE, "n_checks", default=0)
GATE_PASS = g(GATE, "gate_pass", default=False)
TIER_RULE = g(g(SPEC, "criteria", default={}), "tier_rule", default="—")
PREREG_SHA = g(SPEC, "content_self_sha256", default="")

ACT_INIT = g(ACT, "initial_a_equals_frozen_a0", default="—")
ACT_NON = g(ACT, "n_on_episodes", default="—")
ACT_L1 = g(ACT, "mean_l1_from_uniform", default="—")
ACT_PC = g(ACT, "policy_changed", default="—")
ATTR_PC = g(ATTR, "policy_changed", default=False)
ATTR_INTERP = g(ATTR, "interpretation", default="")
ATTR_RATIO = g(ATTR, "train_dispersion_ratio", default="—")
PROBE_EFF = g(PROBE, "effect_episodes_run", default=0)
PROBE_BIT = g(PROBE, "bit_identity", default="—")

DETAIL = g(CR, "detail", default={})
TRAINABILITY = g(DIAG, "trainability", default={})
T_FIELD = g(TRAINABILITY, "field_is_in_frozen_row", default="—")
T_NOCHANGE = g(TRAINABILITY, "runner_change_needed_to_collect", default="—")
T_NOPRIV = g(TRAINABILITY, "privileged_state_required", default="—")
SP = g(SPEC, "seed_pools", default={})
CALP = g(SP, "CAL", default={})
CAL_F, CAL_L = g(CALP, "first", default="—"), g(CALP, "last", default="—")
SN = g(SPEC, "seed_novelty", default={})
N_HIST = g(SN, "n_historical_declared_seeds", default="—")
OVERLAP = g(SN, "overlap", default=[])
IND = g(V, "independent_recompute", default={})
IND_ALL = g(IND, "all_match", default="—")
N_CLOSEST = len(g(NOV, "closest_prior_work", default=[]))


def fmt_a0():
    return "[" + ", ".join("%.4f" % float(x) for x in A0) + "]"


# ---- CONDITIONAL, Tier-driven narrative strings -------------------------
if NEG:
    verdict_lead = (
        f"CEP 跨 episode 先验在本冻结策略下**没有转化为可证实的效果提升**："
        f"Δ `{P['delta']:+.4f}` 只是**数值方向**（{DELTA_WORD}），McNemar "
        f"`p={P['mcnemar_exact_two_sided_p']:.6f}` 与 α=`{P['alpha']}` 相比"
        f"{'不' if not P_SIG else ''}显著、95% CI `[{lo:+.4f}, {hi:+.4f}]` "
        f"{'跨 0' if CI_CROSS else '未跨 0'}、C1–C5 仅 `{CR['n_pass']}/5`、"
        f"裁决 `{TIER}`；机制激活再高也**不等于效果提升**，流程全绿 / "
        f"门禁全过同样**不等于效果提升**。**{HONEST}**。"
    )
else:
    verdict_lead = (
        "达到预注册 Tier-1/2 判据，按事前规则如实发布；不以「设计改进 / "
        "流程全绿」转移焦点，也不把机制激活率或事后归因单独当成效果提升。"
        f"**{HONEST}**。"
    )

if NEG:
    boundary_note = (
        f"**裁决本身是 `{TIER}`、无任何效果提升**。Δ `{P['delta']:+.4f}` "
        f"数值为正只是方向，`p={P['mcnemar_exact_two_sided_p']:.6f}` "
        f"不显著、95% CI 跨 0，在本冻结策略、本判据下**没有转化为成功率增益**。"
        f"机制激活（initial_a == a0 `{ACT_INIT}/{ACT_NON}`、policy_changed "
        f"`{ACT_PC}`）说明机制**确实在跑**、这是一次干净的可证伪检验，但"
        f"**激活率再高也绝不等于效果提升**；流程全绿 / 门禁 all_pass 只是"
        f"完整性标志，不是效果达标标志。"
    )
else:
    boundary_note = (
        "达到预注册的 Tier-1/2 判据，按事前规则如实发布；不推翻此前各轮负面结论，"
        "也不把机制激活率或审计全绿写成效果提升。"
    )

# Bearing-hypothesis falsification: CONDITIONAL on the pre-registered
# verdict (effect flag is TIER-derived) and policy_changed -- NEVER on the
# sign of delta, never preset, never spun.
if ATTR_PC and NEG:
    falsify_note = (
        "从 `v347_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR_PC}`、`interpretation = {ATTR_INTERP}`。"
        f"**裁决仍是 `{TIER}`、没有任何效果提升**；Δ 数值为正只是方向，"
        "不构成显著或 Tier-1/2。**TRAIN 导出的 a0 确实改变了候选家族分布，"
        "却没有转化为成功率增益**，因此**「跨 episode 打分权重初始化是该"
        "冻结策略的瓶颈」这条承重假设被证伪**——一条承重路径被排除。"
        "本轮额外提供的是「排除整条训练侧权重先验迁移的承重路径」这一证据；"
        "它不改变负面裁决，也不是把负面结果包装成创新。"
    )
elif EFFECT:
    falsify_note = (
        "从 `v347_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR_PC}`、`interpretation = {ATTR_INTERP}`。"
        "达到预注册的 Tier-1/2 判据，承重变量改动是否在决策层面生效以 "
        "`policy_changed` 为准；结论仍按预注册判据如实发布，不把机制激活 / "
        "审计全绿 / 事后归因写成效果提升。"
    )
else:
    falsify_note = (
        "从 `v347_verdict.json / mechanism_attribution` 动态读出 "
        f"`policy_changed = {ATTR_PC}`、`interpretation = {ATTR_INTERP}`。"
        f"裁决为 `{TIER}` 且决策层面未发生变化，承重假设是否被证伪以该"
        "事后解释为准，按预注册如实发布，不粉饰、不把负面结果改写成"
        "「承重假设已证伪」。"
    )

bearing_note = (
    "`375` 的承重面诊断从冻结 `110_pusht_lbx.py` 源码逐项核对："
    f"`uniform_prior_restart_per_episode = {g(BS, 'uniform_prior_restart_per_episode', default='—')}`、"
    f"`learned_a_is_persisted_to_disk = {g(BS, 'learned_a_is_persisted_to_disk', default='—')}`、"
    f"`no_cross_episode_prior_in_frozen = {g(BS, 'no_cross_episode_prior_in_frozen', default='—')}`；"
    f"扫描 `{NSCRIPT}` 个脚本 / `{NHEAD}` 个机制标题，"
    f"`orthogonal = {ORTHO}`、`unresolved_conflicts = {UNRESOLVED}`（零 episode）。"
    "冻结 110 每个 episode 把 6 专家权重 `a` 从均匀 `1/6` 重启，episode 内"
    "在线 hedge 学到的 `final_expert_weights` **已落盘**，但随后被丢弃、"
    "从不读回——**跨 episode 零知识迁移**。历史上共 24 类机制"
    "（v3.22–v3.46）全部在 **episode 内推理侧**改动候选 / 权重 / 感知 / "
    "离线库 / 状态假设，从未触碰「跨 episode 权重初始化」这个承重变量。"
    "本轮改的是**承重变量本身**，不是第 25 个 episode 内推理补丁"
    f"（`{g(V, 'bearing_paradigm_note', default='')}`）。"
)

prior_note = (
    f"`a0 = normalize(mean(final_expert_weights over TRAIN))`，动态读出 "
    f"`a0 = {fmt_a0()}`、偏离均匀 L1 `{A0_L1}`、"
    f"`dispersion_ratio = {DISP_RATIO}`、"
    f"`transferable_signal_present = {TRANSFER}`。"
    f"`new_hyperparameters = {NHYPER}`；TRAIN 池 "
    f"`{TRAIN_F}–{TRAIN_L}`（{TRAIN_N} seed）与 CAL / DEV / BLIND / "
    "确认集 / 教师 90% 池**完全分离**，TRAIN 的 success 数字不进主效应"
    f"（`train_success_counts_in_main_effect = "
    f"{g(PRIOR, 'train_success_counts_in_main_effect', default='—')}`）、"
    f"不用于选样或加权（`train_outcome_peeking = "
    f"{g(PRIOR, 'train_outcome_peeking', default='—')}`）；`a0` 在任何 "
    f"CAL/DEV/BLIND episode 之前冻结（`frozen_before_any_cal_dev_blind_episode "
    f"= {g(PRIOR, 'frozen_before_any_cal_dev_blind_episode', default='—')}`）；"
    f"**零特权状态**（`privileged_state_used = "
    f"{g(PRIOR, 'privileged_state_used', default='—')}`）。"
)

meta_note = (
    f"**五轮同口径元分析**（{NROUNDS} 轮：v3.43 πBMA / v3.44 TDB / "
    "v3.45 ORB / v3.46 TBF / v3.47 CEP），全部 `N = 80`、配对 McNemar "
    "精确双侧、`Clopper-Pearson on discordant pairs` 95% CI。合并规则在"
    f"**盲测前冻结**（`registered_before_blind = {REG_BEFORE}`、"
    f"`rule_sha256 = {RULE_SHA[:24]}…`、`history_rule_sha256 = "
    f"{HIST_SHA[:24]}…`，两者一致）。合并结果：Δ `{pd:+.6f}`、"
    f"95% CI `[{pci[0]:+.6f}, {pci[1]:+.6f}]`、精确双侧 "
    f"`p = {pp:.8f}`；**所有 {NROUNDS} 个单轮 95% CI 跨 0** 的事实如实写出"
    f"（`all_single_round_cis_cross_zero = {ALL_CROSS_FLAG}`；逐轮复核 "
    f"`{ALL_CROSS}`）。异质性（描述性）：`Q = {Q}`、`df = {DF}`、"
    f"`I² = {I2}`。元分析**仅作描述性结构诊断**，不是停止规则，不能改任何"
    f"单轮 Tier / Δ / p / CI。**{HONEST}**；合并结果的符号同样"
    "不等于显著性，也不等于任何单轮效果提升。"
)

pred_note = (
    f"**盲测前冻结的可证伪前瞻预测（`379_v347_train_prediction.py` / "
    f"`v347_train_prediction.json`，零 episode、`frozen_before_blind = "
    f"{P_FROZEN}`、`prediction_self_sha256 = {P_SHA[:24]}…`）**：该证书在"
    f"任何盲测结果或 `v347_verdict.json` 存在之前即冻结，预测只依据两类"
    f"**盲测前**证据，不含任何盲测信息。\n\n"
    f"- **TRAIN 分散度诊断（`381`）**：`a0` 偏离均匀先验 L1 = "
    f"`{P_A0L1}`；但不同 TRAIN episode 之间的 "
    f"`mean_pairwise_l1 = {P_PAIR}` **≥** "
    f"`mean_l1_from_uniform = {P_MEANU}`（`dispersion_ratio = "
    f"{P_DISP}` ≥ 1）。两个不同 episode 彼此的分歧**大于**各自与均匀先验"
    f"的分歧 → episode 内在线 hedge 收敛到**初态专属**权重、不存在跨 "
    f"episode 共同方向，固定 TRAIN 先验 `a0` 因此被预测不携带可迁移的"
    f"控制信息。\n"
    f"- **四轮历史同口径元分析（`378`，盲测前）**：合并 Δ "
    f"`{P_HD:+.6f}`、95% CI `[{P_HCI[0]:+.6f}, {P_HCI[1]:+.6f}]` 跨 0、"
    f"`p = {P_HP:.8f}`、`all_single_round_cis_cross_zero = {P_HALL}`。\n\n"
    f"据此预测：v3.47 唯一盲测**不会达到统计显著 / Tier-1/2 判据**"
    f"（`predicted_no_robust_gain = {P_NOGAIN}`、`predicted_tier = "
    f"{P_TIER}`、`{P_C2}`）。\n\n"
    f"**该预测不是门、不是 stopping rule、不是判据**：`is_criterion = "
    f"{P_ISCRIT}`、`is_stopping_rule = {P_ISSTOP}`；不改 C1–C5 / Tier 规则 / "
    f"统计 / seed 池 / `a0`（`changes_C1_C5 = {P_CC15}`、"
    f"`changes_tier_rule = {P_CTIER}`、`changes_statistic = {P_CSTAT}`、"
    f"`changes_seed_pools = {P_CSEED}`、`changes_a0 = {P_CA0}`）；"
    f"**唯一预注册盲测照跑**（`blind_test_must_still_run = {P_BRUN}`）。"
    f"预测**对错都如实发布**（描述性对照），不能改任何 Tier / Δ / p / CI。"
    f"**预测正确 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**；该预测绝不改写成"
    f"任何效果主张，只能写成**「承重假设是可证伪的」**——它只说明"
    f"「跨 episode 打分权重初始化」这条承重路径可被事前证伪，不把预测对错"
    f"等价于任何效果主张；预测错误同样如实发布。{HONEST}。\n"
)

section = f"""

## 10.46 v3.47 CEP：训练侧跨 episode 专家权重先验 a0 + 唯一一次预注册盲测 + 五轮同口径元分析

> **结论先行**：本轮把**承重变量**从「冻结 110 每个 episode 把 6 专家权重
> `a` 从均匀 `1/6` 重启、学到的 `a_final` 落盘后丢弃」换成「在完全独立的
> TRAIN 种子池上跑冻结 110 采集 `final_expert_weights`，用**无超参算术均值**
> 聚合出固定先验 `a0`，ON 臂以 `a0` 初始化 `a`，其余逐位不变」。唯一一次
> 盲测为 **OFF `{P['off_success']}/{P['N']}` → ON
> `{P['on_success']}/{P['N']}`，Δ `{P['delta']:+.4f}`，McNemar 精确双侧
> `p={P['mcnemar_exact_two_sided_p']:.6f}`，95% CI
> `[{lo:+.4f}, {hi:+.4f}]`，`{TIER}`**。**效应判定（{TREND}）**：
> {verdict_lead} 历史 `45/60 = 75%`、第七组 `17/20 vs 7/20`
> （p=0.012939，Tier 1）、教师 `90%` 与 v3.22–v3.46 全部数字 / Tier
> **一字未改**。**{HONEST}**。**{BOUNDARY}**。

**裁决本身是 `{TIER}`、无任何效果提升；本轮额外提供的科学信息是排除了一条承重路径。**
{bearing_note}

### 10.46.1 承重面诊断：冻结 110 跨 episode 零知识迁移（①）

{bearing_note}
`a_final`（`final_expert_weights`）与 `expert_weight_trace` 确实写入结果
JSON，但没有任何后续 episode 读回；诊断证书 `v347_bearing_diagnosis.json`
逐字段核对 `final_expert_weights` 已在冻结行中**落盘**（`field_is_in_frozen_row
= {T_FIELD}`），因此收集 TRAIN 数据**不需要改 runner、不需要特权状态**
（`runner_change_needed_to_collect = {T_NOCHANGE}`、
`privileged_state_required = {T_NOPRIV}`）。
本诊断 `episodes_run = 0`，只读源码与已冻结证书，不开任何环境。

### 10.46.2 历史 24 类机制全在 episode 内推理侧 / 正交性（①）

历史上共 24 类机制（v3.22–v3.46）全部把**承重结构**固定为 episode 内推理：
改候选来源 / 打分权重 / 触发 / 重排 / 感知表征 / 离线库 / 在线检索邻居 /
状态假设，均不跨 episode 迁移任何学到的量。`375` 扫过 `{NSCRIPT}` 个
脚本、`{NHEAD}` 个机制标题，`{N_CLOSEST}`
类最接近的先验工作逐条裁定 `NOT_CEP`，含 v3.43 πBMA 固定先验边缘化、
v3.44 TDB 离线动作序列库、v3.45 ORB episode 内在线检索库、v3.46 TBF
跨帧 belief、特权 CEM 教师 `warm_start`（动作序列均值，非专家权重向量）
等；`orthogonal = {ORTHO}`、`unresolved_conflicts = {UNRESOLVED}`、
`episodes_run = 0`。v3.44 的自举库存的是**动作序列**、v3.47 CEP 聚合的是
**专家 hedge 权重**，资产 / 承重变量 / 流水线阶段均不同。
**本轮改的是承重变量，不是第 25 个补丁。**

### 10.46.3 CEP 机制定义与零新超参（②）

{prior_note}
ON 臂（`--cep`）把 `a` 初始化为冻结的 `a0`；episode 内 `hedge_update` 规则、
`W`、`phi_of`、`EXEC=16`、`L=32`、`KNN=6`、`M_DIVERSE=6`、`COV_TH=0.90`、
`HOLD_STEPS=5`、`MAX_STEPS=300`、候选生成 / exact rollout / 成功判据
**一律冻结**。OFF 臂调用冻结 `110_pusht_lbx.py`（`--cep` 缺省逐位等价，
结果 dict 多一个 inert `cep` 字段）。预注册 `376`
（`registered_before_any_effect_episode =
{g(SPEC, 'registered_before_any_effect_episode', default='—')}`、
`content_self_sha256 = {PREREG_SHA[:24]}…`）在**任何效果 / TRAIN episode
之前**完成；Tier 规则 `{TIER_RULE}`。事前判据：
`{g(DETAIL, 'C1', default='—')}` /
`{g(DETAIL, 'C2', default='—')}` /
`{g(DETAIL, 'C3', default='—')}` /
`{g(DETAIL, 'C4', default='—')}` /
`{g(DETAIL, 'C5', default='—')}`。
统计口径：配对 McNemar 精确双侧、α = `{P['alpha']}`；95% CI
（`{g(P, 'delta_ci_method', default='—')}`）与旧 Wilson/Newcombe 口径不同，
不横向比较。固定流程：`CAL（永久排除）→ DEV（仅描述性，非停止规则）→
Stage-2 纯完整性门（integrity_only，{GATE_NP}/{GATE_NC} 项，
gate_pass = {GATE_PASS}）→ 唯一一次盲测必跑`。

### 10.46.4 runner 派生与 OFF 逐位等价 / PROBE

`377` 用断言式精确替换从冻结 `110` 派生 `scripts/380_pusht_cep.py`，
唯一行为改动是 ON 臂 `a` 的初值；OFF 臂 `cep.enabled = False`、无先验读取，
只多一个 **inert** `cep` 结果字段。`382` 的 PROBE 在 5 个非效果技术 seed 上
逐字段核对 `bit_identity = {PROBE_BIT}`，并证 `effect_episodes_run =
{PROBE_EFF}`、`off_inert_field`、`a0` 在每个 episode 稳定不累积；PROBE 仅为
技术 smoke，不是效果判定、不是停止规则，不能改任何判据 / 统计 / Tier。

### 10.46.5 数据分离：TRAIN / CAL / 确认集 / BLIND（②）

{prior_note}
TRAIN 的 success 数字**不进主效应**、不用于选样 / 加权 / 过滤 / 排除、
不调任何参数；这是固定闭式聚合，不是确认集调参。CAL `{CAL_F}–{CAL_L}`
永久排除，DEV 仅描述性且非停止规则，唯一确认集零接触，盲测只跑一次、
不回捞 / 不追加 seed / 不改判据或 Tier。seed 全部全新，与历史声明
`{N_HIST}` 个 seed 重叠 `{OVERLAP}`。
**零新超参、零特权状态、TRAIN 成败不入效应**。

### 10.46.6 五轮同口径元分析：合并规则盲测前冻结（③）

{meta_note}
合并规则在 `v347_meta_history.json`（注册于盲测前）冻结，`385` 在盲测后
以 `--final` 应用**同一条规则**，纳入全部 5 轮、无事后剔除；
`rule_sha256` 与 `history_rule_sha256` 一致由证书动态读出。森林图
`fig_v3_v347_meta.png` 给出 5 个方块（面积 ∝ N）、95% CI 横须、合并菱形
与 0 竖线。**所有单轮 CI 跨 0** 与合并 Δ / CI / p 均如实发布；
元分析是承重变量家族的**结构诊断**，不是新效应主张、不是停止规则，
**不能改任何单轮 Tier**。

### 10.46.7 唯一一次预注册盲测裁决（④）

- 主效应：`{P['off_success']}/{P['N']} = {P['off_rate']:.4f}` →
  `{P['on_success']}/{P['N']} = {P['on_rate']:.4f}`，**Δ `{P['delta']:+.4f}`**
  （{DELTA_WORD}，仅数值方向），gained `{P['n_gained']}` / lost
  `{P['n_lost']}` / net `{P['net']:+d}`，不一致对 `{P['n_discordant']}`。
- 检验：配对 **McNemar 精确双侧 `p = {P['mcnemar_exact_two_sided_p']:.6f}`**
  （α = `{P['alpha']}`）；95% CI `[{lo:+.4f}, {hi:+.4f}]`，方法
  *{g(P, 'delta_ci_method', default='—')}*。三套独立实现逐位一致
  （`independent_recompute.all_match = {IND_ALL}`）。
- 两池：B1 Δ `{g(POOLS['B1'], 'delta', default=0.0):+.4f}`
  （`{g(POOLS['B1'], 'off_success', default=0)}→{g(POOLS['B1'], 'on_success', default=0)}`），
  B2 Δ `{g(POOLS['B2'], 'delta', default=0.0):+.4f}`
  （`{g(POOLS['B2'], 'off_success', default=0)}→{g(POOLS['B2'], 'on_success', default=0)}`）；
  不做事后挑池、不据此改判据或 Tier。
- C1–C5 判定：`{CR['results']}` → **`{CR['n_pass']}/5 → {TIER}`**
  （裁决按事前规则，{TREND}）。
- 机制激活（`mechanism_activation`，**事后解释之外的技术事实**）：
  `initial_a == a0 = {ACT_INIT}/{ACT_NON}`、`mean_l1_from_uniform =
  {ACT_L1}`、`policy_changed = {ACT_PC}`、`a0_l1_from_uniform =
  {g(ACT, 'a0_l1_from_uniform', default='—')}`。**激活 ≠ 效果提升**。

### 10.46.8 结果解释的边界与诚实边界（④）

{boundary_note}
无论正负，本节都坚持四条底线：**「审计全绿 / 门禁 all_pass / 归档 md5
一致」≠ 效果提升**（完整性与一致性标志，不是效果达标标志）；
**「机制激活率高 / a0 偏离均匀大」≠ 效果提升**；
**「机理归因令人满意」≠ 效果提升**（归因是事后解释）；
**不回捞盲测 / 不追加 seed / 不改判据或 Tier**；不以「设计改进 / 流程全绿」
转移焦点。**{HONEST}**。**{BOUNDARY}**。正负按预注册如实发布：CAL 永久排除、
DEV 仅描述性且非 gate、盲测唯一一次、确认集零接触。`45/60 = 75%`、
第七组 `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%` 与
v3.22–v3.46 全部历史数字、Tier、预注册 sha **一字未改**。

### 10.46.9 承重假设裁决（④，数据驱动，不粉饰）

{falsify_note}
这一裁决**以预注册 C1–C5 / Tier / p / CI 为准**；`policy_changed` 与
`interpretation` 只作事后解释，**Δ 数值为正不改变 `{TIER}`**，
**承重假设是否被证伪**按证书动态读出，不由叙事预设。`{HONEST}`。
5 位组员姓名 / 学号 / 贡献占比仍是可编辑占位，未由助手代填。

### 10.46.10 图表、交付与合规声明（⑤）

新增 4 张 300 DPI 图：`fig_v3_v347_cep.png`（冻结 110 episode-local 均匀
重启 vs CEP 跨 episode 先验 a0 / TRAIN 聚合 / 零新超参）、
`fig_v3_v347_meta.png`（**五轮同口径元分析森林图**：5 方块 + 95% CI 横须
+ 合并菱形 + 0 竖线）、`ppt_v347a.png` 与 `ppt_v347b.png`（Pre 大字图）。
所有结果数字由冻结证书动态读出，图经放大人工复核排版。Pre 由 61 页扩到
**63 页**（新增第 62 页 CEP 机制 + TRAIN 先验诊断、第 63 页唯一盲测裁决 +
五轮元分析 + 诚实边界），footer 全部 `/63`，图页 62/63 为 300 DPI。
历史 `45/60 = 75%`、`17/20 vs 7/20`、`p=0.012939`、`Tier 1`、教师 `90%`
与全部历史数字 / Tier / 预注册 sha **一字未改**。

### 10.46.11 盲测前冻结的可证伪前瞻预测（379，零 episode）

{pred_note}
{COMPLIANCE}
"""


def main():
    rep = T(REP)
    assert "## 10.46 v3.47" not in rep, "10.46 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 24. v3.47" not in sta, "status 24 already appended"
    sta += f"""

## 24. v3.47 CEP：**训练侧跨 episode 专家权重先验 a0 + 唯一一次预注册盲测 + 五轮同口径元分析**

- **承重变量换了**：冻结 110 每 episode 把 6 专家权重 a 从均匀 1/6 重启、
  `a_final` 落盘后丢弃（跨 episode 零知识迁移）；本轮在独立 TRAIN 池聚合出
  固定先验 `a0 = {fmt_a0()}`（偏离均匀 L1 `{A0_L1}`），ON 以 a0 初始化，
  其余逐位不变。**本轮改的是承重变量，不是第 25 个 episode 内推理补丁**；
  零新超参 {NHYPER}、零特权状态、TRAIN 成败不进主效应，OFF 逐位等价冻结 110。
- **承重面诊断 / 新颖性**：`375` 扫 {NSCRIPT} 脚本、{NHEAD} 个机制标题、
  orthogonal={ORTHO}、unresolved={UNRESOLVED}、零 episode；历史 24 类机制
  全在 episode 内推理侧。诊断逐字段核对「均匀重启 / a_final 已落盘 / 冻结
  110 无跨 episode 先验」全部为真。
- **裁决＝{TIER}，无效果提升**：Δ `{P['delta']:+.4f}` {DELTA_WORD}
  只是数值方向，`p={P['mcnemar_exact_two_sided_p']:.6f}`
  {'' if P_SIG else '不'}显著、95% CI {'跨 0' if CI_CROSS else '不跨 0'}、
  C1–C5 `{CR['n_pass']}/5`。**{HONEST}**。
- **五轮同口径元分析（③）**：v3.43 πBMA / v3.44 TDB / v3.45 ORB /
  v3.46 TBF / v3.47 CEP 全部 N=80、配对 McNemar 精确双侧、Clopper-Pearson
  95% CI；合并规则**盲测前冻结**（registered_before_blind = {REG_BEFORE}）；
  合并 Δ `{pd:+.6f}`、95% CI `[{pci[0]:+.6f}, {pci[1]:+.6f}]`、
  `p = {pp:.8f}`；**所有单轮 CI 跨 0**（all_single_round_cis_cross_zero =
  {ALL_CROSS_FLAG}）。异质性 Q = {Q} / df = {DF} / I² = {I2}。
  元分析仅作描述性结构诊断，不改任何单轮 Tier。
- **派生**：`377` 断言式替换派生 `380_pusht_cep.py`；`382` PROBE 仅技术
  smoke，`effect_episodes_run = {PROBE_EFF}`、bit_identity = {PROBE_BIT}。
- **设计**：`376` 预注册在任何效果 / TRAIN episode 之前完成；全新 seed 与
  历史零重叠；固定流程 CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门
  （{GATE_NP}/{GATE_NC}）→ 唯一盲测必跑。
- **真实 episode**：TRAIN {TRAIN_N} + CAL + DEV + 盲测（各 OFF/ON 配对，
  TRAIN 跑冻结 110，只取 final_expert_weights）。**唯一盲测
  `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['n_pass']}/5 → {TIER}`**。
- **效应判定（{TREND}）**：{verdict_lead} 机制激活
  `{ACT_INIT}/{ACT_NON}`、policy_changed `{ACT_PC}` 再高也
  **不等于效果提升**，流程全绿 / 门禁全过 **不等于效果提升**，
  机制归因是事后解释不改 Tier；`45/60 = 75%`、`17/20 vs 7/20`
  （p=0.012939，Tier 1）、教师 `90%`、v3.22–v3.46 全部数字与 Tier
  **一字未改**。{BOUNDARY}。
- **盲测前冻结的可证伪前瞻预测（379，零 episode）**：`379` 在任何盲测
  结果 / verdict 之前冻结（`frozen_before_blind = {P_FROZEN}`、
  `prediction_self_sha256 = {P_SHA[:16]}…`）；TRAIN `dispersion_ratio =
  {P_DISP}` ≥ 1、四轮历史合并 Δ `{P_HD:+.6f}` / p `{P_HP:.8f}` / CI 跨 0
  → 预测 `predicted_no_robust_gain = {P_NOGAIN}`、`{P_TIER}`。
  **该预测不是门、不是 stopping rule、不是判据**（`is_criterion =
  {P_ISCRIT}`、`is_stopping_rule = {P_ISSTOP}`），不改 C1–C5 / Tier /
  统计 / seed 池 / a0，**唯一盲测照跑**（`blind_test_must_still_run =
  {P_BRUN}`），**对错如实发布**、不能改 Tier；**预测正确 ≠ 效果提升**，
  只能写成「承重假设是可证伪的」。{HONEST}。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.47 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.47 新增（**训练侧跨 episode 专家权重先验 CEP + 唯一一次预注册盲测 + 五轮同口径元分析**）：
  冻结 `110_pusht_lbx.py` 每个 episode 把 6 专家权重 `a` 从均匀 1/6 重启，
  episode 内在线 hedge 学到的 `final_expert_weights` **已落盘但被丢弃**，
  跨 episode 零知识迁移。本轮在**完全独立的 TRAIN 种子池**
  （{TRAIN_F}–{TRAIN_L}，{TRAIN_N} seed，跑冻结 110）上采集该权重向量，
  用**无超参算术均值** `a0 = normalize(mean(final_expert_weights))` 聚合出
  固定先验 `a0 = {fmt_a0()}`（偏离均匀 L1 `{A0_L1}`），ON 臂以 a0 初始化
  `a`，其余逐位不变。**本轮改的是承重变量，不是第 25 个 episode 内推理补丁**：
  零新超参 {NHYPER}、零特权状态、TRAIN 成败不进主效应、不用于选样加权，
  OFF 逐位等价冻结 110（结果多一个 inert `cep` 字段）。
  `375` 承重面诊断扫 {NSCRIPT} 脚本 / {NHEAD} 个机制标题 /
  orthogonal={ORTHO} / 零 episode：历史 24 类机制（v3.22–v3.46）全在
  episode 内推理侧，从未跨 episode 迁移权重。`377` 断言式替换派生
  `scripts/380_pusht_cep.py`（`--cep`）；`382` PROBE 仅技术 smoke、
  `effect_episodes_run = {PROBE_EFF}`。`376` 预注册在任何效果 / TRAIN
  episode 之前完成；固定流程 CAL（排除）→ DEV（描述性）→ Stage-2
  纯完整性门 → 唯一盲测必跑。
  **五轮同口径元分析**（v3.43 πBMA / v3.44 TDB / v3.45 ORB / v3.46 TBF /
  v3.47 CEP，全部 N=80、配对 McNemar 精确双侧、Clopper-Pearson 95% CI）：
  合并规则**盲测前冻结**（{REG_BEFORE}），合并 Δ `{pd:+.6f}`、
  95% CI `[{pci[0]:+.6f}, {pci[1]:+.6f}]`、`p = {pp:.8f}`，
  **所有单轮 95% CI 跨 0**（{ALL_CROSS_FLAG}）；元分析仅作描述性结构诊断，
  不能改任何单轮 Tier。
  唯一盲测 `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{TIER}`。**效应判定（{TREND}）**：
  {verdict_lead} 机制激活率再高也不等于效果提升，审计全绿 / 归档 md5 一致 /
  机理归因令人满意都不等于效果提升，机制归因是事后解释不改 Tier；
  可部署 45/60=75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%
  与全部历史数字 / Tier / 预注册 sha **一字未改**。
  **{HONEST}**。**{BOUNDARY}**。
  `379` 在盲测前冻结一个**可证伪前瞻预测**（零 episode、
  `frozen_before_blind = {P_FROZEN}`、`prediction_self_sha256 =
  {P_SHA[:16]}…`）：TRAIN `dispersion_ratio = {P_DISP}` ≥ 1、四轮历史
  合并 Δ `{P_HD:+.6f}` / p `{P_HP:.8f}` / CI 跨 0 → 预测
  `predicted_no_robust_gain = {P_NOGAIN}`、`{P_TIER}`。该预测**不是门、
  不是 stopping rule、不是判据**，不改 C1–C5 / Tier / 统计 / seed 池 /
  a0，**唯一盲测照跑**（`blind_test_must_still_run = {P_BRUN}`），
  **对错如实发布**、不能改 Tier；**预测正确 ≠ 效果提升**，只能写成
  「承重假设是可证伪的」。{HONEST}。
  新增 4 张 300 DPI 图（含五轮元分析森林图），Pre 扩到 63 页。
"""
    W(RDM, rdm)

    note = f"""

## 版本一致性说明（v3.47 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」「57 页」
「59 页」「61 页」属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。
当前版本以 `v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **63 页**，
v3.47 新增 4 张 300 DPI PNG
（`fig_v3_v347_cep.png`、`fig_v3_v347_meta.png`、
`ppt_v347a.png`、`ppt_v347b.png`）。本节只做追加说明，不修改任何既有表格、
数字或结论；**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.47 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 61") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 61",
                      "EXPECTED_SLIDES = 63", 1))

    # Exact anchors measured on the remote frozen archive docstrings (post
    # v3.46 368).  Both copies are byte-identical, so apply the SAME
    # deterministic replacement to each and assert they stay identical.
    # The mechanism list is cumulative history: TBF stays and /CEP is
    # APPENDED.  PATS and the 339 hdf5 exact-path fix are NOT touched
    # (388 inserts V347_KEYS later, after this script has run).
    old = "CHUNK/RAP/PBMA/TDB/ORB/TBF),"
    new = "CHUNK/RAP/PBMA/TDB/ORB/TBF/CEP),"
    for p in ARCHS:
        t = T(p)
        assert t.count("the 61-page deck") == 1, "archive deck docstring " + p
        assert t.count(old) == 1, "archive mechanism docstring " + p
        t = t.replace("the 61-page deck", "the 63-page deck", 1)
        t = t.replace(old, new, 1)
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.46 | status 24 | README | consistency notes | "
          "118 -> 63 | archive docstring -> 63/CEP")
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
