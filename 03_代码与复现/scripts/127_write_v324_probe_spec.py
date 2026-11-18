#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""127 - freeze the v3.24 FRESH-SEED DEV-only generalization probe spec.

Written BEFORE any 22xxx episode.  This is deliberately NOT a confirmation
block: no acceptance clauses, no frozen candidate, no comparator statistics,
no promotion.  Its only purpose is to test whether the 32/40 measured on the
calibration DEV pool (18000..18039) survives on a pool of 40 NEVER-USED
initial states.  Whatever the number is, it is reported verbatim and does
NOT change the unique seventh-block Tier-1 verdict.

Hard assertion: scan every historical JSON integer and every script literal
to prove 22000..22039 has never been consumed or even named before.
"""
import glob
import json
import os
import re
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SPEC = os.path.join(PDIR, "v324_probe_spec.json")
SEEDS = list(range(22000, 22040))
LO, HI = SEEDS[0], SEEDS[-1]


def ints_in(obj, hits, path):
    if isinstance(obj, bool):
        return
    if isinstance(obj, int):
        if LO <= obj <= HI:
            hits.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            ints_in(v, hits, path + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            ints_in(v, hits, path + "/%d" % i)


def main():
    assert not os.path.exists(SPEC), \
        "probe spec already exists -- NEVER rewrite a frozen spec"
    assert os.path.exists(os.path.join(PDIR, "v324_probe_formal.json")) \
        is False, "a probe result already exists -- spec must come first"

    hits = []
    jfiles = sorted(set(glob.glob(os.path.join(PDIR, "*.json"))
                        + glob.glob(os.path.join(ROOT, "05_report", "*.json"))
                        + glob.glob(os.path.join(ROOT, "99_legacy", "*.json"))))
    for p in jfiles:
        try:
            with open(p, encoding="utf-8") as f:
                obj = json.load(f)
        except Exception:
            continue
        ints_in(obj, hits, os.path.basename(p))

    sfiles = sorted(glob.glob(os.path.join(SDIR, "*.py")))
    pat = re.compile(r"\b22\d{3}\b")
    literals = []
    for p in sfiles:
        if os.path.basename(p).startswith("127_"):
            continue  # this spec writer is the ONLY allowed 22xxx literal
        with open(p, encoding="utf-8", errors="ignore") as f:
            for ln, line in enumerate(f, 1):
                for m in pat.findall(line):
                    literals.append((os.path.basename(p), ln, m))
    assert not hits, "22xxx seed integer found in history: %s" % hits[:8]
    assert not literals, "22xxx literal found in scripts: %s" % literals[:8]

    base = json.load(open(os.path.join(PDIR, "v323_dev_spec.json"),
                         encoding="utf-8"))
    conds = [
        dict(name="LBX_FROZEN_GEN", source="110", config={}),
        dict(name="OCVC_10_DRBH", source="68",
             config=dict(ocvc_w=1.0, drift=True, band_hold=True)),
        dict(name="random", source="random", config={}),
    ]
    spec = dict(
        protocol="v3.24 GENPROBE: DEV-only fresh-seed generalization probe "
                 "of the FROZEN v3.21 deployable LBX policy",
        kind="DEV",
        seeds=SEEDS,
        prior_calibration=base["prior_calibration"],
        conditions_spec=conds,
        conditions_order=[x["name"] for x in conds],
        frozen_condition=None,
        statistics_declared=dict(
            declared=["Wilson 95% CI", "descriptive per-condition summary"],
            comparisons=[],
            note="NO McNemar / bootstrap comparison and NO acceptance "
                 "clause: this is an exploratory generalization probe, "
                 "not a confirmation test. No p-value from this round may "
                 "be quoted as confirmatory evidence."),
        freeze_rule=dict(
            declared_before_any_22xxx_episode=True,
            rule="none: no candidate is frozen or promoted here",
            reason="The frozen deployable strategy stays v3.21 LBX_FROZEN; "
                   "a fresh DEV pool must not be turned into a second "
                   "confirmation set after the fact."),
        seed_novelty_evidence=dict(
            json_integer_hits=hits,
            script_literal_hits=literals,
            n_json_files_scanned=len(jfiles),
            n_scripts_scanned=len(sfiles),
            note="Every historical JSON integer and every script literal "
                 "in 22000..22039 was scanned; zero hits. This script is "
                 "the only file allowed to name those seeds."),
        honesty=dict(
            dev_and_blind_share_evaluator="scripts/111_pusht_eval_spec7.py",
            evaluator_not_modified=True,
            frozen_v321_LBX_not_modified=True,
            no_confirmation_seed_consumed=True,
            no_seventh_block_reuse_or_rerank=True,
            no_post_hoc_promotion=True,
            no_acceptance_threshold=True,
            not_a_confirmation_block=True,
            result_reported_verbatim_regardless_of_direction=True,
            historical_results_not_modified=True,
            negative_results_retained=True,
            written_before_any_22xxx_episode=True,
            note="If the fresh-pool rate is lower, that is a trustworthy "
                 "negative result and will be reported as-is. It does not "
                 "alter the pre-registered seventh-block Tier-1 verdict, "
                 "and it is never merged with holdout-1..7."))
    with open(SPEC, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
    print("wrote", SPEC)
    print("seeds", SEEDS[0], "..", SEEDS[-1], len(SEEDS))
    print("novelty json_files", len(jfiles), "scripts", len(sfiles),
          "integer_hits", len(hits), "literal_hits", len(literals))
    print("conditions", spec["conditions_order"])
    print("mtime", datetime.fromtimestamp(
        os.path.getmtime(SPEC)).isoformat())


if __name__ == "__main__":
    main()
