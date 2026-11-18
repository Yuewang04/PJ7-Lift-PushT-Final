#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.27 CBE: freeze the pre-registration BEFORE any coverage episode runs.

Motivation is taken ONLY from two already-frozen, zero-episode attributions:
  * 06_pusht/v326_cross_pool_diag.json (script 131):
      the 4-seed cross-pool success gap equals the 4-episode gap in
      "ever reached the 0.90 band"; band-to-success conversion is nearly
      unchanged.  Dominant failure = E_pose_orientation_plateau.
      => bottleneck is PRE-BAND PLANNER COVERAGE.
  * 06_pusht/v326_budget_trace.json (script 137):
      n2_histogram is {12: ...} on EVERY arm and
      plateau_override_triggers = 0.  UBS only moved the FIRST-layer
      branch count B (and degraded it to the known-weak B=1).
      => the SECOND-LAYER primitive coverage n2 was NEVER actually varied.

Direct measurement on a standard reset gives 32 rotation + 16 contact
primitives = 48 total, while the frozen LBX uses n2 = 12 (25% coverage).
This is therefore an untested degree of freedom that is orthogonal to the
falsified UBS direction and points exactly at the attributed bottleneck.

This script executes ZERO environment steps.  It only writes a spec.
"""
import os
import json
import glob
import time
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(65536), b""):
            h.update(blk)
    return h.hexdigest()


def jload(name):
    with open(os.path.join(PDIR, name), "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    runner = os.path.join(SDIR, "110_pusht_lbx.py")
    diag = jload("v326_cross_pool_diag.json")
    trace = jload("v326_budget_trace.json")
    cal = jload("v321_dev_formal.json")
    gen = jload("v324_probe_formal.json")

    # Hard guard: this spec MUST be written before any v3.27 episode result.
    prior = sorted(glob.glob(os.path.join(PDIR, "v327_probe_*.json")))
    assert not prior, ("v3.27 probe results already exist -- refusing to "
                       "write a post-hoc spec: %r" % prior)

    # Read frozen OFF expectations ONLY from the already-frozen zero-episode
    # cross-pool attribution (script 131), never by re-scoring or re-running.
    off_expected = {
        "CAL": int(diag["calibration_pool"]["n_success"]),
        "GEN": int(diag["fresh_pool"]["n_success"]),
    }
    assert off_expected == {"CAL": 32, "GEN": 28}, off_expected

    n2_hist = {}
    for pool, arms in trace.get("per_pool_per_arm", {}).items():
        for arm, rec in arms.items():
            n2_hist["%s/%s" % (pool, arm)] = rec.get("n2_histogram", {})
            assert rec.get("plateau_override_triggers", 0) == 0, \
                "unexpected plateau override in frozen trace"

    spec = {
        "version": "v3.27",
        "name": "CBE / Coverage-Budget Expansion",
        "script": "scripts/138_write_v327_spec.py",
        "kind": "PRE-REGISTRATION, frozen before any v3.27 episode",
        "created_at": datetime.datetime.now().isoformat(),
        "prior_v327_probe_results": 0,
        "hypothesis": (
            "The frozen LBX searches only 12 of 48 second-layer primitives "
            "(25% coverage).  Since script 131 attributes the cross-pool "
            "gap to PRE-BAND PLANNER COVERAGE and script 137 shows n2 was "
            "never actually varied (plateau_override_triggers=0), widening "
            "n2 with everything else bit-identical should increase the "
            "number of episodes that ever reach the 0.90 band, and hence "
            "increase success on BOTH DEV pools."),
        "falsification": (
            "If no widened arm satisfies ALL four pre-frozen acceptance "
            "clauses, the coverage hypothesis is FALSIFIED and v3.27 is "
            "recorded as a credible negative (TIER-3)."),
        "runner": {
            "path": "scripts/110_pusht_lbx.py",
            "sha256": sha256(runner),
            "policy": "FROZEN runner used UNCHANGED; only --lb-n2 varies",
            "note": ("The runner's output JSON carries version=v3.21 because "
                     "that string is inside the frozen file.  It is NOT a "
                     "relabeling of any historical result."),
        },
        "single_variable": {
            "varied": "lb_n2 (number of second-layer primitives scored)",
            "arms": {"OFF": 12, "N2_24": 24, "N2_36": 36, "N2_ALL": 48},
            "held_constant": [
                "lb_B=2", "lb_gamma=0.70", "scoring vector W / expert hedge",
                "action primitive families", "park / abort / cliff / polish",
                "success rule reward>=0.90 for 5 consecutive steps",
                "MAX_STEPS=300", "horizon=32", "exec=16",
                "pixels_agent_pos 96x96 + agent_pos deployable observation",
            ],
        },
        "pools": {
            "CAL": {"seeds": [18000, 18039],
                    "source": "v321_dev_formal.json / LBX_FULL",
                    "frozen_off_success": off_expected["CAL"]},
            "GEN": {"seeds": [22000, 22039],
                    "source": "v324_probe_formal.json / LBX_FROZEN_GEN",
                    "frozen_off_success": off_expected["GEN"]},
        },
        "statistics_declared": [
            "per-arm success count and Wilson 95% CI per pool",
            "paired per-seed gained / lost / net vs OFF",
            "McNemar exact two-sided (per pool, and pooled DESCRIPTIVE only)",
            "paired bootstrap 10000 (pooled DESCRIPTIVE only)",
        ],
        "acceptance_rule": {
            "candidate_arms": ["N2_24", "N2_36", "N2_ALL"],
            "clauses": [
                "C1 pooled success >= OFF pooled + 4 seeds (OFF pooled = %d/80)"
                % (off_expected["CAL"] + off_expected["GEN"]),
                "C2 BOTH pools individually not worse than OFF "
                "(CAL >= %d/40, GEN >= %d/40)"
                % (off_expected["CAL"], off_expected["GEN"]),
                "C3 paired gained - lost >= +4 over the two pools",
                "C4 pooled McNemar exact p < 0.05 AND paired bootstrap "
                "95% CI lower bound > 0",
            ],
            "decision": ("ALL FOUR required for a DEV-only PROMISING label; "
                         "otherwise TIER-3 NEGATIVE.  A promising label NEVER "
                         "becomes confirmatory evidence."),
            "multiplicity": ("3 candidate arms are declared in advance; "
                             "no arm is selected after looking at outcomes."),
        },
        "hard_boundaries": {
            "seventh_confirmation_block_touched": False,
            "no_new_confirmation_block": True,
            "tier1_unchanged": True,
            "seventh_frozen_success": 17,
            "seventh_ocvc_success": 7,
            "dev_pools_reused": True,
            "success_rule_changed": False,
            "historical_files_modified": False,
            "outcome_peeking": False,
            "teacher_never_deployable": True,
            "no_promotion_to_confirmation": True,
        },
        "evidence_basis": {
            "v326_cross_pool_diag.json": {
                "sha256": sha256(os.path.join(
                    PDIR, "v326_cross_pool_diag.json")),
                "finding": diag["findings"]["interpretation"],
            },
            "v326_budget_trace.json": {
                "sha256": sha256(os.path.join(PDIR, "v326_budget_trace.json")),
                "n2_histogram_by_arm": n2_hist,
                "plateau_override_triggers_all_zero": True,
            },
        },
        "honesty": {
            "zero_episodes_executed_by_this_script": True,
            "spec_written_before_any_probe": True,
            "dev_only_not_confirmatory": True,
            "no_re_scoring_of_holdout_1_to_7": True,
        },
    }

    path = os.path.join(PDIR, "v327_probe_spec.json")
    assert not os.path.exists(path), "spec already exists; never overwrite"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("SPEC FROZEN ->", path)
    print("  created_at          =", spec["created_at"])
    print("  prior probe results =", spec["prior_v327_probe_results"])
    print("  runner sha256       =", spec["runner"]["sha256"])
    print("  arms                =", spec["single_variable"]["arms"])


if __name__ == "__main__":
    main()
