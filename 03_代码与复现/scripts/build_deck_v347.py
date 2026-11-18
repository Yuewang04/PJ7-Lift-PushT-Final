#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 63-page deck for v3.47 CEP (training-side cross-episode prior).

  1..61.slide : KEPT from the v3.46 61-page deck (two pages appended).
  61.slide    : FINAL v3.46 page, updated IN PLACE with the 61->63
                page-count / version-range neutral substitutions.  Its
                footer numerator STAYS 61 -> "61 / 63" (NOT "63 / 63").
  62.slide    : v3.47 CEP mechanism + TRAIN prior diagnosis + bearing-surface
                falsification narrative + the pre-blind falsifiable forecast
                (379) line (NEW); 300 DPI ppt_v347a.png
  63.slide    : v3.47 ONE-AND-ONLY blind verdict + five-round same-protocol
                meta-analysis + honesty boundary (NEW); 300 DPI ppt_v347b.png

All footers -> /63; the two 300 DPI image pages are (62, 63).  N = 63.
Every RESULT number in the two new pages is read DYNAMICALLY from the frozen
v3.47 certificates staged into results/ (above all v347_verdict.json,
v347_cep_prior.json, v347_meta_final.json, v347_probe_verdict.json,
v347_bearing_diagnosis.json, v347_cep_novelty_certificate.json,
v347_stage2_gate.json, v347_train_prediction.json); "提分" is never written.

NARRATIVE RED LINE (v3.46 incident): the verdict language is derived from
the PRE-REGISTERED TIER / C2 / p / CI-crossing-zero, NEVER from the sign of
delta.  "净收益 / 有效 / 正向裁决 / 结果为正向 / 在全新 seed 上有净收益 /
不是又一个 TIER-3 负面结果" are NEVER emitted as conclusions; they appear
ONLY inside a negated compliance declaration.  "Δ 为正 ≠ 显著性 ≠ Tier-1/2
≠ 效果提升" and "审计全绿 / 门禁 all_pass / 归档 md5 一致 / 机制激活 /
机理归因令人满意 ≠ 效果提升" are written verbatim on the new pages.

NO long conclusion clause is appended to the derived final page: v3.45's
59.slide once overflowed child-containment by 25px after an appended long
sentence, so fix_final_page() here is a PURE VALIDATION no-op (no writes,
no appended clause) and derive_final_page() applies only length-neutral
substitutions.  "宁可精简".

DSL Text nodes contain NO bare '>' (use '≥' U+2265) and no bare '<' in text
content; comparison signs in prose use ≥ / ≤ / ≠ / 等于 / 不超过.
"""
import io
import json
import os
import re
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
PRE = os.path.join(ROOT, "PJ7_v3_Pre")
SLIDES = os.path.join(PRE, "slides")
PPT = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
EDSDK = (r"D:/Program Files/WorkBuddy/resources/app.asar.unpacked/"
         r"resources/plugins/workbuddy-builtin/skills/"
         r"workbuddy-local-office-edit/edsdk.py")
N = 63


def J(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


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


# NOTE: Text content below uses '≥' (U+2265) / '≤' / '≠', NEVER a bare '>'
# or '<'.  JSX tag brackets are syntax, not Text-node content.
DSL_62 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 22, fontWeight: 'bold', color: '#FFFFFF' }}>v3.47 CEP · 训练侧跨 episode 专家权重先验 a0</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>BEARING-PARADIGM · PREREGISTERED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#E8F3EC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 12.8, color: '#1A2230', fontWeight: 'bold', lineHeight: 1.22 }}>裁决 __TIER__：Δ __DELTA__ 仅为数值方向，p __PVAL__，95% CI __CISTATE__；Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升。改的是承重变量本身（非第 25 个补丁）。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v347a.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>旧：每 episode 从 1/6 均匀重启，a_final 已落盘却丢弃，跨 episode 零知识迁移。新：独立 TRAIN 池聚合出固定先验 a0，ON 以 a0 初始化，其余逐位不变。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v347_cep.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 承重变量与冻结量</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.24 }}>6 专家权重 a 的跨 episode 初始化：均匀重启 → 固定 a0。W / phi_of / EXEC / L / KNN / COV_TH 等全冻结；零新超参 __NHYPER__。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② CEP 机制与 a0</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>a0 = normalize(mean(TRAIN final_expert_weights))，无超参算术均值；a0 = __A0STR__，偏离均匀 L1 __A0L1__，dispersion_ratio __DISPR__。</Text>
        <Text style={{ fontSize: 11.2, color: '#2E7D5B', lineHeight: 1.20 }}>__ACT_LINE__</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 正交性与派生</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>历史 24 类机制全在 episode 内推理侧；诊断扫 __NSCRIPT__ 脚本 / __NHEAD__ 个机制标题，ORTHOGONAL __ORTHO__；380 由冻结 110 断言式替换派生，OFF 逐位等价。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>④ 数据分离与固定流程</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>TRAIN __TRAINN__ seed 与 CAL / DEV / BLIND / 确认集完全分离，成败不入主效应、零特权状态；a0 盲测前冻结。CAL 排除 → DEV 描述性 → Stage-2 纯完整性门（__NPASSG__/__NCHK__）→ 唯一盲测必跑。</Text>
        <Text style={{ fontSize: 10.9, color: '#6B4E9B', lineHeight: 1.18 }}>__PRED_LINE__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.46 · 63 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 12.6, color: '#1A2230', lineHeight: 1.20 }}>承重假设裁决：__FALSIFY__ 边界：Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；审计全绿 / 门禁 all_pass / 归档 md5 一致 / 机制激活 / 机理归因令人满意 ≠ 效果提升。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>62 / 63</Text>
  </Box>
</Slide>
"""

