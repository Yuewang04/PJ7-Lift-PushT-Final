#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""177 - v3.32 TIP: ZERO-episode two-stage pre-registration.

WHY A DIFFERENT LOAD-BEARING VARIABLE
-------------------------------------
v3.27..v3.31 were all inference-time interventions on an already-frozen
controller (mechanism add/prune, planning depth, budget, coverage evidence,
angle smoothing, angle gating, replanning trigger).  All five were boundary
or negative.  The remaining, NEVER-intervened variable is the PERCEPTION
REPRESENTATION itself: frozen 75/97/110 estimates theta from second moments
(mod-pi by construction) and guesses the pi branch from scalar reward.

Public evidence consulted (recorded verbatim in `literature` below):
  * huggingface/lerobot diffusion_pusht model card: 63.8% success over 500
    episodes at the 95% coverage criterion; third-party 5k-step LeRobot
    reproductions report 12% (DP) / 2% (ACT).
  * real-stanford/diffusion_policy: PushT state 91-95%, image 84-91%
    (different, non-comparable protocol).
  * arXiv:2608.18227 (UC Berkeley): geometric code-as-policy with
    coarse-to-fine template-IoU fitting, contact reachability filtering and
    per-push model adaptation reaches 100% (state) / 97.2% (vision) on 200
    seeds, beating the 62.5% LeRobot DP checkpoint.  No demonstrations.
  * huggingface/gym-pusht: 512x512 arena, T polygon, 96x96 RGB, 95% default
    success threshold; our frozen judge is 0.90 coverage HELD for 5 steps,
    so published numbers are NOT directly comparable.

