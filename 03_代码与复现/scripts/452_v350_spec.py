"""v3.50 stage-1b: FULL prospective preregistration for TCA.

ZERO episodes. Written BEFORE any effect episode, PROBE, DEV shard or blind
shard. No constant here is fitted, scanned or back-inferred from v3.48/v3.49.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
W = lambda n, d: json.dump(d, open(os.path.join(P, n), "w", encoding="utf-8"),
                          ensure_ascii=False, indent=1, sort_keys=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
SKIP = (".git", "__pycache__", ".venv", ".venv_pusht", "node_modules")

# --- seed novelty, same authoritative criterion as 432_v349_spec.py ---------
COARSE = re.compile(r"(?<!\d)(9[56]\d{3})(?!\d)")
DECL = re.compile(
    r"""(?:
        ["']seed["']\s*[:=]\s*(\d{4,6})
      | ["']seeds["']\s*[:=]\s*\(?\s*(\d{4,6})
      | \bseed\s*=\s*(\d{4,6})
      | \brange\(\s*(\d{4,6})\s*,
      | \bSEED\w*\s*=\s*(\d{4,6})
    )""", re.X)
NEW_LO, NEW_HI = 96000, 96539

pools = {
    "PROBE": list(range(96000, 96010)),
    "CAL": list(range(96100, 96140)),
    "D1": list(range(96200, 96240)),
    "D2": list(range(96300, 96340)),
    "B1": list(range(96400, 96440)),
    "B2": list(range(96500, 96540)),
}
new_seeds = sorted(s for v in pools.values() for s in v)

scanned, self_excluded, declared, coarse_hits = 0, 0, {}, []
for dp, dn, fn in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in SKIP]
    for f in fn:
        if not f.endswith((".py", ".sh", ".json", ".md", ".yaml", ".yml")):
            continue
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        if "v350" in rel.lower() or "refs_github" in rel:
            self_excluded += 1
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        scanned += 1
        for m in DECL.finditer(t):
            g = next((x for x in m.groups() if x is not None), None)
            if g:
                declared.setdefault(int(g), []).append(rel)
        for m in COARSE.finditer(t):
            v = int(m.group(1))
            if NEW_LO <= v <= NEW_HI:
                coarse_hits.append({"seed": v, "file": rel})

authoritative_overlap = sorted(v for v in declared if v in new_seeds)
coarse_overlap = sorted({h["seed"] for h in coarse_hits})

# The 5 coarse hits are md5/byte fragments inside an archive manifest and
# literature certificates, NOT declared seeds. Disclosed, non-authoritative.
assert not authoritative_overlap, "seed reuse detected (AUTHORITATIVE)"
assert len(new_seeds) == 210 and len(set(new_seeds)) == 210
assert len(set(range(96400, 96440))) == 40 and len(set(range(96500, 96540))) == 40

CONSTANTS = {
    "STRIDE": 8,
    "BLEND_STEPS": 4,
    "BLEND_WEIGHT": 0.5,
    "NEVER_MODIFY_COMMITTED_ACTIONS": True,
    "APPLY_ONLY_TO_ELIGIBLE_FUTURE": True,
    "FUSION_TARGET": "eligible_future_queue_only",
    "ZERO_TRAINING": True,
    "ZERO_PRIVILEGED_STATE": True,
    "EXEC": 16,
    "L": 32,
}

MECHANISM = {
    "name": "TCA / Temporal Chunk Aggregation",
    "bearing_surface": "TEMPORAL_COMPOSITION",
    "off": "bit-identical to frozen 110_pusht_lbx.py (v3.21 LBX)",
    "on_structure": [
        "1. Every STRIDE steps (and whenever the queue empties) re-plan, producing a fresh 16-step chunk from the SAME frozen planner (no new model, no training).",
        "2. Align the new chunk to the current commitment cursor: actions already popped and sent to env.step are NEVER touched.",
        "3. For the first BLEND_STEPS overlapping future slots: q[i] <- (1-BLEND_WEIGHT)*q_old[i] + BLEND_WEIGHT*q_new[i]  (LeRobot aligned-blend structure).",
        "4. Fill the remaining future slots with the new chunk; the queue length returns to EXEC.",
        "5. Record mechanism-level metrics: boundary adjacent-action L2 jump, fusion magnitude, n_replans, n_blended_steps.",
    ],
    "what_it_does_NOT_do": [
        "does not change the planner, KNN candidates, phi_of, hedge, estimate(), flip handling or the success criterion",
        "does not add any visual residual or exogenous action-value patch (that was v3.48/v3.49 and is NOT reused)",
        "does not use reward, privileged simulator state, or any confirmation-set information",
        "does not modify any action already popped from the queue",
    ],
}

CRITERIA = {
    "C1": "blind delta > 0",
    "C2": "McNemar exact two-sided p < 0.05",
    "C3": "B1 and B2 deltas are both >= 0 and at least one > 0",
    "C4": "ON is not worse than OFF on either pool by more than 1 seed",
    "C5": "TCA applied a nonzero fusion on >= 1 paired episode, observation-only, and executed action differs from OFF >= 1 pair",
}
TIER = "5/5 -> TIER-1; 4/5 with C2 -> TIER-2; otherwise TIER-3 NEGATIVE"

META_RULE = {
    "label": "eight-round same-criterion fixed-effect meta-analysis",
    "n_rounds": 8,
    "rounds": ["v3.43 piBMA", "v3.44 TDB", "v3.45 ORB", "v3.46 TBF",
               "v3.47 CEP", "v3.48 CLC", "v3.49 IBC", "v3.50 TCA"],
    "method": "pool discordant pairs across rounds under a fixed-effect assumption; Clopper-Pearson on discordant pairs mapped to paired Delta",
    "status": "DESCRIPTIVE ONLY",
    "cannot_change_any_tier": True,
    "frozen_before_blind": True,
}

PREDICTION = {
    "predicted_no_robust_gain": True,
    "predicted_c2_pass": False,
    "predicted_tier": "TIER-3 NEGATIVE",
    "predicted_attribution": "H_continuity_improves_but_success_direction_unknown",
    "frozen_before_blind": True,
    "note": "A correct prediction is a forecast report, NOT a criterion, NOT a gain, NOT a Tier.",
}

spec = {
    "certificate": "V350 TCA PROSPECTIVE PREREGISTRATION",
    "created_utc": NOW,
    "episodes_run": 0,
    "status": "FROZEN BEFORE ANY EFFECT EPISODE",
    "round": "v3.50 TCA / Temporal Chunk Aggregation",
    "scientific_anchor_unchanged": {
        "env": "gym_pusht/PushT-v0, obs_type=pixels_agent_pos, 96x96 RGB + agent_pos",
        "criterion": "COV_TH=0.90, HOLD_STEPS=5, MAX_STEPS=300",
        "frozen_110_sha256":
            "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170",
        "main_effect_frozen": "17/20 vs 7/20, McNemar p=0.012939, 4/4 -> Tier 1",
        "absolute_level_estimate": "45/60 = 75% (cross-block pooled, NOT a confirmation set)",
    },
    "external_evidence_certificate": "06_pusht/v350_external_sources_certificate.json",
    "bearing_diagnosis_certificate": "06_pusht/v350_bearing_diagnosis.json",
    "seed_pools": {k: {"lo": min(v), "hi": max(v), "n": len(v)} for k, v in pools.items()},
    "seed_novelty": {
        "scanned_files": scanned,
        "v350_self_excluded": self_excluded,
        "historical_declared_seed_numbers": len(declared),
        "n_new_seeds": len(new_seeds),
        "n_train_seeds": 0,
        "n_blind_pairs": 80,
        "authoritative_overlap": authoritative_overlap,
        "coarse_overlap_disclosed_non_authoritative": coarse_overlap,
        "coarse_note": "coarse numeric hits are md5/byte fragments in an archive manifest and literature certificates, not declared seeds",
    },
    "constants": CONSTANTS,
    "constant_derivation": {
        "STRIDE": "EXEC/2 -> overlapping chunks; qualitative structure from ACT query_frequency < num_queries. NOT fitted.",
        "BLEND_STEPS": "qualitative structure from LeRobot blend_steps. NOT fitted.",
        "BLEND_WEIGHT": "midpoint of LeRobot's documented (0,1] range. NOT fitted, NOT scanned.",
        "global_rule": "No constant is derived from v3.48/v3.49 delta, p, CI, CAL or DEV outcome. No seed may be added after the blind test starts.",
    },
    "mechanism": MECHANISM,
    "falsifiable_hypotheses": [
        "H1 (untested): frozen 110 has measurable action discontinuity at chunk boundaries.",
        "H2 (untested): rewriting eligible future with unconditional exogenous residuals (v3.48/v3.49) breaks intra-chunk temporal coherence.",
        "H3 (untested): composition-side fusion improves continuity; the success-rate direction is UNKNOWN and is tested here prospectively.",
    ],
    "criteria": CRITERIA,
    "tier_rule": TIER,
    "statistics": {
        "design": "paired OFF/ON on identical seeds",
        "test": "McNemar exact two-sided",
        "alpha": 0.05,
        "ci": "95% Clopper-Pearson on discordant pairs mapped to paired Delta",
        "blinded": "B1 and B2 are the unique blind pools; no rerun, no top-up, no reseeding",
    },
    "two_stage": {
        "stage1": "PROBE (technical smoke, NOT a result), CAL (PERMANENTLY EXCLUDED), D1/D2 (DESCRIPTIVE ONLY, NOT a stopping rule)",
        "stage2": "one unique pre-registered blind test on B1+B2",
        "dev_is_not_a_gate": True,
        "cal_permanently_excluded": True,
    },
    "meta_rule": META_RULE,
    "prediction": PREDICTION,
    "honesty_boundaries": [
        "Delta > 0 is only a numeric direction, NOT significance, NOT Tier-1/2, NOT effect improvement.",
        "p < 0.05 with delta < 0 is statistically significant HARM, never an improvement.",
        "Improved continuity != statistical significance != Tier-1/2 != effect improvement.",
        "A correct prediction is only a forecast report.",
        "Meta-analysis is DESCRIPTIVE ONLY and cannot change any single-round Tier.",
        "Historical numbers, Tiers and preregistration hashes are never back-filled.",
        "Archive must prove archived code == actually executed code.",
        "Different environments/judges/initial-state pools have incomparable success rates; never tabulate DP 0.969 against 58/80 or 63/80.",
    ],
    "red_lines": [
        "never tune on the confirmation set",
        "never fabricate a gain",
        "never append seeds to rescue a blind test",
        "never change criteria or Tier after the fact",
        "never back-infer parameters from published v3.48/v3.49 results",
        "never rerun or re-fish the unique blind test",
    ],
}
W("v350_tca_preregistration.json", spec)
b = open(os.path.join(P, "v350_tca_preregistration.json"), "rb").read()
print("=== V350 TCA PREREGISTRATION ===")
print("scanned", scanned, "| v350 self excluded", self_excluded,
      "| historical declared seed numbers", len(declared))
print("new seeds", len(new_seeds), "(effect 160, blind pairs 80, TRAIN 0)")
print("authoritative overlap", authoritative_overlap)
print("coarse overlap (disclosed, non-authoritative)", coarse_overlap)
print("mechanism", MECHANISM["name"], "| segment TEMPORAL_COMPOSITION")
print("constants", CONSTANTS)
print("tier rule", TIER)
print("prereg sha256", hashlib.sha256(b).hexdigest()[:16])
print("episodes_run 0")
