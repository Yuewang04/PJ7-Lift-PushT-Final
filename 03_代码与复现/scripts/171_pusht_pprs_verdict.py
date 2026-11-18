#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""171 - v3.31 PPRS confirmatory verdict.  ZERO episodes.

Every number is recomputed from the four frozen blind JSONs.  Wilson 95%,
McNemar exact two-sided, stratified paired bootstrap (B=10000,
seed=20261107), the four pre-frozen hard clauses, the TIER-3 hard cap,
mechanism read-outs and the mandatory descriptive external replication.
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
SPEC = os.path.join(PDIR, "v331_pprs_preregistration.json")
SELF = os.path.join(PDIR, "v331_dev_selection.json")
OUT = os.path.join(PDIR, "v331_pprs_verdict.json")

FILES = {
    "B1_OFF": "06_pusht/v331_B1_OFF.json",
    "B1_PPRS": "06_pusht/v331_B1_PPRS.json",
    "B2_OFF": "06_pusht/v331_B2_OFF.json",
    "B2_PPRS": "06_pusht/v331_B2_PPRS.json",
}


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


def arm_summary(d):
    rows = d["rows"]
    k = int(d["n_success"])
    ps = [r.get("pprs", {}) for r in rows]
    return dict(
        n_success=k, n=len(rows), rate=round(k / len(rows), 6),
        wilson95=wilson(k, len(rows)),
        n_reached_090=int(sum(1 for r in rows if r["reached_090"])),
        mean_max_reward=round(float(np.mean(
            [r["max_coverage"] for r in rows])), 4),
        mean_n_plans=round(float(np.mean(
            [r["n_plans"] for r in rows])), 3),
        mean_n_aborts=round(float(np.mean(
            [r["n_aborts"] for r in rows])), 3),
        mean_n_escapes=round(float(np.mean(
            [r["n_escapes"] for r in rows])), 3),
        mean_trigger_count=round(float(np.mean(
            [p.get("trigger_count", 0) for p in ps])), 3),
        mean_suppress_frames=round(float(np.mean(
            [p.get("suppress_frames", 0) for p in ps])), 3),
        n_episodes_with_trigger=int(sum(
            1 for p in ps if p.get("trigger_count", 0) > 0)))