v3.32 does NOT relax the judge, does NOT train a policy, does NOT read
privileged state, and does NOT touch the frozen primary confirmation block.
"""
import datetime
import glob
import hashlib
import json
import os
import re
import sys

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SPEC = os.path.join(PDIR, "v332_tip_preregistration.json")
DIAG = os.path.join(PDIR, "v332_perception_diagnostic.json")
DERIV = os.path.join(PDIR, "v332_runner_derivation.json")
SMOKE_A = os.path.join(PDIR, "v332_smoke_off110.json")
SMOKE_B = os.path.join(PDIR, "v332_smoke_tipoff.json")

CAL_SEEDS = list(range(37000, 37004))       # perception diagnostic, 0 episode
SMOKE_SEEDS = list(range(37004, 37008))     # bit-identity, permanently excluded
D1 = list(range(38000, 38040))
D2 = list(range(39000, 39040))
B1 = list(range(40000, 40040))
B2 = list(range(41000, 41040))
NEW_SEEDS = CAL_SEEDS + SMOKE_SEEDS + D1 + D2 + B1 + B2

ARMS = {
    "TIP_FLIP": dict(mode="flip", note="replace ONLY the mod-pi branch "
                     "decision by the template fit; all frozen perception "
                     "numbers unchanged"),
    "TIP_ANGLE": dict(mode="angle", note="feed the fitted full-2pi angle "
                      "into the frozen estimator"),
    "TIP_FULL": dict(mode="full", note="angle + coarse-to-fine centroid "
                     "refinement"),
}

LITERATURE = [
    dict(ref="huggingface/lerobot diffusion_pusht model card",
         url="https://huggingface.co/lerobot/diffusion_pusht",
         result="63.8% success / 500 episodes; avg max overlap 0.959; "
                "official criterion = max coverage >= 0.95",
         training="200 human demonstrations, ~7 h on RTX 3090"),
    dict(ref="henry550xz/lerobot-dp-act-pusht RESULTS.md",
         url="https://github.com/henry550xz/lerobot-dp-act-pusht/blob/main/results/RESULTS.md",
         result="Diffusion Policy (EMA) 12% (6/50), ACT 2% (1/50) at "
                "5,000 optimizer steps",
         training="LeRobot commit 4aaff99, lerobot/pusht, 50 episodes"),
    dict(ref="real-stanford/diffusion_policy (Chi et al., 2023)",
         url="https://github.com/real-stanford/diffusion_policy",
         result="PushT state 91-95%, image 84-91% (paper protocol, "
                "last-10-checkpoint average)",
         training="state 4500 / image 3000 epochs"),
    dict(ref="Xie, Chen, Goldberg, arXiv:2608.18227 (2026)",
         url="https://arxiv.org/abs/2608.18227",
         result="geometric code-as-policy 100% state / 97.2% vision on 200 "
                "seeds vs 62.5% LeRobot DP; coarse-to-fine IoU template "
                "fitting, contact reachability + boundary recovery, "
                "per-push friction gain f <- f r^-eta",
         training="ZERO demonstrations, zero training"),
    dict(ref="huggingface/gym-pusht",
         url="https://github.com/huggingface/gym-pusht",
         result="512x512 arena, T polygon, 96x96 RGB, default success "
                "threshold = 95% coverage, goal (256,256,pi/4)",
         training="n/a (environment definition)"),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def J(p):
    return json.load(open(p, encoding="utf-8"))


def novelty_scan(new_seeds):
    """Reconstruct ALL historically DECLARED environment seeds (parsed, not
    raw substring hits on floats / bootstrap constants)."""
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used = set()
    declarations = []
    scanned = 0
    for f in files:
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if "v332" in os.path.basename(rel):
            continue
        try:
            t = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        scanned += 1
        for m in re.finditer(r'"seed"\s*:\s*(\d{4,6})', t):
            used.add(int(m.group(1)))
        for m in re.finditer(
                r'"(?:dev_seeds|seeds|blind_seeds|calibration_seeds|'
                r'holdout_seeds|pools)"\s*:\s*\[([^\]]{0,6000})\]', t):
            for x in re.findall(r"\d{4,6}", m.group(1)):
                used.add(int(x))
        for m in re.finditer(
                r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)", t):
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < b - a <= 200:
                used.update(range(a, b))
                declarations.append(dict(file=rel, kind="range",
                                         lo=a, hi=b))
        for m in re.finditer(r"--seeds\s+(\d{4,6})", t):
            used.add(int(m.group(1)))
    overlap = sorted(set(int(s) for s in new_seeds) & used)
    return dict(
        criterion="intersection of new blocks with ALL previously declared "
                  "environment seeds must be EMPTY",
        scanned_patterns=pats, n_files_scanned=scanned,
        n_historical_declared_seeds=len(used),
        historical_min=min(used) if used else None,
        historical_max=max(used) if used else None,
        n_new_seeds=len(new_seeds),
        n_range_declarations=len(declarations),
        exclusions=["every file whose basename contains 'v332' "
                    "(declarers / calibration / products of this version)"],
        overlap=overlap, clean=(len(overlap) == 0),
        note="Raw substring hits on floats, bootstrap seeds and unrelated "
             "constants are NOT seed collisions.")


def smoke_identity():
    a, b = J(SMOKE_A), J(SMOKE_B)
    ra, rb = a["rows"], b["rows"]
    if len(ra) != len(rb) or len(ra) != len(SMOKE_SEEDS):
        return dict(ok=False, why="row count")
    ok = all(x["seed"] == y["seed"] and
             x["success"] == y["success"] and
             x["steps"] == y["steps"] and
             x["max_coverage"] == y["max_coverage"] and
             x["cov_curve"] == y["cov_curve"] and
             x["final_flip"] == y["final_flip"]
             for x, y in zip(ra, rb))
    return dict(ok=bool(ok), n=len(ra), seeds=SMOKE_SEEDS,
                criterion="per-seed success bits, steps, max coverage, "
                          "full reward curve and final flip must all match",
                off110_sha=sha(SMOKE_A), tipoff_sha=sha(SMOKE_B))


def build():
    nv = novelty_scan(NEW_SEEDS)
    assert nv["clean"], "seed novelty FAILED: %s" % nv["overlap"]
    sm = smoke_identity()
    assert sm["ok"], "mode=off bit identity FAILED"
    dg, dv = J(DIAG), J(DERIV)
    assert dg["episodes_rolled_out"] == 0
    assert dv["episodes_run_by_this_script"] == 0

    # No v3.32 evaluation result may exist before this freeze.
    prior = sorted(glob.glob(os.path.join(PDIR, "v332_D*.json")) +
                   glob.glob(os.path.join(PDIR, "v332_B*.json")))
    assert not prior, "prior v3.32 evaluation results exist: %s" % prior

    payload = dict(
        version="v3.32",
        mechanism="TIP (Template-IoU Perception): replace second-moment "
                  "angle estimation with coarse-to-fine IoU fitting of the "
                  "known T template",
        hypothesis="A full-2pi template fit removes both the 4-6 degree "
                   "second-moment angle error AND the reward-guessed mod-pi "
                   "branch, so it improves the deployable PushT success "
                   "rate on fresh paired seeds",
        falsifiable=True,
        frozen_before_any_evaluation_episode=True,
        frozen_at=datetime.datetime.now().isoformat(),
        prior_v332_evaluation_results=len(prior),
        declarer=dict(script="scripts/177_write_v332_spec.py",
                      episodes_run_by_this_script=0),
        motivation=dict(
            diagnosis="v327..v331 (five inference-time mechanisms) all "
                      "boundary/negative; the deployable rate stayed at "
                      "45/60 = 75% while the privileged-state teacher is "
                      "18/20 = 90% -> the gap is in PERCEPTION",
            frozen_estimator="75/97/110: phi = 0.5*atan2(2*mu11, "
                             "mu20-mu02), mod-pi; branch guessed from "
                             "scalar reward by single_frame_flip",
            never_intervened_before="perception representation itself",
            literature=LITERATURE,
            comparability_warning="Published PushT numbers use a 95% "
                                  "MAX-coverage criterion with NO hold and "
                                  "no 300-step cap; our frozen judge is "
                                  "coverage >= 0.90 HELD for 5 steps. "
                                  "Numbers are NOT directly comparable and "
                                  "are used as methodological evidence "
                                  "ONLY, never as a score."),
        offline_evidence=dict(
            calibration_seeds=CAL_SEEDS,
            calibration_kind="0-episode perception diagnostic; ground-truth "
                             "angle read AFTER THE FACT for an accuracy "
                             "measurement ONLY, never used in control",
            diagnostic_sha256=sha(DIAG),
            moment_abs_err_deg=dg["moment_abs_err_deg"],
            template_abs_err_deg=dg["template_abs_err_deg"],
            template_iou_median=dg["template_iou_median"],
            pi_branch_agreement=dg["pi_branch_agreement"],
            fit_ms_per_frame=dg["fit_ms_per_frame"]),
        runner=dict(
            derivation_sha256=sha(DERIV),
            frozen_source_sha256=dv["frozen_sha256"],
            derived_sha256=dv["derived_sha256"],
            n_substitutions=dv["n_substitutions"],
            mode_off_control_path=dv["mode_off_control_path"],
            bit_identity=sm,
            no_privileged_state=True, no_training=True,
            no_reward_label=True, no_new_observation_channel=True,
            fallback="frames with missing/low-IoU fit use the UNCHANGED "
                     "frozen estimate()"),
        arms=ARMS,
        design=dict(
            two_stage=True,
            stage1_dev=dict(
                pools=dict(D1=D1, D2=D2), n_per_pool=40,
                arms_D1=["OFF_110", "TIP_OFF", "TIP_FLIP", "TIP_ANGLE",
                         "TIP_FULL"],
                arms_D2=["OFF_110", "TIP_FLIP", "TIP_ANGLE", "TIP_FULL"],
                note="TIP_OFF is the derived runner with --tip-mode off; "
                     "it exists ONLY for the bit-identity certificate"),
            selection_rule=dict(
                statistic="net = (succ(D1,arm)-succ(D1,OFF_110)) + "
                          "(succ(D2,arm)-succ(D2,OFF_110))",
                eligible="arm must not degrade EITHER pool vs OFF_110",
                choose="among eligible, max net; ties by arm order "
                       "[TIP_FLIP, TIP_ANGLE, TIP_FULL]",
                if_no_eligible="choose max net anyway, set "
                               "no_nondegrading_arm=True and HARD-CAP the "
                               "blind verdict at TIER-3",
                frozen_before_stage2=True,
                no_outcome_peeking=True),
            stage2_blind=dict(
                pools=dict(B1=B1, B2=B2), n_per_pool=40,
                arms=["OFF_110", "<the single DEV-selected arm>"],
                paired=True, runs_once=True,
                no_reopening=True),
            judge=dict(COV_TH=0.90, HOLD_STEPS=5, MAX_STEPS=300, CAM=96,
                       hold_rule="hold = hold+1 if cov>=0.90 else 0; "
                                 "success iff hold>=5"),
            statistics=dict(wilson_95=True, mcnemar_exact_two_sided=True,
                            stratified_paired_bootstrap_B=10000,
                            bootstrap_seed=20261107),
            hard_clauses={
                "C1": "n_success(TIP,B1+B2) >= n_success(OFF,B1+B2) + 4",
                "C2": "TIP >= OFF in B1 AND in B2",
                "C3": "(gained-lost) >= 4 AND McNemar exact two-sided "
                      "p < 0.05",
                "C4": "stratified paired bootstrap 95% CI lower bound > 0"},
            verdict_map=dict(
                all4_no_cap="TIER-1 SUPPORT (4/4)",
                all4_with_cap="TIER-3 CAPPED (4/4, no DEV-nondegrading arm)",
                partial="TIER-3 BOUNDARY (k/4, 1<=k<=3)",
                zero="TIER-3 NEGATIVE (0/4)"),
            publication=dict(mandatory=True,
                             negative_results_published=True,
                             no_optional_stopping=True,
                             no_confirmation_set_tuning=True,
                             no_replacing_primary_numbers=True,
                             primary_confirmation_block_untouched=True),
        ),
        historical_frozen_numbers=dict(
            seventh_block="LBX_FROZEN 17/20 vs OCVC_10_DRBH 7/20, "
                          "McNemar p=0.012939, 4/4, Tier 1",
            v328_pooled="45/60 = 75%, Wilson [0.6277, 0.8422]",
            v329="TIER-3 BOUNDARY (1/4)",
            v330="TIER-3 NEGATIVE (0/4), AGP, hard cap active",
            v331="TIER-3 NEGATIVE (0/4), PPRS"),
        seed_novelty=nv,
        blocked_from_evaluation=CAL_SEEDS + SMOKE_SEEDS,
        protocol_deviation_disclosure=(
            "The first perception-diagnostic run mistakenly used "
            "33000..33003, which v3.31 had ALREADY declared as DEV D1 "
            "seeds.  It produced ZERO episodes, ZERO success/coverage "
            "numbers and ZERO tuning decisions.  It was discarded and "
            "re-run on fresh 37000..37003 before this freeze; the "
            "overwritten diagnostic file is the only surviving record. "
            "This is disclosed as the fourth protocol-adjacent note."))
    payload["spec_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode(
            "utf-8")).hexdigest()
    return payload


def check():
    nv = novelty_scan(NEW_SEEDS)
    sm = smoke_identity()
    print("seed novelty", "clean" if nv["clean"] else "FAILED",
          "files", nv["n_files_scanned"],
          "historical", nv["n_historical_declared_seeds"],
          "overlap", nv["overlap"][:12])
    print("bit identity", sm["ok"], "n", sm["n"])
    if os.path.exists(SPEC):
        p = J(SPEC)
        s = p.pop("spec_sha256", None)
        r = hashlib.sha256(json.dumps(
            p, sort_keys=True, ensure_ascii=False).encode(
                "utf-8")).hexdigest()
        print("spec sha", s, "recomputed", r, "MATCH", s == r)
    else:
        print("spec not yet frozen")
    print("CHECK_OK" if nv["clean"] and sm["ok"] else "CHECK_FAILED")


def main():
    if "--check" in sys.argv:
        check()
        return
    p = build()
    json.dump(p, open(SPEC, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("FROZEN", SPEC)
    print("spec_sha256", p["spec_sha256"])
    print("frozen_at", p["frozen_at"])
    print("prior v3.32 evaluation results",
          p["prior_v332_evaluation_results"])
    print("episodes run by this script 0")


if __name__ == "__main__":
    main()
