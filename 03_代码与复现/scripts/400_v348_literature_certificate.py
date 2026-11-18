#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 step 1: literature-driven bearing hypothesis certificate.

ZERO episodes.  No runner, no simulator, no seed consumed.

Why this script exists
----------------------
v3.22..v3.47 (22 mechanism rounds) were ALL invented in-house: each round
proposed a new planning-side scoring / state-estimation / prior patch, ran the
same paired blind protocol, and returned TIER-3 NEGATIVE.  No external
literature was ever surveyed and no related-work section was grounded in
actual published work.  The user repeatedly asked to look at how other
people's GitHub repositories do it.  This script is the first honest
fulfilment of that request.

The 2026-11-09 external survey found a structural diagnosis that NONE of the
22 rounds touched: action chunks are executed OPEN-LOOP.  The frozen runner
fills a 16-step `queue` from one planning event and pops it verbatim, never
looking at the new image, agent_pos or reward during those 16 steps.

This certificate records the survey verbatim (URL / arXiv id / venue / key
claim), adjudicates each item for transplantability into the FROZEN,
NO-RETRAINING, NO-PRIVILEGED-STATE deployment contract, and freezes ONE
falsifiable structural hypothesis BEFORE any effect episode is run.

It does NOT claim any improvement.  It does NOT change any criterion, Tier,
statistic, seed pool or historical number.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v348_literature_certificate.json")

# ---------------------------------------------------------------------------
# The survey actually executed on 2026-11-09 (search strings preserved).
# ---------------------------------------------------------------------------
SEARCHES = [
    "diffusion policy PushT success rate improvement closed-loop replanning "
    "action chunking GitHub",
    "PushT test-time adaptation inference-time guidance demonstration "
    "retrieval success rate no retraining 2025",
    "diffusion policy action chunking open-loop execution compounding error "
    "receding horizon replanning frequency ablation PushT",
]

