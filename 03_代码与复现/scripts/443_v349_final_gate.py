#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""443 - v3.49 FINAL GATE.  ZERO episodes.  Runs AFTER archive #1.

Checks the independent audit, verdict, meta, project audit, archive manifest
and tgz, deck, 4 figures, documents, published result, attribution honesty
and the two narrative red lines.  Its own certificate is NOT a hard archive
key (circular dependency avoided).
"""
import os
import re
import json
import glob
import zipfile
import datetime
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v349_final_gate.json")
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

    explicit = [
        "scripts/430_v349_literature_certificate.py",
        "scripts/431_v349_bearing_diagnosis.py",
        "scripts/432_v349_spec.py",
        "scripts/433_v349_make_runner.py",
        "scripts/434_pusht_ibc.py",
        "scripts/435_v349_probe.py",
        "scripts/436_v349_pre_blind.py",
        "scripts/437_v349_meta.py",
        "scripts/438_v349_verdict.py",
        "scripts/439_v349_dev_descriptive.py",
        "scripts/440_v349_figure.py",
        "scripts/441_v349_finalize.py",
        "scripts/442_v349_audit.py",
        "scripts/444_v349_archive.py",
        "06_pusht/v349_literature_certificate.json",
        "06_pusht/v349_bearing_diagnosis.json",
        "06_pusht/v349_orthogonality_certificate.json",
        "06_pusht/v349_ibc_preregistration.json",
        "06_pusht/v349_runner_derivation.json",
        "06_pusht/v349_probe_verdict.json",
        "06_pusht/v349_bit_identity_check.json",
        "06_pusht/v349_stage2_gate.json",
        "06_pusht/v349_prediction.json",
        "06_pusht/v349_meta_history.json",
        "06_pusht/v349_blind_started.json",
        "06_pusht/v349_dev_descriptive.json",
        "06_pusht/v349_verdict.json",
        "06_pusht/v349_meta_final.json",
        "06_pusht/v349_finalize.json",
        "06_pusht/v349_audit.json",
    ]
    for f in explicit:
        ck("explicit archive key exists: " + f,
           os.path.isfile(os.path.join(ROOT, f)))
    arc = open(os.path.join(ROOT, "make_v321_archive.py"),
               encoding="utf-8").read()
    for f in explicit:
        ck("explicit key listed in archive: " + f,
           ('"%s"' % f) in arc)
    ck("V349_KEYS block present", "V349_KEYS" in arc)
    ck("final_gate.json is NOT a hard archive key",
       '"06_pusht/v349_final_gate.json"' not in arc)

    AU, V, M = J("v349_audit.json"), J("v349_verdict.json"), J(
        "v349_meta_final.json")
    SPEC, GATE, PRED = (J("v349_ibc_preregistration.json"),
                        J("v349_stage2_gate.json"), J("v349_prediction.json"))
    pr, cr = V["primary"], V["criteria"]
    ck("independent audit all_pass", AU["all_pass"] is True)
    ck("audit zero episodes", AU["episodes_run"] == 0)
    ck("audit fifth recompute tier", AU["fifth_independent_recompute"][
        "published"]["tier"] == cr["tier"])
    ck("Stage-2 gate all_pass", GATE["all_pass"] is True)
    ck("pre-registration zero episodes", SPEC["episodes_run"] == 0)
    ck("one and only one blind block recorded",
       V["episodes_in_blind_block"] == 80 and
       SPEC["statistical_protocol"]["n_blind_tests"] == 1)
    ck("verdict equals pre-registered Tier rule",
       V["criteria"]["tier_rule"] == SPEC["tier_rule"])
    ck("verdict honest boundary", BOUND in V["honest_boundary"])
    ck("prediction frozen before blind and not a gate",
       PRED["frozen_before_blind"] is True
       and PRED["status"]["is_a_gate"] is False
       and PRED["status"]["is_a_criterion"] is False)
    ck("attribution hit rule frozen and non-criterion",
       "FROZEN BEFORE BLIND" in PRED["prediction"]["attribution_hit_rule"]
       and "NOT a criterion" in PRED["prediction"]["attribution_hit_rule"])
    ck("meta rule unchanged after blind",
       M["rule_sha256"] == J("v349_meta_history.json")["rule_sha256"])
    ck("meta seven rounds / cannot change Tier",
       len(M["rounds"]) == 7 and
       M["rule"]["cannot_change_any_tier"] is True)
    ck("published result includes negative-result policy",
       "verbatim" in V["negative_result_policy"])
    ck("v3.48 blind never re-run",
       "no re-run of " in V["negative_result_policy"])

    # project audit 118 (deck unchanged at 63 pages this round)
    t118 = open(os.path.join(ROOT, "scripts/118_final_audit.py"),
                encoding="utf-8").read()
    ck("118 expects 63 slides (deck unchanged)",
       "EXPECTED_SLIDES = 63" in t118)
    ck("118 does not expect 65 slides", "EXPECTED_SLIDES = 65" not in t118)

    if os.path.isfile(DECK):
        z = zipfile.ZipFile(DECK)
        n = len([x for x in z.namelist()
                 if re.fullmatch(r"ppt/slides/slide\d+\.xml", x)])
        ck("deck 63 slides", n == 63)
    else:
        ck("deck 63 slides", False)

    for f in ("fig_v3_v349_ibc.png", "fig_v3_v349_meta.png",
              "ppt_v349a.png", "ppt_v349b.png"):
        p = os.path.join(REPDIR, f)
        ok = os.path.isfile(p)
        if ok:
            d = Image.open(p).info.get("dpi", (0, 0))
            ok = abs(float(d[0]) - 300) < 1.0
        ck("300 DPI figure " + f, ok)

    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report §10.48", "## 10.48 v3.49 IBC" in rep)
    ck("status §26", "## 26. v3.49 IBC" in sta)
    ck("README v3.49", "- v3.49 新增" in rdm)
    ck("honest boundary in report/status/README",
       all(BOUND in t for t in (rep, sta, rdm)))
    ck("second literature survey in report",
       "ACPPO-Corr" in rep and "2609.36250" in rep
       and "PACE" in rep and "ICCVDM" in rep)
    ck("v3.48 omission disclosed in report", "遗漏" in rep)
    ck("attribution conclusion in report",
       "H_B_signal" in rep or "H_A_selectivity" in rep)
    ck("no tuning from v3.48 outcome in report",
       "没有拿 v3.48 盲测结果调参" in rep)
    ck("significant-harm narrative in report/status/README",
       (all(("显著变差" in t or "显著有害" in t) for t in (rep, sta, rdm))
        if (pr["delta"] < 0 and cr["results"]["C2"]) else True))
    ck("p<0.05 negative-delta red line in report",
       ("p<0.05 且 Δ<0" in rep) if (pr["delta"] < 0
                                   and cr["results"]["C2"]) else True)
    ck("prediction error honestly disclosed",
       "预测错了" in rep
       if V["prediction_check"]["prediction_hit"] is False else True)
    ck("historical numbers untouched",
       "17/20 vs 7/20" in rep and "p=0.012939" in rep)
    ck("deck pending honestly disclosed",
       "63 页" in rep or "63 页" in sta)

    ck("archive tgz exists", os.path.isfile(TGZ))
    manifest = os.path.join(PDIR, "v321_archive_manifest.json")
    ck("archive manifest exists", os.path.isfile(manifest))
    if os.path.isfile(manifest):
        mj = json.load(open(manifest, encoding="utf-8"))
        fm = mj.get("files_md5", {})
        ck("archive manifest has no missing keys",
           mj.get("key_missing_total", mj.get("missing_total", 0)) == 0)
        ck("archive manifest tracks >= 1752 files",
           len(fm) >= 1752 and mj.get("n_tracked_files", 0) >= 1752)
        addenda = [
            "scripts/430_v349_literature_certificate.py",
            "scripts/431_v349_bearing_diagnosis.py",
            "scripts/432_v349_spec.py",
            "scripts/433_v349_make_runner.py",
            "scripts/434_pusht_ibc.py",
            "scripts/435_v349_probe.py",
            "scripts/436_v349_pre_blind.py",
            "scripts/437_v349_meta.py",
            "scripts/438_v349_verdict.py",
            "scripts/439_v349_dev_descriptive.py",
            "scripts/440_v349_figure.py",
            "scripts/441_v349_finalize.py",
            "scripts/442_v349_audit.py",
            "scripts/443_v349_final_gate.py",
            "scripts/444_v349_archive.py",
            "06_pusht/v349_verdict.json",
            "06_pusht/v349_meta_final.json",
            "06_pusht/v349_audit.json",
        ]
        for f in addenda:
            ck("v3.49 executed AND archived: " + f,
               os.path.isfile(os.path.join(ROOT, f)) and f in fm)

    n_pass = sum(c["passed"] for c in checks)
    passed = n_pass == len(checks)
    doc = dict(
        certificate="v3.49 FINAL GATE",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0, episodes_run_by_this_script=0,
        checks=checks, n_checks=len(checks), n_pass=n_pass,
        passed=passed,
        verdict=cr["tier"],
        delta=pr["delta"],
        p=pr["mcnemar_exact_two_sided_p"],
        deck_status="63-page deck preserved; 4 PPT figure pages generated "
                    "but not inserted (honestly disclosed in §10.48.12 / §26)",
        honest_boundary=(
            "Final gate all-green is NOT an effect improvement.  " + BOUND +
            "  p<0.05 且 Δ<0 是统计显著变差，同样 ≠ 效果提升."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V349 FINAL GATE %d/%d passed %s" % (n_pass, len(checks), passed))
    for c in checks:
        if not c["passed"]:
            print("  FAILED:", c["check"])
    assert passed


if __name__ == "__main__":
    main()
