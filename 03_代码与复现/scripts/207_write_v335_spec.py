#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Freeze the v3.35 ASR two-stage prospective pre-registration.

MUST run BEFORE any v335_D*.json / v335_B*.json evaluation episode exists.
All calibration / sanity episodes were already run on seeds 52000..52007,
which are PERMANENTLY EXCLUDED from every evaluation pool.
"""
import glob, hashlib, json, os, re, sys, time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v335_asr_preregistration.json")
DERIV_CERT = os.path.join(PDIR, "v335_runner_derivation.json")
BIT = os.path.join(PDIR, "v335_bit_identity.json")
ACT = os.path.join(PDIR, "v335_activation.json")
DIAG = os.path.join(PDIR, "v335_failure_attribution.json")

CAL = list(range(52000, 52008))
D1 = list(range(53000, 53040))
D2 = list(range(54000, 54040))
B1 = list(range(55000, 55040))
B2 = list(range(56000, 56040))
NEW_SEEDS = CAL + D1 + D2 + B1 + B2

ARM_ORDER = ["ASR_FINE", "ASR_LADDER", "ASR_ADAPT"]
ARM_MODE = dict(ASR_FINE="fine", ASR_LADDER="ladder",
                ASR_ADAPT="adapt")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(p):
    return sha256_bytes(open(p, "rb").read())


def J(p):
    return json.load(open(p, encoding="utf-8"))


def novelty_scan(new_seeds):
    """Parsed (NOT raw-string) reconstruction of all historically
    DECLARED environment seeds.  Excludes this version's declarers."""
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used = set()
    declarations = []
    scanned = 0
    for f in files:
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if "v335" in os.path.basename(rel):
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
        method="PARSED declarations: JSON seed fields, seed arrays, "
               "range(a,b) with 0<b-a<=200, --seeds literals. "
               "Raw-string / float / bootstrap-seed matching is NOT used.",
        scanned_patterns=pats, n_files_scanned=scanned,
        n_historical_declared_seeds=len(used),
        historical_min=min(used) if used else None,
        historical_max=max(used) if used else None,
        n_new_seeds=len(new_seeds),
        n_range_declarations=len(declarations),
        exclusions=["every file whose basename contains 'v335' (this "
                    "version's declarers/products)"],
        overlap=overlap,
        clean=(len(overlap) == 0))


def prior_results():
    return sorted(glob.glob(os.path.join(PDIR, "v335_D*.json")) +
                  glob.glob(os.path.join(PDIR, "v335_B*.json")))


