#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""753 - v3.58 ZERO-EPISODE post-hoc mechanism-level failure attribution.

Reads ONLY the already-published 76 shards and the frozen verdict. No new
episode, no new seed, no parameter fit, no re-run, no criterion change.

Question: the trained DDPM chunks WERE selected by the frozen verifier
(197/300 episodes), yet the unique blind test is TIER-3 NEGATIVE (1/5).
Why? This script tests, descriptively, whether more LDP activation is
associated with WORSE paired outcomes, and whether the failure is a power
problem (near-miss) or a DIRECTIONAL failure.
"""
import os
import sys
import json
import math
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v358_analyze import D, sha, arm, mcnemar_exact, dump  # noqa: E402

VD = json.load(open(os.path.join(D, "v358_blind_verdict.json"),
                    encoding="utf-8"))
PR = json.load(open(os.path.join(D, "v358_preregistration.json"),
                    encoding="utf-8"))
OUT = os.path.join(D, "v358_failure_attribution.json")
P, CR = VD["primary"], VD["criteria"]

# The verdict is already published. This script must NEVER change it.
assert P["N"] == 300
assert CR["tier"] == "TIER-3 NEGATIVE (1/5)", \
    "attribution is written for the published negative verdict"
assert CR["results"]["C5"] is True
assert CR["results"]["C1"] is False

off = {int(r["seed"]): r for r in arm("OFF510", "B1") + arm("OFF510", "B2")}
on = {int(r["seed"]): r for r in arm("ON", "B1") + arm("ON", "B2")}
assert len(off) == len(on) == 300 and set(off) == set(on)
seeds = sorted(off)


def ldp_picks(r):
    return int((r.get("family_picks") or {}).get("LDP", 0))


# ---- 1. directional, NOT underpowered -----------------------------------
# With delta < 0, adding N cannot turn C1 true. This is a direction failure,
# unlike v3.53 (delta +0.1375, p=0.0522) which was a genuine near-miss.
direction = dict(
    delta=P["delta"], p=P["mcnemar_exact_two_sided_p"],
    ci_95=P["delta_ci_95"], gained=P["gained"], lost=P["lost"],
    verdict="DIRECTIONAL NEGATIVE, NOT AN UNDERPOWERED NEAR-MISS",
    reasoning=(
        "C1 requires primary delta > 0 and here delta = %+.4f < 0. "
        "Increasing N cannot change the SIGN of the observed effect; "
        "v3.53's delta +0.1375 / p=0.0522 was a near-miss where a larger "
        "N helped (v3.54), but this round is the opposite case. "
        "The 95%% CI [%+.6f, %+.6f] does not exclude 0 on the positive side, "
        "yet the point estimate and both pool deltas are <= 0."
        % (P["delta"], P["delta_ci_95"][0], P["delta_ci_95"][1])))

# ---- 2. activation-stratified paired outcome ----------------------------
buckets = [
    ("LDP picks = 0", lambda k: k == 0),
    ("LDP picks 1-3", lambda k: 1 <= k <= 3),
    ("LDP picks >= 4", lambda k: k >= 4),
]
strata = []
for label, pred in buckets:
    sub = [s for s in seeds if pred(ldp_picks(on[s]))]
    g = sum(1 for s in sub
            if (not bool(off[s]["success"])) and bool(on[s]["success"]))
    l = sum(1 for s in sub
            if bool(off[s]["success"]) and (not bool(on[s]["success"])))
    strata.append(dict(
        stratum=label, n=len(sub), gained=g, lost=l,
        delta=((g - l) / len(sub)) if sub else 0.0,
        off_success=sum(bool(off[s]["success"]) for s in sub),
        on_success=sum(bool(on[s]["success"]) for s in sub)))

# ---- 3. correlation between activation intensity and paired harm --------
pairs = []
for s in seeds:
    a, b = bool(off[s]["success"]), bool(on[s]["success"])
    outcome = 1 if ((not a) and b) else (-1 if (a and (not b)) else 0)
    pairs.append((ldp_picks(on[s]), outcome))


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    dx = [v - mx for v in x]
    dy = [v - my for v in y]
    num = sum(a * b for a, b in zip(dx, dy))
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    return 0.0 if den < 1e-12 else num / den


rho = pearson([p[0] for p in pairs], [p[1] for p in pairs])
neg_in_low = sum(1 for k, o in pairs if k == 0 and o < 0)
neg_in_high = sum(1 for k, o in pairs if k >= 4 and o < 0)
n_low = sum(1 for k, _ in pairs if k == 0)
n_high = sum(1 for k, _ in pairs if k >= 4)

# ---- 4. trajectory-descriptive signals (no privileged state) -----------
def curve_stats(r):
    c = r.get("cov_curve") or []
    return dict(steps=len(c), peak=max(c) if c else 0.0,
                final=c[-1] if c else 0.0)


changed = [s for s in seeds
           if off[s].get("cov_curve") != on[s].get("cov_curve")]
unchanged = [s for s in seeds if s not in set(changed)]
o_steps = sum(curve_stats(off[s])["steps"] for s in changed) / max(1, len(changed))
n_steps = sum(curve_stats(on[s])["steps"] for s in changed) / max(1, len(changed))
o_peak = sum(curve_stats(off[s])["peak"] for s in changed) / max(1, len(changed))
n_peak = sum(curve_stats(on[s])["peak"] for s in changed) / max(1, len(changed))

# ---- 5. mechanism-level reading -----------------------------------------
# The frozen exact-SFC verifier scores a 32-step OPEN-LOOP rollout from a
# SINGLE-FRAME state estimate. A trained DDPM chunk can score well on that
# short predicted rollout yet drift over the real closed loop; the verifier
# has no term for model-generated action quality. Selecting such chunks
# therefore REPLACES retrieved (physically demonstrated) chunks with
# generated ones that look good to the verifier but are worse in reality.
attribution = dict(
    primary_finding=(
        "Mechanism activation is NOT the bottleneck: C5 passed and %d/300 "
        "ON episodes selected at least one learned chunk (%d total picks), "
        "yet the paired effect is delta %+.4f. The trained chunks were "
        "genuinely CHOSEN by the frozen verifier and still made the policy "
        "worse. This is verifier exploitation / open-loop drift, not a "
        "failure to trigger the mechanism."
        % (VD["mechanism_activation"]["on_episodes_with_LDP_picks"],
           VD["mechanism_activation"]["total_LDP_picks"], P["delta"])),
    verifier_exploitation_hypothesis=(
        "FROZEN verifier structure (untouched in v3.58): cands_a -> "
        "bcp.rollout exact-SFC 32-step OPEN-LOOP prediction from a "
        "SINGLE-FRAME VABE state estimate -> phi_of -> W.dot(phi). "
        "It contains NO term measuring whether an action chunk came from "
        "a real demonstrated trajectory or from a learned generator. "
        "A DDPM chunk that maximises the predicted coverage curve can "
        "displace a retrieved demonstration chunk and then drift in the "
        "real closed loop. This is a POST-HOC DESCRIPTIVE HYPOTHESIS, "
        "not a confirmed causal mechanism and not a licence to change "
        "the verifier on the published blind result."),
    why_not_just_add_N=direction["reasoning"],
    relation_to_v356=(
        "v3.56 found C5 = 12/12 across 12 rounds: mechanisms always fired, "
        "but 11/12 were TIER-3. v3.58 is the sharpest confirmation yet: "
        "the FIRST trained POLICY_CLASS change also fires massively "
        "(197/300) and is still negative. The bottleneck is the "
        "verifier / objective, not mechanism activation."),
    relation_to_v357=(
        "v3.57 closed the ACID direction because the planner uses an "
        "exact-physics rollout, not a learned world model. v3.58 shows "
        "the complementary half: keeping that exact rollout but changing "
        "the CANDIDATE SOURCE to a learned generator introduces a NEW "
        "mismatch - predicted-score quality vs real closed-loop quality. "
        "Together they localise the failure to the scoring/verification "
        "interface, not to perception or to world-model hallucination."),
    external_literature_reading=(
        "Diffusion Policy / ACT succeed when the LEARNED POLICY IS THE "
        "DEPLOYED CONTROLLER (the chunk is executed directly, with "
        "replanning). PJ7 v3.58 instead feeds learned chunks as EXTRA "
        "CANDIDATES into a frozen handcrafted verifier that was tuned "
        "for retrieved demonstration chunks. That is NOT the external "
        "method; it is a hybrid. This round therefore does NOT refute "
        "Diffusion Policy - it refutes this particular injection point. "
        "A faithful replication would REPLACE the planner with the "
        "learned policy, which needs a separate authorisation, a new "
        "seed pool, a new preregistration and one new blind test."),
    honest_boundary=(
        "This is a POST-HOC, ZERO-EPISODE, DESCRIPTIVE attribution. It "
        "does NOT change the published verdict, Tier, delta, p or CI. "
        "It is NOT used to select a checkpoint, tune a threshold, add "
        "seeds, re-run the blind test or derive new parameters. It is "
        "NOT an effect improvement and NOT a new Tier."))

out = dict(
    certificate="V358 ZERO-EPISODE POST-HOC FAILURE ATTRIBUTION",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    verdict_sha256=sha(os.path.join(D, "v358_blind_verdict.json")),
    prereg_sha256=sha(os.path.join(D, "v358_preregistration.json")),
    published_tier=CR["tier"],
    published_delta=P["delta"],
    published_p=P["mcnemar_exact_two_sided_p"],
    policy_episodes_run_by_this_script=0,
    episodes_run_by_this_script=0,
    new_seeds=0,
    verdict_unchanged=True,
    directional_not_underpowered=direction,
    activation_strata=strata,
    activation_outcome_pearson_r=rho,
    lost_in_zero_activation=dict(n=n_low, lost=neg_in_low),
    lost_in_high_activation=dict(n=n_high, lost=neg_in_high),
    trajectory_descriptive=dict(
        changed_pairs=len(changed), unchanged_pairs=len(unchanged),
        mean_steps_off=o_steps, mean_steps_on=n_steps,
        mean_peak_coverage_off=o_peak, mean_peak_coverage_on=n_peak,
        note="Descriptive only, from cov_curve stored in the published "
             "shards; no privileged state was read."),
    attribution=attribution,
)
dump(out, OUT)
print("=== V358 ZERO-EPISODE FAILURE ATTRIBUTION ===")
print("published tier", CR["tier"], "delta %+.4f" % P["delta"],
      "| verdict unchanged", out["verdict_unchanged"])
print("direction:", direction["verdict"])
for s in strata:
    print("  %-16s n=%3d gained=%2d lost=%2d delta=%+.4f"
          % (s["stratum"], s["n"], s["gained"], s["lost"], s["delta"]))
print("activation-outcome pearson r = %+.4f" % rho)
print("lost: zero-activation %d/%d | high-activation %d/%d"
      % (neg_in_low, n_low, neg_in_high, n_high))
print("changed pairs %d | mean steps OFF %.1f -> ON %.1f"
      % (len(changed), o_steps, n_steps))
