#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""220 - v3.36 PAM ZERO-EPISODE pre-registered verdict.

Recomputes Wilson 95%, McNemar exact two-sided, stratified paired
bootstrap (B=10000, seed=20261107), C1-C4 plus the NEW C5 dual-judge
Pareto clause, the DEV hard cap, the mandatory official_success safety
endpoint, the pre-registered gained-seed decomposition and mechanism
activation from the FOUR frozen blind JSONs.  Written BEFORE any blind
episode exists.  Published regardless of sign.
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
    B2_PAM=os.path.join(PDIR, "v336_B2_PAM.json"),
)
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


def rows(d):
    return {int(r["seed"]): r for r in d["rows"]}


def kind_of_gain(off_row):
    """Same classification as the frozen 214 zero-episode certificate."""
    if bool(off_row["official_success"]):
        return "BOUNDARY_CONVERSION"
    if not bool(off_row["reached_090"]):
        return "REAL_REACHABILITY_GAIN"
    return "DWELL_RESCUE"


def arm_summary(d, is_pam):
    rs = d["rows"]
    k = sum(1 for r in rs if r["success"])
    out = dict(
        n_success=k, n=len(rs), rate=round(k / len(rs), 6),
        wilson95=wilson(k, len(rs)),
        n_reached_090=sum(1 for r in rs if r["reached_090"]),
        n_official_success=sum(1 for r in rs if r["official_success"]),
        mean_max_reward=round(float(np.mean(
            [r["max_coverage"] for r in rs])), 4),
        mean_n_plans=round(float(np.mean([r["n_plans"] for r in rs])), 3),
        mean_n_parks=round(float(np.mean([r["n_parks"] for r in rs])), 3),
        mean_steps=round(float(np.mean([r["steps"] for r in rs])), 1),
        n_failures_never_reached_090=sum(
            1 for r in rs if not r["success"] and not r["reached_090"]))
    if is_pam:
        out["pam"] = dict(
            mode=d["config"]["pam_mode"],
            gate=d["config"].get("pam_gate", 0.85),
            n_activations_total=sum(int(r["pam"]["n_activations"])
                                    for r in rs),
            n_updates_total=sum(int(r["pam"]["n_updates"]) for r in rs),
            n_decays_total=sum(int(r["pam"]["n_decays"]) for r in rs),
            n_gate_closes_total=sum(int(r["pam"]["n_gate_closes"])
                                    for r in rs),
            n_wins_total=sum(int(r["pam"]["n_wins"]) for r in rs),
            n_episodes_with_zero_updates=sum(
                int(r["pam"]["n_updates"]) == 0 for r in rs),
            mean_mu_norm=round(float(np.mean(
                [r["pam"]["mu_norm"] for r in rs])), 4))
    return out