def build():
    cert, bit, act, diag = J(DERIV_CERT), J(BIT), J(ACT), J(DIAG)
    nv = novelty_scan(NEW_SEEDS)
    assert nv["clean"], "seed novelty FAILED: %s" % nv["overlap"]
    prior = prior_results()
    assert len(prior) == 0, "prior v335 evaluation results EXIST: %s" % prior
    assert bit["BIT_IDENTITY"] is True, "off-mode bit identity FAILED"
    assert act["all_modes_scored_extra_candidates"] is True
    assert act["all_three_modes_distinct"] is True
    assert cert["n_substitutions"] == 8
    assert diag["n_episodes_run_by_this_script"] == 0

    off = diag["frozen_OFF_110_pooled"]
    d = dict(
        version="v3.35",
        mechanism="ASR - Adaptive Scale Repertoire (candidate ACTION "
                  "LIBRARY stroke-scale refinement)",
        hypothesis=(
            "A zero-episode attribution on the four FROZEN v3.34 blind "
            "JSONs shows that %d/%d frozen-OFF failures NEVER reached "
            "reward 0.90, only %d/%d can be lost at the dwell/termination "
            "boundary, and ZERO failures lie in the near-miss band "
            "[0.85, 0.90).  Failures consume the full 300 steps, end with "
            "a mean last-40-step max reward of %.4f, and random 16-D CEM "
            "polish wins %.1f%% of ALL plans (%.1f%% on failures).  "
            "Therefore the binding constraint is CANDIDATE GENERATION -- "
            "a fixed, single-scale primitive library -- not candidate "
            "SELECTION.  Adding a bounded push-STROKE scale ladder "
            "(homothety about the approach waypoint) to the top-K "
            "geometric candidates should give the planner access to "
            "gentle / strong pushes that the frozen library cannot "
            "express, and should convert late-stage stall collapses into "
            "crossings of the 0.90 band."
            % (off["failure_never_reached_090"], off["n_failure"],
               off["failure_reached_090_but_failed"], off["n_failure"],
               off["failure_mean_max_reward_last40"],
               100.0 * off["polish_win_rate_all"],
               100.0 * off["polish_win_rate_failures"])),
        falsifiable=(
            "If the fixed library's RESOLUTION is not load-bearing, all "
            "three dose arms must be null or harmful on a fresh paired "
            "blind set.  The negative result is equally publishable and "
            "is published regardless of sign."),
        load_bearing_variable=(
            "the SET / SCALE of candidate action sequences (generation), "
            "never intervened on in v3.22-v3.34, which changed added "
            "modules, pruning, planning depth, budget scheduling, "
            "second-layer coverage, evidence precision, perception "
            "smoothing/gating/representation, replan triggering, "
            "judge-compiled candidate constraints and internal "
            "world-model prediction fidelity -- always scoring the SAME "
            "three frozen families."),
        scope_correction_to_v332_v334=dict(
            kind="SCOPE / CAUSAL-PRIORITY correction, NOT a falsification "
                 "of any prior measurement",
            statement=(
                "v3.32 (terminal dwell), v3.33 (termination boundary "
                "conflict) and v3.34 (rollout fidelity) each measured a "
                "REAL effect, but over a SMALL slice of the loss: only "
                "%d/%d frozen-OFF blind failures ever reached the "
                "0.90 band.  The DOMINANT %d/%d failures never got "
                "there.  The earlier mechanisms are therefore "
                "structurally unable to address most of the loss."
                % (off["failure_reached_090_but_failed"],
                   off["n_failure"],
                   off["failure_never_reached_090"],
                   off["n_failure"])),
            prior_numbers_unchanged=True,
            prior_clauses_unchanged=True,
            prior_tiers_unchanged=True,
            prior_files_unchanged=True,
            note="v3.32/v3.33/v3.34 sections keep their numbers, "
                 "correction notes, four clauses, TIER verdicts, "
                 "specs, audits and archive entries verbatim.  The "
                 "v3.35 report adds an IN-PLACE [v3.35 范围更正] note "
                 "bounding causal priority, exactly as v3.33 corrected "
                 "v3.32 and v3.34 corrected v3.33."),
        frozen_before_any_evaluation_episode=True,
        frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        prior_v335_evaluation_results=len(prior),
        calibration_episodes_before_freeze=22,
        calibration_breakdown=dict(
            frozen_110_bit_identity=8,
            asr_off_bit_identity=8,
            three_dose_sanity_two_seeds_each=6,
            seeds=CAL,
            note="ALL 22 are on PERMANENTLY EXCLUDED seeds 52000..52007. "
                 "They produced NO arm choice and NO tuning decision. "
                 "The attribution and activation scripts themselves ran "
                 "ZERO episodes."),
        blocked_from_evaluation=CAL,
        declarer="scripts/207_write_v335_spec.py",
        motivation=(
            "User repeatedly asked to keep innovating because the "
            "deployable 45/60 = 75% is still far from the 90% teacher "
            "upper bound.  Twelve mechanism classes (v3.22-v3.34) were "
            "all boundary/negative on fresh paired blind sets.  v3.35 "
            "first measures WHERE the loss actually is with ZERO new "
            "episodes, then changes a load-bearing variable no prior "
            "round ever touched: the candidate action library itself."),
        runner=dict(
            frozen_source="scripts/110_pusht_lbx.py",
            frozen_sha256=cert["frozen_sha256"],
            derived="scripts/205_pusht_asr.py",
            derived_sha256=cert["derived_sha256"],
            n_substitutions=cert["n_substitutions"],
            off_mode_bit_identity=bit["BIT_IDENTITY"],
            off_mode_n_mismatch=bit["n_mismatch"],
            modes=["off", "fine", "ladder", "adapt"],
            topk=6,
            transform="homothety about the FIRST waypoint; approach point "
                      "fixed, stroke p1->p2 scaled, clipped to [0,512]",
            lambdas=dict(fine=0.45, mid=0.70, coarse=1.30),
            mode_ladders=dict(fine=[0.45], ladder=[0.45, 0.70, 1.30],
                              adapt="one lambda chosen from observable "
                                    "c_now: >=0.80 -> 0.45, >=0.55 -> "
                                    "0.70, else -> 1.30"),
            family_scope="only geometric candidates (j is None); demo "
                         "retrievals are NEVER modified",
            two_stage="stage 1 scores the frozen library verbatim; "
                      "stage 2 refines only its top-6 geometric "
                      "candidates; off mode skips stage 2 entirely",
            honesty=dict(training=False, privileged_state_read=False,
                         new_observation_channel=False,
                         reward_used_as_training_label=False,
                         success_judge_unchanged=True,
                         signal_source="vision-estimated T centroid st "
                                       "and observable scalar reward "
                                       "c_now, both ALREADY consumed by "
                                       "frozen 110")),
        activation_evidence=dict(
            all_modes_scored_extra_candidates=act[
                "all_modes_scored_extra_candidates"],
            all_three_modes_distinct=act["all_three_modes_distinct"],
            mean_max_reward_by_mode=act["mean_max_reward_by_mode"],
            note="v3.33 lesson: a selected arm that never fires is an "
                 "implementation placebo.  All three v3.35 dose arms "
                 "generated and scored extra scaled candidates on "
                 "excluded calibration seeds."),
        arms=dict(
            OFF_110=dict(mode="frozen 110 runner, no ASR"),
            **{k: dict(mode=ARM_MODE[k]) for k in ARM_ORDER}),
        design=dict(
            kind="two-stage prospective, paired, fresh seeds only",
            stage1_dev=dict(
                D1=[D1[0], D1[-1]], D2=[D2[0], D2[-1]],
                n_per_pool=40,
                arms=["OFF_110"] + ARM_ORDER,
                n_runs=8,
                selection_rule=(
                    "net = (succ(D1,arm)-succ(D1,OFF)) + "
                    "(succ(D2,arm)-succ(D2,OFF)); eligible = arms with "
                    "NO degradation in either pool; choose max net, ties "
                    "broken by frozen ARM_ORDER "
                    + repr(ARM_ORDER) +
                    "; if eligible is EMPTY choose max net anyway and set "
                    "no_nondegrading_arm=True, which HARD-CAPS the blind "
                    "verdict at TIER-3."),
                mandatory_activation_report=(
                    "Record asr.n_extra_scored and asr.n_wins for every "
                    "DEV arm.  If the SELECTED arm has n_extra_scored == 0 "
                    "on either pool it is reported as an implementation "
                    "placebo.  The tie-break rule MUST NOT be amended "
                    "after seeing activation counters (v3.33 "
                    "rule-integrity lesson) -- doing so would be "
                    "outcome-informed rule tampering.")),
            stage2_blind=dict(
                B1=[B1[0], B1[-1]], B2=[B2[0], B2[-1]],
                n_per_pool=40, n_paired=80,
                arms=["OFF_110", "one DEV-selected ASR arm"],
                tested_exactly_once=True,
                no_reseeding=True, no_optional_stopping=True),
            judge=dict(cov_th=0.90, hold_steps=5, max_steps=300, cam=96,
                       rule="hold = hold+1 if cov >= 0.90 else 0; "
                            "success if hold >= 5",
                       unchanged_from_frozen_main_comparison=True),
            clauses=dict(
                C1="pooled success improvement >= +4 of 80 paired seeds",
                C2="NO degradation in EITHER blind pool",
                C3="net gain >= +4 AND McNemar exact two-sided p < 0.05",
                C4="stratified paired bootstrap (B=10000, "
                   "seed=20261107) 95% CI lower bound > 0",
                verdict_map=dict(
                    all_four_no_cap="TIER-1 SUPPORT (4/4)",
                    all_four_with_cap="TIER-3 CAPPED (4/4, no DEV-"
                                      "nondegrading arm)",
                    one_to_three="TIER-3 BOUNDARY (k/4)",
                    zero="TIER-3 NEGATIVE (0/4)")),
            dev_hard_cap=(
                "If no DEV arm was non-degrading in both pools, the blind "
                "verdict is HARD-CAPPED at TIER-3 regardless of C1-C4."),
            mandatory_safety_endpoint=dict(
                name="official_success (environment is_success)",
                mandatory=True, descriptive_only=True,
                rule="If the PRIMARY judge improves in the pooled "
                     "comparison BUT official_success degrades in EITHER "
                     "pool, the verdict is HARD-CAPPED at "
                     "'TIER-3 METRIC ARTIFACT ONLY'.  Such a result may "
                     "ONLY be written as judge/termination-boundary "
                     "alignment, NEVER as PushT task-capability gain.",
                cannot_rescue_primary=True,
                never_changes_any_tier_upward=True),
            mandatory_publication=dict(
                publish_negative_or_boundary_result=True,
                no_confirmation_set_tuning=True,
                no_outcome_peeking=True,
                no_optional_stopping=True,
                no_post_hoc_arm_reselection=True,
                historical_main_numbers_frozen=True,
                note="The unique seventh-block confirmation result "
                     "17/20 vs 7/20, 4/4, Tier 1, v3.28 pooled 45/60 "
                     "and every earlier Tier are NEVER re-opened."),
            statistics=dict(
                wilson_95ci=True, mcnemar_exact_two_sided=True,
                stratified_paired_bootstrap_B=10000,
                bootstrap_seed=20261107,
                paired_success_bits=True, gained_lost_net=True)),
        seed_novelty=nv,
        protocol_deviation_disclosure=dict(
            prospective_new_blocks=(
                "This is another prospective fresh-block protocol "
                "extension in the series v3.28 CPE, v3.29 TSA, v3.30 AGP, "
                "v3.31 PPRS, v3.32 TIP, v3.33 JCAP, v3.34 RFC.  v3.21 "
                "declared no further confirmation blocks would be "
                "created; each extension is disclosed here and in the "
                "report.  The unique seventh-block confirmation result "
                "is never re-opened and no v3.35 result changes any Tier."),
            scope_correction=(
                "v3.35 bounds the CAUSAL PRIORITY of v3.32-v3.34 over the "
                "failure population using a ZERO-EPISODE attribution.  "
                "No frozen number, clause, verdict or file is modified."),
            calibration_scope=(
                "22 calibration/sanity episodes on permanently excluded "
                "seeds; zero prior v335 evaluation episodes; the "
                "attribution, bit-identity and activation scripts ran "
                "zero episodes.")),
        hash_scope=dict(
            note="spec_sha256 is a CONTENT self-certificate computed over "
                 "this dict (excluding spec_sha256) with sort_keys=True. "
                 "It is NOT the byte-level sha256 of the written file; "
                 "both are self-consistent and both are checked by the "
                 "audit."))
    payload = json.dumps(d, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    d["spec_sha256"] = sha256_bytes(payload)
    return d


def check():
    d = J(SPEC)
    s = d.pop("spec_sha256")
    payload = json.dumps(d, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    ok = sha256_bytes(payload) == s
    cert = J(DERIV_CERT)
    checks = [
        ("spec self-hash", ok),
        ("zero prior v335 evaluation results",
         d["prior_v335_evaluation_results"] == 0),
        ("frozen before any evaluation episode",
         d["frozen_before_any_evaluation_episode"] is True),
        ("derived runner sha matches",
         cert["derived_sha256"] == d["runner"]["derived_sha256"]),
        ("frozen 110 sha matches",
         cert["frozen_sha256"] == d["runner"]["frozen_sha256"]),
        ("bit identity", J(BIT)["BIT_IDENTITY"] is True),
        ("activation all modes fired",
         J(ACT)["all_modes_scored_extra_candidates"] is True),
        ("attribution exists", os.path.isfile(DIAG)),
        ("seed novelty clean", d["seed_novelty"]["clean"] is True),
    ]
    for k, v in checks:
        print(("OK  " if v else "FAIL"), k)
    if not all(v for _, v in checks):
        raise SystemExit("V335 SPEC CHECK FAILED")
    print("V335 SPEC CHECK PASS", len(checks), "/", len(checks),
          "spec_sha256", s)


def main():
    if "--check" in sys.argv:
        return check()
    assert not os.path.exists(SPEC), "spec already frozen; NEVER re-freeze"
    d = build()
    with open(SPEC, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("FROZEN", SPEC)
    print("frozen_at", d["frozen_at"])
    print("spec_sha256", d["spec_sha256"])
    print("file_sha256", file_sha(SPEC))
    print("seed novelty", "clean" if d["seed_novelty"]["clean"] else "FAILED",
          "scanned", d["seed_novelty"]["n_files_scanned"],
          "historical", d["seed_novelty"]["n_historical_declared_seeds"],
          "new", d["seed_novelty"]["n_new_seeds"])
    print("prior v335 evaluation results",
          d["prior_v335_evaluation_results"])
    print("calibration episodes", d["calibration_episodes_before_freeze"])


if __name__ == "__main__":
    main()
