#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""363 - v3.46 PROBE technical-smoke verdict. Runs ZERO episodes itself.

Reads the three PROBE result files from run_v346_probe.sh (5 TECHNICAL seeds
92000..92004, which are NOT in any effect pool) and certifies:
  (1) OFF arm of derived 370 is bit-identical to frozen 110 on all control
      / diagnostic fields (the extra 'tbf' field is INERT);
  (2) the extra field really is inert on OFF;
  (3) ON arm actually performs dual rollouts AND accumulates a cross-frame
      posterior belief (not merely a high injection rate);
  (4) per-episode counters are reset (no cumulative leakage).
"""
import os
import json
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v346_tbf_preregistration.json")


def load(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


F = load("v346_probe_frozen.json")
O = load("v346_probe_off.json")
N = load("v346_probe_on.json")
spec = load("v346_tbf_preregistration.json")

PROBE = set(spec["seeds"]["PROBE_technical"])
EFFECT = set(sum([spec["seeds"][k] for k in
                  ("CAL_excluded", "D1", "D2", "B1", "B2")], []))
assert not (PROBE & EFFECT), "PROBE seeds must be disjoint from effect pools"

KEYS = ("seed", "success", "steps", "max_coverage", "final_coverage",
        "max_hold", "official_success", "reached_090", "n_plans",
        "n_aborts", "n_parks", "n_escapes", "n_polish_wins",
        "n_hedge_updates", "final_flip", "expert_names",
        "final_expert_weights", "mean_expert_loss", "expert_weight_trace",
        "family_picks", "cov_curve", "gain_prediction", "diagnosis")


def rows(d):
    return {int(r["seed"]): r for r in d["rows"]}


fr, orr, nr = rows(F), rows(O), rows(N)
assert set(fr) == set(orr) == set(nr) == set(range(92000, 92005)), \
    "PROBE result seed sets differ"
bit_diffs = []
for s in sorted(fr):
    for k in KEYS:
        if fr[s].get(k) != orr[s].get(k):
            bit_diffs.append((s, k))
bit_identity = (len(bit_diffs) == 0)
assert bit_identity, ("OFF path NOT bit-identical", bit_diffs[:10])

COUNTERS = ("plans", "plans_with_dual", "dual_rollouts", "belief_updates",
            "votes_main", "votes_alt", "belief_nonprior_plans")


def tbf_of(r):
    return r.get("tbf") or {}


off_inert = all(
    (tbf_of(orr[s]).get("enabled") is False
     and all(int(tbf_of(orr[s]).get(k, 0)) == 0 for k in COUNTERS)
     and float(tbf_of(orr[s]).get("final_belief", 0.5)) == 0.5)
    for s in orr)
assert off_inert, "OFF 'tbf' field is NOT inert"

on_agg = {}
for k in COUNTERS:
    on_agg[k] = sum(int(tbf_of(r).get(k, 0)) for r in N["rows"])
on_enabled = all(tbf_of(r).get("enabled") is True for r in N["rows"])
activation = dict(
    plans=on_agg["plans"],
    plans_with_dual=on_agg["plans_with_dual"],
    dual_rollouts=on_agg["dual_rollouts"],
    belief_updates=on_agg["belief_updates"],
    votes_main=on_agg["votes_main"],
    votes_alt=on_agg["votes_alt"],
    belief_nonprior_plans=on_agg["belief_nonprior_plans"],
    dual_rate=(round(on_agg["plans_with_dual"] / on_agg["plans"], 6)
               if on_agg["plans"] else 0.0),
    belief_departure_rate=(
        round(on_agg["belief_nonprior_plans"] / on_agg["plans"], 6)
        if on_agg["plans"] else 0.0))
assert on_enabled and on_agg["plans"] > 0
assert on_agg["plans_with_dual"] == on_agg["plans"], \
    "some planning steps did NOT perform dual rollouts"
assert on_agg["dual_rollouts"] > 0
assert on_agg["belief_updates"] > 0, \
    "posterior belief never updated from measured feedback"
assert on_agg["votes_main"] + on_agg["votes_alt"] == on_agg["belief_updates"]
assert on_agg["belief_nonprior_plans"] > 0, \
    "belief never left the 0.5 prior (C5 would fail)"

per = [dict(seed=int(r["seed"]),
            plans=int(tbf_of(r).get("plans", 0)),
            dual_rollouts=int(tbf_of(r).get("dual_rollouts", 0)),
            belief_updates=int(tbf_of(r).get("belief_updates", 0)),
            belief_nonprior_plans=int(
                tbf_of(r).get("belief_nonprior_plans", 0)),
            final_belief=float(tbf_of(r).get("final_belief", 0.5)))
       for r in N["rows"]]
# Cumulative-leakage signature: per-episode plans STRICTLY increasing.
strictly_increasing = all(
    per[i]["plans"] > per[i - 1]["plans"] for i in range(1, len(per)))
assert not strictly_increasing, \
    "per-episode plans strictly increase -> counters leak across episodes"

out = dict(
    version="v3.46", kind="PROBE_TECHNICAL_SMOKE_VERDICT",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    effect_episodes_run=0,
    probe_seeds=sorted(PROBE & set(fr)),
    probe_episodes_in_inputs=len(fr) + len(orr) + len(nr),
    bit_identity=dict(
        result=bit_identity,
        compared_fields=list(KEYS),
        n_fields=len(KEYS), n_seeds=len(fr),
        differences=bit_diffs,
        note=("derived 370 appends one INERT 'tbf' result field; all "
              "control/diagnostic fields are compared verbatim")),
    off_inert_field=off_inert,
    on_activation=activation,
    per_episode=per,
    counters_reset_verified=not strictly_increasing,
    elapsed_s=dict(frozen=F.get("elapsed_s"),
                   off=O.get("elapsed_s"), on=N.get("elapsed_s")),
    disclosure=(
        "360's first execution aborted on a local field-name KeyError; it "
        "wrote no certificate and ran no episode. This PROBE smoke is "
        "TECHNICAL ONLY: its seeds are excluded from the effect estimate "
        "and are never used for tuning."),
    honest_boundary=(
        "A high dual-rollout rate or a high belief-departure rate proves "
        "the mechanism RAN; it is NOT evidence of an effect improvement."),
)
with open(os.path.join(PDIR, "v346_probe_verdict.json"), "w",
          encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)

print("=== V346 PROBE VERDICT (zero EFFECT episodes) ===")
print("bit identity", bit_identity, "| compared", len(KEYS),
      "fields x", len(fr), "seeds | differences", len(bit_diffs))
print("OFF inert field", off_inert)
print("ON activation", activation)
print("per-episode plans", [p["plans"] for p in per],
      "| counters reset verified", not strictly_increasing)
print("elapsed (s)", out["elapsed_s"])
print("wrote v346_probe_verdict.json")
