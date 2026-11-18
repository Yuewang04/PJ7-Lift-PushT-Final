#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 pre-blind FALSIFIABLE prospective prediction.  ZERO episodes.

Frozen BEFORE the unique blind test.  It is NOT a gate, NOT a stopping rule,
NOT a criterion, and does not grant permission to skip or re-run the blind
test.  A correct prediction is NOT an effect improvement.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v348_prediction.json")
META5 = os.path.join(PDIR, "v347_meta_final.json")
LIT = os.path.join(PDIR, "v348_literature_certificate.json")
SPEC = os.path.join(PDIR, "v348_clc_preregistration.json")


def main():
    # HARD GUARDS: this prediction must be written BEFORE any blind evidence.
    assert not glob.glob(os.path.join(PDIR, "v348_B?_*.json")), (
        "blind results already exist; prediction would be post-hoc")
    assert not os.path.isfile(os.path.join(PDIR, "v348_verdict.json"))
    assert not os.path.isfile(os.path.join(PDIR, "v348_meta_final.json"))
    assert not os.path.isfile(OUT), "prediction already frozen"

    meta5 = json.load(open(META5, encoding="utf-8"))
    lit = json.load(open(LIT, encoding="utf-8"))
    spec = json.load(open(SPEC, encoding="utf-8"))
    pooled = meta5["pooled"]

    evidence = [
        dict(kind="five_round_same_protocol_meta",
             source="06_pusht/v347_meta_final.json",
             fact=("delta_pooled %.6f, 95%% CI %s, p %.8f, all five "
                   "single-round CIs cross zero, I2 %.4f"
                   % (pooled["delta_pooled"], pooled["delta_ci_95"],
                      pooled["mcnemar_exact_two_sided_p"],
                      pooled["heterogeneity"]["I2"])),
             interpretation=(
                 "22 prior planning-side mechanisms produced no robust gain "
                 "under this exact protocol.")),
        dict(kind="declared_structural_risk",
             source="06_pusht/v348_literature_certificate.json",
             fact=lit["falsifiable_hypothesis"][
                 "known_risk_declared_before_blind"],
             interpretation=(
                 "Adding realised centroid displacement on top of a candidate "
                 "sequence already selected by exact rollout from an estimated "
                 "state may double-count the planned T motion and overshoot.")),
        dict(kind="protocol_power",
             source="06_pusht/v348_clc_preregistration.json",
             fact=("N=80 paired seeds; with the historical discordant rate "
                   "(112/400 = 0.28) a McNemar exact test needs a very "
                   "one-sided discordant split to reach p<0.05."),
             interpretation=(
                 "Small paired differences of 1-3 seeds will not reach C2.")),
        dict(kind="counter_evidence_from_literature",
             source="06_pusht/v348_literature_certificate.json",
             fact=("DCDP reports +19 pp on PERTURBED PushT with a TRAINED "
                   "dynamic-correction module.  Standard PushT here has no "
                   "external perturbation, and our correction is an "
                   "untrained analytic residual."),
             interpretation=(
                 "The published gain is conditional on a setting and a "
                 "learned module we do not have.  This is why the hypothesis "
                 "is genuinely open and must be tested, not assumed.")),
    ]

    pred = {
        "predicted_no_robust_gain": True,
        "predicted_c2_pass": False,
        "predicted_tier": "TIER-3 NEGATIVE",
        "predicted_delta_sign": "UNDETERMINED",
        "predicted_delta_sign_note": (
            "Direction is deliberately NOT predicted: the double-counting "
            "risk pushes negative while the closed-loop literature pushes "
            "positive.  Predicting a sign here would be unfalsifiable "
            "hedging.  The falsifiable claims are C2 and Tier."),
        "confidence": "structural expectation, not a probability claim",
        "what_would_falsify_this_prediction": (
            "C2 passing (McNemar exact two-sided p < 0.05) together with "
            "the pre-registered Tier rule yielding TIER-1 or TIER-2."),
    }

    doc = {
        "certificate": "v3.48 pre-blind falsifiable prospective prediction",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "episodes_run_by_this_script": 0,
        "frozen_before_blind": True,
        "blind_results_exist_at_write_time": False,
        "evidence_available_before_blind": evidence,
        "prediction": pred,
        "not_a_gate": True,
        "not_a_stopping_rule": True,
        "not_a_criterion": True,
        "does_not_change": [
            "C1-C5", "Tier rule", "statistic", "seed pools",
            "frozen constants", "honesty commitments",
            "pre-registration content_self_sha256",
        ],
        "unique_blind_test_must_run": True,
        "no_seed_top_up_or_rescue": True,
        "honest_boundary": (
            "Prediction correct does not mean significance, Tier-1/2, or "
            "effect improvement.  It means only that the load-bearing "
            "hypothesis was falsifiable.  Delta sign is NOT a verdict."),
        "preregistration_sha256": spec["content_self_sha256"],
    }
    body = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True)
    doc["prediction_self_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 PRE-BLIND FALSIFIABLE PREDICTION ===")
    for e in evidence:
        print("  [%s] %s" % (e["kind"], e["fact"][:110]))
    print("predicted_no_robust_gain", pred["predicted_no_robust_gain"])
    print("predicted_c2_pass", pred["predicted_c2_pass"])
    print("predicted_tier", pred["predicted_tier"])
    print("predicted_delta_sign", pred["predicted_delta_sign"])
    print("NOT a gate / NOT a stopping rule / NOT a criterion")
    print("unique blind test MUST still run")
    print("episodes_run 0 | ->", OUT)
    print("sha256", doc["prediction_self_sha256"])


if __name__ == "__main__":
    main()
