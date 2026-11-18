#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""382 - v3.47 PROBE technical-smoke verdict. ZERO new effect episodes.

Compares frozen 110 vs derived 380 WITHOUT --cep on 23 row fields x 5
technical seeds; verifies the OFF path is bit-identical (inert `cep` field),
and verifies the ON path actually initialises from the frozen a0.
"""
import os
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v347_probe_verdict.json")
BIT = os.path.join(PDIR, "v347_bit_identity_check.json")

KEYS = ("seed", "success", "steps", "max_coverage", "final_coverage",
        "max_hold", "official_success", "reached_090", "n_plans",
        "n_aborts", "n_parks", "n_escapes", "n_polish_wins",
        "n_hedge_updates", "final_flip", "expert_names",
        "final_expert_weights", "mean_expert_loss",
        "expert_weight_trace", "family_picks", "cov_curve",
        "gain_prediction", "diagnosis")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


F, O, N = (J("v347_probe_frozen.json"),
           J("v347_probe_off.json"),
           J("v347_probe_on.json"))
prior = J("v347_cep_prior.json")
a0 = prior["a0"]

assert len(F["rows"]) == len(O["rows"]) == len(N["rows"]) == 5
assert [r["seed"] for r in F["rows"]] == list(range(93000, 93005))


def norm(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


diffs = []
for i, (rf, ro) in enumerate(zip(F["rows"], O["rows"])):
    for k in KEYS:
        if norm(rf.get(k)) != norm(ro.get(k)):
            diffs.append(dict(seed=int(rf["seed"]), key=k,
                              frozen=norm(rf.get(k))[:80],
                              off=norm(ro.get(k))[:80]))
bit_identity = len(diffs) == 0
assert bit_identity, ("OFF path is NOT bit-identical", diffs[:5])

# OFF inert field: derived runner adds `cep` but enabled=False everywhere.
off_inert = all(r.get("cep", {}).get("enabled") is False
                and r.get("cep", {}).get("prior_source") is None
                and abs(float(r.get("cep", {}).get(
                    "l1_from_uniform", -1.0))) < 1e-9
                for r in O["rows"])
assert off_inert, "OFF cep field is not inert"

# ON activation.
on_enabled = all(r["cep"]["enabled"] is True for r in N["rows"])
init_match = all(
    max(abs(float(x) - float(y)) for x, y in
        zip(r["cep"]["initial_a"], a0)) < 3e-6
    for r in N["rows"])
l1s = [float(r["cep"]["l1_from_uniform"]) for r in N["rows"]]
assert on_enabled, "ON cep not enabled on every episode"
assert init_match, "ON initial a != frozen a0"
assert min(l1s) >= 0.01, ("a0 too close to uniform", l1s)

# Counters are per-episode: initial_a must be IDENTICAL on every episode
# (no online accumulation across episodes).
same_init = all(norm(r["cep"]["initial_a"]) ==
                norm(N["rows"][0]["cep"]["initial_a"])
                for r in N["rows"])
assert same_init, "a0 drifted across episodes (forbidden accumulation)"

policy_changed = any(
    norm(F["rows"][i].get("family_picks")) !=
    norm(N["rows"][i].get("family_picks"))
    for i in range(5))

bit = dict(
    version="v3.47", kind="OFF_BIT_IDENTITY_CHECK",
    episodes_run=0, episodes_run_by_this_script=0,
    script="scripts/382_v347_probe.py",
    compared_fields=len(KEYS), compared_seeds=len(F["rows"]),
    differences=diffs, bit_identity=bit_identity,
    off_inert_field=off_inert,
    note=("The derived 380 adds an inert `cep` result field on the OFF "
          "path; all 23 pre-existing row fields are byte-identical to "
          "frozen 110, including the full cov_curve."))
with open(BIT, "w", encoding="utf-8") as f:
    json.dump(bit, f, ensure_ascii=False, indent=2)

ver = dict(
    version="v3.47", kind="CEP_PROBE_TECHNICAL_SMOKE_VERDICT",
    episodes_run=0, episodes_run_by_this_script=0,
    script="scripts/382_v347_probe.py",
    probe_seeds=[int(r["seed"]) for r in F["rows"]],
    effect_episodes_run=0,
    bit_identity=bit_identity,
    compared_fields_x_seeds="%d x %d" % (len(KEYS), len(F["rows"])),
    differences=len(diffs),
    off_inert_field=off_inert,
    on_activation=dict(
        enabled_on_all_episodes=on_enabled,
        initial_a_equals_frozen_a0=init_match,
        l1_from_uniform_per_episode=[round(x, 6) for x in l1s],
        a0_stable_across_episodes=same_init,
        policy_changed_on_probe=policy_changed,
        a0=prior["a0"]),
    disclosure=(
        "PROBE is a TECHNICAL smoke on 5 non-effect seeds. It verifies "
        "bit-identity and mechanism activation ONLY. It is NOT an effect "
        "result, NOT a stopping rule and cannot change any criterion, "
        "statistic or Tier."),
    honest_boundary=(
        "Activation here proves the mechanism RAN; it does NOT prove an "
        "effect and is NOT an effect improvement."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(ver, f, ensure_ascii=False, indent=2)

print("=== V347 PROBE VERDICT (ZERO EFFECT EPISODES) ===")
print("bit identity", bit_identity, "| compared", len(KEYS),
      "fields x", len(F["rows"]), "seeds | differences", len(diffs))
print("OFF inert field", off_inert)
print("ON activation", ver["on_activation"])
print("effect episodes run by this script: 0")
