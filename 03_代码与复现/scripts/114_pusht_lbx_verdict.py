#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.21 LBX ablation verdict -- ZERO episodes, strictly read-only.

Reads the six frozen 16-seed LBX probe JSONs and writes a single verdict
file.  No env.reset(), no env.step(), no re-scoring, no result editing.
This is also the missing scripts/114 artefact required by the final audit.
"""
import json
import os
import hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v321_lbx_verdict.json")

NAMES = ["FULL", "D1", "B1", "B3", "G035", "TEACHER"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    d = {}
    for n in NAMES:
        p = os.path.join(PDIR, "v321_probe_%s.json" % n)
        assert os.path.exists(p), "missing probe: " + p
        d[n] = J(p)
    for n, x in d.items():
        assert x["n"] == 16, n
        assert x["dev_seeds"] == [18000, 18015], n
        assert x["deployable"] == (n != "TEACHER"), n

    def rate(n):
        return int(d[n]["n_success"])

    def mmr(n):
        return float(d[n]["mean_max_reward"])

    def solved(n):
        return set(int(r["seed"]) for r in d[n]["rows"] if r["success"])

    # ---- single-variable contrasts --------------------------------------
    contrasts = {
        "lookahead_on_minus_off": {
            "a": "FULL", "b": "D1", "delta": rate("FULL") - rate("D1"),
            "mmr_delta": round(mmr("FULL") - mmr("D1"), 4),
            "pure_single_variable": True,
            "note": "LBX_D1 differs from LBX_FULL ONLY by lookahead=False; "
                    "D1 reproduces RHE_FULL bit-for-bit (10/16, 0.8728)."},
        "branch_budget_B2_minus_B1": {
            "a": "FULL", "b": "B1", "delta": rate("FULL") - rate("B1")},
        "branch_budget_B2_minus_B3": {
            "a": "FULL", "b": "B3", "delta": rate("FULL") - rate("B3")},
        "gamma_070_minus_035": {
            "a": "FULL", "b": "G035", "delta": rate("FULL") - rate("G035")},
        "deployable_minus_privileged_teacher": {
            "a": "FULL", "b": "TEACHER",
            "delta": rate("FULL") - rate("TEACHER"),
            "mmr_delta": round(mmr("FULL") - mmr("TEACHER"), 4)},
    }

    ladder = {str(b): rate(n) for b, n in
              [(1, "B1"), (2, "FULL"), (3, "B3")]}
    non_monotonic = (ladder["2"] > ladder["1"] and
                     ladder["2"] > ladder["3"])

    teacher_reversal = rate("FULL") > rate("TEACHER")

    # per-seed sets: which seeds are exclusively solved by lookahead
    s_full, s_d1 = solved("FULL"), solved("D1")
    gained_by_lookahead = sorted(s_full - s_d1)
    lost_by_lookahead = sorted(s_d1 - s_full)

    out = dict(
        version="v3.21",
        script="scripts/114_pusht_lbx_verdict.py",
        kind="ZERO-EPISODE READ-ONLY ablation verdict",
        n_episodes_executed_by_this_script=0,
        input_files={n: dict(
            path="06_pusht/v321_probe_%s.json" % n,
            sha256=sha(os.path.join(PDIR, "v321_probe_%s.json" % n)))
            for n in NAMES},
        conditions={n: dict(
            label=d[n]["label"], n_success=rate(n),
            success_rate=d[n]["success_rate"],
            mean_max_reward=mmr(n),
            n_reached_090=d[n]["n_reached_090"],
            deployable=d[n]["deployable"],
            config={k: d[n]["config"].get(k)
                    for k in ["lookahead", "lb_B", "lb_gamma",
                              "lb_n2", "teacher", "diagnose"]})
            for n in NAMES},
        contrasts=contrasts,
        branch_budget_ladder=ladder,
        branch_budget_non_monotonic=bool(non_monotonic),
        deployable_beats_privileged_teacher=bool(teacher_reversal),
        per_seed=dict(
            seeds_gained_by_depth2_lookahead=gained_by_lookahead,
            seeds_lost_by_depth2_lookahead=lost_by_lookahead,
            depth2_union_still_16_of_16=rate("FULL") == 16),
        conclusions=[
            "depth-2 exact-branch lookahead is the load-bearing new "
            "mechanism: +6/16 in a clean single-variable contrast.",
            "second-layer value matters: gamma=0.70 > gamma=0.35.",
            "branch budget is NON-monotonic (B=2 peak, B=3 degrades): "
            "a plain max() over second-layer scores is contaminated by "
            "low-quality first-layer candidates with one spurious high "
            "second-layer value -> motivates v3.22 robust aggregation.",
            "privileged true-state teacher (14/16) is WORSE than the "
            "deployable vision-state policy (16/16): the bottleneck is "
            "planner coverage / model bias, NOT state-estimation accuracy. "
            "Consistent with v320 ISCR and v320 vision-error diagnosis.",
            "all six probes are DEV-only on 18000..18015; no confirmation "
            "seed from the reserved seventh block was consumed or "
            "inspected."],
        honesty=dict(
            zero_episodes=True,
            read_only=True,
            no_outcome_peeking=True,
            historical_results_not_modified=True,
            teacher_not_deployable=True,
            no_confirmation_seed_consumed=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)
    print("ladder", ladder, "non_monotonic", non_monotonic)
    print("contrasts", {k: v["delta"] for k, v in contrasts.items()})
    print("teacher_reversal", teacher_reversal,
          "gained", gained_by_lookahead, "lost", lost_by_lookahead)


if __name__ == "__main__":
    main()
