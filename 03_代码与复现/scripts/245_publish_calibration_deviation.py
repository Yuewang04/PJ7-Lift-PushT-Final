#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""245 - publish the CALIBRATION-PHASE implementation correction.  0 episodes.

The first derived runner had a DEAD stagnation trigger, making RPR a placebo.
This is disclosed in full, before any DEV or blind episode exists.  The
pre-registration, the arms, the gate, the seed blocks, the statistics and the
decision rule are NOT edited.  Only the trigger implementation is corrected.
"""
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v337_rpr_preregistration.json")
OUT = os.path.join(PDIR, "v337_calibration_deviation.json")
RUN = os.path.join(ROOT, "scripts", "242_pusht_rpr.py")

OLD_SHA = "297b25a45c64421bf137552fb15f750e9bfad4c978111aee45c3b7f8e998b94d"
NEW_SHA = "1786195bfc710e725b6a9a8aaae1814549aaa21dc69c369b232f81e510a4a6d1"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    spec_sha = sha(SPEC)
    dev = sorted(glob.glob(os.path.join(PDIR, "v337_D*.json")))
    blind = sorted(glob.glob(os.path.join(PDIR, "v337_B*.json")))
    print("v337 DEV results at correction time:", len(dev))
    print("v337 BLIND results at correction time:", len(blind))
    assert not dev and not blind, "correction must precede ALL DEV/blind episodes"
    run_sha = sha(RUN)
    print("runner sha", run_sha)
    assert run_sha == NEW_SHA, "runner on disk is not the corrected derivation"

    d = dict(
        kind="v3.37 CALIBRATION-PHASE IMPLEMENTATION CORRECTION (disclosed)",
        script="scripts/245_publish_calibration_deviation.py",
        episodes_run_by_this_script=0,
        when="during the calibration phase, BEFORE any DEV or blind episode",
        n_v337_dev_results_at_correction=0,
        n_v337_blind_results_at_correction=0,
        finding=dict(
            symptom=("243 reported 0 physical resets for ALL three dose "
                     "arms across the 8 permanently-excluded CAL seeds; "
                     "the mechanism was a PLACEBO."),
            root_cause=("The first trigger used the frozen 110 `stall` "
                        "counter (incremented only when (t - t_best) >= 55 "
                        "AND not queue). `t_best` is refreshed by every "
                        ">0.01 incremental coverage gain, so on a 300-step "
                        "stuck episode (excluded CAL seed 62006, "
                        "max_coverage 0.7105, 19 replans) n_escapes stayed "
                        "0 and stall never reached 2."),
            evidence="06_pusht/v337_cal_{low,mid,high}.json, n_rpr == 0"),
        correction=dict(
            what=("Replace the dead stall trigger with a sliding-peak "
                  "plateau detector over the OBSERVED scalar reward curve: "
                  "fire when max_coverage has not improved by more than "
                  "RPR_EPS=0.02 for RPR_WINDOW=55 steps, max_coverage is "
                  "still below the 0.85 gate, the budget and cooldown allow "
                  "it. No privileged state, no new observation channel."),
            old_runner_sha256=OLD_SHA,
            new_runner_sha256=NEW_SHA,
            why_this_is_not_tuning=("The correction was motivated ONLY by "
                                    "activation COUNTS (n_rpr == 0), i.e. a "
                                    "placebo check. No success outcome on "
                                    "any future DEV/BLIND seed existed. "
                                    "CAL seeds are permanently excluded and "
                                    "were never used to choose an arm.")),
        unchanged=[
            "06_pusht/v337_rpr_preregistration.json (NOT edited; sha %s)"
            % spec_sha,
            "arms low/mid/high (phi 60/90/120 deg, budget 1/2/3)",
            "high-level gate max_coverage < 0.85",
            "CAL/D1/D2/B1/B2 seed blocks and seed-novelty result",
            "C1-C5 clauses, statistics, acceptance and verdict rule",
            "highest possible verdict TIER-2 PROSPECTIVE SUPPORT (5/5)",
            "frozen scripts/110_pusht_lbx.py and all historical results",
            "off-mode control path (re-certified bit-identical by 243)",
        ],
        protocol_note=("This is an implementation bug found by the "
                       "pre-registered placebo check, not a post-hoc "
                       "result-driven change. It weakens NO claim and is "
                       "published verbatim so the correction is auditable."),
        honesty=dict(
            no_dev_or_blind_episode_existed=True,
            preregistration_not_edited=True,
            no_number_or_tier_changed=True,
            negative_placebo_check_published=True),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("wrote", OUT)
    print("prereg sha unchanged:", spec_sha)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
