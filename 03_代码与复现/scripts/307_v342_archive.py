#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""307 - Add v3.41 / v3.42 evidence to the FINAL archive hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.

Deliberately NOT a hard key: v342_final_gate.json (and v342 final-gate
output) -- 309 needs the manifest + tgz to already exist, so making its own
output a key would create a circular dependency (same as v3.38/274,
v3.39/291, v3.40/296).  The 06_pusht/*.json glob packs it on rebuild #2.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


ANCHOR_LOGS = '    "logs/v340_*.log", "logs/v340_*.txt",\n'
INSERT_BEFORE = ("# every v3.22 probe / smoke JSON "
                 "(all six negative arms retained)\n")

BLOCK = '''# v3.41 CHUNK + v3.42 RAP: ZERO-episode refutations (no CAL/DEV/blind)
V341_KEYS = [
    "06_pusht/v341_orthogonality_certificate.json",
    "06_pusht/v341_chunk_gap_diagnosis.json",
    "06_pusht/v341_scale_mismatch.json",
    "05_report/fig_v3_v341_chunk.png",
    "05_report/ppt_v341.png",
]
for _i in range(300, 303):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V341_KEYS:
            V341_KEYS.append(_f)
KEYS += V341_KEYS

V342_KEYS = [
    "06_pusht/v342_horizon_novelty_certificate.json",
    "06_pusht/v342_pre_frozen_rule.json",
    "06_pusht/v342_reanchor_gate.json",
    "06_pusht/v342_audit.json",
    "05_report/fig_v3_v342_reanchor.png",
    "05_report/ppt_v342.png",
]
for _i in range(303, 310):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V342_KEYS:
            V342_KEYS.append(_f)
KEYS += V342_KEYS
'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V341_KEYS" not in t and "V342_KEYS" not in t, \
            "already patched: " + p
        assert t.count(ANCHOR_LOGS) == 1, "logs anchor count " + p
        assert t.count(INSERT_BEFORE) == 1, "insert anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        t = t.replace(ANCHOR_LOGS,
                      ANCHOR_LOGS
                      + '    "logs/v341_*.log", "logs/v341_*.txt",\n'
                      + '    "logs/v342_*.log", "logs/v342_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
