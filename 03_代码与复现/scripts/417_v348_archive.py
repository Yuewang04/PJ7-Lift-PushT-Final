#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""417 - Add v3.48 CLC evidence to the FINAL archive.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / collected logs; removes nothing and relaxes nothing.
PATS IS NOT MODIFIED.  The 339 hdf5 exact-path fix is asserted present and
is NOT re-applied.  v348_final_gate.json is NEVER a hard key (416 writes it
AFTER archive #1; circular dependency avoided).

The 63-page deck is deliberately left unchanged this round; the docstring is
NOT touched and no 65-page claim is introduced.  This is disclosed in
report §10.47.12.

DELIBERATELY NOT IDEMPOTENT (asserts "V348_KEYS" not yet present).
"""
import hashlib
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


ANCHOR_KEYS = "KEYS += V347_KEYS"

BLOCK = '''# v3.48 CLC: literature-driven EXECUTION-segment bearing shift (open-loop
#           action queue -> observation-feedback residual) + ONE
#           pre-registered blind test + a six-round same-protocol
#           meta-analysis.  The 63-page deck is unchanged; no 65-page claim.
#           PATS is deliberately NOT edited: the 339 hdf5 exact-path fix is
#           asserted present and is NOT re-applied as a glob.  416 (final
#           gate) writes its certificate AFTER archive #1, so
#           v348_final_gate.json is NEVER a hard key (circular dependency).
V348_KEYS = [
    # 4 new 300 DPI figures (413, run before this script in the chain)
    "05_report/fig_v3_v348_clc.png",
    "05_report/fig_v3_v348_meta.png",
    "05_report/ppt_v348a.png",
    "05_report/ppt_v348b.png",
    # derived runner (ON --clc, OFF bit-identical to frozen 110)
    "scripts/404_pusht_clc.py",
    # 400-417 v3.48 producer scripts (408 = pre-blind prediction, explicit)
    "scripts/400_v348_literature_certificate.py",
    "scripts/401_v348_bearing_diagnosis.py",
    "scripts/402_v348_spec.py",
    "scripts/403_v348_make_runner.py",
    "scripts/406_v348_probe.py",
    "scripts/407_v348_stage2_gate.py",
    "scripts/408_v348_prediction.py",  # PRE-BLIND forecast, explicit key
    "scripts/409_v348_meta.py",
    "scripts/410_v348_dev_descriptive.py",
    "scripts/411_v348_verdict.py",
    "scripts/412_v348_gate_correction.py",
    "scripts/413_v348_figure.py",
    "scripts/414_v348_finalize.py",
    "scripts/415_v348_audit.py",
    "scripts/416_v348_final_gate.py",
    "scripts/417_v348_archive.py",
    "scripts/418_v348_finalize_correction.py",
    "scripts/prep_v348_local.py",
    # v3.48 certificates present before archive #1
    "06_pusht/v348_literature_certificate.json",
    "06_pusht/v348_bearing_diagnosis.json",
    "06_pusht/v348_clc_novelty_certificate.json",
    "06_pusht/v348_clc_preregistration.json",
    "06_pusht/v348_runner_derivation.json",
    "06_pusht/v348_probe_verdict.json",
    "06_pusht/v348_bit_identity_check.json",
    "06_pusht/v348_stage2_gate.json",
    "06_pusht/v348_stage2_gate_rev0.json",
    "06_pusht/v348_gate_correction.json",
    "06_pusht/v348_prediction.json",  # 408 pre-blind forecast, explicit
    "06_pusht/v348_meta_history.json",
    "06_pusht/v348_dev_descriptive.json",
    "06_pusht/v348_verdict.json",
    "06_pusht/v348_meta_final.json",
    "06_pusht/v348_audit.json",
    "06_pusht/v348_finalize_incident.json",
]
for _pat in ("06_pusht/v348_*.json",
             "05_report/*v348*",
             "scripts/*_v348*.py",
             "scripts/404_pusht_clc.py",
             "scripts/prep_v348_local.py",
             "scripts/run_v348_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 416 writes v348_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v348_final_gate.json"):
            continue
        if _f not in V348_KEYS:
            V348_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v348_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V348_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V348_KEYS" not in t, "already patched: " + p
        assert "V341_KEYS" in t and "V343_KEYS" in t and "V344_KEYS" in t \
            and "V345_KEYS" in t and "V346_KEYS" in t \
            and "V347_KEYS" in t, "prior keys missing"
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        assert '"06_pusht/v344_boot_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/v344_teacher_demos.hdf5",' in t, "339 PATS fix missing"
        assert '"06_pusht/*.hdf5",' not in t, "339 fix must not be redone as glob"
        assert '"06_pusht/v348_final_gate.json"' not in t, "cyclic hard key"
        # The 63-page deck is unchanged; do NOT introduce a 65-page claim.
        assert "65-page deck" not in t, "false 65-page deck claim"
        t = t.replace(ANCHOR_KEYS,
                      ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        md5 = hashlib.md5(T(p).encode("utf-8")).hexdigest()
        print("V348 patched", p, len(t.encode("utf-8")), "bytes",
              "md5", md5)
    m0 = hashlib.md5(T(paths[0]).encode("utf-8")).hexdigest()
    m1 = hashlib.md5(T(paths[1]).encode("utf-8")).hexdigest()
    assert m0 == m1, "archive copies diverged: %s != %s" % (m0, m1)
    print("V348 root and scripts archive copies byte-identical md5", m0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
