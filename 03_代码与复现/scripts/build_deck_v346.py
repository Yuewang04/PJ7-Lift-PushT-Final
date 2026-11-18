#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 61-page deck for v3.46 TBF (bearing-paradigm change).

  59.slide  FINAL VERDICT (kept at 59) -- updated IN PLACE with the
            59->61 page-count / version-range substitutions.  It is the
            template from which the 61-page deck is derived.
  60.slide  v3.46 TBF mechanism (NEW) -- bearing variable + dual-hypothesis
            rollout + Beta(1,1) cross-frame belief; 300 DPI ppt_v346a.png
  61.slide  v3.46 ONE-AND-ONLY blind verdict + honesty boundary (NEW);
            300 DPI ppt_v346b.png

  59 / 59 -> 61 / 61, v3.22-v3.45 -> v3.22-v3.46,
  report 10.18-10.44 -> 10.18-10.45, appendix G 33-59 -> 33-61,
  59 页 Pre -> 61 页 Pre.  All footers -> /61; the two 300-DPI image pages
  are (60, 61).  N = 61.

NO long conclusion clause is appended to the derived final page: v3.45's
59.slide once overflowed child-containment by 25px after an appended long
sentence; the current 59.slide is ALREADY fixed (gap 1, compressed wording)
and the in-place substitutions are length-neutral, so we deliberately keep
it concise ("宁可精简").

DSL Text nodes contain NO bare '>' (use '≥' U+2265) and no bare '<'.
Every RESULT number in the two new pages is read DYNAMICALLY from the frozen
v3.46 certificates staged into results/ (above all v346_verdict.json);
"提分" is never written.

NARRATIVE RED LINE (correction disclosed in
results/v346_narrative_correction.json): the verdict language is derived
from the PRE-REGISTERED TIER / C2 / p / CI-crossing-zero, NEVER from the
sign of delta.  Δ = +0.0250 with p = 0.86005007 and a CI crossing 0 is a
TIER-3 NEGATIVE verdict; "净收益 / 正向 / 有效" must NEVER be inferred from
delta > 0.  Page 60 carries the 20-mechanism bearing structure /
ORTHOGONAL diagnosis / PROBE proof that belief really learned across frames.
Page 61 carries the verdict plus the honesty boundary (a green audit /
matching archive md5 / high activation / satisfying attribution are all
NOT an effect improvement).  The published verdict stays TIER-3 NEGATIVE.

Page 59's footer is 59 / 61 (page number / total), NOT 61 / 61: the final
verdict page is still the 59th slide, with two appended pages after it.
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
N = 61


def J(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


# NOTE: Text nodes below use '≥' (U+2265) for ">=", never a bare '>'.
DSL_60 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 23, fontWeight: 'bold', color: '#FFFFFF' }}>v3.46 TBF · 换承重变量：双物理 π 假设上的跨帧 belief</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>BEARING-PARADIGM · PREREGISTERED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#E8F3EC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 13.0, color: '#1A2230', fontWeight: 'bold', lineHeight: 1.22 }}>裁决 __TIER__（无效果提升）：Δ __DELTA__ 仅为数值方向，p __PVAL__、CI 跨 0，Δ 符号 ≠ 显著性。改的是承重变量本身（非第 21 个补丁），额外信息是排除一条承重路径。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v346a.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>旧：单帧硬判决 → 单一点状态 st → 全部候选在 st 上 exact rollout。新：每个候选在 st 与 alt_state(...) 上分别 exact rollout，b*v_main+(1-b)*v_alt；belief 只用 pred-real coverage gain 投票。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v346_tbf.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 承重变量与冻结量</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.24 }}>状态估计本身：点估计 → Beta(1,1) 跨帧后验。W/phi_of/EXEC=16/L=32/KNN=6/M_DIVERSE=6/COV_TH=0.90/HOLD_STEPS=5/MAX_STEPS=300 全冻结；零新超参 __NHYPER__。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 双假设 rollout + belief</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>两物理 π 假设各一次冻结 W.phi exact rollout，后验加权打分；仅用已可观测覆盖增益差投票，平票丢弃，零阈值/零温度/零新权重，不读特权状态。</Text>
        <Text style={{ fontSize: 11.2, color: '#2E7D5B', lineHeight: 1.20 }}>__PROBE_LINE__</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 正交性与派生</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>前 20 类机制（v3.22–v3.45）全保留「单帧点估计 st」承重结构；诊断扫 __NSCRIPT__ 脚本 / __NHEAD__ 机制标题，ORTHOGONAL __ORTHO__；__NPRIOR__ 类先验全 NOT_TBF。__NSUB__ 处断言式替换派生 370，OFF 逐位等价 110。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>④ 固定流程与 C5</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>CAL 排除 → DEV 描述性 → Stage-2 纯完整性门（__NPASSG__/__NCHK__）→ 唯一盲测必跑。C5：belief 偏离 0.5 先验的规划步比例 ≥ 0.05 且 belief_updates ≥ 1（事前冻结）。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.45 · 61 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 12.8, color: '#1A2230', lineHeight: 1.22 }}>裁决本身仍是 __TIER__、没有效果提升；额外信息是排除「单帧点估计朝向歧义是瓶颈」这条承重路径，而非多一个无效补丁。边界：审计全绿 / 归档 md5 一致 / 机制激活率高都不等于效果提升。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>60 / 61</Text>
  </Box>
