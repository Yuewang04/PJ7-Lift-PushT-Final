#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""199 - v3.34 RFC ZERO-EPISODE verdict.

Recomputes Wilson 95%, McNemar exact two-sided, stratified paired
bootstrap (B=10000, seed=20261107), the four frozen clauses, the DEV
hard cap and the MANDATORY official_success safety endpoint from the four
frozen blind JSONs.  Published regardless of sign.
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
SPEC = os.path.join(PDIR, "v334_rfc_preregistration.json")
SELF = os.path.join(PDIR, "v334_dev_selection.json")
DIAG = os.path.join(PDIR, "v334_rfc_diagnosis.json")
OUT = os.path.join(PDIR, "v334_rfc_verdict.json")
FILES = dict(
    B1_OFF=os.path.join(PDIR, "v334_B1_OFF_110.json"),
    B1_RFC=os.path.join(PDIR, "v334_B1_RFC.json"),
    B2_OFF=os.path.join(PDIR, "v334_B2_OFF_110.json"),
    B2_RFC=os.path.join(PDIR, "v334_B2_RFC.json"),
)
B1 = list(range(50000, 50040))
B2 = list(range(51000, 51040))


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


def arm_summary(d, is_rfc):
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
    if is_rfc:
        ups = [int(r["rfc"]["n_updates"]) for r in rows]
        rhos = [float(r["rfc"]["rho"]) for r in rows]
        out["rfc"] = dict(
            mode=d["config"]["rfc_mode"],
            n_updates_total=sum(ups),
            n_episodes_with_zero_updates=sum(x == 0 for x in ups),
            mean_final_rho=round(sum(rhos) / max(1, len(rhos)), 4),
            min_final_rho=round(min(rhos), 4),
            max_final_rho=round(max(rhos), 4))
    return out


