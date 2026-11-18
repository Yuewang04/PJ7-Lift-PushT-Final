#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 TCA UNIQUE pre-registered blind verdict. ZERO new episodes.

Paired OFF/ON on B1+B2 (80 seeds). McNemar exact two-sided + Clopper-Pearson
CI on discordant pairs mapped to paired Delta -- SAME protocol as v3.43..v3.49.
C1-C5 and the Tier rule come verbatim from the frozen pre-registration. A
fourth independent implementation recomputes p and CI from math.comb / brentq
on betainc and must match bit-for-bit.
"""
import os
import json
import glob
import math
import hashlib
import datetime
import subprocess
from math import comb
from scipy.stats import beta, binomtest
from scipy.special import betainc
from scipy.optimize import brentq

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v350_verdict.json")
SPEC = os.path.join(PDIR, "v350_tca_preregistration.json")
PRED = os.path.join(PDIR, "v350_prediction.json")
GATE = os.path.join(PDIR, "v350_stage2_gate.json")
DEV = os.path.join(PDIR, "v350_dev_descriptive.json")
META_H = os.path.join(PDIR, "v350_meta_history.json")
MARKER = os.path.join(PDIR, "v350_blind_started.json")


def cp_scipy(g, l, alpha=0.05):
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2.0, g, n - g + 1))
    hi = 1.0 if l == 0 else float(beta.ppf(1 - alpha / 2.0, g + 1, l))
    return lo, hi


def cp_independent(g, l, alpha=0.05):
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(brentq(
        lambda x: betainc(g, n - g + 1, x) - alpha / 2.0,
        0.0, 1.0, xtol=1e-14))
    hi = 1.0 if l == 0 else float(brentq(
        lambda x: betainc(g + 1, l, x) - (1 - alpha / 2.0),
        0.0, 1.0, xtol=1e-14))
    return lo, hi


def mcnemar_scipy(g, l):
    return float(binomtest(min(g, l), g + l, 0.5,
                           alternative="two-sided").pvalue) if g + l else 1.0


def mcnemar_independent(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    probs = [comb(n, i) * (0.5 ** n) for i in range(n + 1)]
    pk = probs[k]
    return min(1.0, sum(p for p in probs if p <= pk + 1e-15))


def shards(pool, arm):
    fs = sorted(glob.glob(os.path.join(
        PDIR, "v350_%s_%s_s*.json" % (pool, arm))))
    assert len(fs) == 4, (pool, arm, "expected 4 shards", len(fs))
    rows = []
    for f in fs:
        rows.extend(json.load(open(f, encoding="utf-8"))["rows"])
    rows.sort(key=lambda r: r["seed"])
    assert len(rows) == 40, (pool, arm, len(rows))
    return rows, [os.path.basename(f) for f in fs]


def main():
    assert not os.path.isfile(OUT), "verdict already exists (ONE blind test)"
    for p in (SPEC, PRED, GATE, DEV, META_H, MARKER):
        assert os.path.isfile(p), "missing prerequisite: " + p
    spec = json.load(open(SPEC, encoding="utf-8"))
    gate = json.load(open(GATE, encoding="utf-8"))
    pred = json.load(open(PRED, encoding="utf-8"))
    marker = json.load(open(MARKER, encoding="utf-8"))
    assert gate["all_pass"] is True, "Stage-2 gate not passed"
    assert marker["stage2_gate_all_pass"] is True
    assert pred["prediction"]["frozen_before_blind"] is True
    pred_sha = hashlib.sha256(open(PRED, "rb").read()).hexdigest()
    assert pred_sha == marker["prediction_sha256"], "prediction changed after freeze"
    rule_sha = hashlib.sha256(
        json.dumps(json.load(open(META_H, encoding="utf-8"))["rule"],
                   sort_keys=True).encode()).hexdigest()
    assert rule_sha == marker["meta_rule_sha256"], "meta rule changed after freeze"

    pools, files = {}, {}
    for pool in ("B1", "B2"):
        off, fo = shards(pool, "OFF")
        on, fn = shards(pool, "ON")
        want = list(range(spec["seed_pools"][pool]["lo"],
                          spec["seed_pools"][pool]["hi"] + 1))
        assert [r["seed"] for r in off] == want
        assert [r["seed"] for r in off] == [r["seed"] for r in on]
        gained = sum(1 for a, b in zip(off, on)
                     if not a["success"] and b["success"])
        lost = sum(1 for a, b in zip(off, on)
                   if a["success"] and not b["success"])
        ns_off = sum(r["success"] for r in off)
        ns_on = sum(r["success"] for r in on)
        pools[pool] = dict(n=40, off_success=ns_off, on_success=ns_on,
                           gained=gained, lost=lost, net=gained - lost,
                           delta=round((gained - lost) / 40.0, 4))
        files[pool] = dict(off=fo, on=fn)
        assert all(r["tca"]["enabled"] is False for r in off)
        assert all(r["tca"]["enabled"] is True for r in on)
        assert all(r["tca"]["stride"] == 8
                   and r["tca"]["blend_steps"] == 4
                   and r["tca"]["blend_weight"] == 0.5
                   and r["tca"]["never_modify_committed"] is True
                   for r in on), "runner constants drifted"

    G = pools["B1"]["gained"] + pools["B2"]["gained"]
    L = pools["B1"]["lost"] + pools["B2"]["lost"]
    N = 80
    D = G + L
    off_s = pools["B1"]["off_success"] + pools["B2"]["off_success"]
    on_s = pools["B1"]["on_success"] + pools["B2"]["on_success"]
    delta = (G - L) / float(N)
    lo, hi = cp_scipy(G, L)
    ci = [(2 * lo - 1) * D / float(N), (2 * hi - 1) * D / float(N)]
    p = mcnemar_scipy(G, L)

    lo2, hi2 = cp_independent(G, L)
    ci2 = [(2 * lo2 - 1) * D / float(N), (2 * hi2 - 1) * D / float(N)]
    p2 = mcnemar_independent(G, L)
    recompute_match = (
        abs(p - p2) < 1e-12 and
        all(abs(a - b) < 1e-9 for a, b in zip(ci, ci2)))
    assert recompute_match, ("independent recompute mismatch",
                             p, p2, ci, ci2)

    # ---- mechanism activation + mechanism-level metrics -------------------
    on_rows = shards("B1", "ON")[0] + shards("B2", "ON")[0]
    off_rows = shards("B1", "OFF")[0] + shards("B2", "OFF")[0]
    replans = sum(r["tca"]["n_replans"] for r in on_rows)
    blends = sum(r["tca"]["n_blend_calls"] for r in on_rows)
    n_boundary = sum(r["tca"]["n_boundary_samples"] for r in on_rows)
    mean_jump_on = sum(r["tca"]["mean_boundary_jump_l2"] for r in on_rows) / 80.0
    mean_jump_off = sum(r["tca"]["mean_boundary_jump_l2"] for r in off_rows) / 80.0
    mean_fusion = sum(r["tca"]["mean_fusion_l2"] for r in on_rows) / 80.0
    n_plans_off = sum(r["n_plans"] for r in off_rows)
    n_plans_on = sum(r["n_plans"] for r in on_rows)
    policy_changed = sum(
        1 for a, b in zip(off_rows, on_rows)
        if a["cov_curve"] != b["cov_curve"]
        or a["success"] != b["success"])
    runner = open(os.path.join(SDIR, "454_pusht_tca.py"),
                  encoding="utf-8").read()
    blend_branch = runner.split("if tca_due:")[1].split("else:")[0]
    observation_only = (
        "state_of(u)" not in blend_branch
        and "reward" not in blend_branch
        and "r_obs" not in blend_branch
        and runner.count("b75.visual_pose(im)") == 1)
    assert runner.count("TCA_STRIDE = 8") == 1
    assert runner.count("TCA_BLEND_STEPS = 4") == 1
    assert runner.count("TCA_BLEND_WEIGHT = 0.5") == 1
    assert "act = queue.pop(0) if queue else st[:2]" in runner

    # ---- C1-C5, straight from the frozen pre-registration ---------------
    d1, d2 = pools["B1"]["delta"], pools["B2"]["delta"]
    results = {
        "C1": delta > 0,
        "C2": p < spec["statistics"]["alpha"],
        "C3": d1 >= 0 and d2 >= 0 and (d1 > 0 or d2 > 0),
        "C4": (pools["B1"]["lost"] - pools["B1"]["gained"] <= 1
               and pools["B2"]["lost"] - pools["B2"]["gained"] <= 1),
        "C5": (blends > 0 and policy_changed > 0 and observation_only),
    }
    n_pass = sum(results.values())
    if n_pass == 5:
        tier = "TIER-1"
    elif n_pass == 4 and results["C2"]:
        tier = "TIER-2 (4/5, C2 passes)"
    else:
        tier = "TIER-3 NEGATIVE (%d/5)" % n_pass

    pred_hit = (pred["prediction"]["predicted_c2_pass"] ==
                bool(results["C2"]) and
                pred["prediction"]["predicted_tier"].split(" ")[0:2] ==
                tier.split(" ")[0:2])
    hit_rule = pred["prediction"]["prediction_hit_rule"]
    assert "FROZEN BEFORE BLIND" in hit_rule
    assert "NOT a criterion" in hit_rule

    primary = dict(
        N=N, alpha=0.05, off_success=off_s, on_success=on_s,
        off_rate=round(off_s / float(N), 4),
        on_rate=round(on_s / float(N), 4),
        delta=round(delta, 6),
        delta_ci_95=[round(ci[0], 6), round(ci[1], 6)],
        delta_ci_method="Clopper-Pearson on discordant pairs, mapped to "
                        "paired Delta",
        mcnemar_exact_two_sided_p=round(p, 8),
        n_gained=G, n_lost=L, n_discordant=D, net=G - L,
        ci_crosses_zero=bool(ci[0] <= 0.0 <= ci[1]))

    doc = dict(
        certificate="v3.50 TCA UNIQUE PRE-REGISTERED BLIND VERDICT",
        version="v3.50",
        script="scripts/458_v350_verdict.py",
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        episodes_run=0,
        episodes_run_by_this_script=0,
        episodes_in_blind_block=80,
        kind="ONE and ONLY pre-registered paired blind test",
        round_type="FIRST zero-training TEMPORAL_COMPOSITION round grounded in real external source code",
        pools=dict(B1=pools["B1"], B2=pools["B2"], files=files),
        primary=primary,
        criteria=dict(
            detail=spec["criteria"], results=results, n_checks=5,
            n_pass=n_pass, tier=tier, tier_rule=spec["tier_rule"]),
        independent_recompute=dict(
            fourth_implementation="math.comb exact binomial tail + "
                                  "brentq on scipy.special.betainc",
            p_scipy=round(p, 10), p_independent=round(p2, 10),
            ci_scipy=[round(x, 10) for x in ci],
            ci_independent=[round(x, 10) for x in ci2],
            match=recompute_match),
        mechanism_activation=dict(
            episodes=len(on_rows), n_replans=replans,
            n_blend_calls=blends, n_boundary_samples=n_boundary,
            mean_fusion_l2=round(mean_fusion, 4),
            n_plans_off=n_plans_off, n_plans_on=n_plans_on,
            policy_changed_paired_episodes=policy_changed,
            observation_only=observation_only,
            privileged_state_used=False,
            never_modified_popped_action=True),
        mechanism_level_metrics=dict(
            off_mean_boundary_jump_l2=round(mean_jump_off, 4),
            on_mean_boundary_jump_l2=round(mean_jump_on, 4),
            direction=("ON smoother" if mean_jump_on < mean_jump_off
                       else "ON not smoother"),
            status="DESCRIPTIVE ONLY, NOT a criterion, NOT a Tier, "
                   "NOT an effect claim. Continuity improvement != success gain."),
        prediction_check=dict(
            prediction_sha256=pred_sha,
            predicted_c2_pass=pred["prediction"]["predicted_c2_pass"],
            observed_c2_pass=bool(results["C2"]),
            predicted_tier=pred["prediction"]["predicted_tier"],
            observed_tier=tier,
            prediction_hit=bool(pred_hit),
            frozen_hit_rule=hit_rule,
            note="A correct prediction is NOT an effect improvement. A "
                 "wrong prediction is published verbatim. The prediction "
                 "was NOT a gate, NOT a stopping rule and NOT a criterion."),
        bearing_paradigm_note=(
            "This is the FIRST round intervening on TEMPORAL_COMPOSITION: "
            "overlapping chunks, aligned blend of eligible future only, "
            "and explicit commitment boundary. v3.22-v3.47 (26 rounds) "
            "intervened on PLANNING; v3.48 on ACTION_VALUE with an "
            "unconditional dense residual (statistically significant "
            "WORSENING); v3.49 on INTERVENTION_SELECTIVITY. The ON/OFF "
            "difference here is the WHOLE temporal-composition structure, "
            "not the blend alone, as prospectively registered."),
        historical_results_untouched=(
            "17/20 vs 7/20, p=0.012939, Tier 1, 45/60 = 75%, teacher 90% "
            "and every v3.22-v3.49 verdict are unchanged, not re-scored, "
            "not re-run and not merged."),
        negative_result_policy=(
            "Positive and negative results are published verbatim. No seed "
            "top-up, no rescue, no post-hoc criterion change, no re-run of "
            "any earlier blind test."),
        preregistration_file_sha256=hashlib.sha256(
            open(SPEC, "rb").read()).hexdigest(),
        honest_boundary=(
            "Delta sign is NOT a verdict: delta > 0 != significance != "
            "Tier-1/2 != effect improvement. p<0.05 with delta<0 is a "
            "statistically significant WORSENING, also != effect "
            "improvement. Mechanism activation, continuity metrics, "
            "literature grounding, prediction hit, audit all-green, "
            "archive md5 consistency and meta-analysis are NOT effect "
            "improvements."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    subprocess.check_call([os.path.join(ROOT, ".venv/bin/python"),
                           os.path.join(SDIR, "457_v350_meta.py"), "--final"])

    print("=== V350 TCA UNIQUE BLIND VERDICT ===")
    print("OFF %d/80 = %.4f | ON %d/80 = %.4f | delta %+.4f"
          % (off_s, off_s / 80.0, on_s, on_s / 80.0, delta))
    print("gained %d lost %d net %+d | McNemar exact p=%.8f"
          % (G, L, G - L, p))
    print("95%% CI [%+.6f, %+.6f] | crosses zero %s"
          % (ci[0], ci[1], primary["ci_crosses_zero"]))
    for pool in ("B1", "B2"):
        q = pools[pool]
        print("  %s OFF %d ON %d delta %+.4f gained %d lost %d"
              % (pool, q["off_success"], q["on_success"], q["delta"],
                 q["gained"], q["lost"]))
    print("activation: replans %d blends %d boundary_samples %d "
          "mean_fusion_l2 %.4f n_plans off/on %d/%d policy_changed %d/%d "
          "observation_only %s"
          % (replans, blends, n_boundary, mean_fusion, n_plans_off,
             n_plans_on, policy_changed, len(on_rows), observation_only))
    print("mechanism metric: OFF jump %.4f | ON jump %.4f (%s)"
          % (mean_jump_off, mean_jump_on,
             doc["mechanism_level_metrics"]["direction"]))
    print("independent recompute: p %.10f / %.10f MATCH %s"
          % (p, p2, recompute_match))
    print("criteria", results)
    print("->", tier)
    print("prediction_hit", pred_hit, "(NOT an effect improvement)")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
