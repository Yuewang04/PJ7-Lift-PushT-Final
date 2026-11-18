#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""175 - extend the archive with v3.31 hard-required keys.  ZERO episodes.

Idempotent.  The v3.31 audit (174) proves ordering from the DEV / blind run
logs, so those logs are evidence and must travel with the archive.  Every
v3.31 deliverable is promoted to a hard-required key so a partial archive
fails loudly instead of silently shipping.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if "V331_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.31 PPRS: ninth registered mechanism-test class (all evidence retained)
V331_KEYS = [
    "06_pusht/v331_pprs_preregistration.json",
    "06_pusht/v331_runner_derivation.json",
    "06_pusht/v331_calibration.json",
    "06_pusht/v331_calib_raw.json",
    "06_pusht/v331_dev_selection.json",
    "06_pusht/v331_selected_arm.txt",
    "06_pusht/v331_pprs_verdict.json",
    "06_pusht/v331_audit.json",
    "05_report/fig_v3_v331_pprs.png",
    "05_report/ppt_pprs.png",
    "scripts/168_pusht_pprs.py",          # derived runner itself
    "scripts/run_v331_dev.sh",
    "scripts/run_v331_blind.sh",
    "logs/v331_dev_run.log",
    "logs/v331_blind_run.log",
]
for _i in range(168, 176):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V331_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_PPRS_OFF", "D1_PPRS_LO", "D1_PPRS_MID",
             "D1_PPRS_HI", "D2_OFF_110", "D2_PPRS_LO", "D2_PPRS_MID",
             "D2_PPRS_HI", "B1_OFF", "B1_PPRS", "B2_OFF", "B2_PPRS"):
    V331_KEYS.append("06_pusht/v331_%s.json" % _tag)
KEYS += V331_KEYS
'''
    t = t.replace(anchor, block + anchor)

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v331 keys; root/scripts identical")
print("episodes run by this script: 0")
