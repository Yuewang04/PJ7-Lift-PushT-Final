#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""378 - Five-round SAME-PROTOCOL fixed-effect meta-analysis. ZERO episodes.

The four already-published blind verdicts v3.43 / v3.44 / v3.45 / v3.46 and
the forthcoming v3.47 verdict all use the IDENTICAL protocol:

  N = 80 paired seeds, paired McNemar exact two-sided,
  95% CI = Clopper-Pearson on discordant pairs mapped to paired Delta.

This script FREEZES the pooling rule BEFORE the v3.47 blind test (history
mode, writes 06_pusht/v347_meta_history.json), and later applies the SAME
frozen rule including v3.47 (--final, writes
06_pusht/v347_meta_final.json).

Hard red lines:
  * ALL five rounds are included regardless of outcome; no post-hoc exclusion.
  * Meta-analysis is DESCRIPTIVE ONLY, not a stopping rule, and cannot
    change any single round's Tier, delta, p, CI or published verdict.
  * A pooled result is never written as an effect improvement.
  * ZERO environment episodes; only already-frozen JSON certificates.
"""
import os
import json
import math
import sys
import hashlib
import datetime
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
HIST = os.path.join(PDIR, "v347_meta_history.json")
FINAL = os.path.join(PDIR, "v347_meta_final.json")

CI_LABEL = ("Clopper-Pearson on discordant pairs, mapped to paired Delta")
ROUNDS = [
    dict(label="v3.43 piBMA", file="v343_verdict.json"),
    dict(label="v3.44 TDB", file="v344_verdict.json"),
    dict(label="v3.45 ORB", file="v345_verdict.json"),
    dict(label="v3.46 TBF", file="v346_verdict.json"),
]

RULE = dict(
    kind="FIXED_EFFECT_POOLING_OF_DISCORDANT_PAIRS",
    inclusion=("all five rounds v3.43..v3.47 included regardless of "
               "outcome; no post-hoc exclusion; inclusion frozen BEFORE "
               "the v3.47 blind test"),
    protocol_requirement=dict(
        N=80, alpha=0.05,
        test="McNemar exact two-sided on discordant pairs",
        ci=CI_LABEL),
    pooling_formula=(
        "G = sum(n_gained), L = sum(n_lost), N_tot = sum(N); "
        "delta_pooled = (G - L) / N_tot; "
        "p_hat = G / (G + L); "
        "Clopper-Pearson CI [lo, hi] on p_hat with n = G + L; "
        "mapped delta CI = [(2*lo - 1), (2*hi - 1)] * (G + L) / N_tot; "
        "two-sided exact p = binomtest(G, G + L, 0.5).two-sided"),
    heterogeneity=(
        "var_i = ((ci_hi_i - ci_lo_i) / (2 * 1.959964))**2; "
        "w_i = 1 / var_i; "
        "delta_iv = sum(w_i * delta_i) / sum(w_i); "
        "Q = sum(w_i * (delta_i - delta_iv)**2) with df = k - 1; "
        "I2 = max(0, (Q - df) / Q) if Q > 0 else 0"),
    descriptive_only=True,
    not_a_stopping_rule=True,
    cannot_change_any_tier=True,
    honest_boundary=(
        "A pooled CI that does not cross zero would still NOT be an effect "
        "improvement for any individual round, and no Tier may be changed "
        "by meta-analysis. A pooled CI that crosses zero is published "
        "verbatim. Meta-analysis is a structural diagnosis of the "
        "load-bearing-variable family, not a new effect claim."),
)
rule_sha = hashlib.sha256(
    json.dumps(RULE, ensure_ascii=False, sort_keys=True,
               separators=(",", ":")).encode("utf-8")).hexdigest()


def cp_ci(g, l, alpha=0.05):
    """Clopper-Pearson on discordant pairs -> mapped paired-Delta CI."""
    n = g + l
    if n == 0:
        return 0.0, 0.0, 1.0
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2.0, g, n - g + 1))
    hi = 1.0 if l == 0 else float(beta.ppf(1.0 - alpha / 2.0, g + 1, l))
    p = float(binomtest(int(g), int(n), 0.5).pvalue)
    return lo, hi, p


def load_round(spec):
    p = os.path.join(PDIR, spec["file"])
    assert os.path.isfile(p), "missing frozen verdict: " + spec["file"]
    d = json.load(open(p, encoding="utf-8"))
    pr = d["primary"]
    assert pr["N"] == 80, (spec["file"], "N", pr["N"])
    assert abs(pr["alpha"] - 0.05) < 1e-12
    assert pr["delta_ci_method"] == CI_LABEL, \
        (spec["file"], "CI method differs; NOT poolable", pr["delta_ci_method"])
    lo, hi, p_re = cp_ci(pr["n_gained"], pr["n_lost"])
    dl = (2.0 * lo - 1.0) * (pr["n_gained"] + pr["n_lost"]) / pr["N"]
    dh = (2.0 * hi - 1.0) * (pr["n_gained"] + pr["n_lost"]) / pr["N"]
    assert abs(dl - pr["delta_ci_95"][0]) < 2e-5 and \
           abs(dh - pr["delta_ci_95"][1]) < 2e-5, \
        (spec["file"], "CI recompute mismatch", (dl, dh), pr["delta_ci_95"])
    assert abs(p_re - pr["mcnemar_exact_two_sided_p"]) < 2e-5, \
        (spec["file"], "p recompute mismatch", p_re)
    return dict(label=spec["label"], file=spec["file"],
                N=int(pr["N"]), delta=float(pr["delta"]),
                ci=[float(pr["delta_ci_95"][0]), float(pr["delta_ci_95"][1])],
                p=float(pr["mcnemar_exact_two_sided_p"]),
                n_gained=int(pr["n_gained"]), n_lost=int(pr["n_lost"]),
                n_discordant=int(pr["n_discordant"]),
                off_success=int(pr["off_success"]),
                on_success=int(pr["on_success"]),
                tier=str(d["criteria"]["tier"]),
                ci_crosses_zero=bool(pr["delta_ci_95"][0] <= 0 <=
                                     pr["delta_ci_95"][1]))


def pool(rows):
    G = sum(r["n_gained"] for r in rows)
    L = sum(r["n_lost"] for r in rows)
    Nt = sum(r["N"] for r in rows)
    lo, hi, p = cp_ci(G, L)
    dl = (2.0 * lo - 1.0) * (G + L) / Nt
    dh = (2.0 * hi - 1.0) * (G + L) / Nt
    # inverse-variance heterogeneity (descriptive only)
    w, d, v = [], [], []
    for r in rows:
        var = ((r["ci"][1] - r["ci"][0]) / (2.0 * 1.959964)) ** 2
        v.append(var)
        w.append(0.0 if var <= 0 else 1.0 / var)
        d.append(r["delta"])
    sw = sum(w)
    div = sum(wi * di for wi, di in zip(w, d)) / sw if sw > 0 else 0.0
    Q = sum(wi * (di - div) ** 2 for wi, di in zip(w, d))
    df = len(rows) - 1
    I2 = max(0.0, (Q - df) / Q) if Q > 0 else 0.0
    return dict(
        n_rounds=len(rows), n_paired_seeds=Nt,
        n_gained=G, n_lost=L, n_discordant=G + L,
        delta_pooled=round((G - L) / float(Nt), 6),
        delta_ci_95=[round(dl, 6), round(dh, 6)],
        ci_crosses_zero=bool(dl <= 0 <= dh),
        mcnemar_exact_two_sided_p=round(p, 8),
        all_single_round_cis_cross_zero=all(r["ci_crosses_zero"] for r in rows),
        n_single_round_tier1_or_2=sum(
            1 for r in rows if "TIER-3" not in r["tier"]),
        heterogeneity=dict(
            cochran_Q=round(Q, 6), df=df, I2=round(I2, 6),
            inverse_variance_delta=round(div, 6),
            note="descriptive only; NOT used to re-weight the pooled delta "
                 "and NOT used to change any Tier"),
        honest_boundary=RULE["honest_boundary"])


base = dict(
    version="v3.47",
    script="scripts/378_v347_meta.py",
    episodes_run=0,
    episodes_run_by_this_script=0,
    rule=RULE,
    rule_sha256=rule_sha,
    statistical_note=(
        "Same protocol as every included round. NOT comparable to older "
        "Wilson / Newcombe blocks. This is a structural diagnosis of the "
        "load-bearing-variable family, DESCRIPTIVE ONLY, not a stopping "
        "rule, not an effect improvement and not a Tier change."),
)

if "--final" in sys.argv:
    assert os.path.isfile(HIST), \
        "history certificate must be frozen BEFORE the blind test"
    hist = json.load(open(HIST, encoding="utf-8"))
    assert hist["rule_sha256"] == rule_sha, \
        "meta rule was modified after registration (FORBIDDEN)"
    allspec = ROUNDS + [dict(label="v3.47 CEP",
                             file="v347_verdict.json")]
    rows = [load_round(s) for s in allspec]
    assert len(rows) == 5, "all five rounds MUST be included"
    base.update(dict(
        kind="FIVE_ROUND_SAME_PROTOCOL_META_ANALYSIS_FINAL",
        registered_before_blind=True,
        history_rule_sha256=hist["rule_sha256"],
        rounds=rows,
        pooled=pool(rows),
        created_utc=datetime.datetime.utcnow().isoformat() + "Z"))
    out = FINAL
else:
    rows = [load_round(s) for s in ROUNDS]
    base.update(dict(
        kind="FOUR_ROUND_HISTORICAL_META_ANALYSIS_RULE_FROZEN",
        registered_before_blind=True,
        note=("Frozen BEFORE the v3.47 blind test. v3.47 CEP is pre-"
              "registered for unconditional inclusion; the SAME rule will "
              "be applied later with --final."),
        rounds=rows,
        pooled=pool(rows),
        created_utc=datetime.datetime.utcnow().isoformat() + "Z"))
    out = HIST

with open(out, "w", encoding="utf-8") as f:
    json.dump(base, f, ensure_ascii=False, indent=2)

print("=== V347 META %s (ZERO EPISODES) ===" % base["kind"])
print("rule_sha256", rule_sha)
for r in rows:
    print("  %-14s delta %+.4f CI [%+.4f, %+.4f] p %.6f %s" %
          (r["label"], r["delta"], r["ci"][0], r["ci"][1],
           r["p"], r["tier"]))
po = base["pooled"]
print("  POOLED       delta %+.6f CI [%+.6f, %+.6f] p %.8f "
      "cross0=%s all_single_cross0=%s" %
      (po["delta_pooled"], po["delta_ci_95"][0], po["delta_ci_95"][1],
       po["mcnemar_exact_two_sided_p"], po["ci_crosses_zero"],
       po["all_single_round_cis_cross_zero"]))
print("  Q %.4f df %d I2 %.4f | descriptive ONLY, cannot change any Tier" %
      (po["heterogeneity"]["cochran_Q"], po["heterogeneity"]["df"],
       po["heterogeneity"]["I2"]))
print("->", out)
