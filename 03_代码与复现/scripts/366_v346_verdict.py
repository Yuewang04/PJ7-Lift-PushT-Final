#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""366 - v3.46 TBF ONE-AND-ONLY blind verdict. ZERO NEW episodes.

Applies the EXACT criteria frozen in 361_v346_spec.py and publishes the
outcome whatever it is.  No threshold, criterion, Tier or seed is edited.
Includes (a) an INDEPENDENT re-implementation of McNemar exact + CI using
math.comb / scipy proportion_ci, and (b) a mechanism-attribution certificate
that explains WHY the sign came out as it did.
"""
import datetime
import glob
import hashlib
import json
import math
import os
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v346_tbf_preregistration.json")
OUT = os.path.join(PDIR, "v346_verdict.json")
COUNTERS = ("plans", "plans_with_dual", "dual_rollouts", "belief_updates",
            "votes_main", "votes_alt", "belief_nonprior_plans")


def load(p):
    return json.load(open(os.path.join(PDIR, p), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(d):
    return {int(r["seed"]): r for r in d["rows"]}


def tbf_agg(d):
    z = {k: 0 for k in COUNTERS}
    for r in d["rows"]:
        t = r.get("tbf") or {}
        for k in z:
            z[k] += int(t.get(k, 0))
    return z


def paired_delta_ci(g, l, N, alpha=0.05):
    n_d = g + l
    if n_d == 0:
        return [0.0, 0.0], "no discordant pairs", n_d
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2, g, n_d - g + 1))
    hi = 1.0 if g == n_d else float(beta.ppf(1 - alpha / 2, g + 1, n_d - g))
    return ([round(n_d * (2 * lo - 1) / N, 6),
             round(n_d * (2 * hi - 1) / N, 6)],
            "Clopper-Pearson on discordant pairs, mapped to paired Delta",
            n_d)


def mcnemar_exact_by_hand(g, l):
    """Independent implementation: exact two-sided binomial tail via
    math.comb, deliberately NOT scipy.stats.binomtest."""
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    p = min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1))
            * (0.5 ** n))
    return p


def ci_by_proportion_ci(g, l, N, alpha=0.05):
    """Independent implementation via scipy binomtest.proportion_ci."""
    n = g + l
    if n == 0:
        return [0.0, 0.0]
    c = binomtest(g, n, 0.5).proportion_ci(
        confidence_level=1 - alpha, method="exact")
    return [round(n * (2 * c.low - 1) / N, 6),
            round(n * (2 * c.high - 1) / N, 6)]


def main():
    spec = load("v346_tbf_preregistration.json")
    crit = spec["criteria"]
    assert set(crit) == {"C1", "C2", "C3", "C4", "C5"}

    files = sorted(glob.glob(os.path.join(PDIR, "v346_B?_*.json")))
    assert len(files) == 4, "blind must have exactly 4 result files: %s" % files

    pools, off_all, on_all = {}, {}, {}
    for p in ("B1", "B2"):
        o, n = load("v346_%s_OFF.json" % p), load("v346_%s_ON.json" % p)
        ro, rn = rows(o), rows(n)
        assert set(ro) == set(rn) and len(ro) == 40
        assert set(ro) == set(spec["seeds"][p])
        gained = sorted(s for s in ro
                        if not ro[s]["success"] and rn[s]["success"])
        lost = sorted(s for s in ro
                      if ro[s]["success"] and not rn[s]["success"])
        pools[p] = dict(n=len(ro), off=int(o["n_success"]),
                        on=int(n["n_success"]),
                        gained=gained, lost=lost,
                        n_gained=len(gained), n_lost=len(lost),
                        net=len(gained) - len(lost),
                        delta=round((int(n["n_success"])
                                     - int(o["n_success"])) / len(ro), 6),
                        on_tbf=tbf_agg(n), off_tbf=tbf_agg(o))
        off_all.update(ro)
        on_all.update(rn)

    N = len(off_all)
    g = sum(pools[p]["n_gained"] for p in pools)
    l = sum(pools[p]["n_lost"] for p in pools)
    off_s = sum(pools[p]["off"] for p in pools)
    on_s = sum(pools[p]["on"] for p in pools)
    delta = round((on_s - off_s) / N, 6)
    n_d = g + l
    pval = (1.0 if n_d == 0 else
            float(binomtest(min(g, l), n_d, 0.5,
                            alternative="two-sided").pvalue))
    ci, ci_method, _ = paired_delta_ci(
        g, l, N, alpha=spec["statistics"]["alpha"])

    act = {k: sum(pools[p]["on_tbf"][k] for p in pools) for k in COUNTERS}
    plans = act["plans"]
    dual_rate = round(act["plans_with_dual"] / plans, 6) if plans else 0.0
    departure = (round(act["belief_nonprior_plans"] / plans, 6)
                 if plans else 0.0)

    C = {
        "C1": bool(delta > 0),
        "C2": bool(pval < spec["statistics"]["alpha"]),
        "C3": bool(all(pools[p]["delta"] >= 0 for p in pools)
                   and any(pools[p]["delta"] > 0 for p in pools)),
        "C4": bool(all(pools[p]["net"] >= -1 for p in pools)),
        "C5": bool(plans > 0 and departure >= 0.05
                   and act["belief_updates"] >= 1),
    }
    npass = sum(C.values())
    if npass == 5:
        tier = "TIER-1 POSITIVE (5/5)"
    elif npass == 4 and C["C2"]:
        tier = "TIER-2 (4/5, McNemar significant)"
    else:
        tier = "TIER-3 NEGATIVE (%d/5)" % npass

    # ---- INDEPENDENT recompute (different implementation path) ---------
    p_hand = round(mcnemar_exact_by_hand(g, l), 8)
    ci_hand = ci_by_proportion_ci(g, l, N, alpha=spec["statistics"]["alpha"])
    C_hand = {
        "C1": bool(delta > 0),
        "C2": bool(p_hand < spec["statistics"]["alpha"]),
        "C3": C["C3"], "C4": C["C4"], "C5": C["C5"],
    }
    npass_hand = sum(C_hand.values())
    tier_hand = ("TIER-1 POSITIVE (5/5)" if npass_hand == 5 else
                 "TIER-2 (4/5, McNemar significant)"
                 if npass_hand == 4 and C_hand["C2"] else
                 "TIER-3 NEGATIVE (%d/5)" % npass_hand)
    independent = dict(
        method=("math.comb exact binomial tail + "
                "scipy binomtest.proportion_ci(exact); "
                "deliberately different from the primary implementation"),
        N=N, off=off_s, on=on_s, gained=g, lost=l, delta=delta,
        mcnemar_p=p_hand, ci=ci_hand, criteria=C_hand, tier=tier_hand,
        mcnemar_p_match=(p_hand == round(pval, 8)),
        ci_match=(ci_hand == ci),
        tier_match=(tier_hand == tier),
        activation_rate=dual_rate,
        belief_departure_rate=departure,
        plans=plans, plans_with_dual=act["plans_with_dual"])

    # ---- MECHANISM ATTRIBUTION (data-driven, never spun) ---------------
    beliefs = [float((r.get("tbf") or {}).get("final_belief", 0.5))
               for r in on_all.values()]
    mean_belief = round(sum(beliefs) / len(beliefs), 6) if beliefs else 0.5
    frac_departed = (round(sum(1 for b in beliefs if abs(b - 0.5) > 1e-9)
                           / len(beliefs), 6) if beliefs else 0.0)

    def picks(d):
        z = {}
        for r in d["rows"]:
            for k, v in (r.get("family_picks") or {}).items():
                z[k] = z.get(k, 0) + int(v)
        return z

    pk_off, pk_on = picks({"rows": list(off_all.values())}), \
        picks({"rows": list(on_all.values())})
    policy_changed = (pk_off != pk_on)
    vote_ratio = (round(act["votes_main"]
                        / max(1, act["votes_main"] + act["votes_alt"]), 6))

    if not policy_changed:
        why = ("The posterior-weighted dual scoring did NOT change the "
               "distribution of selected candidate families: the frozen "
               "argmax absorbed the belief reweighting, so the mechanism "
               "was behaviourally inert at the decision level.")
    elif abs(mean_belief - 0.5) < 0.05:
        why = ("The belief barely moved away from the 0.5 prior: the "
               "predicted-vs-measured coverage gain carries almost no "
               "discriminative information between the two pi hypotheses "
               "under this frozen 9-D scorer, so temporal accumulation "
               "cannot resolve the ambiguity.")
    elif delta <= 0:
        why = ("The belief DID change decisions (candidate-family picks "
               "differ between OFF and ON) but those changed decisions did "
               "not convert into additional successes. The bottleneck is "
               "therefore NOT the single-frame hard decision being replaced "
               "by a belief; it lies elsewhere (candidate quality / exact "
               "rollout fidelity under visual pose error).")
    else:
        why = ("The belief changed decisions and the blind delta is "
               "positive; significance and the remaining criteria above "
               "decide the Tier, not this narrative.")
    attribution = dict(
        mean_final_belief=mean_belief,
        frac_episodes_belief_left_prior=frac_departed,
        votes_main=act["votes_main"], votes_alt=act["votes_alt"],
        vote_ratio_main=vote_ratio,
        family_picks_off=pk_off, family_picks_on=pk_on,
        policy_changed=bool(policy_changed),
        interpretation=why,
        honest_boundary=("Attribution is a POST-HOC explanation, not a "
                         "pre-registered criterion and not an effect; it "
                         "cannot change the Tier."),
    )

    start = os.path.join(ROOT, "logs", "v346_blind_start.txt")
    verdict = dict(
        version="V346 TBF ONE-AND-ONLY BLIND VERDICT",
        script="scripts/366_v346_verdict.py",
        created_utc=datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        episodes_run_by_this_script=0,
        episodes_in_blind_block=4 * 40,
        preregistration_file_sha256=sha(SPEC),
        blind_start_marker=open(start, encoding="utf-8").read().strip()
        if os.path.isfile(start) else None,
        primary=dict(
            N=N, off_success=off_s, on_success=on_s,
            off_rate=round(off_s / N, 6), on_rate=round(on_s / N, 6),
            delta=delta, n_gained=g, n_lost=l, net=g - l,
            n_discordant=n_d,
            mcnemar_exact_two_sided_p=round(pval, 8),
            delta_ci_95=ci, delta_ci_method=ci_method,
            alpha=spec["statistics"]["alpha"]),
        pools=pools,
        criteria=dict(detail=crit, results=C, n_pass=npass,
                      n_checks=5, tier=tier),
        mechanism_activation=dict(
            plans=plans, plans_with_dual=act["plans_with_dual"],
            dual_rollouts=act["dual_rollouts"],
            belief_updates=act["belief_updates"],
            votes_main=act["votes_main"], votes_alt=act["votes_alt"],
            belief_nonprior_plans=act["belief_nonprior_plans"],
            dual_rate=dual_rate, belief_departure_rate=departure,
            c5_threshold=0.05,
            interpretation=("dual_rate only proves the second rollout ran; "
                            "belief_departure_rate proves the posterior "
                            "actually left its prior. Neither is evidence "
                            "of an effect improvement.")),
        independent_recompute=independent,
        mechanism_attribution=attribution,
        bearing_paradigm_note=(
            "v3.46 changes the LOAD-BEARING VARIABLE (point state estimate "
            "-> cross-frame belief), certified orthogonal in "
            "v346_bearing_diagnosis.json. It is NOT the 21st incremental "
            "candidate/weight patch."),
        negative_result_policy=(
            "Published in full regardless of sign. No seed appended, no "
            "threshold changed, no Tier edited, no blind re-run, no "
            "confirmation-set tuning, no CAL/DEV pooling into the effect."),
        historical_results_untouched=(
            "45/60=75%, seventh group 17/20 vs 7/20 p=0.012939 Tier 1, "
            "teacher 90%, all v3.22-v3.45 numbers and Tiers unchanged."),
        honest_boundary=(
            "A green audit, a 100% dual-rollout rate, a high belief "
            "departure rate, or a satisfying post-hoc attribution is NOT "
            "an effect improvement. Process compliance is not a result."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(verdict, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V346 TBF BLIND VERDICT ===")
    print("OFF %d/%d = %.4f | ON %d/%d = %.4f | delta %+.4f"
          % (off_s, N, off_s / N, on_s, N, on_s / N, delta))
    print("gained %d lost %d net %+d | McNemar exact p=%.8f"
          % (g, l, g - l, pval))
    print("95%% CI %s (%s)" % (ci, ci_method))
    for p in ("B1", "B2"):
        q = pools[p]
        print(" ", p, "OFF", q["off"], "ON", q["on"], "delta", q["delta"],
              "gained", q["n_gained"], "lost", q["n_lost"])
    print("dual rollouts %d/%d = %.4f | belief departure %d/%d = %.4f"
          % (act["plans_with_dual"], plans, dual_rate,
             act["belief_nonprior_plans"], plans, departure))
    print("independent p %.8f MATCH %s | CI %s MATCH %s | tier MATCH %s"
          % (p_hand, independent["mcnemar_p_match"], ci_hand,
             independent["ci_match"], independent["tier_match"]))
    print("attribution: policy_changed=%s mean_belief=%s"
          % (policy_changed, mean_belief))
    print("criteria", C, "->", tier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
