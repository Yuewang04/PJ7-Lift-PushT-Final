#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 step 3: FULL prospective pre-registration for IBC.

ZERO episodes.  MUST run BEFORE any effect episode.  Freezes everything that
could be tuned after seeing results: seed pools, mechanism, ALL constants,
C1-C5, Tier rule, statistic, seven-round meta-analysis rule, attribution
hypotheses, honesty commitments.  No CAL / DEV outcome may be used as a gate.

This round is an ATTRIBUTION experiment on v3.48's published significant
negative result.  The residual SIGNAL and D_CLIP are HELD FIXED from v3.48;
only the intervention budget / condition trigger / gain change.  All four
constants are frozen here from LITERATURE STRUCTURE, not fitted from any
outcome of v3.48 or of this round.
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
OUT = os.path.join(PDIR, "v349_ibc_preregistration.json")
LIT = os.path.join(PDIR, "v349_literature_certificate.json")
DIA = os.path.join(PDIR, "v349_bearing_diagnosis.json")
ORTH = os.path.join(PDIR, "v349_orthogonality_certificate.json")

# ---- ALL-NEW seed pools, disjoint from every historical DECLARED seed ----
PROBE = list(range(95000, 95010))
CAL = list(range(95100, 95140))      # PERMANENTLY EXCLUDED, never any role
D1 = list(range(95200, 95240))       # descriptive ONLY, never a gate
D2 = list(range(95300, 95340))       # descriptive ONLY, never a gate
B1 = list(range(95400, 95440))       # UNIQUE blind pool 1
B2 = list(range(95500, 95540))       # UNIQUE blind pool 2
POOLS = dict(PROBE=PROBE, CAL=CAL, D1=D1, D2=D2, B1=B1, B2=B2)
EFFECT = D1 + D2 + B1 + B2
BLIND = B1 + B2
ALL_NEW = PROBE + CAL + D1 + D2 + B1 + B2

# ---- Mechanism, frozen BEFORE any episode --------------------------------
MECHANISM = {
    "name": "IBC / Intervention-Budgeted Correction",
    "round_type": "FIRST pre-registered mechanism-ATTRIBUTION experiment",
    "intervention_segment": "INTERVENTION_SELECTIVITY (execution segment)",
    "literature_anchors": [
        "ACPPO-Corr, arXiv:2609.36250, NeurIPS 2026: a penalty on the "
        "squared correction keeps the corrector from dominating the "
        "planned action; corrector regularisation matters.",
        "Agentic Test-Time Control / TSV, ICCVDM 2026, Push-T: "
        "condition-triggered intervention around a FROZEN policy.",
        "Physical-admissibility gate, arXiv:2606.00089, LeRobot PushT: "
        "reject / gate, and passing is NOT a success certificate.",
        "GATE-EMPIRICAL (non-peer-reviewed, flagged): unconditional "
        "repair fails; a repair that fires too often is worse than one "
        "that fires too rarely.",
        "PACE, arXiv:2606.00537v4, NeurIPS 2026: fixed execution "
        "horizon is unreliable; timing is load-bearing.",
    ],
    "signal_held_fixed_from_v348": (
        "d_t = clip(c_vis_t - cv0, -D_CLIP, +D_CLIP) with D_CLIP=40.0, "
        "where cv0 is the T-centroid recorded at the planning event that "
        "filled the current 16-step queue and c_vis_t is the current "
        "frame's centroid from the ALREADY-EXISTING estimate() call.  "
        "This is byte-for-byte the same residual v3.48 used."),
    "definition": (
        "At each planning event that fills the queue, record cv0, set "
        "prev_cv = cv0 and budget_used = False.  During execution, the "
        "popped queued action q is replaced by "
        "    act = clip(q + LAMBDA * clip(c_vis_t - cv0, -D_CLIP, D_CLIP), "
        "               0, 512) "
        "ONLY IF all of: (a) IBC_ON; (b) the step consumed a queued "
        "action; (c) cv0, c_vis_t and prev_cv are valid; (d) the budget "
        "for this chunk has NOT been used; and (e) the purely "
        "observational frame-to-frame centroid jump "
        "||c_vis_t - prev_cv||_1 > GATE_TAU.  On the first such triggered "
        "step, budget_used becomes True; for ALL remaining steps of that "
        "chunk act = q exactly (the frozen 110 value).  prev_cv is "
        "refreshed from the observation on EVERY frame.  No other line of "
        "the planning / scoring / hedging / judgement code is changed."),
    "what_changed_vs_v348": [
        "LAMBDA 1.0 -> 0.25 (corrector regularisation).",
        "An intervention BUDGET of at most ONE correction per chunk.",
        "A condition TRIGGER from a purely observational centroid jump.",
        "Nothing else: residual signal, D_CLIP, cv0 anchor, EXEC=16, "
        "L=32, candidate generation, phi_of, hedge, park/abort, success "
        "judgement are all unchanged.",
    ],
    "off_arm": (
        "bit-for-bit identical to frozen 110: all IBC logic is inert when "
        "IBC_ON is False; OFF-side textual changes are one discarded "
        "return rename and four pure local variable reads/assignments "
        "whose values are never consumed by any OFF branch."),
    "frozen_constants": {
        "LAMBDA": 0.25,
        "D_CLIP": 40.0,
        "GATE_TAU": 8.0,
        "B_MAX": 1,
        "REQUIRE_VALID_CENTROID_BOTH_FRAMES": True,
        "APPLY_ONLY_WHEN_QUEUE_NONEMPTY": True,
        "EXEC": 16,
        "L": 32,
    },
    "constant_provenance": (
        "LAMBDA=0.25 is a plain quarter-strength attenuation implementing "
        "the literature's 'do not let the corrector dominate the plan' "
        "principle; it is NOT scanned, NOT fitted and NOT derived from any "
        "v3.48 or v3.49 outcome.  B_MAX=1 is the smallest non-zero "
        "intervention budget (the literature's 'fire rarely' extreme).  "
        "GATE_TAU=8 px is a single-frame observation-only jitter bound in "
        "the 0..512 centroid coordinate system, one order below D_CLIP; "
        "it is a numerical safety bound, NOT tuned.  D_CLIP=40.0, EXEC=16 "
        "and L=32 are inherited unchanged from v3.48 / frozen 110.  "
        "NO constant comes from TRAIN / CAL / DEV / BLIND outcomes, and "
        "NO constant is derived from the v3.48 blind delta or p-value."),
    "observables_used": [
        "c_vis (T centroid, vision)",
        "frame-to-frame centroid jump (vision, one-frame memory)",
    ],
    "privileged_state_used": False,
    "reward_or_outcome_used_as_correction_signal": False,
    "training_or_fitting": False,
    "extra_simulator_steps": 0,
    "extra_vision_calls": 0,
    "new_hyperparameters_from_data": 0,
    "candidate_generation_changed": False,
    "scoring_changed": False,
    "hedge_changed": False,
    "judgement_changed": False,
}

