#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""209 - v3.35 ASR ZERO-EPISODE verdict.

Recomputes Wilson 95%, McNemar exact two-sided, stratified paired
bootstrap (B=10000, seed=20261107), the four frozen clauses, the DEV
hard cap and the MANDATORY official_success safety endpoint from the four
frozen blind JSONs.  Published regardless of sign.
"""
import datetime, hashlib, json, math, os

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v335_asr_preregistration.json")
SELF = os.path.join(PDIR, "v335_dev_selection.json")
ATTR = os.path.join(PDIR, "v335_failure_attribution.json")
OUT = os.path.join(PDIR, "v335_asr_verdict.json")
FILES = dict(
    B1_OFF=os.path.join(PDIR, "v335_B1_OFF_110.json"),
    B1_ASR=os.path.join(PDIR, "v335_B1_ASR.json"),
    B2_OFF=os.path.join(PDIR, "v335_B2_OFF_110.json"),
    B2_ASR=os.path.join(PDIR, "v335_B2_ASR.json"),
)
B1 = list(range(55000, 55040))
B2 = list(range(56000, 56040))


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


def arm_summary(d, is_asr):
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
            [r["steps"] for r in rows])), 1),
        failure_composition=failure_composition(d))
    if is_asr:
        ex = [int(r["asr"]["n_extra_scored"]) for r in rows]
        wi = [int(r["asr"]["n_wins"]) for r in rows]
        refs = [int(r["asr"]["n_refinements"]) for r in rows]
        out["asr"] = dict(
            mode=d["config"]["asr_mode"],
            topk=d["config"]["asr_topk"],
            n_extra_scored_total=sum(ex),
            n_wins_total=sum(wi),
            n_refinements_total=sum(refs),
            n_episodes_with_zero_extra=sum(x == 0 for x in ex),
            n_episodes_with_zero_wins=sum(x == 0 for x in wi),
            mean_extra_per_episode=round(sum(ex) / max(1, len(ex)), 2),
            lambda_hist_union={kk: sum(r["asr"]["lambda_hist"].get(kk, 0)
                                       for r in rows)
                               for kk in sorted(set(
                                   kk for r in rows
                                   for kk in r["asr"]["lambda_hist"]))})
    return out


def main():
    spec, sel, attr = J(SPEC), J(SELF), J(ATTR)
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
            assert d["version"] == "v3.35", k
            assert d["script"] == "scripts/205_pusht_asr.py", k
            assert d["config"]["asr_mode"] == sel["chosen_mode"], k

    B = {k: arm_summary(v, k.endswith("_ASR")) for k, v in D.items()}
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for off, asr, gg, ll, dd in (
            (D["B1_OFF"], D["B1_ASR"], g1, l1, d1),
            (D["B2_OFF"], D["B2_ASR"], g2, l2, d2)):
        bo, bp = bits(off), bits(asr)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(B["B1_OFF"]["n_success"] + B["B2_OFF"]["n_success"])
    asr_k = int(B["B1_ASR"]["n_success"] + B["B2_ASR"]["n_success"])
    p_mc = round(mcnemar_exact(len(gained), len(lost)), 8)
    boot = stratified_bootstrap(np.asarray(d1, float),
                                np.asarray(d2, float))
    P = dict(
        population="BLIND-1 + BLIND-2, 80 paired fresh seeds, OFF vs ASR",
        n=80, off_n_success=off_k, asr_n_success=asr_k,
        off_rate=round(off_k / 80, 6), asr_rate=round(asr_k / 80, 6),
        delta=round((asr_k - off_k) / 80, 6),
        off_wilson95=wilson(off_k, 80), asr_wilson95=wilson(asr_k, 80),
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1), net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    asr=B["B1_ASR"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2), net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    asr=B["B2_ASR"]["n_success"])))

    rules = design["clauses"]
    c1 = bool(asr_k >= off_k + 4)
    c2 = bool(B["B1_ASR"]["n_success"] >= B["B1_OFF"]["n_success"] and
              B["B2_ASR"]["n_success"] >= B["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    clauses = {
        "C1": {"pass": c1, "value": int(asr_k - off_k),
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
    asr_official = {p: B[p + "_ASR"]["n_official_success"]
                    for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2")
                if asr_official[p] < off_official[p]]
    primary_improved = bool(asr_k > off_k)
    metric_cap = bool(primary_improved and len(degraded) > 0)
    safety = dict(
        name="official_success (environment is_success)",
        status="MANDATORY DESCRIPTIVE SAFETY ENDPOINT - cannot rescue a "
               "failed primary endpoint, can only CAP a positive one",
        rule=design["mandatory_safety_endpoint"]["rule"],
        per_pool={p: dict(off=off_official[p], asr=asr_official[p],
                          delta=asr_official[p] - off_official[p])
                  for p in ("B1", "B2")},
        pooled_off=sum(off_official.values()),
        pooled_asr=sum(asr_official.values()),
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

    act = dict(
        dev_arms={x["arm"]: dict(net=x["net"],
                                 extra_D1=x["asr_D1"][
                                     "n_extra_scored_total"],
                                 extra_D2=x["asr_D2"][
                                     "n_extra_scored_total"],
                                 wins_D1=x["asr_D1"]["n_wins_total"],
                                 wins_D2=x["asr_D2"]["n_wins_total"])
                  for x in sel["arms"]},
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(B1=B["B1_ASR"]["asr"], B2=B["B2_ASR"]["asr"]),
        activation_is_real=bool(
            B["B1_ASR"]["asr"]["n_extra_scored_total"] > 0
            and B["B2_ASR"]["asr"]["n_extra_scored_total"] > 0),
        note="Unlike v3.33 (selected arm projected 0 times), the ASR "
             "stage-2 refinement actually generates, scores and "
             "sometimes SELECTS scaled candidates on blind seeds.  A null "
             "result here therefore CANNOT be dismissed as an "
             "implementation placebo; it is evidence about the "
             "hypothesis itself.")

    secondary = dict(
        status="DESCRIPTIVE SECONDARY ENDPOINT - CANNOT rescue a failed "
               "primary endpoint, NEVER changes any Tier or clause",
        metric="mean of per-episode maximum reward (closeness to target)",
        off_B1=B["B1_OFF"]["mean_max_reward"],
        asr_B1=B["B1_ASR"]["mean_max_reward"],
        off_B2=B["B2_OFF"]["mean_max_reward"],
        asr_B2=B["B2_ASR"]["mean_max_reward"],
        note="The frozen primary judge requires reward >= 0.90 HELD for "
             "5 consecutive steps while avoiding reward == 1.0 "
             "(environment termination).  Getting closer is not the "
             "same as holding.")

    failshift = dict(
        status="DESCRIPTIVE MECHANISTIC ENDPOINT - NEVER changes any Tier "
               "or clause",
        off=dict(B1=B["B1_OFF"]["failure_composition"],
                 B2=B["B2_OFF"]["failure_composition"]),
        asr=dict(B1=B["B1_ASR"]["failure_composition"],
                 B2=B["B2_ASR"]["failure_composition"]),
        note="Tests whether widening the candidate library's scale "
             "actually moves failures out of the dominant "
             "'never reached 0.90' stall-collapse category.")

    corr = dict(
        status="ZERO-EPISODE SCOPE CORRECTION - bounds the CAUSAL "
               "PRIORITY of v3.32-v3.34; does NOT falsify any prior "
               "measurement and modifies NO historical number, clause, "
               "Tier or file",
        attribution_file="06_pusht/v335_failure_attribution.json",
        frozen_off_failures=attr["frozen_OFF_110_pooled"]["n_failure"],
        never_reached_090=attr["frozen_OFF_110_pooled"][
            "failure_never_reached_090"],
        reached_090_but_failed=attr["frozen_OFF_110_pooled"][
            "failure_reached_090_but_failed"],
        near_miss_gap=attr["frozen_OFF_110_pooled"][
            "failure_in_nearmiss_085_090"],
        polish_win_rate_all=attr["frozen_OFF_110_pooled"][
            "polish_win_rate_all"],
        statement=attr["interpretation"],
        historical_files_untouched=True)

    out = dict(
        kind="ZERO-EPISODE PRE-REGISTERED VERDICT - v3.35 ASR",
        script="scripts/209_pusht_asr_verdict.py",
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
        failure_composition_shift=failshift,
        scope_correction=corr,
        external_replication=dict(
            status="DESCRIPTIVE ONLY - NOT a method comparison, NOT tuning, "
                   "NEVER changes any Tier",
            metric="OFF (frozen 110) success rate on 80 brand-new seeds",
            off_rate=P["off_rate"], off_wilson95=P["off_wilson95"],
            v328_pooled="45/60 = 75%",
            note="Cross-pool rates are descriptive; no pooling, no "
                 "cross-block significance test, no candidate promotion."),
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

    print("OFF %d/80 -> ASR %d/80  delta=%+.4f" %
          (off_k, asr_k, P["delta"]))
    print("B1 %d->%d  B2 %d->%d" %
          (B["B1_OFF"]["n_success"], B["B1_ASR"]["n_success"],
           B["B2_OFF"]["n_success"], B["B2_ASR"]["n_success"]))
    print("gained %d lost %d net %+d  McNemar p=%.6f  CI %s" %
          (len(gained), len(lost), P["net"], p_mc, boot["ci95"]))
    print("clauses %d/4  dev_cap %s  metric_cap %s" %
          (n_pass, cap, metric_cap))
    print("official_success OFF %d -> ASR %d degraded %s" %
          (sum(off_official.values()), sum(asr_official.values()), degraded))
    print("activation real?", act["activation_is_real"],
          "extra B1/B2",
          act["blind"]["B1"]["n_extra_scored_total"],
          act["blind"]["B2"]["n_extra_scored_total"],
          "wins", act["blind"]["B1"]["n_wins_total"],
          act["blind"]["B2"]["n_wins_total"])
    print("failure never090 OFF %d -> ASR %d" %
          (sum(B[p + "_OFF"]["failure_composition"]["never_reached_090"]
               for p in ("B1", "B2")),
           sum(B[p + "_ASR"]["failure_composition"]["never_reached_090"]
               for p in ("B1", "B2"))))
    print("VERDICT", verdict)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