def main():
    spec, sel, diag = J(SPEC), J(SELF), J(DIAG)
    design = spec["design"]
    D = {k: J(v) for k, v in FILES.items()}
    for k, d in D.items():
        pool = B1 if k.startswith("B1") else B2
        assert len(d["rows"]) == 40, k
        assert sorted(int(r["seed"]) for r in d["rows"]) == pool, k
        if k.endswith("_OFF"):
            assert d["version"] == "v3.21", k
            assert d["script"] == "scripts/110_pusht_lbx.py", k
        else:
            assert d["version"] == "v3.34", k
            assert d["script"] == "scripts/195_pusht_rfc.py", k
            assert d["config"]["rfc_mode"] == sel["chosen_mode"], k

    B = {k: arm_summary(v, k.endswith("_RFC")) for k, v in D.items()}
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for tag, off, rfc, gg, ll, dd in (
            ("B1", D["B1_OFF"], D["B1_RFC"], g1, l1, d1),
            ("B2", D["B2_OFF"], D["B2_RFC"], g2, l2, d2)):
        bo, bp = bits(off), bits(rfc)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(B["B1_OFF"]["n_success"] + B["B2_OFF"]["n_success"])
    rfc_k = int(B["B1_RFC"]["n_success"] + B["B2_RFC"]["n_success"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    boot = stratified_bootstrap(np.asarray(d1, float),
                                np.asarray(d2, float))
    P = dict(
        population="BLIND-1 + BLIND-2, 80 paired fresh seeds, OFF vs RFC",
        n=80, off_n_success=off_k, rfc_n_success=rfc_k,
        off_rate=round(off_k / 80, 6), rfc_rate=round(rfc_k / 80, 6),
        delta=round((rfc_k - off_k) / 80, 6),
        off_wilson95=wilson(off_k, 80), rfc_wilson95=wilson(rfc_k, 80),
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1), net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    rfc=B["B1_RFC"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2), net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    rfc=B["B2_RFC"]["n_success"])))

    rules = design["clauses"]
    c1 = bool(rfc_k >= off_k + 4)
    c2 = bool(B["B1_RFC"]["n_success"] >= B["B1_OFF"]["n_success"] and
              B["B2_RFC"]["n_success"] >= B["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    clauses = {
        "C1": {"pass": c1, "value": int(rfc_k - off_k),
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
    cap = bool(sel["blind_verdict_hard_capped_at_tier3"])

    off_official = {p: B[p + "_OFF"]["n_official_success"]
                    for p in ("B1", "B2")}
    rfc_official = {p: B[p + "_RFC"]["n_official_success"]
                    for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2")
                if rfc_official[p] < off_official[p]]
    primary_improved = bool(rfc_k > off_k)
    metric_cap = bool(primary_improved and len(degraded) > 0)
    safety = dict(
        name="official_success (environment is_success)",
        status="MANDATORY DESCRIPTIVE SAFETY ENDPOINT - cannot rescue a "
               "failed primary endpoint, can only CAP a positive one",
        rule=design["mandatory_safety_endpoint"]["rule"],
        per_pool={p: dict(off=off_official[p], rfc=rfc_official[p],
                          delta=rfc_official[p] - off_official[p])
                  for p in ("B1", "B2")},
        pooled_off=sum(off_official.values()),
        pooled_rfc=sum(rfc_official.values()),
        degraded_pools=degraded,
        primary_improved=primary_improved,
        metric_artifact_cap_active=metric_cap,
        interpretation=(
            "CAP TRIGGERED: the primary judge improved while the "
            "environment's own success rate degraded in %s.  This may "
            "ONLY be reported as judge/termination-boundary alignment, "
            "NEVER as PushT task-capability gain." % degraded
            if metric_cap else
            "No cap triggered.  This endpoint is descriptive only and "
            "can never raise a Tier."))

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

    # ---- mechanism activation / placebo check --------------------------
    act = dict(
        dev_arms={x["arm"]: dict(net=x["net"],
                                 updates_D1=x["rfc_D1"]["n_updates_total"],
                                 updates_D2=x["rfc_D2"]["n_updates_total"],
                                 mean_rho_D1=x["rfc_D1"]["mean_final_rho"])
                  for x in sel["arms"]},
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(B1=B["B1_RFC"]["rfc"], B2=B["B2_RFC"]["rfc"]),
        activation_is_real=bool(
            B["B1_RFC"]["rfc"]["n_updates_total"] > 0
            and B["B2_RFC"]["rfc"]["n_updates_total"] > 0),
        note="Unlike v3.33 (selected arm projected 0 times), the RFC "
             "calibration state actually updates on blind seeds.  A null "
             "result here therefore CANNOT be dismissed as an "
             "implementation placebo; it is evidence about the "
             "hypothesis itself.")

    # ---- descriptive secondary endpoint (cannot rescue primary) --------
    secondary = dict(
        status="DESCRIPTIVE SECONDARY ENDPOINT - CANNOT rescue a failed "
               "primary endpoint, NEVER changes any Tier or clause",
        metric="mean of per-episode maximum reward (closeness to target)",
        off_B1=B["B1_OFF"]["mean_max_reward"],
        rfc_B1=B["B1_RFC"]["mean_max_reward"],
        off_B2=B["B2_OFF"]["mean_max_reward"],
        rfc_B2=B["B2_RFC"]["mean_max_reward"],
        note="The frozen primary judge requires reward >= 0.90 HELD for "
             "5 consecutive steps while avoiding reward == 1.0 "
             "(environment termination).  Getting closer is not the "
             "same as holding.")

    # ---- fidelity correction (zero-episode, in place) ------------------
    corr = dict(
        status="ZERO-EPISODE DIRECT MEASUREMENT, published regardless of "
               "sign; corrects v3.33's causal interpretation IN PLACE",
        diagnosis_file="06_pusht/v334_rfc_diagnosis.json",
        n_complete_chunks=diag["segment_totals"]["n_complete"],
        mean_pred_gain=diag["v333_claim_test"]["mean_pred_gain"],
        mean_real_gain=diag["v333_claim_test"]["mean_real_gain"],
        relative_over_prediction=diag["v333_claim_test"][
            "relative_over_prediction"],
        measured_direction=diag["v333_claim_test"]["measured_direction"],
        terminal_boundary_caveat=diag["terminal_boundary"]["caveat"],
        v333_numbers_clauses_tier_untouched=True,
        statement="v3.33 attributed JCAP's null result to an "
                  "UNDER-predicting rollout.  Direct per-segment "
                  "measurement shows the rollout is systematically "
                  "OPTIMISTIC (21.2%% over-prediction on 97 comparable "
                  "complete chunks).  v3.33's numbers, four clauses, "
                  "TIER-3 BOUNDARY (1/4) and all archived files are "
                  "unchanged; only the interpretation is corrected.")

    # ---- descriptive external replication (NOT a method comparison) ----
    external = dict(
        status="DESCRIPTIVE ONLY - NOT a method comparison, NOT tuning, "
               "NEVER changes any Tier",
        metric="OFF (frozen 110) success rate on 80 brand-new seeds",
        off_rate=P["off_rate"], off_wilson95=P["off_wilson95"],
        v328_pooled="45/60 = 75%",
        note="Cross-pool rates are descriptive; no pooling, no "
             "cross-block significance test, no candidate promotion.")

    out = dict(
        kind="ZERO-EPISODE PRE-REGISTERED VERDICT - v3.34 RFC",
        script="scripts/199_pusht_rfc_verdict.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        spec_sha256=spec["spec_sha256"],
        spec_file_sha256=sha(SPEC),
        selected_arm_file=os.path.basename(SELF),
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"],
        no_nondegrading_arm=sel["no_nondegrading_arm"],
        blind_verdict_hard_capped_at_tier3=cap,
        primary=P,
        arm_summaries=B,
        clauses=clauses, n_clauses_pass=n_pass,
        dev_hard_cap=cap,
        safety_endpoint=safety,
        metric_artifact_cap_active=metric_cap,
        mechanism_evidence=act,
        secondary_endpoint=secondary,
        fidelity_correction=corr,
        external_replication=external,
        judge_pathology=dict(
            note="All arms (OFF and every mechanism) are scored by the "
                 "SAME frozen judge.  reward == 1.0 (>=0.95 raw coverage) "
                 "terminates the environment, while the frozen judge "
                 "requires reward in [0.90,1.0) held 5 consecutive steps. "
                 "Every comparative conclusion is conditional on this "
                 "judge and must travel with this caveat."),
        literature_comparability=dict(
            note="Published PushT numbers (LeRobot DP 63.8%, "
                 "arXiv:2608.18227 vision 97.2%) use a >=95% max-overlap "
                 "judge with NO 5-step hold requirement and are NOT "
                 "directly comparable to this project's judge."),
        mandatory_publication=dict(
            publish_negative_or_boundary_result=True,
            no_post_hoc_arm_reselection=True,
            no_optional_stopping=True,
            no_confirmation_set_tuning=True,
            historical_main_numbers_frozen=True,
            seventh_block="17/20 vs 7/20, McNemar p=0.012939, 4/4, "
                          "TIER-1, unchanged",
            v328_pooled="45/60 = 75%, unchanged"),
        verdict=verdict)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("OFF %d/80 -> RFC %d/80  delta=%+.4f" %
          (off_k, rfc_k, P["delta"]))
    print("B1 %d->%d  B2 %d->%d" %
          (B["B1_OFF"]["n_success"], B["B1_RFC"]["n_success"],
           B["B2_OFF"]["n_success"], B["B2_RFC"]["n_success"]))
    print("gained %d lost %d net %+d  McNemar p=%.6f  CI %s" %
          (len(gained), len(lost), P["net"], p_mc, boot["ci95"]))
    print("clauses %d/4  dev_cap %s  metric_cap %s" %
          (n_pass, cap, metric_cap))
    print("official_success OFF %d -> RFC %d degraded %s" %
          (sum(off_official.values()), sum(rfc_official.values()), degraded))
    print("activation real?", act["activation_is_real"],
          "updates B1/B2",
          act["blind"]["B1"]["n_updates_total"],
          act["blind"]["B2"]["n_updates_total"])
    print("VERDICT", verdict)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
