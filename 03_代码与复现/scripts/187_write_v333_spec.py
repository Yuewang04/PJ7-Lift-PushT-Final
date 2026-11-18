#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""187 - v3.33 JCAP: ZERO-evaluation-episode two-stage pre-registration.

WHY THIS IS A NEW MECHANISM CLASS, NOT AN ELEVENTH ABLATION
-----------------------------------------------------------
v3.22..v3.32 intervened on perception, planning, execution and evidence.
NONE ever touched the CANDIDATE FEASIBILITY SET with respect to the JUDGE.
Zero-episode diagnosis (v333_overshoot_diagnosis.json) found that the
environment terminates at reward == 1.0 (coverage > 0.95) while the frozen
project judge needs reward >= 0.90 HELD for 5 consecutive steps.  A single
over-accurate push therefore terminates before hold can fill: the env says
is_success=True, the project says success=False (13/480 frozen episodes).
JCAP compiles the judge into the planner: before executing a committed
chunk, use the frozen runner's OWN exact-branch model rollout to reject
predicted reward curves that would terminate, and minimally perturb the
chunk so coverage dwells in [0.90, 1.0).

HONESTY GUARDRAIL (the most important clause in this spec)
----------------------------------------------------------
Avoiding the termination boundary can RAISE the frozen project judge while
LOWERING the environment's own official is_success.  That is JUDGE ALIGNMENT,
NOT improved physical task completion.  official_success is therefore frozen
as a mandatory secondary safety endpoint, and ANY primary-only gain that
degrades it is HARD-CAPPED at "TIER-3 METRIC ARTIFACT ONLY" and must never
be reported as a capability gain.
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
SPEC = os.path.join(PDIR, "v333_jcap_preregistration.json")
DIAG = os.path.join(PDIR, "v333_overshoot_diagnosis.json")
DERIV = os.path.join(PDIR, "v333_runner_derivation.json")
BIT = os.path.join(PDIR, "v333_bit_identity.json")
SMOKE_A = os.path.join(PDIR, "v333_smoke_off110.json")
SMOKE_B = os.path.join(PDIR, "v333_smoke_jcapoff.json")

SMOKE_SEEDS = list(range(42000, 42004))    # bit identity, permanently excluded
D1 = list(range(43000, 43040))
D2 = list(range(44000, 44040))
B1 = list(range(45000, 45040))
B2 = list(range(46000, 46040))
NEW_SEEDS = SMOKE_SEEDS + D1 + D2 + B1 + B2

ARMS = {
    "JCAP_TERM": dict(mode="term",
                      note="cut exactly at the first predicted reward >= 1.0; "
                           "repeat the last safe committed target thereafter"),
    "JCAP_COMPILE": dict(mode="compile",
                         note="search the LATEST cut whose projected curve "
                              "literally satisfies the frozen judge (never "
                              "terminates AND hold reaches 5 inside the "
                              "chunk); least-perturbing feasible projection"),
    "JCAP_EARLY": dict(mode="early",
                       note="cut at the first predicted in-band step; most "
                            "aggressive dose"),
}
ARM_ORDER = list(ARMS.keys())


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def J(p):
    return json.load(open(p, encoding="utf-8"))


def novelty_scan(new_seeds):
    """Parsed, not raw-string, reconstruction of ALL historically DECLARED
    environment seeds.  Excludes this version's declarers/products."""
    pats = ["scripts/*.py", "scripts/*.sh", "06_pusht/*.json",
            "05_report/*.md", "05_report/*.json", "04_eval/*.json",
            "99_legacy/*.json"]
    files = [f for p in pats for f in glob.glob(os.path.join(ROOT, p))]
    used = set()
    declarations = []
    scanned = 0
    for f in files:
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if "v333" in os.path.basename(rel):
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
        exclusions=["every file whose basename contains 'v333' "
                    "(declarers / calibration / products of this version)"],
        overlap=overlap, clean=(len(overlap) == 0),
        note="Raw substring hits on floats, bootstrap seeds and unrelated "
             "constants are NOT seed collisions.")


