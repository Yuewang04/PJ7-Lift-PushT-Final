#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""298 - v3.40 OBJ FINAL DELIVERY GATE.  Zero episodes; strict additive checks."""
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
OUT = os.path.join(PDIR, "v340_final_gate.json")
CK = []


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def T(p):
    return open(p, encoding="utf-8").read()


def md5(b):
    return hashlib.md5(b).hexdigest()


def ck(name, cond, detail=""):
    CK.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def png_info(raw):
    im = Image.open(io.BytesIO(raw))
    return im.size, im.info.get("dpi"), raw[:8] == b"\x89PNG\r\n\x1a\n"


def main():
    aud = J(os.path.join(PDIR, "v340_audit.json"))
    diag = J(os.path.join(PDIR, "v340_objective_gap_diagnosis.json"))
    topo = J(os.path.join(PDIR, "v340_failure_topology.json"))
    man = J(os.path.join(PDIR, "v321_archive_manifest.json"))
    ck("V340 AUDIT passed", aud["all_pass"] is True,
       "%d/%d" % (aud["n_pass"], aud["n_checks"]))
    ck("audit independently recomputed the full-length refutation",
       any("recomputes to REFUTED" in c["name"] and c["pass"]
           for c in aud["checks"]))
    ck("audit proves no episode block was opened",
       any("NO v3.40 CAL/DEV/blind" in c["name"] and c["pass"]
           for c in aud["checks"]))
    ck("published decision is REFUTED", diag["hypothesis_supported"] is False
       and "REFUTED" in diag["decision"], diag["decision"])
    ck("zero episodes certificates", diag["episodes_run"] == 0
       and topo["episodes_run"] == 0 and aud["episodes_run"] == 0)
    ck("exploratory topology does not overturn the refutation",
       topo["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY"
       and "REFUTED" in topo["parent_certificate"]["decision"])

    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report §10.39 present", "## 10.39 v3.40 OBJ" in rep)
    ck("report publishes the refutation",
       "HYPOTHESIS REFUTED" in rep and "假设族关闭" in rep)
    ck("report publishes zero-episode discipline",
       "episodes_run = 0" in rep and "不开启 v3.40" in rep)
    ck("report publishes external migration caveat", "不可直接比较" in rep)
    ck("report discloses the 297 audit-precision fix",
       "10.39.11" in rep and "自指假阳性" in rep and "AST" in rep)
    ck("report keeps historical main effect",
       "45/60 = 75%" in rep and "17/20" in rep and "Tier 1" in rep)
    ck("status §18 present", "## 18. v3.40" in sta)
    ck("status §0 quick answer intact", "## 0. 一句话速答" in sta)
    ck("README v3.40 bullet present", "- v3.40 新增" in rdm)
    ck("118 expects 51 pages",
       "EXPECTED_SLIDES = 51" in T(os.path.join(SDIR, "118_final_audit.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("both archive copies declare 51-page deck and OBJ",
       all("51-page deck" in T(p) and "ASR/PAM/RPR/PCD/CVR/OBJ)" in T(p)
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))
    ck("root/scripts archive copies byte-identical",
       arch == T(os.path.join(SDIR, "make_v321_archive.py")))
    ck("archive declares V340_KEYS", "V340_KEYS" in arch)
    ck("archive requires v340 logs glob", "logs/v340_*.log" in arch)

    # ---- 300 DPI figures -------------------------------------------------
    for f in ("fig_v3_v340_objective.png", "ppt_v340.png"):
        p = os.path.join(RDIR, f)
        ok = os.path.isfile(p)
        if ok:
            raw = open(p, "rb").read()
            size, dpi, magic = png_info(raw)
            ck("%s is a real 300 DPI PNG" % f,
               magic and dpi and all(abs(d - 300) < 1 for d in dpi),
               "%s %s bytes %d" % (size, dpi, len(raw)))
        else:
            ck("%s is a real 300 DPI PNG" % f, False, "MISSING")
    ck("PPT PNG asset is present in deck source assets dir",
       os.path.isfile(os.path.join(ROOT, "PJ7_v3_Pre", "assets",
                                   "ppt_v340.png"))
       or os.path.isfile(os.path.join(RDIR, "ppt_v340.png")))

    # ---- 51-page deck ----------------------------------------------------
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    raw_deck = open(deck, "rb").read()
    z = zipfile.ZipFile(io.BytesIO(raw_deck))
    names = z.namelist()
    slides = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    ck("deck has exactly 51 slides", len(slides) == 51, len(slides))
    svg = []
    for rn in names:
        if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
            for t in re.findall(r'Target="([^"]+)"',
                                z.read(rn).decode("utf-8", "ignore")):
                if "media/" in t and t.lower().endswith(".svg"):
                    svg.append((rn, t))
    ck("deck has NO SVG image placeholders", len(svg) == 0, svg[:3])
    rel = "ppt/slides/_rels/slide50.xml.rels"
    tg = [t for t in re.findall(r'Target="([^"]+)"',
                                z.read(rel).decode("utf-8", "ignore"))
          if "media/" in t]
    ck("slide50 embeds exactly one raster PNG",
       len(tg) == 1 and tg[0].lower().endswith(".png"), tg)
    if len(tg) == 1 and tg[0].lower().endswith(".png"):
        praw = z.read("ppt/slides/" + tg[0])
        size, dpi, magic = png_info(praw)
        ck("slide50 PNG is real 300 DPI",
           magic and dpi and all(abs(d - 300) < 1 for d in dpi),
           "%s %s" % (size, dpi))
    else:
        ck("slide50 PNG is real 300 DPI", False, "no PNG")
    foot, odd = [], []
    for n in slides:
        for x in re.findall(r"<a:t>(.*?)</a:t>",
                            z.read(n).decode("utf-8", "ignore"), re.S):
            x = x.strip()
            if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                den = int(x.split("/")[-1].strip())
                if den >= 30:
                    foot.append(x)
                    if den != 51:
                        odd.append((n, x))
    ck("every footer is / 51", len(foot) >= 50 and not odd,
       "footers=%d" % len(foot))
    ck("deck md5 recorded", len(md5(raw_deck)) == 32, md5(raw_deck))

    # ---- archive ---------------------------------------------------------
    need = ["06_pusht/v340_objective_gap_diagnosis.json",
            "06_pusht/v340_failure_topology.json",
            "06_pusht/v340_audit.json",
            "05_report/fig_v3_v340_objective.png",
            "05_report/ppt_v340.png",
            "05_report/PJ7_FINAL_REPORT_v321.md",
            "05_report/FINAL_STATUS_v321.md",
            "05_report/README_v3.md",
            "scripts/293_v340_objective_gap.py",
            "scripts/293b_v340_failure_topology.py",
            "scripts/294_v340_figure.py",
            "scripts/295_v340_finalize.py",
            "scripts/296_v340_archive.py",
            "scripts/297_v340_audit.py",
            "scripts/299_v340_audit_precision_note.py"]
    md5map = man.get("files_md5", {})
    ck("archive manifest tracks >= 1200 files",
       man.get("n_tracked_files", 0) >= 1200
       and len(md5map) == man["n_tracked_files"],
       "%s / %d" % (man.get("n_tracked_files"), len(md5map)))
    bad = []
    for k in need:
        p = os.path.join(ROOT, k)
        if k not in md5map:
            bad.append((k, "not tracked"))
        elif not os.path.isfile(p) or md5(open(p, "rb").read()) != md5map[k]:
            bad.append((k, "md5 mismatch"))
    ck("all 15 critical v3.40 artefacts md5-tracked in manifest",
       not bad, bad[:3])
    tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
    ck("final tgz exists", os.path.isfile(tgz),
       os.path.getsize(tgz) if os.path.isfile(tgz) else "MISSING")
    with tarfile.open(tgz, "r:gz") as tf:
        packed = set(n.lstrip("./") for n in tf.getnames())
        miss = [k for k in need if k not in packed]
        ck("all 15 critical v3.40 artefacts packed", not miss, miss)
        dm = [x for x in tf.getmembers()
              if x.name.lstrip("./").endswith("PJ7_v3_Pre_CAC.pptx")]
        blob = tf.extractfile(dm[0]).read() if dm else b""
        ck("archived deck is byte-identical to audited deck",
           bool(blob) and md5(blob) == md5(raw_deck),
           "%s vs %s" % (md5(blob)[:12], md5(raw_deck)[:12]))
        n340 = sum(1 for m in packed if "v340_" in m)
        ck("archive carries the full v340 evidence family", n340 >= 10, n340)

    n_pass = sum(c["ok"] for c in CK)
    out = dict(kind="V340 FINAL GATE",
               script="scripts/298_v340_final_gate.py",
               episodes_run_by_this_script=0,
               n_checks=len(CK), n_pass=n_pass,
               passed=(n_pass == len(CK)),
               deck_md5=md5(raw_deck),
               verdict="HYPOTHESIS REFUTED / zero episodes / family CLOSED",
               checks=CK)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("V340 FINAL GATE %d / %d pass" % (n_pass, len(CK)))
    for c in CK:
        if not c["ok"]:
            print("  FAIL", c["check"], c["detail"])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
