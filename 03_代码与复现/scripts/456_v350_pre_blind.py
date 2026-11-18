"""v3.50 pre-blind freeze: stage-2 gate + prediction + meta rule + blind marker.

ZERO episodes. Must pass BEFORE the unique blind test is allowed to start.
All four certificates are written only if the gate is fully green.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import sys

P = "06_pusht/"
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
W = lambda n, d: json.dump(d, open(os.path.join(P, n), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1, sort_keys=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
SHA = lambda b: hashlib.sha256(b).hexdigest()

checks = []


def ck(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond), "detail": str(detail)[:180]})
    return bool(cond)


# ---------------------------------------------------------------- certificates
lit = J("v350_external_sources_certificate.json")
dia = J("v350_bearing_diagnosis.json")
orth = J("v350_orthogonality_certificate.json")
spec = J("v350_tca_preregistration.json")
der = J("v350_runner_derivation.json")
bit = J("v350_bit_identity_check.json")
probe = J("v350_probe_verdict.json")

ck("external certificate episodes_run 0", lit["episodes_run"] == 0)
ck("external certificate 28 real source files", lit["n_source_files"] == 28)
ck("external certificate 487951 source bytes", lit["source_bytes"] == 487951)
ck("external certificate 4 sources", lit["n_sources"] == 4)
ck("external certificate >=3 transplantable",
   len(lit["transplantable_structures"]) >= 3)
ck("external certificate zero retraining",
   lit["requires_retraining"] is False)
ck("external certificate zero privileged state",
   lit["privileged_state"] is False)
ck("external certificate no fitted hyperparameters",
   lit["new_hyperparameters_fitted_from_any_outcome"] is False)
ck("external certificate non-peer-reviewed flagged",
   len(lit["non_peer_reviewed_sources_flagged"]) >= 1)
ck("external certificate rejected reasons recorded",
   len(lit["rejected"]) >= 2)

ck("bearing diagnosis episodes_run 0", dia["episodes_run"] == 0)
ck("bearing surface is TEMPORAL_COMPOSITION",
   "TEMPORAL_COMPOSITION" in dia["bearing_surface_this_round"])
ck("bearing diagnosis code-level prior hits 0",
   len(dia["prior_temporal_composition_hits_code_level"]) == 0)
ck("bearing diagnosis orthogonal True", dia["orthogonal"] is True)
ck("frozen 110 no-overwrite fact recorded",
   "queue = list(seq_exec)" in dia["frozen_110_code_facts"]["line_410"])
ck("orthogonality certificate True", orth["orthogonal"] is True)
ck("orthogonality prior temporal rounds 0",
   orth["n_temporal_composition_rounds_before_this"] == 0)

# ---------------------------------------------------------------- prereg
K = spec["constants"]
ck("prereg episodes_run 0", spec["episodes_run"] == 0)
ck("prereg status FROZEN",
   spec["status"] == "FROZEN BEFORE ANY EFFECT EPISODE")
ck("STRIDE 8", K["STRIDE"] == 8)
ck("BLEND_STEPS 4", K["BLEND_STEPS"] == 4)
ck("BLEND_WEIGHT 0.5", K["BLEND_WEIGHT"] == 0.5)
ck("never modify committed actions",
   K["NEVER_MODIFY_COMMITTED_ACTIONS"] is True)
ck("apply only to eligible future",
   K["APPLY_ONLY_TO_ELIGIBLE_FUTURE"] is True)
ck("zero training", K["ZERO_TRAINING"] is True)
ck("zero privileged state", K["ZERO_PRIVILEGED_STATE"] is True)
ck("EXEC 16 / L 32", K["EXEC"] == 16 and K["L"] == 32)
ck("constant derivation forbids fitting",
   "NOT fitted" in spec["constant_derivation"]["BLEND_WEIGHT"])
ck("constant derivation forbids back-inference",
   "back-infer" in " ".join(spec["red_lines"]))
ck("210 new seeds", spec["seed_novelty"]["n_new_seeds"] == 210)
ck("TRAIN 0", spec["seed_novelty"]["n_train_seeds"] == 0)
ck("80 blind pairs", spec["seed_novelty"]["n_blind_pairs"] == 80)
ck("authoritative seed overlap empty",
   spec["seed_novelty"]["authoritative_overlap"] == [])
ck("coarse overlap disclosed",
   len(spec["seed_novelty"]["coarse_overlap_disclosed_non_authoritative"]) >= 1)
ck("seed pools 96000/96539",
   spec["seed_pools"]["PROBE"]["lo"] == 96000
   and spec["seed_pools"]["B2"]["hi"] == 96539)
ck("C1-C5 present", len(spec["criteria"]) == 5)
ck("C5 requires nonzero fusion",
   "nonzero fusion" in spec["criteria"]["C5"])
ck("tier rule unchanged",
   "5/5 -> TIER-1; 4/5 with C2 -> TIER-2" in spec["tier_rule"])
ck("McNemar exact two-sided",
   "McNemar exact two-sided" in spec["statistics"]["test"])
ck("alpha 0.05", spec["statistics"]["alpha"] == 0.05)
ck("CAL permanently excluded", spec["two_stage"]["cal_permanently_excluded"] is True)
ck("DEV is not a gate", spec["two_stage"]["dev_is_not_a_gate"] is True)
ck("unique blind pools declared",
   "unique blind" in spec["statistics"]["blinded"])
ck("no rerun / no top-up",
   "no rerun" in spec["statistics"]["blinded"])
ck("prediction frozen before blind",
   spec["prediction"]["frozen_before_blind"] is True)
ck("predicted no robust gain",
   spec["prediction"]["predicted_no_robust_gain"] is True)
ck("predicted C2 false", spec["prediction"]["predicted_c2_pass"] is False)
ck("predicted TIER-3 NEGATIVE",
   spec["prediction"]["predicted_tier"] == "TIER-3 NEGATIVE")
ck("honesty: delta>0 is not gain",
   any("Delta > 0 is only a numeric direction" in x
       for x in spec["honesty_boundaries"]))
ck("honesty: significant harm is not gain",
   any("significant HARM" in x for x in spec["honesty_boundaries"]))
ck("honesty: continuity is not gain",
   any("Improved continuity" in x for x in spec["honesty_boundaries"]))
ck("honesty: incomparable success rates",
   any("incomparable" in x for x in spec["honesty_boundaries"]))
ck("red lines >= 6", len(spec["red_lines"]) >= 6)
ck("meta rule 8 rounds", spec["meta_rule"]["n_rounds"] == 8)
ck("meta rule includes v3.50 TCA",
   "v3.50 TCA" in spec["meta_rule"]["rounds"])
ck("meta DESCRIPTIVE ONLY",
   spec["meta_rule"]["status"] == "DESCRIPTIVE ONLY")
ck("meta cannot change any tier",
   spec["meta_rule"]["cannot_change_any_tier"] is True)

# ---------------------------------------------------------------- runner
ck("runner derivation episodes_run 0", der["episodes_run"] == 0)
ck("frozen 110 sha unchanged",
   der["frozen_sha256"] ==
   "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
ck("10 exact substitutions", der["n_substitutions"] == 10)
ck("runner compile OK", der["compile_ok"] is True)
ck("OFF equivalence declared",
   der["off_equivalence"]["TCA_ON_default_False"] is True
   and der["off_equivalence"]["blend_guarded_by_tca_due"] is True)
ck("estimate/phi/hedge/criterion untouched",
   all(der["off_equivalence"][k] for k in
       ("estimate_untouched", "phi_of_untouched", "hedge_untouched",
        "success_criterion_untouched")))
ck("zero extra vision calls",
   der["off_equivalence"]["zero_extra_vision_calls"] is True)
ck("never modify popped action",
   der["contract"]["never_modify_popped_action"] is True)

runner_bytes = open("scripts/454_pusht_tca.py", "rb").read()
ck("deployed runner byte-matches derivation",
   SHA(runner_bytes) == der["derived_sha256"])
ck("runner --tca flag present", b'--tca' in runner_bytes)
ck("runner default TCA_ON False", b'TCA_ON = False' in runner_bytes)
ck("runner has aligned blend", b'TCA_BLEND_WEIGHT' in runner_bytes)
ck("runner has boundary metric", b'tca_boundary_jump' in runner_bytes)

# ---------------------------------------------------------------- probe
ck("bit identity True", bit["bit_identity"] is True)
ck("bit identity differences 0", bit["differences"] == 0)
ck("probe is not a result", probe["probe_is_a_result"] is False)
ck("probe OFF inert", probe["off_inert_field"] is True)
ck("probe ON enabled", probe["on_enabled"] is True)
ck("probe mechanism activated",
   probe["policy_changed_on_probe"] is True)
ck("probe wrote zero episodes itself",
   probe["episodes_run_by_this_script"] == 0)
ck("probe DEV is not a gate", probe["dev_is_not_a_gate"] is True)
ck("probe blind must still run", probe["blind_test_must_run"] is True)

# ---------------------------------------------------------------- blind clean
import glob
b1b2 = glob.glob(os.path.join(P, "v350_B[12]_*.json"))
ck("no B1/B2 output exists before blind", len(b1b2) == 0, b1b2[:3])
ck("stage-1 pools are CAL/D1/D2 only",
   all(k in spec["two_stage"]["stage1"] for k in ("CAL", "D1/D2")))
ck("CAL permanently excluded in two-stage declaration",
   "PERMANENTLY EXCLUDED" in spec["two_stage"]["stage1"])

n_pass = sum(c["pass"] for c in checks)
gate = {
    "certificate": "V350 STAGE-2 PRE-BLIND GATE",
    "created_utc": NOW, "episodes_run": 0,
    "n_checks": len(checks), "n_pass": n_pass,
    "all_pass": n_pass == len(checks),
    "failed": [c for c in checks if not c["pass"]],
    "checks": checks,
    "blind_prior": 0,
    "blind_test_must_run": n_pass == len(checks),
}
if not gate["all_pass"]:
    W("v350_stage2_gate_FAILED.json", gate)
    print("V350 STAGE-2 GATE %d/%d all_pass False" % (n_pass, len(checks)))
    for c in gate["failed"]:
        print("  FAILED:", c["name"], c["detail"])
    sys.exit(2)

W("v350_stage2_gate.json", gate)

# --- frozen prediction (independent copy, sha recorded in gate) -------------
pred = {
    "certificate": "V350 BLIND-PRIOR PREDICTION (FROZEN BEFORE BLIND)",
    "created_utc": NOW, "episodes_run": 0,
    "prediction": {
        "predicted_no_robust_gain": True,
        "predicted_c2_pass": False,
        "predicted_tier": "TIER-3 NEGATIVE",
        "predicted_attribution": "continuity may improve but success direction unknown",
        "prediction_hit_rule":
            "FROZEN BEFORE BLIND: hit iff (final tier startswith TIER-3) and (C2 is False). "
            "NOT a criterion; a hit is only a forecast report, never a gain.",
        "frozen_before_blind": True,
    },
    "note": "No blind data existed when this was written. A correct prediction changes no C1-C5 and no Tier.",
}
W("v350_prediction.json", pred)
pb = open(os.path.join(P, "v350_prediction.json"), "rb").read()

RULE = {
    "kind": "FIXED_EFFECT_POOLING_OF_DISCORDANT_PAIRS",
    "inclusion": (
        "all eight rounds v3.43..v3.50 included regardless of outcome; no "
        "post-hoc exclusion; inclusion frozen BEFORE the v3.50 blind test"),
    "rounds": ["v3.43 piBMA", "v3.44 TDB", "v3.45 ORB",
               "v3.46 TBF", "v3.47 CEP", "v3.48 CLC",
               "v3.49 IBC", "v3.50 TCA"],
    "protocol_requirement": {
        "N": 80, "alpha": 0.05,
        "test": "McNemar exact two-sided on discordant pairs",
        "ci": "Clopper-Pearson on discordant pairs, mapped to paired Delta",
    },
    "pooling_formula": (
        "G = sum(n_gained), L = sum(n_lost), N_tot = sum(N); "
        "delta_pooled = (G - L) / N_tot; p_hat = G / (G + L); "
        "Clopper-Pearson CI [lo, hi] on p_hat with n = G + L; "
        "mapped delta CI = [(2*lo - 1), (2*hi - 1)] * (G + L) / N_tot"),
    "heterogeneity": (
        "Cochran Q / I2 on inverse-variance weighted per-round deltas; "
        "DESCRIPTIVE ONLY, never used to re-weight the pooled delta or to "
        "change any Tier"),
    "cannot_change_any_tier": True,
    "descriptive_only": True,
    "not_a_stopping_rule": True,
}
rule_sha = SHA(json.dumps(RULE, sort_keys=True).encode())
hist = {
    "certificate": "V350 META HISTORY RULE (FROZEN BEFORE BLIND)",
    "created_utc": NOW, "episodes_run": 0,
    "frozen_before_blind": True,
    "n_rounds": 8,
    "rule": RULE, "rule_sha256": rule_sha,
    "status": {"cannot_change_any_single_round_tier": True,
               "descriptive_only": True},
    "applied_only_after_verdict": True,
    "descriptive_only": True,
}
W("v350_meta_history.json", hist)

marker = {
    "certificate": "V350 UNIQUE BLIND TEST START MARKER",
    "created_utc": NOW, "episodes_run": 0,
    "stage2_gate_all_pass": True,
    "stage2_gate": "%d/%d" % (n_pass, len(checks)),
    "prediction_sha256": SHA(pb),
    "meta_rule_sha256": rule_sha,
    "unique_blind_test": True,
    "no_rerun_no_topup_no_reseeding": True,
    "positive_and_negative_results_published_honestly": True,
}
W("v350_blind_started.json", marker)

print("V350 STAGE-2 GATE %d/%d all_pass True" % (n_pass, len(checks)))
print("blind_prior 0 | blind_test_must_run True")
print("prediction sha", SHA(pb)[:16])
print("meta rule sha", rule_sha[:16], "| rounds 8")
print("blind start marker written")
print("episodes_run 0")