CRITERIA = {
    "C1": "blind delta > 0",
    "C2": "McNemar exact two-sided p < 0.05",
    "C3": "B1 and B2 deltas are both >= 0 and at least one > 0",
    "C4": "ON is not worse than OFF on either pool by more than 1 seed",
    "C5": (
        "IBC applied a nonzero correction on >= 1 paired episode, the "
        "correction is observation-only (c_vis, no privileged state), and "
        "the executed action differs from OFF on >= 1 paired episode"),
}
TIER_RULE = ("5/5 -> TIER-1; 4/5 with C2 -> TIER-2; "
             "otherwise TIER-3 NEGATIVE")

STATISTIC = {
    "design": "paired OFF/ON on identical seeds",
    "primary": "McNemar exact two-sided on discordant pairs",
    "alpha": 0.05,
    "ci": ("95% Clopper-Pearson on discordant pairs, mapped to paired "
           "Delta = (gained - lost) / N"),
    "n_blind_tests": 1,
    "n_blind_pairs": 80,
    "same_protocol_as": ["v3.43", "v3.44", "v3.45", "v3.46",
                         "v3.47", "v3.48"],
    "note": ("This protocol is NOT horizontally comparable with older "
             "Wilson/Newcombe blocks."),
}

META_RULE = {
    "rounds": ["v3.43 piBMA", "v3.44 TDB", "v3.45 ORB",
               "v3.46 TBF", "v3.47 CEP", "v3.48 CLC", "v3.49 IBC"],
    "n_each": 80,
    "fixed_effect": (
        "G = sum(n_gained), L = sum(n_lost), N_tot = sum(N); "
        "delta_pooled = (G - L) / N_tot; Clopper-Pearson CI on "
        "G/(G+L) mapped to paired Delta; heterogeneity Cochran Q / I2 on "
        "inverse-variance weighted deltas"),
    "frozen_before_blind": True,
    "descriptive_only": True,
    "cannot_change_any_tier": True,
}

