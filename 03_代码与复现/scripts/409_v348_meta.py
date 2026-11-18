#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.48 six-round same-protocol meta-analysis.

--history  : BEFORE the blind test, freeze the SIX-round pooling rule and
             record the five completed rounds.  ZERO episodes.
--final    : AFTER the unique blind test, add v3.48 and apply the FROZEN rule.

DESCRIPTIVE ONLY.  Cannot change any single-round Tier, cannot be a stopping
rule, cannot be an effect improvement.
"""
import os
import sys
import json
import math
import hashlib
import datetime
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
HIST = os.path.join(PDIR, "v348_meta_history.json")
FINAL = os.path.join(PDIR, "v348_meta_final.json")
META5 = os.path.join(PDIR, "v347_meta_final.json")
VERDICT = os.path.join(PDIR, "v348_verdict.json")

RULE = {
    "kind": "FIXED_EFFECT_POOLING_OF_DISCORDANT_PAIRS",
    "inclusion": (
        "all six rounds v3.43..v3.48 included regardless of outcome; no "
        "post-hoc exclusion; inclusion frozen BEFORE the v3.48 blind test"),
    "rounds": ["v3.43 piBMA", "v3.44 TDB", "v3.45 ORB",
               "v3.46 TBF", "v3.47 CEP", "v3.48 CLC"],
    "protocol_requirement": {
        "N": 80, "alpha": 0.05,
        "test": "McNemar exact two-sided on discordant pairs",
        "ci": "Clopper-Pearson on discordant pairs, mapped to paired Delta",
    },
    "pooling_formula": (
        "G = sum(n_gained), L = sum(n_lost), N_tot = sum(N); "
        "delta_pooled = (G - L) / N_tot; p_hat = G / (G + L); "
        "Clopper-Pearson CI [lo, hi] on p_hat with n = G + L; "
        "mapped delta CI = [(2*lo - 1), (2*hi - 1)] * (G + L) / N_tot"),
    "heterogeneity": (
        "Cochran Q / I2 on inverse-variance weighted per-round deltas; "
        "DESCRIPTIVE ONLY, never used to re-weight the pooled delta or to "
        "change any Tier"),
    "cannot_change_any_tier": True,
    "descriptive_only": True,
    "not_a_stopping_rule": True,
}


def cp(g, l, alpha=0.05):
    """Clopper-Pearson two-sided on G/(G+L)."""
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2.0, g, n - g + 1))
    hi = 1.0 if l == 0 else float(beta.ppf(1.0 - alpha / 2.0, g + 1, l))
    return lo, hi


def mcnemar(g, l):
    return float(binomtest(min(g, l), g + l, 0.5,
                           alternative="two-sided").pvalue) if g + l else 1.0


def pool(rounds):
    G = sum(r["n_gained"] for r in rounds)
    L = sum(r["n_lost"] for r in rounds)
    N = sum(r["N"] for r in rounds)
    D = G + L
    lo, hi = cp(G, L)
    d = (G - L) / float(N)
    ci = [(2 * lo - 1) * D / float(N), (2 * hi - 1) * D / float(N)]
    # Cochran Q / I2 on inverse-variance weighted deltas
    ws, ds = [], []
    for r in rounds:
        v = (1.0 - r["delta"] ** 2) / r["N"] if r["N"] else 1.0
        w = 1.0 / max(v, 1e-12)
        ws.append(w)
        ds.append(r["delta"])
    mu = sum(w * x for w, x in zip(ws, ds)) / sum(ws)
    Q = float(sum(w * (x - mu) ** 2 for w, x in zip(ws, ds)))
    df = len(rounds) - 1
    I2 = max(0.0, (Q - df) / Q) if Q > 0 else 0.0
    return dict(
        n_rounds=len(rounds), n_paired_seeds=N,
        n_gained=G, n_lost=L, n_discordant=D,
        delta_pooled=round(d, 6),
        delta_ci_95=[round(ci[0], 6), round(ci[1], 6)],
        ci_crosses_zero=bool(ci[0] <= 0.0 <= ci[1]),
        mcnemar_exact_two_sided_p=round(mcnemar(G, L), 8),
        all_single_round_cis_cross_zero=all(
            r["ci"][0] <= 0.0 <= r["ci"][1] for r in rounds),
        n_single_round_tier1_or_2=sum(
            1 for r in rounds if "TIER-1" in r["tier"]
            or "TIER-2" in r["tier"]),
        heterogeneity=dict(
            cochran_Q=round(Q, 5), df=df, I2=round(I2, 6),
            inverse_variance_delta=round(mu, 6),
            note="descriptive only; NOT used to re-weight the pooled delta "
                 "and NOT used to change any Tier"),
        honest_boundary=(
            "A pooled CI that does not cross zero would still NOT be an "
            "effect improvement for any individual round.  Meta-analysis is "
            "a structural diagnosis and CANNOT change any Tier.  Delta sign "
            "is NOT a verdict."))


def main():
    final = "--final" in sys.argv
    rule_sha = hashlib.sha256(
        json.dumps(RULE, sort_keys=True, ensure_ascii=False).encode(
            "utf-8")).hexdigest()
    m5 = json.load(open(META5, encoding="utf-8"))
    rounds = [dict(r) for r in m5["rounds"]]
    assert len(rounds) == 5, "expected five completed rounds"
    assert all(r["N"] == 80 for r in rounds)

    if not final:
        assert not os.path.isfile(VERDICT), (
            "history rule must be frozen BEFORE the blind verdict")
        assert not os.path.isfile(HIST), "history rule already frozen"
        doc = dict(
            version="v3.48",
            script="scripts/409_v348_meta.py",
            kind="SIX_ROUND_SAME_PROTOCOL_META_ANALYSIS_RULE_FROZEN_PRE_BLIND",
            created_utc=datetime.datetime.utcnow().isoformat() + "Z",
            episodes_run=0,
            episodes_run_by_this_script=0,
            registered_before_blind=True,
            rule=RULE,
            rule_sha256=rule_sha,
            completed_rounds_before_blind=rounds,
            pooled_five_rounds_reference=pool(rounds),
            sixth_round_status="NOT YET RUN; will be added only after the "
                               "unique pre-registered blind test",
            honest_boundary=(
                "Rule frozen before blind.  DESCRIPTIVE ONLY; cannot change "
                "any Tier; not a stopping rule; not an effect improvement."),
        )
        with open(HIST, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
        print("=== V348 SIX-ROUND META RULE FROZEN PRE-BLIND ===")
        print("rule_sha256", rule_sha)
        print("five completed rounds included; sixth NOT yet run")
        p = doc["pooled_five_rounds_reference"]
        print("five-round reference delta %.6f CI %s p %.8f"
              % (p["delta_pooled"], p["delta_ci_95"],
                 p["mcnemar_exact_two_sided_p"]))
        print("episodes_run 0 | ->", HIST)
        return

    # ---- FINAL -----------------------------------------------------------
    assert os.path.isfile(HIST), "history rule must be frozen first"
    hist = json.load(open(HIST, encoding="utf-8"))
    assert hist["rule_sha256"] == rule_sha, "meta rule changed after blind"
    assert not os.path.isfile(FINAL), "final meta already written"
    V = json.load(open(VERDICT, encoding="utf-8"))
    pr = V["primary"]
    rounds.append(dict(
        label="v3.48 CLC", file="v348_verdict.json", N=pr["N"],
        delta=pr["delta"], ci=pr["delta_ci_95"],
        p=pr["mcnemar_exact_two_sided_p"],
        n_gained=pr["n_gained"], n_lost=pr["n_lost"],
        n_discordant=pr["n_discordant"],
        off_success=pr["off_success"], on_success=pr["on_success"],
        tier=V["criteria"]["tier"],
        ci_crosses_zero=bool(pr["delta_ci_95"][0] <= 0.0 <=
                             pr["delta_ci_95"][1])))
    p = pool(rounds)
    doc = dict(
        version="v3.48",
        script="scripts/409_v348_meta.py",
        kind="SIX_ROUND_SAME_PROTOCOL_META_ANALYSIS_FINAL",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0,
        episodes_run_by_this_script=0,
        registered_before_blind=True,
        rule=RULE,
        rule_sha256=rule_sha,
        history_rule_sha256=hist["rule_sha256"],
        rounds=rounds,
        pooled=p,
        statistical_note=(
            "Same protocol as every included round.  NOT comparable to older "
            "Wilson / Newcombe blocks.  This is a structural diagnosis of the "
            "load-bearing-variable family, DESCRIPTIVE ONLY, not a stopping "
            "rule, not a criterion, and cannot change any Tier."),
        honest_boundary=(
            "Meta-analysis is DESCRIPTIVE ONLY and cannot change any Tier.  "
            "Delta sign is NOT a verdict: a positive Delta does not mean "
            "significance, Tier-1/2, or effect improvement."),
    )
    with open(FINAL, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V348 SIX-ROUND META FINAL ===")
    for r in rounds:
        print("  %-14s delta %+.4f CI [%+.4f,%+.4f] p %.6f %s"
              % (r["label"], r["delta"], r["ci"][0], r["ci"][1],
                 r["p"], r["tier"]))
    print("POOLED delta %+.6f CI [%+.6f,%+.6f] p %.8f cross0=%s"
          % (p["delta_pooled"], p["delta_ci_95"][0],
             p["delta_ci_95"][1], p["mcnemar_exact_two_sided_p"],
             p["ci_crosses_zero"]))
    print("Q %.4f df %d I2 %.4f | all_single_cross0 %s"
          % (p["heterogeneity"]["cochran_Q"], p["heterogeneity"]["df"],
             p["heterogeneity"]["I2"], p["all_single_round_cis_cross_zero"]))
    print("DESCRIPTIVE ONLY; cannot change any Tier | ->", FINAL)


if __name__ == "__main__":
    main()
