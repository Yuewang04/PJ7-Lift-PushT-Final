#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""126 - v3.24 SINGLE-VARIABLE IRREDUCIBILITY CERTIFICATE.  ZERO episodes.

Read-only over the frozen v3.23 PRUNE result.  Asks a question that neither
v3.22 (adding mechanisms) nor v3.23 (running removals) answered explicitly:

    Can ANY single component of the frozen v3.21 LBX policy be deleted
    WITHOUT changing a single one of the 40 DEV per-seed outcomes?

The certificate is bit-for-bit over (success, max_reward, steps) and also
reports per-seed mechanism sensitivity, lost/gained witnesses, and whether
any removed-component arm strictly dominates the full policy.  A negative
answer means the frozen policy is IRREDUCIBLE under single-variable deletion:
v3.22 proved "adding" fails, v3.24 proves "subtracting" fails too.

Honesty: no episode is executed, no seed is consumed, no candidate is
promoted, no acceptance threshold exists, and the seventh confirmation
block is neither re-run nor re-ranked.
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


def main():
    spec = J("v323_dev_spec.json")
    dev = J("v323_dev_formal.json")
    assert dev["spec_sha256"] == sha(os.path.join(
        PDIR, "v323_dev_spec.json")), "PRUNE result not bound to its spec"
    assert dev["n_seeds"] == 40 and dev["kind"] == "DEV"
    arms = dev["conditions_order"]
    assert arms[0] == "PRUNE_FULL" and len(arms) == 7

    cfg = {x["name"]: x.get("config", {})
           for x in spec["conditions_spec"]}
    rows = {a: {int(r["seed"]): r
                for r in dev["conditions"][a]["rows"]} for a in arms}
    seeds = sorted(rows["PRUNE_FULL"])
    assert all(sorted(rows[a]) == seeds for a in arms), "seed mismatch"

    def triple(r):
        return (bool(r["success"]),
                round(float(r["max_coverage"]), 6),
                int(r["steps"]))

    base = {s: triple(rows["PRUNE_FULL"][s]) for s in seeds}
    n_base = dev["conditions"]["PRUNE_FULL"]["n_success"]

    out_arms, break_count, gained_union, lost_union = [], {}, set(), set()
    for a in arms[1:]:
        lost, gained, changed, steps_changed = [], [], [], []
        for s in seeds:
            b, o = rows["PRUNE_FULL"][s], rows[a][s]
            bs, os_ = bool(b["success"]), bool(o["success"])
            if bs and not os_:
                lost.append(s)
            if not bs and os_:
                gained.append(s)
            if abs(float(b["max_coverage"])
                   - float(o["max_coverage"])) > 1e-9:
                changed.append(s)
            if int(b["steps"]) != int(o["steps"]):
                steps_changed.append(s)
        vec = [triple(rows[a][s]) for s in seeds]
        bvec = [base[s] for s in seeds]
        gained_union.update(gained)
        lost_union.update(lost)
        for s in lost:
            break_count[s] = break_count.get(s, 0) + 1
        c = dev["conditions"][a]
        out_arms.append(dict(
            arm=a, removed_component=cfg[a],
            n_success=c["n_success"],
            success_rate=c["success_rate"],
            mean_max_reward=c["mean_max_coverage"],
            delta_success=c["n_success"] - n_base,
            n_lost=len(lost), n_gained=len(gained),
            lost_seeds=lost, gained_seeds=gained,
            success_vector_identical=(not lost and not gained),
            n_reward_changed=len(changed),
            n_steps_changed=len(steps_changed),
            bit_for_bit_identical=(vec == bvec),
            strictly_dominates_full=(len(gained) > 0 and len(lost) == 0)))

    identical = [x["arm"] for x in out_arms
                 if x["success_vector_identical"]]
    bit_identical = [x["arm"] for x in out_arms
                     if x["bit_for_bit_identical"]]
    dominators = [x["arm"] for x in out_arms
                  if x["strictly_dominates_full"]]
    base_success_seeds = [s for s in seeds if base[s][0]]
    robust_core = [s for s in base_success_seeds
                   if break_count.get(s, 0) == 0]
    fragile = {s: break_count.get(s, 0) for s in base_success_seeds
               if break_count.get(s, 0) > 0}
    union_solved = sorted({s for a in arms for s in seeds
                           if bool(rows[a][s]["success"])})

    out = dict(
        version="v3.24",
        script="scripts/126_pusht_irreducibility.py",
        kind="read-only mechanism certificate",
        generated_at=datetime.now().isoformat(timespec="seconds"),
        n_episodes_executed_by_this_script=0,
        n_seeds_read=len(seeds),
        spec_sha256=dev["spec_sha256"],
        result_sha256=sha(os.path.join(PDIR, "v323_dev_formal.json")),
        baseline=dict(arm="PRUNE_FULL", n_success=n_base,
                      mean_max_reward=dev["conditions"][
                          "PRUNE_FULL"]["mean_max_coverage"]),
        arms=out_arms,
        outcome_identical_arms=identical,
        bit_for_bit_identical_arms=bit_identical,
        strictly_dominating_arms=dominators,
        irreducible_under_single_variable_removal=(len(identical) == 0),
        least_damaging_arm=min(out_arms,
                               key=lambda x: (-x["delta_success"],
                                              x["n_lost"]))["arm"],
        per_seed_sensitivity=dict(
            n_base_success_seeds=len(base_success_seeds),
            robust_core_seeds=robust_core,
            n_robust_core=len(robust_core),
            fragile_seed_to_n_breakages=fragile),
        union_of_all_arms=dict(n_solved=len(union_solved),
                               seeds=union_solved,
                               n_full_failed_but_some_arm_solved=len(
                                   sorted(gained_union))),
        lost_seed_union=sorted(lost_union),
        verdict=("NO LOSSLESS SINGLE-VARIABLE DELETION: every removal "
                 "changes at least one of the 40 DEV outcomes; %s"
                 % ("%s strictly dominates FULL on DEV (+%d seed) but is "
                    "a DEV-only observation and is NOT promoted"
                    % (", ".join(dominators),
                       max(x["delta_success"] for x in out_arms))
                    if dominators else
                    "no removal strictly dominates the full policy")
                 if not identical else
                 "REDUCIBLE: %s preserve all 40 outcomes" % identical),
        honesty=dict(
            zero_episodes=True,
            not_a_confirmation_test=True,
            no_acceptance_threshold=True,
            no_candidate_promotion=True,
            no_seventh_block_reuse_or_rerank=True,
            confirmation_result_unchanged=("LBX_FROZEN 17/20 vs "
                                           "OCVC_10_DRBH 7/20, 4/4 "
                                           "clauses, Tier 1"),
            historical_results_not_modified=True,
            negative_results_retained=True,
            note="Together with v3.22 (6/6 additions regressed) this "
                 "closes both the additive and subtractive single-variable "
                 "directions. It does NOT prove global optimality and is "
                 "purely DEV evidence."))
    path = os.path.join(PDIR, "v324_irreducibility.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("baseline", n_base, "/ 40")
    for x in out_arms:
        print("  %-18s %2d/40  delta %+d  lost %d  gained %d  "
              "identical=%s" % (x["arm"], x["n_success"],
                                x["delta_success"], x["n_lost"],
                                x["n_gained"],
                                x["success_vector_identical"]))
    print("irreducible", out["irreducible_under_single_variable_removal"])
    print("verdict", out["verdict"])


if __name__ == "__main__":
    main()
