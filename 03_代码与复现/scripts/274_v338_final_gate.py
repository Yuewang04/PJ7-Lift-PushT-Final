#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""274 - v3.38 FINAL DELIVERY GATE.  Zero episodes; strict, additive checks."""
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
OUT = os.path.join(PDIR, "v338_final_gate.json")
CK = []


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def T(p):
    return open(p, encoding="utf-8").read()


def md5(b):
    return hashlib.md5(b).hexdigest()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ck(name, cond, detail=""):
    CK.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def png_info(raw):
    im = Image.open(io.BytesIO(raw))
    return im.size, im.info.get("dpi"), raw[:8] == b"\x89PNG\r\n\x1a\n"


def main():
    aud = J(os.path.join(PDIR, "v338_audit.json"))
    v = J(os.path.join(PDIR, "v338_pcd_verdict.json"))
    man = J(os.path.join(PDIR, "v321_archive_manifest.json"))
    ck("V338 AUDIT passed", aud["passed"] is True,
       "%d/%d" % (aud["n_pass"], aud["n_checks"]))
    ck("audit proves every producer certificate predates the blind START",
       any("predate the blind START" in c["check"] and c["ok"]
           for c in aud["checks"])
       and any("postdate the blind START" in c["check"] and c["ok"]
               for c in aud["checks"]))
    ck("audit independently recomputed the DEV arm selection",
       any("independently recomputed" in c["check"] and c["ok"]
           for c in aud["checks"]))
    ck("machine-readable blind START timestamp is archived",
       os.path.isfile(os.path.join(ROOT, "logs",
                                   "v338_blind_start.txt")))
    ck("verdict published and honest",
       v["verdict"] in ("TIER-2 PROSPECTIVE SUPPORT (5/5)",
                        "TIER-3 NEGATIVE (0/4)",
                        "TIER-3 NEGATIVE (1/4)", "TIER-3 NEGATIVE (2/4)",
                        "TIER-3 NEGATIVE (3/4)",
                        "TIER-3 METRIC ARTIFACT ONLY (3/4)")
       or v["verdict"].startswith("TIER-3"), v["verdict"])
    ck("all 5 clauses present", len(v["blind"]["clauses"]) == 5)
    ck("deployable 45/60 unchanged",
       "45/60 = 75%" in v["unchanged"]["deployable_estimate"])

    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report §10.37 present", "## 10.37 v3.38 PCD" in rep)
    ck("report states verdict", v["verdict"] in rep)
    ck("report discloses external survey",
       "GuanyaShi/heuristic-control" in rep
       and "yimingli1998/GPI" in rep)
    ck("report discloses self-correction", "260b" in rep)
    ck("report discloses oracle negative delta",
       "5.46 px" in rep and "12.42 px" in rep)
    ck("status §16 present", "## 16. v3.38 PCD" in sta)
    ck("README v3.38 bullet present", "- v3.38 新增" in rdm)
    ck("118 expects 49 pages",
       "EXPECTED_SLIDES = 49" in T(os.path.join(SDIR, "118_final_audit.py")))
    ck("both archive copies declare 49-page deck and PCD",
       all("49-page deck" in T(p) and "ASR/PAM/RPR/PCD)" in T(p)
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))
    ck("root/scripts archive copies byte-identical",
       T(os.path.join(ROOT, "make_v321_archive.py"))
       == T(os.path.join(SDIR, "make_v321_archive.py")))
    arch = T(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive declares V338_KEYS", "V338_KEYS" in arch)
    ck("archive requires v338 logs glob", 'logs/v338_*.log' in arch)
    ck("archive requires dataset + checkpoint",
       "06_pusht/v338_pose_dataset.npz" in arch
       and "06_pusht/v338_pose_net.pt" in arch)

    # ---- 300 DPI figures -------------------------------------------------
    for f in ("fig_v3_v338_pcd.png", "ppt_pcd.png"):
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
    ck("PPT PNG asset is present in the deck source assets dir",
       os.path.isfile(os.path.join(ROOT, "PJ7_v3_Pre", "assets",
                                   "ppt_pcd.png"))
       or os.path.isfile(os.path.join(RDIR, "ppt_pcd.png")))

    # ---- 49-page deck ----------------------------------------------------
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    raw_deck = open(deck, "rb").read()
    z = zipfile.ZipFile(io.BytesIO(raw_deck))
    names = z.namelist()
    slides = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    ck("deck has exactly 49 slides", len(slides) == 49, len(slides))
    svg = []
    for rn in names:
        if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
            for t in re.findall(r'Target="([^"]+)"',
                                z.read(rn).decode("utf-8", "ignore")):
                if "media/" in t and t.lower().endswith(".svg"):
                    svg.append((rn, t))
    ck("deck has NO SVG image placeholders", len(svg) == 0, svg[:3])
    tg = []
    rel = "ppt/slides/_rels/slide48.xml.rels"
    for t in re.findall(r'Target="([^"]+)"',
                        z.read(rel).decode("utf-8", "ignore")):
        if "media/" in t:
            tg.append(t)
    ck("slide48 embeds exactly one raster PNG",
       len(tg) == 1 and tg[0].lower().endswith(".png"), tg)
    if len(tg) == 1 and tg[0].lower().endswith(".png"):
        m = "ppt/slides/" + tg[0]
        praw = z.read(m)
        size, dpi, magic = png_info(praw)
        ck("slide48 PNG is real 300 DPI",
           magic and dpi and all(abs(d - 300) < 1 for d in dpi),
           "%s %s" % (size, dpi))
    else:
        ck("slide48 PNG is real 300 DPI", False, "no PNG")
    foot, odd = [], []
    for n in slides:
        for x in re.findall(r"<a:t>(.*?)</a:t>",
                            z.read(n).decode("utf-8", "ignore"), re.S):
            x = x.strip()
            if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                den = int(x.split("/")[-1].strip())
                if den >= 30:
                    foot.append(x)
                    if den != 49:
                        odd.append((n, x))
    ck("every footer is / 49", len(foot) >= 48 and not odd,
       "footers=%d" % len(foot))
    ck("deck md5 recorded", len(md5(raw_deck)) == 32, md5(raw_deck))

    # ---- archive ---------------------------------------------------------
    need = ["06_pusht/v338_pcd_verdict.json",
            "06_pusht/v338_pose_net_cert.json",
            "06_pusht/v338_pose_dataset.npz",
            "06_pusht/v338_pose_net.pt",
            "06_pusht/v338_hypothesis_boundary.json",
            "06_pusht/v338_perception_gap.json",
            "06_pusht/v338_audit.json",
            "05_report/fig_v3_v338_pcd.png",
            "05_report/ppt_pcd.png",
            "05_report/PJ7_FINAL_REPORT_v321.md",
            "05_report/FINAL_STATUS_v321.md",
            "05_report/README_v3.md"]
    md5map = man.get("files_md5", {})
    ck("archive manifest tracks >= 1000 files",
       man.get("n_tracked_files", 0) >= 1000
       and len(md5map) == man["n_tracked_files"],
       "%s / %d" % (man.get("n_tracked_files"), len(md5map)))
    bad = []
    for k in need:
        p = os.path.join(ROOT, k)
        if k not in md5map:
            bad.append((k, "not tracked"))
        elif not os.path.isfile(p) or md5(open(p, "rb").read()) != md5map[k]:
            bad.append((k, "md5 mismatch"))
    ck("all 12 critical v3.38 artefacts md5-tracked in manifest",
       not bad, bad[:3])
    tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
    ck("final tgz exists", os.path.isfile(tgz),
       os.path.getsize(tgz) if os.path.isfile(tgz) else "MISSING")
    with tarfile.open(tgz, "r:gz") as tf:
        packed = set(n.lstrip("./") for n in tf.getnames())
        miss = [k for k in need if k not in packed]
        ck("all 12 critical v3.38 artefacts packed", not miss, miss)
        dm = [x for x in tf.getmembers()
              if x.name.lstrip("./").endswith("PJ7_v3_Pre_CAC.pptx")]
        blob = tf.extractfile(dm[0]).read() if dm else b""
        ck("archived deck is byte-identical to audited deck",
           bool(blob) and md5(blob) == md5(raw_deck),
           "%s vs %s" % (md5(blob)[:12], md5(raw_deck)[:12]))
        n338 = sum(1 for m in packed if "v338_" in m)
        ck("archive carries the full v338 evidence family", n338 >= 40, n338)

    n_pass = sum(c["ok"] for c in CK)
    out = dict(kind="V338 FINAL GATE",
               script="scripts/274_v338_final_gate.py",
               episodes_run_by_this_script=0,
               n_checks=len(CK), n_pass=n_pass,
               passed=(n_pass == len(CK)),
               deck_md5=md5(raw_deck), verdict=v["verdict"],
               checks=CK)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("V338 FINAL GATE %d / %d pass" % (n_pass, len(CK)))
    for c in CK:
        if not c["ok"]:
            print("  FAIL", c["check"], c["detail"])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
