#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""334 - Add v3.44 TDB evidence to the FINAL archive hard-required keys
(57-page deck).

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.

Not a hard key: v344_final_gate.json -- 336 needs the manifest + tgz to
already exist, so making its own output a key would create a circular
dependency (same lesson as v3.38/274, v3.39/291, v3.40/296, v3.42/307).
The 06_pusht/v344_*.json glob packs it on rebuild #2.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


# ANCHOR_LOGS is the REAL v3.43 log line already present in the TARGET
# archive (line 62).  It is the INSERTION ANCHOR, not a residue: the v3.44
# log globs are appended immediately AFTER it; the v343 line is preserved.
ANCHOR_LOGS = '    "logs/v343_*.log", "logs/v343_*.txt",\n'
ADD_LOGS = '    "logs/v344_*.log", "logs/v344_*.txt",\n'
# The existing v3.43 key block in the target archive ends with this line.
# The v3.44 V344_KEYS block is appended right AFTER it.  The v3.43
# range(311, 324) loop belongs to that existing block and is NOT touched.
ANCHOR_KEYS = "KEYS += V343_KEYS"

BLOCK = '''# v3.44 TDB: REAL paired CAL/DEV/blind episodes + one pre-registered test
V344_KEYS = [
    "05_report/fig_v3_v344_tdb.png",
    "05_report/fig_v3_v344_blind.png",
    "05_report/ppt_v344a.png",
    "05_report/ppt_v344b.png",
    "06_pusht/v344_boot_demos.hdf5",
    "06_pusht/v344_boot_geom.npz",
    "06_pusht/v344_teacher_demos.hdf5",
    "06_pusht/v344_teacher_geom.npz",
]
for _f in sorted(glob.glob("06_pusht/v344_*.json")):
    if _f not in V344_KEYS:
        V344_KEYS.append(_f)
for _i in range(324, 337):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V344_KEYS:
            V344_KEYS.append(_f)
# 325b / 326b / 337 / 338 are v3.44 scripts NOT matched by %d_*.py above;
# the scripts/*v344* glob covers them (incl. 337_v344_gate_correction.py).
for _f in sorted(glob.glob("scripts/*v344*")):
    if _f not in V344_KEYS:
        V344_KEYS.append(_f)
KEYS += V344_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        # V344_KEYS is inserted by THIS patch, so it must NOT exist yet.
        assert "V344_KEYS" not in t, "already patched: " + p
        # Historical keys must be intact (both really exist in the target).
        assert "V341_KEYS" in t and "V343_KEYS" in t, "prior keys missing"
        assert t.count(ANCHOR_LOGS) == 1, "logs anchor count " + p
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        # The docstring (CHUNK/RAP/PBMA / the 55-page deck) is changed by
        # 333_v344_finalize.py; this patch deliberately does NOT touch it.
        t = t.replace(ANCHOR_LOGS, ANCHOR_LOGS + ADD_LOGS, 1)
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        print("V344 patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("V344 root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