</Slide>
"""

DSL_61 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.46 TBF · 唯一一次预注册盲测裁决</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ONE BLIND TEST · __SIGN__</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：OFF __NOFF__/__NTOT__ → ON __NON__/__NTOT__，Δ __DELTA__，gained __GAIN__ / lost __LOST__ / net __NET__，McNemar 精确双侧 p = __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v346b.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>配对 McNemar 精确检验；95% CI [__CILO__, __CIHI__] 跨 0（Clopper-Pearson 映射到配对差，与 Wilson/Newcombe 口径不同）。Δ 符号 ≠ 显著性 ≠ Tier，裁决按事前 C1–C5。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v346_blind.png · 300 DPI · 按事前规则裁决，正负如实发布</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 主效应与两池一致性</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>B1 Δ __D1__（__B1OFF__→__B1ON__）、B2 Δ __D2__（__B2OFF__→__B2ON__）；不事后挑池。不一致对 __NDISC__ 对，独立重算 p/CI/Tier 一致。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 机制确实在跑（激活≠有效）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>dual __PWD__/__PLANS__ = __DUALR__；belief 偏离 __BNP__/__PLANS__ = __DEPR__；belief_updates __UPD__。每行按 episode 独立计数，裁决对行求和一次；不是恒等变换，但激活率高不等于有效。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ C1–C5 与纪律</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>事前判据 __NPASS__/5 → __TIER__。不回捞盲测、不追加 seed、不改判据或 Tier；CAL/DEV 绝不并入主效应，确认集零接触。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>机制归因：mean_final_belief __MB__、policy_changed __PC__；归因是事后解释，不改 Tier。</Text>
        <Text style={{ fontSize: 11.3, color: '#1A2230', lineHeight: 1.20 }}>④ 承重假设裁决：__FALSIFY__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.45.6–§10.45.9 · 61 页 Pre · 61 页全量 lint</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 12.6, color: '#1A2230', lineHeight: 1.20 }}>答辩边界：审计全绿 / 归档 md5 一致 / 机制激活率高 / 机理归因令人满意都不等于效果提升；历史数字一字未改（45/60 = 75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%）；不覆盖第七组唯一确认集与 F.3 边界。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>61 / 61</Text>
  </Box>
</Slide>
"""


def derive_final_page():
    """Update the CURRENT 59.slide (FINAL VERDICT) IN PLACE for the 61-page
    deck.  Only the five length-neutral page-count / version substitutions;
    NO long conclusion clause is appended (v3.45 overflow lesson, "宁可精简").
    Idempotent: if already derived, skip.
    """
    p59 = os.path.join(SLIDES, "59.slide")
    final = open(p59, encoding="utf-8").read()
    if "v3.22–v3.46" in final:
        print("59.slide already derived to 61-page deck; skip derivation")
        return
    assert "最终结论" in final, "59.slide is no longer the final page"
    subs = [
        ("59 / 59", "59 / 61"),   # page NUMBER stays 59; only total changes
        ("v3.22–v3.45", "v3.22–v3.46"),
        ("报告 §10.18–§10.44", "报告 §10.18–§10.45"),
        ("附录 G 第 33–59 项", "附录 G 第 33–61 项"),
        ("59 页 Pre", "61 页 Pre"),
    ]
    for old, new in subs:
        assert old in final, "final-page anchor missing: " + old[:40]
        final = final.replace(old, new)
    assert "59 / 61" in final and "v3.22–v3.46" in final
    open(p59, "w", encoding="utf-8").write(final)
    print("updated 59.slide in place", len(final), "chars (no clause appended)")


