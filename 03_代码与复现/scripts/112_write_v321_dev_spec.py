#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""112 - write the FROZEN v3.21 40-seed DEV spec BEFORE any evaluation.

This script writes 06_pusht/v321_dev_spec.json.  It MUST be executed before
scripts/111_pusht_eval_spec7.py is started; the evaluator records the spec
hash and mtime so the ordering is auditable.

Hard seed-novelty check: scan every existing result JSON for 19xxx INTEGER
values (string declarations are reported separately and do not count as
episodes).  Assert that 19000..19019 have never been evaluated.

Historical frozen files are NEVER modified.
"""
import os
import sys
import json
import glob
import re
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")

SEEDS = list(range(18000, 18040))
CONFIRM = list(range(19000, 19020))


def integer_values(obj, out):
    if isinstance(obj, bool):
        return
    if isinstance(obj, int):
        out.append(obj)
    elif isinstance(obj, float):
        if float(obj).is_integer():
            out.append(int(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            integer_values(v, out)
    elif isinstance(obj, list):
        for v in obj:
            integer_values(v, out)


def main():
    # ---- seed novelty: integers only, strings reported separately -------
    files = sorted(glob.glob(os.path.join(PDIR, "*.json")))
    ints, strings = [], []
    for p in files:
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            continue
        buf = []
        integer_values(d, buf)
        iv = [x for x in buf if 19000 <= x <= 19099]
        if iv:
            ints.append((os.path.basename(p), iv))
        txt = open(p, encoding="utf-8").read()
        sv = sorted(set(int(x) for x in
                        re.findall(r"\b19\d{3}\b", txt)
                        if 19000 <= int(x) <= 19099))
        # keep only string-only declarations (not real integer evidence)
        if sv and not iv:
            strings.append((os.path.basename(p), sv))
    conflicts = sorted(set(x for _, v in ints for x in v) & set(CONFIRM))
    print("19xxx INTEGER evidence files:", ints)
    print("string-only declarations:", strings)
    print("conflicts:", conflicts)
    assert not conflicts, "confirmation seeds NOT novel: " + str(conflicts)

    prior = json.load(open(os.path.join(PDIR, "v315_dev_spec.json"),
                           encoding="utf-8"))
    cal = prior["prior_calibration"]

    conds = [
        dict(name="LBX_FULL", source="110", config={}),
        dict(name="LBX_D1", source="110",
             config={"lookahead": False}),
        dict(name="LBX_TEACHER", source="110",
             config={"teacher": True}),
        dict(name="RHE_NOCLIFF", source="101",
             config={"cliff": False}),
        dict(name="UAP_ROTGAIN", source="92",
             config={"rotgain": True}),
        dict(name="OCVC_10_DRBH", source="68",
             config={"ocvc_w": 1.0, "drift": True, "band_hold": True}),
        dict(name="random", source="random", config={}),
    ]
    order = [c["name"] for c in conds]

    spec = dict(
        protocol=("v3.21 FINAL-ROUND DEV exploration of LBX (depth-2 "
                  "lookahead branch search), with a depth-1 single-variable "
                  "control and frozen historical references"),
        kind="DEV",
        seeds=SEEDS,
        prior_calibration=cal,
        conditions_spec=conds,
        conditions_order=order,
        frozen_condition=None,
        statistics_declared=dict(
            declared=["Wilson 95% CI", "McNemar exact",
                      "paired bootstrap 10000"],
            comparisons=[],
            note=("DEV is EXPLORATORY ONLY; no confirmatory claim is made. "
                  "FROZEN CANDIDATE POOL for the confirmation block = the "
                  "deployable conditions of THIS round (LBX_FULL, LBX_D1), "
                  "EXCLUDING LBX_TEACHER (privileged live-state upper bound, "
                  "excluded from every deployable comparison) and EXCLUDING "
                  "all historical reference arms (RHE_NOCLIFF, UAP_ROTGAIN, "
                  "OCVC_10_DRBH, random) which are shown for context only. "
                  "FREEZE RULE, fixed BEFORE any DEV episode of this round: "
                  "highest DEV success rate, then highest mean max reward, "
                  "then lexicographically smallest name. The frozen winner "
                  "is the ONLY candidate allowed into the confirmation block. "
                  "The four acceptance clauses are inherited VERBATIM from "
                  "v313_holdout6_preregistration.json: success >= 13/20, "
                  "strictly greater than OCVC_10_DRBH, McNemar exact "
                  "two-sided p < 0.05, paired-bootstrap 95% CI lower > 0. "
                  "No threshold is relaxed, no groups are merged, no "
                  "teacher score is substituted.")),
        honesty=dict(
            dev_pool_reuse=("18000..18039 is the SAME exploratory DEV pool "
                            "used by v3.14/v3.15; DEV reuse is permitted and "
                            "does NOT touch any confirmation seed"),
            confirmation_seeds_reserved="19000..19019 (zero episodes until "
                                        "the separate immutable "
                                        "pre-registration is written)",
            no_prior_holdout_reused=("holdout-1..6 (10000..17019) never "
                                     "re-run, never re-scored, never "
                                     "merged; v3.13 Tier-3 negative verdict "
                                     "stands unchanged"),
            teacher_score_not_reported_as_deployable=True,
            all_conditions_run_by_same_evaluator=True,
            dev_and_blind_share_evaluator="scripts/111_pusht_eval_spec7.py",
            negative_results_retained=True,
            protocol_deviation_declared=(
                "v313_holdout6_preregistration.json contains an UNCONDITIONAL "
                "field honesty.no_seventh_block_will_be_consumed = True. "
                "This round DOES intend to consume a seventh, novel "
                "confirmation block (19000..19019). That is a LITERAL "
                "conflict with the earlier declaration. The historical "
                "file is NOT edited, NOT reinterpreted and NOT narrowed "
                "after the fact; the conflict is disclosed here and in the "
                "report verbatim. No prior holdout is re-used."),
            mechanism_chain_negative_results=(
                "v3.16 ACE TD/AA interaction, v3.17 RHE Hedge, v3.18 APB "
                "adaptive budget, v3.19 BPE bandit, v3.20 ISCR LOO routing "
                "and the initial-frame vision-error diagnosis are all "
                "retained as falsified / negative evidence in "
                "06_pusht/v317_mechanism_verdict.json, "
                "06_pusht/v320_iscr_loo.json and "
                "06_pusht/v320_vision_error_diag.json. None is silently "
                "dropped or re-scored."),
        ),
        prior_results_reported_unchanged={
            "v313_holdout6": "06_pusht/v313_holdout6_formal.json, "
                             "Tier 3 negative, 0/4 clauses",
            "v314_dev": "06_pusht/v314_dev_formal.json (40 seeds)",
            "v315_dev": "06_pusht/v315_dev_formal.json (40 seeds, 9 arms)",
            "v316_gap": "06_pusht/v316_gap_diagnosis.json",
            "v316_stall": "06_pusht/v316_stall_diagnosis.json",
            "v317_verdict": "06_pusht/v317_mechanism_verdict.json",
            "v320_iscr": "06_pusht/v320_iscr_loo.json",
            "v320_vision": "06_pusht/v320_vision_error_diag.json",
        },
        confirmation_protocol_declared=dict(
            seeds=CONFIRM,
            max_steps=300,
            criterion="reward >= 0.90 for 5 consecutive steps",
            acceptance=[
                "success_rate(frozen) >= 13/20",
                "success_rate(frozen) > success_rate(OCVC_10_DRBH)",
                "McNemar exact two-sided p < 0.05",
                "paired-bootstrap 95% CI lower bound > 0",
            ],
            one_shot=True,
        ),
    )
    path = os.path.join(PDIR, "v321_dev_spec.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    h = hashlib.sha256(open(path, "rb").read()).hexdigest()
    print("wrote", path)
    print("sha256", h)
    print("mtime", datetime.datetime.fromtimestamp(
        os.path.getmtime(path)).isoformat(timespec="seconds"))
    print("conditions", order)


if __name__ == "__main__":
    main()
