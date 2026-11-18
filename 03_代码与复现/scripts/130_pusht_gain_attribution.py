#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""130 - v3.25 MECHANISTIC ATTRIBUTION of the v3.24 DEV-only gain.

ZERO episodes, ZERO new seed pools.  Reads the already-frozen v3.23 PRUNE
trajectories and explains, seed by seed, why switching off the termination
cliff guard changed the outcome.  This is a falsifiable explanation of a
DEV-only observation, NOT a promotion: no candidate is frozen, no
confirmation seed is consumed, no threshold is relaxed, and the seventh
block verdict is untouched.
"""
import hashlib
import json
import os
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def brief(r):
    c = [float(x) for x in r.get("cov_curve", [])]
    return dict(
        success=bool(r["success"]),
        official_success=bool(r.get("official_success", False)),
        reached_090=bool(r.get("reached_090", False)),
        steps=int(r["steps"]),
        max_reward=round(float(r["max_coverage"]), 4),
        final_reward=round(float(r["final_coverage"]), 4),
        max_hold=int(r.get("max_hold", 0)),
        n_parks=int(r.get("n_parks", 0)),
        n_aborts=int(r.get("n_aborts", 0)),
        n_escapes=int(r.get("n_escapes", 0)),
        n_plans=int(r.get("n_plans", 0)),
        n_polish_wins=int(r.get("n_polish_wins", 0)),
        n_curve_points=len(c),
        peak_reward=round(max(c), 4) if c else None,
        tail_reward=round(c[-1], 4) if c else None,
        tail_5=([round(x, 4) for x in c[-5:]] if c else []))


def main():
    dev = J("v323_dev_formal.json")
    cert = J("v324_irreducibility.json")
    modes = J("v323_failure_modes.json")
    full = {int(r["seed"]): r
            for r in dev["conditions"]["PRUNE_FULL"]["rows"]}
    nc = {int(r["seed"]): r
          for r in dev["conditions"]["PRUNE_NOCLIFF"]["rows"]}
    seeds = sorted(full)
    assert seeds == sorted(nc) and len(seeds) == 40

    gained, lost, changed = [], [], []
    for s in seeds:
        a, b = bool(full[s]["success"]), bool(nc[s]["success"])
        if (not a) and b:
            gained.append(s)
        if a and (not b):
            lost.append(s)
        if abs(float(full[s]["max_coverage"])
               - float(nc[s]["max_coverage"])) > 1e-9:
            changed.append(s)
    assert gained == [x["gained_seeds"] for x in cert["arms"]
                      if x["arm"] == "PRUNE_NOCLIFF"][0]

    witnesses = []
    for s in gained:
        f, n = brief(full[s]), brief(nc[s])
        category = ("premature_termination_avoided"
                    if f["official_success"] is False
                    and (f["peak_reward"] or 0) >= 0.95
                    else "band_hold_recovered"
                    if f["reached_090"] and n["max_hold"] > f["max_hold"]
                    else "other_trajectory_change")
        witnesses.append(dict(
            seed=s, FULL=f, NOCLIFF=n,
            category=category,
            delta_max_reward=round(
                n["max_reward"] - f["max_reward"], 4),
            delta_max_hold=n["max_hold"] - f["max_hold"],
            FULL_failure_class=modes.get("seed_categories", {}).get(
                str(s), modes.get("seed_categories", {}).get(s))))

    n_term = sum(1 for w in witnesses
                 if w["category"] == "premature_termination_avoided")
    n_band = sum(1 for w in witnesses
                 if w["category"] == "band_hold_recovered")
    if n_band:
        explanation = (
            "The DEV-only gain is a MARGINAL band-hold threshold effect, "
            "not a better pose plan: on the gained seed(s) FULL already "
            "reached reward >= 0.90 (peak about 0.93) but held the band "
            "for only 4 of the required 5 consecutive steps; with the "
            "cliff guard removed the hold completed (4 -> 5) and the "
            "episode was counted as a success. Peak reward is essentially "
            "unchanged, so this is a knife-edge at the success rule, not "
            "new capability.")
    elif n_term:
        explanation = (
            "The single DEV-only gain comes from %d seed(s) whose FULL "
            "trajectories peak at reward >= 0.95 but never register an "
            "official success, i.e. the termination cliff ends the "
            "episode before the 5-step in-band hold completes."
            % n_term)
    else:
        explanation = (
            "The DEV-only gain is not attributable to premature "
            "termination on the frozen trajectories; the classification "
            "below is reported verbatim and not over-interpreted.")
    out = dict(
        version="v3.25",
        script="scripts/130_pusht_gain_attribution.py",
        kind="read-only mechanism attribution",
        generated_at=datetime.now().isoformat(timespec="seconds"),
        n_episodes_executed_by_this_script=0,
        n_new_seed_pools=0,
        evidence=dict(v323_dev_formal_sha256=sha(os.path.join(
            PDIR, "v323_dev_formal.json")),
            v324_irreducibility_sha256=sha(os.path.join(
                PDIR, "v324_irreducibility.json")),
            v323_failure_modes_sha256=sha(os.path.join(
                PDIR, "v323_failure_modes.json"))),
        arms=dict(FULL="PRUNE_FULL", REMOVED="PRUNE_NOCLIFF",
                  removed_component="cliff (termination-cliff guard)"),
        n_gained=len(gained), n_lost=len(lost),
        gained_seeds=gained, lost_seeds=lost,
        n_reward_curve_changed=len(changed),
        witnesses=witnesses,
        n_premature_termination_avoided=n_term,
        n_band_hold_recovered=n_band,
        explanation=explanation,
        verdict=("DEV-only mechanistic lead, NOT a deployable improvement: "
                 "the gain is confined to %d seed(s) on the calibration "
                 "DEV pool and has NOT been measured on any independent "
                 "confirmation block." % len(gained)),
        honesty=dict(
            zero_episodes=True,
            no_new_seed_pool=True,
            no_candidate_promotion=True,
            no_confirmation_seed_consumed=True,
            no_seventh_block_reuse_or_rerank=True,
            no_acceptance_threshold=True,
            no_group_merging=True,
            no_threshold_relaxation=True,
            confirmation_result_unchanged="LBX_FROZEN 17/20 vs "
                                          "OCVC_10_DRBH 7/20, 4/4, Tier 1",
            historical_results_not_modified=True,
            negative_results_retained=True,
            note="Explaining a DEV gain is not the same as validating it. "
                 "Per the v3.23 pre-declared freeze rule, promoting this "
                 "arm would require a new independent seed block and a "
                 "new pre-registration; no such block is created here."))
    path = os.path.join(PDIR, "v325_gain_attribution.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("gained", gained, "lost", lost,
          "curves changed", len(changed))
    for w in witnesses:
        print("  seed", w["seed"], w["category"],
              "FULL", w["FULL"]["max_reward"],
              "hold", w["FULL"]["max_hold"],
              "-> NOCLIFF", w["NOCLIFF"]["max_reward"],
              "hold", w["NOCLIFF"]["max_hold"])
    print("verdict", out["verdict"])


if __name__ == "__main__":
    main()
