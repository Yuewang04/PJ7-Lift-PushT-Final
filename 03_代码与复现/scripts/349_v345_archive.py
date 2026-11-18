#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""349 - Add v3.45 ORB evidence to the FINAL archive (59-page deck).

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / collected log files; removes nothing and relaxes nothing.

PATS IS NOT MODIFIED.  v3.44 once aborted archive #1 because PATS missed the
two *.hdf5 offline assets; 339_v344_archive_fix.py added the two EXACT paths.
The remote archive script ALREADY contains those two entries; this patch
neither re-applies 339 nor introduces a "06_pusht/*.hdf5" glob.  The 339
entries are asserted present so a missing/regressed fix fails loudly.

v3.45 log files (logs/v345_*) are collected straight into `files` (so they
are packed) WITHOUT becoming hard-required keys.  v345_final_gate.json is
NOT a hard key (352 needs the manifest + tgz to already exist; making its
own output a key would be a circular dependency).  The PATS
"06_pusht/*.json" glob packs it on archive rebuild #2.

docstring (the 57-page deck -> the 59-page deck, /ORB) is changed by
348_v345_finalize.py; this patch deliberately does NOT touch it or PATS.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


# The existing v3.44 key block in the target archive ends with this line.
# The v3.45 V345_KEYS block is appended right AFTER it.  The v3.43/v3.44
# blocks and the v3.22 probe loop that follow are NOT touched.
ANCHOR_KEYS = "KEYS += V344_KEYS"

BLOCK = '''# v3.45 ORB: ONE online retrieval-neighbour change + ONE pre-registered test
# PATS is deliberately NOT edited here: the 339 hdf5 exact-path fix already
# present on this file is left byte-for-byte intact (no re-patch, no glob).
# v3.45 logs are packed by appending to `files`, NOT as hard-required keys.
# The 353 gate-check correction + rev0 gate are explicit keys below; they are
# ALSO covered by the 06_pusht/v345_*.json glob, and 353_v345_gate_correction
# .py by the scripts/35*_v345*.py glob (the `if _f not in V345_KEYS` guard
# keeps it de-duplicated).  v345_final_gate.json is NEVER a hard key.
V345_KEYS = [
    "05_report/fig_v3_v345_orb.png",
    "05_report/fig_v3_v345_blind.png",
    "05_report/ppt_v345a.png",
    "05_report/ppt_v345b.png",
    "scripts/350_pusht_orb.py",
    "scripts/353_v345_gate_correction.py",
    "06_pusht/v345_gate_check_correction.json",
    "06_pusht/v345_stage2_gate_rev0_superseded.json",
]
for _pat in ("06_pusht/v345_*.json",
             "05_report/*v345*",
             "scripts/34*_v345*.py",
             "scripts/35*_v345*.py",
             "scripts/run_v345_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 352 writes v345_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v345_final_gate.json"):
            continue
        if _f not in V345_KEYS:
            V345_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v345_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V345_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        # V345_KEYS is inserted by THIS patch, so it must NOT exist yet.
        assert "V345_KEYS" not in t, "already patched: " + p
        # Historical keys must be intact (both really exist in the target).
        assert "V341_KEYS" in t and "V343_KEYS" in t and "V344_KEYS" in t, \
            "prior keys missing"
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        # 339 PATS fix must already be present and must NOT be redone here.
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/v344_teacher_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/*.hdf5",' not in t, "339 fix must not be redone as glob"
        assert '"06_pusht/v345_final_gate.json"' not in t, "cyclic hard key"
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        print("V345 patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "archive copies diverged"
    print("V345 root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