def fix_final_page():
    """Normalize the final page footer to 59 / 61.

    The 59th slide keeps 59 in the numerator; only the TOTAL changes from
    59 to 61.  The first (killed) build wrote "61 / 61" here, which would
    mislabel the page number.  This repair is idempotent and touches ONLY
    the footer string -- no layout change, no appended conclusion clause
    (v3.45's 59.slide overflowed by 25px after an appended long sentence).
    """
    p59 = os.path.join(SLIDES, "59.slide")
    t = open(p59, encoding="utf-8").read()
    assert "最终结论" in t, "59.slide is not the final page"
    assert "width: 544, gap: 1, justifyContent: 'center'" in t, \
        "final page gap:1 normalisation is missing"
    assert "v3.22–v3.46" in t, "final page version substitution missing"
    if "61 / 61" in t:
        t = t.replace("61 / 61", "59 / 61")
        open(p59, "w", encoding="utf-8").write(t)
        print("repaired 59.slide footer 61 / 61 -> 59 / 61")
    assert "59 / 61" in t and "61 / 61" not in t, \
        "final page footer is not 59 / 61"
    print("59.slide normalized (gap 1, footer 59 / 61); no layout change")


def gen_slides():
    spec = J("v346_tbf_preregistration.json")
    nov = J("v346_tbf_novelty_certificate.json")
    diag = J("v346_bearing_diagnosis.json")
    der = J("v346_runner_derivation.json")
    gate = J("v346_stage2_gate.json")
    probe = J("v346_probe_verdict.json")
    V = J("v346_verdict.json")
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
    ATTR = V["mechanism_attribution"]

    derive_final_page()

    # ---- NARRATIVE RED LINE: verdict from TIER, NEVER from delta sign ----
    # delta = +0.0250 with p = 0.86005007, CI crossing 0 and 2/5 criteria
    # is TIER-3 NEGATIVE.  "净收益 / 正向 / 有效" must NEVER be inferred
    # from delta > 0.
    tier12 = (CR["tier"].startswith("TIER-1")
              or CR["tier"].startswith("TIER-2"))
    ci_cross = P["delta_ci_95"][0] <= 0 <= P["delta_ci_95"][1]
    p_sig = P["mcnemar_exact_two_sided_p"] < P["alpha"]
    effect = bool(tier12 and CR["results"]["C2"] and p_sig and not ci_cross)
    assert ("NEGATIVE" in CR["tier"]) == (not effect), \
        "tier and narrative classification disagree"
    sign = "正向裁决" if effect else "负面裁决"

    # PROBE: belief REALLY learned across frames (not "mechanism never ran").
    # All values are read dynamically from v346_probe_verdict.json.
    pa = probe["on_activation"]
    probe_line = (
        "PROBE 实证：belief 真的跨帧学到 —— dual_rate %.4f、"
        "belief_updates %d、votes_main/votes_alt %d/%d、"
        "belief_departure_rate %.4f；不是「机制没跑起来」。"
        % (pa["dual_rate"], pa["belief_updates"], pa["votes_main"],
           pa["votes_alt"], pa["belief_departure_rate"]))
    # Falsification narrative: CONDITIONAL on the pre-registered verdict
    # (effect flag derived from TIER) and policy_changed -- NEVER on the
    # sign of delta, never preset, never spun, never "提分".
    if ATTR["policy_changed"] and not effect:
        falsify = ("裁决 " + CR["tier"] + "、无效果提升；Δ 数值为正只是方向。"
                   "belief 改变了决策，但决策改变没有转化为成功率，因此"
                   "单帧点估计朝向歧义不是该任务的瓶颈——一条承重路径被排除，"
                   "这不改变负面裁决。")
    elif effect:
        falsify = ("达到预注册正向判据；承重变量改动是否在决策层面生效以 "
                   "policy_changed 为准，仍按预注册判据如实发布，"
                   "不把机制激活 / 审计全绿 / 事后归因写成效果提升。")
    else:
        falsify = ("裁决 " + CR["tier"] + " 且决策层面未变；承重假设是否被证伪以 "
                   "mechanism_attribution 的事后解释为准，按预注册如实发布。")
    common = dict(
        NOFF=str(P["off_success"]), NON=str(P["on_success"]),
        NTOT=str(P["N"]),
        NSEED=str(spec["seeds"]["n_effect_seeds"]),
        DELTA="%+.4f" % P["delta"],
        PVAL="%.6f" % P["mcnemar_exact_two_sided_p"], TIER=CR["tier"])
    v60 = dict(common,
               NSCRIPT=str(diag["scan"]["n_scripts_scanned"]),
               NHEAD=str(diag["scan"]["n_mechanism_headings"]),
               NPRIOR=str(len(nov["prior_work_adjudication"])),
               NSUB=str(der["n_substitutions"]),
               NHYPER=str(spec["mechanism"]["new_hyperparameters"]),
               NPASSG=str(gate["n_pass"]),
               NCHK=str(gate["n_checks"]),
               ORTHO=str(nov["orthogonal"]),
               PROBE_LINE=probe_line)
    v61 = dict(common,
               GAIN=str(P["n_gained"]), LOST=str(P["n_lost"]),
               NET="%+d" % P["net"],
               NDISC=str(P["n_discordant"]),
               CILO="%+.4f" % P["delta_ci_95"][0],
               CIHI="%+.4f" % P["delta_ci_95"][1],
               D1="%+.4f" % V["pools"]["B1"]["delta"],
               D2="%+.4f" % V["pools"]["B2"]["delta"],
               B1OFF=str(V["pools"]["B1"]["off"]),
               B1ON=str(V["pools"]["B1"]["on"]),
               B2OFF=str(V["pools"]["B2"]["off"]),
               B2ON=str(V["pools"]["B2"]["on"]),
               PWD=str(ACT["plans_with_dual"]), PLANS=str(ACT["plans"]),
               DUALR="%.4f" % ACT["dual_rate"],
               BNP=str(ACT["belief_nonprior_plans"]),
               DEPR="%.4f" % ACT["belief_departure_rate"],
               UPD=str(ACT["belief_updates"]),
               NPASS=str(CR["n_pass"]),
               MB="%.4f" % ATTR["mean_final_belief"],
               PC=str(ATTR["policy_changed"]),
               FALSIFY=falsify,
               SIGN=sign)
    for fname, dsl, vals in (("60.slide", DSL_60, v60),
                             ("61.slide", DSL_61, v61)):
        for k, v in vals.items():
            tok = "__%s__" % k
            if tok in dsl:
                dsl = dsl.replace(tok, v)
        assert "__" not in dsl, "unreplaced token in " + fname
        open(os.path.join(SLIDES, fname), "w",
             encoding="utf-8").write(dsl)
        print("wrote", fname, len(dsl), "chars")
    print("v3.46 tier:", CR["tier"])


