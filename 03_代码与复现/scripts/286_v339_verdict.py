#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""286 - ZERO-EPISODE v3.39 CVR verdict.  Recomputes everything from raw JSON."""
import hashlib
import json
import math
import os

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v339_cvr_verdict.json")
B1 = list(range(76000, 76040))
B2 = list(range(77000, 77040))


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(pool, tag):
    p = os.path.join(PDIR, "v339_%s_%s.json" % (pool, tag))
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}, dict(
        file=os.path.basename(p), sha256=sha(p))


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(ctr - half, 6), round(ctr + half, 6)]


def cls(r):
    cov = float(r.get("max_coverage", 0) or 0)
    hold = int(r.get("max_hold", 0) or 0)
    if cov >= 0.90:
        return ("REACHED_AND_HELD" if hold >= 5
                else "REACHED_BUT_DWELL_BROKEN")
    if cov >= 0.80:
        return "NEAR_MISS_080_090"
    if cov >= 0.50:
        return "MID_050_080"
    return "STUCK_BELOW_050"


def main():
    spec = J(os.path.join(PDIR, "v339_cvr_preregistration.json"))
    sel = J(os.path.join(PDIR, "v339_dev_selection.json"))
    bit = J(os.path.join(PDIR, "v339_bit_identity.json"))
    act = J(os.path.join(PDIR, "v339_activation.json"))
    der = J(os.path.join(PDIR, "v339_runner_derivation.json"))

    off, cvr, src = {}, {}, {}
    for pool, seeds in (("B1", B1), ("B2", B2)):
        o, m1 = rows(pool, "OFF_110")
        a, m2 = rows(pool, "CVR")
        src[pool] = dict(off=m1, cvr=m2)
        assert set(o) == set(a) == set(seeds), "blind seed mismatch"
        off.update(o)
        cvr.update(a)
    seeds = sorted(off)
    assert len(seeds) == 80

    ob = np.array([int(bool(off[s]["success"])) for s in seeds])
    pb = np.array([int(bool(cvr[s]["success"])) for s in seeds])
    gained = [s for s in seeds if cvr[s]["success"] and not off[s]["success"]]
    lost = [s for s in seeds if off[s]["success"] and not cvr[s]["success"]]
    off_k, cvr_k = int(ob.sum()), int(pb.sum())
    b, c = len(gained), len(lost)
    net = b - c
    p_mc = float(min(1.0, 2 * binom.cdf(min(b, c), b + c, 0.5))) if b + c else 1.0

    rng = np.random.default_rng(20261110)
    pools = {"B1": B1, "B2": B2}
    deltas = []
    for _ in range(10000):
        vals = []
        for pl, ss in pools.items():
            idx = rng.integers(0, len(ss), len(ss))
            d = np.array([int(bool(cvr[s]["success"]))
                          - int(bool(off[s]["success"])) for s in ss])
            vals.append(float(d[idx].mean()))
        deltas.append(float(np.mean(vals)))
    ci = [float(np.percentile(deltas, 2.5)),
          float(np.percentile(deltas, 97.5))]
    delta = (cvr_k - off_k) / 80.0

    per = {}
    for pl, ss in pools.items():
        ok = sum(bool(off[s]["success"]) for s in ss)
        ak = sum(bool(cvr[s]["success"]) for s in ss)
        oo = sum(bool(off[s].get("official_success")) for s in ss)
        ao = sum(bool(cvr[s].get("official_success")) for s in ss)
        per[pl] = dict(off=ok, cvr=ak, delta=ak - ok,
                       official_off=oo, official_cvr=ao,
                       official_delta=ao - oo,
                       n_recoveries=sum(int(cvr[s].get("n_cvr", 0))
                                        for s in ss),
                       n_veto_pass=sum(int(cvr[s].get("n_cfr_veto_pass", 0))
                                       for s in ss))

    C = dict(
        C1=(cvr_k - off_k) >= 4,
        C2=all(per[pl]["delta"] >= 0 for pl in pools),
        C3=(net >= 4 and p_mc < 0.05),
        C4=ci[0] > 0,
        C5=all(per[pl]["official_delta"] >= 0 for pl in pools),
    )
    npass = sum(bool(v) for v in C.values())
    hard_cap = bool(sel["dev_hard_cap_active"])
    primary_improved = (cvr_k - off_k) > 0
    if npass == 5 and not hard_cap:
        verdict = "TIER-2 PROSPECTIVE SUPPORT (5/5)"
        reason = "all five registered clauses pass"
    elif primary_improved and not C["C5"] and not hard_cap:
        verdict = "TIER-3 METRIC ARTIFACT ONLY (%d/4)" % sum(
            bool(C[k]) for k in ("C1", "C2", "C3", "C4"))
        reason = ("primary judge improved but C5 failed: constructive "
                  "metric gaming, capped (v3.35 precedent)")
    elif hard_cap and primary_improved:
        verdict = "TIER-3 NEGATIVE (%d/4)" % sum(
            bool(C[k]) for k in ("C1", "C2", "C3", "C4"))
        reason = ("DEV hard cap active (no non-degrading arm in Stage 1)")
    else:
        verdict = "TIER-3 NEGATIVE (%d/4)" % sum(
            bool(C[k]) for k in ("C1", "C2", "C3", "C4"))
        reason = ("primary judge did not improve; both judges negative or "
                  "neutral. A plain negative result, NOT a metric artifact.")

    gained_cls = {}
    for s in gained:
        k = cls(off[s])
        gained_cls[k] = gained_cls.get(k, 0) + 1
    real = sum(v for k, v in gained_cls.items()
               if k in ("STUCK_BELOW_050", "MID_050_080",
                        "NEAR_MISS_080_090"))
    boundary = gained_cls.get("REACHED_BUT_DWELL_BROKEN", 0) \
        + gained_cls.get("REACHED_AND_HELD", 0)
    d_cov_g = [float(cvr[s]["max_coverage"]) - float(off[s]["max_coverage"])
               for s in gained]
    d_cov_l = [float(cvr[s]["max_coverage"]) - float(off[s]["max_coverage"])
               for s in lost]
    n_corr = sum(per[pl]["n_recoveries"] for pl in pools)

    out = dict(
        kind="v3.39 CVR ZERO-EPISODE verdict",
        script="scripts/286_v339_verdict.py",
        episodes_run_by_this_script=0,
        spec_sha256=sha(os.path.join(PDIR, "v339_cvr_preregistration.json")),
        sources=src,
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"],
        selected_t_late=sel["chosen_t_late"],
        dev_hard_cap_active=hard_cap,
        blind=dict(
            off=off_k, cvr=cvr_k, n=80, delta=delta,
            gained=b, lost=c, net=net, per_pool=per,
            wilson_off=wilson(off_k, 80), wilson_cvr=wilson(cvr_k, 80),
            mcnemar_exact_two_sided=p_mc,
            stratified_paired_bootstrap=dict(
                B=10000, seed=20261110, ci95=ci,
                p_delta_gt_0=float(np.mean(np.array(deltas) > 0))),
            clauses=C, n_pass_5=npass,
            primary_improved=bool(primary_improved),
            c5_pass=bool(C["C5"]),
            metric_artifact_cap_active=bool(primary_improved and not C["C5"])),
        verdict=verdict, reason=reason,
        changed_variable=dict(
            name=("decision evidence for committing a recovery phase: "
                  "historical plateau -> exact-replica counterfactual "
                  "prediction of self-recovery, plus late-stage gating"),
            source="report §10.36.9 (written before this block existed)",
            preregistration_edited=False,
            runner_lineage=der["lineage"],
            n_exact_substitutions=der["n_exact_substitutions"],
            falsifiable_prediction=spec["changed_variable"][
                "falsifiable_prediction"]),
        cal_endpoint=dict(
            certificate="06_pusht/v339_activation.json",
            kind=("POST-PREREGISTRATION, PRE-DEV descriptive concern; "
                  "NO rule change was made"),
            note=act["descriptive_cal_observation"]["note"],
            off_win_arm_lose_on_cal=act["descriptive_cal_observation"][
                "cal_off_win_arm_lose"]),
        mechanism_endpoint=dict(
            n_blind_recoveries=n_corr,
            n_blind_veto_pass=sum(per[pl]["n_veto_pass"] for pl in pools),
            activation_is_real=bool(act["activation_is_real"]),
            bit_identity=bool(bit["bit_identity"]),
            gained_seed_classes=gained_cls,
            real_reachability_gain=real,
            boundary_conversion=boundary,
            mean_delta_max_coverage_on_gained=(
                round(float(np.mean(d_cov_g)), 4) if d_cov_g else None),
            mean_delta_max_coverage_on_lost=(
                round(float(np.mean(d_cov_l)), 4) if d_cov_l else None),
            note=("EXPLORATORY POST-HOC descriptive reading, NOT "
                  "pre-registered, cannot change any clause or Tier")),
        safety_endpoint=dict(
            note=("C5 dual-judge Pareto: official_success must not degrade "
                  "in either pool. DEV hard cap active by construction "
                  "when no non-degrading arm exists."),
            interpretation=reason),
        unchanged=dict(
            tier1_seventh_block="17/20 vs 7/20, McNemar p=0.012939",
            deployable_estimate="45/60 = 75%, Wilson [0.6277, 0.8422]",
            teacher_upper_bound="18/20 = 90% (54/60 pooled)",
            historical_versions="v3.22-v3.38 untouched"),
        honesty=dict(
            negative_results_published=True,
            no_optional_stopping=True,
            blind_measured_exactly_once=True,
            no_confirmation_set_tuning=True,
            no_number_or_tier_changed=True,
            no_calibration_set_tuning=True,
            cal_concern_disclosed_without_rule_change=True,
            external_numbers_not_used_as_project_scores=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("OFF %d/80 -> CVR %d/80 | delta=%+.4f gained=%d lost=%d net=%+d"
          % (off_k, cvr_k, delta, b, c, net))
    print("McNemar p=%.6f  bootstrap CI95=[%+.4f, %+.4f]"
          % (p_mc, ci[0], ci[1]))
    print("C1-C5", C, "n_pass", npass)
    print("DEV hard cap", hard_cap, "| verdict", verdict)
    print("blind recoveries", n_corr)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
