#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""388 - Add v3.47 CEP evidence to the FINAL archive (63-page deck).

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / collected log files; removes nothing and relaxes nothing.

PATS IS NOT MODIFIED.  v3.44 once aborted archive #1 because PATS missed the
two *.hdf5 offline assets; 339_v344_archive_fix.py added the two EXACT paths.
The remote archive script ALREADY contains those two entries; this patch
neither re-applies 339 nor introduces a "06_pusht/*.hdf5" glob.  The 339
entries are asserted present so a missing/regressed fix fails loudly.

v3.47 log files (logs/v347_*) are collected straight into `files` via the
EXISTING `if _f not in files: files.append(_f)` idiom (same as v3.46's
V346_KEYS block) -- they are packed WITHOUT becoming hard-required keys and
WITHOUT touching PATS.  v347_final_gate.json is NEVER a hard key: 393 writes
it AFTER archive #1, and the PATS "06_pusht/*.json" glob packs it on archive
rebuild #2 (circular dependency avoided).  The 379 pre-blind falsifiable
forecast (scripts/379_v347_train_prediction.py AND
06_pusht/v347_train_prediction.json) is listed EXPLICITLY in V347_KEYS rather
than relying only on the globs.

The docstring (the 61-page deck -> the 63-page deck, /TBF -> /TBF/CEP) is
changed by 387_v347_finalize.py which runs BEFORE this script in the stage-6
chain; this patch deliberately does NOT touch the docstring or PATS.

DELIBERATELY NOT IDEMPOTENT (asserts "V347_KEYS" not yet present), just like
369.  A resumed finish chain must use --skip-written so this is not re-run.
"""
import hashlib
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


# The existing v3.46 key block in the target archive ends with this line.
# The v3.47 V347_KEYS block is appended right AFTER it.  All v3.22-v3.46
# blocks and the probe loops that follow are NOT touched.
ANCHOR_KEYS = "KEYS += V346_KEYS"

BLOCK = '''# v3.47 CEP: ONE training-side cross-episode prior change (uniform restart
#           -> fixed TRAIN-derived a0) + ONE pre-registered blind test + a
#           five-round same-protocol meta-analysis.  PATS is deliberately
#           NOT edited here: the 339 hdf5 exact-path fix already present is
#           left intact (no re-patch, no "*.hdf5" glob).  v3.47 logs are
#           packed by the existing `files.append(glob(...))` idiom, NOT as
#           hard keys.  392/393 (audit / final gate) and their certificates
#           are covered by the scripts/39*_v347*.py and 06_pusht/v347_*.json
#           globs.  v347_final_gate.json is NEVER a hard key (393 writes it
#           after archive #1; circular dependency).
V347_KEYS = [
    # 4 new 300 DPI figures (386, run before this script in the chain)
    "05_report/fig_v3_v347_cep.png",
    "05_report/fig_v3_v347_meta.png",
    "05_report/ppt_v347a.png",
    "05_report/ppt_v347b.png",
    # derived runner (ON --cep, OFF bit-identical to frozen 110)
    "scripts/380_pusht_cep.py",
    # 375-385 v3.47 producer scripts (379 = pre-blind forecast) + 386/387/388
    "scripts/375_v347_diagnosis.py",
    "scripts/376_v347_spec.py",
    "scripts/377_v347_make_runner.py",
    "scripts/378_v347_meta.py",
    "scripts/379_v347_train_prediction.py",  # PRE-BLIND forecast, explicit key
    "scripts/381_v347_fit_prior.py",
    "scripts/382_v347_probe.py",
    "scripts/383_v347_dev_descriptive.py",
    "scripts/384_v347_stage2_gate.py",
    "scripts/385_v347_verdict.py",
    "scripts/386_v347_figure.py",
    "scripts/387_v347_finalize.py",
    "scripts/388_v347_archive.py",
    "scripts/build_deck_v347.py",
    "scripts/prep_v347_local.py",
    "scripts/finish_v347_all.py",
    # v3.47 certificates present before archive #1 (audit/final_gate are
    # produced later and are covered by the glob, never hard-listed)
    "06_pusht/v347_bearing_diagnosis.json",
    "06_pusht/v347_cep_novelty_certificate.json",
    "06_pusht/v347_cep_preregistration.json",
    "06_pusht/v347_runner_derivation.json",
    "06_pusht/v347_meta_history.json",
    "06_pusht/v347_meta_final.json",
    "06_pusht/v347_train_prediction.json",  # 379 pre-blind forecast, explicit
    "06_pusht/v347_cep_prior.json",
    "06_pusht/v347_probe_verdict.json",
    "06_pusht/v347_bit_identity_check.json",
    "06_pusht/v347_dev_descriptive.json",
    "06_pusht/v347_stage2_gate.json",
    "06_pusht/v347_verdict.json",
]
for _pat in ("06_pusht/v347_*.json",
             "05_report/*v347*",
             "scripts/*_v347*.py",
             "scripts/380_pusht_cep.py",
             "scripts/build_deck_v347.py",
             "scripts/prep_v347_local.py",
             "scripts/finish_v347_all.py",
             "scripts/run_v347_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 393 writes v347_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v347_final_gate.json"):
            continue
        if _f not in V347_KEYS:
            V347_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v347_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V347_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        # V347_KEYS is inserted by THIS patch, so it must NOT exist yet.
        assert "V347_KEYS" not in t, "already patched: " + p
        # Historical keys must be intact (both really exist in the target).
        assert "V341_KEYS" in t and "V343_KEYS" in t and "V344_KEYS" in t \
            and "V345_KEYS" in t and "V346_KEYS" in t, "prior keys missing"
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        # 339 PATS fix must already be present and must NOT be redone here.
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/v344_teacher_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/*.hdf5",' not in t, "339 fix must not be redone as glob"
        # Never a hard-required key (circular dependency with 393).
        assert '"06_pusht/v347_final_gate.json"' not in t, "cyclic hard key"
        # The docstring (the 63-page deck / /TBF/CEP) is changed by 387,
        # which runs BEFORE this script in the chain; 388 deliberately does
        # NOT touch it.  PATS is likewise left byte-for-byte intact.
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        md5 = hashlib.md5(T(p).encode("utf-8")).hexdigest()
        print("V347 patched", p, len(t.encode("utf-8")), "bytes",
              "md5", md5)
    # Both copies must be byte-identical after the patch.
    m0 = hashlib.md5(T(paths[0]).encode("utf-8")).hexdigest()
    m1 = hashlib.md5(T(paths[1]).encode("utf-8")).hexdigest()
    assert m0 == m1, "archive copies diverged: %s != %s" % (m0, m1)
    print("V347 root and scripts archive copies byte-identical md5", m0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
