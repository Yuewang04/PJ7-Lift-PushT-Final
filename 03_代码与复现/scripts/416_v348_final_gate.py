#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""416 - v3.48 FINAL GATE.  ZERO episodes.  Runs AFTER archive #1.

Checks the independent audit, verdict, meta, project audit, archive manifest
and tgz, 63-page deck, 4 figures, documents, published result and the honest
boundary.  Its own certificate is NOT a hard archive key (circular dependency).

IMPLEMENTATION NOTE (fixed BEFORE the gate ever ran, ZERO episodes): rev0
pointed TGZ at ``results/pj7_v321_final.tgz`` and the manifest at
``results/final_archive_manifest.json`` / ``final_archive_manifest.json``,
none of which exist.  make_v321_archive.py writes ``MPATH =
06_pusht/v321_archive_manifest.json`` and ``out = ./pj7_v321_final.tgz``.
The paths are corrected below, and nine extra checks additionally require
the 419-422 scripts and the four new certificates to be present in BOTH the
working tree AND the archive manifest (archive code == executed code).  No
criterion, Tier, statistic or honesty boundary was touched.
"""
import os
import re
import json
import glob
import hashlib
import zipfile
import datetime
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v348_final_gate.json")
DECK = os.path.join(REPDIR, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(ROOT, "pj7_v321_final.tgz")
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def main():
    assert not os.path.isfile(OUT), "final gate already written"
    checks = []

    def ck(name, ok):
        checks.append(dict(check=name, passed=bool(ok)))

    # Required explicit archive keys (no final_gate.json here).
    explicit = [
        "scripts/400_v348_literature_certificate.py",
        "scripts/401_v348_bearing_diagnosis.py",
        "scripts/402_v348_spec.py",
        "scripts/403_v348_make_runner.py",
        "scripts/404_pusht_clc.py",
        "scripts/408_v348_prediction.py",
        "scripts/411_v348_verdict.py",
        "scripts/412_v348_gate_correction.py",
        "scripts/413_v348_figure.py",
        "scripts/414_v348_finalize.py",
        "scripts/415_v348_audit.py",
        "scripts/417_v348_archive.py",
        "scripts/418_v348_finalize_correction.py",
        "06_pusht/v348_finalize_incident.json",
        "06_pusht/v348_literature_certificate.json",
        "06_pusht/v348_prediction.json",
        "06_pusht/v348_verdict.json",
        "06_pusht/v348_meta_final.json",
        "06_pusht/v348_audit.json",
        "06_pusht/v348_stage2_gate_rev0.json",
    ]
    for f in explicit:
        ck("explicit archive key exists: " + f,
           os.path.isfile(os.path.join(ROOT, f)))
    arc = open(os.path.join(ROOT, "make_v321_archive.py"),
               encoding="utf-8").read()
    for f in explicit:
        ck("explicit key listed in archive: " + f,
           ('"%s"' % f) in arc)
    ck("final_gate.json is NOT a hard archive key",
       '"06_pusht/v348_final_gate.json"' not in arc)
    ck("archive script does not claim 65-page deck",
       "65-page deck" not in arc)

    AU, V, M = J("v348_audit.json"), J("v348_verdict.json"), J(
        "v348_meta_final.json")
    SPEC, GATE, PRED = (J("v348_clc_preregistration.json"),
                        J("v348_stage2_gate.json"), J("v348_prediction.json"))
    ck("independent audit all_pass", AU["all_pass"] is True)
    ck("audit zero episodes", AU["episodes_run"] == 0)
    ck("Stage-2 gate all_pass", GATE["all_pass"] is True)
    ck("pre-registration zero episodes", SPEC["episodes_run"] == 0)
    ck("one and only one blind block recorded",
       V["episodes_in_blind_block"] == 80 and
       SPEC["statistical_protocol"]["n_blind_tests"] == 1)
    ck("verdict equals pre-registered Tier rule",
       V["criteria"]["tier_rule"] == SPEC["tier_rule"])
    ck("verdict honest boundary", BOUND in V["honest_boundary"])
    ck("prediction frozen before blind and not a gate",
       PRED["frozen_before_blind"] is True and
       PRED["not_a_gate"] is True and PRED["not_a_criterion"] is True)
    ck("meta rule unchanged after blind",
       M["rule_sha256"] == J("v348_meta_history.json")["rule_sha256"])
    ck("meta six rounds / cannot change Tier",
       len(M["rounds"]) == 6 and
       M["rule"]["cannot_change_any_tier"] is True)
    ck("published result includes negative-result policy",
       "verbatim" in V["negative_result_policy"])

    # project audit 118
    p118 = os.path.join(ROOT, "scripts/118_final_audit.py")
    t118 = open(p118, encoding="utf-8").read()
    ck("118 expects 63 slides (deck unchanged)",
       "EXPECTED_SLIDES = 63" in t118)
    ck("118 does not expect 65 slides", "EXPECTED_SLIDES = 65" not in t118)

    # deck
    if os.path.isfile(DECK):
        z = zipfile.ZipFile(DECK)
        n = len([x for x in z.namelist()
                 if re.fullmatch(r"ppt/slides/slide\d+\.xml", x)])
        ck("deck 63 slides", n == 63)
    else:
        ck("deck 63 slides", False)

    # figures
    for f in ("fig_v3_v348_clc.png", "fig_v3_v348_meta.png",
              "ppt_v348a.png", "ppt_v348b.png"):
        p = os.path.join(REPDIR, f)
        ok = os.path.isfile(p)
        if ok:
            d = Image.open(p).info.get("dpi", (0, 0))
            ok = abs(float(d[0]) - 300) < 1.0
        ck("300 DPI figure " + f, ok)

    # documents
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report §10.47", "## 10.47 v3.48" in rep)
    ck("status §25", "## 25. v3.48" in sta)
    ck("README v3.48", "- v3.48 新增" in rdm)
    ck("honest boundary in report/status/README",
       all(BOUND in t for t in (rep, sta, rdm)))
    # Wording-match fix (before first run): report §10.47 says 尚未补入,
    # status §25 says 待下一轮补入.  Both are honest pending disclosures;
    # accept either rather than forcing a literal phrase.
    ck("pending 65-page deck honestly disclosed",
       "尚未补入" in rep and "63 页" in rep and
       ("尚未补入" in sta or "待下一轮补入" in sta) and "63 页" in sta)
    ck("literature grounding in report", "2603.01953" in rep)
    ck("detector incidents in report", "88/90" in rep and "3 次 abort" in rep)
    ck("significant-harm narrative in report/status/README",
       (all(("显著变差" in t or "显著有害" in t) for t in (rep, sta, rdm))
        if (V["primary"]["delta"] < 0 and
            V["criteria"]["results"]["C2"]) else True))
    ck("prediction error honestly disclosed",
       (V["prediction_check"]["prediction_hit"] is False and
        "预测错了" in rep)
       if V["prediction_check"]["prediction_hit"] is False else True)
    ck("historical numbers untouched",
       "17/20 vs 7/20" in rep and "p=0.012939" in rep)

    # archive outputs
    ck("archive tgz exists", os.path.isfile(TGZ))
    manifest = os.path.join(PDIR, "v321_archive_manifest.json")
    ck("archive manifest exists", os.path.isfile(manifest))
    if os.path.isfile(manifest):
        mj = json.load(open(manifest, encoding="utf-8"))
        fm = mj.get("files_md5", {})
        ck("archive manifest has no missing keys",
           mj.get("key_missing_total", mj.get("missing_total", 0)) == 0)
        ck("archive manifest tracks >= 1500 files",
           len(fm) >= 1500 and mj.get("n_tracked_files", 0) >= 1500)
        # The 419-422 scripts and their certificates were EXECUTED, so the
        # archive must contain exactly those bytes (not just mention them).
        addenda = [
            "scripts/419_v348_spin_diagnosis.py",
            "scripts/420_v348_audit_correction.py",
            "scripts/421_v348_figure_correction.py",
            "scripts/422_v348_figure_revision2.py",
            "06_pusht/v348_audit_rev0.json",
            "06_pusht/v348_audit_correction.json",
            "06_pusht/v348_figure_correction.json",
            "06_pusht/v348_figure_revision2.json",
        ]
        for f in addenda:
            ck("v3.48 addendum executed AND archived: " + f,
               os.path.isfile(os.path.join(ROOT, f)) and f in fm)

    n_pass = sum(c["passed"] for c in checks)
    passed = n_pass == len(checks)
    doc = dict(
        certificate="v3.48 FINAL GATE",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0, episodes_run_by_this_script=0,
        checks=checks, n_checks=len(checks), n_pass=n_pass,
        passed=passed,
        deck_status="63-page v3.47 build preserved; v3.48 65-page deck "
                    "honestly listed as pending",
        honest_boundary=(
            "Final gate all-green is NOT an effect improvement.  " + BOUND),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V348 FINAL GATE %d/%d passed %s" % (n_pass, len(checks), passed))
    for c in checks:
        if not c["passed"]:
            print("  FAILED:", c["check"])
    assert passed


if __name__ == "__main__":
    main()
