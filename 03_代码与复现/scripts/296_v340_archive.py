#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""296 - Add v3.40 OBJ evidence to the FINAL archive's hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.

NOTE the deliberate absence of v340_final_gate.json as a hard key: 298 needs
the manifest + tgz to already exist, so making its own output a key would
create a circular dependency (same as v3.38/274 and v3.39/291).  The
06_pusht/*.json glob packs it on the archive #2 rebuild.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


ANCHOR_LOGS = '    "logs/v339_*.log", "logs/v339_*.txt",\n'
INSERT_BEFORE = "# every v3.22 probe / smoke JSON (all six negative arms retained)\n"

BLOCK = '''# v3.40 OBJ: ZERO-episode external-evidence refutation (no CAL/DEV/blind)
V340_KEYS = [
    "06_pusht/v340_objective_gap_diagnosis.json",
    "06_pusht/v340_failure_topology.json",
    "06_pusht/v340_audit.json",
    "05_report/fig_v3_v340_objective.png",
    "05_report/ppt_v340.png",
]
for _i in range(293, 300):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V340_KEYS:
            V340_KEYS.append(_f)
KEYS += V340_KEYS
'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V340_KEYS" not in t, "already patched: " + p
        assert t.count(ANCHOR_LOGS) == 1, "logs anchor count " + p
        assert t.count(INSERT_BEFORE) == 1, "insert anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        t = t.replace(ANCHOR_LOGS,
                      ANCHOR_LOGS
                      + '    "logs/v340_*.log", "logs/v340_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
