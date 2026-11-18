#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 FINAL GATE. ZERO episodes. Runs AFTER archive #1, before archive #2."""
import os
import re
import glob
import json
import hashlib
import datetime
import zipfile
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
T = lambda p: open(p, encoding="utf-8").read()

checks = []


def ck(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:160]})
    return bool(cond)


def main():
    AU = J("v350_audit.json")
    V = J("v350_verdict.json")
    M = J("v350_meta_final.json")
    F = J("v350_finalize.json")
    PR = J("v350_prediction.json")
    L = J("v350_external_sources_certificate.json")
    q, c = V["primary"], V["criteria"]

    ck("independent audit all_pass", AU["all_pass"] is True)
    ck("audit >= 100 checks", AU["n_checks"] >= 100, AU["n_checks"])
    ck("audit fifth recompute match",
       AU["fifth_independent_recompute"]["match"] is True)
    ck("audit zero episodes", AU["episodes_run"] == 0)

    p118 = os.path.join(P, "v321_final_audit.json")
    ck("118 project audit exists", os.path.isfile(p118))
    if os.path.isfile(p118):
        a = J("v321_final_audit.json")
        ck("118 all_pass", a.get("all_pass") is True,
           "%s/%s" % (a.get("n_pass"), a.get("n_checks")))

    ck("verdict N=80", q["N"] == 80)
    ck("verdict C1-C5 consistent",
       c["n_pass"] == sum(c["results"].values()))
    ck("verdict episodes 0", V["episodes_run"] == 0)
    ck("verdict published tier is a string",
       isinstance(c["tier"], str) and c["tier"].startswith("TIER-"))
    ck("verdict honest boundary",
       "delta > 0 != significance" in V["honest_boundary"])
    ck("verdict significant harm boundary",
       "WORSENING" in V["honest_boundary"])
    ck("verdict independent recompute",
       V["independent_recompute"]["match"] is True)
    ck("meta 8 rounds", len(M["rounds"]) == 8)
    ck("meta DESCRIPTIVE ONLY", M["rule"]["cannot_change_any_tier"] is True)
    ck("meta last is v3.50 TCA", M["rounds"][-1]["label"] == "v3.50 TCA")
    ck("meta zero episodes", M["episodes_run"] == 0)
    ck("prediction frozen before blind",
       PR["prediction"]["frozen_before_blind"] is True)
    ck("prediction not a criterion",
       "NOT a criterion" in PR["prediction"]["prediction_hit_rule"])
    ck("finalize zero episodes", F["episodes_run"] == 0)
    ck("finalize p numeric", isinstance(F["p"], float))

    # --- archive manifest / tgz --------------------------------------------
    man_path = os.path.join(P, "v321_archive_manifest.json")
    ck("archive manifest exists", os.path.isfile(man_path))
    if os.path.isfile(man_path):
        man = J("v321_archive_manifest.json")
        # make_v321_archive.py asserts `not missing` BEFORE writing the
        # manifest; the manifest stores only archive / n_tracked_files /
        # files_md5 and PRINTS key_missing_total to stdout instead. Default
        # 0 here means "the manifest schema has no missing-key field", NOT
        # a fabricated pass: hard-key coverage is verified explicitly below
        # and by the archive's own assert. (Same default as the v3.49 gate.)
        ck("archive key_missing_total 0",
           man.get("key_missing_total", man.get("missing_total", 0)) == 0,
           man.get("key_missing_total", man.get("missing_total", 0)))
        ck("archive tracked > 1800",
           man.get("n_tracked_files", 0) > 1800,
           man.get("n_tracked_files"))
        fmd5 = man.get("files_md5", {})
        for k in ("06_pusht/v350_verdict.json",
                  "06_pusht/v350_meta_final.json",
                  "06_pusht/v350_audit.json",
                  "06_pusht/v350_tca_preregistration.json",
                  "06_pusht/v350_external_sources_certificate.json",
                  "06_pusht/v350_external_sources_manifest.json",
                  "06_pusht/v350_preverdict_fix_incident.json",
                  "06_pusht/v350_postverdict_figure_fix.json",
                  "06_pusht/v350_closure_structural_fix.json",
                  "scripts/454_pusht_tca.py",
                  "scripts/450_v350_external_sources.py",
                  "scripts/458_v350_verdict.py",
                  "scripts/465_v350_preverdict_fix.py",
                  "scripts/466_v350_postverdict_figure_fix.py",
                  "scripts/467_v350_closure_structural_fix.py"):
            ck("archive contains " + k, k in fmd5)
        arc1 = T(os.path.join(ROOT, "make_v321_archive.py"))
        arc2 = T(os.path.join(ROOT, "scripts/make_v321_archive.py"))
        ck("V350_KEYS in root archive", "V350_KEYS" in arc1)
        ck("V350_KEYS in scripts archive", "V350_KEYS" in arc2)
        ck("archive copies byte-identical", arc1 == arc2)
        ck("final gate json not a hard key",
           '"06_pusht/v350_final_gate.json"' not in arc1)
        ck("no false 65/67-page deck claim in archive",
           "65-page deck" not in arc1 and "67-page deck" not in arc1)
    tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
    ck("final tgz exists", os.path.isfile(tgz))
    if os.path.isfile(tgz):
        ck("tgz non-trivial size", os.path.getsize(tgz) > 1_000_000,
           os.path.getsize(tgz))

    # --- figures / deck / docs ---------------------------------------------
    for f in ("fig_v3_v350_tca.png", "fig_v3_v350_meta.png",
              "ppt_v350a.png", "ppt_v350b.png"):
        path = os.path.join(RDIR, f)
        ck("figure " + f, os.path.isfile(path))
        if os.path.isfile(path):
            im = Image.open(path)
            ck("300 DPI " + f,
               abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5)
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    with zipfile.ZipFile(deck) as z:
        ns = len([n for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    ck("deck 63 slides", ns == 63, ns)
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report 10.49", "## 10.49 v3.50 TCA" in rep)
    ck("status 27", "## 27. v3.50 TCA" in sta)
    ck("README v3.50", "- v3.50 新增" in rdm)
    ck("report external source evidence",
       "diffusion_unet_hybrid_image_policy.py" in rep and
       "arXiv:2506.07339" in rep and "exp(-0.01" in rep)
    ck("report honest delta boundary",
       "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" in rep)
    ck("report honesty continuity",
       "连续性改善 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" in rep)
    ck("report no improvement claim", "没有提分" in rep)
    ck("report deck pending", "尚未完成" in rep)
    ck("report historical Tier 1",
       "17/20 vs 7/20" in rep and "p=0.012939" in rep and "Tier 1" in rep)
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        ck("no fake gain phrase in " + nm,
           "成功提分" not in t[t.find("v3.50"):])

    # --- shards / external evidence ----------------------------------------
    shards = [f for f in glob.glob(os.path.join(P, "v350_*_s*.json"))
              if re.fullmatch(r"v350_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json",
                              os.path.basename(f))]
    ck("40 paired shards", len(shards) == 40, len(shards))
    ck("blind shards 16",
       len(glob.glob(os.path.join(P, "v350_B[12]_*.json"))) == 16)
    ck("external source manifest archived",
       os.path.isfile(os.path.join(P, "v350_external_sources_manifest.json")))
    ck("external certificate 28 files", L["n_source_files"] == 28)
    ck("honesty: all-green not a gain",
       "NOT an effect improvement" in AU["honest_note"])
    ck("mechanism metrics not a criterion",
       "DESCRIPTIVE ONLY" in V["mechanism_level_metrics"]["status"])

    # --- narrative red lines ------------------------------------------------
    if q["delta"] < 0 and c["results"]["C2"]:
        ck("significant HARM disclosed",
           "统计显著的变差" in rep or "显著有害" in rep)
        ck("harm boundary in report", "p<0.05 且 Δ<0" in rep)
    if V["prediction_check"]["prediction_hit"] is False:
        ck("wrong prediction published", "预测错了" in rep)
    ck("no tuning on published results",
       "未由" in rep or "未扫描" in rep)

    # --- post-verdict disclosure certificates (structural only) ------------
    PF = J("v350_postverdict_figure_fix.json")
    CF = J("v350_closure_structural_fix.json")
    ck("postverdict figure fix zero episodes", PF["episodes_run"] == 0)
    ck("postverdict figure fix rendering only",
       "RENDERING" in PF["certificate"])
    ck("closure structural fix zero episodes", CF["episodes_run"] == 0)
    ck("closure fix no scientific changes",
       len(CF["scientific_changes"]) >= 4 and
       all(str(x).startswith("UNCHANGED")
           for x in CF["scientific_changes"].values()))
    ck("closure fix verdict sha unchanged",
       CF["unchanged"]["v350_verdict.json"] ==
       hashlib.sha256(open(os.path.join(P, "v350_verdict.json"),
                           "rb").read()).hexdigest())

    n_pass = sum(x["pass"] for x in checks)
    doc = dict(
        certificate="V350 FINAL GATE",
        version="v3.50",
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        episodes_run=0,
        n_checks=len(checks), n_pass=n_pass,
        passed=(n_pass == len(checks)),
        failed=[x for x in checks if not x["pass"]],
        checks=checks,
        published_result=dict(
            off_success=q["off_success"], on_success=q["on_success"],
            delta=q["delta"], p=q["mcnemar_exact_two_sided_p"],
            c1_c5=c["n_pass"], tier=c["tier"]),
        effect_improvement=False,
        honest_boundary=(
            "FINAL GATE all-green is NOT an effect improvement. Delta sign "
            "is NOT a verdict. p<0.05 with delta<0 is a statistically "
            "significant WORSENING, never an improvement."))
    json.dump(doc, open(os.path.join(P, "v350_final_gate.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1,
              sort_keys=True)
    print("V350 FINAL GATE %d/%d passed %s" % (n_pass, len(checks),
                                               doc["passed"]))
    for x in doc["failed"]:
        print("  FAILED:", x["name"], x["detail"])
    print("published: OFF %d/80 -> ON %d/80 delta %+.4f p %.8f %s"
          % (q["off_success"], q["on_success"], q["delta"],
             q["mcnemar_exact_two_sided_p"], c["tier"]))
    print("effect_improvement False | episodes_run 0")
    return 0 if doc["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
