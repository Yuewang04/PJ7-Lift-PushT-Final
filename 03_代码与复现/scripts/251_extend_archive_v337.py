#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""251 - Add v3.37 RPR evidence to the FINAL archive's hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py (root + scripts)
byte-identically.  Only ADDS keys / globs; removes nothing and relaxes nothing.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


PATCH_ANCHOR = '    "06_pusht/v336_selected_arm.txt",\n'
PATCH_LOGS = '    "logs/v336_*.log", "logs/v336_*.txt",\n'
INSERT_BEFORE = "# every v3.22 probe / smoke JSON (all six negative arms retained)\n"

BLOCK = '''# v3.37 RPR: fifteenth registered mechanism-test class (all evidence retained)
V337_KEYS = [
    "06_pusht/v337_failure_topology.json",
    "06_pusht/v337_runner_derivation.json",
    "06_pusht/v337_bit_identity.json",
    "06_pusht/v337_activation.json",
    "06_pusht/v337_cal_off110.json",
    "06_pusht/v337_cal_rproff.json",
    "06_pusht/v337_cal_low.json",
    "06_pusht/v337_cal_mid.json",
    "06_pusht/v337_cal_high.json",
    "06_pusht/v337_calibration_deviation.json",
    "06_pusht/v337_rpr_preregistration.json",
    "06_pusht/v337_dev_selection.json",
    "06_pusht/v337_selected_arm.txt",
    "06_pusht/v337_stage2_gate.json",
    "06_pusht/v337_rpr_verdict.json",
    "06_pusht/v337_audit.json",
    "05_report/fig_v3_v337_rpr.png",
    "05_report/ppt_rpr.png",
    "scripts/242_pusht_rpr.py",
    "scripts/243_v337_cal_certs.py",
    "scripts/245_publish_calibration_deviation.py",
    "scripts/246b_v337_stage2_gate.py",
    "scripts/run_v337_cal.sh",
    "scripts/run_v337_dev.sh",
    "scripts/run_v337_blind.sh",
    "logs/v337_cal_done.txt",
    "logs/v337_dev_done.txt",
    "logs/v337_blind_run.log",
    "logs/v337_blind_done.txt",
]
for _i in range(240, 253):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V337_KEYS:
            V337_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "RPR_LOW", "RPR_MID", "RPR_HIGH"):
        V337_KEYS.append("06_pusht/v337_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "RPR"):
        V337_KEYS.append("06_pusht/v337_%s_%s.json" % (_pool, _arm))
KEYS += V337_KEYS
'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V337_KEYS" not in t, "already patched: " + p
        # The v336 selected-arm literal appears TWICE (once in PATS, once in
        # V336_KEYS).  Only the FIRST (PATS) must gain a sibling v337 entry.
        assert t.count(PATCH_ANCHOR) == 2, p
        assert t.count(PATCH_LOGS) == 1, p
        assert t.count(INSERT_BEFORE) == 1, p
        t = t.replace(PATCH_ANCHOR,
                      PATCH_ANCHOR
                      + '    "06_pusht/v337_selected_arm.txt",\n', 1)
        t = t.replace(PATCH_LOGS,
                      PATCH_LOGS
                      + '    "logs/v337_*.log", "logs/v337_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
