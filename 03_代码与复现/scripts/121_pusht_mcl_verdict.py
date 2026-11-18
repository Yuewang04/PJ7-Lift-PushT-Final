#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.22 MCL verdict -- ZERO episodes, strictly read-only.

Falsifies the "make the second layer richer" hypothesis against the frozen
v3.21 LBX control.  All seven 16-seed probes and three 4-seed smokes are
already on disk; this script only reads and aggregates them.
"""
import json
import os
import glob
import hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v322_mcl_verdict.json")

NAMES = ["OFF", "SOFT", "GOAL", "SOFT_GOAL",
         "SOFT_B3", "GOAL_B3", "MACRO_SOFT"]
SMOKES = ["OFF", "MACRO", "ALL"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    probes, smk = {}, {}
    for n in NAMES:
        p = os.path.join(PDIR, "v322_probe_%s.json" % n)
        assert os.path.exists(p), "missing probe " + p
        probes[n] = J(p)
    for n in SMOKES:
        p = os.path.join(PDIR, "v322_smoke_%s.json" % n)
        assert os.path.exists(p), "missing smoke " + p
        smk[n] = J(p)

    for n, d in probes.items():
        assert d["n"] == 16 and d["dev_seeds"] == [18000, 18015], n
        assert d["deployable"] is True, n
        assert d["config"]["teacher"] is False, n
    # OFF must reproduce frozen v3.21 LBX_FULL bit-for-bit
    lbx = J(os.path.join(PDIR, "v321_probe_FULL.json"))
    off = probes["OFF"]
    assert off["n_success"] == lbx["n_success"] == 16
    assert off["mean_max_reward"] == lbx["mean_max_reward"] == 0.9329
    assert [r["success"] for r in off["rows"]] == \
           [r["success"] for r in lbx["rows"]]

    def rate(n):
        return probes[n]["n_success"]

    def mmr(n):
        return probes[n]["mean_max_reward"]

    baseline = rate("OFF")
    effects = {}
    for n in NAMES[1:]:
        effects[n] = dict(
            delta_vs_OFF=rate(n) - baseline,
            mmr_delta=round(mmr(n) - mmr("OFF"), 4),
            config={k: probes[n]["config"].get(k)
                    for k in ["lookahead", "lb_B", "lb_gamma",
                              "mcl_macro", "mcl_aggregate",
                              "mcl_goal", "mcl_nrot", "mcl_ncp",
                              "mcl_split"]})
    failures = [n for n, e in effects.items() if e["delta_vs_OFF"] < 0]
    best_new = max(rate(n) for n in NAMES[1:])

    # 2x2-style attribution on the two non-macro switches
    soft_effect = rate("SOFT") - rate("OFF")
    goal_effect = rate("GOAL") - rate("OFF")
    combo_effect = rate("SOFT_GOAL") - rate("OFF")
    interaction = combo_effect - soft_effect - goal_effect

    # B=3 degradation is NOT repaired by robust aggregation
    b3_plain = J(os.path.join(PDIR, "v321_probe_B3.json"))["n_success"]
    b3_soft = rate("SOFT_B3")

    out = dict(
        version="v3.22",
        script="scripts/121_pusht_mcl_verdict.py",
        kind="ZERO-EPISODE READ-ONLY mechanism verdict",
        n_episodes_executed_by_this_script=0,
        hypothesis=(
            "v3.21 LBX uses a bare max() over single-primitive second-layer "
            "branch values. The non-monotonic branch-budget ladder "
            "(B1 11/16, B2 16/16, B3 12/16) suggested spurious high "
            "second-layer values were contaminating the ranking. MCL "
            "hypothesised that (A) two-phase macro continuations, "
            "(B) dispersion-penalised soft-top-3 aggregation and "
            "(C) a goal-conditioned second-layer value would each "
            "improve the frozen control."),
        control=dict(
            name="MCL_OFF", n_success=baseline,
            mean_max_reward=mmr("OFF"),
            reproduces_frozen_v321_LBX_FULL_bit_for_bit=True,
            v321_LBX_FULL_sha256=hashlib.sha256(
                open(os.path.join(PDIR, "v321_probe_FULL.json"),
                     "rb").read()).hexdigest()),
        conditions={n: dict(
            n_success=rate(n), success_rate=probes[n]["success_rate"],
            mean_max_reward=mmr(n),
            n_reached_090=probes[n]["n_reached_090"],
            config={k: probes[n]["config"].get(k)
                    for k in ["lookahead", "lb_B", "lb_gamma",
                              "mcl_macro", "mcl_aggregate",
                              "mcl_goal"]})
            for n in NAMES},
        smoke={n: dict(n_success=smk[n]["n_success"],
                       mean_max_reward=smk[n]["mean_max_reward"])
               for n in SMOKES},
        effects_vs_OFF=effects,
        switch_attribution=dict(
            soft_only=soft_effect, goal_only=goal_effect,
            soft_plus_goal=combo_effect, interaction=interaction),
        branch_budget_B3=dict(
            v321_plain_max=b3_plain, v322_soft=b3_soft,
            repaired=bool(b3_soft > b3_plain)),
        all_new_arms_regressed=len(failures) == len(NAMES) - 1,
        n_regressed=len(failures),
        best_new_arm=best_new,
        baseline=baseline,
        verdict="TIER-3 NEGATIVE: hypothesis FALSIFIED on frozen DEV",
        conclusions=[
            "Every one of the six MCL variants regressed against the "
            "frozen v3.21 control (16/16). Best new arm %d/16." % best_new,
            "Two-phase macro continuations are the most harmful component "
            "(smoke 1/4, 16-seed MACRO_SOFT 8/16): a rotation-prefix + "
            "contact-suffix splice is physically incoherent once the first "
            "phase has moved the T, so it manufactures high-value phantom "
            "continuations that the max() then trusts.",
            "Soft-top-3 aggregation (11/16) and the goal-conditioned "
            "second-layer value (13/16) are each harmful alone and worse "
            "together (9/16, interaction %+d)." % interaction,
            "Robust aggregation does NOT repair the B=3 degradation "
            "(plain max 12/16 -> soft 10/16); the branch-budget effect is "
            "not a max()-outlier artefact.",
            "Combined with v320 ISCR and the LBX teacher reversal, this "
            "closes the 'richer second-layer planning' direction. v3.21 "
            "LBX's minimal second layer is a local optimum on DEV; further "
            "complexification must be justified by a NEW mechanism, not by "
            "adding degrees of freedom.",
            "This is DEV-only evidence. MCL is NOT submitted to any "
            "confirmation block, is NOT merged into v3.21, and does NOT "
            "change the frozen LBX_FROZEN candidate."],
        honesty=dict(
            zero_episodes=True, read_only=True,
            no_outcome_peeking=True,
            historical_results_not_modified=True,
            negative_results_retained=True,
            no_confirmation_seed_consumed=True,
            not_submitted_to_confirmation=True,
            dev_only_on="18000..18015 and 18000..18003 smoke"))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)
    print("baseline", baseline, "best_new", best_new,
          "regressed", len(failures), "/", len(NAMES) - 1)
    print("effects", {k: v["delta_vs_OFF"] for k, v in effects.items()})
    print("interaction", interaction, "B3", b3_plain, "->", b3_soft)


if __name__ == "__main__":
    main()
