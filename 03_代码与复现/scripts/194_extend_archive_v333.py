#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""194 - extend the archive with v3.33 hard-required keys.  ZERO episodes.

Idempotent.  The v3.33 audit (193) proves ordering from the DEV / blind run
logs and the offline overshoot diagnosis, so all of those files are evidence
and must travel with the archive.  Every v3.33 deliverable becomes a
hard-required key so a partial archive fails loudly.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v333_' not in t:
    pats_anchor = '"logs/v332_*.log", "logs/v332_*.txt",'
    assert pats_anchor in t, "v332 log PATS anchor missing"
    t = t.replace(pats_anchor,
                  pats_anchor + '\n    "logs/v333_*.log", '
                  '"logs/v333_*.txt",', 1)

if "V333_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.33 JCAP: eleventh registered mechanism-test class (all evidence retained)
V333_KEYS = [
    "06_pusht/v333_overshoot_diagnosis.json",
    "06_pusht/v333_runner_derivation.json",
    "06_pusht/v333_bit_identity.json",
    "06_pusht/v333_smoke_off110.json",
    "06_pusht/v333_smoke_jcapoff.json",
    "06_pusht/v333_sanity_term.json",
    "06_pusht/v333_sanity_compile.json",
    "06_pusht/v333_sanity_early.json",
    "06_pusht/v333_sanity_compile4.json",
    "06_pusht/v333_jcap_preregistration.json",
    "06_pusht/v333_dev_selection.json",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v333_jcap_verdict.json",
    "06_pusht/v333_audit.json",
    "05_report/fig_v3_v333_jcap.png",
    "05_report/ppt_jcap.png",
    "scripts/185_pusht_jcap.py",          # derived runner itself
    "scripts/186_pusht_jcap_smoke.py",
    "scripts/run_v333_dev.sh",
    "scripts/run_v333_blind.sh",
    "logs/v333_dev_run.log",
    "logs/v333_blind_run.log",
    "logs/v333_dev_done.txt",
    "logs/v333_blind_done.txt",
    "logs/v333_sanity_term.log",
    "logs/v333_sanity_compile.log",
    "logs/v333_sanity_early.log",
    "logs/v333_sanity_compile4.log",
]
for _i in range(184, 195):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V333_KEYS.append(_g[0])
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "JCAP_TERM", "JCAP_COMPILE", "JCAP_EARLY"):
        V333_KEYS.append("06_pusht/v333_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "JCAP"):
        V333_KEYS.append("06_pusht/v333_%s_%s.json" % (_pool, _arm))
KEYS += V333_KEYS
'''
    t = t.replace(anchor, block + anchor)

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v333 keys; root/scripts identical")
print("episodes run by this script: 0")
