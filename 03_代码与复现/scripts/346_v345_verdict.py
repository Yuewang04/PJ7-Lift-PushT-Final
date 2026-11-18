#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""346 - v3.45 ORB ONE-AND-ONLY blind verdict. ZERO NEW episodes.

Applies the EXACT criteria frozen in 341_v345_spec.py and publishes the
outcome whatever it is. No threshold, criterion, Tier or seed is edited.
"""
import datetime, glob, hashlib, json, os
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v345_orb_preregistration.json")
OUT = os.path.join(PDIR, "v345_verdict.json")


def load(p):
    return json.load(open(os.path.join(PDIR, p), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(d):
    return {int(r["seed"]): r for r in d["rows"]}


def orb_agg(d):
    """rev1 runner reports PER-EPISODE counters; sum each row exactly once."""
    z = dict(plans=0, plans_with_orb=0, orb_cands=0, total_cands=0,
             orb_picked=0, bank_writes=0)
    for r in d["rows"]:
        o = r.get("orb") or {}
        for k in z:
            z[k] += int(o.get(k, 0))
    return z


def paired_delta_ci(g, l, N, alpha=0.05):
    """Exact Clopper-Pearson on discordant pairs mapped to paired Delta.

    Same convention as v3.43/v3.44; NOT the older Wilson/Newcombe blocks.
    """
    n_d = g + l
    if n_d == 0:
        return [0.0, 0.0], "no discordant pairs", n_d
    lo = 0.0 if g == 0 else float(beta.ppf(alpha / 2, g, n_d - g + 1))
    hi = 1.0 if g == n_d else float(beta.ppf(1 - alpha / 2, g + 1, n_d - g))
    return ([round(n_d * (2 * lo - 1) / N, 6),
             round(n_d * (2 * hi - 1) / N, 6)],
            "Clopper-Pearson on discordant pairs, mapped to paired Delta",
            n_d)


def main():
    spec = load("v345_orb_preregistration.json")
    crit = spec["criteria"]
    assert set(crit) == {"C1", "C2", "C3", "C4", "C5"}

    files = sorted(glob.glob(os.path.join(PDIR, "v345_B?_*.json")))
    assert len(files) == 4, "blind must have exactly 4 result files: %s" % files

    pools, off_all, on_all = {}, {}, {}
    for p in ("B1", "B2"):
        o, n = load("v345_%s_OFF.json" % p), load("v345_%s_ON.json" % p)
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
                        on_orb=orb_agg(n), off_orb=orb_agg(o))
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

    act = {k: sum(pools[p]["on_orb"][k] for p in pools)
           for k in ("plans", "plans_with_orb", "orb_cands",
                     "total_cands", "orb_picked", "bank_writes")}
    plans = act["plans"]
    activation = round(act["plans_with_orb"] / plans, 6) if plans else 0.0
    pick_rate = round(act["orb_picked"] / plans, 6) if plans else 0.0

    C = {
        "C1": bool(delta > 0),
        "C2": bool(pval < spec["statistics"]["alpha"]),
        "C3": bool(all(pools[p]["delta"] >= 0 for p in pools)
                   and any(pools[p]["delta"] > 0 for p in pools)),
        "C4": bool(all(pools[p]["net"] >= -1 for p in pools)),
        "C5": bool(plans > 0 and activation >= 0.05),
    }
    npass = sum(C.values())
    if npass == 5:
        tier = "TIER-1 POSITIVE (5/5)"
    elif npass == 4 and C["C2"]:
        tier = "TIER-2 (4/5, McNemar significant)"
    else:
        tier = "TIER-3 NEGATIVE (%d/5)" % npass

    start = os.path.join(ROOT, "logs", "v345_blind_start.txt")
    verdict = dict(
        version="V345 ORB ONE-AND-ONLY BLIND VERDICT",
        script="scripts/346_v345_verdict.py",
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
            plans=plans, plans_with_orb=act["plans_with_orb"],
            orb_cands=act["orb_cands"], total_cands=act["total_cands"],
            orb_picked=act["orb_picked"], bank_writes=act["bank_writes"],
            activation_rate=activation, pick_rate=pick_rate,
            threshold=0.05,
            interpretation=("Injection rate (C5) only proves the ORB "
                            "candidates existed. pick_rate measures how "
                            "often the frozen scorer actually SELECTED "
                            "one. A high injection rate is NOT evidence "
                            "of an effect.")),
        probe_stat_incident=(
            "PROBE-only activation-statistic scope defect (ORB_STAT was "
            "cumulative) was disclosed and fixed in rev1 BEFORE any "
            "effect episode; see v345_probe_stat_incident.json. PROBE "
            "outputs are never used in this effect estimate."),
        negative_result_policy=(
            "Published in full regardless of sign. No seed appended, no "
            "threshold changed, no Tier edited, no blind re-run, no "
            "confirmation-set tuning, no CAL/DEV pooling into the effect."),
        historical_results_untouched=(
            "45/60=75%, seventh group 17/20 vs 7/20 p=0.012939 Tier 1, "
            "teacher 90%, all v3.22-v3.44 numbers and Tiers unchanged."),
        honest_boundary=(
            "A green audit, a 100% injection rate, or a high pick rate is "
            "NOT an effect improvement. Process compliance is not a result."),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(verdict, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V345 ORB BLIND VERDICT ===")
    print("OFF %d/%d = %.4f | ON %d/%d = %.4f | delta %+.4f"
          % (off_s, N, off_s / N, on_s, N, on_s / N, delta))
    print("gained %d lost %d net %+d | McNemar exact p=%.8f"
          % (g, l, g - l, pval))
    print("95%% CI %s (%s)" % (ci, ci_method))
    for p in ("B1", "B2"):
        q = pools[p]
        print(" ", p, "OFF", q["off"], "ON", q["on"],
              "delta", q["delta"], "gained", q["n_gained"],
              "lost", q["n_lost"])
    print("activation (plans with ORB candidates injected) %d/%d = %.4f"
          % (act["plans_with_orb"], plans, activation))
    print("ORB candidates %d/%d | actually SELECTED %d (pick_rate %.4f)"
          % (act["orb_cands"], act["total_cands"],
             act["orb_picked"], pick_rate))
    print("criteria", C, "->", tier)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
