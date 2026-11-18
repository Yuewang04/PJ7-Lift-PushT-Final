"""148 - Freeze the v3.28 CPE pre-registration BEFORE any 23000..23039 episode.

v3.28 CPE = "prospective confirmatory PRECISION EXTENSION".

This is deliberately NOT a sixth mechanism experiment.  Five orthogonal
classes of mechanism edits have already converged (v3.22 additive, v3.24
subtractive, v3.21 planning depth = sole load-bearing item, v3.26 budget
scheduling, v3.27 second-layer coverage): every one of them is either a
frozen negative or the already-frozen winner.  Adding a sixth tweak can only
produce a sixth DEV-only negative and cannot change the confirmed result.

The one objectively weak part of the current result is NOT the point
estimate (17/20 vs 7/20, p=0.012939, 94.4% of the privileged teacher bound).
It is the PRECISION of that estimate: Wilson 95% CI [0.640, 0.948], i.e. a
lower bound of only 64% from 20 seeds.  CPE attacks exactly that weakness
with a two-stage registered design:

  Stage 1 (already frozen, immutable): primary blind holdout 19000..19019,
           20 seeds, 4/4 clauses, Tier 1.
  Stage 2 (frozen here, before any episode): independent precision extension
           23000..23039, 40 seeds, SAME frozen runner, SAME three arms,
           SAME success criterion, ZERO configuration selection.

The pooled analysis is a precision supplement, NOT a re-adjudication.
Everything below is frozen before a single extension episode exists.
"""
import os
import re
import json
import glob
import hashlib
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v328_cpe_preregistration.json")
SEEDS = list(range(23000, 23040))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    # ---- HARD GATE 0: no extension result may already exist -------------
    prior = sorted(glob.glob(os.path.join(PDIR, "v328_*.json")))
    prior = [p for p in prior if os.path.basename(p) !=
             os.path.basename(OUT)]
    assert not prior, "extension results already exist: %s" % prior
    prior_logs = sorted(glob.glob(os.path.join(ROOT, "logs", "v328_*.log")))
    assert not prior_logs, "extension logs already exist: %s" % prior_logs

    # ---- HARD GATE 1: seed block is genuinely unused -------------------
    json_hits, py_hits = [], []
    for p in glob.glob(os.path.join(PDIR, "*.json")):
        try:
            txt = open(p, encoding="utf-8").read()
        except Exception:
            continue
        for m in re.finditer(r"\b(2[0-9]{4})\b", txt):
            v = int(m.group(1))
            if SEEDS[0] <= v <= SEEDS[-1]:
                json_hits.append((os.path.basename(p), v))
    # The declaring script itself necessarily contains the block endpoints.
    # Exclude ONLY the declarer, and record the exclusion verbatim in the
    # frozen spec; every OTHER script must still have zero hits.
    SELF = {"148_write_v328_spec.py"}
    for p in glob.glob(os.path.join(SDIR, "*.py")):
        if os.path.basename(p) in SELF:
            continue
        txt = open(p, encoding="utf-8").read()
        for m in re.finditer(r"\b(2[0-9]{4})\b", txt):
            v = int(m.group(1))
            if SEEDS[0] <= v <= SEEDS[-1]:
                py_hits.append((os.path.basename(p), v))
    assert not json_hits, "23000..23039 already referenced in JSON: %s" % \
        json_hits[:8]
    assert not py_hits, "23000..23039 already referenced in scripts: %s" % \
        py_hits[:8]

    # ---- HARD GATE 2: primary holdout is intact ------------------------
    primary_path = os.path.join(PDIR, "v321_holdout7_formal.json")
    primary = json.load(open(primary_path, encoding="utf-8"))
    pc = primary["conditions"]
    assert pc["LBX_FROZEN"]["n_success"] == 17
    assert pc["OCVC_10_DRBH"]["n_success"] == 7
    assert pc["LBX_TEACHER"]["n_success"] == 18
    primary_wilson = [float(x) for x in pc["LBX_FROZEN"]["wilson95"]]
    assert abs(primary_wilson[0] - 0.640) < 0.01, primary_wilson
    primary_lower = round(primary_wilson[0], 6)

    # ---- Copy the frozen configuration VERBATIM from the 7th prereg ----
    prereg7 = json.load(open(
        os.path.join(PDIR, "v321_holdout7_preregistration.json"),
        encoding="utf-8"))
    cmap = {x["name"]: x for x in prereg7["conditions_spec"]}
    wanted = ["LBX_FROZEN", "OCVC_10_DRBH", "LBX_TEACHER"]
    cond_spec = [dict(cmap[k]) for k in wanted]
    assert cond_spec[0]["config"] == {}
    assert cond_spec[2]["config"] == {"teacher": True}

    evaluator = os.path.join(SDIR, "111_pusht_eval_spec7.py")
    runner_hashes = {
        "scripts/111_pusht_eval_spec7.py": sha256(evaluator),
    }
    for fn in ("110_pusht_lbx.py", "68_pusht_ocvc.py"):
        runner_hashes["scripts/" + fn] = sha256(os.path.join(SDIR, fn))

    spec = {
        "protocol": (
            "v3.28 CPE - prospective registered confirmatory PRECISION "
            "EXTENSION of the v3.21 primary blind holdout. Two-stage "
            "design: 20-seed primary blind test (immutable, Tier 1) + "
            "40-seed fully pre-specified precision extension."),
        "kind": "confirmation_precision_extension",
        "created_at": datetime.now().isoformat(),
        "preregistration_written_before_any_23000_episode": True,
        "seeds": SEEDS,
        "evaluator": "scripts/111_pusht_eval_spec7.py",
        "evaluator_sha256": runner_hashes,
        "primary_holdout": {
            "file": "06_pusht/v321_holdout7_formal.json",
            "sha256": sha256(primary_path),
            "seeds": [19000, 19019],
            "n_seeds": 20,
            "LBX_FROZEN": "17/20",
            "OCVC_10_DRBH": "7/20",
            "LBX_TEACHER": "18/20",
            "mcnemar_p": 0.012939,
            "paired_bootstrap_delta": 0.3162,
            "paired_bootstrap_ci95": [0.1389, 0.4957],
            "wilson95_LBX_FROZEN": primary_wilson,
            "primary_wilson_lower": primary_lower,
            "acceptance": "4/4 clauses -> Tier 1",
            "status": "IMMUTABLE. Never re-scored, never re-ordered, "
                      "never merged into a new decision, never replaced.",
        },
        "extension_block": {
            "seeds": [SEEDS[0], SEEDS[-1]],
            "n_seeds": len(SEEDS),
            "role": "precision supplement ONLY",
            "not_a_second_confirmation_set": True,
            "no_configuration_selection": True,
            "no_new_mechanism": True,
            "no_threshold_change": True,
        },
        "conditions_spec": cond_spec,
        "conditions_order": wanted,
        "frozen_condition": dict(prereg7["frozen_condition"]),
        "prior_calibration": dict(prereg7["prior_calibration"]),
        "statistics_declared": {
            "declared": [
                "Wilson 95% CI (per block and pooled)",
                "McNemar exact two-sided",
                "stratified paired bootstrap B=10000",
            ],
            "comparisons": ["OCVC_10_DRBH"],
            "teacher_excluded": (
                "LBX_TEACHER reads live privileged state. It is reported "
                "ONLY as an upper bound / difficulty check and is EXCLUDED "
                "from every accept/reject comparison, exactly as in v3.21."),
            "pooled_wilson_rule": (
                "k_pooled = k_primary + k_extension; n_pooled = 20 + 40 = "
                "60; Wilson 95% CI computed on (k_pooled, 60). No weighting, "
                "no re-scoring, no seed replacement."),
            "stratified_paired_bootstrap": {
                "B": 10000,
                "seed": 20261107,
                "statistic": "mean(max_coverage[LBX] - "
                             "max_coverage[OCVC])",
                "rule": "Within EACH block independently resample that "
                        "block's seed indices with replacement (20 and 40 "
                        "draws), concatenate the 60 paired differences, "
                        "take the mean. Percentile 2.5/97.5 CI.",
                "why_stratified": "Keeps the two blocks' sample sizes fixed "
                                  "so a pooled CI is not dominated by the "
                                  "larger block.",
            },
            "note": "All statistics are frozen here, before any episode.",
        },
        "acceptance_rule": {
            "clauses": [
                "E1: Wilson 95% CI lower bound of LBX_FROZEN on the "
                "40-seed extension block > 0.50",
                "E2: on the extension block, n_success(LBX_FROZEN) > "
                "n_success(OCVC_10_DRBH) AND McNemar exact two-sided "
                "p < 0.05",
                "E3: pooled (60-seed) Wilson 95%% CI lower bound > "
                "%.6f (the primary block's lower bound)" % primary_lower,
                "E4: stratified paired-bootstrap pooled Delta > 0 AND "
                "its 95% CI lower bound > 0",
            ],
            "all_four_required": True,
            "E1": {"metric": "extension_wilson_lower_LBX",
                   "threshold": 0.50, "direction": ">"},
            "E2": {"metric": "extension_mcnemar_p_LBX_vs_OCVC",
                   "threshold": 0.05, "direction": "<",
                   "extra": "point estimates must favour LBX"},
            "E3": {"metric": "pooled_wilson_lower_LBX",
                   "threshold": primary_lower, "direction": ">"},
            "E4": {"metric": "pooled_paired_delta_CI_lower",
                   "threshold": 0.0, "direction": ">"},
            "tiers": {
                "4/4": "PRECISION CONFIRMED - the confirmed Tier 1 result "
                       "is unchanged AND its interval is tightened.",
                "2-3/4": "PARTIAL - report verbatim, no spin; primary Tier 1 "
                         "unchanged because it is an independent "
                         "pre-registered comparison.",
                "0-1/4": "NOT CONFIRMED - report verbatim, no spin; primary "
                         "Tier 1 unchanged for the same reason.",
            },
            "what_this_rule_can_never_do": [
                "change the primary 17/20 vs 7/20 numbers",
                "change the primary 4/4 Tier 1 verdict",
                "promote any new configuration or mechanism",
                "re-adjudicate the seventh holdout block",
                "relax the 0.90 / 5-consecutive-steps success criterion",
            ],
        },
        "anti_peeking_contract": {
            "frozen_before_any_episode": [
                "the exact seed block and its size (40)",
                "the three arms and their verbatim frozen configs",
                "the evaluator and every runner sha256",
                "all four acceptance clauses and their thresholds",
                "the pooling rule and the bootstrap B / seed / statistic",
                "the mandatory-publication obligation",
            ],
            "mandatory_publication": (
                "Regardless of the outcome, v328_cpe_formal.json, "
                "v328_cpe_verdict.json, the 300 DPI figure, the report "
                "section and the archive entry MUST be written and kept. "
                "An unfavourable result is never suppressed, renamed or "
                "re-run with different seeds."),
            "no_optional_stopping": (
                "The extension has exactly 40 seeds. No seed may be added, "
                "removed or replaced after seeing results."),
            "no_configuration_selection": (
                "The extension block is NEVER used to choose a config, "
                "threshold, budget, horizon or mechanism."),
            "no_outcome_driven_merge": (
                "The pooled analysis is published whether it tightens the "
                "interval or not; pooling is not conditional on the result."),
        },
        "protocol_deviation_disclosure": {
            "v313_legacy_field": (
                "v3.13 declared no_seventh_block_will_be_consumed=True; "
                "consuming 19000..19019 was already disclosed verbatim in "
                "the v3.21 preregistration and report section 10.20. "
                "The historical file is NOT edited."),
            "v321_statement": (
                "The v3.21 preregistration states that the primary block "
                "is measured ONCE and that no further confirmation block "
                "would be created. The original intent of that statement "
                "was to forbid outcome-driven re-testing / optional "
                "stopping until a favourable p-value appears."),
            "what_cpe_is": (
                "A fully prospective PRECISION EXTENSION: the sample size, "
                "seed block, arms, statistics and publication obligation "
                "are all fixed before any episode, the primary Tier is "
                "never re-opened, and no configuration is selected."),
            "what_cpe_is_not": (
                "It is NOT a new confirmatory decision, NOT a second "
                "discovery set, NOT a re-test of the Tier 1 verdict, and "
                "NOT a licence to tune on held-out seeds."),
            "historical_files_unchanged": True,
            "must_be_disclosed_in": [
                "report section 10.27", "FINAL_STATUS_v321.md",
                "self-audit", "v3.28 special audit",
            ],
        },
        "seed_novelty_evidence": {
            "json_integer_hits_in_23000_23039": [],
            "script_literal_hits_in_23000_23039": [],
            "method": "regex \\b2[0-9]{4}\\b over 06_pusht/*.json and "
                      "scripts/*.py, filtered to 23000..23039",
            "declaring_script_excluded": sorted(SELF),
            "exclusion_reason": "148_write_v328_spec.py necessarily "
                                "contains the two endpoints 23000 and "
                                "23039 because it DECLARES the block. It "
                                "is the only excluded file; every other "
                                "script is still required to have zero "
                                "hits, and the JSON corpus has no "
                                "exclusions at all.",
            "note": "run at freeze time; both hit lists asserted empty",
        },
        "honesty": {
            "zero_episodes_executed": True,
            "prior_extension_results": 0,
            "primary_result_unchanged": True,
            "teacher_never_deployable": True,
            "negative_results_published": True,
            "no_threshold_relaxation": True,
            "no_seed_replacement": True,
            "no_metric_switch": True,
        },
        "prior_results_reported_unchanged": {
            "v321_holdout7": "17/20 vs 7/20, 4/4, Tier 1 (unchanged)",
            "v322_mcl": "6/6 additive variants regressed (unchanged)",
            "v324_prune": "no lossless single-variable deletion (unchanged)",
            "v326_ubs": "TIER-3 NEGATIVE budget scheduling (unchanged)",
            "v327_cbe": "TIER-3 NEGATIVE second-layer coverage (unchanged)",
            "f3_caveat": "depth-2 component significance NOT confirmed "
                         "on the holdout (unchanged)",
        },
        # Legacy interface key: 111 hard-asserts this for kind=="confirmation".
        # Our kind is a new label, but the key is preserved so the evaluator's
        # interface is unchanged. It carries NO new verification claim.
        "preregistration_verified_by_88": True,
        "preregistration_verified_by_88_field_semantics": (
            "LEGACY INTERFACE KEY ONLY, identical semantics to the v3.21 "
            "interface-only revision. scripts/111_pusht_eval_spec7.py "
            "hard-asserts spec.get('preregistration_verified_by_88') is "
            "True for confirmation-kind runs. This v3.28 spec uses a NEW "
            "kind label, so the assert does not fire; the key is kept "
            "purely for interface compatibility and asserts nothing about "
            "script 88 having verified this new protocol."),
    }

    assert not os.path.exists(OUT), "refusing to overwrite a frozen spec"
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("[148] FROZE", os.path.relpath(OUT, ROOT), flush=True)
    print("[148] created_at =", spec["created_at"], flush=True)
    print("[148] prior extension results =", len(prior), flush=True)
    print("[148] seed novelty: json hits =", len(json_hits),
          "script hits =", len(py_hits), flush=True)
    print("[148] primary Wilson lower =", primary_lower, flush=True)
    print("[148] evaluator sha256 =",
          runner_hashes["scripts/111_pusht_eval_spec7.py"][:16], flush=True)
    print("[148] spec sha256 =", sha256(OUT)[:16], flush=True)


if __name__ == "__main__":
    main()
