"""Freeze the v3.34 RFC two-stage prospective pre-registration.

MUST run BEFORE any v334_D*.json / v334_B*.json evaluation episode exists.
All calibration / smoke / sanity episodes were already run on seeds
47000..47007, which are PERMANENTLY EXCLUDED from every evaluation pool.
"""
import glob
import hashlib
import json
import os
import re
import sys
import time

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v334_rfc_preregistration.json")
DERIV_CERT = os.path.join(PDIR, "v334_runner_derivation.json")
BIT = os.path.join(PDIR, "v334_bit_identity.json")
DIAG = os.path.join(PDIR, "v334_rfc_diagnosis.json")

CAL = list(range(47000, 47008))       # bit identity + diagnosis + sanity
D1 = list(range(48000, 48040))
D2 = list(range(49000, 49040))
B1 = list(range(50000, 50040))
B2 = list(range(51000, 51040))
NEW_SEEDS = CAL + D1 + D2 + B1 + B2

ARM_ORDER = ["RFC_GAIN", "RFC_CLIFF", "RFC_FULL"]
ARM_MODE = dict(RFC_GAIN="gain", RFC_CLIFF="cliff", RFC_FULL="full")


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
        if "v334" in os.path.basename(rel):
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
        exclusions=["every file whose basename contains 'v334' (this "
                    "version's declarers/products)"],
        overlap=overlap,
        clean=(len(overlap) == 0))


def prior_results():
    return sorted(glob.glob(os.path.join(PDIR, "v334_D*.json")) +
                  glob.glob(os.path.join(PDIR, "v334_B*.json")))