ATTRIBUTION = {
    "question": (
        "Is v3.48's significant worsening caused by the SELECTIVITY / "
        "MAGNITUDE of the intervention, or by the residual SIGNAL itself?"),
    "H_A_selectivity": (
        "If the harm came from firing too often / too strongly, IBC should "
        "NOT be significantly worse than OFF and may be better."),
    "H_B_signal": (
        "If IBC is still significantly worse, the residual signal itself "
        "is implicated (double-counting motion already implicit in the "
        "exact-rollout-selected plan).  That would EXCLUDE the entire "
        "family of direct c_vis-displacement action corrections on this "
        "frozen planner: a structural negative result, not a tuning "
        "failure."),
    "H_null": (
        "IBC may fire too rarely to change enough episodes, giving a null "
        "result; C5 may still pass on >= 1 paired episode."),
    "both_outcomes_informative": True,
    "prediction_is_not_a_gate": True,
}

HONESTY = [
    "CAL 95100..95139 is PERMANENTLY EXCLUDED; no tuning on it.",
    "D1/D2 are DESCRIPTIVE ONLY; they are NOT a stopping rule and are NOT "
    "merged into the primary effect.",
    "Exactly ONE blind test on B1+B2; no re-run, no seed top-up, no rescue.",
    "No post-hoc change to C1-C5, Tier rule, statistic, seed pools, or "
    "frozen constants.",
    "The v3.48 blind result is NEVER re-run, re-scored, extended or "
    "rescued; this round uses an ALL-NEW seed pool.",
    "No v3.49 constant is fitted from the v3.48 delta, p-value, CI, "
    "activation density or any CAL/DEV outcome.",
    "Historical numbers (17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%, "
    "teacher 90%, all v3.43-v3.48 verdicts) are NEVER rewritten, "
    "re-scored or merged.",
    "Delta sign is NOT a verdict: a positive Delta does not mean "
    "significance, Tier-1/2, or effect improvement.",
    "p < 0.05 with Delta < 0 is a statistically significant WORSENING "
    "and is NEVER an improvement or Tier-1/2.",
    "Mechanism activation, audit all-green, archive md5 consistency, "
    "meta-analysis, literature grounding, orthogonality and a correct "
    "pre-blind prediction are NOT effect improvements.",
    "A blind-test prediction is NOT a gate, NOT a stopping rule and NOT a "
    "criterion; the unique blind test MUST run regardless.",
    "Positive AND negative results are published verbatim; a wrong "
    "prediction is published, not hidden.",
]


def seed_scan():
    """Authoritative: explicit seed declarations.  Coarse: disclosure only."""
    declared, coarse = set(), set()
    files = sorted(glob.glob(os.path.join(PDIR, "*.json")) +
                   glob.glob(os.path.join(SDIR, "*.py")))
    seed_key = re.compile(
        r"seed|PROBE|TRAIN|CAL|D1|D2|B1|B2|BLIND|EFFECT|pool", re.I)
    n_excluded_self = 0
    for p in files:
        base = os.path.basename(p)
        # This round's own declarations are NOT historical seeds.
        if "v349" in base or base == "433_pusht_ibc.py":
            n_excluded_self += 1
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for a, b in re.findall(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)",
                               t):
            declared.update(range(int(a), int(b)))
        for m in re.finditer(
                r"[\"']?[A-Za-z_]*seed[A-Za-z_]*[\"']?\s*[:=]\s*\[([^\]]*)\]",
                t, re.I):
            for v in re.findall(r"\b(\d{4,6})\b", m.group(1)):
                declared.add(int(v))
        for line in t.splitlines():
            if seed_key.search(line) and re.search(r"\d{4,6}", line):
                for v in re.findall(r"\b(\d{4,6})\b", line):
                    coarse.add(int(v))
    return declared, coarse, len(files), n_excluded_self


