"""161 - freeze the v3.30 AGP two-stage pre-registration BEFORE any
evaluation episode.  This script runs ZERO episodes.

v3.30 asks a new, falsifiable question raised by v3.29:
unconditional K=5 angle smoothing gained +7 on BLOCK-A but lost -1 on
BLOCK-B.  Hypothesis: smoothing helps NOISY angle streams and hurts CLEAN /
fast ones.  AGP therefore conditions the smoothing on a PUBLIC, inference-time
estimate of the recent angle instability.  A pre-frozen DEV grid selects one
threshold; a completely fresh, paired blind test decides the verdict.

Nothing here can change, re-open, re-weight or re-compute the seventh
pre-registered confirmation block or the v3.28 pooled estimate.
"""
import datetime
import glob
import hashlib
import json
import os
import re
import sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SPEC = os.path.join(PDIR, "v330_agp_preregistration.json")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def novelty_scan(new_seeds):
    """Rigorous seed-novelty test: reconstruct the set of ALL environment
    seeds ever declared/used by this project, then require ZERO intersection
    with the new blocks.

    A raw substring scan is NOT sufficient: floats such as 0.2900054814721886
    and 0.31503000000000003 contain '29000' / '30000' as text, and
    scripts/22_stats_v3.py uses 'seed=30000+s' as a BOOTSTRAP seed, which is
    a different namespace from environment initial states.  Parsing actual
    seed declarations is the stronger, auditable criterion.
    """
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used = set()
    declarations = []
    scanned = 0
    for f in files:
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        # Declarers and products of THIS version carry the new numbers by
        # definition; they are excluded and the exclusion is recorded.
        if "v330" in os.path.basename(rel):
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
                r'holdout_seeds)"\s*:\s*\[([^\]]{0,6000})\]', t):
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
        scanned_patterns=pats,
        n_files_scanned=scanned,
        n_historical_declared_seeds=len(used),
        historical_min=min(used) if used else None,
        historical_max=max(used) if used else None,
        n_new_seeds=len(new_seeds),
        n_range_declarations=len(declarations),
        exclusions=["every file whose basename contains 'v330' "
                    "(declarers / calibration / products of this version)"],
        overlap=overlap,
        note="Raw substring hits on floats, bootstrap seeds and unrelated "
             "constants are NOT seed collisions; the parsed-seed-set test "
             "above is the authoritative criterion.",
        clean=(len(overlap) == 0),
    )


