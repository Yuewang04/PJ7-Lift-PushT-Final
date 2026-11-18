#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""373 - v3.46 NARRATIVE-CORRECTION DISCLOSURE.  ZERO episodes.

WHAT HAPPENED
  The first versions of 367_v346_figure.py, 368_v346_finalize.py and
  build_deck_v346.py derived the verdict language ("正向 / 净收益 / 有效 /
  提升") from the SIGN OF DELTA instead of the pre-registered Tier.  The
  frozen once-only blind verdict is:

      OFF 55/80 -> ON 57/80, delta = +0.0250
      McNemar exact two-sided p = 0.86005007
      95% CI [-0.122051, +0.167248] (crosses 0)
      C1-C5 = {C1 True, C2 False, C3 False, C4 False, C5 True}
      -> TIER-3 NEGATIVE (2/5)

  A positive delta with p >> alpha, a CI crossing 0 and 2/5 criteria is a
  NEGATIVE verdict.  Writing "正向 / 有效 / 净收益 / 效果提升" from
  delta > 0 would be spin, so the defect was treated as a red line.

WHEN IT WAS FOUND
  While visually reviewing the four 300 DPI figures (ViewImage), BEFORE
  any documentation was written, BEFORE archive keys were patched, and
  BEFORE 371 / 372 / archive #1.  The finish chain was stopped in stage 4
  (deck).  At discovery on the remote:
      report 10.45 absent, status 23 absent, V346_KEYS absent,
      EXPECTED_SLIDES still 59, v346_audit.json / v346_final_gate.json
      absent.  No 368 / 369 / 371 / 372 had ever executed.

WHAT WAS CORRECTED
  Verdict language is now derived from TIER / C2 / p / CI-crossing-zero,
  NEVER from delta > 0.  The 4 figures, the report/status/README text and
  the 61-page deck now say "负面裁决 / TIER-3 NEGATIVE (2/5) / 无效果提升"
  and explicitly state "Δ 为正 ≠ 显著 ≠ Tier-1/2 ≠ 效果提升".
  Also normalized the 59th slide footer from "61 / 61" to "59 / 61"
  (page number / total).

WHAT WAS NOT CHANGED (hard-asserted below)
  v346_verdict.json bytes, v346_tbf_preregistration.json bytes,
  C1-C5, Tier rule, statistics, seed pools, OFF/ON paired rows,
  historical numbers, confirmation set.  The first (defective) 367 run
  generated images that are overwritten by the corrected 367 run BEFORE
  prep / deck / archive, so "archived code == executed code" still holds.
  This script only READS certificates and WRITES this disclosure.

ORDER IN THE FINISH CHAIN
  373 -> 368 -> 369 -> 371 -> 118 -> archive #1 -> 372 -> archive #2.
  373 is deliberately in the non-idempotent `head`, i.e. it runs ONLY on a
  fresh chain before documentation is written; a --skip-written resume
  reuses the already-written certificate.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v346_narrative_correction.json")

# Measured on the remote BEFORE any correction; local staged copies match.
FROZEN_VERDICT_SHA256 = (
    "2b6b10454ee6466bd686bbe3f4b3a3fb9fc70081ac656b190e26bd6523a597dc")
FROZEN_PREREG_SHA256 = (
    "276bd062386fc9f08867459758994f21733fafbba9449d4ba6d597047267069b")

FORBIDDEN = (
    'NEG = P["delta"] <= 0',
    'TREND = "负向" if NEG else "正向"',
    'sign = "提升" if P["delta"] > 0',
    '"净收益" if P["delta"] > 0',
    "净收益只说明",
    "在全新 seed 上有净收益",
    "结果为正向",
    "结果为正向；承重变量",
    "不是又一个 TIER-3 负面结果",
)
CORRECTED = (
    "scripts/367_v346_figure.py",
    "scripts/368_v346_finalize.py",
    "scripts/build_deck_v346.py",
)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def main():
    # ---- 1. the frozen verdict / preregistration are byte-identical ----
    vp = os.path.join(PDIR, "v346_verdict.json")
    pp = os.path.join(PDIR, "v346_tbf_preregistration.json")
    assert sha(vp) == FROZEN_VERDICT_SHA256, "verdict bytes changed"
    assert sha(pp) == FROZEN_PREREG_SHA256, "preregistration bytes changed"

    V = J("v346_verdict.json")
    S = J("v346_tbf_preregistration.json")
    P, CR = V["primary"], V["criteria"]
    assert V["preregistration_file_sha256"] == FROZEN_PREREG_SHA256
    assert S["content_self_sha256"] == (
        "7ac85983a43dbfd74d7b41097a51a2ce8e0c4e6190137b44c397b40ff1f621a4")
    assert V["episodes_run_by_this_script"] == 0
    assert P["N"] == 80 and P["off_success"] == 55 and P["on_success"] == 57
    assert P["delta"] == 0.025
    assert P["mcnemar_exact_two_sided_p"] == 0.86005007
    assert P["delta_ci_95"] == [-0.122051, 0.167248]
    assert CR["tier"] == "TIER-3 NEGATIVE (2/5)" and CR["n_pass"] == 2
    assert CR["results"] == {"C1": True, "C2": False, "C3": False,
                             "C4": False, "C5": True}
    assert S["registered_before_any_effect_episode"] is True
    assert S["seeds"]["overlap"] == []
    assert S["tier_rule"] == (
        "5/5 -> TIER-1; 4/5 with C2 -> TIER-2; otherwise TIER-3 NEGATIVE")
    assert CR["detail"]["C2"] == "McNemar exact two-sided p < 0.05"

    # ---- 2. the corrected scripts really carry the TIER-derived rule ----
    script_state = {}
    for rel in CORRECTED:
        t = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        hits = [x for x in FORBIDDEN if x in t]
        assert not hits, "%s still contains forbidden narrative %s" % (rel, hits)
        marker = ("tier12" if rel.endswith("build_deck_v346.py")
                  else "TIER12")
        assert marker in t, "%s missing TIER-derived classification" % rel
        assert "负面裁决" in t and "≠ 显著性" in t, \
            "%s missing honest verdict wording" % rel
        script_state[rel] = dict(
            sha256=hashlib.sha256(t.encode("utf-8")).hexdigest(),
            forbidden_hits=[], tier_derived_classification=True)

    # ---- 3. state of the delivery chain at correction time ----
    rep = open(os.path.join(ROOT, "05_report",
                            "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(ROOT, "05_report", "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(ROOT, "05_report", "README_v3.md"),
               encoding="utf-8").read()
    arc = open(os.path.join(ROOT, "make_v321_archive.py"),
               encoding="utf-8").read()
    aud = open(os.path.join(SDIR, "118_final_audit.py"),
               encoding="utf-8").read()
    state = dict(
        docs_written=(("## 10.45 v3.46" in rep), ("## 23. v3.46" in sta),
                      ("- v3.46 新增" in rdm)),
        archive_keys_patched="V346_KEYS" in arc,
        expected_slides_59="EXPECTED_SLIDES = 59" in aud,
        v346_audit_exists=os.path.isfile(
            os.path.join(PDIR, "v346_audit.json")),
        v346_final_gate_exists=os.path.isfile(
            os.path.join(PDIR, "v346_final_gate.json")),
        finish_chain_killed_at_stage=4,
    )
    assert state["docs_written"] == (False, False, False), \
        "373 must run BEFORE 368 writes documentation"
    assert state["archive_keys_patched"] is False
    assert state["expected_slides_59"] is True
    assert state["v346_audit_exists"] is False
    assert state["v346_final_gate_exists"] is False

    out = dict(
        version="v3.46",
        kind="NARRATIVE_CORRECTION_DISCLOSURE",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run=0,
        script="scripts/373_v346_narrative_correction.py",
        discovered="manual ViewImage review of the four 300 DPI figures, "
                   "before any documentation / archive / audit was written",
        defect=("verdict language ('正向 / 净收益 / 有效 / 提升') was derived "
                "from the sign of delta instead of the pre-registered Tier; "
                "delta = +0.0250 with p = 0.86005007 and a CI crossing 0 "
                "is a NEGATIVE verdict"),
        corrected_rule=("verdict language derived from TIER / C2 / p / "
                        "CI-crossing-zero, NEVER from delta sign; explicit "
                        "'Δ 为正 ≠ 显著 ≠ Tier-1/2 ≠ 效果提升'"),
        additional_layout_fix="59.slide footer 61 / 61 -> 59 / 61",
        published_result=dict(
            tier=CR["tier"], n_pass=CR["n_pass"],
            off=P["off_success"], on=P["on_success"], N=P["N"],
            delta=P["delta"],
            mcnemar_exact_two_sided_p=P["mcnemar_exact_two_sided_p"],
            ci95=P["delta_ci_95"], criteria=CR["results"]),
        published_tier=CR["tier"],
        published_delta=P["delta"],
        frozen_verdict_sha256=FROZEN_VERDICT_SHA256,
        frozen_preregistration_sha256=FROZEN_PREREG_SHA256,
        preregistration_content_self_sha256=S["content_self_sha256"],
        forbidden_phrases=list(FORBIDDEN),
        corrected_scripts=script_state,
        chain_state_at_correction=state,
        unchanged=dict(
            verdict_bytes=True,
            preregistration_bytes=True,
            criteria_C1_C5=True,
            tier_rule=True,
            statistics="paired McNemar exact two-sided + Clopper-Pearson",
            seed_pools=True,
            blind_paired_rows=True,
            historical_numbers=True,
            confirmation_set_untouched=True,
            no_seed_appended=True,
            no_blind_test_reused=True),
        images="the first (defective) 367 run produced figures that are "
               "OVERWRITTEN by the corrected 367 run BEFORE prep / deck / "
               "archive, so archived code == executed code",
        honest_boundary=("This certificate discloses a DOCUMENTATION defect. "
                         "It changes no result, no criterion, no Tier, no "
                         "statistic and no seed. TIER-3 NEGATIVE (2/5) "
                         "stands; there is NO effect improvement. A green "
                         "audit / matching md5 / high mechanism activation "
                         "are NOT an effect improvement."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V346 NARRATIVE CORRECTION OK | tier", CR["tier"],
          "| delta", P["delta"], "| verdict sha", FROZEN_VERDICT_SHA256[:16])
    print("episodes_run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
