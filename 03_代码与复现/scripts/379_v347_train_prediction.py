#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""379 - PRE-BLIND, pre-registered-in-advance PREDICTION from TRAIN diagnostics.

ZERO episodes.  This runs AFTER 381 (TRAIN prior fit) and BEFORE the unique
blind test.  It freezes a FALSIFIABLE FORECAST derived ONLY from the TRAIN
dispersion diagnostic and the four-round historical meta-analysis:

  dispersion_ratio > 1  =>  episode-internal hedge weights are
  initial-state-specific, no shared cross-episode direction exists, so a
  fixed TRAIN-derived prior is predicted NOT to produce a robust,
  statistically significant success-rate gain on fresh blind seeds.

HARD RED LINES:
  * This prediction is NOT a gate, NOT a stopping rule and NOT a criterion.
  * It does NOT change C1-C5, the Tier rule, the statistic, any seed pool,
    the aggregation rule a0, or any honesty commitment.
  * The unique pre-registered blind test MUST STILL RUN.
  * Whether the prediction is right or wrong is published verbatim in the
    audit as a DESCRIPTIVE comparison; it cannot change the Tier.
  * A correct prediction is NOT an effect improvement.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v347_train_prediction.json")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


pri = J("v347_cep_prior.json")
reg = J("v347_cep_preregistration.json")
mh = J("v347_meta_history.json")

# MUST be frozen BEFORE any blind result or verdict exists.
assert not glob.glob(os.path.join(PDIR, "v347_B?_*.json")), \
    "REFUSE: blind results already exist; a prediction must be PRE-blind"
assert not os.path.isfile(os.path.join(PDIR, "v347_verdict.json")), \
    "REFUSE: verdict already exists"
assert not os.path.isfile(OUT), \
    "REFUSE: prediction already frozen; NEVER rewrite a pre-blind forecast"

d = pri["dispersion_diagnostic"]
ratio = d["dispersion_ratio"]
a0_l1 = pri["a0_l1_from_uniform"]
hist = mh["pooled"]

predicted_no_robust_gain = bool(ratio is not None and ratio >= 1.0)

body = dict(
    version="v3.47",
    kind="PRE_BLIND_FALSIFIABLE_PREDICTION_FROM_TRAIN_DIAGNOSTIC",
    episodes_run=0,
    episodes_run_by_this_script=0,
    script="scripts/379_v347_train_prediction.py",
    frozen_before_blind=True,
    created_utc=datetime.datetime.utcnow().isoformat() + "Z",
    evidence_used=dict(
        source="06_pusht/v347_cep_prior.json (381) + "
               "06_pusht/v347_meta_history.json (378)",
        a0=pri["a0"],
        a0_l1_from_uniform=a0_l1,
        mean_l1_from_uniform=d["mean_l1_from_uniform"],
        mean_pairwise_l1=d["mean_pairwise_l1"],
        dispersion_ratio=ratio,
        frac_episodes_departed_uniform=
        d["frac_episodes_departed_uniform"],
        four_round_pooled_delta=hist["delta_pooled"],
        four_round_pooled_ci95=hist["delta_ci_95"],
        four_round_pooled_p=hist["mcnemar_exact_two_sided_p"],
        four_round_all_single_cis_cross_zero=
        hist["all_single_round_cis_cross_zero"]),
    reasoning=(
        "Two DIFFERENT TRAIN episodes disagree with each other MORE than "
        "each disagrees with the uniform prior (mean pairwise L1 > mean L1 "
        "from uniform, ratio >= 1). The intra-episode hedge therefore "
        "converges to INITIAL-STATE-SPECIFIC weights, not to a shared "
        "direction. A fixed cross-episode prior a0 is thus predicted to "
        "carry no transferable control information. Independently, the "
        "four historical same-protocol blind rounds all have 95% CIs "
        "crossing zero and a pooled CI crossing zero."),
    prediction=dict(
        predicted_no_robust_gain=predicted_no_robust_gain,
        predicted_tier="TIER-3 NEGATIVE",
        predicted_criterion_C2="C2 is expected to FAIL (p >= 0.05)",
        statement=(
            "The v3.47 CEP blind test is predicted NOT to yield a "
            "statistically significant, Tier-1/2 success-rate gain. This "
            "is a FORECAST, not a decision.")),
    not_a_gate=dict(
        is_stopping_rule=False,
        is_criterion=False,
        changes_C1_C5=False,
        changes_tier_rule=False,
        changes_statistic=False,
        changes_seed_pools=False,
        changes_a0=False,
        blind_test_must_still_run=True,
        statement=(
            "C1-C5, the Tier rule, McNemar exact / Clopper-Pearson, the "
            "B1+B2 seed pools and a0 are all UNCHANGED. The unique blind "
            "test runs exactly as pre-registered regardless of this "
            "forecast.")),
    honest_boundary=(
        "A correct prediction is NOT an effect improvement and NOT a "
        "positive result; it is evidence that the load-bearing hypothesis "
        "was falsifiable. A wrong prediction is published verbatim too. "
        "Either way the Tier is fixed ONLY by the pre-registered C1-C5."),
)
blob = json.dumps(body, ensure_ascii=False, sort_keys=True,
                  separators=(",", ":")).encode("utf-8")
body["prediction_self_sha256"] = hashlib.sha256(blob).hexdigest()

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, ensure_ascii=False, indent=2)

print("=== V347 PRE-BLIND FALSIFIABLE PREDICTION (ZERO EPISODES) ===")
print("a0 L1 from uniform %.6f | pairwise L1 %.6f | L1 from uniform %.6f"
      % (a0_l1, d["mean_pairwise_l1"], d["mean_l1_from_uniform"]))
print("dispersion_ratio %.6f | four-round pooled delta %+.6f CI %s p %.8f"
      % (ratio, hist["delta_pooled"], hist["delta_ci_95"],
         hist["mcnemar_exact_two_sided_p"]))
print("PREDICTION: no robust gain, expected TIER-3 NEGATIVE, "
      "C2 expected to FAIL")
print("NOT a gate / NOT a criterion / blind test MUST still run")
print("prediction_self_sha256", body["prediction_self_sha256"])
print("->", OUT)
