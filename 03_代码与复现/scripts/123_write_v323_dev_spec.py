#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Freeze the v3.23 PRUNE DEV-only spec BEFORE any PRUNE episode runs.

v3.22 showed that ADDING degrees of freedom to the LBX second layer
regresses 6/6 arms.  v3.23 therefore tests the opposite hypothesis:
single-variable REMOVAL of inherited components.  All conditions go
through the SAME frozen evaluator (111) on the SAME exploratory DEV pool.
This is explicitly NOT a confirmation round and does NOT touch, re-rank
or re-use the seventh confirmation block.
"""
import os
import json
import hashlib
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v323_dev_spec.json")
BASE = os.path.join(PDIR, "v321_dev_spec.json")

# (name, config) -- every arm is source "110" (frozen v3.21 LBX), and
# every arm differs from PRUNE_FULL in EXACTLY ONE boolean.
ARMS = [
    ("PRUNE_FULL", {}),
    ("PRUNE_NOPOLISH", {"polish": False}),
    ("PRUNE_NOHEDGE", {"hedge": False}),
    ("PRUNE_NODDS", {"dds": False}),
    ("PRUNE_NODIV", {"div": False}),
    ("PRUNE_NOMP", {"mp": False}),
    ("PRUNE_NOCLIFF", {"cliff": False}),
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    assert not os.path.exists(OUT), \
        "v3.23 DEV spec already frozen; NEVER overwrite"
    base = json.load(open(BASE, encoding="utf-8"))
    assert base["kind"] == "DEV"
    assert base["seeds"] == [18000, 18039] or \
        base.get("seeds") == list(range(18000, 18040))
    verdict = json.load(open(os.path.join(
        PDIR, "v322_mcl_verdict.json"), encoding="utf-8"))
    assert verdict["all_new_arms_regressed"] is True
    modes = json.load(open(os.path.join(
        PDIR, "v323_failure_modes.json"), encoding="utf-8"))
    assert modes["n_episodes_executed_by_this_script"] == 0

    spec = dict(
        protocol=("v3.23 PRUNE: DEV-only single-variable REMOVAL "
                  "ablations of frozen v3.21 LBX"),
        kind="DEV",
        seeds=list(range(18000, 18040)),
        prior_calibration=base["prior_calibration"],
        conditions_spec=[dict(name=n, source="110", config=dict(c))
                         for n, c in ARMS],
        conditions_order=[n for n, _ in ARMS],
        frozen_condition=None,
        statistics_declared=dict(
            declared=["Wilson 95% CI", "McNemar exact",
                      "paired bootstrap 10000"],
            comparisons=[],
            note=("DEV is EXPLORATORY ONLY. No confirmatory claim is "
                  "made from this round. The seventh confirmation block "
                  "is bound to v321 LBX_FROZEN by an immutable "
                  "pre-registration and is NOT re-ranked, re-used or "
                  "replaced by any PRUNE arm.")),
        freeze_rule=dict(
            declared_before_any_PRUNE_episode=True,
            rule="none: exploratory only, no candidate is frozen here",
            reason=("A post-hoc best PRUNE arm must NOT be promoted to a "
                    "confirmation candidate without a NEW independent "
                    "seed block and a NEW pre-registration.")),
        prior_evidence=dict(
            v322_mcl_verdict_sha256=sha(os.path.join(
                PDIR, "v322_mcl_verdict.json")),
            v323_failure_modes_sha256=sha(os.path.join(
                PDIR, "v323_failure_modes.json")),
            v321_dev_formal_sha256=sha(os.path.join(
                PDIR, "v321_dev_formal.json")),
            v321_dev_success=32,
            failure_categories=modes["category_counts"],
            band_addressable_seeds=modes["band_only_addressable_seeds"]),
        honesty=dict(
            dev_and_blind_share_evaluator="scripts/111_pusht_eval_spec7.py",
            dev_pool_reuse=("18000..18039 is the SAME exploratory DEV pool "
                           "used by v3.14-v3.21; DEV reuse is permitted "
                           "and does NOT touch any confirmation seed"),
            evaluator_not_modified=True,
            frozen_v321_LBX_not_modified=True,
            no_confirmation_seed_consumed=True,
            no_seventh_block_reuse_or_rerank=True,
            no_post_hoc_promotion=True,
            historical_results_not_modified=True,
            negative_results_retained=True,
            written_before_any_PRUNE_episode=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("wrote", OUT)
    print("sha256", sha(OUT))
    print("mtime", datetime.fromtimestamp(
        os.path.getmtime(OUT)).isoformat())
    print("conditions", spec["conditions_order"])


if __name__ == "__main__":
    main()