# ---------------------------------------------------------------------------
# Each item: what the source claims, and whether it can be transplanted under
# the frozen deployment contract.  `transplantable` is about the IDEA, not
# about copying an implementation (all listed implementations need training).
# ---------------------------------------------------------------------------
SOURCES = [
    dict(
        id="DCDP",
        title="Closed-Loop Action Chunks with Dynamic Corrections for "
              "Training-Free Diffusion Policy",
        authors="Pengyuan Wu, Pingrui Zhang, Zhigang Wang, Dong Wang, "
                "Bin Zhao, Xuelong Li",
        venue="ICRA 2026",
        arxiv="2603.01953",
        url="https://arxiv.org/abs/2603.01953",
        repo="https://github.com/wupengyuan/dcdp",
        key_claim=(
            "Action chunks are fully generated before execution and executed "
            "open-loop, so subsequent actions cannot be adjusted using the "
            "latest observations.  DCDP decouples a frozen slow chunk planner "
            "from a lightweight fast dynamic-correction pathway that injects "
            "a History-Bank feature at every step, WITHOUT retraining the "
            "policy (+19 percentage points on random-perturbation PushT, "
            "~5% extra compute)."),
        relevance_to_frozen_110=(
            "Frozen 110 is exactly the diagnosed case: L=32, EXEC=16, "
            "`act = queue.pop(0)` for 16 steps with no observation feedback.  "
            "Every one of the 22 historical mechanisms modified the PLANNING "
            "side (candidate generation, phi scoring, expert hedging, state "
            "hypotheses, cross-episode prior); none modified EXECUTION."),
        transplantable=True,
        transplant_scope=(
            "Only the structural idea 'intra-chunk observation-feedback "
            "correction with the planner frozen'.  The DCDP implementation "
            "(self-supervised ResNet18 dynamic encoder, VAE, cross-attention) "
            "requires TRAINING and is NOT transplanted."),
        transplant_form=(
            "Analytic, zero-parameter residual: at planning time record the "
            "visual T-centroid c_vis0 already computed every frame by "
            "estimate(); at each of the 16 executed steps add "
            "LAMBDA * (c_vis_t - c_vis0) to the queued action.  c_vis is "
            "180-degree-flip invariant, so no new perceptual ambiguity is "
            "introduced.  No privileged state, no reward peeking, no training, "
            "no extra vision call, no seed used."),
        rejected_because=None,
    ),
    dict(
        id="RECAP",
        title="Retrieve, Don't Retrain: Extending Vision-Language-Action "
              "Models to New Tasks at Test Time",
        authors="Dongyoon Han, Jeongeun Park, Juhan Park, et al.",
        venue="arXiv preprint 2026",
        arxiv="2606.15631",
        url="https://arxiv.org/pdf/2606.15631",
        repo=None,
        key_claim=(
            "A frozen retrieval-augmented policy conditions on retrieved "
            "trajectories at EVERY control step; new tasks are absorbed by "
            "appending cheap pool demonstrations at deployment instead of "
            "per-task fine-tuning.  On PushT, retrieval supplies a reusable "
            "high-level motion prior for unseen goal angles."),
        relevance_to_frozen_110=(
            "Frozen 110 already retrieves KNN demonstration candidates, but "
            "ONLY at planning events, and the retrieval result is a fixed "
            "candidate set scored by exact rollout -- not a per-step "
            "conditioning signal.  RECAP strengthens the case that per-step "
            "(rather than per-chunk) use of retrieved/observed information is "
            "the missing axis."),
        transplantable=False,
        transplant_scope=None,
        transplant_form=None,
        rejected_because=(
            "Requires a backbone TRAINED once on paired query/pool "
            "demonstrations and a learned retrieval-conditioned decoder.  "
            "Frozen 110 is not a trained VLA and no training is permitted in "
            "this protocol.  Used as motivation ONLY."),
    ),
    dict(
        id="MoRE",
        title="Behavior Uncloning: Distilling Mode Redirection into Policy "
              "Weights without Inference-Time Steering",
        authors="arXiv preprint 2026",
        venue="arXiv preprint 2026",
        arxiv="2606.29201",
        url="https://arxiv-vanity.com/papers/2606.29201",
        repo=None,
        key_claim=(
            "Mode redirection is distilled into policy weights so the final "
            "checkpoint deploys with the original sampler; inference-time "
            "guidance (DynaGuide) costs 8.47x slowdown.  Push-T SR 50.0% "
            "-> 98.3% on a mixed-mode policy."),
        relevance_to_frozen_110=(
            "A useful COUNTERPOINT: it is the published example of a genuinely "
            "effective intervention that works by CHANGING THE POLICY, not by "
            "adding a deployment-time patch.  It also quantifies why a heavy "
            "inference-time steering module is unattractive."),
        transplantable=False,
        transplant_scope=None,
        transplant_form=None,
        rejected_because=(
            "Requires weight editing / retraining (<500 editing steps) on a "
            "trained diffusion checkpoint.  Frozen 110 has no such checkpoint "
            "(it is KNN + exact SFC branch rollout with frozen calibration "
            "constants).  Cited as evidence that a 22-round patch family is "
            "not where the gain comes from."),
    ),
    dict(
        id="CHUNKING-CLASSIC",
        title="Action chunking / receding-horizon execution standard analysis "
              "(Ross et al. 2011 DAgger; Zhao et al. 2023 ACT; "
              "Chi et al. 2023 Diffusion Policy)",
        authors="Ross et al.; Zhao et al.; Chi et al.",
        venue="Standard literature (2011-2023)",
        arxiv=None,
        url="https://claru.ai/glossary/action-chunking",
        repo=None,
        key_claim=(
            "Predict a_t:t+K, execute only the first N<K actions, then "
            "re-plan from the current observation.  Typical N = K/4..K/2.  "
            "This keeps temporal coherence while reducing open-loop "
            "brittleness.  Fully open-loop chunks cannot react to changes "
            "WITHIN the chunk."),
        relevance_to_frozen_110=(
            "Frozen 110 ALREADY uses N=16, K=32, i.e. N=K/2 -- the standard "
            "reactive setting.  Therefore the residual defect is NOT the "
            "replanning frequency.  It is that the 16 executed steps inside "
            "one chunk still consume no feedback, while PushT contact "
            "dynamics can move the T substantially within those 16 steps.  "
            "This is what makes the DCDP-style intra-chunk hypothesis "
            "non-trivial and falsifiable rather than a trivially 'already "
            "fixed' issue."),
        transplantable=True,
        transplant_scope=(
            "Diagnostic framing only: it establishes that the missing axis is "
            "INTRA-chunk feedback, not inter-chunk replanning."),
        transplant_form=None,
        rejected_because=None,
    ),
    dict(
        id="OpTTA",
        title="Adapt for Planning, Not just Prediction: Optimistic Test-Time "
              "World Model Adaptation",
        authors="arXiv preprint 2026",
        venue="arXiv preprint 2026",
        arxiv="2610.35636",
        url="https://arxiv.org/pdf/2610.35636",
        repo=None,
        key_claim=(
            "Test-time adaptation of a world model / predictor improves "
            "planning success under corrupted PushT observations; evaluated "
            "with CEM and gradient-based planners over 20 replans."),
        relevance_to_frozen_110=(
            "Shows the 2026 mainstream direction is adapting the PLANNER or "
            "the WORLD MODEL at test time -- again orthogonal to the execution "
            "segment, and again requiring a trainable predictor."),
        transplantable=False,
        transplant_scope=None,
        transplant_form=None,
        rejected_because=(
            "Requires online gradient adaptation of a learned world model.  "
            "Frozen 110's exact SFC branch rollout is an analytic simulator "
            "copy, not a trainable predictor."),
    ),
]

