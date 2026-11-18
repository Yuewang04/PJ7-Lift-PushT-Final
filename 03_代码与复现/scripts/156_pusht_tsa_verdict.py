"""v3.29 TSA -- ZERO-episode verdict.  Reads frozen JSON only; never touches
the environment, never re-scores, never modifies any historical result.

Statistics are byte-for-byte the same implementations used in v3.28 (149),
so Wilson / McNemar / stratified-bootstrap are comparable across rounds.
"""

import hashlib
import json
import math
import os

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v329_tsa_verdict.json")

FILES = {
    "A_OFF": "v329_A_OFF.json",
    "A_TSA_K1": "v329_A_TSA_K1.json",
    "A_TSA_K5": "v329_A_TSA_K5.json",
    "B_OFF": "v329_B_OFF.json",
    "B_TSA_K5": "v329_B_TSA_K5.json",
    "C_OFF": "v329_C_OFF.json",
    "C_TSA_K3": "v329_C_TSA_K3.json",
    "C_TSA_K9": "v329_C_TSA_K9.json",
}


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, ctr - half), min(1.0, ctr + half))


def mcnemar_exact(n01, n10):
    from scipy.stats import binom
    n = n01 + n10
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(n01, n10), n, 0.5)))


def stratified_bootstrap(dA, dB, B, seed):
    rng = np.random.default_rng(seed)
    means = np.empty(B, dtype=float)
    for i in range(B):
        iA = rng.integers(0, len(dA), len(dA))
        iB = rng.integers(0, len(dB), len(dB))
        means[i] = np.concatenate((dA[iA], dB[iB])).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return dict(B=B, seed=seed,
                pooled_delta=float(np.concatenate((dA, dB)).mean()),
                ci95=[float(lo), float(hi)],
                p_delta_gt_0=float((means > 0).mean()))


def arm_summary(d):
    rows = d["rows"]
    return dict(
        n=int(d["n"]), n_success=int(d["n_success"]),
        success_rate=float(d["success_rate"]),
        wilson95=[round(x, 6) for x in wilson(d["n_success"], d["n"])],
        n_reached_090=int(sum(bool(r["reached_090"]) for r in rows)),
        n_never_entered_band=int(sum(1 for r in rows
                                     if not r["reached_090"])),
        n_max_hold_zero=int(sum(1 for r in rows
                                if int(r["max_hold"]) == 0)),
        mean_max_reward=float(d["mean_max_reward"]),
        tsa_k=int(d.get("tsa_k", 1)),
        label=str(d.get("label", "")),
    )


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def maxcov(d):
    return {int(r["seed"]): float(r["max_coverage"]) for r in d["rows"]}


def pairs(off, tsa):
    bo, bt = bits(off), bits(tsa)
    assert set(bo) == set(bt), "seed sets differ"
    gained = sorted(s for s in bo if bt[s] and not bo[s])
    lost = sorted(s for s in bo if bo[s] and not bt[s])
    d = np.asarray([int(bt[s]) - int(bo[s]) for s in sorted(bo)],
                   dtype=float)
    return gained, lost, d


