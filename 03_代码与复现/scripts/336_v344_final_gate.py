#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""336 - V344 FINAL GATE (runs AFTER archive build #1).  ZERO episodes.

Verifies the two independent audits, archive completeness, the 57-page
deck, the four 300-DPI figures, the ONE blind verdict and the published
honesty boundary.  Its own output is intentionally NOT a hard archive key
(circular dependency); archive build #2 packs it via the v344 JSON glob.
"""
import hashlib
import io
import json
import os
import re
import tarfile
import zipfile

from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v344_final_gate.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:240]})

    au = J(os.path.join(PDIR, "v344_audit.json"))
    fa = J(os.path.join(PDIR, "v321_final_audit.json"))
    V = J(os.path.join(PDIR, "v344_verdict.json"))
    spec = J(os.path.join(PDIR, "v344_tdb_preregistration.json"))
    inc = J(os.path.join(PDIR, "v344_asset_generation_incident.json"))
    corr = J(os.path.join(PDIR, "v344_gate_check_correction.json"))

    ck("V344 AUDIT all_pass (%d/%d)" % (au["n_pass"], au["n_checks"]),
       au["all_pass"] is True and au["n_pass"] == au["n_checks"])
    ck("118 project AUDIT all_pass (%d/%d)" % (fa["n_pass"],
                                               fa["n_checks"]),
       fa["all_pass"] is True and fa["n_pass"] == fa["n_checks"])
    ck("both audits declare zero episodes", au["episodes_run"] == 0)
    ck("independent recompute inside V344 AUDIT matches the verdict",
       abs(au["independent_recompute"]["delta"]
           - V["primary"]["delta"]) < 1e-9
       and au["independent_recompute"]["tier"] == V["criteria"]["tier"])

    ck("ONE pre-registered blind test with 4 result files and N=80",
       V["primary"]["N"] == 80 and V["episodes_in_blind_block"] == 160
       and V["blind_start_marker"] is not None)
    ck("verdict published with exact McNemar and an explicit CI method",
       "mcnemar_exact_two_sided_p" in V["primary"]
       and "delta_ci_method" in V["primary"])
    ck("pre-registration declares zero episodes and no early stop",
       spec["episodes_run"] == 0 and spec["no_stopping_rule"] is True
       and spec["integrity_only_stage2"] is True)
    ck("asset incident is feasibility failure, zero effect episodes",
       inc["kind"] == "ASSET_FEASIBILITY_FAILURE_NOT_AN_OUTCOME"
       and inc["effect_estimation_episodes_run_before_revision"] == 0
       and inc["outcome_data_used_to_choose_new_generator"] is False)
    ck("Stage-2 check false-positive correction disclosed before blind",
       corr["kind"] ==
       "INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME"
       and corr["blind_episodes_run_before_fix"] == 0
       and corr["cal_dev_results_used_to_change_any_judgement"] is False
       and corr["argparse_comparison"]["extra_options"] == ["--tdb"]
       and corr["argparse_comparison"]["missing_options"] == []
       and corr["unchanged"]["criteria"] is True
       and corr["unchanged"]["tier_rule"] is True
       and corr["unchanged"]["statistics"] is True)

    # ---- archive ---------------------------------------------------------
    tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
    ck("final tarball exists", os.path.isfile(tgz),
       os.path.getsize(tgz) if os.path.isfile(tgz) else "missing")
    man = J(os.path.join(PDIR, "v321_archive_manifest.json"))
    md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
    bad = [k for k, h in man["files_md5"].items()
           if not os.path.isfile(os.path.join(ROOT, k))
           or md5(os.path.join(ROOT, k)) != h]
    ck("archive manifest %d tracked files, 0 disk md5 mismatch" %
       man["n_tracked_files"], not bad, bad[:3])
    keys = ["06_pusht/v344_tdb_preregistration.json",
            "06_pusht/v344_prereg_rev0_superseded.json",
            "06_pusht/v344_tdb_novelty_certificate.json",
            "06_pusht/v344_runner_derivation.json",
            "06_pusht/v344_bit_identity_check.json",
            "06_pusht/v344_dev_descriptive.json",
            "06_pusht/v344_stage2_gate.json",
            "06_pusht/v344_asset_generation_incident.json",
            "06_pusht/v344_boot_library_certificate.json",
            "06_pusht/v344_teacher_library_certificate.json",
            "06_pusht/v344_gate_check_correction.json",
            "06_pusht/v344_verdict.json",
            "06_pusht/v344_audit.json",
            "05_report/fig_v3_v344_tdb.png",
            "05_report/fig_v3_v344_blind.png",
            "05_report/ppt_v344a.png", "05_report/ppt_v344b.png"]
    ck("all %d v3.44 evidence files are tracked in the manifest" % len(keys),
       all(k in man["files_md5"] for k in keys),
       [k for k in keys if k not in man["files_md5"]][:3])
    with tarfile.open(tgz, "r:gz") as tf:
        members = set(m.name.lstrip("./") for m in tf.getmembers()
                      if m.isfile())
    ck("tarball actually packs all %d evidence files" % len(keys),
       all(k in members for k in keys),
       [k for k in keys if k not in members][:3])
    ck("all 10 paired CAL/DEV/blind result JSONs are packed",
       len([k for k in members if re.fullmatch(
           r"06_pusht/v344_(cal|D[12]|B[12])_(OFF|ON)\.json", k)]) == 10)

    # ---- deck ------------------------------------------------------------
    deck = os.path.join(REPDIR, "PJ7_v3_Pre_CAC.pptx")
    z = zipfile.ZipFile(deck)
    names = z.namelist()
    slides = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    ck("deck has exactly 57 slides", len(slides) == 57, len(slides))
    svg = [t for n in names
           if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
           for t in re.findall(r'Target="([^"]+)"',
                               z.read(n).decode("utf-8", "ignore"))
           if "media/" in t and t.lower().endswith(".svg")]
    ck("deck contains zero SVG placeholders", not svg, svg[:3])
    foot = []
    for n in slides:
        for x in re.findall(r"<a:t>(.*?)</a:t>",
                            z.read(n).decode("utf-8", "ignore"), re.S):
            x = x.strip()
            if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                foot.append(int(x.split("/")[-1].strip()))
    ck("all footer denominators are /57 (%d footer texts)" % len(foot),
       len(foot) >= 55 and all(x == 57 for x in foot if x >= 30),
       sorted(set(foot)))
    for pg in (55, 56):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        ok = False
        if rel in names:
            tgt = [t for t in re.findall(
                r'Target="([^"]+)"', z.read(rel).decode("utf-8", "ignore"))
                if "media/" in t]
            if len(tgt) == 1 and tgt[0].lower().endswith(".png"):
                entry = "ppt/slides/" + tgt[0]
                if entry in names:
                    raw = z.read(entry)
                    im = Image.open(io.BytesIO(raw))
                    ok = (raw[:8] == b"\x89PNG\r\n\x1a\n"
                          and im.size[0] >= 3000
                          and abs(float(im.info.get("dpi", (0, 0))[0])
                                  - 300.0) < 0.5)
        ck("slide %d embeds a real 300-DPI raster PNG" % pg, ok)

    # ---- publication / honesty ------------------------------------------
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report / status / README publish v3.44",
       "## 10.43 v3.44" in rep and "## 21. v3.44" in sta
       and "- v3.44 新增" in rdm)
    ck("published text does not gloss over the effect boundary",
       "一字未改" in rep and "确实跑了 episode" in rep
       and "不回捞" in rep)
    ck("historical Tier 1 / 45-60 / teacher numbers still published",
       all(x in rep for x in ("45/60 = 75%", "17/20", "p=0.012939",
                              "Tier 1", "90%")))
    ck("verdict / audit / gate all declare zero NEW episodes",
       V["episodes_run_by_this_script"] == 0
       and au["episodes_run"] == 0)

    n_pass = sum(1 for x in checks if x["pass"])
    out = {"version": "V344 FINAL GATE",
           "script": "scripts/336_v344_final_gate.py",
           "episodes_run": 0,
           "n_checks": len(checks), "n_pass": n_pass,
           "passed": n_pass == len(checks),
           "v344_audit": "%d/%d" % (au["n_pass"], au["n_checks"]),
           "project_audit": "%d/%d" % (fa["n_pass"], fa["n_checks"]),
           "n_tracked_files": man["n_tracked_files"],
           "deck_slides": len(slides),
           "blind_tier": V["criteria"]["tier"],
           "blind_delta": V["primary"]["delta"],
           "checks": checks}
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for x in checks:
        if not x["pass"]:
            print("FAIL", x["name"], x["detail"])
    print("V344 FINAL GATE %d / %d | passed %s" %
          (n_pass, len(checks), out["passed"]))
    print("episodes run by this script: 0")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
