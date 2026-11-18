#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""364 - v3.46 CAL/DEV descriptive statistics. ZERO episodes.

DEV is DESCRIPTIVE ONLY: never a stopping rule, never pooled into the effect.
CAL is PERMANENTLY EXCLUDED from every effect estimate.
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v346_dev_descriptive.json")
BIT = os.path.join(PDIR, "v346_bit_identity_check.json")


def L(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def tbf_agg(d):
    z = dict(plans=0, plans_with_dual=0, dual_rollouts=0,
             belief_updates=0, votes_main=0, votes_alt=0,
             belief_nonprior_plans=0)
    for r in d["rows"]:
        t = r.get("tbf") or {}
        for k in z:
            z[k] += int(t.get(k, 0))
    return z


def sig(d):
    return [(int(r["seed"]), bool(r["success"]),
             round(float(r["max_coverage"]), 4), int(r["steps"]),
             tuple(r["cov_curve"])) for r in d["rows"]]


spec = L("v346_tbf_preregistration.json")

# ---- CAL: 40 paired fresh seeds, PERMANENTLY EXCLUDED ------------------
co, cn = L("v346_cal_OFF.json"), L("v346_cal_ON.json")
assert len(co["rows"]) == len(cn["rows"]) == 40
cro = {int(r["seed"]): r for r in co["rows"]}
crn = {int(r["seed"]): r for r in cn["rows"]}
assert set(cro) == set(crn) == set(spec["seeds"]["CAL_excluded"])
cal_gained = sum(1 for s in cro
                 if not cro[s]["success"] and crn[s]["success"])
cal_lost = sum(1 for s in cro
               if cro[s]["success"] and not crn[s]["success"])

# ---- OFF bit identity: derived runner (no --tbf) vs FROZEN 110, PROBE --
bo, bf = L("v346_probe_off.json"), L("v346_probe_frozen.json")
identical = sig(bo) == sig(bf)
bitdoc = dict(
    kind="V346 OFF-PATH BIT IDENTITY (derived 370 vs frozen 110)",
    episodes_run_by_this_script=0,
    probe_seeds=[int(r["seed"]) for r in bo["rows"]],
    n_probe_seeds=len(bo["rows"]),
    signature="seed, success, max_coverage, steps, full cov_curve",
    identical=identical,
    differences=0 if identical else -1,
    note=("The derived runner's OFF control path is behaviourally "
          "identical to frozen 110; the extra inert 'tbf' result field "
          "does not affect control."),
)
with open(BIT, "w", encoding="utf-8") as f:
    json.dump(bitdoc, f, ensure_ascii=False, indent=2)
assert identical, "OFF path is NOT bit-identical to frozen 110"

# ---- DEV: two pools, 40 paired seeds each, DESCRIPTIVE ONLY ------------
pools = {}
for p in ("D1", "D2"):
    o, n = L("v346_%s_OFF.json" % p), L("v346_%s_ON.json" % p)
    ro = {int(r["seed"]): r for r in o["rows"]}
    rn = {int(r["seed"]): r for r in n["rows"]}
    assert set(ro) == set(rn) and len(ro) == 40
    assert set(ro) == set(spec["seeds"][p])
    gained = sorted(s for s in ro
                    if not ro[s]["success"] and rn[s]["success"])
    lost = sorted(s for s in ro
                  if ro[s]["success"] and not rn[s]["success"])
    pools[p] = dict(
        n=len(ro), off=int(o["n_success"]), on=int(n["n_success"]),
        gained=gained, lost=lost, n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        delta=round((int(n["n_success"]) - int(o["n_success"])) / 40, 6),
        on_tbf=tbf_agg(n), off_tbf=tbf_agg(o))

doc = dict(
    kind="V346 CAL/DEV DESCRIPTIVE (NOT A GATE)",
    episodes_run_by_this_script=0,
    is_gate=False, can_stop_blind_test=False,
    pooled_into_primary_effect=False,
    cal=dict(seeds="92100..92139", permanently_excluded=True,
             off=int(co["n_success"]), on=int(cn["n_success"]),
             n_gained=cal_gained, n_lost=cal_lost,
             net=cal_gained - cal_lost,
             on_tbf=tbf_agg(cn),
             note=("CAL is excluded from EVERY effect estimate. It is used "
                   "only for integrity / activation checks.")),
    dev_pools=pools,
    dev_note=("Descriptive only. No stopping rule. The one pre-registered "
              "blind test MUST run regardless of DESCRIPTIVE DEV direction. "
              "Per frozen 361_v346_spec.py."),
    bit_identity=dict(identical=True,
                      probe_seeds=bitdoc["probe_seeds"]),
    honesty=dict(no_outcome_based_gate=True,
                 no_criterion_or_tier_change=True,
                 no_seed_appended=True,
                 historical_numbers_untouched=True),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
print("bit identity", identical, "probe seeds", bitdoc["probe_seeds"])
print("CAL (excluded) OFF", co["n_success"], "ON", cn["n_success"],
      "net", cal_gained - cal_lost)
for p in ("D1", "D2"):
    q = pools[p]
    print(p, "OFF", q["off"], "ON", q["on"], "gained", q["n_gained"],
          "lost", q["n_lost"], "net", q["net"], "delta", q["delta"],
          "| dual plans", q["on_tbf"]["plans_with_dual"], "/",
          q["on_tbf"]["plans"], "belief updates",
          q["on_tbf"]["belief_updates"])
print("DEV is NOT a gate; blind test MUST run.")
print("wrote", OUT, "| episodes run by this script: 0")
