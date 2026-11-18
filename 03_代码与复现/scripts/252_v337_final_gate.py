#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""252 - v3.37 FINAL DELIVERY GATE.  ZERO episodes, strictly read-only.

Runs after 250 (compliance audit), 118 (project-wide audit), the 48-page deck
rebuild and archive generation #1.  Besides the usual delivery checks it
makes the DISCLOSURE itself auditable:

  * the negative verdict and the placebo correction must be PUBLISHED;
  * the deployable 45/60 = 75% estimate and the seventh-block Tier 1 must
    still be stated verbatim (no silent upgrade after a negative result);
  * BOTH the v3.36 (slide46) and v3.37 (slide47) pages must embed REAL
    300-DPI raster PNGs, and the whole deck must contain ZERO *.svg
    placeholders (the v3.36 false-green predicate is never relaxed);
  * the archive must contain all v3.37 evidence AND the byte-identical deck.

No file is modified except the gate's own JSON output.
"""
import datetime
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
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
DECK = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
TGZ = os.path.join(ROOT, "pj7_v321_final.tgz")
OUT = os.path.join(PDIR, "v337_final_gate.json")
CHECKS = []


def J(p):
    return json.load(open(p, encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def main():
    # ---- 1. the 250 independent compliance audit must be fully green ----
    ap = os.path.join(PDIR, "v337_audit.json")
    ck("250 compliance audit exists", os.path.isfile(ap))
    if os.path.isfile(ap):
        a = J(ap)
        ck("250 compliance audit 100% pass",
           a["n_pass"] == a["n_checks"],
           "%d/%d" % (a["n_pass"], a["n_checks"]))

    # ---- 2. project-wide 118 audit must also be fully green ------------
    fp = os.path.join(PDIR, "v321_final_audit.json")
    ck("118 project audit exists", os.path.isfile(fp))
    if os.path.isfile(fp):
        f = J(fp)
        ck("118 project audit 100% pass",
           f["n_pass"] == f["n_checks"] and f["all_pass"] is True,
           "%d/%d" % (f["n_pass"], f["n_checks"]))

    # ---- 3. deck -------------------------------------------------------
    ck("deck exists", os.path.isfile(DECK))
    disk_md5 = ""
    if os.path.isfile(DECK):
        with open(DECK, "rb") as fh:
            disk_md5 = hashlib.md5(fh.read()).hexdigest()
        with zipfile.ZipFile(DECK) as z:
            names = z.namelist()
            nset = set(names)
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            ck("deck is 48 pages", len(slides) == 48, len(slides))
            stale = []
            for n in slides:
                for x in re.findall(r"<a:t>(.*?)</a:t>",
                                    z.read(n).decode("utf-8", "ignore"),
                                    re.S):
                    x = x.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                        continue
                    d = int(x.split("/")[-1].strip())
                    if d >= 30 and d != 48:
                        stale.append((n, x))
            ck("all slide footers show /48", len(stale) == 0, stale[:3])
            svg = []
            for rn in names:
                if not re.fullmatch(
                        r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
                    continue
                for tgt in re.findall(
                        r'Target="([^"]+)"',
                        z.read(rn).decode("utf-8", "ignore")):
                    if "media/" in tgt and tgt.lower().endswith(".svg"):
                        svg.append((rn, tgt))
            ck("deck has NO SVG image placeholders (R23.16b)",
               len(svg) == 0, svg[:3])
            for pg in (46, 47):
                rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
                s = (z.read(rel).decode("utf-8", "ignore")
                     if rel in nset else "")
                tgt = [x for x in re.findall(r'Target="([^"]+)"', s)
                       if "media/" in x]
                ck("slide%d has image relationship" % pg, len(tgt) >= 1, tgt)
                ck("slide%d embeds exactly one raster PNG" % pg,
                   len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt)
                m = ("ppt/slides/" + tgt[0]) if tgt else ""
                ck("slide%d PNG media entry exists" % pg, m in nset, m)
                if m in nset:
                    raw = z.read(m)
                    ck("slide%d media is a real PNG (magic)" % pg,
                       raw[:8] == b"\x89PNG\r\n\x1a\n", repr(raw[:8]))
                    im = Image.open(io.BytesIO(raw))
                    w, h = im.size
                    dpi = float(im.info.get("dpi", (0, 0))[0])
                    ck("slide%d PNG is high resolution" % pg,
                       len(raw) > 100000 and w >= 3000 and h >= 1500,
                       "%dx%d, %d bytes" % (w, h, len(raw)))
                    ck("slide%d PNG is 300 DPI" % pg,
                       abs(dpi - 300.0) < 0.5, "dpi=%.4f" % dpi)

    # ---- 4. honest disclosure must be PUBLISHED, not hidden ------------
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report has §10.36", "## 10.36 v3.37 RPR" in rep)
    for i in range(1, 11):
        ck("report has §10.36.%d" % i,
           ("### 10.36.%d " % i) in rep)
    ck("report publishes the negative verdict",
       "TIER-3 NEGATIVE (0/4)" in rep)
    ck("report publishes the placebo correction",
       "placebo" in rep.lower() and "### 10.36.4" in rep)
    ck("report publishes the next falsifiable hypothesis",
       "晚段停滞" in rep and "### 10.36.9" in rep)
    ck("report states historical numbers unchanged",
       "45/60 = 75%" in rep and "一字未改" in rep)
    ck("FINAL_STATUS has §15 and the negative verdict",
       "## 15. v3.37 RPR" in sta and "TIER-3 NEGATIVE (0/4)" in sta)
    ck("README discloses v3.37 negative result",
       "- v3.37 新增" in rdm and "TIER-3 NEGATIVE (0/4)" in rdm)
    ck("report still states the seventh-block Tier 1",
       "17/20 vs 7/20" in rep and "Tier 1" in rep)
    ck("report still states the teacher upper bound", "90%" in rep)

    # ---- 5. constants and sources --------------------------------------
    ck("118 audit expects 48 slides",
       "EXPECTED_SLIDES = 48" in T(os.path.join(SDIR, "118_final_audit.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive docstring mentions RPR", "RFC/ASR/PAM/RPR)" in arch)
    ck("archive docstring says 48-page deck", "the 48-page deck" in arch)
    ck("archive has V337_KEYS", "V337_KEYS" in arch)
    ck("archive has v337 log glob", '"logs/v337_' in arch)
    ck("root and scripts archive scripts identical",
       arch == T(os.path.join(SDIR, "make_v321_archive.py")))
    for fn in ("scripts/240_v337_failure_topology.py",
               "scripts/241_make_rpr_runner.py",
               "scripts/242_pusht_rpr.py",
               "scripts/243_v337_cal_certs.py",
               "scripts/244_write_v337_spec.py",
               "scripts/245_publish_calibration_deviation.py",
               "scripts/246_v337_dev_select.py",
               "scripts/246b_v337_stage2_gate.py",
               "scripts/247_v337_verdict.py",
               "scripts/248_v337_figure.py",
               "scripts/249_finalize_v337.py",
               "scripts/250_v337_audit.py",
               "scripts/251_extend_archive_v337.py",
               "scripts/252_v337_final_gate.py",
               "scripts/run_v337_cal.sh",
               "scripts/run_v337_dev.sh",
               "scripts/run_v337_blind.sh"):
        ck("source present: " + os.path.basename(fn),
           os.path.isfile(os.path.join(ROOT, fn)))
    for fn in ("fig_v3_v337_rpr.png", "ppt_rpr.png"):
        ck("figure present: " + fn,
           os.path.isfile(os.path.join(RDIR, fn)))

    # ---- 6. archive must carry all new evidence ------------------------
    ck("archive exists", os.path.isfile(TGZ))
    required = [
        "06_pusht/v337_failure_topology.json",
        "06_pusht/v337_runner_derivation.json",
        "06_pusht/v337_bit_identity.json",
        "06_pusht/v337_activation.json",
        "06_pusht/v337_calibration_deviation.json",
        "06_pusht/v337_rpr_preregistration.json",
        "06_pusht/v337_dev_selection.json",
        "06_pusht/v337_selected_arm.txt",
        "06_pusht/v337_stage2_gate.json",
        "06_pusht/v337_rpr_verdict.json",
        "06_pusht/v337_audit.json",
        "06_pusht/v321_final_audit.json",
        "05_report/fig_v3_v337_rpr.png",
        "05_report/ppt_rpr.png",
        "05_report/PJ7_FINAL_REPORT_v321.md",
        "05_report/FINAL_STATUS_v321.md",
        "05_report/README_v3.md",
        "scripts/242_pusht_rpr.py",
        "scripts/250_v337_audit.py",
        "logs/v337_blind_done.txt",
    ]
    members = set()
    if os.path.isfile(TGZ):
        with tarfile.open(TGZ, "r:gz") as tf:
            members = set(m.name.lstrip("./") for m in tf.getmembers())
        for r in required:
            ck("archive contains " + os.path.basename(r),
               any(m.endswith(r) for m in members))
        ck("archive contains the 48-page deck",
           any(m.endswith("PJ7_v3_Pre_CAC.pptx") for m in members))
        with tarfile.open(TGZ, "r:gz") as tf:
            dm = [x for x in tf.getmembers()
                  if x.name.lstrip("./").endswith("PJ7_v3_Pre_CAC.pptx")]
            blob = tf.extractfile(dm[0]).read() if dm else b""
        packed_md5 = hashlib.md5(blob).hexdigest() if blob else ""
        ck("archived deck is byte-identical to audited deck",
           bool(blob) and packed_md5 == disk_md5,
           "%s vs %s" % (packed_md5[:12], disk_md5[:12]))
        # every v337 log / json must be carried, not just the named few
        n337 = len([m for m in members if "/v337_" in m or "v337_" in m])
        ck("archive carries the full v337 evidence family", n337 >= 40,
           n337)
        ck("archive carries ALL v337 blind/dev logs",
           sum(1 for m in members if m.startswith("logs/v337_")) >= 18,
           sum(1 for m in members if m.startswith("logs/v337_")))

    out = dict(
        kind="v3.37 FINAL DELIVERY GATE",
        script="scripts/252_v337_final_gate.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        files_modified=["06_pusht/v337_final_gate.json"],
        verdict=J(os.path.join(PDIR, "v337_rpr_verdict.json"))["verdict"],
        n_checks=len(CHECKS),
        n_pass=sum(c["ok"] for c in CHECKS),
        checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    bad = [c for c in CHECKS if not c["ok"]]
    print("V337 FINAL GATE %d / %d pass"
          % (out["n_pass"], out["n_checks"]))
    for c in bad:
        print("  FAIL", c["check"], c["detail"])
    print("wrote", OUT)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
