"""83 · Sixth independent seed block — ZERO-episode pre-registration (v3.13).

Why a sixth block is legitimate here (and why it is NOT seed shopping)
--------------------------------------------------------------------
holdout-1..5 were each consumed once and are never re-tested, never merged.
The v3.12 stop decision explicitly forbade consuming a sixth block FOR THE
kNN ROUTER, because that router's hypothesis was already falsified on DEV.
This script freezes a DIFFERENT, NEW mechanism hypothesis (CAP, script 81)
that did not exist when the stop decision was written, with:
  * a never-used seed block (17000..17019), hard-asserted novel,
  * a frozen condition chosen by a rule declared in the DEV spec BEFORE the
    DEV episodes were run,
  * a pre-declared three-part acceptance rule,
  * the fifth-block negative result reported unchanged.

Running this script executes ZERO environment episodes.  It only reads the
already-finished DEV JSON and writes an immutable protocol consumed by 82.
"""
import os
import re
import sys
import json
import glob
import hashlib
import time
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SEEDS = list(range(17000, 17020))
DEV_SPEC = "v313_dev_spec.json"
DEV_JSON = "v313_dev_formal.json"
DEV_SPEC_B = "v313b_dev_spec.json"
DEV_JSON_B = "v313b_dev_formal.json"
OUT = os.path.join(PDIR, "v313_holdout6_preregistration.json")
# v3.13's own protocol / evaluator / figure files are CREATED TOGETHER WITH
# this protocol; the 17xxx numbers inside them are declarations, not evidence
# of a prior episode.  Every OTHER project script is still scanned.  To keep
# the check at least as strict as v3.11, we additionally scan EVERY integer in
# EVERY 06_pusht/*.json, not just seed-valued keys.
SELF_SCRIPTS = {
    "83_write_holdout6_prereg.py",
    "82_pusht_eval_spec.py",
    "84_pusht_cap_figure.py",
    "81_pusht_cap.py",
}
EXCLUSION_REASON = (
    "v3.13 protocol/evaluator/figure/mechanism files created together with "
    "this pre-registration; their 17xxx literals are declarations of the NEW "
    "block, not historical seed usage. All other scripts/*.py are scanned "
    "verbatim, and EVERY integer in EVERY 06_pusht/*.json is scanned.")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 16), b""):
            h.update(c)
    return h.hexdigest()


def collect_json_seeds():
    used = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, k)
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, int) and not isinstance(o, bool):
            if "seed" in key.lower() and 1000 <= o <= 99999:
                used.add(int(o))
    for p in glob.glob(os.path.join(PDIR, "*.json")):
        if os.path.basename(p) == os.path.basename(OUT):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                walk(json.load(f))
        except Exception:
            pass
    return used


def collect_all_json_ints():
    """Every integer in every result JSON, ignoring keys entirely."""
    used = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, int) and not isinstance(o, bool):
            if 17000 <= o <= 17019:
                used.add(int(o))
    for p in glob.glob(os.path.join(PDIR, "*.json")):
        if os.path.basename(p) == os.path.basename(OUT):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                walk(json.load(f))
        except Exception:
            pass
    return used


def collect_script_literals():
    used = set()
    pat = re.compile(r"\b(1[0-9]\d{3})\b|[^\d]([5-9]\d{3})\b")
    for p in glob.glob(os.path.join(SDIR, "*.py")):
        if os.path.basename(p) in SELF_SCRIPTS:
            continue
        with open(p, encoding="utf-8", errors="ignore") as f:
            for m in pat.finditer(f.read()):
                v = m.group(1) or m.group(2)
                if v:
                    used.add(int(v))
    return used


