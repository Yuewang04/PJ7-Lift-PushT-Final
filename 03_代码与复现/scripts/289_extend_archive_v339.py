#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""289 - Add v3.39 CVR evidence to the FINAL archive's hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


PATCH_ANCHOR = '    "06_pusht/v338_selected_arm.txt",\n'
PATCH_LOGS = '    "logs/v338_*.log", "logs/v338_*.txt",\n'
INSERT_BEFORE = "# every v3.22 probe / smoke JSON (all six negative arms retained)\n"

BLOCK = '''# v3.39 CVR: seventeenth registered mechanism-test class (all evidence retained)
V339_KEYS = [
    "06_pusht/v339_cvr_preregistration.json",
    "06_pusht/v339_runner_derivation.json",
    "06_pusht/v339_cal_off110.json",
    "06_pusht/v339_cal_cvroff.json",
    "06_pusht/v339_cal_low.json",
    "06_pusht/v339_cal_mid.json",
    "06_pusht/v339_cal_high.json",
    "06_pusht/v339_bit_identity.json",
    "06_pusht/v339_activation.json",
    "06_pusht/v339_dev_selection.json",
    "06_pusht/v339_selected_arm.txt",
    "06_pusht/v339_stage2_gate.json",
    "06_pusht/v339_cvr_verdict.json",
    "06_pusht/v339_audit.json",
    # NOTE: v339_final_gate.json is deliberately NOT a hard key.  It is
    # written by 291, which itself needs the archive manifest + tgz to
    # exist.  Making it a key would create a circular dependency and make
    # archive #1 impossible.  It is still packed by the 06_pusht/*.json
    # glob on the archive #2 rebuild, exactly as in v3.38 (274).
    "05_report/fig_v3_v339_cvr.png",
    "05_report/ppt_cvr.png",
    "scripts/283_pusht_cvr.py",
    "scripts/285b_v339_stage2_gate.py",
    "scripts/run_v339_cal.sh",
    "scripts/run_v339_dev.sh",
    "scripts/run_v339_blind.sh",
    "scripts/run_v339_finish.sh",
    "logs/v339_finish_done.txt",
    "logs/v339_cal_done.txt",
    "logs/v339_dev_done.txt",
    "logs/v339_blind_start.txt",
    "logs/v339_blind_run.log",
    "logs/v339_blind_done.txt",
]
for _i in range(280, 293):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V339_KEYS:
            V339_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "CVR_LOW", "CVR_MID", "CVR_HIGH"):
        V339_KEYS.append("06_pusht/v339_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "CVR"):
        V339_KEYS.append("06_pusht/v339_%s_%s.json" % (_pool, _arm))
KEYS += V339_KEYS
'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V339_KEYS" not in t, "already patched: " + p
        # This exact line occurs TWICE (once in PATS, once in V338_KEYS).
        # str.replace(..., 1) deliberately targets the FIRST one, i.e. PATS,
        # which is what actually feeds the `files` glob set.
        assert t.count(PATCH_ANCHOR) == 2, p
        assert t.count(PATCH_LOGS) == 1, p
        assert t.count(INSERT_BEFORE) == 1, p
        t = t.replace(PATCH_ANCHOR,
                      PATCH_ANCHOR
                      + '    "06_pusht/v339_selected_arm.txt",\n', 1)
        t = t.replace(PATCH_LOGS,
                      PATCH_LOGS
                      + '    "logs/v339_*.log", "logs/v339_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
