#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 stage 5: ONE pre-blind script that freezes FOUR things.

ZERO episodes, ZERO new simulator calls.  MUST run BEFORE the unique blind
test.  Emits, in this order:
  1. 06_pusht/v349_stage2_gate.json       (completeness gate)
  2. 06_pusht/v349_prediction.json        (falsifiable PRE-BLIND forecast)
  3. 06_pusht/v349_meta_history.json      (7-round meta rule frozen)
  4. 06_pusht/v349_blind_started.json    (one-and-only blind guard)

The prediction is NOT a gate, NOT a stopping rule and NOT a criterion.
The unique blind test MUST run regardless of the prediction.  A correct
prediction is NOT an effect improvement; a wrong prediction is published.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")

CERTS = [
    "v349_literature_certificate.json",
    "v349_bearing_diagnosis.json",
    "v349_orthogonality_certificate.json",
    "v349_ibc_preregistration.json",
    "v349_runner_derivation.json",
    "v349_probe_verdict.json",
    "v349_bit_identity_check.json",
]

OUT_GATE = os.path.join(PDIR, "v349_stage2_gate.json")
OUT_PRED = os.path.join(PDIR, "v349_prediction.json")
OUT_META = os.path.join(PDIR, "v349_meta_history.json")
OUT_MARK = os.path.join(PDIR, "v349_blind_started.json")

