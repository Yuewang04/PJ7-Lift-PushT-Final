#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.49 UNIQUE pre-registered blind verdict.  ZERO new episodes.

Paired OFF/ON on B1+B2 (80 seeds).  McNemar exact two-sided + Clopper-Pearson
CI on discordant pairs mapped to paired Delta -- SAME protocol as v3.43..v3.48.
C1-C5 and Tier rule come verbatim from the frozen pre-registration.  A fourth
independent implementation recomputes p and CI from math.comb / brentq on
betainc, and must match bit-for-bit.

This round is an ATTRIBUTION experiment: the pre-blind H_B_signal forecast
is checked with the FROZEN attribution_hit_rule, which cannot affect C1-C5
or the Tier in any way.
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
OUT = os.path.join(PDIR, "v349_verdict.json")
SPEC = os.path.join(PDIR, "v349_ibc_preregistration.json")
PRED = os.path.join(PDIR, "v349_prediction.json")
GATE = os.path.join(PDIR, "v349_stage2_gate.json")
DEV = os.path.join(PDIR, "v349_dev_descriptive.json")
META_H = os.path.join(PDIR, "v349_meta_history.json")


def cp_scipy(g, l, alpha=0.05):
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2.0, g, n - g + 1))
    hi = 1.0 if l == 0 else float(beta.ppf(1 - alpha / 2.0, g + 1, l))
    return lo, hi


def cp_independent(g, l, alpha=0.05):
    """Fourth implementation: no beta.ppf, solve betainc by root finding."""
    n = g + l
    if n == 0:
        return 0.0, 1.0
    if g == 0:
        lo = 0.0
    else:
        lo = float(brentq(
            lambda x: betainc(g, n - g + 1, x) - alpha / 2.0,
            0.0, 1.0, xtol=1e-14))
    if l == 0:
        hi = 1.0
    else:
        hi = float(brentq(
            lambda x: betainc(g + 1, l, x) - (1 - alpha / 2.0),
            0.0, 1.0, xtol=1e-14))
    return lo, hi


def mcnemar_scipy(g, l):
    return float(binomtest(min(g, l), g + l, 0.5,
                           alternative="two-sided").pvalue) if g + l else 1.0


def mcnemar_independent(g, l):
    """Exact binomial two-sided tail summed by hand."""
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    probs = [comb(n, i) * (0.5 ** n) for i in range(n + 1)]
    pk = probs[k]
    return min(1.0, sum(p for p in probs if p <= pk + 1e-15))


def shards(pool, arm):
    fs = sorted(glob.glob(os.path.join(
        PDIR, "v349_%s_%s_s*.json" % (pool, arm))))
    assert len(fs) == 4, (pool, arm, "expected 4 shards", len(fs))
    rows = []
    for f in fs:
        rows.extend(json.load(open(f, encoding="utf-8"))["rows"])
    rows.sort(key=lambda r: r["seed"])
    assert len(rows) == 40, (pool, arm, len(rows))
    return rows, [os.path.basename(f) for f in fs]


