#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""760 - v3.59 PROSPECTIVE SCOPE / RULE FREEZE. ZERO episodes.

Hard temporal gate: asserts NO v359_* artifact exists before freezing.
Locks the bearing surface, the ONE mechanism change (admission budget),
the frozen v3.58 artifacts, seed pools, prospective power analysis,
N=1200, verbatim C1-C5 / Tier, red lines and the failure rule.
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
OUT = os.path.join(PDIR, "v359_scope_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---- hard temporal gate --------------------------------------------------
blocked = sorted(glob.glob(os.path.join(PDIR, "v359_*")))
assert not blocked, "scope freeze must precede all v359 artifacts: %r" % blocked
assert not os.path.isfile(os.path.join(SDIR, "521_pusht_cab.py")), \
    "derived runner must not exist before the freeze"

V358S = J(os.path.join(PDIR, "v358_scope_preregistration.json"))
V358T = J(os.path.join(PDIR, "v358_train_certificate.json"))
V358D = J(os.path.join(PDIR, "v358_runner_derivation.json"))
V358V = J(os.path.join(PDIR, "v358_blind_verdict.json"))
V358A = J(os.path.join(PDIR, "v358_failure_attribution.json"))
V358P = J(os.path.join(PDIR, "v358_preregistration.json"))
V353 = J(os.path.join(PDIR, "v353_preregistration.json"))

assert V358V["criteria"]["tier"] == "TIER-3 NEGATIVE (1/5)"
assert V358A["verdict_unchanged"] is True
assert V358A["activation_outcome_pearson_r"] < -0.2
assert V358S["rule_sha256"] == \
    "a01c33bdb7b07ae5cc49ae669ff598203986bd4726fd5e04651ee1df498c574a"

FROZEN_V358 = {
    "510_pusht_vabe.py": sha(os.path.join(SDIR, "510_pusht_vabe.py")),
    "520_pusht_ldp.py": sha(os.path.join(SDIR, "520_pusht_ldp.py")),
    "v358_ldp.py": sha(os.path.join(SDIR, "v358_ldp.py")),
    "v358_ldp_ckpt.pt": sha(os.path.join(PDIR, "v358_ldp_ckpt.pt")),
    "v353_vabe.py": sha(os.path.join(SDIR, "v353_vabe.py")),
    "86_pusht_bcp.py": sha(os.path.join(SDIR, "86_pusht_bcp.py")),
    "110_pusht_lbx.py": sha(os.path.join(SDIR, "110_pusht_lbx.py")),
    "pusht_demos.hdf5": sha(os.path.join(PDIR, "pusht_demos.hdf5")),
    "v358_scope_preregistration.json": sha(os.path.join(
        PDIR, "v358_scope_preregistration.json")),
    "v358_train_certificate.json": sha(os.path.join(
        PDIR, "v358_train_certificate.json")),
    "v358_runner_derivation.json": sha(os.path.join(
        PDIR, "v358_runner_derivation.json")),
    "v358_preregistration.json": sha(os.path.join(
        PDIR, "v358_preregistration.json")),
    "v358_blind_verdict.json": sha(os.path.join(
        PDIR, "v358_blind_verdict.json")),
    "v358_failure_attribution.json": sha(os.path.join(
        PDIR, "v358_failure_attribution.json")),
}
assert FROZEN_V358["520_pusht_ldp.py"] == V358D["derived_sha256"]
assert FROZEN_V358["510_pusht_vabe.py"] == V358D["source_sha256"]
assert FROZEN_V358["v358_ldp_ckpt.pt"] == V358T["checkpoint_sha256"]

POOLS = {
    "H":   [3300000, 3300039],
    "DEV": [3300100, 3300139],
    "B1":  [3300200, 3300799],
    "B2":  [3301000, 3301599],
}

# ---- full historical seed SET disjointness -------------------------------
new_seeds = set()
for lo, hi in POOLS.values():
    new_seeds.update(range(lo, hi + 1))
assert len(new_seeds) == 1280
hist = set()
n_json = 0
for f in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
    if "v359" in os.path.basename(f):
        continue
    try:
        txt = open(f, encoding="utf-8").read()
    except Exception:
        continue
    n_json += 1
    hist.update(int(x) for x in re.findall(r'"seed"\s*:\s*(\d+)', txt))
    if "prereg" in os.path.basename(f):
        for a, b in re.findall(r"\[\s*(\d{7})\s*,\s*(\d{7})\s*\]", txt):
            lo, hi = int(a), int(b)
            if 0 < hi - lo < 2000:
                hist.update(range(lo, hi + 1))
overlap = sorted(hist & new_seeds)
assert not overlap, "seed overlap: %r" % overlap[:20]

CRITERIA = dict(V353["rule"]["primary_endpoint"]["criteria"])
TIER_RULE = V353["rule"]["primary_endpoint"]["tier_rule"]
assert CRITERIA == V358P["rule"]["primary_endpoint"]["criteria"]
assert TIER_RULE == V358P["rule"]["primary_endpoint"]["tier_rule"]

POWER = {
    "method": "prospective McNemar normal approximation; z_.975 + z_.80 = 2.80",
    "reference": ("v3.58 published primary STRUCTURAL VARIANCE only: "
                  "N=300, g=22, l=37, discordant=59, p_d=0.1967"),
    "reference_is_effect_sign": False,
    "expected_delta_range": [0.02, 0.03],
    "expected_delta_basis": (
        "v3.58 zero-episode post-hoc stratification: the 0-pick and 1-3-pick "
        "strata had delta +0.0194 and +0.0270. CAB can at best bring the "
        ">=4-pick stratum back to that level, so the ceiling on delta is "
        "roughly +0.02..+0.03."),
    "critical_risk_disclosed": (
        "The stratification variable (LDP pick count) is POST-TREATMENT, "
        "not randomised. High-pick seeds may simply be harder trajectories. "
        "Capping may therefore NOT improve them. The hypothesis may be false."),
    "power_at_N_1200": {
        "if_p_d_0.1967_and_delta_0.025": "~50%",
        "if_p_d_0.10_and_delta_0.025": "~78%",
        "N_for_80pct_at_p_d_0.1967": 2468,
    },
    "N_FROZEN": 1200,
    "N_rationale": (
        "N=1200 is 4x the previous largest N (v3.58 N=300) and is fixed "
        "PROSPECTIVELY from the power calculation above. The residual power "
        "uncertainty is disclosed rather than hidden. N will NOT be changed "
        "after seeing any result; a near-miss is published verbatim with no "
        "seed top-up and no re-run (v3.53 -> v3.54 precedent)."),
    "prior_max_N": 300,
}

PRIMARY = {
    "N_FROZEN": 1200,
    "pools": ["B1", "B2"],
    "paired": True,
    "off_arm": "frozen 510_pusht_vabe.py --vabe --vabe-arm BR",
    "on_arm": "derived 521_pusht_cab.py --vabe --vabe-arm BR --ldp --cab",
    "criteria": CRITERIA,
    "tier_rule": TIER_RULE,
    "single_run": "ONE unique pre-registered paired McNemar test; no pooling, "
                  "no seed top-up, no N change after any result.",
    "cal": "permanently excluded",
    "dev": "DESCRIPTIVE ONLY, never a stopping rule, never pooled",
    "teacher": "no teacher arm in the primary endpoint",
}

RULE = {
    "version": "v3.59",
    "codename": "CAB / Capped Admission Budget",
    "type": "PROSPECTIVE CONFIRMATORY TEST OF A POST-HOC-GENERATED HYPOTHESIS",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "status": "FROZEN BEFORE ANY v3.59 STATISTIC, EPISODE OR ARTIFACT",
    "authorisation": (
        "User said '真的太差了。。。继续' on 2026-11-10 21:21 GMT+8 after "
        "v3.58's negative release, following the explicit v3.58 answer that "
        "any continuation needs a fresh seed pool, a new preregistration and "
        "one new blind test. This round stays INSIDE the already-authorised "
        "LDP line and does NOT open faithful deployment (which needs separate "
        "authorisation)."),
    "bearing_surface": "CANDIDATE_ADMISSION_POLICY",
    "bearing_note": (
        "v3.58 changed the SOURCE of candidate chunks (POLICY_CLASS). "
        "v3.59 changes HOW OFTEN learned chunks are admitted (admission "
        "policy). It does not touch the source, the verifier, the weights, "
        "state estimation, action values or commitment cadence."),
    "hypothesis_source": {
        "artifact": "06_pusht/v358_failure_attribution.json (753, zero episode)",
        "sha256": FROZEN_V358["v358_failure_attribution.json"],
        "strata": V358A["activation_strata"],
        "pearson_r": V358A["activation_outcome_pearson_r"],
        "honest_disclosure": (
            "The hypothesis comes from a POST-HOC, POST-TREATMENT "
            "stratification of the published v3.58 blind test. It is a "
            "hypothesis, NOT an established causal effect. v3.59 tests it "
            "prospectively on a completely independent seed pool. No "
            "published delta/p was used to fit a model parameter or to "
            "rescue the v3.58 result."),
    },
    "mechanism": {
        "name": "capped admission budget",
        "budget_B_FROZEN": 3,
        "B_source": (
            "Upper edge of the 1-3-pick stratum in 753. Fixed HERE, before "
            "any v3.59 episode. B is NEVER searched, iterated or rolled back."),
        "rule": (
            "At each replan, count how many times 'LDP' has been picked so "
            "far in this episode (picks.count('LDP')). Inject the 6 learned "
            "chunks ONLY while that count < 3. Once the budget is reached, "
            "later replans use the frozen KNN planner alone."),
        "rng_invariant": (
            "ldp_replan_idx is incremented at EVERY replan even when the "
            "injection is blocked, so the deterministic DDIM RNG sequence "
            "before the cap is byte-identical to v3.58."),
        "cab_off_is_literal_no_op": True,
        "unchanged": [
            "v3.58 checkpoint and model definition",
            "6 learned chunks per admitted replan",
            "DDIM 20 steps eta=0, independent deterministic RNG",
            "frozen VABE-BR state estimation",
            "phi_of, W.dot(phi), depth-2 exact-SFC lookahead",
            "expert weights, action values, exec_steps, commitment cadence",
            "inference reads ONLY obs['pixels'] and obs['agent_pos']",
        ],
        "activation_evidence": (
            "In the ON arm, family_picks['LDP'] must be <= 3 for EVERY "
            "episode; this is the mechanism-activation invariant checked "
            "by the smoke and the audit."),
    },
    "frozen_v358_artifacts": FROZEN_V358,
    "seed_rule": {
        "pools_FROZEN": POOLS,
        "new_seed_values": len(new_seeds),
        "historical_seed_values": len(hist),
        "n_json_scanned": n_json,
        "overlap_count": len(overlap),
        "disjoint_by_set": True,
        "method": "full historical seed SET disjointness (not an upper bound)",
    },
    "power": POWER,
    "primary_endpoint": PRIMARY,
    "shard_layout": {
        "seeds_per_shard": 10,
        "H": dict(base=POOLS["H"][0], n_seeds=40, n_shards=4),
        "DEV": dict(base=POOLS["DEV"][0], n_seeds=40, n_shards=4),
        "B1": dict(base=POOLS["B1"][0], n_seeds=600, n_shards=60),
        "B2": dict(base=POOLS["B2"][0], n_seeds=600, n_shards=60),
        "arms": ["OFF510", "ON"],
        "total_shards": 256,
        "total_episodes": 2560,
        "blind_primary_paired_seeds": 1200,
        "blind_primary_episodes": 2400,
        "batch_submission_rule": (
            "ALL 256 shards submitted in ONE batch with NO intermediate "
            "inspection and NO conditional branch. H/DEV cannot physically "
            "influence the blind test."),
    },
    "red_lines": [
        "delta > 0 is a numeric direction ONLY, never significance, never "
        "TIER-1/2, never an effect improvement",
        "p < 0.05 WITH delta < 0 is statistically significant WORSENING",
        "CAL is permanently excluded; DEV is descriptive and never pooled",
        "teacher gain is a privileged upper bound, never deployable lift",
        "one unique pre-registered blind test on a fresh disjoint seed pool",
        "no seed top-up, no p-value pooling, no re-run of a published blind test",
        "no post-hoc criteria / Tier / N / budget / architecture change",
        "no using any published delta or p to fit a parameter or rescue a result",
        "mechanism activation, audit green, archive md5, 300 DPI figures and "
        "deck pages are NOT effect improvements",
        "positive and negative results are both published verbatim",
    ],
    "failure_rule": (
        "Whatever the Tier, publish verbatim with the full delivery chain. "
        "If negative or near-miss: CLOSE the LDP-injection line. Do NOT "
        "iterate B, change the injection timing, change the chunk count, "
        "add seeds, re-run, or relax any criterion. The only remaining "
        "direction is faithful deployment of the learned policy AS the "
        "controller, which requires a NEW separate authorisation."),
    "history_untouched": {
        "frozen_main_line": "17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%",
        "v353": "TIER-3 NEGATIVE (4/5)",
        "v354": "TIER-1 (110/160 -> 128/160, delta +0.1125)",
        "v355": "TIER-3 NEGATIVE (4/5)",
        "v358": "TIER-3 NEGATIVE (1/5)",
    },
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}

body = dict(
    certificate="V359 PROSPECTIVE SCOPE / PREREGISTRATION FREEZE",
    rule=RULE,
)
body["rule_sha256"] = hashlib.sha256(
    json.dumps(RULE, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V359 SCOPE FROZEN", OUT)
print("rule_sha256", body["rule_sha256"])
print("B=3 | N=1200 | 256 shards / 2560 episodes | policy episodes 0")
print("new seeds", len(new_seeds), "| historical", len(hist),
      "| overlap", len(overlap), "| json scanned", n_json)
print("power disclosed: ~50% (p_d .197) to ~78% (p_d .10)")
