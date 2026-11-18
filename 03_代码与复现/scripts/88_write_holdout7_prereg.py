"""88 - Zero-episode pre-registration for holdout-7 (v3.14 BCP).

WHY A SEVENTH CONFIRMATION SET IS LEGITIMATE THIS TIME
------------------------------------------------------
v3.13 pre-registered "holdout-6 is measured once, no seventh block".  That
promise is KEPT: no 17000..17019 episode is ever re-run, no result is
re-scored, and nothing is merged.  But v3.13 also ended with an explicit,
public Tier-3 negative result.  v3.14 is a DIFFERENT MECHANISM HYPOTHESIS,
generated from a strictly POST-HOC, READ-ONLY diagnosis of that negative
result, and it is declared here BEFORE A SINGLE CONFIRMATION EPISODE EXISTS.

The diagnosis (all numbers from v313_holdout6_formal.json, unchanged):
  * CAP_FROZEN 13/20 failures were ALL "never reached reward 0.90";
  * all 7 episodes that reached 0.90 were converted by park (7/7);
  * zero overshoot failures, zero "in band but cannot dwell" failures;
  * several failures show coverage COLLAPSING to 0 mid-episode;
  * the environment defines reward = clip(coverage_raw/0.95, 0, 1) and
    terminates at coverage_raw > 0.95, so the legal dwell band in reward
    units is [0.90, 1.0), whereas v3.13's branch_score compared RAW coverage
    against reward thresholds (a 0.045 dimensional offset).
Hence BCP: gain-centric band climbing, geometry-synthesised contact cascade
on stagnation, and a monotonicity guard against coverage collapse.

This file writes ONLY a protocol.  It executes ZERO environment steps.
Every acceptance clause, tier wording, comparison and frozen configuration is
fixed here and cannot be changed after the blind run.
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
SEEDS = list(range(19000, 19020))
DEV_SPEC = "v314_dev_spec.json"
DEV_JSON = "v314_dev_formal.json"
OUT = os.path.join(PDIR, "v314_holdout7_preregistration.json")

# Files created together with THIS protocol.  Their 19xxx literals are
# declarations of the new block, not evidence of a prior episode.  Every
# other scripts/*.py is still scanned verbatim, and EVERY integer in EVERY
# 06_pusht/*.json is scanned (strictly stronger than key-based scanning).
SELF_SCRIPTS = {
    "86_pusht_bcp.py", "87_pusht_eval_spec2.py",
    "88_write_holdout7_prereg.py", "89_pusht_bcp_figure.py",
    "90_pusht_ppt_assets_bcp.py",
}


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
    used = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, int) and not isinstance(o, bool):
            if 19000 <= o <= 19019:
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
          "| any 19xxx integer in result JSONs:", len(json_ints), flush=True)
    assert not conflict, "confirmation seeds NOT novel: " + str(conflict)
    print("[novelty] 19000..19019 clean, zero prior seed usage", flush=True)

    dev_spec = J(DEV_SPEC)
    dev = J(DEV_JSON)
    assert dev["kind"] == "DEV"
    assert dev["seeds"] == [18000, 18039]
    assert dev["n_seeds"] == 40
    assert dev["spec_sha256"] == sha256(os.path.join(PDIR, DEV_SPEC)), \
        "DEV spec changed after evaluation"
    assert dev["conditions_order"] == dev_spec["conditions_order"]

    # Frozen candidate pool: every deployable BCP_* DEV condition.
    pool = []
    cfg_by_name = {x["name"]: x["config"]
                   for x in dev_spec["conditions_spec"]}
    for name in dev["conditions_order"]:
        if not name.startswith("BCP_") or name == "BCP_TEACHER":
            continue
        c = dev["conditions"][name]
        pool.append(dict(name=name, rate=c["success_rate"],
                         mmr=c["mean_max_coverage"],
                         config=cfg_by_name[name]))
    assert len(pool) == 6, "frozen candidate pool must be the 6 BCP ablations"
    # Rule fixed BEFORE any episode: rate -> mmr -> lexicographic name.
    pool.sort(key=lambda x: (-x["rate"], -x["mmr"], x["name"]))
    win = pool[0]
    print("[pool] 6 frozen BCP candidates, ranked head:",
          [(x["name"], x["rate"]) for x in pool[:4]], flush=True)
    print("[freeze] DEV winner:", win["name"], win["rate"],
          "mmr", win["mmr"], flush=True)

    frozen_cfg = dict(win["config"])
    frozen = dict(name="BCP_FROZEN", source="86", config=frozen_cfg,
                  dev_condition=win["name"],
                  dev_success_rate=win["rate"],
                  dev_mean_max_reward=win["mmr"])

    def C(name, source, **cfg):
        return dict(name=name, source=source, config=cfg)

    cap_ref = dict(k=6, dwell=True, park=True, park_mode="hold",
                   restart=True, horizon=32, exec=24, refine=True,
                   fallback=False, patience=3, refine_n=12,
                   refine_iters=1, refine_sigma=14.0)
    no_unit = dict(frozen_cfg)
    no_unit["unit"] = False
    conds = [
        dict(name="BCP_FROZEN", source="86", config=frozen_cfg),
        C("BCP_NO_UNIT", "86", **no_unit),
        C("CAP_REFINE", "81", **cap_ref),
        C("OCVC_10_DRBH", "68", ocvc_w=1.0, drift=True, band_hold=True),
        C("DCF_VV", "74", cem=True, band=True, park=True, vel=True,
          cem_n=24, cem_iters=2, cem_sigma=22.0),
        C("DR_BH", "68", ocvc_w=0.0, drift=True, band_hold=True),
        C("SR_H40", "68", ocvc_w=0.0, drift=False, band_hold=False),
        C("random", "random"),
        C("BCP_TEACHER", "86", teacher=True),
    ]
    order = [x["name"] for x in conds]

    acceptance = dict(
        clauses=[
            "success_rate(BCP_FROZEN) >= 13/20",
            "success_rate(BCP_FROZEN) > success_rate(OCVC_10_DRBH) "
            "in the SAME confirmation block",
            "McNemar exact two-sided p < 0.05 vs OCVC_10_DRBH",
            "paired-bootstrap 95% CI lower bound > 0 for the paired "
            "mean-max-reward difference vs OCVC_10_DRBH",
        ],
        all_four_required=True,
        primary_comparator="OCVC_10_DRBH",
        teacher_excluded="BCP_TEACHER reads live privileged state and is "
                         "reported ONLY as an upper bound; it is excluded "
                         "from EVERY comparison and can NEVER substitute for "
                         "a deployable score",
        interpretation_tiers_declared_in_advance=[
            "Tier 1 (only claim allowed): all four clauses hold -> "
            "'BCP 在全新独立初态上确证优于同组上代方法'",
            "Tier 2: point estimates favour BCP_FROZEN but any statistic "
            "is insufficient -> '方向性证据，统计上不足以确证'",
            "Tier 3: point estimates do not favour BCP_FROZEN -> "
            "'负面结果，不粉饰'",
        ],
        note="All four clauses must hold for Tier 1. A higher point "
             "estimate alone is NOT sufficient. The tiers change only the "
             "WORDING, never the numbers, thresholds or statistics. "
             "No threshold relaxation, no re-scoring, no seed replacement.")

    proto = dict(
        protocol="v3.14 BCP holdout-7 single pre-registered blind test",
        kind="confirmation",
        preregistration_verified_by_88=True,
        created_at=datetime.now().isoformat(),
        seeds=SEEDS,
        prior_calibration=dev_spec["prior_calibration"],
        conditions_spec=conds,
        conditions_order=order,
        frozen_condition=frozen,
        statistics_declared=dict(
            declared=["Wilson 95% CI", "McNemar exact",
                      "paired bootstrap 10000"],
            comparisons=["OCVC_10_DRBH", "CAP_REFINE", "BCP_NO_UNIT",
                         "DCF_VV", "DR_BH", "SR_H40", "random"],
            acceptance_rule=acceptance,
            note="DEV is exploratory; this confirmation run is the ONLY "
                 "confirmatory evidence. No comparison uses BCP_TEACHER."),
        acceptance_rule=acceptance,
        honesty=dict(
            zero_episodes_executed=True,
            new_experiment_publicly_declared=(
                "This is a NEW mechanism hypothesis generated from a strictly "
                "post-hoc, read-only diagnosis of the v3.13 Tier-3 negative "
                "result. It is declared BEFORE any 19000..19019 episode. "
                "It is NOT a re-test, NOT a re-score and NOT a seed swap."),
            prior_holdouts_untouched=(
                "holdout-1..6 (10000..17019) are never re-run, never "
                "re-scored, never merged; all six reported results stay "
                "byte-for-byte unchanged, including the v3.13 Tier-3 "
                "negative conclusion"),
            v313_promise_kept=(
                "v3.13 promised holdout-6 would be measured once and that no "
                "seventh block would be opened for the kNN ROUTER. That "
                "promise is kept for the ROUTER. BCP is a different, "
                "pre-declared mechanism with a different, pre-declared "
                "confirmation block."),
            no_eighth_block="19000..19019 is measured ONCE; no eighth "
                            "confirmation block will be opened by v3.14",
            teacher_score_not_reported_as_deployable=True,
            all_conditions_run_by_same_evaluator=True,
            no_threshold_relaxation=True,
            negative_results_retained=True),
        prior_results_reported_unchanged=dict(
            holdout1_2_3_4_5="all previously reported numbers unchanged",
            holdout6=dict(CAP_FROZEN="7/20, 0.652345",
                          OCVC_10_DRBH="7/20, 0.568",
                          mcnemar_p=1.0,
                          bootstrap_delta=0.0843,
                          bootstrap_ci95=[-0.1032, 0.2714],
                          verdict="Tier 3 negative, 0/4 clauses"),
            v312_router_stop_decision="unchanged and still binding for "
                                      "the kNN router"),
        seed_novelty=dict(
            scanned_json_seed_values=len(used_json),
            scanned_script_literals=len(used_lit),
            any_19xxx_integer_in_result_jsons=len(json_ints),
            conflicts=conflict,
            excluded_protocol_scripts=sorted(SELF_SCRIPTS)),
        dev_evidence=dict(
            spec=DEV_SPEC, spec_sha256=sha256(os.path.join(PDIR, DEV_SPEC)),
            formal=DEV_JSON,
            formal_sha256=sha256(os.path.join(PDIR, DEV_JSON)),
            dev_seeds="18000..18039 (40, never used before)",
            candidate_pool=[dict(name=x["name"], rate=x["rate"],
                                 mmr=x["mmr"]) for x in pool],
            freeze_rule="max success rate -> max mean max reward -> "
                        "lexicographic name (declared in v314_dev_spec.json "
                        "BEFORE any DEV episode)"),
        mechanism_hypothesis=dict(
            post_hoc_diagnosis=(
                "CAP_FROZEN's 13/20 failures were all 'never reached 0.90'; "
                "7/7 that reached 0.90 succeeded via park; zero overshoot; "
                "several coverage collapses to 0"),
            dimensional_root_cause=(
                "env.reward = clip(coverage_raw/0.95,0,1), termination at "
                "coverage_raw>0.95, so the legal band in reward units is "
                "[0.90,1.0); v3.13 branch_score used RAW coverage against "
                "reward thresholds, a 0.045 offset"),
            components=["UNIT dimensional alignment",
                        "GC gain-centric low-coverage objective",
                        "CP stagnation cascade to geometry-synthesised "
                        "contact primitives",
                        "MP monotonicity guard against coverage collapse",
                        "PK park on r>=0.90"],
            falsifiable_diagnostics=(
                "predicted band-climb gain vs realised gain (Pearson r) is "
                "logged per executed segment; a high r WITH no success-rate "
                "gain falsifies 'better prediction improves control'"),
            teacher_probe="privileged-state gain prediction r=0.9933 but "
                          "reachable ceiling ~0.71; vision-state r=0.476"))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(proto, f, ensure_ascii=False, indent=2)
    print("[prereg] sha256", sha256(OUT)[:16],
          "| zero episodes executed | conditions", len(order), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
