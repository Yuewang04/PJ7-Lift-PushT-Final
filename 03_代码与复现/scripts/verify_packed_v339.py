#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zero-episode verification of the DELIVERED v3.39 tarball (packed bytes only).

Checks, on the bytes actually packed into pj7_v321_final.tgz:
  * every manifest-tracked member md5 matches;
  * the packed 291 gate / 290 audit / 118 audit / 286 verdict are consistent;
  * the blind OFF/CVR counts are RECOMPUTED from the packed raw episode JSONs;
  * the packed deck has 50 slides, zero .svg placeholders, every footer /50,
    and slide49 (v3.39 CVR) embeds a real 300-DPI raster PNG;
  * the packed deck is byte-identical to the delivered on-disk deck;
  * the packed report / status / README publish §10.38 / §17 / v3.39;
  * the honest NEGATIVE mechanism-test result, the DEV hard cap and the
    unmodified CAL rule are all published, not glossed over.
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

    gate = loads(blob, "06_pusht/v339_final_gate.json")
    au = loads(blob, "06_pusht/v339_audit.json")
    fa = loads(blob, "06_pusht/v321_final_audit.json")
    ver = loads(blob, "06_pusht/v339_cvr_verdict.json")
    agate = loads(blob, "06_pusht/v339_stage2_gate.json")
    sel = loads(blob, "06_pusht/v339_dev_selection.json")
    act = loads(blob, "06_pusht/v339_activation.json")
    print("packed FINAL GATE   %d / %d  %s"
          % (gate["n_pass"], gate["n_checks"], gate["verdict"]))
    print("packed 290 audit    %d / %d" % (au["n_pass"], au["n_checks"]))
    print("packed 118 audit    %d / %d  all_pass=%s"
          % (fa["n_pass"], fa["n_checks"], fa["all_pass"]))
    print("packed verdict", ver["verdict"])
    assert gate["passed"] is True and gate["n_pass"] == gate["n_checks"]
    assert au["passed"] is True and au["n_pass"] == au["n_checks"]
    assert fa["all_pass"] and fa["n_pass"] == fa["n_checks"]
    assert agate["gate_pass"] is True and agate["blind_prior"] == 0
    assert any("predate the blind START" in c["check"] and c["ok"]
               for c in au["checks"]), "packed timeline proof missing"
    assert any("independently recomputed" in c["check"] and c["ok"]
               for c in au["checks"]), "packed DEV recomputation missing"
    assert "logs/v339_blind_start.txt" in blob, "blind START not packed"
    assert ver["verdict"] == gate["verdict"] == au["verdict"]
    assert ver["verdict"].startswith("TIER-3") or \
        ver["verdict"] == "TIER-2 PROSPECTIVE SUPPORT (5/5)"
    assert ver["unchanged"]["deployable_estimate"].startswith("45/60 = 75%")
    assert "p=0.012939" in ver["unchanged"]["tier1_seventh_block"]

    # ---- recompute the blind endpoint from the PACKED raw episode rows ----
    off_all, cvr_all = {}, {}
    for pool, lo in (("B1", 76000), ("B2", 77000)):
        o = loads(blob, "06_pusht/v339_%s_OFF_110.json" % pool)
        a = loads(blob, "06_pusht/v339_%s_CVR.json" % pool)
        orows = {int(r["seed"]): r for r in o["rows"]}
        arows = {int(r["seed"]): r for r in a["rows"]}
        assert set(orows) == set(arows) == set(range(lo, lo + 40))
        off_all.update(orows)
        cvr_all.update(arows)
    ok = sum(bool(r["success"]) for r in off_all.values())
    ak = sum(bool(r["success"]) for r in cvr_all.values())
    g = sum(1 for s in off_all
            if cvr_all[s]["success"] and not off_all[s]["success"])
    l = sum(1 for s in off_all
            if off_all[s]["success"] and not cvr_all[s]["success"])
    print("recomputed from packed raw rows: OFF %d/80 -> CVR %d/80 "
          "gained %d / lost %d / net %+d" % (ok, ak, g, l, g - l))
    assert ver["blind"]["off"] == ok and ver["blind"]["cvr"] == ak
    assert ver["blind"]["gained"] == g and ver["blind"]["lost"] == l
    assert ver["blind"]["net"] == g - l
    assert abs(ver["blind"]["delta"] - (ak - ok) / 80.0) < 1e-9

    # ---- honest compliance endpoints, NOT an effect ----------------------
    print("DEV hard cap active:", ver["dev_hard_cap_active"],
          "| no non-degrading arm:", sel["no_nondegrading_arm"])
    assert ver["dev_hard_cap_active"] == sel["no_nondegrading_arm"]
    assert ver["honesty"]["negative_results_published"] is True
    assert ver["honesty"]["no_calibration_set_tuning"] is True
    assert ver["honesty"]["cal_concern_disclosed_without_rule_change"] is True
    assert ver["honesty"]["blind_measured_exactly_once"] is True
    assert ver["honesty"]["no_number_or_tier_changed"] is True
    assert "NO calibration-phase correction" in act[
        "descriptive_cal_observation"]["note"]
    assert ver["changed_variable"]["preregistration_edited"] is False
    assert ver["mechanism_endpoint"]["activation_is_real"] is True
    assert ver["mechanism_endpoint"]["bit_identity"] is True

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
    assert nslides == 50 and not svg
    assert len(foot) >= 49 and all(x == 50 for x in foot if x >= 30)
    for pg in (48, 49):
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
    print("packed disclosure report/status/readme",
          "## 10.38 v3.39 CVR" in rep, "## 17. v3.39 CVR" in sta,
          "- v3.39 新增" in rdm)
    assert "## 10.38 v3.39 CVR" in rep and ver["verdict"] in rep
    assert "10.36.9" in rep and "不做任何校准期修正" in rep
    assert "## 17. v3.39 CVR" in sta
    assert "## 0. 一句话速答" in sta and "4/4" in sta
    assert "- v3.39 新增" in rdm
    assert "45/60 = 75%" in rep and "一字未改" in rep
    assert "已做完" in rep and "Tier 1" in rep
    con = blob["05_report/CONTRIBUTION.md"].decode("utf-8")
    chk = blob["05_report/SUBMISSION_CHECKLIST.md"].decode("utf-8")
    assert "## 版本一致性说明（v3.39 追加" in con and "50 页" in con
    assert "## 追加项 R22 · v3.39 CVR" in chk and ver["verdict"] in chk
    assert "不以流程完成冒充效果提升" in chk

    for f in ("05_report/fig_v3_v339_cvr.png", "05_report/ppt_cvr.png"):
        im = Image.open(io.BytesIO(blob[f]))
        dpi = float(im.info.get("dpi", (0, 0))[0])
        print("packed figure", f, im.size, dpi)
        assert im.size[0] >= 3000 and im.size[1] >= 1500
        assert abs(dpi - 300.0) < 0.5

    n339 = len([k for k in blob if "v339_" in k])
    print("packed v339 evidence files", n339)
    assert n339 >= 40

    print("PACKED V339 VERIFY PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
