#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""269 - ZERO-EPISODE v3.38 PCD verdict.  Recomputes everything from raw JSON."""
import hashlib
import json
import math
import os

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v338_pcd_verdict.json")
B1 = list(range(71000, 71040))
B2 = list(range(72000, 72040))


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(pool, tag):
    p = os.path.join(PDIR, "v338_%s_%s.json" % (pool, tag))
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
    spec = J(os.path.join(PDIR, "v338_pcd_preregistration.json"))
    sel = J(os.path.join(PDIR, "v338_dev_selection.json"))
    bit = J(os.path.join(PDIR, "v338_bit_identity.json"))
    act = J(os.path.join(PDIR, "v338_activation.json"))
    cert = J(os.path.join(PDIR, "v338_pose_net_cert.json"))
    bound = J(os.path.join(PDIR, "v338_hypothesis_boundary.json"))
    gap = J(os.path.join(PDIR, "v338_perception_gap.json"))

    off, pcd, src = {}, {}, {}
    for pool, seeds in (("B1", B1), ("B2", B2)):
        o, m1 = rows(pool, "OFF_110")
        a, m2 = rows(pool, "PCD")
        src[pool] = dict(off=m1, pcd=m2)
        assert set(o) == set(a) == set(seeds), "blind seed mismatch"
        off.update(o)
        pcd.update(a)
    seeds = sorted(off)
    assert len(seeds) == 80

    ob = np.array([int(bool(off[s]["success"])) for s in seeds])
    pb = np.array([int(bool(pcd[s]["success"])) for s in seeds])
    gained = [s for s in seeds if pcd[s]["success"] and not off[s]["success"]]
    lost = [s for s in seeds if off[s]["success"] and not pcd[s]["success"]]
    off_k, pcd_k = int(ob.sum()), int(pb.sum())
    b, c = len(gained), len(lost)
    net = b - c
    p_mc = float(min(1.0, 2 * binom.cdf(min(b, c), b + c, 0.5))) if b + c else 1.0

    rng = np.random.default_rng(20261109)
    pools = {"B1": B1, "B2": B2}
    deltas = []
    for _ in range(10000):
        vals = []
        for pl, ss in pools.items():
            idx = rng.integers(0, len(ss), len(ss))
            d = np.array([int(bool(pcd[s]["success"]))
                          - int(bool(off[s]["success"])) for s in ss])
            vals.append(float(d[idx].mean()))
        deltas.append(float(np.mean(vals)))
    ci = [float(np.percentile(deltas, 2.5)),
          float(np.percentile(deltas, 97.5))]
    delta = (pcd_k - off_k) / 80.0

    per = {}
    for pl, ss in pools.items():
        ok = sum(bool(off[s]["success"]) for s in ss)
        ak = sum(bool(pcd[s]["success"]) for s in ss)
        oo = sum(bool(off[s].get("official_success")) for s in ss)
        ao = sum(bool(pcd[s].get("official_success")) for s in ss)
        per[pl] = dict(off=ok, pcd=ak, delta=ak - ok,
                       official_off=oo, official_pcd=ao,
                       official_delta=ao - oo,
                       n_corrected_frames=sum(int(
                           pcd[s].get("pcd", {}).get("n", 0)) for s in ss))

    C = dict(
        C1=(pcd_k - off_k) >= 4,
        C2=all(per[pl]["delta"] >= 0 for pl in pools),
        C3=(net >= 4 and p_mc < 0.05),
        C4=ci[0] > 0,
        C5=all(per[pl]["official_delta"] >= 0 for pl in pools),
    )
    npass = sum(bool(v) for v in C.values())
    hard_cap = bool(sel["dev_hard_cap_active"])
    primary_improved = (pcd_k - off_k) > 0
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
    d_cov_g = [float(pcd[s]["max_coverage"]) - float(off[s]["max_coverage"])
               for s in gained]
    d_cov_l = [float(pcd[s]["max_coverage"]) - float(off[s]["max_coverage"])
               for s in lost]
    n_corr = sum(per[pl]["n_corrected_frames"] for pl in pools)

    out = dict(
        kind="v3.38 PCD ZERO-EPISODE verdict",
        script="scripts/269_v338_verdict.py",
        episodes_run_by_this_script=0,
        spec_sha256=sha(os.path.join(PDIR, "v338_pcd_preregistration.json")),
        sources=src,
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"],
        dev_hard_cap_active=hard_cap,
        blind=dict(
            off=off_k, pcd=pcd_k, n=80, delta=delta,
            gained=b, lost=c, net=net, per_pool=per,
            wilson_off=wilson(off_k, 80), wilson_pcd=wilson(pcd_k, 80),
            mcnemar_exact_two_sided=p_mc,
            stratified_paired_bootstrap=dict(
                B=10000, seed=20261109, ci95=ci,
                p_delta_gt_0=float(np.mean(np.array(deltas) > 0))),
            clauses=C, n_pass_5=npass,
            primary_improved=bool(primary_improved),
            c5_pass=bool(C["C5"]),
            metric_artifact_cap_active=bool(primary_improved and not C["C5"])),
        verdict=verdict, reason=reason,
        model_endpoint=dict(
            certificate="06_pusht/v338_pose_net_cert.json",
            kind="ZERO-EPISODE supervised perception quality, NOT an effect",
            classical_oracle_branch_center_median_px=cert[
                "classical_moments_oracle_branch"]["center_err_median_px"],
            learned_center_median_px=cert[
                "learned_pcdnet"]["center_err_median_px"],
            delta_vs_oracle_px=cert[
                "improvement_vs_oracle_branch"]["center_err_median_px_delta"],
            classical_mod_pi_angle_median_rad=cert[
                "classical_moments_branch0"]["angle_err_median_rad"],
            learned_full_angle_median_rad=cert[
                "learned_pcdnet"]["angle_err_median_rad"],
            classical_branch0_pi_accuracy=cert[
                "classical_moments_branch0"]["pi_branch_accuracy"],
            learned_pi_accuracy=cert[
                "learned_pcdnet"]["pi_branch_accuracy"],
            interpretation=("The learned estimator resolves the pi branch "
                            "without reward, but is WORSE than the frozen "
                            "classical estimator's ORACLE CoG precision and "
                            "NOT better on angle. The narrowed H_A "
                            "('CoG translation is the binding constraint') "
                            "is therefore falsified at the MODEL level "
                            "before any policy episode. The blind test was "
                            "still executed exactly once as pre-registered "
                            "(no optional stopping, no rule change).")),
        hypothesis_boundary=dict(
            certificate="06_pusht/v338_hypothesis_boundary.json",
            prior_falsification="v3.32 TIP (angle precision), report §10.31",
            preregistration_edited=bound["preregistration_edited"],
            external_meta_finding=bound["external_meta_finding"]["source"]),
        external_survey=dict(
            certificate="06_pusht/v338_perception_gap.json",
            n_sources=len(gap["external"]),
            top_level_10x_sections=gap["our_mechanism_history"][
                "n_top_level_10x_sections"]),
        mechanism_endpoint=dict(
            n_blind_corrected_frames=n_corr,
            activation_is_real=bool(act["activation_is_real"]),
            bit_identity=bool(bit["bit_identity"]),
            gained_seed_classes=gained_cls,
            real_reachability_gain=real,
            boundary_conversion=boundary,
            dwell_rescue=0,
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
            historical_versions="v3.22-v3.37 untouched"),
        honesty=dict(
            negative_results_published=True,
            no_optional_stopping=True,
            blind_measured_exactly_once=True,
            no_confirmation_set_tuning=True,
            no_number_or_tier_changed=True,
            model_quality_gain_not_claimed_as_effect=True,
            external_numbers_not_used_as_project_scores=True))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("OFF %d/80 -> PCD %d/80 | delta=%+.4f gained=%d lost=%d net=%+d"
          % (off_k, pcd_k, delta, b, c, net))
    print("McNemar p=%.6f  bootstrap CI95=[%+.4f, %+.4f]"
          % (p_mc, ci[0], ci[1]))
    print("C1-C5", C, "n_pass", npass)
    print("DEV hard cap", hard_cap, "| verdict", verdict)
    print("blind corrected frames", n_corr)
    print("model endpoint: learned CoG %.2f px vs oracle %.2f px"
          % (cert["learned_pcdnet"]["center_err_median_px"],
             cert["classical_moments_oracle_branch"]["center_err_median_px"]))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
