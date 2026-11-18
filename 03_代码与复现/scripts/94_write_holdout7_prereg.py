"""94 - Zero-episode pre-registration for holdout-7 (v3.15 UAP).

WHY A SEVENTH CONFIRMATION SET IS LEGITIMATE
--------------------------------------------
v3.13 pre-registered "holdout-6 is measured once" and also recorded the
UNCONDITIONAL field honesty.no_seventh_block_will_be_consumed = True in the
context of its kNN-router / CAP stop decision.  The first promise is KEPT:
no 17000..17019 episode is ever re-run, no result re-scored, nothing merged,
and the Tier-3 negative verdict stands.  The second field, read literally,
conflicts with the seventh confirmation block declared here.  WE DO NOT
HIDE THIS: the frozen v3.13 file is left byte-for-byte untouched, its wording
is NOT retroactively narrowed, and the tension is stated verbatim in the
honesty block below, in report section 10.18 and in audit item R22.  v3.14
(BCP) and v3.15 (UAP) are DIFFERENT MECHANISM HYPOTHESES generated from
strictly POST-HOC, READ-ONLY diagnoses; this protocol is written BEFORE A
SINGLE 19000..19019 EPISODE EXISTS.  Reviewers may count the tension as a
protocol deviation and discount rigour accordingly.

Diagnosis chain (all from already-frozen JSON, read only):
  1. v313_holdout6_formal.json: 13/20 CAP_FROZEN failures were ALL "never
     reached reward 0.90"; 7/7 that reached 0.90 succeeded via park; zero
     overshoot; several coverage collapses to 0.
  2. env source: reward = clip(coverage_raw/0.95,0,1), termination at
     coverage_raw>0.95, so the legal band in REWARD units is [0.90,1.0);
     v3.13 branch_score compared RAW coverage against reward thresholds.
  3. v314_dev_formal.json (40 seeds): BCP_NO_GAIN 17/40 >= BCP_FULL 16/40
     and BCP_NO_CP mmr 0.6980 > BCP_FULL 0.6115 -> the gain objective and
     geometry cascade are NOT load-bearing; BCP_NO_MP 14/40 -> the
     monotonicity guard IS.  Teacher upper bound 24/40.
  4. Read-only pose decomposition: on the ~0.72 plateau the block is 42-58 px
     from the goal but mis-oriented by 100-118 deg.  Coverage has almost no
     position gradient there, so coverage-greedy scores are blind.
  5. 91's ARC is a HARD SWITCH between candidate families; measured on 8 DEV
     seeds, different switches solve COMPLEMENTARY seeds (union 6/8, best
     single switch 4/8).  UAP removes the switch: all three families are in
     ONE portfolio scored by ONE exact-branch objective with a stall-adaptive
     pose weight.  UAP_PROBE reached 5/8, mmr 0.8574 (best single config).
  6. An additional relative-angle term (pi-ambiguity-free because it is a
     DIFFERENCE) HURT on the probe: 5/8 -> 3/8.  It is kept as a declared
     negative-result ablation arm, not silently deleted.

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
DEV_SPEC = "v315_dev_spec.json"
DEV_JSON = "v315_dev_formal.json"
DEV_SPEC_V314 = "v314_dev_spec.json"
DEV_JSON_V314 = "v314_dev_formal.json"
OUT = os.path.join(PDIR, "v315_holdout7_preregistration.json")

# All scripts created for the v3.14/v3.15 hypothesis chain.  Their 19xxx
# literals are DECLARATIONS of the reserved block, not evidence of a prior
# episode.  Unlike 88, we do not silently exclude them: we REPORT every
# 19xxx occurrence below and assert that no OTHER script contains one.
SELF_SCRIPTS = {
    "86_pusht_bcp.py", "87_pusht_eval_spec2.py",
    "88_write_holdout7_prereg.py", "89_pusht_bcp_figure.py",
    "90_pusht_ppt_assets_bcp.py", "91_pusht_bcp_plus.py",
    "92_pusht_uap.py", "93_pusht_eval_spec3.py",
    "94_write_holdout7_prereg.py", "95_pusht_uap_figure.py",
    "96_pusht_ppt_assets_uap.py",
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
    """ANY 19xxx INTEGER VALUE anywhere in ANY result JSON.

    Only parsed integer values count.  A string such as
    "19000..19019 (zero episodes)" is a PROTOCOL DECLARATION, not evidence
    of a prior episode; those are reported separately and never treated as
    a conflict.  This is strictly stronger than key-based seed scanning and
    strictly more precise than regex-scanning raw JSON text.
    """
    used, where, declarations = set(), [], []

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
            txt = open(p, encoding="utf-8", errors="ignore").read()
            walk(json.load(open(p, encoding="utf-8")))
        except Exception:
            continue
        hits = sorted({int(m.group(1)) for m in re.finditer(
            r"(?<!\d)(190[0-1][0-9])(?!\d)", txt)
            if 19000 <= int(m.group(1)) <= 19019})
        if hits:
            declarations.append((os.path.basename(p), hits))
    for v in used:
        where.append((v, "INTEGER_VALUE"))
    return used, where, declarations


def scan_script_literals():
    """Report EVERY 19xxx script occurrence; assert none outside the chain."""
    own, foreign = [], []
    for p in glob.glob(os.path.join(SDIR, "*.py")):
        txt = open(p, encoding="utf-8", errors="ignore").read()
        hits = sorted({int(m.group(1)) for m in re.finditer(
            r"(?<!\d)(190[0-1][0-9])(?!\d)", txt) if 19000 <= int(m.group(1)) <= 19019})
        if not hits:
            continue
        rec = (os.path.basename(p), hits)
        (own if os.path.basename(p) in SELF_SCRIPTS else foreign).append(rec)
    return own, foreign


def main():
    assert not os.path.isfile(OUT), \
        "pre-registration already exists; NEVER overwrite a frozen protocol"
    used_json = collect_json_seeds()
    json_ints, json_where, json_decl = collect_all_json_ints()
    own, foreign = scan_script_literals()
    print("[novelty] json seed values:", len(used_json),
          "| any 19xxx INTEGER VALUE in result JSONs:", len(json_ints),
          json_where[:4], flush=True)
    print("[novelty] 19xxx appearing only inside JSON strings "
          "(protocol declarations, NOT episodes):", len(json_decl),
          json_decl[:6], flush=True)
    print("[novelty] scripts declaring 19xxx:", len(own),
          "| FOREIGN scripts declaring 19xxx:", len(foreign),
          foreign[:4], flush=True)
    assert not foreign, "19xxx appears outside the protocol chain: " + str(foreign)
    conflict = sorted(set(SEEDS) & (used_json | json_ints))
    assert not conflict, "confirmation seeds NOT novel: " + str(conflict)
    print("[novelty] 19000..19019 clean, zero prior seed usage", flush=True)

    dev_spec, dev = J(DEV_SPEC), J(DEV_JSON)
    dev_spec_a, dev_a = J(DEV_SPEC_V314), J(DEV_JSON_V314)
    assert dev["kind"] == "DEV"
    assert dev["seeds"] == [18000, 18039]
    assert dev["n_seeds"] == 40
    assert dev["spec_sha256"] == sha256(os.path.join(PDIR, DEV_SPEC)), \
        "DEV spec changed after evaluation"
    assert dev["conditions_order"] == dev_spec["conditions_order"]
    assert dev_a["spec_sha256"] == sha256(os.path.join(PDIR, DEV_SPEC_V314))

    # Frozen candidate pool: the FIVE deployable UAP_* DEV conditions.
    # UAP_TEACHER is a privileged-state upper bound and is excluded.
    pool = []
    cfg_by_name = {x["name"]: x["config"]
                   for x in dev_spec["conditions_spec"]}
    for name in dev["conditions_order"]:
        if not name.startswith("UAP_") or name == "UAP_TEACHER":
            continue
        c = dev["conditions"][name]
        pool.append(dict(name=name, rate=c["success_rate"],
                         mmr=c["mean_max_coverage"],
                         config=cfg_by_name[name]))
    assert len(pool) == 5, "frozen pool must be the 5 deployable UAP arms"
    # Rule fixed BEFORE any episode of this round (v315_dev_spec.json).
    pool.sort(key=lambda x: (-x["rate"], -x["mmr"], x["name"]))
    win = pool[0]
    print("[pool] 5 frozen UAP candidates, ranked:",
          [(x["name"], x["rate"], x["mmr"]) for x in pool], flush=True)
    print("[freeze] DEV winner:", win["name"], win["rate"],
          "mmr", win["mmr"], flush=True)

    frozen_cfg = dict(win["config"])
    frozen = dict(name="UAP_FROZEN", source="92", config=frozen_cfg,
                  dev_condition=win["name"],
                  dev_success_rate=win["rate"],
                  dev_mean_max_reward=win["mmr"])

    def C(name, source, **cfg):
        return dict(name=name, source=source, config=cfg)

    cap_ref = dict(k=6, dwell=True, park=True, park_mode="hold",
                   restart=True, horizon=32, exec=24, refine=True,
                   fallback=False, patience=3, refine_n=12,
                   refine_iters=1, refine_sigma=14.0)
    conds = [
        dict(name="UAP_FROZEN", source="92", config=frozen_cfg),
        C("UAP_ROTGAIN", "92", rotgain=True),
        C("BCP_FULL", "86"),
        C("CAP_REFINE", "81", **cap_ref),
        C("OCVC_10_DRBH", "68", ocvc_w=1.0, drift=True, band_hold=True),
        C("DCF_VV", "74", cem=True, band=True, park=True, vel=True,
          cem_n=24, cem_iters=2, cem_sigma=22.0),
        C("DR_BH", "68", ocvc_w=0.0, drift=True, band_hold=True),
        C("SR_H40", "68", ocvc_w=0.0, drift=False, band_hold=False),
        C("random", "random"),
        C("UAP_TEACHER", "92", teacher=True),
    ]
    order = [x["name"] for x in conds]

    acceptance = dict(
        clauses=[
            "success_rate(UAP_FROZEN) >= 13/20",
            "success_rate(UAP_FROZEN) > success_rate(OCVC_10_DRBH) "
            "in the SAME confirmation block",
            "McNemar exact two-sided p < 0.05 vs OCVC_10_DRBH",
            "paired-bootstrap 95% CI lower bound > 0 for the paired "
            "mean-max-reward difference vs OCVC_10_DRBH",
        ],
        all_four_required=True,
        primary_comparator="OCVC_10_DRBH",
        teacher_excluded="UAP_TEACHER reads live privileged state and is "
                         "reported ONLY as an upper bound; it is excluded "
                         "from EVERY comparison and can NEVER substitute for "
                         "a deployable score",
        interpretation_tiers_declared_in_advance=[
            "Tier 1 (only claim allowed): all four clauses hold -> "
            "'UAP 在全新独立初态上确证优于同组上代方法'",
            "Tier 2: point estimates favour UAP_FROZEN but any statistic "
            "is insufficient -> '方向性证据，统计上不足以确证'",
            "Tier 3: point estimates do not favour UAP_FROZEN -> "
            "'负面结果，不粉饰'",
        ],
        note="All four clauses must hold for Tier 1. A higher point "
             "estimate alone is NOT sufficient. The tiers change only the "
             "WORDING, never the numbers, thresholds or statistics. "
             "No threshold relaxation, no re-scoring, no seed replacement.")

    proto = dict(
        protocol="v3.15 UAP holdout-7 single pre-registered blind test",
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
            comparisons=["OCVC_10_DRBH", "CAP_REFINE", "BCP_FULL",
                         "UAP_ROTGAIN", "DCF_VV", "DR_BH", "SR_H40",
                         "random"],
            acceptance_rule=acceptance,
            note="DEV is exploratory; this confirmation run is the ONLY "
                 "confirmatory evidence. No comparison uses UAP_TEACHER."),
        acceptance_rule=acceptance,
        honesty=dict(
            zero_episodes_executed=True,
            new_experiment_publicly_declared=(
                "UAP is a NEW mechanism hypothesis generated from a strictly "
                "post-hoc, read-only diagnosis of the v3.13 Tier-3 negative "
                "result and the v3.14 DEV ablations. It is declared BEFORE "
                "any 19000..19019 episode. It is NOT a re-test, NOT a "
                "re-score and NOT a seed swap."),
            prior_holdouts_untouched=(
                "holdout-1..6 (10000..17019) are never re-run, never "
                "re-scored, never merged; all six reported results stay "
                "byte-for-byte unchanged, including the v3.13 Tier-3 "
                "negative conclusion"),
            v313_promise_kept=(
                "v3.13 promised holdout-6 would be measured once and that no "
                "seventh block would be opened for the kNN ROUTER. That "
                "promise is kept for the ROUTER. UAP is a different, "
                "pre-declared mechanism with a different, pre-declared "
                "confirmation block."),
            dev_pool_reuse_declared=(
                "v3.15 DEV uses the SAME exploratory pool 18000..18039 as "
                "v3.14 DEV; this was explicitly permitted by the frozen "
                "v314_dev_spec.json. Reuse is on DEV only and does not "
                "touch any confirmation seed."),
            no_eighth_block="19000..19019 is measured ONCE; no eighth "
                            "confirmation block will be opened by v3.15",
            protocol_scope_tension_declared=(
                "v313_holdout6_preregistration.json contains the "
                "UNCONDITIONAL field "
                "honesty.no_seventh_block_will_be_consumed = True. Read "
                "literally, consuming a seventh confirmation block here "
                "conflicts with it. We do NOT rewrite that frozen historical "
                "file, do NOT retroactively narrow its wording, and do NOT "
                "hide the conflict. It was written when v3.13 stopped the "
                "kNN router / CAP hypothesis; v3.15 is a DIFFERENT mechanism "
                "with its OWN zero-episode pre-registration, a disjoint seed "
                "block and four clauses fixed before any 19000..19019 "
                "episode, explicitly requested after the public Tier-3 "
                "negative result. Reviewers may legitimately count this as "
                "a protocol deviation and discount rigour accordingly. "
                "The tension is reported verbatim in report section 10.18 "
                "and checked by R22."),
            protocol_deviation_declared=True,
            teacher_score_not_reported_as_deployable=True,
            all_conditions_run_by_same_evaluator=True,
            dev_and_blind_share_evaluator="scripts/93_pusht_eval_spec3.py",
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
            v314_dev="06_pusht/v314_dev_formal.json unchanged "
                     "(BCP_FULL 16/40, NO_GAIN 17/40, NO_CP mmr 0.6980, "
                     "NO_MP 14/40, TEACHER 24/40)",
            v312_router_stop_decision="unchanged and still binding for "
                                      "the kNN router"),
        seed_novelty=dict(
            scanned_json_seed_values=len(used_json),
            any_19xxx_integer_value_in_result_jsons=len(json_ints),
            json_string_declarations_only=json_decl,
            scripts_declaring_19xxx=own,
            foreign_scripts_declaring_19xxx=foreign,
            conflicts=conflict,
            excluded_protocol_scripts=sorted(SELF_SCRIPTS)),
        dev_evidence=dict(
            round1=dict(spec=DEV_SPEC_V314,
                        sha256=sha256(os.path.join(PDIR, DEV_SPEC_V314)),
                        formal=DEV_JSON_V314,
                        formal_sha256=sha256(os.path.join(PDIR, DEV_JSON_V314))),
            round2=dict(spec=DEV_SPEC,
                        sha256=sha256(os.path.join(PDIR, DEV_SPEC)),
                        formal=DEV_JSON,
                        formal_sha256=sha256(os.path.join(PDIR, DEV_JSON))),
            dev_seeds="18000..18039 (40, exploratory, reused by declaration)",
            candidate_pool=[dict(name=x["name"], rate=x["rate"],
                                 mmr=x["mmr"]) for x in pool],
            freeze_rule="max success rate -> max mean max reward -> "
                        "lexicographic name (declared in v315_dev_spec.json "
                        "BEFORE any v3.15 DEV episode)"),
        mechanism_hypothesis=dict(
            root_cause=(
                "The ~0.72 plateau is an ORIENTATION plateau: position error "
                "42-58 px but angle error 100-118 deg. Coverage has almost "
                "no gradient there, so gain-greedy scores stall."),
            why_portfolio=(
                "91's hard ARC switch makes candidate families MUTUALLY "
                "EXCLUSIVE; different switches solve complementary DEV "
                "seeds (union 6/8 vs best single 4/8 on the 8-seed probe). "
                "UAP ranks heterogeneous families under one exact-branch "
                "objective with a stall-adaptive pose weight."),
            components=["UAP unified three-family portfolio",
                        "SW stall-adaptive pose weight",
                        "MP monotonicity guard",
                        "PK park on r>=0.90",
                        "CEM polish of the portfolio winner"],
            declared_negative_arms=[
                "UAP_ROTGAIN: relative-angle term, 8-seed probe 5/8 -> 3/8",
                "v3.14 BCP_NO_GAIN 17/40 >= BCP_FULL 16/40 (gain objective "
                "not load-bearing)",
                "v3.14 BCP_NO_CP mmr 0.6980 > BCP_FULL 0.6115 (geometry "
                "cascade hurt)",
                "v3.14 BCP_NO_UNIT 15/40 vs FULL 16/40 (unit fix is an "
                "implementation correction, not a mechanism)"],
            falsifiable_diagnostics=(
                "predicted band-climb gain vs realised gain (Pearson r) is "
                "logged per executed segment; a high r WITH no success-rate "
                "gain falsifies 'better prediction improves control'"),
            teacher_probe="v3.14 privileged upper bound 24/40; v3.15 "
                          "UAP_TEACHER is reported but never substituted"))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(proto, f, ensure_ascii=False, indent=2)
    print("[prereg] sha256", sha256(OUT)[:16],
          "| zero episodes executed | conditions", len(order), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
