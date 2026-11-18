#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""169 - v3.31 PPRS: no-op calibration + ZERO-episode pre-registration.

Step 1 (--calibrate): read the four no-op calibration episodes and measure
the distribution of (running peak - current reward) on strictly decreasing
frames.  This is a PHYSICAL justification for the three (delta, window)
arms; the calibration seeds are permanently excluded and no comparison
statistic is produced.

Step 2 (default): freeze the two-stage pre-registration BEFORE any v3.31
evaluation episode.  This script itself runs ZERO episodes.

Nothing here can change, re-open, re-weight or re-compute the seventh
pre-registered confirmation block, the v3.28 pooled estimate, v3.29 TSA or
v3.30 AGP.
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
SPEC = os.path.join(PDIR, "v331_pprs_preregistration.json")
CALIB = os.path.join(PDIR, "v331_calibration.json")
RAW = os.path.join(PDIR, "v331_calib_raw.json")
CAL_SEEDS = [32000, 32001, 32002, 32003]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def J(p):
    return json.load(open(p, encoding="utf-8"))


def novelty_scan(new_seeds):
    """Reconstruct ALL historically DECLARED environment seeds (not raw
    substring hits on floats / bootstrap constants) and require an empty
    intersection with the four fresh v3.31 blocks."""
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used = set()
    declarations = []
    scanned = 0
    for f in files:
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if "v331" in os.path.basename(rel):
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
        exclusions=["every file whose basename contains 'v331' "
                    "(declarers / calibration / products of this version)"],
        overlap=overlap,
        note="Raw substring hits on floats, bootstrap seeds and unrelated "
             "constants are NOT seed collisions; the parsed-seed-set test "
             "above is the authoritative criterion.",
        clean=(len(overlap) == 0))


