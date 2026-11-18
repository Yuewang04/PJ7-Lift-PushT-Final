#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""221 - v3.36 PAM ZERO-EPISODE pre-registered verdict.

Recomputes Wilson 95%, McNemar exact two-sided, stratified paired bootstrap
(B=10000, seed=20261107), the FOUR frozen clauses C1-C4 AND the new
DUAL-JUDGE PARETO clause C5 from the four frozen blind JSONs.  Also performs
the pre-registered gained-seed decomposition (214 method) and reports the
mandatory per-pool official_success safety endpoint.  Published regardless
of sign; no re-scoring, no re-seeding, no optional stopping.
"""
import datetime, hashlib, json, math, os
import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v336_pam_preregistration.json")
SELF = os.path.join(PDIR, "v336_dev_selection.json")
DIAG = os.path.join(PDIR, "v336_judge_conflict_diag.json")
OUT = os.path.join(PDIR, "v336_pam_verdict.json")
FILES = dict(
    B1_OFF=os.path.join(PDIR, "v336_B1_OFF_110.json"),
    B1_PAM=os.path.join(PDIR, "v336_B1_PAM.json"),
    B2_OFF=os.path.join(PDIR, "v336_B2_OFF_110.json"),
    B2_PAM=os.path.join(PDIR, "v336_B2_PAM.json"))
B1 = list(range(60000, 60040))
B2 = list(range(61000, 61040))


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
    return 1.0 if n == 0 else float(
        min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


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


def failure_composition(d):
    f = [r for r in d["rows"] if not r["success"]]
    return dict(n_failures=len(f),
                never_reached_090=sum(not r["reached_090"] for r in f),
                reached_090_but_failed=sum(
                    bool(r["reached_090"]) for r in f),
                in_nearmiss_085_090=sum(
                    0.85 <= r["max_coverage"] < 0.90 for r in f),
                mean_max_reward_last40=round(float(np.mean(
                    [max(r["cov_curve"][-40:]) if r["cov_curve"] else 0.0
                     for r in f])), 4) if f else None)


def arm_summary(d, is_pam):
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
        mean_steps=round(float(np.mean([r["steps"] for r in rows])), 1),
        failure_composition=failure_composition(d))
    if is_pam:
        out["pam"] = dict(
            mode=d["config"]["pam_mode"],
            gate=rows[0]["pam"]["gate"],
            n_activations=sum(int(r["pam"]["n_activations"]) for r in rows),
            n_updates=sum(int(r["pam"]["n_updates"]) for r in rows),
            n_decays=sum(int(r["pam"]["n_decays"]) for r in rows),
            n_gate_closes=sum(int(r["pam"]["n_gate_closes"]) for r in rows),
            n_wins=sum(int(r["pam"]["n_wins"]) for r in rows),
            n_episodes_with_zero_updates=sum(
                int(r["pam"]["n_updates"]) == 0 for r in rows),
            mean_mu_norm=round(float(np.mean(
                [r["pam"]["mu_norm"] for r in rows])), 4))
    return out


def gained_kind(off):
    if off["official_success"]:
        return "BOUNDARY_CONVERSION"
    if not off["reached_090"]:
        return "REAL_REACHABILITY_GAIN"
    if off["max_hold"] < 5:
        return "DWELL_RESCUE"
    return "OTHER"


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
            assert d["version"] == "v3.36", k
            assert d["script"] == "scripts/216_pusht_pam.py", k
            assert d["config"]["pam_mode"] == sel["chosen_mode"], k

    B = {k: arm_summary(v, k.endswith("_PAM")) for k, v in D.items()}
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    kinds = {}
    for off, pam, gg, ll, dd in (
            (D["B1_OFF"], D["B1_PAM"], g1, l1, d1),
            (D["B2_OFF"], D["B2_PAM"], g2, l2, d2)):
        bo, bp = bits(off), bits(pam)
        assert set(bo) == set(bp)
        orow = {int(r["seed"]): r for r in off["rows"]}
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
                kinds[sd] = gained_kind(orow[sd])
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(B["B1_OFF"]["n_success"] + B["B2_OFF"]["n_success"])
    pam_k = int(B["B1_PAM"]["n_success"] + B["B2_PAM"]["n_success"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    boot = stratified_bootstrap(np.asarray(d1, float),
                                np.asarray(d2, float))
    P = dict(
        population="BLIND-1 + BLIND-2, 80 paired fresh seeds, OFF vs PAM",
        n=80, off_n_success=off_k, pam_n_success=pam_k,
        off_rate=round(off_k / 80, 6), pam_rate=round(pam_k / 80, 6),
        delta=round((pam_k - off_k) / 80, 6),
        off_wilson95=wilson(off_k, 80), pam_wilson95=wilson(pam_k, 80),
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost), mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1), net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    pam=B["B1_PAM"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2), net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    pam=B["B2_PAM"]["n_success"])))

    rules = design["clauses"]
    c1 = bool(pam_k >= off_k + 4)
    c2 = bool(B["B1_PAM"]["n_success"] >= B["B1_OFF"]["n_success"] and
              B["B2_PAM"]["n_success"] >= B["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    off_official = {p: B[p + "_OFF"]["n_official_success"]
                    for p in ("B1", "B2")}
    pam_official = {p: B[p + "_PAM"]["n_official_success"]
                    for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2")
                if pam_official[p] < off_official[p]]
    c5 = bool(len(degraded) == 0)
    clauses = {
        "C1": {"pass": c1, "value": int(pam_k - off_k), "rule": rules["C1"]},
        "C2": {"pass": c2,
               "value": dict(B1=P["per_block"]["B1"]["net"],
                             B2=P["per_block"]["B2"]["net"]),
               "rule": rules["C2"]},
        "C3": {"pass": c3,
               "value": dict(net=len(gained) - len(lost), mcnemar_p=p_mc),
               "rule": rules["C3"]},
        "C4": {"pass": c4, "value": boot["ci95"], "rule": rules["C4"]},
        "C5": {"pass": c5,
               "value": dict(per_pool=dict(off=off_official,
                                           pam=pam_official),
                             degraded_pools=degraded),
               "rule": rules["C5"]},
    }
    n4 = int(c1 + c2 + c3 + c4)
    n5 = n4 + int(c5)
    cap = bool(sel["blind_verdict_hard_capped_at_tier3"])
    primary_improved = bool(pam_k > off_k)
    metric_cap = bool(primary_improved and not c5)
    safety = dict(
        name="official_success (environment is_success)",
        status="MANDATORY HARD CLAUSE C5 (dual-judge Pareto) - cannot "
               "rescue a failed primary endpoint",
        rule=rules["C5"],
        per_pool={p: dict(off=off_official[p], pam=pam_official[p],
                          delta=pam_official[p] - off_official[p])
                  for p in ("B1", "B2")},
        pooled_off=sum(off_official.values()),
        pooled_pam=sum(pam_official.values()),
        degraded_pools=degraded,
        primary_improved=primary_improved,
        metric_artifact_cap_active=metric_cap,
        interpretation=(
            "CAP TRIGGERED: project judge improved while the environment's "
            "own success degraded in %s. Report ONLY as a metric artifact."
            % degraded if metric_cap else
            "C5 PASS: no official_success degradation in either pool. "
            "This endpoint can never RAISE a Tier by itself."))

    # Frozen verdict map.  Metric-artifact cap has priority over n4 (same
    # precedence as v3.35 209); the DEV hard cap has priority over support.
    if metric_cap:
        verdict = "TIER-3 METRIC ARTIFACT ONLY (%d/4, C5 FAIL)" % n4
    elif cap:
        verdict = "TIER-3 CAPPED (%d/4, no DEV-nondegrading arm)" % n4
    elif n4 == 4 and c5:
        verdict = "TIER-2 PROSPECTIVE SUPPORT (5/5)"
    elif n4 >= 1:
        verdict = "TIER-3 BOUNDARY (%d/4, C5 %s)" % (
            n4, "PASS" if c5 else "FAIL")
    else:
        verdict = "TIER-3 NEGATIVE (0/4)"

    kind_counts = {k: sum(v == k for v in kinds.values()) for k in
                   ("REAL_REACHABILITY_GAIN", "DWELL_RESCUE",
                    "BOUNDARY_CONVERSION", "OTHER")}
    mechanism = dict(
        gained_seed_decomposition=dict(
            status="PRE-REGISTERED MECHANISM-CONSISTENCY READOUT - "
                   "never changes any clause or Tier",
            counts=kind_counts,
            by_seed=kinds,
            note=("PAM is structurally inactive at c_now >= 0.85, so "
                  "BOUNDARY_CONVERSION gains should be rare. A gain made "
                  "mostly of REAL_REACHABILITY_GAIN is the mechanism-"
                  "consistent signature.")),
        activation=dict(
            B1=B["B1_PAM"]["pam"], B2=B["B2_PAM"]["pam"],
            activation_is_real=bool(
                B["B1_PAM"]["pam"]["n_updates"] > 0
                and B["B2_PAM"]["pam"]["n_updates"] > 0),
            note=("A null result here cannot be dismissed as an "
                  "implementation placebo: memory was actually carried "
                  "across replans on blind seeds.")),
        dev_arms={x["arm"]: dict(net=x["net"],
                                 updates_D1=x["activation"]["D1"][
                                     "n_updates"],
                                 updates_D2=x["activation"]["D2"][
                                     "n_updates"])
                  for x in sel["arms"]},
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"])

    out = dict(
        kind="ZERO-EPISODE PRE-REGISTERED VERDICT - v3.36 PAM",
        script="scripts/221_pusht_pam_verdict.py",
        generated_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        spec_sha256=spec["spec_sha256"], spec_file_sha256=sha(SPEC),
        selected_arm_file="v336_dev_selection.json",
        selected_arm=sel["chosen_arm"], selected_mode=sel["chosen_mode"],
        no_nondegrading_arm=bool(sel["no_nondegrading_arm"]),
        blind_verdict_hard_capped_at_tier3=cap,
        primary=P, arm_summaries=B, clauses=clauses,
        n_clauses_pass_primary4=n4, n_clauses_pass_all5=n5,
        dev_hard_cap=cap, safety_endpoint=safety,
        metric_artifact_cap_active=metric_cap,
        mechanism_evidence=mechanism,
        secondary_endpoint=dict(
            status="DESCRIPTIVE SECONDARY ENDPOINT - CANNOT rescue a "
                   "failed primary endpoint, NEVER changes any Tier",
            metric="mean of per-episode maximum reward",
            off_B1=B["B1_OFF"]["mean_max_reward"],
            pam_B1=B["B1_PAM"]["mean_max_reward"],
            off_B2=B["B2_OFF"]["mean_max_reward"],
            pam_B2=B["B2_PAM"]["mean_max_reward"]),
        failure_composition_shift=dict(
            status="DESCRIPTIVE MECHANISTIC ENDPOINT",
            off={p: B[p + "_OFF"]["failure_composition"]
                 for p in ("B1", "B2")},
            pam={p: B[p + "_PAM"]["failure_composition"]
                 for p in ("B1", "B2")}),
        external_replication=dict(
            status="DESCRIPTIVE ONLY - NOT a method comparison, NOT tuning",
            metric="OFF (frozen 110) success rate on 80 brand-new seeds",
            off_rate=round(off_k / 80, 6),
            off_wilson95=wilson(off_k, 80),
            v328_pooled="45/60 = 75%",
            note="descriptive only; no pooling, no cross-block test"),
        scope_reference=dict(
            file="v336_judge_conflict_diag.json",
            sha256=sha(DIAG),
            v335_gained_decomposition=diag["pooled"]["gained_kinds"],
            judge_mutual_exclusion=diag["judge_mutual_exclusion"][
                "statement"],
            note=("v3.35 verdict, clauses, Tier and files are UNCHANGED; "
                  "this is a new attribution, not a re-interpretation of "
                  "any frozen number.")),
        judge_pathology=dict(
            note=("All arms use the SAME frozen judge: reward==1.0 "
                  "terminates while the judge needs [0.90,1.0) held 5 "
                  "steps. C5 was added precisely because these two judges "
                  "can trade off.")),
        literature_comparability=dict(
            note=("Published PushT numbers (LeRobot DP 63.8%, "
                  "arXiv:2608.18227 vision 97.2%) use a >=95% max-overlap "
                  "judge with NO 5-step hold; not directly comparable.")),
        mandatory_publication=dict(
            publish_negative_or_boundary_result=True,
            no_post_hoc_arm_reselection=True, no_optional_stopping=True,
            no_confirmation_set_tuning=True,
            historical_main_numbers_frozen=True,
            seventh_block="17/20 vs 7/20, McNemar p=0.012939, 4/4, "
                          "TIER-1, unchanged",
            v328_pooled="45/60 = 75%, unchanged",
            v335="TIER-3 METRIC ARTIFACT ONLY (3/4), unchanged"),
        verdict=verdict)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("=== V336 ZERO-EPISODE VERDICT ===")
    print("OFF %d/80 -> PAM %d/80 (net %+d), gained %d lost %d" %
          (off_k, pam_k, pam_k - off_k, len(gained), len(lost)))
    print("McNemar p=%.6f bootstrap CI=%s" % (p_mc, boot["ci95"]))
    print("clauses C1-C4 %d/4, C5 %s (official %s -> %s)" %
          (n4, "PASS" if c5 else "FAIL",
           sum(off_official.values()), sum(pam_official.values())))
    print("gained decomposition", kind_counts)
    print("VERDICT:", verdict)


if __name__ == "__main__":
    main()
