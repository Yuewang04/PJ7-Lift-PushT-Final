#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""444 - Add v3.49 IBC evidence to the FINAL archive.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / collected logs; removes nothing and relaxes nothing.
PATS IS NOT MODIFIED.  The 339 hdf5 exact-path fix is asserted present and
is NOT re-applied.  v349_final_gate.json is NEVER a hard key (443 writes it
AFTER archive #1; circular dependency avoided).

The 63-page deck is deliberately left unchanged this round; no 65/67-page
claim is introduced.  Disclosed in report §10.48.12 and status §26.

DELIBERATELY NOT IDEMPOTENT (asserts "V349_KEYS" not yet present).
"""
import hashlib
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


ANCHOR_KEYS = "KEYS += V348_KEYS"

BLOCK = '''# v3.49 IBC: FIRST pre-registered mechanism-ATTRIBUTION experiment.
#           Second external literature survey (15 sources), third bearing
#           surface INTERVENTION_SELECTIVITY, ONE all-new-seed blind test
#           and a SEVEN-round same-protocol meta-analysis.  The 63-page
#           deck is unchanged; no 65-page or 67-page claim.
#           PATS is deliberately NOT edited: the 339 hdf5 exact-path fix
#           is asserted present and is NOT re-applied as a glob.
#           443 (final gate) writes its certificate AFTER archive #1, so
#           v349_final_gate.json is NEVER a hard key (circular dependency).
V349_KEYS = [
    # 4 new 300 DPI figures (440)
    "05_report/fig_v3_v349_ibc.png",
    "05_report/fig_v3_v349_meta.png",
    "05_report/ppt_v349a.png",
    "05_report/ppt_v349b.png",
    # derived runner (ON --ibc, OFF bit-identical to frozen 110)
    "scripts/434_pusht_ibc.py",
    # 430-444 v3.49 producer scripts
    "scripts/430_v349_literature_certificate.py",
    "scripts/431_v349_bearing_diagnosis.py",
    "scripts/432_v349_spec.py",
    "scripts/433_v349_make_runner.py",
    "scripts/435_v349_probe.py",
    "scripts/436_v349_pre_blind.py",  # PRE-BLIND gate/prediction/meta/marker
    "scripts/437_v349_meta.py",
    "scripts/438_v349_verdict.py",
    "scripts/439_v349_dev_descriptive.py",
    "scripts/440_v349_figure.py",
    "scripts/441_v349_finalize.py",
    "scripts/442_v349_audit.py",
    "scripts/443_v349_final_gate.py",
    "scripts/444_v349_archive.py",
    "scripts/prep_v349_local.py",
    "scripts/finish_v349_all.py",
    # v3.49 certificates present before archive #1
    "06_pusht/v349_literature_certificate.json",
    "06_pusht/v349_bearing_diagnosis.json",
    "06_pusht/v349_orthogonality_certificate.json",
    "06_pusht/v349_ibc_preregistration.json",
    "06_pusht/v349_runner_derivation.json",
    "06_pusht/v349_probe_verdict.json",
    "06_pusht/v349_bit_identity_check.json",
    "06_pusht/v349_stage2_gate.json",
    "06_pusht/v349_prediction.json",
    "06_pusht/v349_meta_history.json",
    "06_pusht/v349_blind_started.json",
    "06_pusht/v349_dev_descriptive.json",
    "06_pusht/v349_verdict.json",
    "06_pusht/v349_meta_final.json",
    "06_pusht/v349_finalize.json",
    "06_pusht/v349_audit.json",
]
for _pat in ("06_pusht/v349_*.json",
             "05_report/*v349*",
             "scripts/*_v349*.py",
             "scripts/434_pusht_ibc.py",
             "scripts/prep_v349_local.py",
             "scripts/finish_v349_all.py",
             "scripts/run_v349_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 443 writes v349_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v349_final_gate.json"):
            continue
        if _f not in V349_KEYS:
            V349_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v349_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V349_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V349_KEYS" not in t, "already patched: " + p
        for k in ("V341_KEYS", "V343_KEYS", "V344_KEYS", "V345_KEYS",
                  "V346_KEYS", "V347_KEYS", "V348_KEYS"):
            assert k in t, "prior keys missing: " + k
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/v344_teacher_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/*.hdf5",' not in t, "339 fix must not be redone as glob"
        assert '"06_pusht/v349_final_gate.json"' not in t, "cyclic hard key"
        assert "65-page deck" not in t and "67-page deck" not in t, \
            "false deck page claim"
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        md5 = hashlib.md5(T(p).encode("utf-8")).hexdigest()
        print("V349 patched", p, len(t.encode("utf-8")), "bytes",
              "md5", md5)
    m0 = hashlib.md5(T(paths[0]).encode("utf-8")).hexdigest()
    m1 = hashlib.md5(T(paths[1]).encode("utf-8")).hexdigest()
    assert m0 == m1, "archive copies diverged: %s != %s" % (m0, m1)
    print("V349 root and scripts archive copies byte-identical md5", m0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