def calibrate():
    raw = J(RAW)
    assert raw["config"]["pprs"]["mode"] == "off", \
        "calibration MUST be a strict no-op"
    assert sorted(int(r["seed"]) for r in raw["rows"]) == CAL_SEEDS, \
        "calibration seed set changed"
    drops = []
    for row in raw["rows"]:
        peak = -1.0
        for r in row["cov_curve"]:
            rr = float(r)
            if rr > peak:
                peak = rr
            d = peak - rr
            if d > 1e-9:
                drops.append(d)
    assert len(drops) > 50, "not enough decreasing frames: %d" % len(drops)
    q = np.percentile(np.asarray(drops, np.float64), [50, 75, 90, 95, 99])
    out = dict(
        version="v3.31", script="scripts/169_write_v331_spec.py",
        kind="NO-OP CALIBRATION (physical justification of the grid)",
        pprs_mode="off", n=4, seeds=CAL_SEEDS,
        permanently_excluded=True,
        comparison_statistics="NONE",
        source="06_pusht/v331_calib_raw.json",
        source_sha256=sha(RAW),
        n_decreasing_frames=len(drops),
        drop_p50=round(float(q[0]), 4), drop_p75=round(float(q[1]), 4),
        drop_p90=round(float(q[2]), 4), drop_p95=round(float(q[3]), 4),
        drop_p99=round(float(q[4]), 4),
        drop_max=round(float(max(drops)), 4),
        note="Only the PUBLIC reward curve of a strictly no-op runner is "
             "read. No privileged state, no success labels, no tuning of "
             "any evaluation outcome. These 4 seeds NEVER enter DEV or "
             "blind statistics.")
    json.dump(out, open(CALIB, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("CALIB n=%d drops=%d p50=%.4f p75=%.4f p90=%.4f p95=%.4f "
          "p99=%.4f max=%.4f" %
          (out["n"], len(drops), q[0], q[1], q[2], q[3], q[4],
           max(drops)))
    print("episodes run by this script: 0")


def main():
    os.chdir(ROOT)
    if "--calibrate" in sys.argv:
        calibrate()
        return

    deriv = os.path.join(PDIR, "v331_runner_derivation.json")
    frozen = os.path.join(SDIR, "110_pusht_lbx.py")
    derived = os.path.join(SDIR, "168_pusht_pprs.py")
    for p in (CALIB, deriv, frozen, derived):
        assert os.path.isfile(p), "missing prerequisite " + p

    c = J(CALIB)
    assert c["pprs_mode"] == "off" and c["n"] == 4 and \
        c["seeds"] == CAL_SEEDS, "calibration mismatch"
    assert c["permanently_excluded"] is True

    # Grid is derived ONLY from the no-op calibration quantiles, before any
    # evaluation episode.  LO = rare/large drop (near no-op), HI = common
    # /small drop (aggressive suppression).  Windows are 0.5x / 1x / 1.5x
    # the frozen EXEC=16 action chunk.
    def r2(x):
        return max(0.01, round(float(x), 2))

    grid = {
        "PPRS_LO": dict(delta=r2(c["drop_p95"]), window=8),
        "PPRS_MID": dict(delta=r2(c["drop_p90"]), window=16),
        "PPRS_HI": dict(delta=r2(c["drop_p75"]), window=24),
    }
    assert grid["PPRS_LO"]["delta"] >= grid["PPRS_MID"]["delta"] >= \
        grid["PPRS_HI"]["delta"], "grid must be monotone in delta"

    d1 = list(range(33000, 33040))
    d2 = list(range(34000, 34040))
    b1 = list(range(35000, 35040))
    b2 = list(range(36000, 36040))
    new_seeds = d1 + d2 + b1 + b2
    novelty = novelty_scan(new_seeds)
    assert novelty["clean"], ("seed novelty FAILED: overlap=" +
                              json.dumps(novelty["overlap"][:10]))

    prior = sorted(glob.glob(os.path.join(PDIR, "v331_D*.json")) +
                   glob.glob(os.path.join(PDIR, "v331_B*.json")))
    assert len(prior) == 0, \
        "prior v3.31 evaluation results exist: " + repr(prior)

    d = J(deriv)
    hashes = dict(
        frozen_runner_110_sha256=sha(frozen),
        derived_runner_168_sha256=sha(derived),
        prereg_script_sha256=sha(os.path.join(
            SDIR, "169_write_v331_spec.py")),
        calibration_sha256=sha(CALIB),
        derivation_sha256=sha(deriv))
    assert hashes["frozen_runner_110_sha256"] == \
        d["frozen_runner_sha256"], "frozen 110 changed"
    assert hashes["derived_runner_168_sha256"] == \
        d["derived_runner_sha256"], "derived 168 changed"

    if "--check" in sys.argv:
        print(json.dumps(dict(
            check_only=True, seed_novelty=novelty,
            prior_v331_evaluation_results=prior,
            param_grid=grid, frozen_hashes=hashes,
            calibration=dict(drop_p75=c["drop_p75"],
                             drop_p90=c["drop_p90"],
                             drop_p95=c["drop_p95"])),
            ensure_ascii=False, indent=2))
        print("NO SPEC WRITTEN (--check)")
        return

    spec = dict(
        kind="v3.31 PPRS two-stage mechanism-test pre-registration",
        version="v3.31",
        frozen_at=datetime.datetime.now().isoformat(timespec="microseconds"),
        frozen_before_any_evaluation_episode=True,
        episodes_run_by_this_script=0,
        prior_v331_evaluation_results=[],
        frozen_hashes=hashes,
        mechanism=dict(
            name="PPRS / Peak-Preserving Replan Suppression",
            class_of_work="NINTH boundary class: execution-layer "
                          "abort / replan trigger conditioning",
            gate_signal="public scalar reward: running peak minus current "
                        "coverage (the SAME r_obs already consumed by "
                        "frozen 110 for MP_DROP and hedge_update)",
            intervention="for `window` frames after a peak-then-drop "
                         "event (>= delta), suppress rotation_primitives, "
                         "stochastic polish_rhe and mid-plan abort; the "
                         "already-committed action chunk finishes. "
                         "Re-enable on reward recovery or window expiry.",
            off_mode="strict no-op; bit-identity certificate on a dedicated "
                     "DEV arm",
            deployability=dict(
                no_privileged_state=True, no_reward_label=True,
                no_training=True, no_learned_parameter=True,
                new_observation_channel=False,
                note="reward is a runtime observation, never a training "
                     "target; no new information source is introduced"),
            falsifiable_hypothesis="suppressing disruptive replanning "
                                   "during a peak regression increases the "
                                   "number of episodes that ENTER the 0.90 "
                                   "band, hence the success count",
            empirical_basis=dict(
                dominant_failure="E_pose_orientation_plateau 12/20",
                n_plans_corr=[-0.4779, -0.6849],
                n_escapes_corr=[-0.5865, -0.719],
                n_aborts_corr=[-0.1481, -0.3269],
                n_parks_corr=[0.9442, 0.9677],
                band_to_success_rate=[0.9143, 0.9032],
                sources=["06_pusht/v323_failure_modes.json",
                         "06_pusht/v326_cross_pool_diag.json",
                         "06_pusht/v316_gap_diagnosis.json"])),
        calibration=dict(
            seeds=CAL_SEEDS, n=4, pprs_mode="off",
            permanently_excluded=True,
            n_decreasing_frames=c["n_decreasing_frames"],
            drop_p50=c["drop_p50"], drop_p75=c["drop_p75"],
            drop_p90=c["drop_p90"], drop_p95=c["drop_p95"],
            drop_p99=c["drop_p99"], drop_max=c["drop_max"],
            note="No-op measurement ONLY, no comparison statistic, "
                 "no evaluation episode. Grid deltas are the p95/p90/p75 "
                 "quantiles rounded to 0.01; windows are 8/16/24 frames."),
        stage1_dev=dict(
            pools=dict(D1=d1, D2=d2),
            arms=["OFF_110", "PPRS_OFF", "PPRS_LO", "PPRS_MID", "PPRS_HI"],
            arms_note="D1 runs all five (OFF_110 + PPRS_OFF no-op + 3 grid); "
                      "D2 runs OFF_110 + the three grid arms",
            param_grid=grid,
            purpose="bit-identity certificate + choose EXACTLY ONE grid arm"),
        selection_rule=dict(
            verbatim="net = (succ(D1,arm) - succ(D1,OFF_110)) + "
                     "(succ(D2,arm) - succ(D2,OFF_110)); "
                     "eligible = arm does NOT degrade either DEV pool "
                     "(succ >= OFF in BOTH); if eligible is non-empty choose "
                     "max net (ties by fixed arm order PPRS_LO, PPRS_MID, "
                     "PPRS_HI); if eligible is EMPTY still choose max net "
                     "but set no_nondegrading_arm=True and HARD-CAP the "
                     "blind verdict at TIER-3 before any blind episode.",
            uses_only_success_counts=True,
            uses_p_values=False, uses_bootstrap=False,
            uses_blind_seeds=False,
            blind_seeds_used_for_selection=False,
            hard_cap_pre_frozen=True),
        stage2_blind=dict(
            pools=dict(B1=b1, B2=b2),
            arms=["OFF_110", "PPRS_CHOSEN"],
            paired_seeds=80,
            note="Completely fresh seeds, measured EXACTLY ONCE. OFF_110 is "
                 "the byte-frozen v3.21 deployable runner; PPRS_CHOSEN uses "
                 "scripts/168_pusht_pprs.py --pprs-mode on with the single "
                 "DEV-selected (delta, window)."),
        success_criterion=dict(
            COV_TH=0.90, HOLD_STEPS=5, MAX_STEPS=300, CAM=96,
            verbatim="hold = hold + 1 if cov >= COV_TH else 0; "
                     "if hold >= HOLD_STEPS: success = True; break",
            note="byte-identical to the seventh confirmation block"),
        criteria=dict(
            C1="n_success(PPRS, B1+B2) >= n_success(OFF, B1+B2) + 4",
            C2="PPRS >= OFF in B1 AND in B2",
            C3="(gained - lost) >= 4 AND McNemar exact two-sided p < 0.05",
            C4="stratified paired bootstrap (B=10000, seed=20261107) "
               "95% CI lower bound > 0"),
        statistics=dict(wilson_z=1.96, mcnemar="exact two-sided",
                        bootstrap_B=10000, bootstrap_seed=20261107,
                        stratification="B1 and B2 resampled separately, "
                                       "paired success-bit differences"),
        verdict_rule=dict(
            verbatim="4/4 and NOT capped -> TIER-1 SUPPORT (4/4); "
                     "4/4 and capped -> TIER-3 CAPPED (4/4, no DEV-"
                     "nondegrading arm); 1..3/4 -> TIER-3 BOUNDARY; "
                     "0/4 -> TIER-3 NEGATIVE (0/4)",
            hard_cap="if no_nondegrading_arm is True, the verdict can NEVER "
                     "exceed TIER-3 regardless of the blind result"),
        forbidden=["optional stopping", "outcome peeking",
                   "re-running the blind pool", "adding blind seeds",
                   "choosing the arm from blind results",
                   "using DEV results to rescue a failed clause",
                   "using the confirmation set to tune parameters",
                   "modifying the frozen 110 runner",
                   "teacher results as deployable scores"],
        mandatory_publication="Publish the verdict verbatim whether "
                              "positive, boundary or negative; a NEGATIVE "
                              "result becomes the NINTH boundary class and "
                              "is neither renamed nor hidden.",
        protocol_deviation_disclosure="FOURTH verbatim disclosure: v3.21 "
            "declared no new confirmation blocks would be created; v3.28 "
            "CPE, v3.29 TSA and v3.30 AGP each disclosed one. v3.31 creates "
            "four more completely prospective, independently registered "
            "mechanism-test blocks. The seventh confirmation set and the "
            "v3.28 pooled estimate are NOT re-opened, re-scored, "
            "re-weighted or replaced. The accumulation of four deviations "
            "is itself a limitation and is recorded verbatim.",
        historical_results_untouched=[
            "seventh block LBX_FROZEN 17/20 vs OCVC_10_DRBH 7/20, "
            "McNemar p=0.012939, 4/4 -> Tier 1",
            "v3.28 pooled 45/60 = 75.0%, Wilson [0.6277, 0.8422]",
            "v3.29 TIER-3 BOUNDARY (1/4)",
            "v3.30 TIER-3 NEGATIVE (0/4)"],
        seed_novelty=novelty)
    json.dump(spec, open(SPEC, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("FROZEN", SPEC)
    print("spec_sha256", sha(SPEC))
    print("grid", json.dumps(grid, ensure_ascii=False))
    print("seed novelty clean", novelty["clean"],
          "historical", novelty["n_historical_declared_seeds"])
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
