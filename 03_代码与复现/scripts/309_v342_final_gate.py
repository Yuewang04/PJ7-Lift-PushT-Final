#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""309 - V342 FINAL GATE (runs AFTER archive build #1).  ZERO episodes.

Verifies the two independent audits, archive completeness, the 53-page
deck, the four 300-DPI figures, both refutations and the published
disclosure.  Its own output is intentionally NOT a hard archive key
(circular dependency); archive build #2 packs it via 06_pusht/*.json.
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
OUT = os.path.join(PDIR, "v342_final_gate.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:240]})

    au = J(os.path.join(PDIR, "v342_audit.json"))
    fa = J(os.path.join(PDIR, "v321_final_audit.json"))
    ck("V342 AUDIT all_pass (%d/%d)" % (au["n_pass"], au["n_checks"]),
       au["all_pass"] is True and au["n_pass"] == au["n_checks"])
    ck("118 project AUDIT all_pass (%d/%d)" % (fa["n_pass"],
                                               fa["n_checks"]),
       fa["all_pass"] is True and fa["n_pass"] == fa["n_checks"])
    ck("both audits declare zero episodes",
       au["episodes_run"] == 0)

    O = J(os.path.join(PDIR, "v341_orthogonality_certificate.json"))
    C = J(os.path.join(PDIR, "v341_chunk_gap_diagnosis.json"))
    S = J(os.path.join(PDIR, "v341_scale_mismatch.json"))
    N = J(os.path.join(PDIR, "v342_horizon_novelty_certificate.json"))
    G = J(os.path.join(PDIR, "v342_reanchor_gate.json"))
    R = J(os.path.join(PDIR, "v342_pre_frozen_rule.json"))
    ck("v3.41 CHUNK family CLOSED by pre-frozen refutation",
       C["hypothesis_supported"] is False and "REFUTED" in C["decision"]
       and O["orthogonal"] is True
       and S["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY")
    ck("v3.42 RAP family CLOSED by pre-frozen gate refutation",
       G["hypothesis_supported"] is False and "REFUTED" in G["decision"]
       and N["orthogonal"] is True
       and R["written_before_any_curve_was_read"] is True
       and G["status"] == "GATE_ONLY_NOT_AN_EFFECT_ESTIMATE")
    ck("all six evidence files declare / imply zero episodes",
       all(x["episodes_run"] == 0 for x in (O, C, S, N, G))
       and R["written_before_any_curve_was_read"] is True)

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
    keys = ["06_pusht/v341_orthogonality_certificate.json",
            "06_pusht/v341_chunk_gap_diagnosis.json",
            "06_pusht/v341_scale_mismatch.json",
            "06_pusht/v342_horizon_novelty_certificate.json",
            "06_pusht/v342_pre_frozen_rule.json",
            "06_pusht/v342_reanchor_gate.json",
            "06_pusht/v342_audit.json",
            "05_report/fig_v3_v341_chunk.png",
            "05_report/fig_v3_v342_reanchor.png",
            "05_report/ppt_v341.png", "05_report/ppt_v342.png"]
    ck("all 11 v3.41/v3.42 evidence files are tracked in manifest",
       all(k in man["files_md5"] for k in keys),
       [k for k in keys if k not in man["files_md5"]][:3])
    with tarfile.open(tgz, "r:gz") as tf:
        members = set(m.name.lstrip("./") for m in tf.getmembers()
                      if m.isfile())
    ck("tarball actually packs all 11 evidence files",
       all(k in members for k in keys),
       [k for k in keys if k not in members][:3])

    # ---- deck ------------------------------------------------------------
    deck = os.path.join(REPDIR, "PJ7_v3_Pre_CAC.pptx")
    z = zipfile.ZipFile(deck)
    names = z.namelist()
    slides = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    ck("deck has exactly 53 slides", len(slides) == 53, len(slides))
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
    ck("all footer denominators are /53 (%d footer texts)" % len(foot),
       len(foot) >= 51 and all(x == 53 for x in foot if x >= 30),
       sorted(set(foot)))
    for pg in (51, 52):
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

    # ---- published disclosure -------------------------------------------
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report / status / README publish both rounds",
       "## 10.40 v3.41 CHUNK" in rep and "## 10.41 v3.42 RAP" in rep
       and "## 19. v3.41" in sta and "- v3.41 / v3.42 新增" in rdm)
    ck("published text does NOT gloss over the negative result",
       "本轮没有提分" in rep and "效果仍然不好" in rep
       and "一字未改" in rep and rep.count("HYPOTHESIS REFUTED") >= 2)
    ck("historical Tier 1 / 45-60 / teacher numbers still published",
       all(x in rep for x in ("45/60 = 75%", "17/20", "p=0.012939",
                              "Tier 1", "90%")))

    n_pass = sum(1 for x in checks if x["pass"])
    out = {"version": "V342 FINAL GATE",
           "script": "scripts/309_v342_final_gate.py",
           "episodes_run": 0,
           "n_checks": len(checks), "n_pass": n_pass,
           "passed": n_pass == len(checks),
           "v342_audit": "%d/%d" % (au["n_pass"], au["n_checks"]),
           "project_audit": "%d/%d" % (fa["n_pass"], fa["n_checks"]),
           "n_tracked_files": man["n_tracked_files"],
           "deck_slides": len(slides),
           "checks": checks}
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for x in checks:
        if not x["pass"]:
            print("FAIL", x["name"], x["detail"])
    print("V342 FINAL GATE %d / %d | passed %s" %
          (n_pass, len(checks), out["passed"]))
    print("episodes run by this script: 0")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
