#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Freeze the v3.26 UBS DEV-only screening spec BEFORE any episode runs.

Hard guarantees enforced here:
  * no v326 probe result file may already exist (pre-registration order)
  * the seventh confirmation block (19000..19019) is NEVER in these seeds
  * neither pool is a new confirmation set -- both are ALREADY USED DEV
    pools, explicitly disclosed as such
  * all thresholds and the decision rule are written down before execution
"""
import os
import json
import glob
import time
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")

CAL = list(range(18000, 18040))   # v3.21 calibration DEV pool (already used)
GEN = list(range(22000, 22040))   # v3.24 fresh DEV pool (already used)
HOLDOUT7 = list(range(19000, 19020))

ARMS = [
    dict(name="OFF", ubs_mode="off",
         purpose="bit-identical frozen LBX control, B=2 n2=12"),
    dict(name="GATE", ubs_mode="gate",
         purpose="rel_gap >= GAP_HI -> B_eff=1, else B_eff=2"),
    dict(name="GATE_STALL", ubs_mode="gate_stall",
         purpose="GATE plus plateau override -> B_eff=3, n2_eff=N2_HI"),
    dict(name="FIX_B3", ubs_mode="fixed_b3",
         purpose="constant B_eff=3 control: isolate adaptive gating"),
]

# ALL frozen before any episode; no label fitting, no tuning loop.
THRESHOLDS = dict(
    ubs_gap_hi=0.15,
    ubs_n2_hi=18,
    ubs_stall_th=55,
    lb_B=2, lb_gamma=0.70, lb_n2=12,
    rel_gap_definition="(s_top1 - s_top4) / (abs(s_top1) + 0.10)",
)

DECISION_RULE = dict(
    kind="DEV-only mechanism screening, NOT a confirmation experiment",
    promising_iff=[
        "arm.n_success(CAL) >= OFF.n_success(CAL)",
        "arm.n_success(GEN) >= OFF.n_success(GEN)",
        "arm.n_success(CAL) + arm.n_success(GEN) > "
        "OFF.n_success(CAL) + OFF.n_success(GEN)",
        "(gained_seeds - lost_seeds) >= 0 on the pooled 80 DEV seeds",
    ],
    evaluated_arms=["GATE", "GATE_STALL"],
    controls=["OFF", "FIX_B3"],
    otherwise="TIER-3 NEGATIVE, reported verbatim with all numbers",
    multiple_comparisons=(
        "Two candidate arms and two pools are declared in advance.  "
        "No post-hoc best-of selection, no threshold re-tuning, no "
        "seed subsetting, no p-value chasing.  Wilson 95% CI, McNemar "
        "exact and paired bootstrap are descriptive here, not a "
        "confirmatory test."),
    if_promising=(
        "Record as DEV-only promising evidence ONLY.  It does NOT become "
        "the frozen policy and does NOT change the Tier 1 verdict; a "
        "separate, NEW pre-registered independent confirmation block "
        "would be required and is NOT authorised by this spec."),
)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    prior = sorted(glob.glob(os.path.join(PDIR, "v326_probe_*.json")))
    assert not prior, "probe results already exist -- spec MUST come first: " + str(prior)
    assert not os.path.exists(os.path.join(PDIR, "v326_ubs_verdict.json")), \
        "verdict already exists -- spec MUST come first"
    assert not (set(CAL) | set(GEN)) & set(HOLDOUT7), \
        "seventh confirmation seeds leaked into DEV pools"
    assert len(CAL) == len(GEN) == 40
    diag = os.path.join(PDIR, "v326_cross_pool_diag.json")
    assert os.path.exists(diag), "zero-episode motivation evidence missing"
    blind = os.path.join(PDIR, "v321_holdout7_formal.json")
    assert os.path.exists(blind), "frozen blind result missing"

    d = json.load(open(diag, encoding="utf-8"))
    assert d["episode_count"] == 0
    b = json.load(open(blind, encoding="utf-8"))

    spec = dict(
        version="v3.26",
        script="scripts/133_write_v326_spec.py",
        kind="DEV-ONLY pre-registered screening spec (ZERO episodes so far)",
        written_at=datetime.datetime.now().isoformat(timespec="seconds"),
        mechanism="UBS uncertainty-gated planning-budget search",
        implementation="scripts/132_pusht_ubs.py derived from FROZEN "
                       "scripts/110_pusht_lbx.py (110 unmodified)",
        motivation_evidence=dict(
            file="06_pusht/v326_cross_pool_diag.json",
            sha256=sha(diag),
            episode_count=0,
            dominant_failure=d["findings"]["dominant_failure_mode"],
            difficulty_verdict=d["findings"]["difficulty_verdict"],
        ),
        pools=dict(
            CAL=dict(seeds=[CAL[0], CAL[-1]], n=len(CAL),
                     already_used_in="v3.14-v3.23 DEV",
                     role="calibration DEV"),
            GEN=dict(seeds=[GEN[0], GEN[-1]], n=len(GEN),
                     already_used_in="v3.24 DEV-only generalisation probe",
                     role="independent DEV stress pool"),
        ),
        arms=ARMS,
        frozen_thresholds=THRESHOLDS,
        decision_rule=DECISION_RULE,
        success_metric=dict(
            rule="reward >= 0.90 held for 5 consecutive steps within 300",
            reward_units=True,
            unchanged_from_frozen_evaluator=True),
        honesty=dict(
            no_new_confirmation_block=True,
            seventh_block_not_consumed_or_reopened=True,
            seventh_block_seeds_are=[HOLDOUT7[0], HOLDOUT7[-1]],
            seventh_block_result_is_frozen_and_unchanged=True,
            seventh_frozen_success=b["conditions"]["LBX_FROZEN"]["n_success"],
            seventh_ocvc_success=b["conditions"]["OCVC_10_DRBH"]["n_success"],
            pools_are_reused_DEV_not_novel_confirmation_sets=True,
            overfitting_risk_disclosed=(
                "CAL was used to develop LBX; requiring BOTH pools to be "
                "non-degrading is the only defence and is declared here, "
                "before seeing any UBS episode."),
            no_outcome_peeking=True,
            no_label_fitting=True,
            no_privileged_live_state=True,
            historical_results_not_modified=True,
            tier1_verdict_not_changed_by_this_spec=True,
        ),
    )
    path = os.path.join(PDIR, "v326_probe_spec.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("sha256", sha(path))
    print("mtime", datetime.datetime.fromtimestamp(
        os.path.getmtime(path)).isoformat(timespec="seconds"))
    print("arms", [a["name"] for a in ARMS])
    print("pools CAL %d..%d GEN %d..%d" %
          (CAL[0], CAL[-1], GEN[0], GEN[-1]))
    print("prior probe results", len(prior))


if __name__ == "__main__":
    main()
