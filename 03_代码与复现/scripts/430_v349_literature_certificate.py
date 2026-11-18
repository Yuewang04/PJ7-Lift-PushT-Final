#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 step 1: SECOND external literature survey + attribution certificate.

ZERO episodes.  No runner, no simulator, no seed consumed.

Why this script exists
----------------------
v3.48 was the first round with ANY external grounding, but it surveyed only
ONE directly relevant paper (DCDP, ICRA 2026) and transplanted its headline
idea literally: an unconditional per-step residual correction.  Its unique
pre-registered blind test returned a STATISTICALLY SIGNIFICANT WORSENING
(OFF 58/80 -> ON 46/80, delta -0.1500, McNemar p=0.04277395,
95% CI [-0.264491, -0.004531], TIER-3 NEGATIVE (2/5)).

On 2026-11-09 the user again asked to read recent literature and look at how
other people do it.  The second survey (8 search strings, 15 sources) found a
convergence that v3.48 had MISSED: several 2026 works, all published BEFORE
this project's v3.48 blind test, independently predict that an unconditional,
dense, identity-gain correction is destructive.  This is disclosed honestly
rather than retro-filled: v3.48's certificate, verdict and Tier are NOT
rewritten.

This certificate records the survey verbatim (search strings / URL / arXiv id
/ venue / key claim), adjudicates transplantability under the FROZEN,
NO-RETRAINING, NO-PRIVILEGED-STATE contract, and freezes the ATTRIBUTION
question before any effect episode: is v3.48's harm caused by the SELECTIVITY
and MAGNITUDE of the intervention, or by the residual SIGNAL itself?

It does NOT claim any improvement.  It does NOT change any criterion, Tier,
statistic, seed pool or historical number.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v349_literature_certificate.json")
V348_LIT = os.path.join(PDIR, "v348_literature_certificate.json")
V348_VER = os.path.join(PDIR, "v348_verdict.json")

# ---------------------------------------------------------------------------
# The survey ACTUALLY executed on 2026-11-09 (search strings preserved).
# ---------------------------------------------------------------------------
SEARCHES = [
    "closed-loop action chunk correction observation feedback 2026 arxiv PushT",
    "action chunking intra-chunk replanning test-time adaptation 2026 arxiv",
    "diffusion policy inference-time feedback correction over-shoot 2026 GitHub",
    "PushT state-of-the-art 2026 test-time adaptation without retraining",
    "receding horizon control model predictive control residual correction "
    "observation 2026 robotics",
    "ACPPO corrector regularization ablation stepwise feedback corrector "
    "gain 2026 chunk",
    "trajectory self-verification condition-triggered intervention frozen "
    "policy Push-T 2026 inference-time agent",
    "arxiv 2606.00537 PACE phase-aware chunk execution low-speed valleys",
]

FETCHES = [
    "https://arxiv.org/abs/2609.36250",
    "https://arxiv.org/abs/2606.00537",
    "https://arxiv.org/abs/2606.18589",
]