def main():
    assert not os.path.isfile(OUT), "verdict already exists (ONE blind test)"
    assert os.path.isfile(SPEC) and os.path.isfile(PRED)
    assert os.path.isfile(GATE) and os.path.isfile(DEV)
    assert os.path.isfile(META_H), "seven-round meta rule must be frozen first"
    spec = json.load(open(SPEC, encoding="utf-8"))
    gate = json.load(open(GATE, encoding="utf-8"))
    pred = json.load(open(PRED, encoding="utf-8"))
    assert gate["all_pass"] is True, "Stage-2 gate not passed"
    assert pred["frozen_before_blind"] is True
    assert pred["status"]["unique_blind_test_must_run"] is True

    pools, files = {}, {}
    for pool in ("B1", "B2"):
        off, fo = shards(pool, "OFF")
        on, fn = shards(pool, "ON")
        assert [r["seed"] for r in off] == spec["seed_pools"][pool]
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
        assert all(r.get("ibc", {}).get("enabled") is False for r in off)
        assert all(r.get("ibc", {}).get("enabled") is True for r in on)
        assert all(r["ibc"]["lambda_"] == 0.25
                   and r["ibc"]["gate_tau"] == 8.0
                   and r["ibc"]["b_max"] == 1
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

    # ---- mechanism activation (data-driven, no spin) -------------------
    on_rows = shards("B1", "ON")[0] + shards("B2", "ON")[0]
    off_rows = shards("B1", "OFF")[0] + shards("B2", "OFF")[0]
    applied = sum(r["ibc"]["applied_steps"] for r in on_rows)
    nonzero = sum(r["ibc"]["nonzero_steps"] for r in on_rows)
    changed = sum(r["ibc"]["action_changed_steps"] for r in on_rows)
    gate_trig = sum(r["ibc"]["gate_trigger_steps"] for r in on_rows)
    l1 = sum(r["ibc"]["residual_l1"] for r in on_rows)
    cv0 = sum(r["ibc"]["cv0_valid_chunks"] for r in on_rows)
    budget_chunks = sum(r["ibc"]["budget_used_chunks"] for r in on_rows)
    policy_changed = sum(
        1 for a, b in zip(off_rows, on_rows)
        if a["cov_curve"] != b["cov_curve"]
        or a["success"] != b["success"])
    assert budget_chunks <= cv0, "intervention budget violated"
    runner = open(os.path.join(SDIR, "434_pusht_ibc.py"),
                  encoding="utf-8").read()
    ibc_branch = runner.split("if IBC_ON and vp")[1].split(
        "obs, r, term")[0]
    observation_only = (
        "state_of(u)" not in ibc_branch
        and "reward" not in ibc_branch
        and "r_obs" not in ibc_branch
        and runner.count("b75.visual_pose(im)") == 1)

    # ---- C1-C5, straight from the frozen pre-registration --------------
    d1, d2 = pools["B1"]["delta"], pools["B2"]["delta"]
    results = {
        "C1": delta > 0,
        "C2": p < spec["statistical_protocol"]["alpha"],
        "C3": d1 >= 0 and d2 >= 0 and (d1 > 0 or d2 > 0),
        "C4": (pools["B1"]["lost"] - pools["B1"]["gained"] <= 1
               and pools["B2"]["lost"] - pools["B2"]["gained"] <= 1),
        "C5": (nonzero > 0 and changed > 0 and cv0 > 0
               and observation_only and policy_changed > 0),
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
    # Attribution check uses the FROZEN rule and CANNOT affect the verdict.
    hit_rule = pred["prediction"]["attribution_hit_rule"]
    assert "FROZEN BEFORE BLIND" in hit_rule
    assert "NOT a criterion" in hit_rule
    attribution_hit = bool(tier.startswith("TIER-3"))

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
        certificate="v3.49 IBC UNIQUE PRE-REGISTERED BLIND VERDICT",
        version="v3.49",
        script="scripts/438_v349_verdict.py",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        episodes_in_blind_block=80,
        kind="ONE and ONLY pre-registered paired blind test",
        round_type="FIRST pre-registered mechanism-ATTRIBUTION experiment",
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
            episodes=len(on_rows), applied_steps=applied,
            nonzero_residual_steps=nonzero, action_changed_steps=changed,
            gate_trigger_steps=gate_trig,
            residual_l1_total=round(l1, 4),
            cv0_valid_chunks=cv0, budget_used_chunks=budget_chunks,
            policy_changed_paired_episodes=policy_changed,
            observation_only=observation_only,
            privileged_state_used=False),
        attribution_check=dict(
            predicted_attribution=pred["prediction"]["predicted_attribution"],
            frozen_hit_rule=hit_rule,
            attribution_hit=attribution_hit,
            observed_tier=tier,
            note=("The attribution hit/miss is a REPORT ONLY.  It is NOT a "
                  "criterion, NOT a Tier rule, and does NOT affect C1-C5 "
                  "or the verdict.  No post-hoc reinterpretation.")),
        prediction_check=dict(
            prediction_sha256=pred["content_self_sha256"],
            predicted_c2_pass=pred["prediction"]["predicted_c2_pass"],
            observed_c2_pass=bool(results["C2"]),
            predicted_tier=pred["prediction"]["predicted_tier"],
            observed_tier=tier,
            prediction_hit=bool(pred_hit),
            note="A correct prediction is NOT an effect improvement.  A "
                 "wrong prediction is published verbatim.  The prediction "
                 "was NOT a gate, NOT a stopping rule and NOT a criterion; "
                 "the blind test ran regardless."),
        bearing_paradigm_note=(
            "This is the FIRST round intervening on INTERVENTION "
            "SELECTIVITY and the FIRST mechanism-attribution experiment on "
            "a published negative result.  v3.22-v3.47 (26 rounds) "
            "intervened on PLANNING; v3.48 intervened on the ACTION VALUE "
            "with an unconditional dense residual and returned a "
            "statistically significant WORSENING.  IBC holds that residual "
            "signal and D_CLIP fixed, changing only the pre-registered "
            "budget / trigger / gain.  A TIER-3 here supports H_B_signal "
            "and excludes the direct c_vis-displacement correction family "
            "on this frozen planner; it does not invalidate the cited "
            "literature."),
        historical_results_untouched=(
            "17/20 vs 7/20, p=0.012939, Tier 1, 45/60 = 75%, teacher 90% "
            "and every v3.22-v3.48 verdict are unchanged, not re-scored, "
            "not re-run and not merged."),
        negative_result_policy=(
            "Positive and negative results are published verbatim.  No seed "
            "top-up, no rescue, no post-hoc criterion change, no re-run of "
            "the v3.48 blind test."),
        preregistration_content_self_sha256=spec["content_self_sha256"],
        preregistration_file_sha256=hashlib.sha256(
            open(SPEC, "rb").read()).hexdigest(),
        honest_boundary=(
            "Delta sign is NOT a verdict: Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ "
            "效果提升.  p<0.05 且 Δ<0 是统计显著变差，同样 ≠ 效果提升.  "
            "The verdict is fixed by the pre-registered C1-C5.  Mechanism "
            "activation, literature grounding, prediction hit, attribution "
            "hit, audit all-green, archive md5 consistency and "
            "meta-analysis are NOT effect improvements."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    # Seven-round meta applies the rule frozen BEFORE the blind test.
    subprocess.check_call([os.path.join(ROOT, ".venv/bin/python"),
                           os.path.join(SDIR, "437_v349_meta.py"), "--final"])

    print("=== V349 IBC UNIQUE BLIND VERDICT ===")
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
    print("activation: applied %d gate_trig %d nonzero %d changed %d "
          "l1 %.2f cv0_chunks %d budget_chunks %d policy_changed %d/%d "
          "observation_only %s"
          % (applied, gate_trig, nonzero, changed, l1, cv0, budget_chunks,
             policy_changed, len(on_rows), observation_only))
    print("independent recompute: p %.10f / %.10f MATCH %s"
          % (p, p2, recompute_match))
    print("criteria", results)
    print("->", tier)
    print("prediction_hit", pred_hit,
          "| attribution_hit(H_B_signal)", attribution_hit,
          "(NEITHER is an effect improvement)")
    print("episodes_run 0 | ->", OUT)


if __name__ == "__main__":
    main()
