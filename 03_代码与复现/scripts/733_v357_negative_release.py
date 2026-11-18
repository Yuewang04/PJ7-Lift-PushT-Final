#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""733 - v3.57 ZERO-EPISODE NEGATIVE RELEASE for ACID direction A.

730 froze the failure rule BEFORE any measurement:
  if Q1 OR Q2 fails -> zero-episode negative release, no blind test,
  no threshold relaxation, no signal substitution, no extra probes.

732 measured Q1=True, Q2=False. This script therefore CLOSES direction A.
It does not derive a runner, write a blind preregistration, consume a seed,
run an episode, change a gate, or re-score any historical result.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "results")
OUT = os.path.join(PDIR, "v357_negative_release.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


SCOPE = J(os.path.join(PDIR, "v357_scope_preregistration.json"))
ORTHO = J(os.path.join(PDIR, "v357_orthogonality.json"))
DATA = J(os.path.join(PDIR, "v357_idm_dataset.json"))
PREM = J(os.path.join(PDIR, "v357_premise_measurement.json"))

assert PREM["decision"] == "PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST"
assert PREM["Q1_idm_validity"]["pass_"] is True
assert PREM["Q2_residual_informativeness"]["pass_"] is False
assert PREM["policy_episodes_run"] == 0
assert SCOPE["policy_episodes_authorized_by_this_scope"] == 0

# hard compliance gate: the PASS branch must NOT have been opened
forbidden = [
    os.path.join(PDIR, "v357_preregistration.json"),
    os.path.join(PDIR, "v357_seed_novelty.json"),
    os.path.join(PDIR, "v357_blind_verdict.json"),
    os.path.join(PDIR, "v357_runner_derivation.json"),
    os.path.join(PDIR, "v357_off_equivalence.json"),
    os.path.join(PDIR, "v357_mechanism.json"),
    os.path.join(SDIR, "512_pusht_iac.py"),
]
forbidden += sorted(glob.glob(os.path.join(PDIR, "v357_*_s*.json")))
found = [p for p in forbidden if os.path.isfile(p)]
assert not found, "PASS-branch artifacts must not exist: %r" % found

q1 = PREM["Q1_idm_validity"]
q2 = PREM["Q2_residual_informativeness"]

cert = {
    "certificate": "V357 ZERO-EPISODE NEGATIVE RELEASE / DIRECTION A CLOSED",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "decision": PREM["decision"],
    "direction_A_closed": True,
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "input_certificates_sha256": {
        "v357_orthogonality.json": sha(os.path.join(PDIR, "v357_orthogonality.json")),
        "v357_idm_dataset.json": sha(os.path.join(PDIR, "v357_idm_dataset.json")),
        "v357_premise_measurement.json": sha(
            os.path.join(PDIR, "v357_premise_measurement.json")),
        "V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md": sha(
            os.path.join(RDIR, "V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md")),
    },
    "what_was_tested": (
        "Whether ACID's inverse-dynamics action-consistency residual "
        "(v3.56 section 6 direction A, the single most transferable "
        "externally-sourced hypothesis) carries information about the "
        "predicted-vs-realised coverage divergence in the frozen 110/510 "
        "exact-SFC planner."),
    "frozen_gates": PREM["frozen_gates"],
    "Q1_result": {
        "pass": True,
        "mae_idm": q1["mae_idm"],
        "mae_constant_baseline": q1["mae_constant_baseline"],
        "relative_improvement": q1["relative_improvement"],
        "pearson_corr": q1["pearson_corr"],
        "n_held_out": q1["n_held_out"],
        "interpretation": (
            "The IDM IS learnable: held-out MAE 0.006253 vs constant "
            "baseline 0.160911 (96.11% improvement), Pearson 0.9992 on "
            "960 held-out transitions. So the failure is NOT 'we could not "
            "train an IDM'."),
    },
    "Q2_result": {
        "pass": False,
        "n_valid_pairs": q2["n_valid_pairs"],
        "residual_std": q2["residual_std"],
        "spearman_rho": q2["spearman_rho"],
        "permutation_p_two_sided": q2["permutation_p_two_sided"],
        "n_permutations": q2["n_permutations"],
        "quartile_gap": q2["quartile_gap"],
        "component_checks": {
            "std_ok": q2["std_ok"], "rho_ok": q2["rho_ok"],
            "p_ok": q2["p_ok"], "quartile_ok": q2["quartile_ok"],
            "n_ok": q2["n_ok"]},
        "interpretation": (
            "The residual is NOT degenerate (std 0.00151 > 1e-6) and the "
            "sample is ample (480 valid pairs, 2000 frozen permutations), "
            "yet Spearman rho = +0.05036 is far below the frozen 0.15 floor "
            "and the two-sided permutation p = 0.27936. The quartile gap "
            "is positive (+0.00376) but tiny. This is a STRUCTURAL "
            "decoupling, not a power failure."),
    },
    "mechanism_level_attribution": (
        "ACID (arXiv:2607.02403v2) assumes a LEARNED visual world model "
        "whose predicted intermediate transitions can be physically "
        "unrealisable; an inverse-dynamics check then detects those "
        "hallucinations. The frozen 110/510 planner does NOT have a learned "
        "world model: 86_pusht_bcp.py::rollout calls fast_step on the SAME "
        "pymunk simulator that generated the IDM training transitions. "
        "Consequently the conditioning action is almost perfectly "
        "recoverable from (o_t, o_{t+1}) (Q1 corr 0.9992) for every "
        "candidate regardless of state-estimation error, and the residual "
        "cannot track the coverage divergence that actually comes from "
        "single-frame state estimation. The most transferable-looking "
        "external direction therefore rests on a premise that is FALSE in "
        "this project. This is a real, publishable result obtained by "
        "reading the original paper rather than copying its module."),
    "what_was_NOT_done": [
        "no policy episode (0), no success-rate measurement",
        "no blind preregistration, no seed pool, no seed consumption",
        "no derived 512 runner, no OFF-equivalence or mechanism certificate",
        "no threshold relaxation, no signal substitution, no extra probes",
        "no post-hoc gate or decision-rule change",
        "no new Tier, no new delta, no new p value, no CI",
        "no re-scoring / pooling / seed top-up of v3.53, v3.54 or v3.55",
    ],
    "why_no_blind_test": (
        "Opening a unique pre-registered blind test after the frozen "
        "zero-episode falsification gate failed would be exactly the "
        "'keep patching until something clears' behaviour that the v3.56 "
        "meta-analysis identified as the reason 11 of 12 rounds were "
        "TIER-3. The gate is enforced verbatim."),
    "next_falsifiable_directions_NOT_AUTHORIZED": [
        {
            "id": "B",
            "source": "S3 VLA-Corrector, as attributed in v3.56 section 4",
            "hypothesis": (
                "Since the real gap is single-frame state-estimation error "
                "propagating through an open-loop chunk, the missing "
                "components are ONLINE drift detection against observed "
                "visual/reward evolution plus recovery replanning, not a "
                "planner-cost residual. v3.55 CAC implemented only static "
                "one-shot commitment shortening and was TIER-3 NEGATIVE "
                "(4/5)."),
            "caveat": (
                "Requires a trustworthy predicted-vs-observed evolution "
                "signal; must be established by a NEW zero-episode premise, "
                "not assumed."),
        },
        {
            "id": "C-lite",
            "source": "v3.56 meta-analysis reason_2 + S1/S5/S7",
            "hypothesis": (
                "All 12 published rounds kept the same frozen handcrafted "
                "planner. The only TIER-1 line (v3.53 -> v3.54) introduced a "
                "genuinely TRAINED component on a NEW load-bearing surface "
                "(single-frame visual state estimation). A learned "
                "chunk-value / planning objective is the next genuinely "
                "unchanged surface."),
            "caveat": (
                "Must not touch the frozen 17/20 vs 7/20 main-line "
                "comparability without separate authorisation."),
        },
    ],
    "next_round_requirements": (
        "Any new effect experiment requires a FRESH disjoint seed pool, a "
        "NEW zero-episode premise, a NEW prospective preregistration with "
        "C1-C5 / Tier rules frozen verbatim, and ONE unique blind test. "
        "This round authorises NONE of that."),
    "honesty_boundary": (
        "This round produced NO effect improvement, NO new success rate, "
        "NO new Tier, and NO deployable lift. Premise pass, orthogonality, "
        "IDM quality, mechanism activation, teacher gain, headroom, DEV "
        "positivity, audit green, archive md5 and 300 DPI figures are "
        "NONE of them an effect improvement. v3.54 TIER-1 remains the "
        "project's only deployable statistically significant positive "
        "effect; v3.53 and v3.55 remain TIER-3 NEGATIVE (4/5)."),
    "history_untouched": PREM["history_untouched"],
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
    "blind_test_opened": False,
    "seeds_consumed": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 NEGATIVE RELEASE", cert["decision"])
print("direction_A_closed", cert["direction_A_closed"])
print("blind_test_opened", cert["blind_test_opened"],
      "seeds_consumed", cert["seeds_consumed"],
      "policy_episodes_run", cert["policy_episodes_run"])
print("Q1 corr %.4f | Q2 rho %+.5f p %.5f n %d" %
      (q1["pearson_corr"], q2["spearman_rho"],
       q2["permutation_p_two_sided"], q2["n_valid_pairs"]))