def main():
    assert os.path.isfile(LIT) and os.path.isfile(DIA) \
        and os.path.isfile(ORTH), "430/431 certificates must exist first"
    assert not os.path.isfile(OUT), "pre-registration already exists"
    # Hard guard: NO v3.49 effect result may exist yet.
    assert not glob.glob(os.path.join(PDIR, "v349_B?_*.json")), \
        "blind results already exist"
    assert not os.path.isfile(os.path.join(PDIR, "v349_verdict.json"))
    for tag in ("D1", "D2", "B1", "B2", "CAL", "PROBE"):
        assert not glob.glob(os.path.join(PDIR, "v349_%s_*.json" % tag)), tag

    declared, coarse, nfiles, n_excluded_self = seed_scan()
    overlap = sorted(set(ALL_NEW) & declared)
    coarse_overlap = sorted(set(ALL_NEW) & coarse)
    assert overlap == [], ("seed reuse detected (AUTHORITATIVE)", overlap)

    lit = json.load(open(LIT, encoding="utf-8"))
    orth = json.load(open(ORTH, encoding="utf-8"))
    assert lit["requires_retraining"] is False
    assert lit["privileged_state"] is False
    assert orth["orthogonal"] is True

    doc = {
        "certificate": "v3.49 IBC full prospective pre-registration "
                       "(first mechanism-attribution round)",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "simulator_calls": 0,
        "stage": ("ZERO-EPISODE prospective registration, BEFORE any effect "
                  "episode"),
        "seed_pools": POOLS,
        "n_new_seeds": len(ALL_NEW),
        "n_effect_seeds": len(EFFECT),
        "n_blind_pairs": len(BLIND),
        "n_train_seeds": 0,
        "no_train_pool_reason": (
            "IBC is analytic and zero-fitting; no TRAIN pool exists."),
        "historical_declared_seeds": len(declared),
        "scanned_files": nfiles,
        "v349_self_files_excluded_from_history": n_excluded_self,
        "authoritative_overlap": overlap,
        "coarse_scan_overlap_disclosed_non_authoritative": coarse_overlap,
        "coarse_scan_caveat": (
            "The coarse scan matches any 5-digit number on a seed-ish line "
            "and is DISCLOSED ONLY; it is not used to declare seed reuse."),
        "mechanism": MECHANISM,
        "criteria": CRITERIA,
        "tier_rule": TIER_RULE,
        "statistical_protocol": STATISTIC,
        "meta_analysis_rule": META_RULE,
        "attribution_hypotheses": ATTRIBUTION,
        "honesty_commitments": HONESTY,
        "data_separation": {
            "CAL": "PERMANENTLY EXCLUDED",
            "D1_D2": "descriptive ONLY, never a gate, never primary effect",
            "B1_B2": "the ONE and ONLY blind test",
            "confirmation_set": "NEVER touched, NEVER re-scored",
        },
        "registration_disclosure": {
            "prior_rounds": (
                "v3.22-v3.47: 26 planning-side mechanism attempts; v3.48: "
                "one execution-side unconditional residual with a "
                "published significant NEGATIVE result (OFF 58/80 -> ON "
                "46/80, delta -0.1500, p=0.04277395, TIER-3 NEGATIVE "
                "(2/5)).  v3.48 is NOT re-run, extended or rescued."),
            "second_external_survey": (
                "430 surveyed 8 search strings + 3 full-text fetches and "
                "recorded 15 sources; four independent 2026 sources "
                "converge on gating / regularisation.  Their dates all "
                "precede the v3.48 blind test; the earlier omission is "
                "disclosed, not retro-filled."),
            "v349_430_aborted_runs": 0,
            "v349_431_aborted_runs": 0,
            "v349_432_aborted_runs": 0,
            "no_certificate_backfilled": True,
            "criteria_tier_statistic_seed_honesty_unchanged": True,
            "constants_not_fitted_from_v348_outcome": True,
        },
        "honest_boundary": (
            "Delta sign is NOT a verdict: a positive Delta does not mean "
            "significance, Tier-1/2, or effect improvement.  p<0.05 with "
            "Delta<0 is a significant WORSENING.  This is an attribution "
            "experiment, not a promise of improvement."),
    }
    body = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True)
    doc["content_self_sha256"] = hashlib.sha256(
        body.encode("utf-8")).hexdigest()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 IBC PRE-REGISTRATION ===")
    print("scanned", nfiles, "files | v349 self excluded",
          n_excluded_self, "| historical DECLARED seeds", len(declared))
    print("new seeds", len(ALL_NEW), "(effect", len(EFFECT),
          ", blind pairs", len(BLIND), ", TRAIN 0)")
    print("authoritative overlap", overlap)
    print("coarse overlap (disclosed, non-authoritative)", coarse_overlap)
    print("mechanism:", MECHANISM["name"], "| segment",
          MECHANISM["intervention_segment"])
    print("constants:", MECHANISM["frozen_constants"])
    print("tier rule:", TIER_RULE)
    print("episodes_run 0 | ->", OUT)
    print("sha256", doc["content_self_sha256"])


if __name__ == "__main__":
    main()