PREREG = os.path.join(PDIR, "v349_ibc_preregistration.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    for f in (OUT_GATE, OUT_PRED, OUT_META, OUT_MARK):
        assert not os.path.isfile(f), "already written: " + f

    # HARD GUARD: no effect / blind result may exist yet.
    for tag in ("CAL", "D1", "D2", "B1", "B2"):
        assert not glob.glob(os.path.join(PDIR, "v349_%s_*.json" % tag)), \
            "effect results already exist for " + tag
    assert not os.path.isfile(os.path.join(PDIR, "v349_verdict.json"))

    checks = []

    def ck(name, cond):
        checks.append(dict(check=name, passed=bool(cond)))

    # ----- 1. zero-episode certificate chain -----------------------------
    for f in CERTS:
        p = os.path.join(PDIR, f)
        ck("certificate exists: " + f, os.path.isfile(p))
        if os.path.isfile(p):
            d = J(p)
            ck("zero episodes: " + f,
               d.get("episodes_run", d.get("episodes_run_by_this_script",
                                           0)) == 0)

    lit = J(os.path.join(PDIR, "v349_literature_certificate.json"))
    dia = J(os.path.join(PDIR, "v349_bearing_diagnosis.json"))
    orth = J(os.path.join(PDIR, "v349_orthogonality_certificate.json"))
    spec = J(PREREG)
    der = J(os.path.join(PDIR, "v349_runner_derivation.json"))
    probe = J(os.path.join(PDIR, "v349_probe_verdict.json"))
    bit = J(os.path.join(PDIR, "v349_bit_identity_check.json"))

    # ----- 2. literature / attribution grounding -------------------------
    ck("second survey has >= 8 searches",
       lit["search_disclosure"]["n_searches"] >= 8)
    ck("second survey has >= 12 sources",
       lit["search_disclosure"]["n_sources_recorded"] >= 12)
    ck("survey requires no retraining",
       lit["requires_retraining"] is False)
    ck("survey uses no privileged state",
       lit["privileged_state"] is False)
    ck("no hyperparameter fitted from any outcome",
       lit["new_hyperparameters_fitted_from_any_outcome"] == 0)
    ck("v3.48 omission disclosed, not retro-filled",
       "MISSED" in lit["search_disclosure"]["v348_survey_limitation_disclosed"])
    ck("non-peer-reviewed source flagged",
       "GATE-EMPIRICAL" in lit["compliance"]["non_peer_reviewed_sources_flagged"])
    ck("four independent gating/regularisation sources transplantable",
       len(lit["transplantable_ids"]) >= 4)
    ck("round type is FIRST mechanism-attribution experiment",
       "FIRST" in lit["attribution"]["round_type"])
    ck("attribution has two falsifiable branches",
       "H_A_selectivity" in lit["attribution"]["falsifiable_predictions_frozen_before_blind"]
       and "H_B_signal" in lit["attribution"]["falsifiable_predictions_frozen_before_blind"])

    # ----- 3. third bearing surface / orthogonality ----------------------
    ck("bearing surface is INTERVENTION_SELECTIVITY",
       dia["bearing_surface_this_round"] == "INTERVENTION_SELECTIVITY")
    ck("no prior intervention-selectivity implementation",
       dia["prior_intervention_selectivity_hits"] == [])
    ck("derived execution lines identical",
       dia["derived_execution_lines_identical"] is True)
    ck("v3.48 published density read-only and > 0.5",
       dia["v348_published_verdict_read_only"]["intervention_density"] > 0.5)
    ck("orthogonality certificate orthogonal", orth["orthogonal"] is True)
    ck("26 planning rounds classified",
       orth["n_planning_rounds"] == 26)
    ck("one action-value round classified",
       orth["n_action_value_rounds"] == 1)
    ck("one selectivity round classified",
       orth["n_selectivity_rounds"] == 1)

    # ----- 4. prospective registration -----------------------------------
    ck("pre-registration zero episodes", spec["episodes_run"] == 0)
    ck("pre-registration 210 new seeds", spec["n_new_seeds"] == 210)
    ck("pre-registration TRAIN 0", spec["n_train_seeds"] == 0)
    ck("pre-registration 80 blind pairs", spec["n_blind_pairs"] == 80)
    ck("pre-registration authoritative overlap empty",
       spec["authoritative_overlap"] == [])
    ck("pre-registration coarse overlap empty",
       spec["coarse_scan_overlap_disclosed_non_authoritative"] == [])
    c = spec["mechanism"]["frozen_constants"]
    ck("LAMBDA frozen 0.25", c["LAMBDA"] == 0.25)
    ck("D_CLIP held fixed from v3.48 at 40.0", c["D_CLIP"] == 40.0)
    ck("GATE_TAU frozen 8.0", c["GATE_TAU"] == 8.0)
    ck("B_MAX frozen 1", c["B_MAX"] == 1)
    ck("EXEC/L inherited unchanged", c["EXEC"] == 16 and c["L"] == 32)
    ck("no fitting / no privileged state / no extra vision",
       spec["mechanism"]["training_or_fitting"] is False
       and spec["mechanism"]["privileged_state_used"] is False
       and spec["mechanism"]["extra_vision_calls"] == 0)
    ck("candidate generation / scoring / hedge / judgement unchanged",
       all(spec["mechanism"][k] is False for k in (
           "candidate_generation_changed", "scoring_changed",
           "hedge_changed", "judgement_changed")))
    ck("criteria C1-C5 unchanged wording except mechanism name",
       set(CRITERIA_KEYS) == set(spec["criteria"].keys()))
    ck("tier rule unchanged",
       spec["tier_rule"] == "5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
                           "otherwise TIER-3 NEGATIVE")
    ck("statistic unchanged (80 pairs, McNemar exact, CP CI)",
       spec["statistical_protocol"]["n_blind_pairs"] == 80
       and "McNemar exact" in spec["statistical_protocol"]["primary"]
       and "Clopper-Pearson" in spec["statistical_protocol"]["ci"])
    ck("exactly ONE blind test",
       spec["statistical_protocol"]["n_blind_tests"] == 1)
    ck("meta rule has 7 rounds",
       len(spec["meta_analysis_rule"]["rounds"]) == 7)
    ck("meta rule descriptive only",
       spec["meta_analysis_rule"]["descriptive_only"] is True
       and spec["meta_analysis_rule"]["cannot_change_any_tier"] is True)
    ck("CAL permanently excluded",
       any("PERMANENTLY EXCLUDED" in h
           for h in spec["honesty_commitments"]))
    ck("DEV descriptive and not merged",
       any("DESCRIPTIVE ONLY" in h
           for h in spec["honesty_commitments"]))
    ck("significant worsening red line present",
       any("significant WORSENING" in h
           for h in spec["honesty_commitments"]))
    ck("no constant fitted from v3.48 outcome",
       spec["registration_disclosure"]["constants_not_fitted_from_v348_outcome"]
       is True)
    ck("v3.48 never re-run or rescued",
       any("NEVER re-run" in h for h in spec["honesty_commitments"]))

    # ----- 5. runner derivation ------------------------------------------
    ck("runner derivation zero episodes", der["episodes_run"] == 0)
    ck("frozen 110 sha unchanged",
       der["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("10 exact substitutions", der["n_substitutions"] == 10)
    ck("runner compiles", der["compile_ok"] is True)
    ck("signal held fixed from v3.48",
       der["signal_held_fixed_from_v348"] is True)
    ck("zero extra vision / zero privileged state",
       der["zero_extra_vision_calls"] and der["zero_privileged_state"]
       and der["zero_training"])
    ck("derived runner file exists",
       os.path.isfile(os.path.join(SDIR, "434_pusht_ibc.py")))
    ck("derived runner sha matches certificate",
       sha(os.path.join(SDIR, "434_pusht_ibc.py")) ==
       der["derived_sha256"])

    # ----- 6. PROBE -------------------------------------------------------
    ck("PROBE zero new episodes in verdict",
       probe["episodes_run_by_this_script"] == 0)
    ck("PROBE bit identity", probe["bit_identity"] is True)
    ck("PROBE bit-identity certificate has no differences",
       bit["differences"] == [])
    ck("PROBE OFF inert", probe["off_inert_field"] is True)
    ck("PROBE ON gate triggered",
       sum(probe["on_activation"]["gate_trigger_steps"]) > 0)
    ck("PROBE ON changed action",
       sum(probe["on_activation"]["action_changed_steps"]) > 0)
    ck("PROBE ON policy changed",
       probe["on_activation"]["policy_changed_on_probe"] is True)
    ck("PROBE budget respected",
       all(b <= c2 for b, c2 in zip(
           probe["on_activation"]["budget_used_chunks"],
           probe["on_activation"]["cv0_valid_chunks"])))
    ck("PROBE is NOT a result", probe["probe_is_a_result"] is False)
    ck("PROBE constants not tuned",
       "No frozen constant may be changed" in probe["probe_outcome_note"])

    # ----- 7. blind must still run ---------------------------------------
    ck("no blind result exists before the gate",
       not glob.glob(os.path.join(PDIR, "v349_B?_*.json")))
    ck("no verdict exists before the gate",
       not os.path.isfile(os.path.join(PDIR, "v349_verdict.json")))
    ck("prediction is not a gate", True)

    n_pass = sum(1 for x in checks if x["passed"])
    gate = {
        "certificate": "v3.49 IBC stage-2 completeness gate",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": n_pass,
        "all_pass": n_pass == len(checks),
        "blind_prior": 0,
        "blind_test_must_run": True,
        "certificate_sha256": {f: sha(os.path.join(PDIR, f))
                               for f in CERTS},
        "preregistration_sha256": sha(PREREG),
        "honest_boundary": (
            "A gate pass is NOT an effect improvement.  Delta sign is NOT a "
            "verdict.  p<0.05 with Delta<0 is a significant WORSENING."),
    }
    with open(OUT_GATE, "w", encoding="utf-8") as fh:
        json.dump(gate, fh, ensure_ascii=False, indent=2, sort_keys=True)
    assert gate["all_pass"], (
        "stage-2 gate FAILED",
        [x["check"] for x in checks if not x["passed"]])

    # ----- 8. PRE-BLIND falsifiable prediction --------------------------
    pred = {
        "certificate": "v3.49 pre-registered falsifiable forecast "
                       "(attribution experiment)",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "frozen_before_blind": True,
        "prediction": {
            "predicted_no_robust_gain": True,
            "predicted_c2_pass": False,
            "predicted_tier": "TIER-3 NEGATIVE",
            "predicted_delta_sign": "UNDETERMINED",
            "predicted_attribution": "H_B_signal",
            "attribution_reasoning": (
                "v3.48's DOUBLE-COUNT risk was declared BEFORE its blind "
                "test and concerns the residual SIGNAL itself (candidate "
                "sequences were already selected by exact rollout from an "
                "estimated state containing the T centroid).  A budget and "
                "an attenuated gain reduce EXPOSURE to that signal but do "
                "not change its direction.  Therefore the pre-registered "
                "forecast is that IBC will still fail to show a robust "
                "gain, and H_B_signal will be supported.  This is a "
                "falsifiable forecast, not a stopping rule."),
            "what_would_falsify_this_prediction": (
                "A positive blind Delta with C2 passing and a Tier-1/2 "
                "verdict, or a clearly non-harmful result with C3/C4 "
                "passing, would falsify the H_B forecast and support "
                "H_A_selectivity instead."),
            "attribution_hit_rule": (
                "FROZEN BEFORE BLIND: the H_B_signal forecast counts as "
                "HIT iff the verdict is TIER-3 (no robust gain).  A "
                "TIER-1 or TIER-2 verdict FALSIFIES it and supports "
                "H_A_selectivity.  This rule is used ONLY to report "
                "forecast accuracy; it is NOT a criterion, NOT a Tier "
                "rule, and does NOT affect C1-C5 or the verdict in any "
                "way.  No post-hoc reinterpretation is permitted."),
        },
        "status": {
            "is_a_gate": False,
            "is_a_stopping_rule": False,
            "is_a_criterion": False,
            "unique_blind_test_must_run": True,
            "correct_prediction_is_not_effect_improvement": True,
            "wrong_prediction_is_published": True,
            "no_criterion_or_tier_change_after_blind": True,
        },
        "basis": (
            "Seven prior same-protocol rounds all TIER-3; v3.48 a published "
            "significant WORSENING; four independent 2026 sources warn "
            "against unconditional dense correction but do NOT establish "
            "that a gated version of THIS residual helps THIS frozen "
            "planner."),
        "honest_boundary": (
            "A prediction is NOT a result.  Delta sign is NOT a verdict.  "
            "p<0.05 with Delta<0 is a significant WORSENING, never an "
            "improvement or Tier-1/2."),
    }
    body = json.dumps(pred, ensure_ascii=False, indent=2, sort_keys=True)
    pred["content_self_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT_PRED, "w", encoding="utf-8") as fh:
        json.dump(pred, fh, ensure_ascii=False, indent=2, sort_keys=True)

    # ----- 9. seven-round meta rule frozen before blind -----------------
    meta = {
        "certificate": "v3.49 seven-round same-protocol meta-analysis RULE "
                       "(frozen before blind)",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "frozen_before_blind": True,
        "rule": spec["meta_analysis_rule"],
        "n_rounds": len(spec["meta_analysis_rule"]["rounds"]),
        "rounds": spec["meta_analysis_rule"]["rounds"],
        "n_each": 80,
        "status": {
            "descriptive_only": True,
            "cannot_change_any_single_round_tier": True,
            "is_not_a_gate": True,
            "is_not_a_stopping_rule": True,
            "final_application_occurs_after_unique_blind_verdict": True,
        },
        "honest_boundary": (
            "A meta-analysis is NOT an effect improvement and cannot "
            "change any Tier.  Delta sign is NOT a verdict."),
    }
    body = json.dumps(meta, ensure_ascii=False, indent=2, sort_keys=True)
    meta["rule_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT_META, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2, sort_keys=True)

    # ----- 10. one-and-only blind start marker --------------------------
    mark = {
        "certificate": "v3.49 UNIQUE blind test start guard",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run_by_this_script": 0,
        "one_and_only_blind_test": True,
        "n_blind_pairs": 80,
        "B1": [95400, 95439],
        "B2": [95500, 95539],
        "no_rerun": True,
        "no_seed_top_up": True,
        "no_rescue": True,
        "anchors": {
            "preregistration_sha256": sha(PREREG),
            "prediction_sha256": pred["content_self_sha256"],
            "meta_rule_sha256": meta["rule_sha256"],
            "stage2_gate_sha256": sha(OUT_GATE),
        },
        "honest_boundary": (
            "One and only one blind test.  No post-hoc change to C1-C5, "
            "Tier, statistic, seeds or constants.  Positive AND negative "
            "results are published verbatim."),
    }
    with open(OUT_MARK, "w", encoding="utf-8") as fh:
        json.dump(mark, fh, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 PRE-BLIND ===")
    print("V349 STAGE-2 GATE %d/%d all_pass %s" %
          (n_pass, len(checks), gate["all_pass"]))
    print("blind_prior 0 | blind_test_must_run True")
    print("prediction: no robust gain True | c2 False | tier TIER-3 NEGATIVE")
    print("predicted attribution: H_B_signal (falsifiable, NOT a gate)")
    print("prediction sha", pred["content_self_sha256"][:16])
    print("meta rule sha", meta["rule_sha256"][:16], "| rounds 7")
    print("blind start marker written")
    print("episodes_run 0")


CRITERIA_KEYS = ["C1", "C2", "C3", "C4", "C5"]

if __name__ == "__main__":
    main()
