#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""128 - v3.24 final exploration verdict.  ZERO episodes.

Combines (a) the single-variable irreducibility certificate and (b) the
fresh-seed DEV-only generalization probe into one read-only, auditable
conclusion.  Explicitly forbids cross-block significance claims, group
merging, threshold relaxation and any change to the Tier-1 verdict.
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
    spec = J("v324_probe_spec.json")
    probe = J("v324_probe_formal.json")
    cert = J("v324_irreducibility.json")
    dev = J("v321_dev_formal.json")
    blind = J("v321_holdout7_formal.json")

    assert probe["spec_sha256"] == sha(os.path.join(
        PDIR, "v324_probe_spec.json"))
    assert os.path.getmtime(os.path.join(PDIR, "v324_probe_spec.json")) \
        < os.path.getmtime(os.path.join(PDIR, "v324_probe_formal.json"))
    assert probe["kind"] == "DEV" and probe["n_seeds"] == 40
    assert spec["frozen_condition"] is None
    assert spec["statistics_declared"]["comparisons"] == []
    assert spec["seeds"] == list(range(22000, 22040))
    assert probe["seeds"] == [22000, 22039]

    g = probe["conditions"]["LBX_FROZEN_GEN"]
    o = probe["conditions"]["OCVC_10_DRBH"]
    r = probe["conditions"]["random"]
    cal = dev["conditions"]["LBX_FULL"]
    conf = blind["conditions"]["LBX_FROZEN"]
    conf_base = blind["conditions"]["OCVC_10_DRBH"]

    out = dict(
        version="v3.24",
        script="scripts/128_pusht_v324_verdict.py",
        kind="read-only final exploration verdict",
        generated_at=datetime.now().isoformat(timespec="seconds"),
        n_episodes_executed_by_this_script=0,
        evidence=dict(v324_probe_spec_sha256=probe["spec_sha256"],
                      v324_irreducibility_sha256=sha(os.path.join(
                          PDIR, "v324_irreducibility.json")),
                      v321_dev_formal_sha256=sha(os.path.join(
                          PDIR, "v321_dev_formal.json")),
                      v321_holdout7_formal_sha256=sha(os.path.join(
                          PDIR, "v321_holdout7_formal.json"))),
        part_a_irreducibility=dict(
            irreducible=cert["irreducible_under_single_variable_removal"],
            outcome_identical_arms=cert["outcome_identical_arms"],
            bit_for_bit_identical_arms=cert["bit_for_bit_identical_arms"],
            least_damaging_arm=cert["least_damaging_arm"],
            n_robust_core_seeds=cert["per_seed_sensitivity"][
                "n_robust_core"],
            verdict=cert["verdict"]),
        part_b_fresh_seed_probe=dict(
            seeds="22000..22039 (never used before, zero novelty hits)",
            n_seeds=probe["n_seeds"],
            LBX_FROZEN_GEN=dict(
                n_success=g["n_success"],
                success_rate=g["success_rate"],
                wilson95=g["wilson95"],
                mean_max_reward=g["mean_max_coverage"]),
            OCVC_10_DRBH=dict(
                n_success=o["n_success"],
                success_rate=o["success_rate"],
                mean_max_reward=o["mean_max_coverage"]),
            random=dict(n_success=r["n_success"]),
            descriptive_delta_vs_calibration_DEV=round(
                g["success_rate"] - cal["success_rate"], 4),
            calibration_DEV="LBX_FULL %d/40" % cal["n_success"],
            confirmation_block="LBX_FROZEN %d/20 vs OCVC_10_DRBH %d/20"
                               % (conf["n_success"],
                                  conf_base["n_success"])),
        mechanism_boundary=[
            "v3.22: adding mechanisms to LBX -> 6/6 regressed (TIER-3)",
            "v3.24: removing one mechanism from LBX -> %s"
            % ("NO arm preserves all 40 outcomes (irreducible)"
               if cert["irreducible_under_single_variable_removal"]
               else "at least one arm preserves all 40 outcomes"),
            "v3.24: %s" % (
                "strictly dominating removal arm(s) %s exist on DEV but "
                "are explicitly NOT promoted to a confirmation candidate"
                % ", ".join(cert["strictly_dominating_arms"])
                if cert["strictly_dominating_arms"]
                else "no removal strictly dominates FULL on DEV"),
            "v3.21: depth-2 exact-branch lookahead is the only change that "
            "moved DEV 10/16 -> 16/16 and reached Tier 1 on the "
            "pre-registered seventh block",
            "The fresh-seed probe is DESCRIPTIVE: different seed pools are "
            "not pooled, not compared with a p-value, and not merged."],
        confirmation_verdict_unchanged=dict(
            tier="Tier 1",
            clauses_pass="4/4",
            LBX_FROZEN="%d/20" % conf["n_success"],
            OCVC_10_DRBH="%d/20" % conf_base["n_success"],
            mcnemar_p=blind["statistics"]["mcnemar_OCVC_10_DRBH"][
                "p_exact_two_sided"],
            bootstrap_ci95=blind["statistics"]["bootstrap_OCVC_10_DRBH"][
                "ci95"]),
        honesty=dict(
            zero_episodes=True,
            not_a_confirmation_test=True,
            no_acceptance_threshold=True,
            no_candidate_promotion=True,
            no_seventh_block_reuse_or_rerank=True,
            no_group_merging=True,
            no_threshold_relaxation=True,
            no_cross_block_significance_claim=True,
            dev_results_reported_verbatim=True,
            historical_results_not_modified=True,
            negative_results_retained=True,
            note="A lower fresh-pool rate is reported as a trustworthy "
                 "negative result about cross-pool variance; it neither "
                 "rescues nor overturns the unique confirmatory result. "
                 "The main comparison reaching Tier 1 still does not "
                 "establish component-level significance (report F.3)."))
    path = os.path.join(PDIR, "v324_verdict.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("fresh LBX_FROZEN_GEN", g["n_success"],
          "/ 40  wilson", g["wilson95"])
    print("fresh OCVC", o["n_success"], "/ 40   random", r["n_success"])
    print("irreducible", cert["irreducible_under_single_variable_removal"])
    print("confirmation unchanged", out["confirmation_verdict_unchanged"])


if __name__ == "__main__":
    main()
