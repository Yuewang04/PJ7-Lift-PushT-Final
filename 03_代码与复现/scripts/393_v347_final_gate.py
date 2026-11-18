#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""393 - v3.47 FINAL DELIVERY GATE. ZERO episodes.

Runs AFTER archive #1 (so manifest/tgz exist) and asserts the complete
delivery chain.  It NEVER asserts that the effect improved; it only asserts
that a positive OR negative result was published honestly.
"""
import datetime
import glob
import hashlib
import html
import io
import json
import os
import re
import zipfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v347_final_gate.json")

checks = []


def ck(name, cond):
    checks.append(dict(check=name, passed=bool(cond)))


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


au = J("v347_audit.json")
V = J("v347_verdict.json")
spec = J("v347_cep_preregistration.json")
a118 = J("v321_final_audit.json")
manifest = J("v321_archive_manifest.json")
mf = J("v347_meta_final.json")

# ------------------------------------------------------------- 1. audit --
ck("independent audit all_pass", au.get("all_pass") is True)
ck("independent audit n_pass == n_checks, >= 40 checks",
   au["n_pass"] == au["n_checks"] and au["n_checks"] >= 40)
ck("independent audit ran zero episodes", au.get("episodes_run") == 0)
ir = au["independent_recompute"]
prim = V["primary"]
ck("audit delta == published delta", ir["delta"] == prim["delta"])
ck("audit p == published p",
   ir["mcnemar_p"] == prim["mcnemar_exact_two_sided_p"])
ck("audit CI == published CI", ir["ci"] == prim["delta_ci_95"])
ck("audit C1-C5 == published criteria",
   ir["criteria"] == V["criteria"]["results"])
ck("audit Tier == published Tier", ir["tier"] == V["criteria"]["tier"])

# ----------------------------------------------------------- 2. verdict --
ck("verdict ran zero new episodes",
   V["episodes_run_by_this_script"] == 0)
ck("verdict has 5 criteria and a Tier",
   V["criteria"]["n_checks"] == 5
   and isinstance(V["criteria"]["tier"], str))
ck("verdict publishes regardless of sign",
   "TIER-3 NEGATIVE is published verbatim" in
   V["negative_result_policy"])
ck("verdict declares historical numbers untouched",
   "45/60 = 75%" in str(V["historical_results_untouched"]))
# 394 incident: the verdict states its boundary in Chinese+English, not the
# English phrase this gate used to search for.  Require the FULL semantic
# boundary (stricter), or the equivalent English phrase.
_hb = V["honest_boundary"]
ck("verdict honest boundary: compliance is not a result",
   (("NOT a verdict" in _hb
     and "cannot change any Tier" in _hb
     and "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" in _hb)
    or "NOT an effect improvement" in _hb))
ck("verdict explicit: Δ sign is not significance",
   "Δ 为正 ≠ 显著性" in V["honest_boundary"])
ck("verdict has a post-hoc mechanism attribution",
   "interpretation" in V["mechanism_attribution"])
ck("verdict explains the cross-episode bearing paradigm",
   "cross-episode" in V["bearing_paradigm_note"])
ck("pre-registration sha cited by verdict is the real file",
   V["preregistration_file_sha256"] ==
   sha(os.path.join(PDIR, "v347_cep_preregistration.json")))
ck("preregistration still has zero episodes", spec["episodes_run"] == 0)
corr = J("v347_audit_correction.json")
ck("audit-implementation correction certificate is published and honest",
   corr.get("kind") == "V347_AUDIT_IMPLEMENTATION_CORRECTION"
   and corr.get("episodes_run") == 0
   and corr.get("scientific_anchors_unchanged") is True
   and corr.get("failing_audit_n_pass") == 93
   and corr.get("deck_rebuilt") is False)
ck("one and only one blind block recorded",
   bool(V.get("blind_start_marker"))
   and len(glob.glob(os.path.join(PDIR, "v347_B?_*.json"))) == 4)
SP = spec["seed_pools"]
ck("no seed appended beyond the frozen pools",
   all(set(int(r["seed"]) for r in J(
       "v347_%s_%s.json" % (p, a))["rows"]) ==
       set(range(SP[p]["first"], SP[p]["last"] + 1))
       for p in ("B1", "B2") for a in ("OFF", "ON")))

# --------------------------------------------- 3. five-round meta -------
ck("five-round meta-analysis applied with frozen rule",
   len(mf["rounds"]) == 5 and mf["registered_before_blind"] is True
   and mf["history_rule_sha256"] == mf["rule_sha256"])
ck("meta-analysis is descriptive and cannot change any Tier",
   mf["rule"]["descriptive_only"] is True
   and mf["rule"]["cannot_change_any_tier"] is True)
ck("meta-analysis ran zero episodes", mf["episodes_run"] == 0)

# ------------------------------------------------------- 4. project audit -
ck("project audit passed",
   a118.get("all_pass") is True or a118.get("passed") is True
   or (a118.get("n_pass") == a118.get("n_checks")
       and a118.get("n_checks", 0) > 0))
t118 = open(os.path.join(SDIR, "118_final_audit.py"),
            encoding="utf-8").read()
ck("project audit expects 63 slides",
   re.search(r"EXPECTED_SLIDES\s*=\s*63", t118) is not None)

# ------------------------------------------------------------- 5. archive -
tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
ck("final tarball exists and is substantial",
   os.path.isfile(tgz) and os.path.getsize(tgz) > 50 * 1024 * 1024)
fm = manifest.get("files_md5", {})
ck("manifest tracks >= 1500 files",
   manifest.get("n_tracked_files", 0) >= 1500 and len(fm) >= 1500)
key_files = [
    "scripts/380_pusht_cep.py",
    "scripts/379_v347_train_prediction.py",
    "scripts/394_v347_audit_correction.py",
    "06_pusht/v347_train_prediction.json",
    "06_pusht/v347_audit_correction.json",
    "06_pusht/v347_cep_preregistration.json",
    "06_pusht/v347_bearing_diagnosis.json",
    "06_pusht/v347_cep_novelty_certificate.json",
    "06_pusht/v347_runner_derivation.json",
    "06_pusht/v347_cep_prior.json",
    "06_pusht/v347_meta_history.json",
    "06_pusht/v347_meta_final.json",
    "06_pusht/v347_probe_verdict.json",
    "06_pusht/v347_bit_identity_check.json",
    "06_pusht/v347_dev_descriptive.json",
    "06_pusht/v347_stage2_gate.json",
    "06_pusht/v347_verdict.json",
    "06_pusht/v347_audit.json",
    "05_report/fig_v3_v347_cep.png",
    "05_report/fig_v3_v347_meta.png",
    "05_report/ppt_v347a.png",
    "05_report/ppt_v347b.png",
]
ck("all v3.47 key evidence files are in the manifest",
   all(k in fm for k in key_files))
ck("archived runner bytes == executed runner bytes",
   fm.get("scripts/380_pusht_cep.py") ==
   md5(os.path.join(SDIR, "380_pusht_cep.py")))
ck("archived pre-registration bytes unchanged",
   fm.get("06_pusht/v347_cep_preregistration.json") ==
   md5(os.path.join(PDIR, "v347_cep_preregistration.json")))
ck("archived verdict bytes unchanged",
   fm.get("06_pusht/v347_verdict.json") ==
   md5(os.path.join(PDIR, "v347_verdict.json")))
ck("archive contains all 10 paired result files",
   all(("06_pusht/v347_%s_%s.json" % (p, a)) in fm
       for p in ("CAL", "D1", "D2", "B1", "B2")
       for a in ("OFF", "ON")))
a1 = os.path.join(ROOT, "make_v321_archive.py")
a2 = os.path.join(SDIR, "make_v321_archive.py")
ck("two archive scripts byte-identical",
   open(a1, "rb").read() == open(a2, "rb").read())

# --------------------------------------------------------------- 6. deck --
deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
nslides, footers, nimg = 0, 0, 0
if os.path.isfile(deck):
    z = zipfile.ZipFile(deck)
    ns = [n for n in z.namelist()
          if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    nslides = len(ns)
    for n in ns:
        x = z.read(n).decode("utf-8", "ignore")
        ts = [html.unescape(s) for s in
              re.findall(r"<a:t\b[^>]*>(.*?)</a:t>", x, re.S)]
        if any(re.fullmatch(r"\d{1,2}\s+/\s+63", s.strip()) for s in ts):
            footers += 1
    nimg = len([n for n in z.namelist()
                if re.fullmatch(r"ppt/slides/media/image\d+\.png", n)])
ck("deck has exactly 63 slides", nslides == 63)
ck("deck footers are 'NN / 63' on >= 61 slides", footers >= 61)
ck("deck embeds >= 53 image assets", nimg >= 53)
new_pages_ok = False
try:
    from PIL import Image as _PIL
    zz = zipfile.ZipFile(deck)
    new_pages_ok = True
    for pg in (62, 63):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(
            r'Target="([^"]+)"',
            zz.read(rel).decode("utf-8", "ignore")) if "media/" in t]
        if len(tgt) != 1 or not tgt[0].lower().endswith(".png"):
            new_pages_ok = False
            break
        im = _PIL.open(io.BytesIO(zz.read("ppt/slides/" + tgt[0])))
        if not (im.size[0] >= 3000
                and abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0)
                < 0.5):
            new_pages_ok = False
            break
except Exception:
    new_pages_ok = False
ck("pages 62/63 each embed one 300 DPI PNG", new_pages_ok)
ck("deck is in the manifest", "05_report/PJ7_v3_Pre_CAC.pptx" in fm)

# -------------------------------------------------------- 7. figs & docs --
try:
    from PIL import Image
except ImportError:
    Image = None
figs_ok = True
for f in ("fig_v3_v347_cep.png", "fig_v3_v347_meta.png",
          "ppt_v347a.png", "ppt_v347b.png"):
    p = os.path.join(RDIR, f)
    if not os.path.isfile(p) or Image is None:
        figs_ok = False
        continue
    im = Image.open(p)
    if im.info.get("dpi", (0, 0))[0] < 299.9 or im.size[0] < 3000:
        figs_ok = False
ck("four 300 DPI v3.47 figures", figs_ok)
rep = open(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read()
sta = open(os.path.join(RDIR, "FINAL_STATUS_v321.md"),
           encoding="utf-8").read()
rdm = open(os.path.join(RDIR, "README_v3.md"), encoding="utf-8").read()
ck("report 10.46 / status 24 / README entry each exactly once",
   rep.count("## 10.46 v3.47") == 1
   and sta.count("## 24. v3.47") == 1
   and rdm.count("- v3.47 新增") == 1)
ck("report states compliance is not an effect",
   "不等于效果提升" in rep or "NOT an effect improvement" in rep)
ck("report states Δ sign is not significance",
   "Δ 为正 ≠ 显著性" in rep)

n_pass = sum(c["passed"] for c in checks)
passed = (n_pass == len(checks))
out = dict(
    version="v3.47", kind="FINAL DELIVERY GATE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0, script="scripts/393_v347_final_gate.py",
    passed=passed, n_pass=n_pass, n_checks=len(checks), checks=checks,
    published_result=dict(
        tier=V["criteria"]["tier"], delta=prim["delta"],
        mcnemar_p=prim["mcnemar_exact_two_sided_p"],
        ci95=prim["delta_ci_95"],
        off=prim["off_success"], on=prim["on_success"], N=prim["N"]),
    meta_analysis=dict(
        n_rounds=len(mf["rounds"]),
        pooled_delta=mf["pooled"]["delta_pooled"],
        pooled_ci95=mf["pooled"]["delta_ci_95"],
        pooled_p=mf["pooled"]["mcnemar_exact_two_sided_p"],
        all_single_round_cis_cross_zero=
        mf["pooled"]["all_single_round_cis_cross_zero"]),
    honest_boundary=(
        "This gate certifies DELIVERY INTEGRITY only. It does NOT certify "
        "an effect improvement. The published Tier above is whatever the "
        "pre-registered blind test produced, positive or negative. The "
        "five-round meta-analysis is descriptive and cannot change any "
        "Tier."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
failed = [c["check"] for c in checks if not c["passed"]]
print("=== V347 FINAL GATE ===")
print("V347 FINAL GATE %d/%d passed %s" %
      (n_pass, len(checks), passed))
if failed:
    print("FAILED:")
    for x in failed:
        print("  -", x)
print("published tier:", out["published_result"]["tier"],
      "| delta", prim["delta"])
print("wrote", OUT, "| episodes run: 0")
if not passed:
    raise SystemExit(1)