def update_footers():
    PAT = re.compile(r"(>)(\d{1,2})( / )59(</Text>)")
    DONE = re.compile(r"(>)(\d{1,2})( / )61(</Text>)")
    changed, already, no_footer, page_text = [], [], [], []
    for i in range(1, 60):            # pages 1..59; 60/61 are written by gen_slides
        p = os.path.join(SLIDES, "%02d.slide" % i)
        t = open(p, encoding="utf-8").read()
        if PAT.search(t):
            t2 = PAT.sub(lambda m: m.group(1) + m.group(2) +
                         m.group(3) + "61" + m.group(4), t)
            changed.append(i)
        elif DONE.search(t):
            t2, _ = t, already.append(i)
        else:
            t2, _ = t, no_footer.append(i)
        if "59 页 Pre" in t2:
            t2 = t2.replace("59 页 Pre", "61 页 Pre")
            page_text.append(i)
        if t2 != t:
            open(p, "w", encoding="utf-8").write(t2)
    print("footer /59->/61 on", len(changed), "slides | already",
          len(already), "| no footer", no_footer,
          "| page-count text", page_text)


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
    assert n0 in (59, 60, 61), "unexpected deck size %d" % n0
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
        for pg in (60, 61):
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
    print("BUILD DECK V346 OK (61 pages, bearing-paradigm change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
