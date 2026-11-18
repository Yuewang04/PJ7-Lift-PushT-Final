#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""167 - extend the v3.21 final archive with v3.30 hard-required keys/logs.

Idempotent, ZERO episodes.  The v3.30 audit (166) uses the DEV / blind run
logs to prove that the frozen spec preceded every evaluation episode, so
those logs are evidence and must travel with the archive, not just live on
the remote host.  Also promotes every v3.30 deliverable to a hard-required
key so a partial archive fails loudly instead of silently shipping.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v330_*.log"' not in t:
    old = '    "06_pusht/v330_selected_tau.txt",\n'
    assert old in t, "v330 tau PATS anchor missing"
    t = t.replace(old, old +
                  '    "logs/v330_*.log", "logs/v330_*.txt",\n')

if "V330_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.30 AGP: two-stage registered mechanism test (all evidence retained)
V330_KEYS = [
    "06_pusht/v330_agp_preregistration.json",
    "06_pusht/v330_runner_derivation.json",
    "06_pusht/v330_calibration.json",
    "06_pusht/v330_dev_selection.json",
    "06_pusht/v330_selected_tau.txt",
    "06_pusht/v330_agp_verdict.json",
    "06_pusht/v330_audit.json",
    "05_report/fig_v3_v330_agp.png",
    "05_report/ppt_agp.png",
    "scripts/160_pusht_agp.py",          # derived runner itself
    "scripts/run_v330_dev.sh",
    "scripts/run_v330_blind.sh",
    "logs/v330_dev_run.log",
    "logs/v330_blind_run.log",
]
for _i in range(160, 168):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V330_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_AGP_OFF", "D1_TAU_LO", "D1_TAU_MID",
             "D1_TAU_HI", "D2_OFF_110", "D2_TAU_LO", "D2_TAU_MID",
             "D2_TAU_HI", "B1_OFF", "B1_AGP", "B2_OFF", "B2_AGP"):
    V330_KEYS.append("06_pusht/v330_%s.json" % _tag)
KEYS += V330_KEYS
'''
    t = t.replace(anchor, block + anchor)

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v330 keys + run logs; root/scripts identical")
print("episodes run by this script: 0")
