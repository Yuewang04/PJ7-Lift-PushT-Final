#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""prep_v349_local.py - sync v3.49 IBC evidence to the local results tree.

ZERO episodes (pure file transfer + read-only assertions).  Downloads all
06_pusht/v349_*.json, four 300 DPI figures, report/status/README and the
final tgz, then asserts core certificates, figure DPI and that every paired
shard has exactly 10 rows.
"""
import os
import re
import json
import glob
import subprocess
import hashlib
from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

CORE = [
    "v349_literature_certificate.json",
    "v349_bearing_diagnosis.json",
    "v349_orthogonality_certificate.json",
    "v349_ibc_preregistration.json",
    "v349_runner_derivation.json",
    "v349_probe_verdict.json",
    "v349_bit_identity_check.json",
    "v349_stage2_gate.json",
    "v349_prediction.json",
    "v349_meta_history.json",
    "v349_blind_started.json",
    "v349_dev_descriptive.json",
    "v349_verdict.json",
    "v349_meta_final.json",
    "v349_finalize.json",
    "v349_audit.json",
    "v349_final_gate.json",
]
FIGS = ["fig_v3_v349_ibc.png", "fig_v3_v349_meta.png",
        "ppt_v349a.png", "ppt_v349b.png"]


def scp(src, dst):
    subprocess.run(["scp", "-i", KEY, "-o", "StrictHostKeyChecking=no",
                    "%s:%s" % (REM, src), dst], check=True)


def main():
    os.makedirs(RES, exist_ok=True)
    print("=== V349 LOCAL PREP ===")
    scp("%s/06_pusht/v349_*.json" % RR, RES + "/")
    for f in FIGS:
        scp("%s/05_report/%s" % (RR, f), os.path.join(RES, f))
    for f in ("PJ7_FINAL_REPORT_v321.md", "FINAL_STATUS_v321.md",
              "README_v3.md"):
        scp("%s/05_report/%s" % (RR, f), os.path.join(RES, f))
    scp("%s/pj7_v321_final.tgz" % RR, os.path.join(RES,
                                                   "pj7_v321_final.tgz"))
    print("downloaded v349 certificates / 4 figures / docs / tgz")

    for c in CORE:
        p = os.path.join(RES, c)
        assert os.path.isfile(p), "missing core certificate " + c
        d = json.load(open(p, encoding="utf-8"))
        assert d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0, c
    print("core certificates", len(CORE), "all ZERO episodes")

    for f in FIGS:
        p = os.path.join(RES, f)
        assert os.path.isfile(p), "missing figure " + f
        im = Image.open(p)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5, f
        assert im.size[0] >= 3000, (f, im.size)
    print("4 figures all 300 DPI, width >= 3000 px")

    shards = [p for p in glob.glob(os.path.join(RES, "v349_*.json"))
              if re.fullmatch(r"v349_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json",
                              os.path.basename(p))]
    assert len(shards) == 40, "paired shard count %d" % len(shards)
    for p in shards:
        assert len(json.load(open(p, encoding="utf-8"))["rows"]) == 10, p
    print("paired shards", len(shards), "each exactly 10 rows")

    tgz = os.path.join(RES, "pj7_v321_final.tgz")
    print("tgz md5", hashlib.md5(open(tgz, "rb").read()).hexdigest())
    print("episodes_run_by_this_script: 0 | V349 LOCAL PREP OK")


if __name__ == "__main__":
    main()