# ---------------------------------------------------------------------------
# transplantable refers to the STRUCTURAL IDEA, never to copying code.
# All implementations listed require training unless explicitly noted.
# ---------------------------------------------------------------------------
SOURCES = [
    dict(
        id="ACPPO-Corr",
        title="Action Chunking Proximal Policy Optimization with Feedback "
              "Correction",
        authors="Sanghyun Hahn, Jonghyun Choi",
        venue="NeurIPS 2026",
        arxiv="2609.36250",
        url="https://arxiv.org/abs/2609.36250",
        repo="https://github.com/hshhahn/ACPPO",
        submitted="2026-09-28",
        key_claim=(
            "ACPPO-Corr augments a chunk planner with a stepwise feedback "
            "corrector that adjusts planned actions online within each "
            "chunk.  Ablations show moderate chunk lengths work best and "
            "that CORRECTOR REGULARIZATION IS IMPORTANT for balancing "
            "chunk-level planning with local feedback.  The method applies "
            "a penalty on the squared correction to discourage the "
            "corrector from DOMINATING the planned action."),
        relevance_to_v348_failure=(
            "v3.48 used LAMBDA=1.0 (identity gain) on EVERY queued step, "
            "with no penalty and no budget: exactly the configuration this "
            "paper says a corrector must be regularised away from.  The "
            "paper is dated 2026-09-28, BEFORE the v3.48 blind test."),
        transplantable=True,
        transplant_scope=(
            "Only the structural conclusion that a correction must be "
            "REGULARISED (attenuated) so it cannot dominate the frozen "
            "plan.  The trained PPO corrector is NOT transplanted."),
        reject_reason=None,
    ),
    dict(
        id="GATE-EMPIRICAL",
        title="Repairing a Frozen Visuomotor Policy With Counterfactual "
              "Regret Labels & Flow Matching (technical report / blog)",
        authors="Adhitya Mohan",
        venue="Public technical blog, 2026 (NOT peer reviewed - disclosed)",
        arxiv=None,
        url="http://amohan.dev/blog/2026/repairing-frozen-visuomotor-policy-"
            "cfr-flow-matching",
        repo=None,
        submitted="2026",
        key_claim=(
            "Verbatim: 'Flow repair applied unconditionally gets 0% success "
            "across every seed, every task, every PACE setting, and every "
            "model version I tested.'  'The gate is the load-bearing "
            "component.'  'A repair layer that fires too often is worse "
            "than one that fires too rarely.  Every intervention is a "
            "chance to break a working plan.'"),
        relevance_to_v348_failure=(
            "The single most direct independent explanation of v3.48: its "
            "correction fired on 12246 of 18425 queued steps (about 66%), "
            "i.e. unconditionally and densely.  This source is explicitly "
            "marked as a NON-peer-reviewed technical blog and is used as "
            "motivation only, NOT as published evidence of any effect."),
        transplantable=True,
        transplant_scope=(
            "Only the qualitative gate / intervention-budget principle.  "
            "The learned gate, flow-matching repair head, anchor bank and "
            "counterfactual regret labels are NOT transplanted."),
        reject_reason=None,
    ),
    dict(
        id="AGENTIC-TSV",
        title="Agentic Test-Time Control for Robust Visuomotor Diffusion "
              "Policies",
        authors="IEEE ICCVDM 2026",
        venue="2026 7th International Conference on Computer Vision and "
              "Data Mining (ICCVDM), London",
        arxiv=None,
        url="https://doi.org/10.1109/ICCVDM71812.2026.11709141",
        repo=None,
        submitted="2026-08 (conference), added to Xplore 2026-10-01",
        key_claim=(
            "A TRAINING-FREE explicit inference-time loop around a FROZEN "
            "policy: observation diagnosis, CONDITION-TRIGGERED input "
            "correction, candidate action generation, INTERNAL TRAJECTORY "
            "VERIFICATION, and decision logging.  Uses a trajectory "
            "self-verification (TSV) agent for action selection.  Evaluated "
            "on Push-T; provides 'targeted robustness improvements under "
            "specific visual perturbations', explicitly framed as "
            "complementary rather than a general gain."),
        relevance_to_v348_failure=(
            "Its intervention is CONDITION-TRIGGERED, whereas v3.48's was "
            "unconditional.  It is also the only surveyed source evaluated "
            "on the SAME benchmark (Push-T) with a FROZEN policy and no "
            "retraining.  Note it reports only targeted improvements, not "
            "a broad success-rate lift."),
        transplantable=True,
        transplant_scope=(
            "Only 'condition-triggered intervention + verification/decision "
            "logging around a frozen policy'.  Its input-side visual "
            "correction agent and TSV action selector are NOT transplanted."),
        reject_reason=None,
    ),
    dict(
        id="PHYS-GATE",
        title="Can Predicted Dynamics Exist in the Physical World?",
        authors="arXiv:2606.00089",
        venue="arXiv preprint 2026",
        arxiv="2606.00089",
        url="https://arxiv.org/abs/2606.00089v1",
        repo=None,
        submitted="2026-06",
        key_claim=(
            "On Hugging Face LeRobot PushT, a physical-admissibility GATE "
            "evaluates decoded proposals with kinematic/dynamic/horizon "
            "conditions.  'Passing is not a certificate of task success; "
            "rejection identifies violation of the specified physical "
            "envelope.'  Residual-based filters and the full gate prevent "
            "87-89% of invalid proposals while preserving mean progress "
            "near 0.998."),
        relevance_to_v348_failure=(
            "Supports a REJECT/VETO (do not execute / do not correct) "
            "architecture instead of an unconditional ADDITIVE correction, "
            "and explicitly warns that a gate is not a success guarantee."),
        transplantable=True,
        transplant_scope=(
            "Only the gating / rejection stance.  Its learned admissibility "
            "conditions and AUC calibration are NOT transplanted."),
        reject_reason=None,
    ),
    dict(
        id="PACE",
        title="PACE: Phase-Aware Chunk Execution for Robot Policies with "
              "Action Chunking",
        authors="Junnan Nie, Jiayi Li, Chenghao Liu, et al.",
        venue="NeurIPS 2026",
        arxiv="2606.00537",
        url="https://arxiv.org/abs/2606.00537",
        repo="https://niejunnan25.github.io/pace-project/",
        submitted="v1 2026-05-30, v4 2026-11-03",
        key_claim=(
            "TRAINING-FREE.  'Success varies non-monotonically with the "
            "execution horizon, and the best-performing horizon differs "
            "across tasks.  These effects make a single fixed horizon "
            "unreliable.'  PACE selects execution horizons ONLINE from the "
            "predicted action chunk using prominent low-speed valleys in "
            "the predicted speed profile as candidate replanning "
            "boundaries.  RoboTwin2.0 57.8% -> 64.2%; real robot "
            "success 50.7% -> 70.4%."),
        relevance_to_v348_failure=(
            "Frozen 110 commits a FIXED EXEC=16.  PACE (v4 revised "
            "2026-11-03, six days before this survey) shows a fixed "
            "horizon is itself a load-bearing choice.  It motivates "
            "treating WHEN to intervene as a variable rather than "
            "intervening at every step."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "PACE's default threshold is CALIBRATED FROM EACH TASK'S "
            "EXISTING TRAINING DEMONSTRATIONS.  Under this project's "
            "protocol no demonstration-derived tuning is permitted, and "
            "frozen 110 is not a chunk-predicting network with a clean "
            "speed profile.  Used as motivation for intervention timing, "
            "NOT transplanted."),
    ),
    dict(
        id="VERITAS",
        title="Inference-time steering with a gradient-free visual verifier",
        authors="Mingtong Zhang, Dhruv Shah",
        venue="arXiv preprint 2026",
        arxiv="2606.18247",
        url="https://arxiv.org/abs/2606.18247",
        repo=None,
        submitted="2026-06-16",
        key_claim=(
            "A pre-trained generalist policy acts as GENERATOR and a "
            "separate gradient-free VISUAL VERIFIER scores candidate "
            "actions at inference time.  The verifier FILTERS AND STEERS "
            "what the policy already does; the policy is not corrected "
            "after the fact or retrained between episodes."),
        relevance_to_v348_failure=(
            "Supports verification/selection as an alternative to direct "
            "additive correction of the committed action."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a separately pre-trained visual verifier.  No "
            "training is permitted under the frozen contract; motivation "
            "only."),
    ),
    dict(
        id="DREAM-Chunk",
        title="DREAM-Chunk: Reactive Action Chunking with Latent World Model",
        authors="Wenxi Chen, Kaidi Zhang, Chi Lin, et al.",
        venue="arXiv preprint 2026",
        arxiv="2606.18589",
        url="https://arxiv.org/abs/2606.18589",
        repo=None,
        submitted="2026-06-17",
        key_claim=(
            "At test time sample MULTIPLE candidate action chunks, roll "
            "out their predicted latent futures, and select actions from "
            "the chunk whose PREDICTED STATE BEST MATCHES THE OBSERVED "
            "ROLLOUT.  Test-time scaling; no policy fine-tuning.  Gains "
            "appear especially when demonstrations contain corrective "
            "behaviours."),
        relevance_to_v348_failure=(
            "Observation-driven verification of a committed plan, rather "
            "than adding a residual to the action.  Frozen 110 already "
            "generates multiple diverse candidates at planning events, "
            "which makes this direction structurally interesting for a "
            "LATER round, but not this one."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a learned LATENT WORLD MODEL to roll out predicted "
            "futures.  Frozen 110's rollout is an analytic SFC branch "
            "simulator, not a learned latent predictor, and no training "
            "is permitted."),
    ),
    dict(
        id="DSDyn-VLA",
        title="DSDyn-VLA: Dual-Stream Dynamic Manipulation Framework",
        authors="Wenhao Li et al.",
        venue="arXiv preprint 2026",
        arxiv="2609.39198",
        url="https://export.arxiv.org/abs/2609.39198v1",
        repo=None,
        submitted="2026-09-30",
        key_claim=(
            "Slow Flow-Planner + fast Res-Refiner, a lightweight RL policy "
            "injecting high-frequency closed-loop residual corrections "
            "into planned chunks based on real-time observations."),
        relevance_to_v348_failure=(
            "Confirms residual closed-loop correction is mainstream in "
            "2026, but always as a TRAINED module; also names the same "
            "open-loop control gap."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Res-Refiner is a learned RL policy; requires training.  "
            "Motivation only."),
    ),
    dict(
        id="DVAC",
        title="Denoising Tells When to Replan: Denoising-Variance Adaptive "
              "Chunking for Flow-Based Robot Policies",
        authors="arXiv:2606.03847",
        venue="arXiv preprint 2026",
        arxiv="2606.03847",
        url="https://arxiv.org/abs/2606.03847",
        repo=None,
        submitted="2026-06",
        key_claim=(
            "Test-time adaptive execution horizon from the VARIANCE of "
            "clean-action estimates over final denoising steps; executes "
            "the stable low-variance prefix and replans before "
            "high-variance future actions."),
        relevance_to_v348_failure=(
            "Independent evidence that a fixed execution horizon is "
            "suboptimal and that a policy-internal signal can drive "
            "adaptive chunking."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a FLOW/DIFFUSION denoising trajectory.  Frozen 110 "
            "is KNN + exact SFC branch rollout with no denoising process; "
            "no such variance signal exists."),
    ),
    dict(
        id="VLA-Feedback",
        title="Catch Me If You Can: Real-Time Feedback Denoising for "
              "Responsive VLAs",
        authors="Luis Sentis, Mingyo Seo, Xingru Zhou, Yiheng Ji",
        venue="arXiv preprint 2026",
        arxiv="2609.21022",
        url="https://arxiv.org/abs/2609.21022v1",
        repo="https://vla-feedback.github.io",
        submitted="2026-09-17",
        key_claim=(
            "Retains the FINAL DENOISING STEP as a lightweight feedback "
            "interface so each action can be corrected using the latest "
            "observation before execution.  Dynamic simulation success "
            "27.5% -> 85.0%."),
        relevance_to_v348_failure=(
            "Also a two-timescale frozen-planner + fast feedback design, "
            "but the feedback interface is inside the diffusion sampler."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a diffusion-based VLA whose denoising step can be "
            "reused as an interface.  Frozen 110 has no diffusion sampler."),
    ),
    dict(
        id="AdaJEPA",
        title="AdaJEPA: adaptive latent world models in an MPC loop",
        authors="Meta FAIR / NYU (Yann LeCun et al.)",
        venue="arXiv preprint 2026",
        arxiv="2606.32026",
        url="https://www.embodiedglobal.com/en/article/adajepa-lecun-jepa-"
            "adaptive-world-model-mpc-online-adaptation",
        repo=None,
        submitted="2026-07",
        key_claim=(
            "Online single-gradient-step adaptation of a few encoder / "
            "predictor layers from a 5-transition replay buffer, then "
            "immediate replanning; >20 absolute success points on pushing "
            "tasks under distribution shift."),
        relevance_to_v348_failure=(
            "Shows the 2026 mainstream adapts the WORLD MODEL, not the "
            "committed action, and that this needs gradient updates."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires online GRADIENT updates to a learned world model. "
            "Frozen 110 has no trainable predictor."),
    ),
    dict(
        id="EAPN",
        title="Execution-Aligned Progressive Noise for Consistent "
              "Asynchronous Replanning",
        authors="Di Wu, Ping Liu, Xuhua Chen, et al.",
        venue="arXiv preprint 2026",
        arxiv="2610.06090",
        url="https://www.arxiv.org/abs/2610.06090",
        repo=None,
        submitted="2026-10-05",
        key_claim=(
            "Propagates a shared noise trajectory aligned with actual "
            "execution displacement so new chunks continue from "
            "execution-consistent generative states."),
        relevance_to_v348_failure=(
            "Relevant to cross-chunk consistency, but orthogonal to a "
            "non-generative frozen planner."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a generative policy with a structured noise "
            "trajectory.  Not applicable."),
    ),
    dict(
        id="FlowBender",
        title="FlowBender: Feedback-Aware Training for Self-Correcting "
              "Conditional Flows",
        authors="Daniel Gilo, Sven Elflein, Ido Sobol, Or Litany",
        venue="arXiv preprint 2026",
        arxiv="2606.20404",
        url="https://arxiv.org/abs/2606.20404",
        repo="https://flow-bender.github.io/",
        submitted="2026-06",
        key_claim=(
            "Trains the network to use its own alignment error as a "
            "first-class input: an unguided look-ahead pass estimates the "
            "clean signal, a task-specific deviation is computed, and a "
            "refinement pass produces a corrected velocity."),
        relevance_to_v348_failure=(
            "Illustrates that learning WHEN and HOW MUCH to correct is a "
            "trained capability, not a free constant."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires TRAINING a correction policy.  Motivation only."),
    ),
    dict(
        id="DCDP-REVISITED",
        title="Closed-Loop Action Chunks with Dynamic Corrections for "
              "Training-Free Diffusion Policy",
        authors="Pengyuan Wu, Pingrui Zhang, Zhigang Wang, et al.",
        venue="ICRA 2026, Vienna",
        arxiv="2603.01953",
        url="https://github.com/wupengyuan/dcdp",
        repo="https://github.com/wupengyuan/dcdp",
        submitted="2026-06 (conference), Xplore 2026-09-30",
        key_claim=(
            "v3.48's ONLY literature anchor: frozen slow chunk planner + "
            "lightweight per-step dynamic correction, +19pp on dynamic "
            "PushT, ~5% extra compute.  Full method uses a self-supervised "
            "dynamic feature encoder + VAE + cross-attention, TRAINED "
            "once; only the diffusion policy is frozen at inference."),
        relevance_to_v348_failure=(
            "v3.48 transplanted ONLY the headline 'add a per-step "
            "observation residual' and DROPPED the trained dynamic "
            "encoder that decides WHAT and HOW MUCH correction to inject. "
            "This second survey makes that omission explicit: the "
            "published gain is not attributable to an unstructured "
            "identity-gain residual."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Already used in v3.48.  Re-adjudicated here: the full DCDP "
            "mechanism requires a TRAINED dynamic feature extractor and "
            "VAE, so it cannot be ported.  Its headline structure alone "
            "was insufficient and produced a significant WORSENING."),
    ),
    dict(
        id="RECAP-REVISITED",
        title="Retrieve, Don't Retrain",
        authors="arXiv:2606.15631",
        venue="arXiv preprint 2026",
        arxiv="2606.15631",
        url="https://arxiv.org/html/2606.15631v1",
        repo=None,
        submitted="2026-06",
        key_claim=(
            "Frozen retrieval-augmented policy conditions on retrieved "
            "trajectories at EVERY control step; on PushT, unseen-angle "
            "success rises 6.0% -> 34.9% as the pool grows, with no "
            "retraining."),
        relevance_to_v348_failure=(
            "Remains the clearest published example that per-step "
            "conditioning can help, but through a TRAINED backbone."),
        transplantable=False,
        transplant_scope=None,
        reject_reason=(
            "Requires a backbone trained once on paired query/pool "
            "demonstrations.  Already rejected in v3.48; unchanged."),
    ),
]

ATTRIBUTION = {
    "round_type": (
        "FIRST pre-registered MECHANISM-ATTRIBUTION experiment in this "
        "project.  v3.22-v3.47 (22 rounds) were planning-side patch "
        "attempts; v3.48 was one execution-side attempt with a published "
        "significant NEGATIVE result.  v3.49 does NOT propose a 24th "
        "unrelated acronym: it isolates WHICH property of the v3.48 "
        "intervention caused the harm."),
    "question": (
        "Is v3.48's significant worsening caused by (A) the SELECTIVITY "
        "and MAGNITUDE of the intervention (unconditional, dense, "
        "identity gain), or (B) the residual SIGNAL itself "
        "(c_vis displacement double-counts motion already implicit in "
        "the exact-rollout-selected plan)?"),
    "design_summary": (
        "Hold the residual SIGNAL and D_CLIP fixed from v3.48.  Change "
        "ONLY two pre-registered, literature-derived properties: an "
        "intervention BUDGET with a purely observational trigger gate "
        "(condition-triggered, sparse), and an attenuated gain "
        "(corrector regularisation).  Re-test on an ALL-NEW seed pool "
        "with the UNCHANGED C1-C5 / Tier / statistic."),
    "falsifiable_predictions_frozen_before_blind": {
        "H_A_selectivity": (
            "If the harm came from firing too often / too strongly, the "
            "budgeted+attenuated correction should NOT be significantly "
            "worse than OFF, and may be better."),
        "H_B_signal": (
            "If ON is still significantly worse, the residual signal "
            "itself is implicated.  That would EXCLUDE the whole family "
            "of direct c_vis-displacement action corrections on this "
            "frozen planner, which is a publishable structural negative "
            "result rather than a tuning failure."),
        "both_outcomes_are_informative": True,
    },
    "what_this_round_is_NOT": [
        "Not a re-run, seed top-up or rescue of the v3.48 blind test.",
        "Not a parameter fitted from the v3.48 blind outcome.",
        "Not a post-hoc change to C1-C5, Tier, statistic or history.",
        "Not a claim that literature agreement constitutes an effect.",
        "Not a claim that a gate pass or audit all-green is a result.",
    ],
    "known_risks_declared_before_blind": [
        "The budget may fire too rarely to change anything, producing a "
        "null result (C5 may still pass on >=1 paired episode).",
        "The trigger threshold is a purely observational safety bound "
        "frozen before any episode; it is NOT scanned or tuned.",
        "Attenuating the gain may simply scale down the same有害 signal "
        "without removing it, in which case H_B is supported.",
        "As always, Delta > 0 alone is NOT significance, NOT Tier-1/2 "
        "and NOT an effect improvement.",
        "p < 0.05 with Delta < 0 is a statistically significant "
        "WORSENING and is NEVER an improvement or Tier-1/2.",
    ],
}

COMPLIANCE = {
    "episodes_run": 0,
    "simulator_calls": 0,
    "seeds_consumed": 0,
    "criteria_changed": False,
    "tier_rule_changed": False,
    "statistic_changed": False,
    "historical_numbers_changed": False,
    "v348_verdict_rewritten": False,
    "v348_tier_rewritten": False,
    "preregistration_touched": False,
    "literature_survey_is_not_a_result": True,
    "literature_survey_is_not_an_effect_improvement": True,
    "non_peer_reviewed_sources_flagged": ["GATE-EMPIRICAL"],
}


def main():
    assert os.path.isdir(PDIR), PDIR
    assert os.path.isfile(V348_LIT), "v3.48 literature certificate missing"
    assert os.path.isfile(V348_VER), "v3.48 verdict missing"
    assert not os.path.isfile(OUT), "certificate already exists; no overwrite"

    ver = json.load(open(V348_VER, encoding="utf-8"))
    v348_digest = {
        "verdict_file": "06_pusht/v348_verdict.json",
        "sha256": hashlib.sha256(
            open(V348_VER, "rb").read()).hexdigest(),
        "disclosure": (
            "Read ONLY to state the previously PUBLISHED negative result "
            "that motivates the attribution question.  No number, "
            "criterion, Tier, threshold or constant for v3.49 is derived "
            "from these outcomes."),
    }

    for s in SOURCES:
        assert s.get("url") and s.get("key_claim"), s["id"]
        assert s.get("relevance_to_v348_failure"), s["id"]
        assert isinstance(s.get("transplantable"), bool), s["id"]
        if not s["transplantable"]:
            assert s.get("reject_reason"), s["id"] + " needs reject_reason"
        else:
            assert s.get("transplant_scope"), s["id"] + " needs scope"

    trans = [s["id"] for s in SOURCES if s["transplantable"]]
    rejected = [s["id"] for s in SOURCES if not s["transplantable"]]
    for must in ("ACPPO-Corr", "GATE-EMPIRICAL", "AGENTIC-TSV",
                 "PHYS-GATE"):
        assert must in trans, must
    for must in ("DCDP-REVISITED", "PACE", "DREAM-Chunk", "AdaJEPA"):
        assert must in rejected, must

    disclosure = {
        "survey_date": "2026-11-09",
        "search_strings": SEARCHES,
        "n_searches": len(SEARCHES),
        "full_text_fetches": FETCHES,
        "n_sources_recorded": len(SOURCES),
        "v348_survey_limitation_disclosed": (
            "v3.48 surveyed 3 search strings and 5 sources, and grounded "
            "its mechanism in exactly ONE paper (DCDP).  The 2026 works "
            "recorded here - especially ACPPO-Corr (2026-09-28), "
            "Agentic-TSV (2026-08/10), the physical-admissibility gate "
            "(2026-06), PACE v4 (2026-11-03) and the gate-bearing repair "
            "report - were ALREADY PUBLIC before the v3.48 blind test and "
            "were MISSED.  This is disclosed, not retro-filled: v3.48's "
            "certificates, verdict, Tier, figures and report sections are "
            "left byte-identical."),
        "why_second_survey_is_not_window_dressing": (
            "Four independent 2026 sources converge on the SAME structural "
            "warning - an unconditional, dense, unregularised correction "
            "can destroy working plans - which is precisely what v3.48's "
            "significant negative result showed empirically.  The survey "
            "therefore generates a falsifiable ATTRIBUTION question, not "
            "a new acronym."),
        "sources_are_not_evidence_of_our_effect": (
            "All published success numbers belong to their own policies, "
            "checkpoints and settings.  They are NOT imported, compared "
            "with, or counted as results of this project."),
        "peer_review_caveat": (
            "GATE-EMPIRICAL is a public technical blog, NOT peer reviewed. "
            "It is used only as motivation and is explicitly flagged; "
            "no numeric claim from it is used as evidence."),
    }

    doc = {
        "certificate": "v3.49 second external literature survey and "
                       "mechanism-attribution grounding",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "search_disclosure": disclosure,
        "sources": SOURCES,
        "transplantable_ids": trans,
        "rejected_ids": rejected,
        "transplantable_core": (
            "condition-triggered (gated, budgeted) intervention + "
            "regularised correction magnitude around a FROZEN planner; "
            "zero training, zero privileged state"),
        "requires_retraining": False,
        "privileged_state": False,
        "new_hyperparameters_fitted_from_any_outcome": 0,
        "attribution": ATTRIBUTION,
        "published_negative_result_that_motivates_this_round": v348_digest,
        "compliance": COMPLIANCE,
        "honest_boundary": (
            "Delta sign is NOT a verdict: a positive Delta does not mean "
            "significance, Tier-1/2, or effect improvement.  "
            "p<0.05 with Delta<0 is a significant WORSENING.  "
            "A literature certificate, a gate pass, an audit all-green "
            "result and an archive md5 match are NOT effect improvements."),
    }

    body = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True)
    doc["content_self_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 LITERATURE + ATTRIBUTION CERTIFICATE ===")
    print("searches", len(SEARCHES), "| fetches", len(FETCHES),
          "| sources", len(SOURCES))
    print("transplantable", trans)
    print("rejected", len(rejected), "sources")
    print("core:", doc["transplantable_core"])
    print("round type: FIRST pre-registered mechanism-ATTRIBUTION experiment")
    print("v3.48 verdict read-only sha", v348_digest["sha256"][:16])
    print("requires_retraining False | privileged_state False")
    print("episodes_run 0 | ->", OUT)
    print("sha256", doc["content_self_sha256"])


if __name__ == "__main__":
    main()