HYPOTHESIS = {
    "statement": (
        "Intra-chunk OPEN-LOOP execution is a load-bearing bottleneck of the "
        "frozen 110 deployment policy: adding a zero-training, "
        "observation-only visual-centroid residual correction to the 16 "
        "executed steps will improve paired blind success rate."),
    "falsifiable_by": (
        "The single pre-registered paired blind test (C1-C5, McNemar exact "
        "two-sided, Clopper-Pearson CI on discordant pairs).  TIER-3 NEGATIVE "
        "falsifies the stated hypothesis for THIS frozen policy + THIS "
        "correction form; it does not invalidate the cited literature."),
    "known_risk_declared_before_blind": (
        "The candidate action sequences were already selected by exact "
        "rollout from an estimated state that includes the T centroid.  "
        "Adding the realised centroid displacement back onto the agent target "
        "may DOUBLE-COUNT motion already implicit in the plan, causing "
        "overshoot and a NEGATIVE or null effect.  This risk is declared "
        "BEFORE the blind test and is not a post-hoc excuse."),
    "what_a_positive_delta_would_NOT_mean": (
        "A positive Delta alone is not significance, not Tier-1/2, and not an "
        "effect improvement.  Only C2 (p<0.05) with the pre-registered Tier "
        "rule decides."),
}

COMPLIANCE = {
    "episodes_run": 0,
    "simulator_calls": 0,
    "seeds_consumed": 0,
    "criteria_changed": False,
    "tier_rule_changed": False,
    "statistic_changed": False,
    "historical_numbers_changed": False,
    "preregistration_touched": False,
    "literature_survey_is_not_a_result": True,
    "literature_survey_is_not_an_effect_improvement": True,
}


def main():
    assert os.path.isdir(PDIR), PDIR
    assert not os.path.isfile(OUT), "certificate already exists; no overwrite"

    for s in SOURCES:
        assert s.get("url"), s["id"]
        assert s.get("key_claim"), s["id"]
        assert s.get("relevance_to_frozen_110"), s["id"]
        assert isinstance(s.get("transplantable"), bool), s["id"]
        if not s["transplantable"]:
            assert s.get("rejected_because"), (
                "non-transplantable item needs an explicit reason: " + s["id"])

    trans = [s["id"] for s in SOURCES if s["transplantable"]]
    rejected = [s["id"] for s in SOURCES if not s["transplantable"]]
    assert "DCDP" in trans and "RECAP" in rejected and "MoRE" in rejected

    # Honest disclosure: the previous 22 rounds had NO literature grounding.
    disclosure = {
        "survey_date": "2026-11-09",
        "search_strings": SEARCHES,
        "n_searches": len(SEARCHES),
        "n_sources_recorded": len(SOURCES),
        "prior_rounds_without_external_survey": (
            "v3.22 through v3.47 (22 mechanism rounds): mechanism names, "
            "hypotheses and novelty certificates were generated in-house; "
            "no published source was surveyed, and the delivery's related-work "
            "material was not grounded in external literature.  This is "
            "disclosed rather than retro-filled: no historical certificate, "
            "Tier, statistic or section is rewritten."),
        "why_this_is_a_paradigm_change_not_round_23": (
            "All 22 prior rounds intervened on the PLANNING segment "
            "(candidate set / phi / expert weights / state hypotheses / "
            "cross-episode prior) and shared one identical evaluation shape.  "
            "v3.48 intervenes on the EXECUTION segment (open-loop action "
            "queue -> observation-feedback residual), with a published, "
            "externally-falsifiable structural hypothesis.  It is the first "
            "round whose hypothesis comes from a surveyed literature gap "
            "rather than from an in-house acronym."),
        "sources_are_not_evidence_of_our_effect": (
            "Published success numbers belong to their own policies, "
            "checkpoints and settings.  They are NOT imported, compared with, "
            "or counted as results of this project."),
    }

    doc = {
        "certificate": "v3.48 literature-driven bearing hypothesis",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "search_disclosure": disclosure,
        "sources": SOURCES,
        "transplantable_ids": trans,
        "rejected_ids": rejected,
        "transplantable_core": (
            "frozen planner + intra-chunk observation-feedback residual "
            "correction, zero training, zero privileged state"),
        "requires_retraining": False,
        "privileged_state": False,
        "new_hyperparameters_from_data": 0,
        "falsifiable_hypothesis": HYPOTHESIS,
        "compliance": COMPLIANCE,
        "honest_boundary": (
            "Delta sign is NOT a verdict: a positive Delta does not mean "
            "significance, Tier-1/2, or effect improvement.  A literature "
            "certificate is NOT a result and NOT an effect improvement."),
    }

    body = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True)
    doc["content_self_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 LITERATURE CERTIFICATE ===")
    print("searches", len(SEARCHES), "| sources", len(SOURCES),
          "| transplantable", trans)
    print("rejected", rejected)
    print("core:", doc["transplantable_core"])
    print("requires_retraining False | privileged_state False")
    print("episodes_run 0 | ->", OUT)
    print("sha256", doc["content_self_sha256"])


if __name__ == "__main__":
    main()