def main():
    spec = J(SPEC)
    sel = J(SELF)
    D = {k: J(os.path.join(ROOT, v)) for k, v in FILES.items()}
    for k, d in D.items():
        pool = "B1" if k.startswith("B1") else "B2"
        assert len(d["rows"]) == 40, k
        assert sorted(int(r["seed"]) for r in d["rows"]) == \
            sorted(spec["stage2_blind"]["pools"][pool]), k
        if k.endswith("_OFF"):
            assert d["version"] == "v3.21", k
        else:
            assert d["version"] == "v3.31-PPRS", k
            assert d["config"]["pprs"]["mode"] == "on", k

    chosen = sel["chosen"]
    for k, d in D.items():
        if k.endswith("_PPRS"):
            assert abs(float(d["config"]["pprs"]["delta"]) -
                       float(chosen["delta"])) < 1e-9, k
            assert int(d["config"]["pprs"]["window"]) == \
                int(chosen["window"]), k

    B = {k: arm_summary(v) for k, v in D.items()}

    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for tag, off, pprs, gg, ll, dd in (
            ("B1", D["B1_OFF"], D["B1_PPRS"], g1, l1, d1),
            ("B2", D["B2_OFF"], D["B2_PPRS"], g2, l2, d2)):
        bo, bp = bits(off), bits(pprs)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(B["B1_OFF"]["n_success"] + B["B2_OFF"]["n_success"])
    pprs_k = int(B["B1_PPRS"]["n_success"] + B["B2_PPRS"]["n_success"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    boot = stratified_bootstrap(np.asarray(d1, float),
                                np.asarray(d2, float))
    P = dict(
        population="BLIND-1 + BLIND-2, 80 paired seeds, OFF vs PPRS",
        n=80, off_n_success=off_k, pprs_n_success=pprs_k,
        off_rate=round(off_k / 80, 6), pprs_rate=round(pprs_k / 80, 6),
        delta=round((pprs_k - off_k) / 80, 6),
        off_wilson95=wilson(off_k, 80),
        pprs_wilson95=wilson(pprs_k, 80),
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1),
                    net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    pprs=B["B1_PPRS"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2),
                    net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    pprs=B["B2_PPRS"]["n_success"])))

    c1 = bool(pprs_k >= off_k + 4)
    c2 = bool(B["B1_PPRS"]["n_success"] >= B["B1_OFF"]["n_success"] and
              B["B2_PPRS"]["n_success"] >= B["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    clauses = {
        "C1": {"pass": c1, "value": int(pprs_k - off_k),
               "rule": spec["criteria"]["C1"]},
        "C2": {"pass": c2,
               "value": dict(B1=P["per_block"]["B1"]["net"],
                             B2=P["per_block"]["B2"]["net"]),
               "rule": spec["criteria"]["C2"]},
        "C3": {"pass": c3,
               "value": dict(net=len(gained) - len(lost),
                            mcnemar_p=p_mc),
               "rule": spec["criteria"]["C3"]},
        "C4": {"pass": c4, "value": boot["ci95"],
               "rule": spec["criteria"]["C4"]},
    }
    n_pass = int(c1 + c2 + c3 + c4)
    cap = bool(sel["hard_cap_active"])
    if n_pass == 4 and not cap:
        verdict = "TIER-1 SUPPORT (4/4)"
    elif n_pass == 4 and cap:
        verdict = "TIER-3 CAPPED (4/4, no DEV-nondegrading arm)"
    elif n_pass >= 1:
        verdict = "TIER-3 BOUNDARY (%d/4)" % n_pass
    else:
        verdict = "TIER-3 NEGATIVE (0/4)"

    mech = {}
    for tag in ("B1", "B2"):
        o, p = B[tag + "_OFF"], B[tag + "_PPRS"]
        mech[tag] = dict(
            off_reached_090=o["n_reached_090"],
            pprs_reached_090=p["n_reached_090"],
            delta_reached_090=p["n_reached_090"] - o["n_reached_090"],
            off_never_entered=40 - o["n_reached_090"],
            pprs_never_entered=40 - p["n_reached_090"],
            off_mean_max_reward=o["mean_max_reward"],
            pprs_mean_max_reward=p["mean_max_reward"],
            off_mean_n_plans=o["mean_n_plans"],
            pprs_mean_n_plans=p["mean_n_plans"],
            off_mean_n_aborts=o["mean_n_aborts"],
            pprs_mean_n_aborts=p["mean_n_aborts"],
            pprs_mean_trigger_count=p["mean_trigger_count"],
            pprs_mean_suppress_frames=p["mean_suppress_frames"],
            pprs_n_episodes_with_trigger=p["n_episodes_with_trigger"])
    mech["note"] = ("DESCRIPTIVE ONLY. Mechanism read-outs may explain a "
                    "result but may NEVER rescue a failed clause, re-select "
                    "an arm, or re-open the confirmation set.")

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
        version="v3.31", script="scripts/171_pusht_pprs_verdict.py",
        kind="ZERO-EPISODE CONFIRMATORY VERDICT",
        episodes_run_by_this_script=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        spec_sha256=sha(SPEC), selection_sha256=sha(SELF),
        runner_sha256=sha(os.path.join(SDIR, "168_pusht_pprs.py")),
        spec=spec["kind"], selection="scripts/170_pusht_pprs_dev_select.py",
        selected_arm=chosen["arm"],
        selected_delta=float(chosen["delta"]),
        selected_window=int(chosen["window"]),
        hard_cap_active=cap,
        files=FILES, blocks=B, confirmatory_pooled=P,
        criteria=clauses, n_pass=n_pass, verdict=verdict,
        mechanism_evidence=mech,
        cross_round_context=dict(
            note="Different seed blocks, NOT paired comparisons; "
                 "directional description only.",
            v329_unconditional_smoothing=dict(A_net=7, B_net=-1,
                                             verdict="TIER-3 BOUNDARY (1/4)"),
            v330_noise_gated_perception=dict(
                B1_net=-1, B2_net=1, verdict="TIER-3 NEGATIVE (0/4)"),
            v331_execution_layer=dict(
                B1_net=P["per_block"]["B1"]["net"],
                B2_net=P["per_block"]["B2"]["net"], verdict=verdict)),
        implementation_drift_certificate=sel[
            "implementation_drift_certificate"],
        external_replication=R,
        historical_results_untouched=spec["historical_results_untouched"],
        mandatory_publication=spec["mandatory_publication"],
        protocol_deviation_disclosure=spec[
            "protocol_deviation_disclosure"],
        what_this_changes=(
            "NOTHING in the headline optional-task effect. The seventh "
            "confirmation block (17/20 vs 7/20, 4/4, Tier 1), the v3.28 "
            "pooled 45/60 estimate, v3.29 BOUNDARY (1/4) and v3.30 "
            "NEGATIVE (0/4) are all UNCHANGED. This section adds one "
            "falsifiable mechanism test only; DEV results are NEVER merged "
            "into the primary effect estimate."))
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("B1 OFF %d PPRS %d | B2 OFF %d PPRS %d | pooled %d -> %d" %
          (B["B1_OFF"]["n_success"], B["B1_PPRS"]["n_success"],
           B["B2_OFF"]["n_success"], B["B2_PPRS"]["n_success"],
           off_k, pprs_k))
    print("gained %d lost %d McNemar p %.6f CI %s" %
          (len(gained), len(lost), p_mc, boot["ci95"]))
    print("clauses", {k: v["pass"] for k, v in clauses.items()},
          "cap", cap, "->", verdict)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
