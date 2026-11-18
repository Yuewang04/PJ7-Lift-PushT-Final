#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zero-episode verification of the DELIVERED v3.40 tarball (packed bytes only).

Checks on the bytes actually packed into pj7_v321_final.tgz:
  * every manifest-tracked member md5 matches;
  * packed 297 audit / 298 gate / 118 audit are all pass;
  * packed diagnosis certificates independently say REFUTED and episodes_run=0;
  * packed deck has 51 slides, zero .svg, all footers /51, slide50 embeds a
    real 300-DPI raster PNG, and is byte-identical to the on-disk deck;
  * packed report / status / README publish 10.39 / 18 / v3.40;
  * the honest REFUTED conclusion, the zero-episode discipline and the
    unchanged Tier 1 / 45-60 numbers are all published, not glossed over.
"""
import hashlib
import io
import json
import os
import re
import tarfile
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote/results"
TGZ = os.path.join(ROOT, "pj7_v321_final.tgz")
DECK = os.path.join(ROOT, "PJ7_v3_Pre_CAC.pptx")


def md5b(b):
    return hashlib.md5(b).hexdigest()


def loads(blob, key):
    return json.loads(blob[key])


def main():
    with tarfile.open(TGZ, "r:gz") as tf:
        blob = {m.name.lstrip("./"): tf.extractfile(m).read()
                for m in tf.getmembers() if m.isfile()}
    print("packed members", len(blob))

    man = loads(blob, "06_pusht/v321_archive_manifest.json")
    bad = [k for k, h in man["files_md5"].items()
           if k not in blob or md5b(blob[k]) != h]
    print("manifest tracked", man["n_tracked_files"],
          "md5 mismatches", len(bad), bad[:3])
    assert not bad, "packed md5 mismatch: %s" % bad[:3]

    gate = loads(blob, "06_pusht/v340_final_gate.json")
    au = loads(blob, "06_pusht/v340_audit.json")
    fa = loads(blob, "06_pusht/v321_final_audit.json")
    diag = loads(blob, "06_pusht/v340_objective_gap_diagnosis.json")
    topo = loads(blob, "06_pusht/v340_failure_topology.json")
    print("packed FINAL GATE   %d / %d" % (gate["n_pass"], gate["n_checks"]))
    print("packed 297 audit    %d / %d  all_pass=%s"
          % (au["n_pass"], au["n_checks"], au["all_pass"]))
    print("packed 118 audit    %d / %d  all_pass=%s"
          % (fa["n_pass"], fa["n_checks"], fa["all_pass"]))
    print("packed diagnosis    ", diag["decision"])
    assert gate["passed"] is True and gate["n_pass"] == gate["n_checks"]
    assert au["all_pass"] is True and au["n_pass"] == au["n_checks"]
    assert fa["all_pass"] and fa["n_pass"] == fa["n_checks"]
    assert diag["hypothesis_supported"] is False
    assert "REFUTED" in diag["decision"]
    assert diag["episodes_run"] == 0 and topo["episodes_run"] == 0
    assert au["episodes_run"] == 0
    assert topo["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY"
    assert any("recomputes to REFUTED" in c["name"] and c["pass"]
               for c in au["checks"]), "packed independent recompute missing"
    assert any("NO v3.40 CAL/DEV/blind" in c["name"] and c["pass"]
               for c in au["checks"]), "packed discipline proof missing"
    # no episode-block artefacts may appear in the tarball at all
    forbidden = [k for k in blob
                 if re.search(r"v340_(cal|dev|blind|.*verdict|.*prereg|"
                              r".*selected_arm|.*runner|.*derivation)", k)]
    assert not forbidden, "packed v3.40 episode artefacts: %s" % forbidden[:5]

    # ---- deck ------------------------------------------------------------
    d = blob["05_report/PJ7_v3_Pre_CAC.pptx"]
    disk = open(DECK, "rb").read()
    print("packed deck == on-disk deck", md5b(d) == md5b(disk))
    assert md5b(d) == md5b(disk)

    z = zipfile.ZipFile(io.BytesIO(d))
    names = z.namelist()
    nset = set(names)
    nslides = len([n for n in names
                   if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    svg = [t for n in names
           if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
           for t in re.findall(r'Target="([^"]+)"',
                               z.read(n).decode("utf-8", "ignore"))
           if "media/" in t and t.lower().endswith(".svg")]
    foot = []
    for n in names:
        if not re.fullmatch(r"ppt/slides/slide\d+\.xml", n):
            continue
        for x in re.findall(r"<a:t>(.*?)</a:t>",
                            z.read(n).decode("utf-8", "ignore"), re.S):
            x = x.strip()
            if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                foot.append(int(x.split("/")[-1].strip()))
    print("packed deck slides", nslides, "svg placeholders", svg,
          "footer denominators", sorted(set(foot)), "count", len(foot))
    assert nslides == 51 and not svg
    assert len(foot) >= 50 and all(x == 51 for x in foot if x >= 30)
    for pg in (49, 50):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgt = [t for t in re.findall(
            r'Target="([^"]+)"', z.read(rel).decode("utf-8", "ignore"))
            if "media/" in t]
        assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
        entry = "ppt/slides/" + tgt[0]
        assert entry in nset
        raw = z.read(entry)
        im = Image.open(io.BytesIO(raw))
        print("packed slide%d" % pg, tgt, "size", im.size,
              "dpi", im.info.get("dpi"), "bytes", len(raw))
        assert raw[:8] == b"\x89PNG\r\n\x1a\n"
        assert im.size[0] >= 3000 and im.size[1] >= 1500
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5

    # ---- published disclosure -------------------------------------------
    rep = blob["05_report/PJ7_FINAL_REPORT_v321.md"].decode("utf-8")
    sta = blob["05_report/FINAL_STATUS_v321.md"].decode("utf-8")
    rdm = blob["05_report/README_v3.md"].decode("utf-8")
    con = blob["05_report/CONTRIBUTION.md"].decode("utf-8")
    print("packed disclosure report/status/readme",
          "## 10.39 v3.40 OBJ" in rep, "## 18. v3.40" in sta,
          "- v3.40 新增" in rdm)
    assert "## 10.39 v3.40 OBJ" in rep
    assert "HYPOTHESIS REFUTED" in rep and "假设族关闭" in rep
    assert "episodes_run = 0" in rep and "不可直接比较" in rep
    assert "不声称" in rep and "phi[2]" in rep
    assert "## 18. v3.40" in sta
    assert "## 0. 一句话速答" in sta and "4/4" in sta
    assert "- v3.40 新增" in rdm
    assert "## 版本一致性说明（v3.40 追加" in con and "51 页" in con
    assert "45/60 = 75%" in rep and "一字未改" in rep
    assert "17/20" in rep and "p=0.012939" in rep and "Tier 1" in rep
    assert "已做完" in rep

    for f in ("05_report/fig_v3_v340_objective.png",
              "05_report/ppt_v340.png"):
        im = Image.open(io.BytesIO(blob[f]))
        dpi = float(im.info.get("dpi", (0, 0))[0])
        print("packed figure", f, im.size, dpi)
        assert im.size[0] >= 3000 and im.size[1] >= 1500
        assert abs(dpi - 300.0) < 0.5

    n340 = len([k for k in blob if "v340_" in k])
    print("packed v340 evidence files", n340)
    assert n340 >= 10

    print("PACKED V340 VERIFY PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
