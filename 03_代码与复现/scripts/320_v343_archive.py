#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""320 - Add v3.43 evidence to the FINAL archive hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.

Not a hard key: v343_final_gate.json -- 322 needs the manifest + tgz to
already exist, so making its own output a key would create a circular
dependency (same lesson as v3.38/274, v3.39/291, v3.40/296, v3.42/307).
The 06_pusht/v343_*.json glob packs it on rebuild #2.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


ANCHOR_LOGS = '    "logs/v342_*.log", "logs/v342_*.txt",\n'
INSERT_BEFORE = ("# every v3.22 probe / smoke JSON "
                 "(all six negative arms retained)\n")

BLOCK = '''# v3.43 piBMA: REAL paired CAL/DEV/blind episodes + one pre-registered test
V343_KEYS = [
    "05_report/fig_v3_v343_pbma.png",
    "05_report/fig_v3_v343_blind.png",
    "05_report/ppt_v343a.png",
    "05_report/ppt_v343b.png",
]
for _f in sorted(glob.glob("06_pusht/v343_*.json")):
    if _f not in V343_KEYS:
        V343_KEYS.append(_f)
for _i in range(311, 324):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V343_KEYS:
            V343_KEYS.append(_f)
for _f in sorted(glob.glob("scripts/*v343*")):
    if _f not in V343_KEYS:
        V343_KEYS.append(_f)
KEYS += V343_KEYS

'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V343_KEYS" not in t, "already patched: " + p
        assert "V341_KEYS" in t and "V342_KEYS" in t, "prior keys missing"
        assert t.count(ANCHOR_LOGS) == 1, "logs anchor count " + p
        assert t.count(INSERT_BEFORE) == 1, "insert anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        t = t.replace(ANCHOR_LOGS,
                      ANCHOR_LOGS
                      + '    "logs/v343_*.log", "logs/v343_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