DSL_63 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 24, fontWeight: 'bold', color: '#FFFFFF' }}>v3.47 CEP · 唯一一次预注册盲测裁决 + 五轮元分析</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ONE BLIND TEST · __SIGN__</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.0, color: '#1A2230', fontWeight: 'bold' }}>裁决：OFF __NOFF__/__NTOT__ → ON __NON__/__NTOT__，Δ __DELTA__，gained __GAIN__ / lost __LOST__ / net __NET__，McNemar 精确双侧 p = __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v347b.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>配对 McNemar 精确检验；95% CI [__CILO__, __CIHI__]（Clopper-Pearson 映射到配对差，与 Wilson / Newcombe 口径不同）。Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v347_blind 口径 · ppt_v347b.png · 300 DPI · 按事前规则裁决，正负如实发布</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 主效应与两池一致性</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>B1 Δ __D1__（__B1OFF__→__B1ON__）、B2 Δ __D2__（__B2OFF__→__B2ON__）；不事后挑池。不一致对 __NDISC__ 对，三套独立实现逐位一致。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 五轮同口径元分析</Text>
        <Text style={{ fontSize: 11.8, color: '#4A5568', lineHeight: 1.24 }}>__META_LINE__</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ C1–C5 与纪律</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>事前判据 __NPASS__/5 → __TIER__。不回捞盲测、不追加 seed、不改判据或 Tier；CAL / DEV 绝不并入主效应，确认集零接触。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>__ACT_LINE__</Text>
        <Text style={{ fontSize: 11.3, color: '#1A2230', lineHeight: 1.20 }}>④ 承重假设裁决：__FALSIFY__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.46.6–§10.46.9 · 63 页 Pre · 63 页全量 lint</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 12.6, color: '#1A2230', lineHeight: 1.20 }}>答辩边界：审计全绿 / 归档 md5 一致 / 机制激活率高 / 机理归因令人满意都不等于效果提升；历史数字一字未改（45/60 = 75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%）；不覆盖第七组唯一确认集与 F.3 边界。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>63 / 63</Text>
  </Box>
