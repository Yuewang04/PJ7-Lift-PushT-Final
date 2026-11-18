#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""418 - 414 finalize rev0 incident disclosure.  ZERO episodes.

414 writes the REPORT first, then builds the STATUS block.  rev0 aborted with
`TypeError: not enough arguments for format string` because two literal
percent signs inside the %-formatted status string (`75%`, `90%`) were parsed
as conversion specifiers.  So rev0 DID write report §10.47 but did NOT write
status §25 / README / CONTRIBUTION / SUBMISSION_CHECKLIST.

This certificate is written BEFORE the corrected 414 resume.  It verifies
that the already-written report is COMPLETE and carries the v3.48 narrative
red lines (significant HARM, prediction error, honest boundary), and hard-
asserts that no scientific anchor changed.  No result is re-scored.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v348_finalize_incident.json")
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    assert not os.path.isfile(OUT), "incident certificate already written"
    rep = open(REP, encoding="utf-8").read()
    sta = open(STA, encoding="utf-8").read()
    rdm = open(RDM, encoding="utf-8").read()
    # rev0 state: report written, status/readme NOT written.
    assert "## 10.47 v3.48" in rep, "report §10.47 missing"
    assert "## 25. v3.48" not in sta, "status unexpectedly written"
    assert "- v3.48 新增" not in rdm, "README unexpectedly written"
    # The report must be COMPLETE and must carry the v3.48 red lines.
    for s in ("### 10.47.1", "### 10.47.12", "2603.01953",
              "显著变差", "预测错了", "p<0.05 且 Δ<0",
              "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升",
              "88/90", "3 次 abort", "17/20 vs 7/20", "p=0.012939"):
        assert s in rep, ("report §10.47 incomplete:", s)

    V = json.load(open(os.path.join(PDIR, "v348_verdict.json"),
                       encoding="utf-8"))
    SPEC = json.load(open(os.path.join(PDIR,
                          "v348_clc_preregistration.json"), encoding="utf-8"))
    assert V["criteria"]["tier"] == "TIER-3 NEGATIVE (2/5)"
    assert V["primary"]["delta"] == -0.15
    assert V["criteria"]["results"]["C2"] is True
    assert V["prediction_check"]["prediction_hit"] is False

    doc = dict(
        certificate="v3.48 414 finalize rev0 incident disclosure",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0, episodes_run_by_this_script=0,
        rev0=dict(
            error="TypeError: not enough arguments for format string",
            location="414_v348_finalize.py status §25 %-format block",
            root_cause=(
                "Two literal percent signs in the %-formatted status string "
                "(`45/60 = 75%` and teacher `90%`) were parsed as conversion "
                "specifiers, so the format string consumed more arguments "
                "than the tuple provided.  Pure string-formatting bug."),
            report_section_written=True,
            status_section_written=False,
            readme_entry_written=False,
            contribution_notes_written=False,
            result_numbers_affected=False,
            criteria_tier_statistic_seed_honesty_unchanged=True,
            blind_episodes_at_rev0=0),
        fix=dict(
            literal_percent_escaped=True,
            status_and_readme_bare_percent="75%% / 90%%",
            resume_mode=(
                "414 now detects an already-written complete §10.47, "
                "verifies its red lines, and skips rewriting the report; "
                "it only appends status §25 / README / notes."),
            report_rewritten=False,
            frozen_certificates_edited=False,
            stricter_not_relaxed=True),
        scientific_anchors=dict(
            verdict_sha256=sha(os.path.join(PDIR, "v348_verdict.json")),
            preregistration_sha256=sha(os.path.join(
                PDIR, "v348_clc_preregistration.json")),
            preregistration_content_sha=SPEC["content_self_sha256"],
            tier=V["criteria"]["tier"],
            delta=V["primary"]["delta"],
            c2=V["criteria"]["results"]["C2"],
            prediction_hit=V["prediction_check"]["prediction_hit"]),
        honest_boundary=(
            "A formatting bug fix is NOT an effect improvement.  "
            "p<0.05 with a negative Delta is a statistically significant "
            "HARM, not a gain.  Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("=== V348 FINALIZE INCIDENT DISCLOSURE ===")
    print("rev0 TypeError on bare '%' in status block")
    print("report §10.47 written & verified complete | status/README NOT written")
    print("fix: escape literal '%' + idempotent resume (no report rewrite)")
    print("tier", doc["scientific_anchors"]["tier"],
          "| delta", doc["scientific_anchors"]["delta"],
          "| C2", doc["scientific_anchors"]["c2"],
          "| prediction_hit", doc["scientific_anchors"]["prediction_hit"])
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
