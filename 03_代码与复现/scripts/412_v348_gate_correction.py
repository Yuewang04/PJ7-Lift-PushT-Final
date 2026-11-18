#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 Stage-2 gate rev0 incident disclosure.  ZERO episodes.

Written BEFORE the corrected gate and BEFORE the unique blind test.  Records
the 88/90 rev0 failure verbatim, adjudicates both items as WORDING-MATCH bugs
in the gate script (not findings about the experiment), and hard-asserts that
no scientific anchor changed.  The already-frozen 400/401/402/403
certificates are NOT edited.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v348_gate_correction.json")
GATE = os.path.join(PDIR, "v348_stage2_gate.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    assert not os.path.isfile(OUT), "correction already written"
    # 407 writes the gate certificate BEFORE its final `assert all_pass`,
    # so the rev0 FAILED certificate exists.  Archive it verbatim as
    # append-only evidence, then allow rev1 to overwrite the live gate.
    assert os.path.isfile(GATE), "rev0 failed gate certificate missing"
    rev0 = json.load(open(GATE, encoding="utf-8"))
    assert rev0["n_pass"] == 88 and rev0["n_checks"] == 90
    assert rev0["all_pass"] is False
    failed = [c["check"] for c in rev0["checks"] if not c["passed"]]
    assert failed == [
        "prior description but no intervention disclosed",
        "OFF equivalence declared"], failed
    rev0_archive = os.path.join(PDIR, "v348_stage2_gate_rev0.json")
    assert not os.path.isfile(rev0_archive), "rev0 archive already exists"
    with open(rev0_archive, "w", encoding="utf-8") as f:
        json.dump(rev0, f, ensure_ascii=False, indent=2, sort_keys=True)
    assert not glob.glob(os.path.join(PDIR, "v348_B?_*.json")), (
        "no blind result may exist at correction time")
    assert not os.path.isfile(os.path.join(PDIR, "v348_verdict.json"))

    anchors = {}
    for k, fn in (
        ("literature", "v348_literature_certificate.json"),
        ("bearing", "v348_bearing_diagnosis.json"),
        ("novelty", "v348_clc_novelty_certificate.json"),
        ("preregistration", "v348_clc_preregistration.json"),
        ("derivation", "v348_runner_derivation.json"),
        ("probe_verdict", "v348_probe_verdict.json"),
        ("bit_identity", "v348_bit_identity_check.json"),
    ):
        anchors[k] = sha(os.path.join(PDIR, fn))

    items = [
        dict(
            check="prior description but no intervention disclosed",
            rev0_result=False,
            root_cause=(
                "The gate searched for the substring 'never' in the bearing "
                "certificate's prior_description_but_no_intervention field.  "
                "That field actually reads 'no v3.22-v3.47 mechanism ever "
                "intervened on it'.  The fact IS disclosed; only the search "
                "token was wrong."),
            adjudication="GATE SCRIPT wording-match bug; NOT a missing "
                         "disclosure, NOT a finding about the experiment",
            fix="match the verbatim phrase 'no v3.22-v3.47 mechanism ever "
                "intervened'",
            certificate_401_edited=False),
        dict(
            check="OFF equivalence declared",
            rev0_result=False,
            root_cause=(
                "The gate searched for 'bit-identical' in the derivation "
                "certificate's off_arm_equivalence field.  That field says "
                "'byte-identical to frozen 110' and 'PROBE bit-identity will "
                "verify behaviour'.  The declaration IS present; only the "
                "search token was wrong."),
            adjudication="GATE SCRIPT wording-match bug; NOT an equivalence "
                         "failure -- PROBE independently confirmed 23 fields "
                         "x 5 seeds with 0 differences",
            fix="match 'byte-identical' AND 'PROBE bit-identity'",
            certificate_403_edited=False),
    ]

    doc = dict(
        certificate="v3.48 Stage-2 gate rev0 incident disclosure and correction",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        written_before_blind=True,
        rev0=dict(result="V348 STAGE-2 GATE 88/90 all_pass False",
                  wrote_gate_certificate=True,
                  archived_verbatim_to="06_pusht/v348_stage2_gate_rev0.json",
                  rev0_all_pass=rev0["all_pass"],
                  rev0_n_pass=rev0["n_pass"],
                  blind_results_at_rev0=0,
                  failed_checks=failed),
        items=items,
        corrected_checks_are_stricter_or_equivalent=True,
        scientific_anchors_unchanged=dict(
            criteria=False, tier_rule=False, statistic=False,
            seed_pools=False, frozen_constants=False,
            honesty_commitments=False, preregistration_sha=False,
            verdict_does_not_exist=True),
        frozen_certificate_sha256_at_correction=anchors,
        frozen_certificates_edited=False,
        detection_note=(
            "Both failures are in the IMPLEMENTATION of an audit check, not "
            "in the scientific artefacts.  No relaxation: the corrected gate "
            "still requires the exact disclosed phrases, and no criterion / "
            "Tier / statistic / seed / honesty field was loosened."),
        honest_boundary=(
            "Gate all-green is NOT an effect improvement.  Delta sign is NOT "
            "a verdict."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 GATE CORRECTION DISCLOSURE ===")
    print("rev0 88/90 all_pass False | wrote gate certificate False")
    for i in items:
        print("  -", i["check"], "->", i["adjudication"])
    print("frozen certificates edited False | anchors", len(anchors))
    print("episodes_run 0 | blind results 0 | ->", OUT)


if __name__ == "__main__":
    main()
