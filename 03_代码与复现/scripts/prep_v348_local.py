#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local sync of v3.48 CLC evidence from the remote into results/.

ZERO episodes.  This script is archived as evidence; it only downloads
already-produced artefacts and asserts their presence/row counts.
"""
import os
import sys
import glob
import json
import subprocess

KEY = "C:/Users/22245/.ssh/id_ed25519_ubuntu"
HOST = "hjadmin@100.103.100.58"
RROOT = "/personal/wy/13_PJ7_Lift_ACT"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(os.path.dirname(BASE), "results")
os.makedirs(RES, exist_ok=True)

PATTERNS = [
    "06_pusht/v348_*.json",
    "05_report/fig_v3_v348_clc.png",
    "05_report/fig_v3_v348_meta.png",
    "05_report/ppt_v348a.png",
    "05_report/ppt_v348b.png",
    "05_report/PJ7_FINAL_REPORT_v321.md",
    "05_report/FINAL_STATUS_v321.md",
    "05_report/README_v3.md",
    "pj7_v321_final.tgz",
]


def scp(remote):
    subprocess.check_call([
        "scp", "-i", KEY, "-o", "StrictHostKeyChecking=no",
        "%s:%s/%s" % (HOST, RROOT, remote), RES + os.sep])


def main():
    total = 0
    for pat in PATTERNS:
        scp(pat)
    for f in glob.glob(os.path.join(RES, "v348_*.json")):
        total += os.path.getsize(f)
    cores = [
        "v348_literature_certificate.json",
        "v348_bearing_diagnosis.json",
        "v348_clc_preregistration.json",
        "v348_runner_derivation.json",
        "v348_probe_verdict.json",
        "v348_stage2_gate.json",
        "v348_stage2_gate_rev0.json",
        "v348_gate_correction.json",
        "v348_prediction.json",
        "v348_meta_history.json",
        "v348_dev_descriptive.json",
        "v348_verdict.json",
        "v348_meta_final.json",
        "v348_audit.json",
        "v348_audit_rev0.json",
        "v348_audit_correction.json",
        "v348_figure_correction.json",
        "v348_figure_revision2.json",
        "v348_final_gate.json",
    ]
    missing = [c for c in cores
               if not os.path.isfile(os.path.join(RES, c))]
    assert not missing, ("missing core certificates", missing)
    for f in ("fig_v3_v348_clc.png", "fig_v3_v348_meta.png",
              "ppt_v348a.png", "ppt_v348b.png"):
        assert os.path.isfile(os.path.join(RES, f)), f
    # Every paired shard must carry exactly 10 rows.
    paired = sorted(glob.glob(os.path.join(
        RES, "v348_*_OFF_s*.json")) +
        glob.glob(os.path.join(RES, "v348_*_ON_s*.json")))
    bad = []
    for p in paired:
        try:
            d = json.load(open(p, encoding="utf-8"))
            if len(d["rows"]) != 10:
                bad.append((os.path.basename(p), len(d["rows"])))
        except Exception as e:
            bad.append((os.path.basename(p), str(e)))
    assert not bad, ("bad paired shards", bad)
    assert len(paired) >= 20, ("too few paired shards", len(paired))
    V = json.load(open(os.path.join(RES, "v348_verdict.json"),
                       encoding="utf-8"))
    print("PREP V348 OK: downloaded %d bytes" % total)
    print("paired shards %d x 10 rows OK | core certs %d | figures 4"
          % (len(paired), len(cores)))
    print("verdict", V["criteria"]["tier"],
          "| OFF %d/80 -> ON %d/80" % (V["primary"]["off_success"],
                                       V["primary"]["on_success"]))
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
