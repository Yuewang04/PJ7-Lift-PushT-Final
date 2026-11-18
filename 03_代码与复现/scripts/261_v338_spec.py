#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""261 - v3.38 PCD two-stage PROSPECTIVE pre-registration.  Zero episodes.

MUST be run BEFORE any v3.38 dataset render, training, CAL, DEV or blind
episode exists.  Seed novelty is ANALYTIC (parse JSON seed declarations,
range(a,b) in python, --seeds in shell), not a substring match.
"""
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v338_pcd_preregistration.json")

TRAIN = list(range(67000, 67040))     # synthetic labelled renders only
VAL = list(range(67040, 67048))       # held-out model-selection renders
CAL = list(range(68000, 68008))       # permanently excluded
D1 = list(range(69000, 69040))
D2 = list(range(70000, 70040))
B1 = list(range(71000, 71040))
B2 = list(range(72000, 72040))
NEW = sorted(set(TRAIN + VAL + CAL + D1 + D2 + B1 + B2))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def historical_seeds():
    found = {}
    files = []
    for pat in ("06_pusht/*.json", "05_report/*.json", "99_legacy/*.json",
                "scripts/*.py", "scripts/*.sh", "*.py", "*.sh",
                "logs/*.log", "logs/*.txt"):
        files += glob.glob(os.path.join(ROOT, pat))
    n_files = 0
    for p in files:
        bn = os.path.basename(p)
        if bn.startswith("v338_") or "v338" in bn or "pcd_net" in bn:
            continue                     # exclude this declarer + its outputs
        try:
            t = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        n_files += 1
        vals = set()
        for a, b in re.findall(r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)", t):
            lo, hi = int(a), int(b)
            if 0 < hi - lo <= 2000:
                vals.update(range(lo, hi))
        for m in re.findall(r"--seeds?\s+([0-9\-\s]+)", t):
            for tok in m.split():
                if re.fullmatch(r"\d{4,6}", tok):
                    vals.add(int(tok))
                elif re.fullmatch(r"\d{4,6}-\d{4,6}", tok):
                    lo, hi = map(int, tok.split("-"))
                    if 0 < hi - lo <= 2000:
                        vals.update(range(lo, hi + 1))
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
                                     "holdout_seeds", "evaluation_seeds",
                                     "train_seeds", "val_seeds"):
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
    print("new seeds", len(NEW), "overlap", overlap[:12])
    assert not overlap, "seed novelty FAILED: %s" % overlap[:10]

    # Nothing from this block may exist at freeze time.
    prior = []
    for pat in ("v338_D*.json", "v338_B*.json", "v338_cal*.json",
                "v338_pose_dataset.npz", "v338_pose_net.pt",
                "v338_pose_net_cert.json", "v338_dataset_manifest.json",
                "v338_dev_selection.json", "v338_pcd_verdict.json"):
        prior += glob.glob(os.path.join(PDIR, pat))
    print("prior v3.38 artefacts", len(prior))
    assert not prior, "pre-registration must predate ALL v3.38 training/eval"

    spec = dict(
        protocol="v3.38 PCD - registered mechanism test, SIXTEENTH class",
        kind="two_stage_prospective_preregistration",
        frozen_at=__import__("datetime").datetime.now().isoformat(),
        frozen_before_any_v338_episode_or_training=True,
        prior_v338_artefacts=0,
        episodes_run_by_this_script=0,
        motivation=dict(
            certificate="06_pusht/v338_perception_gap.json",
            kind="ZERO-EPISODE post-hoc external-innovation diagnosis",
            finding=("15 registered mechanisms (v3.22-v3.37) all modify "
                     "the local candidate/greedy-scoring/control loop and "
                     "all ended TIER-3. An independent 120-iteration "
                     "heuristic hillclimb (GuanyaShi/heuristic-control) "
                     "hit the same plateau at ~1.5% mean success. External "
                     "winners (GPI arXiv:2510.08787; agentic vision "
                     "controller arXiv:2608.18227) fix PERCEPTION first. "
                     "Our frozen calibration certificate records pi-branch "
                     "accuracy 0.5 (chance) and CoG residual p90 = 86.05 px."),
            disclosure=("POST-HOC motivation from frozen results and public "
                        "web pages. NOT prospective evidence. Cannot by "
                        "itself raise any Tier.")),
        changed_variable=dict(
            name=("perception: learned SE(2) pose corrector distilled "
                  "offline from privileged synthetic labels"),
            novelty=("v3.22-v3.37 changed candidate generation, scoring, "
                     "planning model, static stroke scale, proposal memory "
                     "and control phase structure. NONE replaced or "
                     "corrected the frozen moments-based pose estimator "
                     "that feeds EVERY exact-replica branch rollout. "
                     "PCD changes the INPUT STATE of the whole planner."),
            offline_data=("single-frame renders produced by "
                          "env.unwrapped._set_state on TRAIN/VAL seeds; "
                          "labels read ONLY offline from "
                          "env.unwrapped.block.position/angle. No rollout, "
                          "no reward, no outcome and no evaluation seed "
                          "ever enters the dataset."),
            deployability=("At inference the network reads ONLY the 96x96 "
                           "RGB frame. No privileged state, no teacher, no "
                           "reward label, no extra observation channel. "
                           "The frozen 110 planner is otherwise unchanged."),
            correction_form=("after the frozen estimate(), "
                             "th <- wrap(th + a*wrap(th_net - th)); "
                             "pc <- pc + a*(pc_net - pc); "
                             "a = 0 reproduces the frozen path EXACTLY"),
            falsifiable_prediction=("H_A: held-out pose error decreases AND "
                                    "blind success increases. "
                                    "H_0: perception is not binding, so a "
                                    "model-quality gain does NOT transfer "
                                    "to the project judge; publish as "
                                    "negative. A gained seed must also show "
                                    "higher max_coverage to count as a real "
                                    "reachability gain."),
            constraints=("success criterion unchanged; frozen 110 "
                         "unmodified; off path bit-identical; no "
                         "confirmation-set tuning; model selection uses "
                         "VAL seeds ONLY; negative results published")),
        offline_training=dict(
            train_seeds=TRAIN, val_seeds=VAL,
            permanently_excluded_from_all_evaluation=True,
            renders_per_seed=150,
            rng_seed=20261109,
            state_sampling=("agent x,y ~ U(20,490); block x,y ~ U(110,400); "
                            "theta ~ U(-pi,pi); goal frozen by the env"),
            label=("block.position (CoG, 512 world scale) and block.angle; "
                   "read back AFTER _set_state, as in frozen script 75"),
            network=("scripts/262_pusht_pcd_net.py PCDNet: "
                     "3 conv/pool blocks, 128-unit head, 4 outputs "
                     "(px/512, py/512, sin th, cos th)"),
            optimiser=("Adam lr=1e-3, batch 128, 40 epochs, MSE, "
                       "torch seed 20261109, best epoch by VAL MSE ONLY"),
            model_quality_certificate=("v338_pose_net_cert.json reports "
                                       "classical vs learned centre error "
                                       "and pi-branch accuracy on VAL. "
                                       "This is a MODEL metric, NOT an "
                                       "effect estimate and NOT a Tier.")),
        arms=dict(
            off=dict(alpha=0.0, runner="scripts/110_pusht_lbx.py"),
            low=dict(alpha=0.35, runner="scripts/266_pusht_pcd.py"),
            mid=dict(alpha=0.70, runner="scripts/266_pusht_pcd.py"),
            high=dict(alpha=1.00, runner="scripts/266_pusht_pcd.py")),
        arm_order=["PCD_LOW", "PCD_MID", "PCD_HIGH"],
        stage1_dev=dict(
            pools=dict(D1=D1, D2=D2),
            conditions=["OFF_110", "PCD_LOW", "PCD_MID", "PCD_HIGH"],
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
            conditions=["OFF_110", "PCD_<selected>"],
            measured_exactly_once=True,
            guard=("refuse to start if ANY v338_B*.json already exists; "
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
            intersection=overlap, clean=True,
            note=("bootstrap RNG seeds, floats and non-environment integers "
                  "are not counted as conflicts")),
        statistics=dict(
            primary_judge=("project success: coverage >= 0.90 held for 5 "
                           "consecutive steps, within 300 steps"),
            wilson95=True,
            mcnemar="exact two-sided on paired success bits",
            bootstrap=("stratified paired bootstrap B=10000 seed=20261109 "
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
            no_privileged_state_at_inference=True,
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