</Slide>
"""


def sub_footer_61_to_63(t):
    """Convert 'NN / 61' footer Text nodes to 'NN / 63' (numerator kept)."""
    return re.sub(
        r"(>)(\d{1,2})( / )61(</Text>)",
        lambda m: m.group(1) + m.group(2) + m.group(3) + "63" + m.group(4),
        t)


def derive_final_page():
    """Update the CURRENT 61.slide IN PLACE for the 63-page deck.

    Only length-neutral page-count / version substitutions; NO long
    conclusion clause is appended (v3.45 overflow lesson).  The footer
    numerator STAYS 61 -> "61 / 63".  Idempotent: if already derived, skip.
    Substitutions are CONDITIONAL because the v3.46 61.slide carries some
    of these strings and not others; an absent anchor is simply skipped.
    """
    p61 = os.path.join(SLIDES, "61.slide")
    t = open(p61, encoding="utf-8").read()
    if "61 / 63" in t:
        print("61.slide already derived to 63-page deck; skip derivation")
        return
    t = sub_footer_61_to_63(t)          # 61 / 61 -> 61 / 63
    subs = [
        ("v3.22–v3.46", "v3.22–v3.47"),
        ("§10.45", "§10.46"),
        ("33–61", "33–63"),
        ("61 页 Pre", "63 页 Pre"),
    ]
    for old, new in subs:
        if old in t:
            t = t.replace(old, new)
    assert "61 / 63" in t, "61.slide footer must be 61 / 63"
    assert "63 / 63" not in t, "61.slide footer numerator must stay 61"
    open(p61, "w", encoding="utf-8").write(t)
    print("updated 61.slide in place", len(t), "chars (no clause appended)")


def fix_final_page():
    """PURE VALIDATION no-op -- NO writes, NO appended conclusion clause.

    v3.45's 59.slide overflowed child-containment by 25px after an appended
    long sentence.  Here we only ASSERT that 61.slide is normalized, and
    never modify the file.  The footer numerator stays 61 (61 / 63).
    """
    p61 = os.path.join(SLIDES, "61.slide")
    t = open(p61, encoding="utf-8").read()
    assert "61 / 63" in t, "61.slide footer is not 61 / 63"
    assert "63 / 63" not in t, "61.slide footer mislabeled as 63 / 63"
    print("61.slide normalized (footer 61 / 63); pure check, no write, "
          "no appended clause")


def gen_slides():
    spec = J("v347_cep_preregistration.json")
    pri = J("v347_cep_prior.json")
    diag = J("v347_bearing_diagnosis.json")
    nov = J("v347_cep_novelty_certificate.json")
    gate = J("v347_stage2_gate.json")
    probe = J("v347_probe_verdict.json")
    meta = J("v347_meta_final.json")
    V = J("v347_verdict.json")
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
    ATTR = V["mechanism_attribution"]

    derive_final_page()

    # ---- NARRATIVE RED LINE: verdict from TIER / C2 / p / CI, NEVER sign ----
    tier = CR["tier"]
    tier12 = tier.startswith("TIER-1") or tier.startswith("TIER-2")
    lo, hi = P["delta_ci_95"]
    ci_cross = lo <= 0 <= hi
    p_sig = P["mcnemar_exact_two_sided_p"] < P["alpha"]
    effect = bool(tier12 and g(CR["results"], "C2", default=False)
                  and p_sig and not ci_cross)
    assert ("NEGATIVE" in tier) == (not effect), \
        "tier and narrative classification disagree"
    # "正向裁决" is deliberately NOT emitted even for a Tier-1/2 result:
    # quote the Tier verbatim instead.
    sign = "负面裁决" if not effect else tier
    cistate = "跨 0（不显著）" if ci_cross else "未跨 0"

    a0 = pri["a0"]
    a0_str = "[" + ", ".join("%.4f" % float(x) for x in a0) + "]"
    a0_l1 = g(pri, "a0_l1_from_uniform", default=0.0)
    disp = g(g(pri, "dispersion_diagnostic", default={}),
             "dispersion_ratio", "per_episode_dispersion", default="—")
    nhyper = g(pri, "new_hyperparameters", default=0)
    train_n = g(g(pri, "train_seed_pool", default={}), "n",
                default=g(g(pri, "dispersion_diagnostic", default={}),
                          "n_train_episodes", default=0))
    nscript = g(diag, "n_scripts_scanned", default=0)
    nhead = g(diag, "n_mechanism_headings", default=0)
    ortho = g(nov, "orthogonal", default=False)
    gnp = g(gate, "n_pass", default=0)
    gnc = g(gate, "n_checks", default=0)
    probe_eff = g(probe, "effect_episodes_run", default=0)

    act_init = g(ACT, "initial_a_equals_frozen_a0", default="—")
    act_non = g(ACT, "n_on_episodes", default="—")
    act_pc = g(ACT, "policy_changed", default="—")
    act_l1 = g(ACT, "mean_l1_from_uniform", default="—")
    act_line = (f"机制激活：initial_a == a0 {act_init}/{act_non}，"
                f"policy_changed {act_pc}，mean_l1 {act_l1}；"
                f"PROBE 效果 episode {probe_eff}；激活 ≠ 效果提升"
                f"（机制确实在跑，不是恒等变换）。")

    # Falsification narrative CONDITIONAL on the TIER-derived verdict and
    # policy_changed -- NEVER on the sign of delta, never preset, no spin.
    attr_pc = g(ATTR, "policy_changed", default=False)
    if attr_pc and not effect:
        falsify = (f"裁决 {tier}、没有任何效果提升；a0 改变了候选家族分布"
                   "却未转化为成功率增益，承重假设「跨 episode 权重初始化是"
                   "瓶颈」被证伪，一条承重路径被排除；这不改变负面裁决。")
    elif effect:
        falsify = ("达到预注册的 Tier-1/2 判据；承重变量改动是否在决策层面生效以 "
                   "policy_changed 为准，仍按预注册判据如实发布，"
                   "不把机制激活 / 审计全绿 / 事后归因写成效果提升。")
    else:
        falsify = (f"裁决 {tier} 且决策层面未变；承重假设是否被证伪以 "
                   "mechanism_attribution 的事后解释为准，按预注册如实发布。")

    # Five-round same-protocol meta-analysis composite line (all dynamic).
    pooled = meta["pooled"]
    rounds = meta["rounds"]
    pd = float(g(pooled, "delta_pooled", "delta", default=0.0))
    pci = ci(pooled, "delta_ci_95", "ci", "ci95")
    pp = float(g(pooled, "p", "mcnemar_exact_two_sided_p",
                 "mcnemar_p", default=1.0))
    het = g(pooled, "heterogeneity", default=g(meta, "heterogeneity",
                                               default={}))
    Q = g(het, "cochran_Q", "Q", default="—")
    I2 = g(het, "I2", "I_squared", default="—")
    all_cross = bool(all(ci(r, "ci", "ci95", "delta_ci_95")[0] <= 0 <=
                         ci(r, "ci", "ci95", "delta_ci_95")[1]
                         for r in rounds))
    cross_word = "所有单轮 CI 均跨 0" if all_cross else "并非所有单轮 CI 跨 0"
    reg_before = g(meta, "registered_before_blind", default="—")
    meta_line = (f"五轮 N=80 同口径；合并 Δ {pd:+.6f}，95% CI "
                 f"[{pci[0]:+.6f}, {pci[1]:+.6f}]，p {pp:.8f}；"
                 f"{cross_word}；规则盲测前冻结（{reg_before}）；"
                 f"异质性 Q {Q} / I2 {I2}（描述性，不改任何 Tier）。")

    # ---- 379 PRE-BLIND falsifiable forecast: ONE dynamic line on page 62.
    # Read dispersion_ratio and the prediction conclusion from the frozen
    # certificate; use ≥ (U+2265), NEVER a bare '>'; NEVER spin the forecast
    # as a score gain ("提分").  A correct forecast is NOT an effect.
    pred = J("v347_train_prediction.json")
    pevd = g(pred, "evidence_used", default={})
    ppr = g(pred, "prediction", default={})
    pdisp = g(pevd, "dispersion_ratio", default="—")
    pdisp_s = ("%.4f" % pdisp if isinstance(pdisp, (int, float))
               else str(pdisp))
    pnogain = g(ppr, "predicted_no_robust_gain", default="—")
    ptier = g(ppr, "predicted_tier", default="—")
    pred_line = (
        f"预盲测前瞻预测（379，零 episode，盲测前冻结）：dispersion_ratio "
        f"{pdisp_s} ≥ 1，predicted_no_robust_gain {pnogain}、"
        f"predicted_tier {ptier}；该预测不是门 / 盲测照跑 / 对错如实发布 / "
        f"预测正确 ≠ 效果提升，只能说明承重假设是可证伪的。")

    pools = V["pools"]
    vals = dict(
        TIER=tier, SIGN=sign, CISTATE=cistate,
        NOFF=str(P["off_success"]), NON=str(P["on_success"]),
        NTOT=str(P["N"]), DELTA="%+.4f" % P["delta"],
        PVAL="%.6f" % P["mcnemar_exact_two_sided_p"],
        CILO="%+.4f" % lo, CIHI="%+.4f" % hi,
        GAIN=str(P["n_gained"]), LOST=str(P["n_lost"]),
        NET="%+d" % P["net"], NDISC=str(P["n_discordant"]),
        D1="%+.4f" % g(pools["B1"], "delta", default=0.0),
        D2="%+.4f" % g(pools["B2"], "delta", default=0.0),
        B1OFF=str(g(pools["B1"], "off_success", default=0)),
        B1ON=str(g(pools["B1"], "on_success", default=0)),
        B2OFF=str(g(pools["B2"], "off_success", default=0)),
        B2ON=str(g(pools["B2"], "on_success", default=0)),
        NHYPER=str(nhyper), A0STR=a0_str, A0L1="%.4f" % a0_l1,
        DISPR=("%.4f" % disp if isinstance(disp, (int, float)) else str(disp)),
        ACT_LINE=act_line, NSCRIPT=str(nscript), NHEAD=str(nhead),
        ORTHO=str(ortho), TRAINN=str(train_n), NPASSG=str(gnp),
        NCHK=str(gnc), NPASS=str(CR["n_pass"]), FALSIFY=falsify,
        META_LINE=meta_line, PRED_LINE=pred_line)
    for fname, dsl in (("62.slide", DSL_62), ("63.slide", DSL_63)):
        for k, v in vals.items():
            tok = "__%s__" % k
            if tok in dsl:
                dsl = dsl.replace(tok, str(v))
        assert "__" not in dsl, "unreplaced token in " + fname
        # DSL Text content must carry no bare '>' or '<' sign.
        for txt in re.findall(r"<Text[^>]*>(.*?)</Text>", dsl, re.S):
            assert ">" not in txt and "<" not in txt, \
                "bare > or < in Text node of " + fname
        open(os.path.join(SLIDES, fname), "w",
             encoding="utf-8").write(dsl)
        print("wrote", fname, len(dsl), "chars")
    print("v3.47 tier:", tier)


def update_footers():
    """Pages 1..60: convert 'NN / 61' footer Text nodes to 'NN / 63'.

    61.slide is handled by derive_final_page(); pages 62/63 are written by
    gen_slides().  ONLY the footer denominator changes -- no version/section
    text is back-filled on historical pages (不回填历史数字).
    """
    PAT = re.compile(r"(>)(\d{1,2})( / )61(</Text>)")
    DONE = re.compile(r"(>)(\d{1,2})( / )63(</Text>)")
    changed, already, no_footer = [], [], []
    for i in range(1, 61):
        p = os.path.join(SLIDES, "%02d.slide" % i)
        t = open(p, encoding="utf-8").read()
        if PAT.search(t):
            t2 = sub_footer_61_to_63(t)
            changed.append(i)
        elif DONE.search(t):
            t2, already = t, already + [i]
        else:
            t2, no_footer = t, no_footer + [i]
        if t2 != t:
            open(p, "w", encoding="utf-8").write(t2)
    print("footer /61->/63 on", len(changed), "slides | already",
          len(already), "| no footer", no_footer)


def probe_editor():
    try:
        r = subprocess.run(
            [sys.executable, EDSDK, "call", "open_file", "--json",
             json.dumps({"file_path": PPT, "file_type": "slide",
                         "open_with_existing": True, "wait": True})],
            cwd=os.path.dirname(EDSDK), capture_output=True, text=True,
            timeout=180)
        print("open_file", (r.stdout or "")[-180:])
    except Exception as e:
        print("edsdk open_file skipped:", e)
    p = subprocess.run(
        ["slidep", "upsert-dsl", PPT, "--dsl-file",
         os.path.join("slides", "01.slide"), "--page-index", "0"],
        cwd=PRE, capture_output=True, text=True, timeout=180,
        shell=(os.name == "nt"))
    out = (p.stdout or "") + (p.stderr or "")
    if "presentation is not open" in out or '"ok":false' in out:
        raise RuntimeError("editor not open / probe failed: " + out[-400:])
    print("PROBE OK")


def slide_count():
    with zipfile.ZipFile(PPT) as z:
        return len([n for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])


def build():
    n0 = slide_count()
    print("slides before", n0, flush=True)
    assert n0 in (61, 62, 63), "unexpected deck size %d" % n0
    for i in range(1, N + 1):
        f = "%02d.slide" % i
        cmd = ["slidep", "upsert-dsl", PPT, "--dsl-file",
               os.path.join("slides", f)]
        if i <= n0:
            cmd += ["--page-index", str(i - 1)]
        r = subprocess.run(cmd, cwd=PRE, capture_output=True, text=True,
                           timeout=180, shell=(os.name == "nt"))
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        ok = any('"ok":true' in x for x in tail) or r.returncode == 0
        print("upsert", f, "OK" if ok else "FAIL",
              (tail[-1] if tail else "")[:90], flush=True)
        if not ok:
            return 1
    print("slides after", slide_count(), flush=True)
    return 0


def lint():
    bad = []
    for i in range(1, N + 1):
        args = ["slidep", "lint", PPT, "--dsl-file",
                os.path.join("slides", "%02d.slide" % i),
                "--page-index", str(i - 1)]
        try:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=110,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=150,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        good = '"ok":true' in raw and '"diagnostics":[]' in raw
        if not good:
            bad.append((i, raw.strip().splitlines()[-1][:110]
                        if raw.strip() else "empty"))
        if i % 10 == 0 or not good:
            print("lint", "%02d" % i, "OK" if good else "BAD", flush=True)
    print("LINT_BAD", len(bad), "/", N, bad, flush=True)
    return 0 if not bad else 1


def deck_check():
    with zipfile.ZipFile(PPT) as z:
        names = z.namelist()
        slides = [n for n in names
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        assert len(slides) == N, "deck has %d slides" % len(slides)
        svg = [t for n in names
               if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(r'Target="([^"]+)"',
                                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        assert not svg, "SVG placeholders %s" % svg[:3]
        foot = []
        for n in slides:
            for x in re.findall(r"<a:t>(.*?)</a:t>",
                                z.read(n).decode("utf-8", "ignore"), re.S):
                x = x.strip()
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                    foot.append(int(x.split("/")[-1].strip()))
        assert len(foot) >= 59 and all(d == N for d in foot if d >= 30), foot
        for pg in (62, 63):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            tgt = [t for t in re.findall(
                r'Target="([^"]+)"',
                z.read(rel).decode("utf-8", "ignore")) if "media/" in t]
            assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
            raw = z.read("ppt/slides/" + tgt[0])
            assert raw[:8] == b"\x89PNG\r\n\x1a\n"
            im = Image.open(io.BytesIO(raw))
            dpi = float(im.info.get("dpi", (0, 0))[0])
            print("slide%d" % pg, tgt[0], im.size, dpi)
            assert im.size[0] >= 3000 and im.size[1] >= 1500
            assert abs(dpi - 300.0) < 0.5
        print("DECK OK slides=%d svg=0 footers=%d" % (len(slides), len(foot)))
    return 0


def main():
    only = "--only" in sys.argv
    steps = [("gen_slides", gen_slides),
             ("fix_final_page", fix_final_page),
             ("update_footers", update_footers),
             ("probe_editor", probe_editor),
             ("build", build),
             ("lint", lint),
             ("deck_check", deck_check)]
    for name, fn in steps:
        if only and name not in sys.argv:
            continue
        print("=== %s ===" % name, flush=True)
        rc = fn()
        if rc:
            return rc
    print("BUILD DECK V347 OK (63 pages, training-side cross-episode prior)")
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
