#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""218 - freeze the v3.36 PAM two-stage preregistration.

Everything below is written BEFORE a single v3.36 evaluation episode exists.
The only episodes so far are 22 calibration/sanity runs on PERMANENTLY
EXCLUDED seeds 57000..57007; they produced NO arm choice and NO tuning
decision.  --check re-verifies the frozen file without rewriting it.
"""
import os, sys, json, glob, re, time, hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v336_pam_preregistration.json")

CAL = list(range(57000, 57008))
D1 = list(range(58000, 58040))
D2 = list(range(59000, 59040))
B1 = list(range(60000, 60040))
B2 = list(range(61000, 61040))
NEW = CAL + D1 + D2 + B1 + B2

# v3.36 declarers must be excluded from the historical seed scan.
DECLARERS = ("214_", "215_", "216_", "217_", "218_", "run_v336_")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def novelty_scan(new_seeds):
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used, declarations, scanned = set(), [], 0
    for f in files:
        base = os.path.basename(f)
        if "v336" in base or base.startswith(DECLARERS):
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
                r'holdout_seeds|pools|CAL_SEEDS|D1|D2|B1|B2)"\s*:\s*'
                r'\[([^\]]{0,6000})\]', t):
            for x in re.findall(r"\d{4,6}", m.group(1)):
                used.add(int(x))
        for m in re.finditer(
                r"range\(\s*(\d{4,6})\s*,\s*(\d{4,6})\s*\)", t):
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < b - a <= 200:
                used.update(range(a, b))
                declarations.append(dict(file=os.path.relpath(f, ROOT),
                                         kind="range", lo=a, hi=b))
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
        exclusions=["every file whose basename contains 'v336'",
                    "every v3.36 declarer script (214-218, run_v336_*)",
                    "reason: they DECLARE the new blocks, not historical use"],
        overlap=overlap, clean=(len(overlap) == 0))


def prior_results():
    return sorted(glob.glob(os.path.join(PDIR, "v336_D*.json")) +
                  glob.glob(os.path.join(PDIR, "v336_B*.json")))


def build():
    diag = J(os.path.join(PDIR, "v336_judge_conflict_diag.json"))
    der = J(os.path.join(PDIR, "v336_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v336_bit_identity.json"))
    act = J(os.path.join(PDIR, "v336_activation.json"))
    prior = prior_results()
    nv = novelty_scan(NEW)
    assert nv["clean"], "seed novelty FAILED: %s" % nv["overlap"][:10]
    assert not prior, "prior v336 evaluation results exist: %s" % prior
    assert bit["bit_identity"] and act["activation_is_real"]

    d = dict(
        version="v3.36",
        mechanism=("PAM - Persistent Action Memory: cross-replan warm-start "
                   "of the candidate-GENERATION distribution, gated to act "
                   "only below observable reward 0.85"),
        hypothesis=(
            "The ZERO-EPISODE v3.36 judge-conflict decomposition shows that "
            "%d of the %d v3.35 gained seeds were REAL REACHABILITY GAINS "
            "(OFF never reached reward 0.90) while only %d were termination "
            "boundary conversions; the 3->1 official_success drop is fully "
            "accounted for by the boundary subclass, and the two judges are "
            "mutually exclusive inside one episode.  The dominant loss is "
            "late-stage stall / limit-cycle collapse in episodes that never "
            "enter the band.  The frozen CEM polish restarts from a ZERO mean "
            "at every replan even though it wins 72.7%% of plans; carrying a "
            "decaying, reward-validated perturbation memory ACROSS replans "
            "should convert some of those stalls into first-ever band "
            "entries, WITHOUT ever acting near the termination boundary."
        ) % (diag["pooled"]["real_reachability_gains"],
             diag["pooled"]["gained"],
             diag["pooled"]["boundary_conversions"]),
        falsifiable=(
            "If cross-replan memory is not load-bearing, all three dose arms "
            "must be null or harmful on a fresh paired blind set.  A positive "
            "project-judge result that degrades official_success is a METRIC "
            "ARTIFACT by construction (C5) and will be published as such."),
        load_bearing_variable=(
            "the TEMPORAL STRUCTURE of candidate generation (memory of the "
            "CEM proposal distribution across replanning steps). v3.22-v3.34 "
            "changed scoring / perception / replanning / prediction; v3.35 "
            "changed the STATIC scale of one primitive family; no prior "
            "version ever gave the generator memory."),
        scope_of_v335=(
            "v3.35 remains exactly TIER-3 METRIC ARTIFACT ONLY (3/4). This "
            "version does NOT re-open, re-score, reinterpret or amend any "
            "v3.35 number, clause, verdict, spec or file. The decomposition "
            "is a NEW zero-episode attribution that bounds the INTERPRETATION "
            "of the cap, not the cap itself."),
        frozen_before_any_evaluation_episode=True,
        frozen_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
        prior_v336_evaluation_results=len(prior),
        calibration_episodes_before_freeze=22,
        calibration_breakdown=dict(
            frozen_110_bit_identity=8, pam_off_bit_identity=8,
            three_dose_sanity_two_seeds_each=6,
            seeds=CAL, permanently_excluded=True,
            note=("ALL 22 on 57000..57007. Produced NO arm choice and NO "
                  "tuning decision. The first certificate run asserted a "
                  "gate-closed COUNTER > 0 and failed (observed 0 because "
                  "the frozen runner parks a hold queue at r>=0.90 and "
                  "breaks at hold>=5, so almost no new plan occurs at high "
                  "reward). The certificate was corrected BEFORE this "
                  "freeze to verify the gate STRUCTURE in derived source "
                  "instead; both log lines remain in logs/v336_cal_run.log "
                  "and no calibration JSON was rewritten.")),
        blocked_from_evaluation=CAL,
        declarer="scripts/218_write_v336_spec.py",
        runner=dict(
            frozen_source="scripts/110_pusht_lbx.py",
            frozen_sha256=der["frozen_sha256"],
            derived="scripts/216_pusht_pam.py",
            derived_sha256=der["derived_sha256"],
            n_substitutions=der["n_substitutions"],
            off_mode_bit_identity=bit["bit_identity"],
            off_mode_n_mismatch=bit["mismatch_count"],
            activation_is_real=act["activation_is_real"],
            modes=["off", "low", "mid", "high"],
            betas=dict(low=0.20, mid=0.50, high=0.80),
            gate_reward=0.85, eps=0.002, patience=8, decay=0.80,
            transform=("CEM proposal mean mu0 = EMA of the last "
                       "reward-validated polish delta; acceptance requires "
                       "an OBSERVED reward improvement over c_now; decay on "
                       "8-step non-improvement; mu0 is strictly None when "
                       "c_now >= 0.85"),
            honesty=dict(training=False, privileged_state_read=False,
                         new_observation_channel=False,
                         reward_used_as_training_label=False,
                         success_judge_unchanged=True,
                         signal_source=("observable scalar reward (already "
                                        "consumed by frozen 110) as an "
                                        "ACCEPTANCE/GATING signal, and the "
                                        "polish delta the frozen CEM already "
                                        "computes; no label, no learning "
                                        "weights fitted from outcomes"))),
        arms=dict(
            OFF_110=dict(mode="frozen 110 runner, no PAM"),
            PAM_LOW=dict(mode="low", beta=0.20),
            PAM_MID=dict(mode="mid", beta=0.50),
            PAM_HIGH=dict(mode="high", beta=0.80)),
        design=dict(
            kind="two-stage prospective, paired, fresh seeds only",
            stage1_dev=dict(
                D1=[58000, 58039], D2=[59000, 59039], n_per_pool=40,
                arms=["OFF_110", "PAM_LOW", "PAM_MID", "PAM_HIGH"],
                n_runs=8,
                selection_rule=(
                    "net = (succ(D1,arm)-succ(D1,OFF)) + "
                    "(succ(D2,arm)-succ(D2,OFF)); eligible = arms with NO "
                    "degradation in either pool; choose max net, ties broken "
                    "by frozen ARM_ORDER ['PAM_LOW','PAM_MID','PAM_HIGH']; "
                    "if eligible is EMPTY choose max net anyway and set "
                    "no_nondegrading_arm=True, which HARD-CAPS the blind "
                    "verdict at TIER-3."),
                mandatory_activation_report=(
                    "Record pam.n_activations, pam.n_updates and "
                    "pam.n_gate_closes for every DEV arm. If the SELECTED "
                    "arm has n_updates == 0 on either pool it is reported "
                    "as an implementation placebo. The tie-break rule MUST "
                    "NOT be amended after seeing activation counters.")),
            stage2_blind=dict(
                B1=[60000, 60039], B2=[61000, 61039], n_per_pool=40,
                n_paired=80,
                arms=["OFF_110", "one DEV-selected PAM arm"],
                tested_exactly_once=True, no_reseeding=True,
                no_optional_stopping=True),
            judge=dict(cov_th=0.90, hold_steps=5, max_steps=300, cam=96,
                       rule="hold = hold+1 if cov >= 0.90 else 0; "
                            "success if hold >= 5",
                       unchanged_from_frozen_main_comparison=True),
            clauses=dict(
                C1="pooled success improvement >= +4 of 80 paired seeds",
                C2="NO degradation in EITHER blind pool",
                C3="net gain >= +4 AND McNemar exact two-sided p < 0.05",
                C4=("stratified paired bootstrap (B=10000, seed=20261107) "
                    "95% CI lower bound > 0"),
                C5=("DUAL-JUDGE PARETO (new in v3.36): environment "
                    "official_success must NOT degrade in EITHER blind pool "
                    "(asr_off >= off_off per pool). A project-judge gain "
                    "without C5 is a metric artifact, not capability."),
                verdict_map=dict(
                    all_four_and_C5_no_cap="TIER-2 PROSPECTIVE SUPPORT (5/5)",
                    all_four_but_C5_fails="TIER-3 METRIC ARTIFACT ONLY (4/4)",
                    all_four_with_dev_cap="TIER-3 CAPPED (4/4)",
                    one_to_three_of_four="TIER-3 BOUNDARY (k/4)",
                    zero_of_four="TIER-3 NEGATIVE (0/4)"),
                tier_note=("TIER-2 PROSPECTIVE SUPPORT is the HIGHEST "
                           "possible verdict of this block. The unique "
                           "seventh-block confirmation 17/20 vs 7/20, 4/4, "
                           "TIER-1 is NEVER re-opened, re-ranked or "
                           "replaced by any prospective extension.")),
            dev_hard_cap=("If no DEV arm was non-degrading in both pools, "
                          "the blind verdict is HARD-CAPPED at TIER-3 "
                          "regardless of C1-C5."),
            mandatory_safety_endpoint=dict(
                name="official_success (environment is_success)",
                mandatory=True, descriptive_only_for_primary=False,
                rule=("Reported per pool and pooled; also a HARD CLAUSE C5. "
                      "Cannot rescue a failed primary endpoint."),
                cannot_rescue_primary=True),
            mechanism_secondary_endpoints=dict(
                gained_seed_decomposition=(
                    "Same zero-episode decomposition as 214: count gained "
                    "seeds that were REAL_REACHABILITY_GAIN, DWELL_RESCUE "
                    "or BOUNDARY_CONVERSION under OFF."),
                activation=("per-pool pam.n_activations / n_updates / "
                            "n_gate_closes / mu_norm; DESCRIPTIVE, never "
                            "changes any clause or Tier"),
                note=("If PAM is structurally inactive at high reward, "
                      "BOUNDARY_CONVERSION gains should be rare; this is a "
                      "pre-registered mechanism-consistency readout.")),
            mandatory_publication=dict(
                publish_negative_or_boundary_result=True,
                no_confirmation_set_tuning=True, no_outcome_peeking=True,
                no_optional_stopping=True, no_post_hoc_arm_reselection=True,
                historical_main_numbers_frozen=True,
                note=("seventh block 17/20 vs 7/20, 4/4, TIER-1; v3.28 "
                      "pooled 45/60; v3.35 3/4 METRIC ARTIFACT ONLY - "
                      "all unchanged.")),
            statistics=dict(
                wilson_95ci=True, mcnemar_exact_two_sided=True,
                stratified_paired_bootstrap_B=10000,
                bootstrap_seed=20261107, paired_success_bits=True,
                gained_lost_net=True)),
        seed_novelty=nv,
        protocol_deviation_disclosure=dict(
            prospective_new_blocks=(
                "Eighth prospective fresh-block extension after v3.28 CPE, "
                "v3.29 TSA, v3.30 AGP, v3.31 PPRS, v3.32 TIP, v3.33 JCAP, "
                "v3.34 RFC, v3.35 ASR. v3.21 declared no further "
                "confirmation blocks would be created; each extension is "
                "disclosed here and in the report. The unique seventh-block "
                "confirmation is never re-opened."),
            judge_conflict=(
                "C5 is introduced because v3.35 proved the project judge "
                "and the environment judge can trade off. Adding C5 is a "
                "STRICTER, pre-declared rule, not a relaxation."),
            calibration_scope=("22 calibration/sanity episodes on "
                               "permanently excluded seeds; zero prior "
                               "v336 evaluation episodes.")),
        hash_scope=dict(
            note=("spec_sha256 is a CONTENT self-certificate computed over "
                  "this dict (excluding spec_sha256) with sort_keys=True; "
                  "the byte-level file sha is checked separately by the "
                  "verdict and audit.")))
    d["spec_sha256"] = sha_text(json.dumps(
        d, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
    return d


def check():
    d = J(SPEC)
    body = {k: v for k, v in d.items() if k != "spec_sha256"}
    h = sha_text(json.dumps(body, sort_keys=True, ensure_ascii=False,
                            separators=(",", ":")))
    # CORRECTED pre-freeze ordering test (v3.36, BEFORE any blind episode):
    # prior_v336_evaluation_results is a claim about the FREEZE INSTANT, not
    # about the current filesystem.  After Stage-1 DEV the D*.json files MUST
    # exist.  What has to be proved is that the spec FILE predates EVERY
    # evaluation result file, and that its content self-certificate is intact.
    results = sorted(glob.glob(os.path.join(PDIR, "v336_D*.json")) +
                     glob.glob(os.path.join(PDIR, "v336_B*.json")))
    mt = os.path.getmtime(SPEC)
    ordering_ok = all(os.path.getmtime(p) > mt for p in results)
    ok = (h == d["spec_sha256"]
          and d["prior_v336_evaluation_results"] == 0
          and d["seed_novelty"]["clean"]
          and d["frozen_before_any_evaluation_episode"]
          and d["runner"]["off_mode_bit_identity"]
          and d["runner"]["activation_is_real"]
          and ordering_ok)
    print("V336 SPEC CHECK %s | sha=%s prior_at_freeze=%d novelty=%s "
          "ordering=%s n_results=%d" %
          ("PASS" if ok else "FAIL", h[:12],
           d["prior_v336_evaluation_results"], d["seed_novelty"]["clean"],
           ordering_ok, len(results)))
    return 0 if ok else 1


def main():
    if "--check" in sys.argv:
        return check()
    assert not os.path.exists(SPEC), "spec already frozen; NEVER rewrite"
    d = build()
    with open(SPEC, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("=== V336 PREREGISTRATION FROZEN (0 evaluation episodes) ===")
    print("at", d["frozen_at"], "spec_sha256", d["spec_sha256"][:16])
    print("seed novelty clean=%s scanned=%d historical=%d new=%d" %
          (d["seed_novelty"]["clean"],
           d["seed_novelty"]["n_files_scanned"],
           d["seed_novelty"]["n_historical_declared_seeds"],
           d["seed_novelty"]["n_new_seeds"]))
    print("C1-C4 + C5 dual-judge Pareto; max verdict TIER-2 PROSPECTIVE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
