#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 local sync preparation. ZERO episodes. Read-only w.r.t. results."""
import glob
import json
import os
import re
import subprocess
import sys
from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"
SCP = ["scp", "-i", KEY, "-o", "StrictHostKeyChecking=no"]

CORE = [
    "v350_external_sources_manifest.json",
    "v350_external_sources_certificate.json",
    "v350_bearing_diagnosis.json",
    "v350_orthogonality_certificate.json",
    "v350_tca_preregistration.json",
    "v350_runner_derivation.json",
    "v350_probe_verdict.json",
    "v350_preverdict_fix_incident.json",
    "v350_bit_identity_check.json",
    "v350_stage2_gate.json",
    "v350_prediction.json",
    "v350_meta_history.json",
    "v350_blind_started.json",
    "v350_dev_descriptive.json",
    "v350_verdict.json",
    "v350_meta_final.json",
    "v350_finalize.json",
    "v350_audit.json",
    "v350_final_gate.json",
    "v350_postverdict_figure_fix.json",
    "v350_closure_structural_fix.json",
]
FIGS = ["fig_v3_v350_tca.png", "fig_v3_v350_meta.png",
        "ppt_v350a.png", "ppt_v350b.png"]
DOCS = ["PJ7_FINAL_REPORT_v321.md", "FINAL_STATUS_v321.md",
        "README_v3.md"]


def run(args):
    r = subprocess.run(args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("FAILED %s\n%s" % (args, (r.stdout or "") +
                                              (r.stderr or "")))
    return r.stdout


def main():
    os.makedirs(RES, exist_ok=True)
    run(SCP + ["%s:%s/06_pusht/v350_*.json" % (REM, RR), RES])
    for f in FIGS:
        run(SCP + ["%s:%s/05_report/%s" % (REM, RR, f),
                   os.path.join(RES, f)])
    for f in DOCS:
        run(SCP + ["%s:%s/05_report/%s" % (REM, RR, f),
                   os.path.join(RES, f)])
    for c in CORE:
        p = os.path.join(RES, c)
        assert os.path.isfile(p), "missing certificate " + c
        d = json.load(open(p, encoding="utf-8"))
        if isinstance(d, list):
            # v350_external_sources_manifest.json is a hash list, not a
            # certificate dict; it declares no episodes by construction.
            assert c == "v350_external_sources_manifest.json" and len(d) == 28
            continue
        assert d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0, c
    for f in FIGS:
        im = Image.open(os.path.join(RES, f))
        dpi = im.info.get("dpi", (0, 0))
        assert abs(float(dpi[0]) - 300.0) < 0.5, (f, dpi)
    shards = [f for f in glob.glob(os.path.join(RES, "v350_*_s*.json"))
              if re.fullmatch(r"v350_(CAL|D[12]|B[12])_(OFF|ON)_s\d+\.json",
                              os.path.basename(f))]
    assert len(shards) == 40, "local shards %d" % len(shards)
    for f in shards:
        assert len(json.load(open(f, encoding="utf-8"))["rows"]) == 10, f
    rep = open(os.path.join(RES, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    assert "## 10.49 v3.50 TCA" in rep
    print("PREP V350 OK | %d core certificates | %d figures 300 DPI | "
          "%d paired shards x 10 rows | %d v350 json files"
          % (len(CORE), len(FIGS), len(shards),
             len(glob.glob(os.path.join(RES, "v350_*.json")))))
    print("episodes_run 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
