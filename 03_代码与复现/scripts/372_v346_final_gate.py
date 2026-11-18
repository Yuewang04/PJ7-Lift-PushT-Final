#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""372 - v3.46 FINAL GATE. ZERO episodes.

Runs AFTER archive #1 (so the manifest/tgz exist) and asserts the complete
delivery chain.  It NEVER asserts that the effect improved; it only asserts
that positive OR negative results were published honestly.
"""
import datetime
import glob
import hashlib
import io
import json
import os
import re
import zipfile
import html

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v346_final_gate.json")

checks = []


def ck(name, cond):
    checks.append(dict(check=name, passed=bool(cond)))


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


au = J("v346_audit.json")
V = J("v346_verdict.json")
spec = J("v346_tbf_preregistration.json")
a118 = J("v321_final_audit.json")
manifest = J("v321_archive_manifest.json")

# ------------------------------------------------------------- 1. audit
ck("independent audit all_pass", au.get("all_pass") is True)
ck("independent audit n_pass == n_checks",
   au["n_pass"] == au["n_checks"] and au["n_checks"] >= 40)
ck("independent audit ran zero episodes", au.get("episodes_run") == 0)
ir = au["independent_recompute"]
prim = V["primary"]
ck("audit delta == published delta", ir["delta"] == prim["delta"])
ck("audit p == published p", ir["mcnemar_p"] ==
   prim["mcnemar_exact_two_sided_p"])
ck("audit CI == published CI", ir["ci"] == prim["delta_ci_95"])
ck("audit C1-C5 == published criteria", ir["criteria"] ==
   V["criteria"]["results"])
ck("audit Tier == published Tier", ir["tier"] == V["criteria"]["tier"])

# ----------------------------------------------------------- 2. verdict
ck("verdict ran zero new episodes",
   V["episodes_run_by_this_script"] == 0)
ck("verdict has 5 criteria and a Tier",
   V["criteria"]["n_checks"] == 5
   and isinstance(V["criteria"]["tier"], str))
ck("verdict publishes regardless of sign",
   "regardless of sign" in V["negative_result_policy"])
ck("verdict declares historical numbers untouched",
   "45/60=75%" in V["historical_results_untouched"])
ck("verdict honest boundary: compliance is not a result",
   "NOT an effect improvement" in V["honest_boundary"])
ck("verdict has a post-hoc mechanism attribution",
   "interpretation" in V["mechanism_attribution"])
ck("verdict explains the bearing-paradigm change",
   "LOAD-BEARING VARIABLE" in V["bearing_paradigm_note"])
ck("pre-registration sha cited by verdict is the real file",
   V["preregistration_file_sha256"] ==
   sha(os.path.join(PDIR, "v346_tbf_preregistration.json")))
ck("preregistration still has zero episodes",
   spec["episodes_run"] == 0)
ck("one and only one blind block recorded",
   bool(V.get("blind_start_marker"))
   and len(glob.glob(os.path.join(PDIR, "v346_B?_*.json"))) == 4)
ck("no seed appended beyond the frozen pools",
   all(set(int(r["seed"]) for r in J(
       "v346_%s_%s.json" % (p, a))["rows"]) == set(spec["seeds"][p])
       for p in ("B1", "B2") for a in ("OFF", "ON")))

# ------------------------------------------------------- 3. project audit
ck("project audit passed",
   a118.get("all_pass") is True
   or a118.get("passed") is True
   or (a118.get("n_pass") == a118.get("n_checks")
       and a118.get("n_checks", 0) > 0))
t118 = open(os.path.join(SDIR, "118_final_audit.py"),
            encoding="utf-8").read()
ck("project audit expects 61 slides",
   re.search(r"EXPECTED_SLIDES\s*=\s*61", t118) is not None)

# ------------------------------------------------------------- 4. archive
tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
ck("final tarball exists and is substantial",
   os.path.isfile(tgz) and os.path.getsize(tgz) > 50 * 1024 * 1024)
fm = manifest.get("files_md5", {})
ck("manifest tracks >= 1400 files",
   manifest.get("n_tracked_files", 0) >= 1400
   and len(fm) >= 1400)
key_files = [
    "scripts/370_pusht_tbf.py",
    "06_pusht/v346_tbf_preregistration.json",
    "06_pusht/v346_bearing_diagnosis.json",
    "06_pusht/v346_tbf_novelty_certificate.json",
    "06_pusht/v346_runner_derivation.json",
    "06_pusht/v346_probe_verdict.json",
    "06_pusht/v346_dev_descriptive.json",
    "06_pusht/v346_stage2_gate.json",
    "06_pusht/v346_verdict.json",
    "06_pusht/v346_audit.json",
    "05_report/fig_v3_v346_tbf.png",
    "05_report/fig_v3_v346_blind.png",
    "05_report/ppt_v346a.png",
    "05_report/ppt_v346b.png",
]
ck("all v3.46 key evidence files are in the manifest",
   all(k in fm for k in key_files))
ck("archived runner bytes == executed runner bytes",
   fm.get("scripts/370_pusht_tbf.py") ==
   md5(os.path.join(ROOT, "scripts/370_pusht_tbf.py")))
ck("archived pre-registration bytes unchanged",
   fm.get("06_pusht/v346_tbf_preregistration.json") ==
   md5(os.path.join(PDIR, "v346_tbf_preregistration.json")))
ck("archived verdict bytes unchanged",
   fm.get("06_pusht/v346_verdict.json") ==
   md5(os.path.join(PDIR, "v346_verdict.json")))
ck("archive contains all 10 paired result files",
   all(("06_pusht/v346_%s_%s.json" % (p, a)) in fm
       for p in ("cal", "D1", "D2", "B1", "B2")
       for a in ("OFF", "ON")))
a1 = os.path.join(ROOT, "make_v321_archive.py")
a2 = os.path.join(SDIR, "make_v321_archive.py")
ck("two archive scripts byte-identical",
   open(a1, "rb").read() == open(a2, "rb").read())

# --------------------------------------------------------------- 5. deck
deck = os.path.join(ROOT, "05_report", "PJ7_v3_Pre_CAC.pptx")
nslides, footers, nimg = 0, 0, 0
if os.path.isfile(deck):
    z = zipfile.ZipFile(deck)
    ns = [n for n in z.namelist()
          if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    nslides = len(ns)
    for n in ns:
        x = z.read(n).decode("utf-8", "ignore")
        ts = [html.unescape(s) for s in
              re.findall(r"<a:t>(.*?)</a:t>", x, re.S)]
        # Footer text is "10 / 61" WITH spaces; require an actual
        # page-number / total footer whose denominator is exactly 61.
        if any(re.fullmatch(r"\d{1,2}\s+/\s+61", s.strip())
               for s in ts):
            footers += 1
    nimg = len([n for n in z.namelist()
                if re.fullmatch(r"ppt/slides/media/image\d+\.png", n)])
ck("deck has exactly 61 slides", nslides == 61)
ck("deck footers are 'NN / 61' on >= 59 slides", footers >= 59)
# Measured: v3.45 59-page deck = 51 PNG assets; v3.46 adds exactly two
# image pages = 53.  The earlier ">= 55" was a guessed threshold that
# matched neither deck.
ck("deck embeds >= 51 image assets (v3.45 had 51, +2 new pages)",
   nimg >= 51)
new_pages_ok = False
try:
    from PIL import Image as _PILImage
    zz = zipfile.ZipFile(deck)
    new_pages_ok = True
    for pg in (60, 61):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(
            r'Target="([^"]+)"',
            zz.read(rel).decode("utf-8", "ignore")) if "media/" in t]
        if len(tgt) != 1 or not tgt[0].lower().endswith(".png"):
            new_pages_ok = False
            break
        im = _PILImage.open(io.BytesIO(zz.read("ppt/slides/" + tgt[0])))
        dpi = float(im.info.get("dpi", (0, 0))[0])
        if not (im.size[0] >= 3000 and abs(dpi - 300.0) < 0.5):
            new_pages_ok = False
            break
except Exception:
    new_pages_ok = False
ck("pages 60/61 each embed one 300 DPI PNG", new_pages_ok)
ck("deck is in the manifest",
   "05_report/PJ7_v3_Pre_CAC.pptx" in fm)

# ------------------------------------------------------ 6. figures & docs
try:
    from PIL import Image
except ImportError:
    Image = None
figs_ok = True
for f in ("fig_v3_v346_tbf.png", "fig_v3_v346_blind.png",
          "ppt_v346a.png", "ppt_v346b.png"):
    p = os.path.join(ROOT, "05_report", f)
    if not os.path.isfile(p) or Image is None:
        figs_ok = False
        continue
    im = Image.open(p)
    if im.info.get("dpi", (0, 0))[0] < 299.9 or im.size[0] < 3000:
        figs_ok = False
ck("four 300 DPI v3.46 figures", figs_ok)
rep = open(os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read()
sta = open(os.path.join(ROOT, "05_report", "FINAL_STATUS_v321.md"),
           encoding="utf-8").read()
rdm = open(os.path.join(ROOT, "05_report", "README_v3.md"),
           encoding="utf-8").read()
ck("report 10.45 / status 23 / README entry each exactly once",
   rep.count("## 10.45 v3.46") == 1
   and sta.count("## 23. v3.46") == 1
   and rdm.count("- v3.46 新增") == 1)
ck("report states compliance is not an effect",
   ("不等于效果提升" in rep or "NOT an effect improvement" in rep))

n_pass = sum(c["passed"] for c in checks)
passed = (n_pass == len(checks))
out = dict(
    version="v3.46", kind="FINAL DELIVERY GATE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0,
    script="scripts/372_v346_final_gate.py",
    passed=passed, n_pass=n_pass, n_checks=len(checks),
    checks=checks,
    published_result=dict(
        tier=V["criteria"]["tier"],
        delta=prim["delta"],
        mcnemar_p=prim["mcnemar_exact_two_sided_p"],
        ci95=prim["delta_ci_95"],
        off=prim["off_success"], on=prim["on_success"], N=prim["N"]),
    honest_boundary=("This gate certifies DELIVERY INTEGRITY only. It does "
                     "NOT certify an effect improvement. The published "
                     "Tier above is whatever the pre-registered blind test "
                     "produced, positive or negative."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)

failed = [c["check"] for c in checks if not c["passed"]]
print("=== V346 FINAL GATE ===")
print("V346 FINAL GATE %d/%d passed %s" % (n_pass, len(checks), passed))
print("%d/%d pass %s" % (n_pass, len(checks), passed))
if failed:
    print("FAILED:")
    for x in failed:
        print("  -", x)
print("published tier:", out["published_result"]["tier"],
      "| delta", prim["delta"])
print("wrote", OUT, "| episodes run: 0")
if not passed:
    raise SystemExit(1)