def main():
    spec = jload("v329_tsa_preregistration.json")
    assert spec["frozen_before_any_episode"] is True
    assert spec["intervention"]["K_confirmatory"] == 5

    D = {k: jload(v) for k, v in FILES.items()}
    for k, d in D.items():
        assert len(d["rows"]) == 40, "%s has %d rows" % (k, len(d["rows"]))

    # ---- implementation-drift certificate (frozen 110 vs derived K=1) ----
    bo, b1 = bits(D["A_OFF"]), bits(D["A_TSA_K1"])
    assert set(bo) == set(b1)
    mismatch = sum(bo[s] != b1[s] for s in bo)
    mo, m1 = maxcov(D["A_OFF"]), maxcov(D["A_TSA_K1"])
    cov_maxdiff = max(abs(mo[s] - m1[s]) for s in bo)
    drift = dict(
        rule=spec["implementation_drift_certificate"]["rule"],
        n_pairs=len(bo),
        success_bit_mismatch=int(mismatch),
        max_coverage_max_abs_diff=round(float(cov_maxdiff), 8),
        identical=bool(mismatch == 0 and cov_maxdiff < 1e-9),
        valid=bool(mismatch == 0 and cov_maxdiff < 1e-9),
        interpretation=("derived runner is bit-identical at K=1; any "
                        "difference at K=5 is attributable to the "
                        "perception intervention alone"
                        if mismatch == 0 and cov_maxdiff < 1e-9 else
                        "IMPLEMENTATION FAILURE -- comparison INVALID"),
    )

    blocks = {}
    for tag, keys in (("A", ["A_OFF", "A_TSA_K1", "A_TSA_K5"]),
                      ("B", ["B_OFF", "B_TSA_K5"]),
                      ("C", ["C_OFF", "C_TSA_K3", "C_TSA_K9"])):
        blocks[tag] = {k: arm_summary(D[k]) for k in keys}

    # ---- confirmatory pooled A+B, OFF vs TSA_K5 ---------------------------
    gA, lA, dA = pairs(D["A_OFF"], D["A_TSA_K5"])
    gB, lB, dB = pairs(D["B_OFF"], D["B_TSA_K5"])
    gained, lost = gA + gB, lA + lB
    off_k = D["A_OFF"]["n_success"] + D["B_OFF"]["n_success"]
    tsa_k = D["A_TSA_K5"]["n_success"] + D["B_TSA_K5"]["n_success"]
    p_mc = mcnemar_exact(len(gained), len(lost))
    boot = stratified_bootstrap(dA, dB, 10000, 20261107)

    pooled = dict(
        population="BLOCK-A + BLOCK-B, 80 paired seeds, OFF vs TSA_K5",
        n=80,
        off_n_success=int(off_k), tsa_n_success=int(tsa_k),
        off_rate=off_k / 80.0, tsa_rate=tsa_k / 80.0,
        off_wilson95=[round(x, 6) for x in wilson(off_k, 80)],
        tsa_wilson95=[round(x, 6) for x in wilson(tsa_k, 80)],
        delta=(tsa_k - off_k) / 80.0,
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=round(p_mc, 8),
        stratified_paired_bootstrap=boot,
        per_block=dict(
            A=dict(gained=len(gA), lost=len(lA), net=len(gA) - len(lA),
                   mcnemar_p=round(mcnemar_exact(len(gA), len(lA)), 8)),
            B=dict(gained=len(gB), lost=len(lB), net=len(gB) - len(lB),
                   mcnemar_p=round(mcnemar_exact(len(gB), len(lB)), 8)),
        ),
    )

    # ---- pre-registered C1-C4 ---------------------------------------------
    c1 = tsa_k >= off_k + 4
    c2 = (D["A_TSA_K5"]["n_success"] >= D["A_OFF"]["n_success"] and
          D["B_TSA_K5"]["n_success"] >= D["B_OFF"]["n_success"])
    c3 = (len(gained) - len(lost)) >= 4 and p_mc < 0.05
    c4 = boot["ci95"][0] > 0
    clauses = {
        "C1": {"pass": bool(c1),
               "value": int(tsa_k - off_k),
               "rule": spec["acceptance_rule"]["C1"]["rule"]},
        "C2": {"pass": bool(c2),
               "value": [D["A_TSA_K5"]["n_success"] - D["A_OFF"]["n_success"],
                         D["B_TSA_K5"]["n_success"] - D["B_OFF"]["n_success"]],
               "rule": spec["acceptance_rule"]["C2"]["rule"]},
        "C3": {"pass": bool(c3),
               "value": dict(net=len(gained) - len(lost),
                             mcnemar_p=round(p_mc, 8)),
               "rule": spec["acceptance_rule"]["C3"]["rule"]},
        "C4": {"pass": bool(c4),
               "value": boot["ci95"],
               "rule": spec["acceptance_rule"]["C4"]["rule"]},
    }
    n_pass = sum(bool(v["pass"]) for v in clauses.values())
    if not drift["valid"]:
        verdict = "INVALID (implementation drift)"
    elif n_pass == 4:
        verdict = "TIER-1 SUPPORT (4/4)"
    elif n_pass == 3:
        verdict = "PARTIAL (3/4)"
    else:
        verdict = "TIER-3 BOUNDARY (%d/4)" % n_pass

    # ---- mechanistic evidence: did more episodes ENTER the band? ----------
    mech = {}
    for tag, ok, tk in (("A", "A_OFF", "A_TSA_K5"),
                        ("B", "B_OFF", "B_TSA_K5")):
        mech[tag] = dict(
            off_reached_090=blocks[tag][ok]["n_reached_090"],
            tsa_reached_090=blocks[tag][tk]["n_reached_090"],
            delta_reached_090=(blocks[tag][tk]["n_reached_090"] -
                               blocks[tag][ok]["n_reached_090"]),
            off_never_entered=blocks[tag][ok]["n_never_entered_band"],
            tsa_never_entered=blocks[tag][tk]["n_never_entered_band"],
            off_mean_max_reward=blocks[tag][ok]["mean_max_reward"],
            tsa_mean_max_reward=blocks[tag][tk]["mean_max_reward"],
        )
    mech["note"] = ("The pre-registered hypothesis is specifically about "
                    "ENTERING the 0.90 band, not about holding inside it. "
                    "reached_090 / never_entered are the direct read-out; "
                    "they are DESCRIPTIVE and do not enter C1-C4.")

    # ---- declared exploratory dose-response (BLOCK-C ONLY) ----------------
    ks = [("OFF (K=1)", blocks["C"]["C_OFF"]["n_success"]),
          ("K=3", blocks["C"]["C_TSA_K3"]["n_success"]),
          ("K=9", blocks["C"]["C_TSA_K9"]["n_success"])]
    dose = dict(
        block="C", status="EXPLORATORY / DESCRIPTIVE ONLY",
        arms=ks,
        monotone_non_decreasing=bool(ks[0][1] <= ks[1][1] <= ks[2][1]),
        note=spec["dose_response"]["note"],
    )

    out = dict(
        kind="v3.29 TSA zero-episode verdict",
        spec="06_pusht/v329_tsa_preregistration.json",
        spec_sha256=sha256(os.path.join(PDIR,
                                        "v329_tsa_preregistration.json")),
        runner_sha256={
            "OFF": spec["frozen_runners"]["OFF_sha256"],
            "TSA": spec["frozen_runners"]["TSA_sha256"]},
        files=FILES,
        implementation_drift_certificate=drift,
        blocks=blocks,
        confirmatory_pooled=pooled,
        criteria=clauses,
        n_pass=int(n_pass),
        verdict=verdict,
        mechanism_evidence=mech,
        dose_response=dose,
        historical_results_untouched=spec["historical_results_untouched"],
        mandatory_publication=spec["mandatory_publication"],
        protocol_deviation_disclosure=spec["protocol_deviation_disclosure"],
        episodes_run_by_this_script=0,
    )
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("=== v3.29 TSA ZERO-EPISODE VERDICT ===")
    print("drift K=1  : mismatch=%d  cov_maxdiff=%.8f  valid=%s"
          % (mismatch, cov_maxdiff, drift["valid"]))
    for tag in ("A", "B", "C"):
        print("block %-2s  : %s"
              % (tag, "  ".join("%s %d/40" % (k, v["n_success"])
                                for k, v in blocks[tag].items())))
    print("pooled A+B : OFF %d/80  TSA_K5 %d/80  delta=%+.4f"
          % (off_k, tsa_k, pooled["delta"]))
    print("paired     : gained=%d lost=%d net=%+d  McNemar p=%.8f"
          % (len(gained), len(lost), len(gained) - len(lost), p_mc))
    print("bootstrap  : delta=%+.4f  CI95=[%+.4f, %+.4f]"
          % (boot["pooled_delta"], boot["ci95"][0], boot["ci95"][1]))
    print("clauses    : " + "  ".join("%s=%s" % (k, v["pass"])
                                     for k, v in clauses.items()))
    print("reached090 : A %+d  B %+d"
          % (mech["A"]["delta_reached_090"], mech["B"]["delta_reached_090"]))
    print("dose C     : " + "  ".join("%s %d" % x for x in ks))
    print("VERDICT    : %s" % verdict)
    print("->", OUT)


if __name__ == "__main__":
    main()
