#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""224 - extend the archive with v3.36 hard-required keys.  ZERO episodes.

Idempotent.  The v3.36 audit (223) proves ordering from the DEV / blind /
calibration run logs and the zero-episode judge-conflict attribution, so all
such files are evidence and must travel with the archive.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v336_' not in t:
    pats_anchor = '"logs/v335_*.log", "logs/v335_*.txt",'
    assert pats_anchor in t, "v335 log PATS anchor missing"
    t = t.replace(pats_anchor,
                  pats_anchor + '\n    "logs/v336_*.log", '
                  '"logs/v336_*.txt",', 1)

if "V336_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.36 PAM: fourteenth registered mechanism-test class (all evidence retained)
V336_KEYS = [
    "06_pusht/v336_judge_conflict_diag.json",
    "06_pusht/v336_runner_derivation.json",
    "06_pusht/v336_bit_identity.json",
    "06_pusht/v336_activation.json",
    "06_pusht/v336_cal_off110.json",
    "06_pusht/v336_cal_pamoff.json",
    "06_pusht/v336_sanity_low.json",
    "06_pusht/v336_sanity_mid.json",
    "06_pusht/v336_sanity_high.json",
    "06_pusht/v336_pam_preregistration.json",
    "06_pusht/v336_dev_selection.json",
    "06_pusht/v336_selected_arm.txt",
    "06_pusht/v336_pam_verdict.json",
    "06_pusht/v336_audit.json",
    "05_report/fig_v3_v336_pam.png",
    "05_report/ppt_pam.png",
    "scripts/216_pusht_pam.py",           # derived runner itself
    "scripts/217_pusht_pam_cal_certs.py",
    "scripts/219b_v336_stage2_gate.py",
    "scripts/run_v336_cal.sh",
    "scripts/run_v336_dev.sh",
    "scripts/run_v336_blind.sh",
    "logs/v336_cal_done.txt",
    "logs/v336_dev_run.log",
    "logs/v336_dev_done.txt",
    "logs/v336_blind_run.log",
    "logs/v336_blind_done.txt",
    "logs/v336_blind_guard_reject_nohup.log",
    "logs/v336_blind_duplicate_launch.log",
]
for _i in range(214, 225):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V336_KEYS:
                V336_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "PAM_LOW", "PAM_MID", "PAM_HIGH"):
        V336_KEYS.append("06_pusht/v336_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "PAM"):
        V336_KEYS.append("06_pusht/v336_%s_%s.json" % (_pool, _arm))
KEYS += V336_KEYS
'''
    t = t.replace(anchor, block + anchor)

# v336_selected_arm.txt must appear EXACTLY twice: once in PATS (added by
# 222) and once in V336_KEYS.  Strip all stray duplicates, then re-declare
# in both authoritative places.
t = "".join(ln for ln in t.splitlines(keepends=True)
            if ln.strip() != '"06_pusht/v336_selected_arm.txt",')
kanchor = '    "06_pusht/v336_dev_selection.json",\n'
assert kanchor in t, "V336_KEYS anchor missing"
t = t.replace(kanchor,
              kanchor + '    "06_pusht/v336_selected_arm.txt",\n', 1)
pats_anchor = ('    "06_pusht/v335_selected_arm.txt",\n'
               '    "logs/v330_*.log"')
assert pats_anchor in t, "PATS selected_arm anchor missing"
t = t.replace(pats_anchor,
              '    "06_pusht/v335_selected_arm.txt",\n'
              '    "06_pusht/v336_selected_arm.txt",\n'
              '    "logs/v330_*.log"', 1)
assert t.count('"06_pusht/v336_selected_arm.txt",') == 2, \
    "v336_selected_arm.txt must be in PATS and V336_KEYS exactly"
assert t.count('"logs/v336_*.log", "logs/v336_*.txt",') == 1, \
    "v336 log PATS must appear exactly once"

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v336 keys; root/scripts identical")
print("episodes run by this script: 0")