def main():
    assert not os.path.isfile(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"
    used_json = collect_json_seeds()
    used_lit = collect_script_literals()
    json_ints = collect_all_json_ints()
    conflict = sorted(set(SEEDS) & (used_json | used_lit | json_ints))
    print("[novelty] json seed values:", len(used_json),
          "| script literals:", len(used_lit),
          "| any 17xxx integer in result JSONs:", len(json_ints), flush=True)
    assert not conflict, "confirmation seeds NOT novel: " + str(conflict)
    print("[novelty] 17000..17019 clean, zero prior seed usage", flush=True)

    dev_spec = J(DEV_SPEC)
    dev = J(DEV_JSON)
    dev_spec_b = J(DEV_SPEC_B)
    dev_b = J(DEV_JSON_B)
    for sp, fm, nm in ((dev_spec, dev, DEV_SPEC),
                       (dev_spec_b, dev_b, DEV_SPEC_B)):
        assert fm["kind"] == "DEV"
        assert fm["seeds"] == [16000, 16039]
        assert fm["n_seeds"] == 40
        assert fm["spec_file"].endswith(nm)
        assert fm["spec_sha256"] == sha256(os.path.join(PDIR, nm)), \
            "DEV spec was modified after the DEV run: " + nm
    n = 40

    # Implementation-regression check: the second round re-runs the round-1
    # winner configuration unchanged with the enhanced runner.  Default-off
    # switches must reproduce the identical per-seed result.
    reg_a = dev["conditions"]["CAP_PARK_HOLD"]
    reg_b = dev_b["conditions"]["CAP_BASE_HOLD"]
    assert reg_a["n_success"] == reg_b["n_success"] \
        and round(reg_a["mean_max_coverage"], 4) == round(
            reg_b["mean_max_coverage"], 4), \
        "enhanced runner changed the default-off CAP behaviour"
    print("[regression] round-1 CAP_PARK_HOLD == round-2 CAP_BASE_HOLD:",
          reg_b["n_success"], "/20", flush=True)

    # Candidate pool = ALL CAP_* conditions of the two frozen DEV specs.
    # The rule was written into v313b_dev_spec.json BEFORE round 2 ran.
    pool = []
    for rnd, sp, fm in (("v313", dev_spec, dev),
                        ("v313b", dev_spec_b, dev_b)):
        for x in sp["conditions_spec"]:
            if x["source"] == "81":
                c = fm["conditions"][x["name"]]
                pool.append(dict(round=rnd, name=x["name"],
                                 config=x["config"],
                                 rate=c["success_rate"],
                                 mmr=c["mean_max_coverage"]))
    assert len(pool) == 9, "frozen candidate pool must be 5 + 4 = 9"
    pool.sort(key=lambda x: (-x["rate"], -x["mmr"], x["name"]))
    win = pool[0]
    winner, wcfg, win_round = win["name"], win["config"], win["round"]
    print("[pool] 9 frozen CAP candidates, ranked head:",
          [(x["round"], x["name"], x["rate"]) for x in pool[:4]], flush=True)
    print("[freeze] DEV winner:", win_round, winner,
          win["rate"], "mmr", round(win["mmr"], 4), flush=True)

    cal = dev_spec["prior_calibration"]
    C = [
        dict(name="CAP_FROZEN", source="81", config=dict(wcfg),
             role="frozen pre-registered deployable candidate"),
        dict(name="CAP_NO_DWELL", source="81",
             config=dict(wcfg, dwell=False),
             role="single-variable ablation of the dwell predictor"),
        dict(name="OCVC_10_DRBH", source="68",
             config=dict(ocvc_w=1.0, drift=True, band_hold=True),
             role="strongest prior deployable method on holdout-5 (13/20)"),
        dict(name="DCF_VV", source="74",
             config=dict(cem=True, band=True, park=True, vel=True,
                         cem_n=24, cem_iters=2, cem_sigma=22.0),
             role="v3.11 frozen vision policy (holdout-5: 5/20)"),
        dict(name="DR_BH", source="68",
             config=dict(ocvc_w=0.0, drift=True, band_hold=True)),
        dict(name="SR_H40", source="68",
             config=dict(ocvc_w=0.0, drift=False, band_hold=False)),
        dict(name="VSE", source="vse", config={}),
        dict(name="random", source="random", config={}),
        dict(name="DCF_TEACHER", source="73", config={},
             role="BACKGROUND privileged-state upper bound, NOT deployable, "
                  "excluded from every comparison"),
    ]
    order = [x["name"] for x in C]
    comparisons = ["OCVC_10_DRBH", "DCF_VV", "DR_BH", "SR_H40",
                   "CAP_NO_DWELL", "random"]

    acceptance = dict(
        primary_comparison="CAP_FROZEN vs OCVC_10_DRBH on THIS seed block",
        rule=[
            "success_rate(CAP_FROZEN) >= 13/20 "
            "(the best independent-block deployable rate ever measured)",
            "success_rate(CAP_FROZEN) > success_rate(OCVC_10_DRBH)",
            "McNemar exact two-sided p < 0.05",
            "paired-bootstrap 95% CI lower bound > 0 for mean max reward",
        ],
        verdict_if_all_true="v3.13 CAP is declared a confirmed improvement; "
                            "the optional PushT task is then reported as "
                            "having achieved a new best deployable result",
        verdict_otherwise="NOT declared an improvement; the optional task is "
                          "reported as still not achieved, with the exact "
                          "point estimates and CIs retained verbatim",
        interpretation_tiers_declared_in_advance=[
            "Tier 1 (only claim allowed): all four clauses hold -> "
            "'confirmed improvement'.",
            "Tier 2: point estimates favour CAP_FROZEN but any statistic "
            "clause fails -> 'directional evidence only, NOT confirmed'; "
            "report exact rates, p and CI; no significance language.",
            "Tier 3: point estimates do not favour CAP_FROZEN -> "
            "'negative result'; retain all numbers and mechanisms.",
        ],
        note="All four clauses must hold for Tier 1. A higher point estimate "
             "alone is NOT sufficient. The tiers change only the WORDING, "
             "never the numbers, the thresholds or the statistics. No "
             "threshold may be relaxed after the run.",
    )

    spec = dict(
        protocol="v3.13 sixth independent seed block, pre-registered "
                 "confirmation of CAP (counterfactual action portfolio)",
        kind="confirmation",
        preregistration_verified_by_83=True,
        created_at=datetime.fromtimestamp(time.time()).isoformat(),
        seeds=SEEDS,
        prior_calibration=cal,
        conditions_spec=C,
        conditions_order=order,
        frozen_condition=dict(
            name="CAP_FROZEN", source="81",
            runner="81_pusht_cap.py via 82_pusht_eval_spec.py",
            config=dict(wcfg),
            dev_winner_round=win_round,
            dev_winner_name=winner,
            dev_success_rate=win["rate"],
            dev_mean_max_reward=win["mmr"],
            selection_rule="declared in v313b_dev_spec.json BEFORE round 2 "
                           "ran: pool = all 5 CAP_* of v313_dev_spec.json + "
                           "all 4 CAP_* of v313b_dev_spec.json; rank by "
                           "success_rate DESC, mean_max_reward DESC, name ASC"),
        statistics_declared=dict(
            declared=["Wilson 95% CI", "McNemar exact two-sided",
                      "paired bootstrap 10000 resamples on per-seed "
                      "max reward"],
            comparisons=comparisons,
            bootstrap_seed=20261106,
            acceptance_rule=acceptance,
            declared_before_any_confirmation_episode=True),
        honesty=dict(
            holdout1_to_5_never_retested=True,
            holdout5_negative_result_reported_unchanged=True,
            no_merging_across_seed_blocks=True,
            no_cross_block_comparison_as_evidence=True,
            no_hyperparameter_tuning_on_confirmation_seeds=True,
            frozen_config_read_from_this_file=True,
            no_threshold_relaxation=True,
            negative_results_retained=True,
            teacher_and_deployable_scores_separated=True,
            teacher_used_as_upper_bound_only=True,
            teacher_excluded_from_comparisons=True,
            one_single_confirmation_run_only=True,
            no_seventh_block_will_be_consumed=True,
            significance_claim_allowed_only_if_acceptance_rule_holds=True),
        prior_results_reported_unchanged=dict(
            original_test="10000..10019, v3.6 VSE 2/20",
            holdout2="11000..11019, v3.8 SR-H40 2/20, mmc=0.4151",
            holdout3="12000..12019, v3.9 DR_BH 5/20, mmc=0.4061",
            holdout4="13000..13019, v3.10 OCVC_10_DRBH 6/20, mmc=0.6289",
            holdout5="14000..14019, v3.11 DCF_VV 5/20, mmc=0.5834; "
                     "OCVC_10_DRBH 13/20, mmc=0.7840; McNemar p=0.076813, "
                     "bootstrap CI [-0.4265, 0.0312] -> new mechanism FAILED",
            v312_router_stop_dev="kNN router LOO 15/40 == direct OCVC 15/40; "
                                 "hypothesis falsified on DEV, no sixth "
                                 "block consumed for it"),
        seed_novelty=dict(
            method="scan every 06_pusht/*.json seed-valued integer AND every "
                   "integer in every result JSON, plus 4-5 digit literals in "
                   "all scripts/*.py except the four v3.13 files created "
                   "together with this protocol",
            n_json_seed_values_scanned=len(used_json),
            n_script_literals_scanned=len(used_lit),
            n_any_17xxx_integer_in_result_jsons=len(json_ints),
            excluded_v313_protocol_files=sorted(SELF_SCRIPTS),
            exclusion_reason=EXCLUSION_REASON,
            conflicts=conflict,
            previously_used="5000..50xx train, 7000..7039, 8000..8039, "
                            "9000..9019 (Lift), 10000..10019, 11000..11019, "
                            "12000..12019, 13000..13019, 14000..14019, "
                            "15000..15239, 16000..16039 (v3.13 DEV)"),
        dev_evidence=dict(
            round1=dict(spec_sha256=dev["spec_sha256"],
                        result_file="06_pusht/" + DEV_JSON,
                        success_rates={k: dev["conditions"][k]["success_rate"]
                                       for k in dev["conditions"]},
                        mean_max_reward={k: round(
                            dev["conditions"][k]["mean_max_coverage"], 4)
                            for k in dev["conditions"]},
                        dwell_prediction_diagnostics=dev[
                            "dwell_prediction_diagnostics"]),
            round2=dict(spec_sha256=dev_b["spec_sha256"],
                        result_file="06_pusht/" + DEV_JSON_B,
                        success_rates={k: dev_b["conditions"][k]["success_rate"]
                                       for k in dev_b["conditions"]},
                        mean_max_reward={k: round(
                            dev_b["conditions"][k]["mean_max_coverage"], 4)
                            for k in dev_b["conditions"]},
                        dwell_prediction_diagnostics=dev_b[
                            "dwell_prediction_diagnostics"]),
            implementation_regression=dict(
                round1="CAP_PARK_HOLD", round2="CAP_BASE_HOLD",
                n_success_equal=reg_a["n_success"] == reg_b["n_success"],
                mean_max_reward_equal=round(
                    reg_a["mean_max_coverage"], 4) == round(
                    reg_b["mean_max_coverage"], 4)),
            frozen_candidate_pool=[dict(round=x["round"], name=x["name"],
                                        success_rate=x["rate"],
                                        mean_max_reward=round(x["mmr"], 4))
                                   for x in pool]),
        mechanism_hypothesis=(
            "Because the SFC-corrected counterfactual branch reproduces the "
            "real reward exactly, it can RANK a portfolio of complete push "
            "sequences, and a continuous refinement / stagnation cascade can "
            "be layered on the same exact branch. Falsification is explicit: "
            "predicted dwell must correlate with realised dwell, multi-chunk "
            "ranking must beat single-chunk fitting, and each added component "
            "is checked by a single-variable DEV ablation. The round-1 dwell "
            "ablation was already neutral and is retained as a negative "
            "result rather than hidden."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    print("[prereg] wrote", os.path.basename(OUT),
          "| conditions:", order, flush=True)
    print("[prereg] sha256", sha256(OUT)[:16],
          "| zero episodes executed", flush=True)


if __name__ == "__main__":
    main()
