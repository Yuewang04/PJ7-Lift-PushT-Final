#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 TCA: add evidence to the FINAL archive. ZERO episodes.

Patches BOTH copies of make_v321_archive.py byte-identically. Only ADDS
keys / collected logs; removes nothing and relaxes nothing. PATS is NOT
modified. v350_final_gate.json is NEVER a hard key (463 writes it AFTER
archive #1; circular dependency avoided). The 63-page deck is deliberately
left unchanged; no 65/67-page claim.
IDEMPOTENT: if both copies are already patched, this is a verified
byte-identical no-op (it must not re-insert the block).
"""
import hashlib
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
T = lambda p: open(p, encoding="utf-8").read()
W = lambda p, t: open(p, "w", encoding="utf-8").write(t)

ANCHOR_KEYS = "KEYS += V349_KEYS"

BLOCK = '''# v3.50 TCA: FIRST round grounded in REAL downloaded GitHub source code.
#           Fourth bearing surface TEMPORAL_COMPOSITION, ONE all-new-seed
#           blind test, EIGHT-round same-protocol meta-analysis. The 63-page
#           deck is unchanged; no 65-page or 67-page claim. 463 (final gate)
#           writes its certificate AFTER archive #1, so v350_final_gate.json
#           is NEVER a hard key (circular dependency).
V350_KEYS = [
    # 4 new 300 DPI figures (460)
    "05_report/fig_v3_v350_tca.png",
    "05_report/fig_v3_v350_meta.png",
    "05_report/ppt_v350a.png",
    "05_report/ppt_v350b.png",
    # derived runner (ON --tca, OFF bit-identical to frozen 110)
    "scripts/454_pusht_tca.py",
    # 450-464 v3.50 producer scripts + shells
    "scripts/450_v350_external_sources.py",
    "scripts/452_v350_spec.py",
    "scripts/453_v350_make_runner.py",
    "scripts/455_v350_probe.py",
    "scripts/456_v350_pre_blind.py",
    "scripts/457_v350_meta.py",
    "scripts/458_v350_verdict.py",
    "scripts/459_v350_dev_descriptive.py",
    "scripts/460_v350_figure.py",
    "scripts/461_v350_finalize.py",
    "scripts/462_v350_audit.py",
    "scripts/463_v350_final_gate.py",
    "scripts/464_v350_archive.py",
    "scripts/465_v350_preverdict_fix.py",
    "scripts/466_v350_postverdict_figure_fix.py",
    "scripts/467_v350_closure_structural_fix.py",
    "scripts/prep_v350_local.py",
    "scripts/finish_v350_all.py",
    # v3.50 certificates present before archive #1
    "06_pusht/v350_external_sources_manifest.json",
    "06_pusht/v350_external_sources_certificate.json",
    "06_pusht/v350_bearing_diagnosis.json",
    "06_pusht/v350_orthogonality_certificate.json",
    "06_pusht/v350_tca_preregistration.json",
    "06_pusht/v350_runner_derivation.json",
    "06_pusht/v350_preverdict_fix_incident.json",
    "06_pusht/v350_probe_verdict.json",
    "06_pusht/v350_bit_identity_check.json",
    "06_pusht/v350_stage2_gate.json",
    "06_pusht/v350_prediction.json",
    "06_pusht/v350_meta_history.json",
    "06_pusht/v350_blind_started.json",
    "06_pusht/v350_dev_descriptive.json",
    "06_pusht/v350_verdict.json",
    "06_pusht/v350_meta_final.json",
    "06_pusht/v350_finalize.json",
    "06_pusht/v350_audit.json",
    "06_pusht/v350_postverdict_figure_fix.json",
    "06_pusht/v350_closure_structural_fix.json",
]
for _pat in ("06_pusht/v350_*.json",
             "05_report/*v350*",
             "scripts/*_v350*.py",
             "scripts/454_pusht_tca.py",
             "scripts/prep_v350_local.py",
             "scripts/finish_v350_all.py",
             "scripts/run_v350_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 463 writes v350_final_gate.json AFTER archive #1. The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2. Never a hard key.
        if _f.endswith("v350_final_gate.json"):
            continue
        if _f not in V350_KEYS:
            V350_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v350_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V350_KEYS'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    texts = [T(p) for p in paths]
    already = ["V350_KEYS" in t for t in texts]
    if all(already):
        assert texts[0] == texts[1], "archive copies diverged"
        print("V350 archive patch ALREADY PRESENT (idempotent no-op)")
        print("episodes_run_by_this_script: 0")
        return 0
    assert not any(already), "patched only one archive copy: %s" % already
    for p in paths:
        t = T(p)
        assert "V350_KEYS" not in t, "already patched: " + p
        for k in ("V341_KEYS", "V343_KEYS", "V344_KEYS", "V345_KEYS",
                  "V346_KEYS", "V347_KEYS", "V348_KEYS", "V349_KEYS"):
            assert k in t, "prior keys missing: " + k
        assert t.count(ANCHOR_KEYS) == 1, "keys anchor count " + p
        assert "05_report/*.png" in t, "PATS must already pack report PNGs"
        assert '"06_pusht/v350_final_gate.json"' not in t, "cyclic hard key"
        assert "65-page deck" not in t and "67-page deck" not in t, \
            "false deck page claim"
        t = t.replace(ANCHOR_KEYS, ANCHOR_KEYS + "\n\n" + BLOCK, 1)
        W(p, t)
        md5 = hashlib.md5(T(p).encode("utf-8")).hexdigest()
        print("V350 patched", p, len(t.encode("utf-8")), "bytes md5", md5)
    m0 = hashlib.md5(T(paths[0]).encode("utf-8")).hexdigest()
    m1 = hashlib.md5(T(paths[1]).encode("utf-8")).hexdigest()
    assert m0 == m1, "archive copies diverged: %s != %s" % (m0, m1)
    print("V350 root and scripts archive copies byte-identical md5", m0)
    print("episodes_run_by_this_script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
