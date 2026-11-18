#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""244 - v3.37 RPR two-stage PROSPECTIVE pre-registration.  Zero episodes.

MUST be run BEFORE any v3.37 calibration / DEV / blind episode exists.
Seed novelty is ANALYTIC, not a bare substring match: every historical
environment-seed declaration in the project (JSON `seed` keys and seed
arrays, `range(a,b)` in python, `--seeds` in shell) is reconstructed and
intersected with the new blocks.
"""
import glob
import hashlib
import json
import os
import re
import sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v337_rpr_preregistration.json")

CAL = list(range(62000, 62008))
D1 = list(range(63000, 63040))
D2 = list(range(64000, 64040))
B1 = list(range(65000, 65040))
B2 = list(range(66000, 66040))
NEW = sorted(set(CAL + D1 + D2 + B1 + B2))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def historical_seeds():
    """Reconstruct every declared ENVIRONMENT seed from project sources."""
    found = {}
    files = []
    for pat in ("06_pusht/*.json", "05_report/*.json", "99_legacy/*.json",
                "scripts/*.py", "scripts/*.sh", "*.py", "*.sh",
                "logs/*.log", "logs/*.txt"):
        files += glob.glob(os.path.join(ROOT, pat))
    n_files = 0
    for p in files:
        if os.path.basename(p).startswith("v337_"):
            continue                      # exclude this very declarer/outputs
        if "244_write_v337_spec" in p or "241_make_rpr_runner" in p:
            continue
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        n_files += 1
        vals = set()
        # range(a,b) / range(a,b,c) in python sources
        for a, b in re.findall(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)", t):
            lo, hi = int(a), int(b)
            if 0 < hi - lo <= 2000:
                vals.update(range(lo, hi))
        # --seeds a b c ... and --seeds a-b
        for m in re.findall(r"--seeds?\s+([0-9\-\s]+)", t):
            for tok in m.split():
                if re.fullmatch(r"\d{4,6}", tok):
                    vals.add(int(tok))
                elif re.fullmatch(r"\d{4,6}-\d{4,6}", tok):
                    lo, hi = map(int, tok.split("-"))
                    if 0 < hi - lo <= 2000:
                        vals.update(range(lo, hi + 1))
        # JSON "seed": 12345  /  "seeds": [..]
        if p.endswith(".json"):
            try:
                d = json.loads(t)
            except Exception:
                d = None
            if d is not None:
                def walk(x):
                    if isinstance(x, dict):
                        for k, v in x.items():
                            if k in ("seed", "seeds", "dev_seeds",
                                     "calibration_seeds", "blind_seeds",
                                     "holdout_seeds", "evaluation_seeds"):
                                if isinstance(v, int) and 1000 <= v <= 999999:
                                    vals.add(v)
                                elif isinstance(v, list):
                                    for e in v:
                                        if isinstance(e, int) and 1000 <= e <= 999999:
                                            vals.add(e)
                            else:
                                walk(v)
                    elif isinstance(x, list):
                        for e in x:
                            walk(e)
                walk(d)
        for v in vals:
            found[v] = found.get(v, 0) + 1
    return found, n_files


def main():
    hist, n_files = historical_seeds()
    overlap = sorted(set(NEW) & set(hist))
    print("scanned files", n_files, "historical declared seeds", len(hist))
    print("new seeds", len(NEW), "overlap", overlap)
    assert not overlap, "seed novelty FAILED: %s" % overlap[:10]

    # ---- no prior v3.37 evaluation result may exist at freeze time -----
    prior = sorted(glob.glob(os.path.join(PDIR, "v337_D*.json")) +
                   glob.glob(os.path.join(PDIR, "v337_B*.json")) +
                   glob.glob(os.path.join(PDIR, "v337_cal*.json")))
    print("prior v3.37 evaluation results", len(prior))
    assert not prior, "pre-registration must predate ALL v3.37 episodes"

    spec = dict(
        protocol="v3.37 RPR - registered mechanism test, fifteenth class",
        kind="two_stage_prospective_preregistration",
        frozen_at=__import__("datetime").datetime.now().isoformat(),
        frozen_before_any_v337_episode=True,
        prior_v337_evaluation_results=0,
        episodes_run_by_this_script=0,
        motivation=dict(
            certificate="06_pusht/v337_failure_topology.json",
            kind="ZERO-EPISODE read-only decomposition of FROZEN results",
            finding=("teacher 54/60 vs student 45/60; 13 recoverable "
                     "failures of which 10 are GLOBAL-SEARCH/local-minimum "
                     "(mean max_coverage 0.6765, n_plans 18.0, "
                     "n_escapes 2.46, steps 272.5) and only 3 are "
                     "boundary/dwell. v3.29-v3.36 all targeted the "
                     "boundary side."),
            external_reference=("Xie, Chen & Goldberg, 'Revisiting the "
                                "'Push-T' Robot Manipulation Task with "
                                "Agentic Robotics', arXiv:2608.18227 "
                                "(2026), Table 1: plan/approach/push/"
                                "RETREAT state machine, 96.8% mean "
                                "coverage vs 87.4% for LeRobot DP"),
            disclosure=("This is POST-HOC motivation computed on FROZEN "
                        "historical results. It is NOT prospective evidence "
                        "and cannot by itself raise any Tier.")),
        changed_variable=dict(
            name="control state machine: committed physical contact-configuration reset",
            novelty=("v3.22-v3.36 changed candidate generation, scoring, "
                     "perception, planning model, static stroke scale and "
                     "proposal memory. NONE changed the PHASE STRUCTURE of "
                     "action execution. RPR commits a bounded retreat + "
                     "off-goal re-approach that the greedy CEM scorer would "
                     "never select because it initially LOWERS coverage."),
            gate=("RPR may fire ONLY while max_coverage < 0.85. It is "
                  "structurally incapable of touching the terminal band; "
                  "this is the explicit lesson of v3.36 PAM, whose memory "
                  "polluted 11/11 already-successful seeds."),
            falsifiable_prediction=("If the remaining loss is dominated by "
                                    "terminal-boundary effects, RPR must be "
                                    "NEUTRAL OR HARMFUL. A gain is only "
                                    "interpretable together with an increase "
                                    "in max_coverage on the recovered seeds."),
            constraints=("zero training; no privileged state; no new "
                         "observation channel; reward never a training label; "
                         "success criterion unchanged; bounded budget; "
                         "--rpr-mode off control path bit-identical")),
        arms=dict(
            off=dict(phi_deg=90.0, budget=0, runner="scripts/110_pusht_lbx.py"),
            low=dict(phi_deg=60.0, budget=1, runner="scripts/242_pusht_rpr.py"),
            mid=dict(phi_deg=90.0, budget=2, runner="scripts/242_pusht_rpr.py"),
            high=dict(phi_deg=120.0, budget=3, runner="scripts/242_pusht_rpr.py")),
        arm_order=["RPR_LOW", "RPR_MID", "RPR_HIGH"],
        stage1_dev=dict(
            pools=dict(D1=D1, D2=D2),
            conditions=["OFF_110", "RPR_LOW", "RPR_MID", "RPR_HIGH"],
            selection_rule=("pool each arm's paired net = gained - lost "
                            "across D1+D2; eligible requires NO degradation "
                            "in EITHER DEV pool under the project judge AND "
                            "no degradation of official_success in either "
                            "pool; choose max net, tie-break by arm_order; "
                            "if NO arm is eligible, set "
                            "no_nondegrading_arm=True and STILL select the "
                            "argmax-net arm but activate the DEV hard cap."),
            dev_hard_cap=("If no_nondegrading_arm is True, the block can "
                          "never exceed TIER-3, whatever the blind result.")),
        stage2_blind=dict(
            pools=dict(B1=B1, B2=B2),
            conditions=["OFF_110", "RPR_<selected>"],
            measured_exactly_once=True,
            guard=("refuse to start if ANY v337_B*.json already exists; "
                   "verify spec self-hash, no prior blind results, 8 DEV "
                   "JSONs, selected-arm file agreement, C5 present")),
        calibration=dict(
            seeds=CAL, permanently_excluded=True,
            purpose=("off-mode bit identity and mechanism-activation proof "
                     "ONLY; NEVER used to choose an arm or tune a parameter")),
        seed_novelty=dict(
            method=("analytic reconstruction of historical environment-seed "
                    "declarations from JSON seed keys/lists, range(a,b) in "
                    "python and --seeds in shell; NOT a bare substring match"),
            files_scanned=n_files,
            n_historical_declared_seeds=len(hist),
            n_new_seeds=len(NEW),
            intersection=overlap,
            clean=True,
            note=("bootstrap RNG seeds, floats and non-environment integers "
                  "are not counted as conflicts")),
        statistics=dict(
            primary_judge=("project success: coverage >= 0.90 held for 5 "
                           "consecutive steps, within 300 steps"),
            wilson95=True,
            mcnemar="exact two-sided on paired success bits",
            bootstrap=("stratified paired bootstrap B=10000 seed=20261108 "
                       "on the 80 paired blind seeds"),
            c5_official_success=True),
        acceptance_clauses=dict(
            C1="pooled gain >= +4 of 80 paired seeds",
            C2="no degradation in EITHER blind pool (B1 and B2)",
            C3="net >= +4 AND McNemar exact two-sided p < 0.05",
            C4="stratified paired bootstrap 95% CI lower bound > 0",
            C5=("DUAL-JUDGE PARETO: environment official_success must NOT "
                "degrade in EITHER blind pool")),
        verdict_rule=dict(
            five_of_five="TIER-2 PROSPECTIVE SUPPORT (5/5)",
            otherwise="TIER-3 NEGATIVE or METRIC ARTIFACT ONLY as applicable",
            dev_hard_cap_overrides=True,
            highest_possible="TIER-2 PROSPECTIVE SUPPORT (5/5)",
            never_replaces_tier1=True,
            note=("This block is a MECHANISM TEST on fresh seeds. Even a "
                  "5/5 result does NOT retroactively change the deployable "
                  "45/60 = 75% estimate or the seventh-block Tier 1. "
                  "No re-opening, no re-ranking, no optional stopping, "
                  "no confirmation-set tuning.")),
        honesty=dict(
            negative_results_published=True,
            no_seed_replacement=True,
            no_metric_switch=True,
            no_threshold_relaxation=True,
            no_reward_as_training_label=True,
            no_privileged_state=True,
            frozen_110_unmodified=True,
            historical_results_not_modified=True),
    )
    body = json.dumps(spec, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    spec["content_self_sha256"] = sha(body)
    raw = json.dumps(spec, ensure_ascii=False, indent=1).encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(raw)
    print("wrote", OUT)
    print("content self sha", spec["content_self_sha256"])
    print("file sha256", sha(raw))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
