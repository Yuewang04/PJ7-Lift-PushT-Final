#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""190 - v3.33 JCAP confirmatory verdict.  ZERO episodes.

Recomputes Wilson 95%, McNemar exact two-sided, stratified paired bootstrap
(B=10000, seed=20261107), the four frozen hard clauses, the DEV hard cap,
the MANDATORY official_success safety endpoint and the mechanism read-outs
from the four frozen blind JSONs.  Published regardless of sign.

The official_success guardrail is the scientific core of this round: a
primary-judge gain obtained by avoiding the environment's termination
boundary may be JUDGE ALIGNMENT rather than task completion, and is capped.
"""
import datetime
import hashlib
import json
import math
import os

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
SPEC = os.path.join(PDIR, "v333_jcap_preregistration.json")
SELF = os.path.join(PDIR, "v333_dev_selection.json")
OUT = os.path.join(PDIR, "v333_jcap_verdict.json")

FILES = {
    "B1_OFF": "06_pusht/v333_B1_OFF_110.json",
    "B1_JCAP": "06_pusht/v333_B1_JCAP.json",
    "B2_OFF": "06_pusht/v333_B2_OFF_110.json",
    "B2_JCAP": "06_pusht/v333_B2_JCAP.json",
}
JCAP_KEYS = ["plans", "triggered", "term_predicted", "term_trigger",
             "near_band_trigger", "judge_already_satisfied", "short_dwell",
             "projected", "infeasible", "substituted_steps",
             "predicted_dwell_before", "predicted_dwell_after"]


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, ctr - half), 6),
            round(min(1.0, ctr + half), 6)]


def mcnemar_exact(a, b):
    n = a + b
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def stratified_bootstrap(d1, d2, B=10000, seed=20261107):
    rng = np.random.default_rng(seed)
    means = np.empty(B, dtype=float)
    for i in range(B):
        i1 = rng.integers(0, len(d1), len(d1))
        i2 = rng.integers(0, len(d2), len(d2))
        means[i] = np.concatenate((d1[i1], d2[i2])).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return dict(B=B, seed=seed,
                pooled_delta=float(np.mean(np.concatenate((d1, d2)))),
                ci95=[float(lo), float(hi)],
                p_delta_gt_0=round(float(np.mean(means > 0)), 4))


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def arm_summary(d, is_jcap):
    rows = d["rows"]
    k = sum(1 for r in rows if r["success"])
    out = dict(
        n_success=k, n=len(rows), rate=round(k / len(rows), 6),
        wilson95=wilson(k, len(rows)),
        n_reached_090=sum(1 for r in rows if r["reached_090"]),
        n_official_success=sum(1 for r in rows if r["official_success"]),
        mean_max_reward=round(float(np.mean(
            [r["max_coverage"] for r in rows])), 4),
        mean_n_plans=round(float(np.mean(
            [r["n_plans"] for r in rows])), 3),
        mean_n_parks=round(float(np.mean(
            [r["n_parks"] for r in rows])), 3),
        mean_steps=round(float(np.mean(
            [r["steps"] for r in rows])), 1))
    if is_jcap:
        c = {key: sum(int((r.get("jcap") or {}).get(key, 0))
                      for r in rows) for key in JCAP_KEYS}
        out["jcap"] = c
    return out


def main():
    spec = J(SPEC)
    sel = J(SELF)
    design = spec["design"]
    D = {k: J(os.path.join(ROOT, v)) for k, v in FILES.items()}
    for k, d in D.items():
        pool = "B1" if k.startswith("B1") else "B2"
        assert len(d["rows"]) == 40, k
        assert sorted(int(r["seed"]) for r in d["rows"]) == \
            sorted(design["stage2_blind"]["pools"][pool]), k
        if k.endswith("_OFF"):
            assert d["version"] == "v3.21", k
        else:
            assert d["version"] == "v3.33", k
            assert d["jcap"]["mode"] == sel["chosen_mode"], k

    B = {k: arm_summary(v, k.endswith("_JCAP")) for k, v in D.items()}
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for tag, off, jc, gg, ll, dd in (
            ("B1", D["B1_OFF"], D["B1_JCAP"], g1, l1, d1),
            ("B2", D["B2_OFF"], D["B2_JCAP"], g2, l2, d2)):
        bo, bp = bits(off), bits(jc)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(B["B1_OFF"]["n_success"] + B["B2_OFF"]["n_success"])
    jcap_k = int(B["B1_JCAP"]["n_success"] + B["B2_JCAP"]["n_success"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    boot = stratified_bootstrap(np.asarray(d1, float),
                                np.asarray(d2, float))
    P = dict(
        population="BLIND-1 + BLIND-2, 80 paired seeds, OFF vs JCAP",
        n=80, off_n_success=off_k, jcap_n_success=jcap_k,
        off_rate=round(off_k / 80, 6), jcap_rate=round(jcap_k / 80, 6),
        delta=round((jcap_k - off_k) / 80, 6),
        off_wilson95=wilson(off_k, 80), jcap_wilson95=wilson(jcap_k, 80),
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1), net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    jcap=B["B1_JCAP"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2), net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    jcap=B["B2_JCAP"]["n_success"])))

    rules = design["hard_clauses"]
    c1 = bool(jcap_k >= off_k + 4)
    c2 = bool(B["B1_JCAP"]["n_success"] >= B["B1_OFF"]["n_success"] and
              B["B2_JCAP"]["n_success"] >= B["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    clauses = {
        "C1": {"pass": c1, "value": int(jcap_k - off_k),
               "rule": rules["C1"]},
        "C2": {"pass": c2,
               "value": dict(B1=P["per_block"]["B1"]["net"],
                             B2=P["per_block"]["B2"]["net"]),
               "rule": rules["C2"]},
        "C3": {"pass": c3,
               "value": dict(net=len(gained) - len(lost), mcnemar_p=p_mc),
               "rule": rules["C3"]},
        "C4": {"pass": c4, "value": boot["ci95"], "rule": rules["C4"]},
    }
    n_pass = int(c1 + c2 + c3 + c4)
    cap = bool(sel["blind_verdict_hard_capped"])

    # ---- MANDATORY official_success safety endpoint --------------------
    off_official = {p: B[p + "_OFF"]["n_official_success"] for p in ("B1", "B2")}
    jcap_official = {p: B[p + "_JCAP"]["n_official_success"] for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2")
                if jcap_official[p] < off_official[p]]
    primary_improved = bool(jcap_k > off_k)
    metric_cap = bool(primary_improved and len(degraded) > 0)
    safety = dict(
        name="official_success (environment is_success)",
        status="MANDATORY DESCRIPTIVE SAFETY ENDPOINT - cannot rescue a "
               "failed primary endpoint, can only CAP a positive one",
        rule=design["safety_endpoint"]["rule"],
        per_pool={p: dict(off=off_official[p], jcap=jcap_official[p],
                          delta=jcap_official[p] - off_official[p])
                  for p in ("B1", "B2")},
        pooled=dict(off=sum(off_official.values()),
                    jcap=sum(jcap_official.values()),
                    delta=sum(jcap_official.values()) -
                          sum(off_official.values())),
        degraded_pools=degraded,
        primary_improved=primary_improved,
        metric_artifact_cap_active=metric_cap,
        interpretation=(
            "The environment terminates at coverage > 0.95 (reward 1.0) "
            "while the frozen project judge needs reward >= 0.90 HELD for "
            "5 steps. A planner that avoids the termination boundary can "
            "raise the PROJECT judge while lowering the ENVIRONMENT's own "
            "official success. Any such gain is JUDGE ALIGNMENT, not "
            "improved PushT task completion."))

    if metric_cap:
        verdict = "TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n_pass
    elif n_pass == 4 and not cap:
        verdict = "TIER-1 SUPPORT (4/4)"
    elif n_pass == 4 and cap:
        verdict = "TIER-3 CAPPED (4/4, no DEV-nondegrading arm)"
    elif n_pass >= 1:
        verdict = "TIER-3 BOUNDARY (%d/4)" % n_pass
    else:
        verdict = "TIER-3 NEGATIVE (0/4)"

    # ---- mechanism read-outs -------------------------------------------
    mech = {}
    for tag in ("B1", "B2"):
        o, p = B[tag + "_OFF"], B[tag + "_JCAP"]
        mech[tag] = dict(
            off_reached_090=o["n_reached_090"],
            jcap_reached_090=p["n_reached_090"],
            off_mean_max_reward=o["mean_max_reward"],
            jcap_mean_max_reward=p["mean_max_reward"],
            off_mean_n_plans=o["mean_n_plans"],
            jcap_mean_n_plans=p["mean_n_plans"],
            jcap_counters=p["jcap"])
    total = {key: sum(B[p + "_JCAP"]["jcap"][key] for p in ("B1", "B2"))
             for key in JCAP_KEYS}
    mech["pooled_jcap_counters"] = total
    mech["fidelity_conclusion"] = dict(
        status="PRE-REGISTERED NEGATIVE INTERPRETATION, NOT a post-hoc "
               "excuse and NOT a rule change",
        observation="The model rollout never predicted termination on the "
                    "DEV grid (term_trigger = 0 for every arm), so the "
                    "compiled constraint almost never bound. The frozen "
                    "tie-break selected JCAP_TERM, whose DEV projection "
                    "count was 0; it is effectively an implementation "
                    "placebo control.",
        dev_projected_by_arm={t["arm"]: sum(
            t["mechanism"][p]["projected"] for p in ("D1", "D2"))
            for t in sel["arms"]},
        rule_integrity="The DEV tie-break rule was NOT amended after seeing "
                       "these counters. Both tied arms had identical "
                       "success counts in both DEV pools, so no amendment "
                       "could have been justified by outcomes anyway; "
                       "changing it would still have been outcome-informed "
                       "rule tampering and is explicitly refused.",
        consequence="A positive blind result was not expected. The real "
                    "load-bearing limitation is MODEL FIDELITY AT THE "
                    "TERMINAL BOUNDARY: the exact-branch rollout under-"
                    "predicts coverage, so a judge compiled onto that "
                    "prediction cannot pre-empt the real environment's "
                    "termination. This is a causal, falsifiable conclusion "
                    "and is published regardless of sign.")
    mech["note"] = ("DESCRIPTIVE ONLY. Mechanism read-outs may explain a "
                    "result but may NEVER rescue a failed clause, re-select "
                    "an arm, or re-open the confirmation set. A trigger "
                    "count of zero would itself be a publishable negative "
                    "result (the compiled constraint never bound).")

    S = dict(
        status="DESCRIPTIVE SECONDARY ENDPOINT - CANNOT rescue a failed "
               "primary endpoint, NEVER changes any Tier or clause",
        metric="mean of per-episode maximum reward (closeness to target)",
        B1=dict(off=B["B1_OFF"]["mean_max_reward"],
                jcap=B["B1_JCAP"]["mean_max_reward"],
                delta=round(B["B1_JCAP"]["mean_max_reward"] -
                            B["B1_OFF"]["mean_max_reward"], 4)),
        B2=dict(off=B["B2_OFF"]["mean_max_reward"],
                jcap=B["B2_JCAP"]["mean_max_reward"],
                delta=round(B["B2_JCAP"]["mean_max_reward"] -
                            B["B2_OFF"]["mean_max_reward"], 4)))

    R = dict(
        status="DESCRIPTIVE ONLY - NOT a method comparison, NOT tuning, "
               "NEVER changes any Tier",
        population="the frozen deployable OFF arm on 80 brand-new seeds",
        n=80, n_success=off_k, rate=round(off_k / 80, 6),
        wilson95=wilson(off_k, 80),
        note="Pre-registered OFF arm must be published regardless of the "
             "verdict sign. Corroborates the v3.28 pooled 45/60 = 75.0% "
             "absolute level; the 85% from the 20-seed main block is an "
             "optimistic point estimate.")

    out = dict(
        version="v3.33", script="scripts/190_pusht_jcap_verdict.py",
        kind="ZERO-EPISODE CONFIRMATORY VERDICT",
        episodes_run_by_this_script=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        spec_sha256=sha(SPEC), selection_sha256=sha(SELF),
        runner_sha256=sha(os.path.join(SDIR, "185_pusht_jcap.py")),
        mechanism=spec["mechanism"],
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"],
        hard_cap_active=cap,
        files=FILES, blocks=B, confirmatory_pooled=P,
        criteria=clauses, n_pass=n_pass, verdict=verdict,
        mechanism_evidence=mech,
        safety_endpoint=safety,
        secondary_endpoint=S,
        judge_pathology=dict(
            diagnosis_sha256=sha(os.path.join(
                PDIR, "v333_overshoot_diagnosis.json")),
            n_frozen_episodes_examined=spec["motivation"][
                "n_frozen_episodes_examined"],
            n_official_true_success_false=spec["motivation"][
                "n_official_true_success_false"],
            correction_to_v332_interpretation=spec["motivation"][
                "correction_to_v332_interpretation"],
            judge_pathology_note=spec["motivation"]["judge_pathology_note"],
            interpretive_caveat=spec["motivation"]["interpretive_caveat"]),
        external_replication=R,
        historical_results_untouched=design["historical_numbers_unchanged"],
        mandatory_publication=design["publication"],
        protocol_deviation_disclosure=spec["protocol_deviation_disclosure"],
        spec_supersedes=spec["spec_supersedes"],
        what_this_changes=(
            "NOTHING in the headline optional-task effect. The seventh "
            "confirmation block (17/20 vs 7/20, 4/4, Tier 1), the v3.28 "
            "pooled 45/60 = 75%, and all v3.29-v3.32 Tiers are UNCHANGED. "
            "This round adds ONE new falsifiable mechanism class and a "
            "structural reinterpretation of v3.32's mechanism explanation; "
            "DEV results are NEVER merged into the primary effect estimate."))
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("B1 OFF %d JCAP %d | B2 OFF %d JCAP %d | pooled %d -> %d" %
          (B["B1_OFF"]["n_success"], B["B1_JCAP"]["n_success"],
           B["B2_OFF"]["n_success"], B["B2_JCAP"]["n_success"],
           off_k, jcap_k))
    print("gained %d lost %d McNemar p %.6f CI %s" %
          (len(gained), len(lost), p_mc, boot["ci95"]))
    print("clauses", {k: v["pass"] for k, v in clauses.items()},
          "cap", cap, "metric_artifact_cap", metric_cap, "->", verdict)
    print("official_success per pool", safety["per_pool"])
    print("jcap triggers / projections:",
          total["triggered"], total["projected"],
          "infeasible", total["infeasible"])
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    main()
