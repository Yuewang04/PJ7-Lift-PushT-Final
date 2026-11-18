#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""203 - extend the archive with v3.34 hard-required keys.  ZERO episodes.

Idempotent.  The v3.34 audit (202) proves ordering from the DEV / blind run
logs and the zero-episode fidelity diagnosis, so all such files are
evidence and must travel with the archive.  Every v3.34 deliverable
becomes a hard-required key so a partial archive fails loudly.
"""
import glob
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "make_v321_archive.py")
S = os.path.join(ROOT, "scripts", "make_v321_archive.py")

t = open(P, encoding="utf-8").read()

if '"logs/v334_' not in t:
    pats_anchor = '"logs/v333_*.log", "logs/v333_*.txt",'
    assert pats_anchor in t, "v333 log PATS anchor missing"
    t = t.replace(pats_anchor,
                  pats_anchor + '\n    "logs/v334_*.log", '
                  '"logs/v334_*.txt",', 1)

if "V334_KEYS" not in t:
    anchor = "# every v3.22 probe / smoke JSON"
    assert anchor in t, "KEYS anchor missing"
    block = '''# v3.34 RFC: twelfth registered mechanism-test class (all evidence retained)
V334_KEYS = [
    "06_pusht/v334_rfc_diagnosis.json",
    "06_pusht/v334_runner_derivation.json",
    "06_pusht/v334_bit_identity.json",
    "06_pusht/v334_cal_off110.json",
    "06_pusht/v334_cal_rfcoff.json",
    "06_pusht/v334_sanity_gain.json",
    "06_pusht/v334_sanity_cliff.json",
    "06_pusht/v334_sanity_full.json",
    "06_pusht/v334_rfc_preregistration.json",
    "06_pusht/v334_dev_selection.json",
    "06_pusht/v334_selected_arm.txt",
    "06_pusht/v334_rfc_verdict.json",
    "06_pusht/v334_audit.json",
    "05_report/fig_v3_v334_rfc.png",
    "05_report/ppt_rfc.png",
    "scripts/195_pusht_rfc.py",           # derived runner itself
    "scripts/196_pusht_rfc_diag.py",
    "scripts/run_v334_dev.sh",
    "scripts/run_v334_blind.sh",
    "logs/v334_dev_run.log",
    "logs/v334_blind_run.log",
    "logs/v334_dev_done.txt",
    "logs/v334_blind_done.txt",
]
for _i in range(195, 204):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V334_KEYS:
                V334_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "RFC_GAIN", "RFC_CLIFF", "RFC_FULL"):
        V334_KEYS.append("06_pusht/v334_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "RFC"):
        V334_KEYS.append("06_pusht/v334_%s_%s.json" % (_pool, _arm))
KEYS += V334_KEYS
'''
    t = t.replace(anchor, block + anchor)

# Remove any stray duplicate declarations left by an earlier finalizer,
# then re-declare it exactly once INSIDE V334_KEYS (the authoritative block).
t = "".join(ln for ln in t.splitlines(keepends=True)
            if ln.strip() != '"06_pusht/v334_selected_arm.txt",')
_kanchor = '    "06_pusht/v334_dev_selection.json",\n'
assert _kanchor in t, "V334_KEYS anchor missing"
t = t.replace(_kanchor,
              _kanchor + '    "06_pusht/v334_selected_arm.txt",\n', 1)
# PATS lists each version's selected_arm .txt EXPLICITLY (there is no
# "06_pusht/*.txt" glob).  Without this entry the file is never collected
# and the KEYS assertion fails with MISSING.
_pats_anchor = ('    "06_pusht/v333_selected_arm.txt",\n'
                '    "logs/v330_*.log"')
if '"06_pusht/v334_selected_arm.txt",\n    "logs/v330_' not in t:
    assert _pats_anchor in t, "PATS selected_arm anchor missing"
    t = t.replace(_pats_anchor,
                  '    "06_pusht/v333_selected_arm.txt",\n'
                  '    "06_pusht/v334_selected_arm.txt",\n'
                  '    "logs/v330_*.log"', 1)
assert t.count('"06_pusht/v334_selected_arm.txt",') == 2, \
    "v334_selected_arm.txt must be in PATS and V334_KEYS exactly"

open(P, "w", encoding="utf-8").write(t)
open(S, "w", encoding="utf-8").write(t)
assert open(P, encoding="utf-8").read() == open(S, encoding="utf-8").read()
print("archive extended: v334 keys; root/scripts identical")
print("episodes run by this script: 0")