def bit_identity():
    c = J(BIT)
    a, b = J(SMOKE_A), J(SMOKE_B)
    ra, rb = a["rows"], b["rows"]
    strip = lambda r: {k: v for k, v in r.items() if k != "jcap"}
    ok = (bool(c["bit_identity"]) and len(ra) == len(rb) == len(SMOKE_SEEDS)
          and all(x["seed"] == y["seed"] and strip(x) == strip(y)
                  for x, y in zip(ra, rb)))
    return dict(ok=bool(ok), n=len(ra), seeds=SMOKE_SEEDS,
                criterion="ALL per-episode fields except the diagnostic "
                          "'jcap' dict must match, including the FULL reward "
                          "curve",
                off110_sha=sha(SMOKE_A), jcapoff_sha=sha(SMOKE_B),
                certificate_sha=sha(BIT))


def build():
    nv = novelty_scan(NEW_SEEDS)
    assert nv["clean"], "seed novelty FAILED: %s" % nv["overlap"]
    bi = bit_identity()
    assert bi["ok"], "mode=off bit identity FAILED"
    dg, dv = J(DIAG), J(DERIV)
    assert dg["episodes_run_by_this_script"] == 0
    assert dv["episodes_run_by_this_script"] == 0
    assert dg["environment_termination"]["source_evidence"].get(
        "read_as_text") is True, "environment source evidence is missing"

    prior = sorted(glob.glob(os.path.join(PDIR, "v333_D*.json")) +
                   glob.glob(os.path.join(PDIR, "v333_B*.json")))
    assert not prior, "prior v3.33 evaluation results exist: %s" % prior

    payload = dict(
        version="v3.33",
        mechanism="JCAP (Judge-Compiled Action Projection): pre-emptive "
                  "dwell anchor; compile the frozen success criterion into "
                  "the planner's candidate feasibility constraint",
        hypothesis="The frozen judge and the environment termination rule "
                   "conflict, so a planner that predicts and avoids the "
                   "termination boundary converts official_success=True / "
                   "success=False episodes into project-judge successes on "
                   "fresh paired seeds",
        falsifiable=True,
        load_bearing_variable="candidate feasibility constraint versus the "
                              "judge (NEVER intervened in v3.22-v3.32)",
        frozen_before_any_evaluation_episode=True,
        frozen_at=datetime.datetime.now().isoformat(),
        prior_v333_evaluation_results=len(prior),
        calibration_episodes_before_freeze=15,
        calibration_breakdown=dict(
            bit_identity="2 runners x 4 blocked seeds = 8 episodes",
            mode_crash_check="3 modes x 1 blocked seed = 3 episodes",
            activation_check="compile x 4 blocked seeds = 4 episodes",
            all_on_permanently_excluded_seed_42000_to_42003=True,
            no_evaluation_data=True, no_tuning_decision=True),
        blocked_from_evaluation=SMOKE_SEEDS,
        spec_supersedes=(
            "A first spec was frozen earlier the same evening against the "
            "FIRST derived runner, whose trigger fired only when the model "
            "predicted termination. That implementation was NARROWER than "
            "the mechanism described in this spec (the committed chunk's "
            "predicted curve must satisfy the compiled judge, including the "
            "case where the model under-predicts termination). The runner "
            "was corrected and the spec RE-FROZEN BEFORE ANY evaluation "
            "episode existed; no v3.33 D*/B* result file existed at either "
            "freeze. Only calibration episodes on permanently-excluded "
            "seeds 42000-42003 had been run. Disclosed in full."),
        declarer=dict(script="scripts/187_write_v333_spec.py",
                      episodes_run_by_this_script=0),
        motivation=dict(
            diagnosis_sha256=sha(DIAG),
            n_frozen_episodes_examined=dg["aggregates"]["n_episodes"],
            n_official_true_success_false=dg["aggregates"][
                "n_official_true_success_false"],
            n_never_entered_failures=dg["aggregates"][
                "n_never_entered_failures"],
            environment_source=dg["environment_termination"][
                "source_evidence"],
            structural_conflict=dg["structural_conflict"],
            correction_to_v332_interpretation=dg[
                "correction_to_v332_interpretation"],
            judge_pathology_note=dg["judge_pathology_note"],
            interpretive_caveat=dg["interpretive_caveat"],
            no_change_to_any_historical_number=True,
            note="The 11th mechanism class. v3.27-v3.32 produced six "
                 "consecutive boundary/negative results; this round changes "
                 "the load-bearing variable instead of adding another "
                 "inference-time module."),
        runner=dict(
            derivation_sha256=sha(DERIV),
            frozen_source_sha256=dv["frozen_sha256"],
            derived_sha256=dv["derived_sha256"],
            n_substitutions=dv["n_substitutions"],
            mode_off_control_path=dv["mode_off_control_path"],
            bit_identity=bi,
            no_privileged_state=True, no_training=True,
            no_reward_label=True, no_new_observation_channel=True,
            judge_unchanged=True, evaluator_unchanged=True,
            substitution=dv["substitute_primitive"],
            fallback=dv.get("official_success_safety_endpoint")),
        arms=ARMS,
        design=dict(
            two_stage=True,
            stage1_dev=dict(
                pools=dict(D1=D1, D2=D2), n_per_pool=40,
                arms_each_pool=["OFF_110"] + ARM_ORDER,
                note="OFF_110 is the FROZEN 110 runner; 8 real 40-seed "
                     "runs total. No statistics are computed in the runner."),
            selection_rule=dict(
                statistic="net = (succ(D1,arm)-succ(D1,OFF_110)) + "
                          "(succ(D2,arm)-succ(D2,OFF_110))",
                eligible="arm must not degrade EITHER pool vs OFF_110",
                choose="among eligible, max net; ties by arm order %s"
                       % ARM_ORDER,
                if_no_eligible="choose max net anyway, set "
                               "no_nondegrading_arm=True and HARD-CAP the "
                               "blind verdict at TIER-3",
                frozen_before_stage2=True, no_outcome_peeking=True),
            stage2_blind=dict(
                pools=dict(B1=B1, B2=B2), n_per_pool=40,
                arms=["OFF_110", "<the single DEV-selected arm>"],
                paired=True, runs_once=True, no_reopening=True),
            judge=dict(COV_TH=0.90, HOLD_STEPS=5, MAX_STEPS=300, CAM=96,
                       hold_rule="hold = hold+1 if cov>=0.90 else 0; "
                                 "success iff hold>=5",
                       unchanged_from_v321=True),
            statistics=dict(wilson_95=True, mcnemar_exact_two_sided=True,
                            stratified_paired_bootstrap_B=10000,
                            bootstrap_seed=20261107),
            hard_clauses={
                "C1": "n_success(JCAP,B1+B2) >= n_success(OFF,B1+B2) + 4",
                "C2": "JCAP >= OFF in B1 AND in B2",
                "C3": "(gained-lost) >= 4 AND McNemar exact two-sided "
                      "p < 0.05",
                "C4": "stratified paired bootstrap 95% CI lower bound > 0"},
            safety_endpoint=dict(
                name="official_success (environment is_success)",
                mandatory=True, descriptive_only=True,
                rule="Report per-pool and pooled official_success for OFF "
                     "and JCAP. If the PRIMARY judge improves in the pooled "
                     "comparison BUT official_success degrades in EITHER "
                     "pool, the verdict is HARD-CAPPED at "
                     "'TIER-3 METRIC ARTIFACT ONLY' regardless of C1-C4, "
                     "and the result must be described as judge/termination "
                     "alignment, NOT as improved PushT task completion.",
                cannot_rescue_primary=True,
                never_changes_any_tier_upward=True),
            verdict_map=dict(
                all4_no_cap="TIER-1 SUPPORT (4/4)",
                all4_with_cap="TIER-3 CAPPED (4/4, no DEV-nondegrading arm)",
                all4_but_official_degrades="TIER-3 METRIC ARTIFACT ONLY",
                partial="TIER-3 BOUNDARY (k/4, 1<=k<=3)",
                zero="TIER-3 NEGATIVE (0/4)"),
            publication=dict(mandatory=True,
                             negative_results_published=True,
                             no_optional_stopping=True,
                             no_confirmation_set_tuning=True,
                             no_replacing_primary_numbers=True,
                             primary_confirmation_block_untouched=True,
                             metric_gaming_disclosure_mandatory=True),
            historical_numbers_unchanged=dict(
                seventh_block="LBX_FROZEN 17/20 vs OCVC_10_DRBH 7/20, "
                              "McNemar p=0.012939, 4/4, Tier 1",
                teacher_upper_bound="18/20 = 90% (upper bound only)",
                v328_pooled="45/60 = 75%, Wilson [0.6277, 0.8422]",
                v329="TIER-3 BOUNDARY (1/4), TSA",
                v330="TIER-3 NEGATIVE (0/4), AGP, hard cap active",
                v331="TIER-3 NEGATIVE (0/4), PPRS",
                v332="TIER-3 NEGATIVE (0/4), TIP")),
        seed_novelty=nv,
        protocol_deviation_disclosure=(
            "PREPARATORY ONLY, ZERO evaluation episodes involved. "
            "(1) The first 184 diagnostic run recorded "
            "source_evidence.error = ModuleNotFoundError because it ran "
            "under .venv/bin/python, which has no gym_pusht. It contained "
            "no evaluation numbers; it was re-run reading the installed "
            "pusht.py as TEXT and now records the three exact source lines. "
            "(2) The first 185 derivation had two correctness defects: it "
            "used phi_of's `terminated` flag from the FULL 32-step candidate "
            "although only 16 steps are executed, and its hold action "
            "jumped the pusher back to episode start. Both were fixed, and "
            "NO episode was ever executed with the defective runner; the "
            "only 8 episodes run before this freeze are the corrected "
            "runner in mode=off on permanently-excluded calibration seeds. "
            "(3) v3.32's §10.31.8 'terminal dwell instability' explanation "
            "is re-interpreted here from frozen curves; v3.32 numbers, "
            "clauses and Tier are NOT changed. "
            "(4) 15 calibration episodes were run on the permanently "
            "excluded seeds 42000-42003 for bit identity, crash and "
            "activation checks; they are NOT evaluation data and produced "
            "no arm-selection or tuning decision. "
            "(5) The spec was re-frozen once before any evaluation episode "
            "when the derived runner's trigger was corrected to match the "
            "pre-registered compiled-judge constraint; see spec_supersedes."))
    payload["spec_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode(
            "utf-8")).hexdigest()
    return payload


def check():
    nv = novelty_scan(NEW_SEEDS)
    bi = bit_identity()
    print("seed novelty", "clean" if nv["clean"] else "FAILED",
          "files", nv["n_files_scanned"],
          "historical", nv["n_historical_declared_seeds"],
          "overlap", nv["overlap"][:12])
    print("bit identity", bi["ok"], "n", bi["n"])
    if os.path.exists(SPEC):
        p = J(SPEC)
        s = p.pop("spec_sha256", None)
        r = hashlib.sha256(json.dumps(
            p, sort_keys=True, ensure_ascii=False).encode(
                "utf-8")).hexdigest()
        print("spec sha", s, "recomputed", r, "MATCH", s == r)
    else:
        print("spec not yet frozen")
    print("CHECK_OK" if nv["clean"] and bi["ok"] else "CHECK_FAILED")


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
    print("prior v3.33 evaluation results",
          p["prior_v333_evaluation_results"])
    print("episodes run by this script 0")


if __name__ == "__main__":
    main()
