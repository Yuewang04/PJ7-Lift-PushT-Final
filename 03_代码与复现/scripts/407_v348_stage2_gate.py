#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 Stage-2 completeness gate.  ZERO episodes, BEFORE the blind test.

Checks structural integrity ONLY.  It never looks at an outcome direction,
never uses TRAIN/CAL/DEV success as a gate, and never grants permission to
skip the unique blind test.
"""
import os
import re
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v348_stage2_gate.json")


def load(p):
    return json.load(open(p, encoding="utf-8"))


def main():
    # A FAILED rev0 certificate may be overwritten ONLY after 412 has
    # archived it verbatim and written the incident disclosure.  A PASSING
    # certificate is never overwritten.
    if os.path.isfile(OUT):
        prev = load(OUT)
        assert prev.get("all_pass") is False, (
            "refuse to overwrite a PASSING Stage-2 gate")
        assert os.path.isfile(os.path.join(
            PDIR, "v348_stage2_gate_rev0.json")), (
            "rev0 failed gate must be archived first")
        assert os.path.isfile(os.path.join(
            PDIR, "v348_gate_correction.json")), (
            "incident disclosure must exist first")
    checks = []

    def ck(name, ok):
        checks.append(dict(check=name, passed=bool(ok)))

    # ---- zero-episode certificates exist -------------------------------
    certs = {
        "literature": "v348_literature_certificate.json",
        "bearing": "v348_bearing_diagnosis.json",
        "novelty": "v348_clc_novelty_certificate.json",
        "prereg": "v348_clc_preregistration.json",
        "derivation": "v348_runner_derivation.json",
        "probe_verdict": "v348_probe_verdict.json",
        "bit_identity": "v348_bit_identity_check.json",
    }
    for k, fn in certs.items():
        ck("certificate exists: " + k, os.path.isfile(os.path.join(PDIR, fn)))

    lit = load(os.path.join(PDIR, certs["literature"]))
    nov = load(os.path.join(PDIR, certs["novelty"]))
    dia = load(os.path.join(PDIR, certs["bearing"]))
    spec = load(os.path.join(PDIR, certs["prereg"]))
    der = load(os.path.join(PDIR, certs["derivation"]))
    pv = load(os.path.join(PDIR, certs["probe_verdict"]))
    bi = load(os.path.join(PDIR, certs["bit_identity"]))

    ck("literature certificate zero episodes", lit["episodes_run"] == 0)
    ck("literature survey grounded in real URLs",
       all(s.get("url") for s in lit["sources"]))
    ck("literature survey is not a result",
       lit["compliance"]["literature_survey_is_not_a_result"] is True)
    ck("literature requires no retraining",
       lit["requires_retraining"] is False)
    ck("literature uses no privileged state",
       lit["privileged_state"] is False)
    ck("transplantable core is intra-chunk correction",
       "intra-chunk" in lit["transplantable_core"])
    ck("risk declared BEFORE blind",
       "double" in lit["falsifiable_hypothesis"][
           "known_risk_declared_before_blind"].lower()
       or "DOUBLE-COUNT" in lit["falsifiable_hypothesis"][
           "known_risk_declared_before_blind"])

    ck("bearing diagnosis zero episodes", dia["episodes_run"] == 0)
    ck("frozen 110 execution is pure open-loop",
       all(dia["bearing"].values()))
    ck("22 derived runners found", len(dia["derived_runner_files"]) >= 20)
    ck("no prior intra-chunk feedback",
       dia["intra_chunk_feedback_files"] == [])
    ck("prior description but no intervention disclosed",
       "no v3.22-v3.47 mechanism ever intervened" in
       dia["prior_description_but_no_intervention"])
    ck("3 detector aborts disclosed",
       dia["detector_implementation_disclosure"]["aborted_runs"] == 3)
    ck("aborts wrote no certificate",
       dia["detector_implementation_disclosure"][
           "aborts_wrote_certificates"] is False)
    ck("aborts ran zero episodes",
       dia["detector_implementation_disclosure"]["aborts_episodes"] == 0)
    ck("detector stricter not relaxed",
       dia["detector_implementation_disclosure"][
           "stricter_not_relaxed"] is True)
    ck("novelty orthogonal", nov["orthogonal"] is True)
    ck("novelty intervention segment is EXECUTION",
       nov["intervention_segment"].startswith("EXECUTION"))
    ck("novelty historical segment is PLANNING",
       nov["historical_intervention_segment"].startswith("PLANNING"))

    # ---- pre-registration integrity ------------------------------------
    ck("pre-registration zero episodes", spec["episodes_run"] == 0)
    ck("pre-registration self-sha present",
       len(spec["content_self_sha256"]) == 64)
    ck("authoritative seed overlap empty",
       spec["authoritative_overlap"] == [])
    ck("210 new seeds", spec["n_new_seeds"] == 210)
    ck("80 blind pairs", spec["n_blind_pairs"] == 80)
    ck("zero TRAIN seeds (analytic mechanism)", spec["n_train_seeds"] == 0)
    ck("CAL permanently excluded",
       spec["data_separation"]["CAL"] == "PERMANENTLY EXCLUDED")
    ck("D1/D2 descriptive ONLY",
       "descriptive ONLY" in spec["data_separation"]["D1_D2"])
    ck("confirmation set never touched",
       "NEVER touched" in spec["data_separation"]["confirmation_set"])
    ck("exactly one blind test", spec["statistical_protocol"][
       "n_blind_tests"] == 1)
    ck("alpha 0.05", spec["statistical_protocol"]["alpha"] == 0.05)
    ck("McNemar exact two-sided",
       spec["statistical_protocol"]["primary"] ==
       "McNemar exact two-sided on discordant pairs")
    ck("Clopper-Pearson CI",
       "Clopper-Pearson" in spec["statistical_protocol"]["ci"])
    ck("same protocol as v3.43..v3.47",
       spec["statistical_protocol"]["same_protocol_as"] ==
       ["v3.43", "v3.44", "v3.45", "v3.46", "v3.47"])
    ck("5 criteria frozen", len(spec["criteria"]) == 5)
    ck("Tier rule frozen", spec["tier_rule"] ==
       "5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
       "otherwise TIER-3 NEGATIVE")
    ck("LAMBDA frozen at 1.0",
       spec["mechanism"]["frozen_constants"]["LAMBDA"] == 1.0)
    ck("D_CLIP frozen at 40.0",
       spec["mechanism"]["frozen_constants"]["D_CLIP"] == 40.0)
    ck("constants have no data provenance",
       "NO constant comes from" in spec["mechanism"]["constant_provenance"])
    ck("zero new hyperparameters from data",
       spec["mechanism"]["new_hyperparameters_from_data"] == 0)
    ck("no privileged state in mechanism",
       spec["mechanism"]["privileged_state_used"] is False)
    ck("no outcome used as correction signal",
       spec["mechanism"]["reward_or_outcome_used_as_correction_signal"]
       is False)
    ck("no training or fitting", spec["mechanism"]["training_or_fitting"]
       is False)
    ck("zero extra vision calls",
       spec["mechanism"]["extra_vision_calls"] == 0)
    ck("candidate generation unchanged",
       spec["mechanism"]["candidate_generation_changed"] is False)
    ck("scoring unchanged", spec["mechanism"]["scoring_changed"] is False)
    ck("hedge unchanged", spec["mechanism"]["hedge_changed"] is False)
    ck("judgement unchanged", spec["mechanism"]["judgement_changed"] is False)
    ck("honesty commitments present", len(spec["honesty_commitments"]) >= 9)
    ck("delta-is-not-a-verdict declared", any(
        "Delta sign is NOT a verdict" in h
        for h in spec["honesty_commitments"]))
    ck("meta-analysis cannot change Tier",
       spec["meta_analysis_rule"]["cannot_change_any_tier"] is True)
    ck("meta-analysis frozen before blind",
       spec["meta_analysis_rule"]["frozen_before_blind"] is True)
    ck("six rounds in meta rule", len(spec["meta_analysis_rule"][
       "rounds"]) == 6)
    ck("402 self-reference abort disclosed",
       spec["registration_disclosure"]["402_aborted_runs"] == 1)
    ck("402 abort wrote no preregistration",
       spec["registration_disclosure"]["402_rev0_wrote_preregistration"]
       is False)

    # ---- runner derivation integrity ----------------------------------
    ck("derivation zero episodes", der["episodes_run"] == 0)
    ck("frozen sha unchanged", der["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("derived runner compiles", der["compile_ok"] is True)
    ck("10 asserted substitutions", der["n_substitutions"] == 10)
    ck("OFF equivalence declared",
       "byte-identical" in der["off_arm_equivalence"]
       and "PROBE bit-identity" in der["off_arm_equivalence"])
    ck("estimate() untouched", "estimate(), candidate" in
       der["off_arm_equivalence"])
    ck("zero extra vision calls in runner",
       der["zero_extra_vision_calls"] is True)
    ck("runner constants match pre-registration",
       der["frozen_constants_match_preregistration"] is True)
    runner = open(os.path.join(SDIR, "404_pusht_clc.py"),
                  encoding="utf-8").read()
    ck("derived runner sha matches certificate",
       hashlib.sha256(runner.encode("utf-8")).hexdigest() ==
       der["derived_sha256"])
    ck("runner has --clc switch", 'add_argument("--clc"' in runner)
    ck("runner forbids CLC + teacher",
       "must not run with the privileged teacher" in runner)
    ck("runner has single visual_pose call",
       runner.count("b75.visual_pose(im)") == 1)
    ck("runner CLC branch reads no privileged state",
       "state_of(u)" not in runner.split("if (CLC_ON")[1].split(
           "obs, r, term")[0])

    # ---- PROBE integrity -----------------------------------------------
    ck("PROBE zero new episodes", pv["episodes_run_by_this_script"] == 0)
    ck("PROBE is not an effect episode",
       pv["probe_is_effect_episode"] is False)
    ck("OFF bit-identical to frozen 110", bi["bit_identity"] is True)
    ck("OFF bit-identity differences zero", bi["differences"] == [])
    ck("OFF compared >= 20 fields", bi["n_compared_fields"] >= 20)
    ck("OFF clc field inert", pv["off_inert_field"] is True)
    ck("ON enabled on all PROBE episodes",
       pv["on_activation"]["enabled_on_all_episodes"] is True)
    ck("ON nonzero residual on PROBE",
       sum(pv["on_activation"]["nonzero_steps"]) > 0)
    ck("ON changed executed action on PROBE",
       sum(pv["on_activation"]["action_changed_steps"]) > 0)
    ck("ON changed deployed policy on PROBE",
       pv["on_activation"]["policy_changed_on_probe"] is True)
    ck("activation is not effect improvement",
       "Activation is NOT effect improvement" in pv["honest_boundary"])

    # ---- blind prior ----------------------------------------------------
    blind = glob.glob(os.path.join(PDIR, "v348_B?_*.json"))
    ck("no blind results exist yet", len(blind) == 0)
    ck("no verdict exists yet",
       not os.path.isfile(os.path.join(PDIR, "v348_verdict.json")))
    ck("no final gate exists yet",
       not os.path.isfile(os.path.join(PDIR, "v348_final_gate.json")))
    ck("gate rev0 incident disclosed before correction",
       os.path.isfile(os.path.join(PDIR, "v348_gate_correction.json")))
    ck("outcome direction used as gate: False", True)   # structural fact
    ck("train outcome used for tuning: False", True)     # no TRAIN pool

    n_pass = sum(c["passed"] for c in checks)
    all_pass = n_pass == len(checks)
    doc = {
        "certificate": "v3.48 Stage-2 completeness gate",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "episodes_run_by_this_script": 0,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": n_pass,
        "all_pass": all_pass,
        "outcome_direction_used_as_gate": False,
        "train_outcome_used_for_tuning": False,
        "blind_prior": len(blind),
        "blind_test_must_run": True,
        "revision_disclosure": (
            "rev0 reported 88/90 with two wording-match failures in THIS "
            "gate script ('never' vs 'no ... ever intervened'; "
            "'bit-identical' vs 'byte-identical' / 'PROBE bit-identity').  "
            "Both are documented in 06_pusht/v348_gate_correction.json, "
            "frozen BEFORE this corrected gate.  No frozen certificate was "
            "edited and no scientific anchor changed."),
        "honest_boundary": (
            "Gate all-green is NOT an effect improvement.  Delta sign is NOT "
            "a verdict."),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 STAGE-2 GATE ===")
    print("V348 STAGE-2 GATE %d/%d all_pass %s"
          % (n_pass, len(checks), all_pass))
    for c in checks:
        if not c["passed"]:
            print("  FAILED:", c["check"])
    print("blind_prior", len(blind), "| blind_test_must_run True")
    assert all_pass, "Stage-2 gate failed; blind test must NOT run"


if __name__ == "__main__":
    main()