def build():
    cert, bit, diag = J(DERIV_CERT), J(BIT), J(DIAG)
    nv = novelty_scan(NEW_SEEDS)
    assert nv["clean"], "seed novelty FAILED: %s" % nv["overlap"]
    prior = prior_results()
    assert len(prior) == 0, "prior v334 evaluation results EXIST: %s" % prior
    assert bit["BIT_IDENTITY"] is True, "off-mode bit identity FAILED"
    assert cert["n_substitutions"] == 9

    d = dict(
        version="v3.34",
        mechanism="RFC - Rollout Fidelity Calibration",
        hypothesis=(
            "The frozen planner scores every candidate on a 9-D feature "
            "vector whose dimensions 0,1,5,7,8 come from the INTERNAL "
            "exact-branch rollout.  A zero-episode, per-segment "
            "measurement on 97 comparable complete chunks shows that "
            "rollout is systematically OPTIMISTIC: mean predicted gain "
            "0.1087 vs mean realised gain 0.0857 (21.2% over-prediction, "
            "bias -0.0230, only 29.9% of chunks exceed their prediction). "
            "Shrinking the predicted reward curve by an ONLINE-estimated "
            "gain ratio before scoring should make candidate ranking "
            "consistent with what the environment actually delivers."),
        falsifiable=(
            "If rollout optimism is not load-bearing for candidate "
            "ordering, all three dose arms must be null or harmful on a "
            "fresh paired blind set.  The negative result is equally "
            "publishable and is published regardless of sign."),
        load_bearing_variable=(
            "INTERNAL WORLD-MODEL (branch rollout) reward-prediction "
            "fidelity -- never intervened on in v3.22-v3.33, which "
            "changed added modules, pruning, planning depth, budget "
            "scheduling, second-layer coverage, evidence precision, "
            "perception smoothing/gating/representation, replan "
            "triggering and judge-compiled candidate constraints."),
        correction_to_v333_interpretation=dict(
            v333_claim="the exact-branch rollout under-predicts coverage "
                       "at the terminal boundary",
            v334_direct_measurement=dict(
                n_complete_comparable_chunks=diag["segment_totals"]["n_complete"],
                mean_pred_gain=diag["v333_claim_test"]["mean_pred_gain"],
                mean_real_gain=diag["v333_claim_test"]["mean_real_gain"],
                complete_mean_bias=diag["v333_claim_test"]["complete_mean_bias"],
                truncated_mean_bias=diag["v333_claim_test"]["truncated_mean_bias"],
                relative_over_prediction=diag["v333_claim_test"][
                    "relative_over_prediction"],
                measured_direction=diag["v333_claim_test"]["measured_direction"]),
            verdict="FALSIFIED AND SIGN REVERSED: the rollout OVER-predicts "
                    "chunk-level gain.  Truncated chunks are also negative, "
                    "so truncation does not manufacture the effect.  "
                    "v3.33's term_trigger==0 therefore reflects WHERE "
                    "termination occurs (park/hold tail, not inside a "
                    "scored 16-step chunk), not a conservative model.",
            scope_limit=diag["terminal_boundary"]["caveat"],
            historical_files_untouched=True,
            note="v3.33 numbers, four clauses, verdict TIER-3 BOUNDARY "
                 "(1/4), spec, audit and archive are NOT modified.  Only "
                 "the causal interpretation is corrected IN PLACE in the "
                 "v3.34 report section, exactly as v3.33 corrected v3.32."),
        frozen_before_any_evaluation_episode=True,
        frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        prior_v334_evaluation_results=len(prior),
        calibration_episodes_before_freeze=19,
        calibration_breakdown=dict(
            frozen_110_bit_identity=8,
            rfc_off_bit_identity_and_diagnosis=8,
            three_dose_sanity_single_seed=3,
            seeds=CAL,
            note="ALL 19 are on PERMANENTLY EXCLUDED seeds 47000..47007. "
                 "They produced NO arm choice and NO tuning decision. "
                 "The diagnosis script itself ran ZERO episodes."),
        blocked_from_evaluation=CAL,
        declarer="scripts/197_write_v334_spec.py",
        motivation=(
            "User repeatedly asked to keep innovating because the "
            "deployable 45/60 = 75% is still far from the 90% teacher "
            "upper bound.  Eleven mechanism classes (v3.22-v3.33) were "
            "all boundary/negative on fresh paired blind sets.  v3.33 "
            "left one causal claim unverified by direct measurement; "
            "v3.34 measures it first, then intervenes on the newly "
            "identified load-bearing variable."),
        runner=dict(
            frozen_source="scripts/110_pusht_lbx.py",
            frozen_sha256=cert["frozen_sha256"],
            derived="scripts/195_pusht_rfc.py",
            derived_sha256=cert["derived_sha256"],
            n_substitutions=cert["n_substitutions"],
            off_mode_bit_identity=bit["BIT_IDENTITY"],
            off_mode_n_mismatch=bit["n_mismatch"],
            modes=["off", "gain", "cliff", "full"],
            beta=0.30, rho_clip=[0.60, 1.80], gain_floor=0.005,
            rho_start=1.0,
            comparable_segments_only="ONLY complete committed chunks "
                                     "(len(cur_rs) >= exec_steps) update rho",
            calibrated_dims=dict(gain=[0, 1], cliff=[5, 7, 8],
                                 full=[0, 1, 5, 7, 8]),
            honesty=dict(training=False, privileged_state_read=False,
                         new_observation_channel=False,
                         reward_used_as_training_label=False,
                         success_judge_unchanged=True,
                         signal_source="scalar reward curve ALREADY "
                                       "consumed by frozen 110 flush()")),
        arms=dict(
            OFF_110=dict(mode="frozen 110 runner, no RFC"),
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
                    "Record rfc.n_updates for every DEV arm.  If the "
                    "SELECTED arm has n_updates == 0 on either pool it is "
                    "reported as an implementation placebo.  The "
                    "tie-break rule MUST NOT be amended after seeing "
                    "activation counters (v3.33 rule-integrity lesson) -- "
                    "doing so would be outcome-informed rule tampering.")),
            stage2_blind=dict(
                B1=[B1[0], B1[-1]], B2=[B2[0], B2[-1]],
                n_per_pool=40, n_paired=80,
                arms=["OFF_110", "one DEV-selected RFC arm"],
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
                "This is the SIXTH prospective fresh-block protocol "
                "extension (after v3.28 CPE, v3.29 TSA, v3.30 AGP, "
                "v3.31 PPRS, v3.32 TIP, v3.33 JCAP).  v3.21 declared "
                "no further confirmation blocks would be created; each "
                "extension is disclosed here and in the report.  The "
                "unique seventh-block confirmation result is never "
                "re-opened and no v3.34 result changes any Tier."),
            interpretation_correction=(
                "v3.34 corrects v3.33's causal interpretation using a "
                "zero-episode direct measurement.  No frozen number, "
                "clause, verdict or file is modified."),
            calibration_scope=(
                "19 calibration/sanity episodes on permanently excluded "
                "seeds; zero prior v334 evaluation episodes; the "
                "diagnosis script ran zero episodes."),
            terminal_boundary_not_determinable=diag[
                "terminal_boundary"]["caveat"]),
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
        ("zero prior v334 evaluation results",
         d["prior_v334_evaluation_results"] == 0),
        ("frozen before any evaluation episode",
         d["frozen_before_any_evaluation_episode"] is True),
        ("derived runner sha matches",
         cert["derived_sha256"] == d["runner"]["derived_sha256"]),
        ("frozen 110 sha matches",
         cert["frozen_sha256"] == d["runner"]["frozen_sha256"]),
        ("bit identity", J(BIT)["BIT_IDENTITY"] is True),
        ("diagnosis exists", os.path.isfile(DIAG)),
        ("seed novelty clean", d["seed_novelty"]["clean"] is True),
    ]
    for k, v in checks:
        print(("OK  " if v else "FAIL"), k)
    if not all(v for _, v in checks):
        raise SystemExit("V334 SPEC CHECK FAILED")
    print("V334 SPEC CHECK PASS", len(checks), "/", len(checks),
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
    print("prior v334 evaluation results",
          d["prior_v334_evaluation_results"])
    print("calibration episodes", d["calibration_episodes_before_freeze"])


if __name__ == "__main__":
    main()
