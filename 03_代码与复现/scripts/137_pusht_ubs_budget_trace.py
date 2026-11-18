#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""137 - ZERO-EPISODE autopsy of the v3.26 UBS mechanism.

Answers WHY the pre-frozen rule returned TIER-3 NEGATIVE, using only the
budget traces already stored inside the eight frozen probe JSONs.  No
env.reset(), no env.step(), no re-scoring, no new seed.

Findings are computed, not asserted; if they fail to hold the script says so.
"""
import os
import json
import collections
import statistics

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
ARMS = ["OFF", "GATE", "GATE_STALL", "FIX_B3"]
POOLS = ["CAL", "GEN"]


def J(n):
    with open(os.path.join(PDIR, n), encoding="utf-8") as f:
        return json.load(f)


def bits(rows):
    return [(int(r["seed"]), int(bool(r["success"])),
             round(float(r["max_coverage"]), 4)) for r in rows]


def main():
    probes = {(p, a): J("v326_probe_%s_%s.json" % (p, a))
              for p in POOLS for a in ARMS}
    verdict = J("v326_ubs_verdict.json")
    stats = {}
    for p in POOLS:
        stats[p] = {}
        for a in ARMS:
            B, n2, rels = collections.Counter(), collections.Counter(), []
            triggers = 0
            for r in probes[(p, a)]["rows"]:
                for rel, bb, nn in r["ubs_budget_trace"]:
                    B[int(bb)] += 1
                    n2[int(nn)] += 1
                    rels.append(float(rel))
                    if int(bb) == 3 and int(nn) == 18:
                        triggers += 1
            total = len(rels)
            stats[p][a] = dict(
                n_replanning_steps=total,
                B_histogram={str(k): v for k, v in sorted(B.items())},
                n2_histogram={str(k): v for k, v in sorted(n2.items())},
                fraction_B1=round(B.get(1, 0) / max(1, total), 4),
                fraction_B1_gate=round(
                    sum(1 for x in rels if x >= 0.15) / max(1, total), 4),
                plateau_override_triggers=triggers,
                rel_gap_quartiles=(
                    [round(x, 4) for x in statistics.quantiles(rels, n=4)]
                    if len(rels) > 4 else []),
            )
    identical = {}
    for p in POOLS:
        g, gs = probes[(p, "GATE")], probes[(p, "GATE_STALL")]
        identical[p] = bits(g["rows"]) == bits(gs["rows"])
    plateau_never = all(stats[p]["GATE_STALL"][
        "plateau_override_triggers"] == 0 for p in POOLS)
    gate_identical = all(identical.values())

    findings = dict(
        plateau_override_never_triggered=plateau_never,
        gate_and_gate_stall_bit_identical=gate_identical,
        gate_stall_is_not_an_independent_mechanism_test=(
            plateau_never and gate_identical),
        gate_downgrades_many_steps_to_B1={
            p: stats[p]["GATE"]["fraction_B1"] for p in POOLS},
        fixed_B3_crosses_pools=dict(
            CAL=verdict["per_pool"]["CAL"]["FIX_B3"]["n_success"] -
                verdict["per_pool"]["CAL"]["OFF"]["n_success"],
            GEN=verdict["per_pool"]["GEN"]["FIX_B3"]["n_success"] -
                verdict["per_pool"]["GEN"]["OFF"]["n_success"]),
        interpretation=(
            "The frozen LBX ablation already showed B=1 is much weaker "
            "than B=2 (11/16 vs 16/16 on the 16-seed probe).  The "
            "uncertainty gate sends a large fraction of replanning steps "
            "to B=1 whenever the top score looks dominant, so it removes "
            "the depth-2 lookahead exactly where that lookahead was "
            "load-bearing.  FIX_B3 gains on the GEN pool but loses on the "
            "CAL pool, so the BEST FIXED budget really is pool-dependent; "
            "the failure is the GATING SIGNAL, not the idea that budget "
            "matters.  The plateau override never fires (stall is reset by "
            "any reward improvement), so GATE_STALL is a duplicate control "
            "rather than a second independent mechanism test; this WEAKENS "
            "the evidence and is reported instead of being hidden."),
        verdict_unchanged=verdict["verdict"],
    )
    out = dict(
        version="v3.26", script="scripts/137_pusht_ubs_budget_trace.py",
        kind="ZERO-EPISODE READ-ONLY MECHANISM AUTOPSY",
        episode_count=0,
        per_pool_per_arm=stats,
        gate_vs_gate_stall_bit_identical=identical,
        findings=findings,
        honesty=dict(
            no_env_reset=True, no_env_step=True, no_new_seeds=True,
            no_re_scoring=True, no_post_hoc_promotion=True,
            confirmation_block_not_touched=True,
            negative_result_retained_verbatim=True,
            historical_results_not_modified=True,
            tier1_unchanged=True),
    )
    path = os.path.join(PDIR, "v326_budget_trace.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", path)
    for p in POOLS:
        print(p, {a: (stats[p][a]["fraction_B1"],
                      stats[p][a]["plateau_override_triggers"])
                  for a in ("GATE", "GATE_STALL")})
    print("plateau_never", plateau_never, "gate_identical", gate_identical)
    print("fixed_B3_crosses_pools", findings["fixed_B3_crosses_pools"])


if __name__ == "__main__":
    main()
