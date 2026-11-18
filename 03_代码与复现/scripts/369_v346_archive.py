#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""369 - Add v3.46 TBF evidence to the FINAL archive (61-page deck).

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / collected log files; removes nothing and relaxes nothing.

PATS IS NOT MODIFIED.  v3.44 once aborted archive #1 because PATS missed the
two *.hdf5 offline assets; 339_v344_archive_fix.py added the two EXACT paths.
The remote archive script ALREADY contains those two entries; this patch
neither re-applies 339 nor introduces a "06_pusht/*.hdf5" glob.  The 339
entries are asserted present so a missing/regressed fix fails loudly.

v3.46 log files (logs/v346_*) are collected straight into `files` via the
EXISTING `if _f not in files: files.append(_f)` idiom (same as v3.45's
V345_KEYS block) -- they are packed WITHOUT becoming hard-required keys and
WITHOUT touching PATS.  v346_final_gate.json is NEVER a hard key: 372 writes
it AFTER archive #1, and the PATS "06_pusht/*.json" glob packs it on archive
rebuild #2 (circular dependency avoided).

The docstring (the 59-page deck -> the 61-page deck, /TBF) is changed by
368_v346_finalize.py which runs BEFORE this script; this patch deliberately
does NOT touch the docstring or PATS.

DELIBERATELY NOT IDEMPOTENT (asserts "V346_KEYS" not yet present), just like
368.  A resumed finish chain must use --skip-written so this is not re-run.
"""
import hashlib
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


# The existing v3.45 key block in the target archive ends with this line.
# The v3.46 V346_KEYS block is appended right AFTER it.  All v3.22-v3.45
# blocks and the probe loops that follow are NOT touched.
ANCHOR_KEYS = "KEYS += V345_KEYS"

BLOCK = '''# v3.46 TBF: ONE bearing-variable change (point state -> cross-frame belief)
#           + ONE pre-registered blind test.  PATS is deliberately NOT edited
#           here: the 339 hdf5 exact-path fix already present is left intact
#           (no re-patch, no "*.hdf5" glob).  v3.46 logs are packed by the
#           existing `files.append(glob(...))` idiom, NOT as hard keys.
# 371/372 (audit / final gate) and their certificates are covered by the
# scripts/37*_v346*.py and 06_pusht/v346_*.json globs.  v346_final_gate.json
# is NEVER a hard key (372 writes it after archive #1; circular dependency).
V346_KEYS = [
    # 4 new 300 DPI figures (367, run before this script in the chain)
    "05_report/fig_v3_v346_tbf.png",
    "05_report/fig_v3_v346_blind.png",
    "05_report/ppt_v346a.png",
    "05_report/ppt_v346b.png",
    # derived runner (ON --tbf, OFF bit-identical to frozen 110)
    "scripts/370_pusht_tbf.py",
    # 360-369 v3.46 scripts (363/364/365/366 explicitly required)
    "scripts/360_v346_diagnosis.py",
    "scripts/361_v346_spec.py",
    "scripts/362_v346_make_runner.py",
    "scripts/363_v346_probe.py",
    "scripts/364_v346_dev_descriptive.py",
    "scripts/365_v346_stage2_gate.py",
    "scripts/366_v346_verdict.py",
    "scripts/367_v346_figure.py",
    "scripts/368_v346_finalize.py",
    "scripts/369_v346_archive.py",
    # v3.46 certificates present before archive #1 (audit/final_gate are
    # produced later and are covered by the glob, never hard-listed)
    "06_pusht/v346_bearing_diagnosis.json",
    "06_pusht/v346_tbf_novelty_certificate.json",
    "06_pusht/v346_tbf_preregistration.json",
    "06_pusht/v346_runner_derivation.json",
    "06_pusht/v346_probe_verdict.json",
    "06_pusht/v346_bit_identity_check.json",
    "06_pusht/v346_dev_descriptive.json",
    "06_pusht/v346_stage2_gate.json",
    "06_pusht/v346_verdict.json",
]
for _pat in ("06_pusht/v346_*.json",
             "05_report/*v346*",
             "scripts/36*_v346*.py",
             "scripts/37*_v346*.py",
             "scripts/370_pusht_tbf.py",
             "scripts/run_v346_*.sh",
             "scripts/prep_v346_local.py",
             "scripts/build_deck_v346.py",
             "scripts/finish_v346_all.py"):
    for _f in sorted(glob.glob(_pat)):
        # 372 writes v346_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v346_final_gate.json"):
            continue
        if _f not in V346_KEYS:
            V346_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v346_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V346_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        # V346_KEYS is inserted by THIS patch, so it must NOT exist yet.
        assert "V346_KEYS" not in t, "already patched: " + p
        # Historical keys must be intact (both really exist in the target).
        assert "V341_KEYS" in t and "V343_KEYS" in t and "V344_KEYS" in t \
            and "V345_KEYS" in t, "prior keys missing"
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        # 339 PATS fix must already be present and must NOT be redone here.
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/v344_teacher_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/*.hdf5",' not in t, "339 fix must not be redone as glob"
        # Never a hard-required key (circular dependency with 372).
        assert '"06_pusht/v346_final_gate.json"' not in t, "cyclic hard key"
        # The docstring (the 61-page deck / /TBF) is changed by 368, which
        # runs BEFORE this script in the chain; 369 deliberately does NOT
        # touch it.  PATS is likewise left byte-for-byte intact.
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        md5 = hashlib.md5(T(p).encode("utf-8")).hexdigest()
        print("V346 patched", p, len(t.encode("utf-8")), "bytes",
              "md5", md5)
    # Both copies must be byte-identical after the patch.
    m0 = hashlib.md5(T(paths[0]).encode("utf-8")).hexdigest()
    m1 = hashlib.md5(T(paths[1]).encode("utf-8")).hexdigest()
    assert m0 == m1, "archive copies diverged: %s != %s" % (m0, m1)
    print("V346 root and scripts archive copies byte-identical md5", m0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
