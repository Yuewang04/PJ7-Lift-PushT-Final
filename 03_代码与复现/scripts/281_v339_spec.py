#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""281 - v3.39 CVR two-stage PROSPECTIVE pre-registration.  ZERO episodes.

MUST run BEFORE any v3.39 CAL / DEV / blind episode exists.
Seed novelty is ANALYTIC (JSON seed keys/lists, range(a,b) in python,
--seeds in shell), never a bare substring match.

Motivation is the hypothesis ALREADY WRITTEN DOWN in report §10.36.9
before this block existed (v3.37 RPR post-hoc endpoint): gate committed
recovery to the LATE stage and fire ONLY on trajectories judged unable to
self-recover, because RPR's historical-plateau trigger fired 52 times,
rescued 10 but destroyed 13 still-climbing trajectories.
"""
import datetime
import glob
import hashlib
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v339_cvr_preregistration.json")

CAL = list(range(73000, 73008))       # permanently excluded
D1 = list(range(74000, 74040))
D2 = list(range(75000, 75040))
B1 = list(range(76000, 76040))
B2 = list(range(77000, 77040))
NEW = sorted(set(CAL + D1 + D2 + B1 + B2))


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
        # exclude THIS declarer and all of the block's own outputs
        if bn.startswith("v339_") or "v339" in bn or "cvr" in bn.lower():
            continue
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

    prior = []
    for pat in ("v339_D*.json", "v339_B*.json", "v339_cal*.json",
                "v339_dev_selection.json", "v339_stage2_gate.json",
                "v339_verdict.json", "v339_bit_identity.json",
                "v339_activation.json", "v339_selected_arm.txt"):
        prior += glob.glob(os.path.join(PDIR, pat))
    print("prior v3.39 artefacts", len(prior))
    assert not prior, "pre-registration must predate ALL v3.39 evaluation"

    spec = dict(
        protocol="v3.39 CVR - registered mechanism test, SEVENTEENTH class",
        kind="two_stage_prospective_preregistration",
        frozen_at=datetime.datetime.now().isoformat(),
        frozen_before_any_v339_episode_or_training=True,
        prior_v339_artefacts=0,
        episodes_run_by_this_script=0,
        motivation=dict(
            source="report §10.36.9 (written BEFORE this block existed)",
            kind="pre-existing written hypothesis, NOT invented after data",
            finding=(
                "v3.37 RPR was the first mechanism to change control PHASE "
                "structure. It really fired 52 times in the blind test and "
                "8 of its 10 gained seeds were genuine reachability gains, "
                "but it also destroyed 13 still-climbing trajectories "
                "(lost max_coverage mean -0.2770). The written conclusion "
                "was: the mechanism DIRECTION was right, the TRIGGER was "
                "not selective enough. The ONLY data-backed next hypothesis "
                "was to gate recovery to the LATE stage and fire ONLY on "
                "trajectories judged unable to self-recover."),
            zero_episode_topology=(
                "report §10.36.1: of the 13 teacher-success/student-fail "
                "seeds, 10/13 are GLOBAL-SEARCH local minima "
                "(mean max_coverage 0.6765, n_plans 18.0, n_escapes 2.46, "
                "steps 272.5 of 300). v3.29-v3.36 all attacked the other 3."),
            disclosure=(
                "Motivation is POST-HOC from frozen results and is NOT "
                "prospective evidence. It cannot by itself raise any Tier. "
                "This is a NEW pre-registered block, not a threshold tweak "
                "inside the v3.37 block.")),
        changed_variable=dict(
            name=("the DECISION to commit a recovery phase: historical "
                  "plateau statistic -> planner's own exact-replica "
                  "counterfactual prediction of self-recovery"),
            novelty=(
                "v3.22-v3.38 changed candidate generation, scoring experts, "
                "perception, planning-model fidelity, static stroke scale, "
                "proposal memory, control phase structure and learned pose "
                "correction. NONE changed the EVIDENCE used to decide "
                "whether an intervention is permitted. CVR replaces that "
                "decision variable; the recovery ACTION itself is reused "
                "unchanged from the least-harmful v3.37 arm (RPR_LOW, 60 deg, "
                "budget 1) so the comparison isolates a single variable."),
            counterfactual=(
                "phi_of() in the frozen runner already simulates every "
                "candidate in the exact-replica sim and returns pred_peak. "
                "CVR caches that value for the selected best candidate. "
                "NO extra rollout, NO privileged state, NO teacher, NO "
                "learning, NO reward-as-label. Inference still reads only "
                "96x96 RGB + agent_pos."),
            rule=(
                "commit recovery ONLY IF: cvr_mode != off AND t >= t_late "
                "AND max_coverage < 0.85 AND budget not exhausted AND "
                "last_pred_peak <= max_coverage + 0.03 (the planner itself "
                "predicts no future peak gain) AND no action queue pending. "
                "The 0.85 gate makes it STRUCTURALLY unable to touch the "
                "terminal band."),
            falsifiable_prediction=(
                "H_A: vetoing still-climbing trajectories removes RPR's 13 "
                "lost seeds while keeping most of its 10 gained seeds, so "
                "the pooled blind gain is >= +4 and C1-C5 pass. "
                "H_0: the remaining loss is NOT selective-trigger error, "
                "so CVR is neutral or negative; publish as negative. "
                "A gained seed must show higher max_coverage to count as a "
                "real reachability gain."),
            constraints=(
                "success criterion unchanged; frozen 110 AND frozen 242 "
                "unmodified; off path bit-identical; no confirmation-set "
                "tuning; CAL seeds permanently excluded; negative results "
                "published")),
        arms=dict(
            off=dict(t_late=10 ** 6, runner="scripts/110_pusht_lbx.py"),
            low=dict(t_late=200, runner="scripts/283_pusht_cvr.py"),
            mid=dict(t_late=160, runner="scripts/283_pusht_cvr.py"),
            high=dict(t_late=120, runner="scripts/283_pusht_cvr.py")),
        arm_order=["CVR_LOW", "CVR_MID", "CVR_HIGH"],
        fixed_mechanism_constants=dict(
            cvr_gate=0.85, cvr_cf_eps=0.03, cvr_budget=1,
            cvr_phi_deg=60.0,
            note=("ONLY t_late varies across the three dose arms. All "
                  "other constants are frozen across arms and pools.")),
        stage1_dev=dict(
            pools=dict(D1=D1, D2=D2),
            conditions=["OFF_110", "CVR_LOW", "CVR_MID", "CVR_HIGH"],
            selection_rule=(
                "pool each arm's paired net = gained - lost across D1+D2; "
                "eligible requires NO degradation in EITHER DEV pool under "
                "the project judge AND no degradation of official_success "
                "in either pool; choose max net, tie-break by arm_order; "
                "if NO arm is eligible, set no_nondegrading_arm=True and "
                "STILL select the argmax-net arm but activate the DEV hard "
                "cap."),
            dev_hard_cap=(
                "If no_nondegrading_arm is True, the block can never exceed "
                "TIER-3, whatever the blind result.")),
        stage2_blind=dict(
            pools=dict(B1=B1, B2=B2),
            conditions=["OFF_110", "CVR_<selected>"],
            measured_exactly_once=True,
            guard=(
                "refuse to start if ANY v339_B*.json already exists; "
                "verify spec self-hash, no prior blind results, 8 DEV "
                "JSONs, selected-arm file agreement, C5 present; write an "
                "independent machine-readable blind START timestamp BEFORE "
                "launching any episode")),
        calibration=dict(
            seeds=CAL, permanently_excluded=True,
            purpose=(
                "off-mode bit identity and mechanism-activation proof ONLY; "
                "NEVER used to choose an arm or tune a parameter")),
        seed_novelty=dict(
            method=(
                "analytic reconstruction of historical environment-seed "
                "declarations from JSON seed keys/lists, range(a,b) in "
                "python and --seeds in shell; NOT a bare substring match"),
            files_scanned=n_files,
            n_historical_declared_seeds=len(hist),
            n_new_seeds=len(NEW),
            intersection=overlap, clean=True,
            note=("bootstrap RNG seeds, floats and non-environment "
                  "integers are not counted as conflicts")),
        statistics=dict(
            primary_judge=(
                "project success: coverage >= 0.90 held for 5 consecutive "
                "steps, within 300 steps"),
            wilson95=True,
            mcnemar="exact two-sided on paired success bits",
            bootstrap=(
                "stratified paired bootstrap B=10000 seed=20261110 on "
                "the 80 paired blind seeds"),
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
            note=(
                "This block is a MECHANISM TEST on fresh seeds. Even a 5/5 "
                "result does NOT retroactively change the deployable "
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
            frozen_242_unmodified=True,
            historical_results_not_modified=True,
            protocol_deviation_disclosed=True,
            protocol_deviation_note=(
                "v3.21 declared no further confirmation blocks. This is a "
                "completely prospective, independently registered MECHANISM "
                "TEST on fresh seeds; no historical block is re-opened, "
                "re-scored, merged or re-weighted. Disclosed verbatim, "
                "without inventing a cumulative ordinal.")),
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