def main():
    os.chdir(ROOT)
    calib = os.path.join(PDIR, "v330_calibration.json")
    deriv = os.path.join(PDIR, "v330_runner_derivation.json")
    frozen = os.path.join(SDIR, "110_pusht_lbx.py")
    agp = os.path.join(SDIR, "160_pusht_agp.py")
    for p in (calib, deriv, frozen, agp):
        assert os.path.isfile(p), "missing prerequisite " + p

    c = json.load(open(calib, encoding="utf-8"))
    st = c["agp_gate_stats"]
    assert c["agp_mode"] == "off", "calibration must be a strict no-op"
    assert c["n"] == 4 and set(r["seed"] for r in c["rows"]) == {
        31000, 31001, 31002, 31003}, "calibration seed set changed"

    # The threshold grid is justified ONLY by the calibration distribution:
    # trailing-W mean p75=0.0317 / p90=0.0810 / p95=0.1311 rad.
    taus = {"TAU_LO": 0.02, "TAU_MID": 0.05, "TAU_HI": 0.10}

    new_seeds = (list(range(27000, 27040)) + list(range(28000, 28040)) +
                 list(range(29000, 29040)) + list(range(30000, 30040)))
    novelty = novelty_scan(new_seeds)
    assert novelty["clean"], ("seed novelty FAILED: overlap=" +
                              json.dumps(novelty["overlap"][:10]))

    # Any prior DEV / blind result for this version would be fatal.
    prior = sorted(glob.glob(os.path.join(PDIR, "v330_D*.json")) +
                   glob.glob(os.path.join(PDIR, "v330_B*.json")))
    assert len(prior) == 0, "prior v3.30 evaluation results exist: " + repr(prior)

    if "--check" in sys.argv:
        print(json.dumps(dict(
            check_only=True, seed_novelty=novelty,
            prior_v330_evaluation_results=prior,
            calibration_sha256=sha(calib),
            frozen_runner_sha256=sha(frozen),
            derived_runner_sha256=sha(agp),
            trailing_W_mean_p75=st["win_mean_p75"],
            trailing_W_mean_p90=st["win_mean_p90"],
            trailing_W_mean_p95=st["win_mean_p95"]),
            ensure_ascii=False, indent=2))
        print("NO SPEC WRITTEN (--check)")
        return

    spec = dict(
        kind="v3.30 AGP two-stage mechanism-test pre-registration",
        version="v3.30",
        frozen_at=datetime.datetime.now().isoformat(timespec="microseconds"),
        frozen_before_any_evaluation_episode=True,
        episodes_run_by_this_script=0,
        status="FROZEN - never re-open, never edit",

        motivation=(
            "v3.29 TSA (unconditional pi-periodic circular median K=5) was "
            "TIER-3 BOUNDARY 1/4: BLOCK-A 27/40 -> 34/40 (+7) but BLOCK-B "
            "27/40 -> 26/40 (-1); pooled 54/80 -> 60/80, McNemar p=0.3269, "
            "bootstrap CI [-0.05,+0.20], dose response 24->23->24 "
            "non-monotone.  The cross-pool heterogeneity is the observation "
            "that motivates AGP."),
        falsifiable_hypothesis=(
            "Unconditional smoothing helps episodes whose PUBLIC visual "
            "angle stream is unstable, and hurts episodes whose stream is "
            "stable (smoothing lag).  A gate that fires only when the "
            "trailing-W mean |delta phi| exceeds tau should retain the "
            "BLOCK-A-like gain and remove the BLOCK-B-like regression.  "
            "The hypothesis is FALSIFIED if the blind test does not satisfy "
            "all four pre-frozen clauses below."),

        intervention=dict(
            name="AGP (Adaptive Gated Perception)",
            runner="scripts/160_pusht_agp.py",
            derived_from_byte_frozen="scripts/110_pusht_lbx.py",
            training="NONE",
            privileged_state="NONE - the gate uses only the public "
                             "single-frame visual angle stream",
            reward_label_used_for_gating=False,
            inference_time_only=True,
            gate_signal="trailing mean (W=5) of |wrap_pi(phi_t - "
                        "phi_{t-1})|, phi is pi-periodic",
            gate_rule="if trailing mean > tau: use pi-periodic circular "
                      "median over the last K RAW angle samples; else use "
                      "the instantaneous single-frame angle",
            median_window_K=5,
            instability_window_W=5,
            buffer_contains="RAW single-frame angles only (never stabilised "
                            "ones), so gate transitions do not contaminate "
                            "the median window",
            mode_off="strict no-op; must be BIT-IDENTICAL to frozen 110",
            unchanged="planner weights, experts, primitives, budgets, "
                      "horizon, thresholds, success criterion, seeds, "
                      "termination, teacher separation",
        ),

        calibration=dict(
            file="06_pusht/v330_calibration.json",
            sha256=sha(calib),
            seeds=[31000, 31001, 31002, 31003],
            purpose="DISTRIBUTION CALIBRATION ONLY - choose a physically "
                    "sensible tau grid; these four seeds are PERMANENTLY "
                    "EXCLUDED from every DEV and blind statistic",
            runner_mode="off (no behavioural change)",
            n_angle_deltas=st["n"],
            single_frame_p50=st["p50"],
            single_frame_p90=st["p90"],
            trailing_W_mean_p50=st["win_mean_p50"],
            trailing_W_mean_p75=st["win_mean_p75"],
            trailing_W_mean_p90=st["win_mean_p90"],
            trailing_W_mean_p95=st["win_mean_p95"],
            trailing_W_mean_max=st["win_mean_max"],
            note="The three taus are placed near the observed p75 / between "
                 "p75-p90 / between p90-p95 of the trailing-W mean, giving "
                 "an aggressive / middle / sparse gate.  They are frozen "
                 "here and never tuned on any evaluation result.",
        ),

        frozen_hashes=dict(
            frozen_runner_110_sha256=sha(frozen),
            derived_runner_160_sha256=sha(agp),
            derivation_certificate_sha256=sha(deriv),
            calibration_sha256=sha(calib),
            prereg_script_sha256=sha(os.path.join(
                SDIR, "161_write_v330_spec.py")),
            runner_deriver_sha256=sha(os.path.join(
                SDIR, "160_make_agp_runner.py")),
        ),

        seed_novelty=novelty,

        stage1_dev=dict(
            purpose="select ONE tau using DEV success counts only; also "
                    "verify the mode=off bit-identity certificate",
            pools=dict(D1=list(range(27000, 27040)),
                       D2=list(range(28000, 28040))),
            arms_D1=["D1_OFF_110", "D1_AGP_OFF", "D1_TAU_LO",
                     "D1_TAU_MID", "D1_TAU_HI"],
            arms_D2=["D2_OFF_110", "D2_TAU_LO",
                     "D2_TAU_MID", "D2_TAU_HI"],
            off_runner="scripts/110_pusht_lbx.py",
            agp_runner="scripts/160_pusht_agp.py",
            agp_off_arm="--agp-mode off on D1; success bits must equal "
                        "D1_OFF_110 on all 40 seeds (mismatch = 0)",
            tau_grid=taus,
            selection_rule=[
                "For each tau, net = (succ(D1,tau) - succ(D1,OFF_110)) + "
                "(succ(D2,tau) - succ(D2,OFF_110)).",
                "Eligible = taus with succ(D1,tau) >= succ(D1,OFF_110) AND "
                "succ(D2,tau) >= succ(D2,OFF_110) (no degradation in "
                "either pool).",
                "If eligible is non-empty: choose max net; ties broken by "
                "the fixed order TAU_LO, TAU_MID, TAU_HI.",
                "If eligible is EMPTY: choose max net anyway, set "
                "no_nondegrading_arm=True, and the blind verdict is "
                "HARD-CAPPED at TIER-3 regardless of its p-value.  This is "
                "frozen now, before any DEV episode.",
                "Selection uses success counts ONLY.  No p-value, no "
                "bootstrap, no blind-block inspection, no re-weighting.",
            ],
            dev_results_are="DEV-only process evidence; they are NEVER "
                            "merged into the primary elective-effect "
                            "estimate and NEVER used to claim improvement",
        ),

        stage2_blind=dict(
            purpose="one pre-registered, paired, confirmatory mechanism test",
            pools=dict(B1=list(range(29000, 29040)),
                       B2=list(range(30000, 30040))),
            n_paired_seeds=80,
            arms=["OFF (frozen 110_pusht_lbx.py)",
                  "AGP (160_pusht_agp.py, --agp-mode gated, tau = the "
                  "single tau selected in Stage 1)"],
            pairing="identical seed, identical environment, identical "
                    "planner; only the perception intervention differs",
            primary_criterion=dict(
                reward_threshold=0.90,
                hold_steps=5,
                max_steps=300,
                camera_px=96,
                note="byte-identical to the seventh pre-registered "
                     "confirmation block; no criterion change",
            ),
        ),

        confirmatory_statistics=dict(
            mcnemar="exact two-sided binomial on the 80 discordant pairs",
            bootstrap="stratified paired bootstrap, B=10000, "
                      "seed=20261107, resampling WITHIN each blind pool",
            wilson="Wilson 95% interval on the pooled 80 paired seeds",
            descriptive_only=["gate firing rate per episode",
                              "n_never_entered_090", "mean max reward"],
            note="Descriptive read-outs may explain but may NEVER rescue a "
                 "failed clause or be used to select tau",
        ),

        hard_clauses=[
            dict(id="C1", rule="n_success(AGP,B1+B2) >= "
                              "n_success(OFF,B1+B2) + 4"),
            dict(id="C2", rule="AGP >= OFF in B1 AND AGP >= OFF in B2"),
            dict(id="C3", rule="(gained - lost) >= 4 AND McNemar exact "
                              "two-sided p < 0.05 on the pooled 80 pairs"),
            dict(id="C4", rule="stratified paired bootstrap 95% CI lower "
                              "bound > 0"),
        ],
        verdict_rule=dict(
            SUPPORT="4/4 clauses pass AND no_nondegrading_arm is False",
            BOUNDARY="1..3 clauses pass",
            NEGATIVE="0 clauses pass",
            capped="if no_nondegrading_arm is True, verdict is hard-capped "
                   "at TIER-3 even if 4/4 pass",
            what_a_support_upgrades="MECHANISM EVIDENCE ONLY (first "
                                    "perception-layer intervention with a "
                                    "positive confirmatory result). It does "
                                    "NOT change, replace or inflate the "
                                    "primary elective-effect number.",
        ),

        mandatory_publication=(
            "The verdict is published WHATEVER its sign.  A negative, "
            "boundary or capped result is not suppressed, renamed, "
            "reinterpreted as improved elective performance, or used to "
            "re-open the primary comparison.  All DEV results are published "
            "alongside the blind result."),

        protocol_deviation_disclosure=(
            "v3.21 declared that no further CONFIRMATION block would be "
            "created. v3.28 (CPE, 23000..23039) and v3.29 (TSA, "
            "24000/25000/26000..+39) already disclosed two deviations. "
            "v3.30 is disclosed verbatim here as the THIRD: D1/D2/B1/B2 are "
            "NEW, prospective, independently registered MECHANISM-TEST "
            "blocks. They do NOT re-open, recompute, replace or re-weight "
            "the seventh pre-registered confirmation set (19000..19019) or "
            "the v3.28 pooled estimate (45/60). Any headline elective-effect "
            "claim continues to rest on those two frozen results. This "
            "accumulation of deviations is itself a limitation and is "
            "reported, not hidden."),

        prohibitions=[
            "no optional stopping or peeking",
            "no tau selection, re-selection or tuning on B1/B2",
            "no use of any confirmation seed for tuning",
            "no merging DEV into the primary effect estimate",
            "no modification of the byte-frozen 110 runner",
            "no post-hoc change of C1-C4, the selection rule, the seed "
            "blocks, or the primary criterion",
            "no suppression of a negative result",
        ],
        historical_results_untouched=[
            "06_pusht/v321_holdout7_formal.json (17/20 vs 7/20, Tier 1, 4/4)",
            "06_pusht/v328_cpe_formal.json + v328_cpe_verdict.json "
            "(pooled 45/60, PARTIAL 3/4)",
            "06_pusht/v329_tsa_verdict.json (TIER-3 BOUNDARY 1/4)",
            "all v3.22-v3.27 DEV-only boundary results",
        ],
        prior_v330_evaluation_results=prior,
    )

    assert not os.path.exists(SPEC), "pre-registration already exists - REFUSE"
    with open(SPEC, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("FROZEN", SPEC)
    print("frozen_at", spec["frozen_at"])
    print("seed_novelty clean", novelty["clean"],
          "files scanned", novelty["n_files_scanned"])
    print("tau grid", taus)
    print("prior v3.30 evaluation results", len(prior))
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
