#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""183 - extend the archive with v3.32 hard-required keys.  ZERO episodes.

Idempotent.  The v3.32 audit (182) proves ordering from the DEV / blind run
logs and the offline perception diagnostic, so those files are evidence and
must travel with the archive.  Every v3.32 deliverable becomes a
hard-required key so a partial archive fails loudly.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v332_' not in t:
    pats_anchor = '"logs/v331_*.log", "logs/v331_*.txt",'
    assert pats_anchor in t, "v331 log PATS anchor missing"
    t = t.replace(pats_anchor,
                  pats_anchor + '\n    "logs/v332_*.log", '
                  '"logs/v332_*.txt",', 1)

if "V332_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.32 TIP: tenth registered mechanism-test class (all evidence retained)
V332_KEYS = [
    "06_pusht/v332_tip_preregistration.json",
    "06_pusht/v332_runner_derivation.json",
    "06_pusht/v332_perception_diagnostic.json",
    "06_pusht/v332_smoke_off110.json",
    "06_pusht/v332_smoke_tipoff.json",
    "06_pusht/v332_dev_selection.json",
    "06_pusht/v332_selected_arm.txt",
    "06_pusht/v332_tip_verdict.json",
    "06_pusht/v332_audit.json",
    "05_report/fig_v3_v332_tip.png",
    "05_report/ppt_tip.png",
    "scripts/176_pusht_tip.py",           # derived runner itself
    "scripts/diag_v332_perception.py",
    "scripts/run_v332_dev.sh",
    "scripts/run_v332_blind.sh",
    "logs/v332_dev_run.log",
    "logs/v332_blind_run.log",
    "logs/v332_dev_done.txt",
    "logs/v332_blind_done.txt",
]
for _i in range(176, 184):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V332_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_TIP_OFF", "D1_TIP_FLIP", "D1_TIP_ANGLE",
             "D1_TIP_FULL", "D2_OFF_110", "D2_TIP_FLIP", "D2_TIP_ANGLE",
             "D2_TIP_FULL", "B1_OFF_110", "B1_TIP", "B2_OFF_110", "B2_TIP"):
    V332_KEYS.append("06_pusht/v332_%s.json" % _tag)
KEYS += V332_KEYS
'''
    t = t.replace(anchor, block + anchor)

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v332 keys; root/scripts identical")
print("episodes run by this script: 0")
