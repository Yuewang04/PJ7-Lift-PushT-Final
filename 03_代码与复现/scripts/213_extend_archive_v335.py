#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""213 - extend the archive with v3.35 hard-required keys.  ZERO episodes.

Idempotent.  The v3.35 audit (212) proves ordering from the DEV / blind /
calibration run logs and the zero-episode failure attribution, so all such
files are evidence and must travel with the archive.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v335_' not in t:
    pats_anchor = '"logs/v334_*.log", "logs/v334_*.txt",'
    assert pats_anchor in t, "v334 log PATS anchor missing"
    t = t.replace(pats_anchor,
                  pats_anchor + '\n    "logs/v335_*.log", '
                  '"logs/v335_*.txt",', 1)

if "V335_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.35 ASR: thirteenth registered mechanism-test class (all evidence retained)
V335_KEYS = [
    "06_pusht/v335_failure_attribution.json",
    "06_pusht/v335_runner_derivation.json",
    "06_pusht/v335_bit_identity.json",
    "06_pusht/v335_activation.json",
    "06_pusht/v335_cal_off110.json",
    "06_pusht/v335_cal_asroff.json",
    "06_pusht/v335_sanity_fine.json",
    "06_pusht/v335_sanity_ladder.json",
    "06_pusht/v335_sanity_adapt.json",
    "06_pusht/v335_asr_preregistration.json",
    "06_pusht/v335_dev_selection.json",
    "06_pusht/v335_selected_arm.txt",
    "06_pusht/v335_asr_verdict.json",
    "06_pusht/v335_audit.json",
    "05_report/fig_v3_v335_asr.png",
    "05_report/ppt_asr.png",
    "scripts/205_pusht_asr.py",           # derived runner itself
    "scripts/206_pusht_asr_activation.py",
    "scripts/run_v335_cal.sh",
    "scripts/run_v335_dev.sh",
    "scripts/run_v335_blind.sh",
    "logs/v335_cal_done.txt",
    "logs/v335_dev_run.log",
    "logs/v335_blind_run.log",
    "logs/v335_dev_done.txt",
    "logs/v335_blind_done.txt",
]
for _i in range(204, 214):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V335_KEYS:
                V335_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "ASR_FINE", "ASR_LADDER", "ASR_ADAPT"):
        V335_KEYS.append("06_pusht/v335_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "ASR"):
        V335_KEYS.append("06_pusht/v335_%s_%s.json" % (_pool, _arm))
KEYS += V335_KEYS
'''
    t = t.replace(anchor, block + anchor)

# Remove any stray duplicate declarations, then re-declare it exactly once
# INSIDE V335_KEYS (the authoritative block).
t = "".join(ln for ln in t.splitlines(keepends=True)
            if ln.strip() != '"06_pusht/v335_selected_arm.txt",')
_kanchor = '    "06_pusht/v335_dev_selection.json",\n'
assert _kanchor in t, "V335_KEYS anchor missing"
t = t.replace(_kanchor,
              _kanchor + '    "06_pusht/v335_selected_arm.txt",\n', 1)
# PATS has no "06_pusht/*.txt" glob: each version's selected_arm .txt must
# be listed EXPLICITLY or the KEYS assertion fails with MISSING.
_pats_anchor = ('    "06_pusht/v334_selected_arm.txt",\n'
                '    "logs/v330_*.log"')
if '"06_pusht/v335_selected_arm.txt",\n    "logs/v330_' not in t:
    assert _pats_anchor in t, "PATS selected_arm anchor missing"
    t = t.replace(_pats_anchor,
                  '    "06_pusht/v334_selected_arm.txt",\n'
                  '    "06_pusht/v335_selected_arm.txt",\n'
                  '    "logs/v330_*.log"', 1)
assert t.count('"06_pusht/v335_selected_arm.txt",') == 2, \
    "v335_selected_arm.txt must be in PATS and V335_KEYS exactly"
assert t.count('"logs/v335_*.log", "logs/v335_*.txt",') == 1, \
    "v335 log PATS must appear exactly once"

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v335 keys; root/scripts identical")
print("episodes run by this script: 0")