def main():
    spec, sel, diag = J(SPEC), J(SELF), J(DIAG)
    design = spec["design"]
    rules = design["clauses"]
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
    for off, pam, gg, ll, dd in (
            (D["B1_OFF"], D["B1_PAM"], g1, l1, d1),
            (D["B2_OFF"], D["B2_PAM"], g2, l2, d2)):
        bo, bp = bits(off), bits(pam)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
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
        net=len(gained) - len(lost),
        mcnemar_exact_p=p_mc,
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1), net=len(g1) - len(l1),
                    off=B["B1_OFF"]["n_success"],
                    pam=B["B1_PAM"]["n_success"]),
            B2=dict(gained=len(g2), lost=len(l2), net=len(g2) - len(l2),
                    off=B["B2_OFF"]["n_success"],
                    pam=B["B2_PAM"]["n_success"])))

    # ---- frozen clauses -------------------------------------------------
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
               "value": {p: dict(off=off_official[p],
                                 pam=pam_official[p],
                                 delta=pam_official[p] - off_official[p])
                         for p in ("B1", "B2")},
               "rule": rules["C5"]},
    }
    n4 = int(c1 + c2 + c3 + c4)
    n5 = int(n4 + c5)
    cap = bool(sel["blind_verdict_hard_capped_at_tier3"])
    primary_improved = bool(pam_k > off_k)
    metric_cap = bool(primary_improved and not c5)

    # ---- frozen verdict map (218), applied verbatim ---------------------
    vmap = rules["verdict_map"]
    if metric_cap:
        verdict = ("TIER-3 METRIC ARTIFACT ONLY (%d/4)" % n4
                   if n4 < 4 else vmap["all_four_but_C5_fails"])
    elif n4 == 4 and c5 and not cap:
        verdict = vmap["all_four_and_C5_no_cap"]
    elif n4 == 4 and c5 and cap:
        verdict = vmap["all_four_with_dev_cap"]
    elif n4 >= 1:
        verdict = "TIER-3 BOUNDARY (%d/4)" % n4
    else:
        verdict = vmap["zero_of_four"]

    safety = dict(
        name="official_success (environment is_success)",
        status="MANDATORY HARD CLAUSE C5 - cannot rescue a failed primary "
               "endpoint; can only CAP a positive one",
        rule=design["mandatory_safety_endpoint"]["rule"],
        per_pool={p: dict(off=off_official[p], pam=pam_official[p],
                          delta=pam_official[p] - off_official[p])
                  for p in ("B1", "B2")},
        pooled_off=sum(off_official.values()),
        pooled_pam=sum(pam_official.values()),
        degraded_pools=degraded,
        c5_pass=c5,
        primary_improved=primary_improved,
        metric_artifact_cap_active=metric_cap,
        interpretation=(
            ("CAP TRIGGERED: the primary judge improved while the "
             "environment's own success rate degraded in %s.  This may "
             "ONLY be reported as judge/termination-boundary alignment, "
             "NEVER as PushT task-capability gain." % degraded)
            if metric_cap else
            ("C5 FAILED: official_success degraded in %s, but the PRIMARY "
             "judge did NOT improve (OFF %d/80 -> PAM %d/80), so the "
             "v3.35-style metric-artifact cap is NOT applicable.  This is "
             "a plain NEGATIVE result on both judges; no capability claim "
             "is possible and the result is published as-is."
             % (degraded, off_k, pam_k))
            if not c5 else
            "C5 passed.  This endpoint can never by itself raise a Tier."))

    # ---- pre-registered gained-seed decomposition -----------------------
    off_rows = {}
    off_rows.update(rows(D["B1_OFF"]))
    off_rows.update(rows(D["B2_OFF"]))
    kinds = [kind_of_gain(off_rows[sd]) for sd in gained]
    decomp = dict(
        status="PRE-REGISTERED DESCRIPTIVE MECHANISM-CONSISTENCY READOUT - "
               "NEVER changes any clause or Tier",
        method=("same classification as frozen "
                "06_pusht/v336_judge_conflict_diag.json: OFF "
                "official_success -> BOUNDARY_CONVERSION; else OFF never "
                "reached 0.90 -> REAL_REACHABILITY_GAIN; else DWELL_RESCUE"),
        n_gained=len(gained),
        n_real_reachability_gain=sum(
            x == "REAL_REACHABILITY_GAIN" for x in kinds),
        n_boundary_conversion=sum(x == "BOUNDARY_CONVERSION" for x in kinds),
        n_dwell_rescue=sum(x == "DWELL_RESCUE" for x in kinds),
        per_seed={str(sd): kind_of_gain(off_rows[sd]) for sd in gained},
        expectation=("PAM is STRUCTURALLY INACTIVE at reward >= 0.85, so "
                     "boundary conversions should be rare.  This is a "
                     "consistency readout, not a causal test."),
        v335_reference=dict(
            pooled_net=diag["pooled"]["net"],
            n_real=diag["pooled"]["real_reachability_gains"],
            n_boundary=diag["pooled"]["boundary_conversions"],
            n_dwell=diag["pooled"]["dwell_rescues"],
            note="FROZEN v3.35 decomposition; unchanged."))

    act = dict(
        dev_arms={x["arm"]: dict(net=x["net"],
                                 updates_D1=x["pam_D1"][
                                     "n_updates_total"],
                                 updates_D2=x["pam_D2"][
                                     "n_updates_total"])
                  for x in sel["arms"]},
        selected_arm=sel["chosen_arm"],
        selected_mode=sel["chosen_mode"],
        blind=dict(B1=B["B1_PAM"]["pam"], B2=B["B2_PAM"]["pam"]),
        activation_is_real=bool(
            B["B1_PAM"]["pam"]["n_updates_total"] > 0
            and B["B2_PAM"]["pam"]["n_updates_total"] > 0),
        gate_closes_are_descriptive=True,
        note="Unlike v3.33 (selected arm projected 0 times), the PAM "
             "memory is created, scored and UPDATED on blind seeds.  A "
             "null result therefore CANNOT be dismissed as an "
             "implementation placebo; it is evidence about the hypothesis.")

    secondary = dict(
        status="DESCRIPTIVE SECONDARY ENDPOINT - CANNOT rescue a failed "
               "primary endpoint, NEVER changes any Tier or clause",
        metric="mean of per-episode maximum reward (closeness to target)",
        off_B1=B["B1_OFF"]["mean_max_reward"],
        pam_B1=B["B1_PAM"]["mean_max_reward"],
        off_B2=B["B2_OFF"]["mean_max_reward"],
        pam_B2=B["B2_PAM"]["mean_max_reward"],
        note="The frozen primary judge requires reward >= 0.90 HELD for "
             "5 consecutive steps while avoiding reward == 1.0 "
             "(environment termination).  Getting closer is not the "
             "same as holding.")

    out = dict(
        kind="ZERO-EPISODE PRE-REGISTERED VERDICT - v3.36 PAM",
        script="scripts/220_pusht_pam_verdict.py",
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
        clauses=clauses,
        n_primary_clauses_pass=n4,
        n_clauses_pass=n5,
        n_clauses_total=5,
        c5_pass=c5,
        dev_hard_cap=cap,
        safety_endpoint=safety,
        metric_artifact_cap_active=metric_cap,
        dual_judge_decomposition=decomp,
        mechanism_evidence=act,
        secondary_endpoint=secondary,
        judge_mutual_exclusion=dict(
            statement=diag["judge_mutual_exclusion"]["statement"],
            note="FROZEN zero-episode source-level proof: one episode can "
                 "satisfy at most ONE of the two judges."),
        scope_of_v335=spec["scope_of_v335"],
        external_replication=dict(
            status="DESCRIPTIVE ONLY - NOT a method comparison, NOT tuning, "
                   "NEVER changes any Tier",
            metric="OFF (frozen 110) success rate on 80 brand-new seeds",
            off_rate=P["off_rate"], off_wilson95=P["off_wilson95"],
            v328_pooled="45/60 = 75%",
            note="Cross-pool rates are descriptive; no pooling, no "
                 "cross-block significance test, no candidate promotion."),
        judge_pathology=dict(
            note="All arms are scored by the SAME frozen judge.  reward "
                 "== 1.0 (>=0.95 raw coverage) terminates the "
                 "environment, while the frozen judge requires reward in "
                 "[0.90,1.0) held 5 consecutive steps.  Every comparative "
                 "conclusion is conditional on this judge."),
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
            v328_pooled="45/60 = 75%, unchanged",
            v335="TIER-3 METRIC ARTIFACT ONLY (3/4), unchanged",
            highest_possible_this_block=vmap["all_four_and_C5_no_cap"]),
        verdict=verdict)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("OFF %d/80 -> PAM %d/80  delta=%+.4f" %
          (off_k, pam_k, P["delta"]))
    print("B1 %d->%d  B2 %d->%d" %
          (B["B1_OFF"]["n_success"], B["B1_PAM"]["n_success"],
           B["B2_OFF"]["n_success"], B["B2_PAM"]["n_success"]))
    print("gained %d lost %d net %+d  McNemar p=%.6f  CI %s" %
          (len(gained), len(lost), P["net"], p_mc, boot["ci95"]))
    print("C1-C4 %d/4  C5 %s  dev_cap %s  metric_cap %s" %
          (n4, c5, cap, metric_cap))
    print("official_success OFF %d -> PAM %d degraded %s" %
          (sum(off_official.values()), sum(pam_official.values()), degraded))
    print("gain decomposition real=%d boundary=%d dwell=%d" %
          (decomp["n_real_reachability_gain"],
           decomp["n_boundary_conversion"], decomp["n_dwell_rescue"]))
    print("activation real?", act["activation_is_real"],
          "updates", act["blind"]["B1"]["n_updates_total"],
          act["blind"]["B2"]["n_updates_total"])
    print("VERDICT", verdict)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
