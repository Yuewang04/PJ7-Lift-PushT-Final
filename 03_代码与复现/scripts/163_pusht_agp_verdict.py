"""163 - v3.30 AGP ZERO-episode verdict.  Reads frozen JSON only.

Never touches the environment, never re-scores, never modifies any historical
result.  Wilson / McNemar / stratified-bootstrap are the SAME implementations
used in v3.28 (149) and v3.29 (156), so effect sizes are comparable.

The verdict rule is applied VERBATIM from the frozen pre-registration,
including the TIER-3 hard cap that was frozen before any DEV episode for the
case where no DEV arm avoids degradation in both pools.
"""
import hashlib
import json
import math
import os

import numpy as np

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v330_agp_verdict.json")

FILES = {
    "B1_OFF": "v330_B1_OFF.json",
    "B1_AGP": "v330_B1_AGP.json",
    "B2_OFF": "v330_B2_OFF.json",
    "B2_AGP": "v330_B2_AGP.json",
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
    g = d.get("agp_gate_stats") or {}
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
        gate_rate=float(g.get("gate_rate", 0.0)),
        gate_frames=int(g.get("gate_frames", 0)),
        gate_hits=int(g.get("gate_hits", 0)),
        label=str(d.get("label", "")),
    )


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def pairs(off, agp):
    bo, bt = bits(off), bits(agp)
    assert set(bo) == set(bt), "seed sets differ"
    gained = sorted(s for s in bo if bt[s] and not bo[s])
    lost = sorted(s for s in bo if bo[s] and not bt[s])
    d = np.asarray([int(bt[s]) - int(bo[s]) for s in sorted(bo)],
                   dtype=float)
    return gained, lost, d


def main():
    spec = jload("v330_agp_preregistration.json")
    sel = jload("v330_dev_selection.json")
    assert spec["frozen_before_any_evaluation_episode"] is True
    assert sel["implementation_drift_certificate"]["valid"] is True, \
        "mode=off bit identity failed"
    assert sel["blind_seeds_used_for_selection"] is False
    assert sel["episodes_run_by_this_script"] == 0

    tau = float(sel["chosen"]["tau"])
    arm_name = sel["chosen"]["arm"]
    clause_rules = {c["id"]: c["rule"] for c in spec["hard_clauses"]}

    D = {k: jload(v) for k, v in FILES.items()}
    for k, d in D.items():
        assert len(d["rows"]) == 40, "%s has %d rows" % (k, len(d["rows"]))
    b1 = set(spec["stage2_blind"]["pools"]["B1"])
    b2 = set(spec["stage2_blind"]["pools"]["B2"])
    for k, d in D.items():
        s = set(int(r["seed"]) for r in d["rows"])
        assert s == (b1 if k.startswith("B1") else b2), "%s seed set" % k
    for k in ("B1_AGP", "B2_AGP"):
        d = D[k]
        assert d["version"] == "v3.30-AGP"
        assert d["agp_mode"] == "gated"
        assert abs(float(d["agp_tau"]) - tau) < 1e-9, \
            "%s tau != Stage-1 selected tau" % k
        assert int(d["agp_win"]) == 5 and int(d["agp_k"]) == 5
    # no blind seed may appear in any DEV arm
    dev_seeds = set(spec["stage1_dev"]["pools"]["D1"]) | set(
        spec["stage1_dev"]["pools"]["D2"])
    assert not (dev_seeds & (b1 | b2)), "DEV / blind seed sets overlap"

    g1, l1, d1 = pairs(D["B1_OFF"], D["B1_AGP"])
    g2, l2, d2 = pairs(D["B2_OFF"], D["B2_AGP"])
    gained, lost = g1 + g2, l1 + l2
    off_k = int(D["B1_OFF"]["n_success"] + D["B2_OFF"]["n_success"])
    agp_k = int(D["B1_AGP"]["n_success"] + D["B2_AGP"]["n_success"])
    p_mc = mcnemar_exact(len(gained), len(lost))
    boot = stratified_bootstrap(d1, d2, 10000, 20261107)

    pooled = dict(
        population="BLIND-1 + BLIND-2, 80 paired seeds, OFF vs AGP",
        n=80,
        off_n_success=off_k, agp_n_success=agp_k,
        off_rate=off_k / 80.0, agp_rate=agp_k / 80.0,
        off_wilson95=[round(x, 6) for x in wilson(off_k, 80)],
        agp_wilson95=[round(x, 6) for x in wilson(agp_k, 80)],
        delta=(agp_k - off_k) / 80.0,
        gained_seeds=gained, lost_seeds=lost,
        n_gained=len(gained), n_lost=len(lost),
        net=len(gained) - len(lost),
        mcnemar_exact_p=round(p_mc, 8),
        stratified_paired_bootstrap=boot,
        per_block=dict(
            B1=dict(gained=len(g1), lost=len(l1),
                    net=len(g1) - len(l1),
                    mcnemar_p=round(mcnemar_exact(len(g1), len(l1)), 8),
                    off=int(D["B1_OFF"]["n_success"]),
                    agp=int(D["B1_AGP"]["n_success"])),
            B2=dict(gained=len(g2), lost=len(l2),
                    net=len(g2) - len(l2),
                    mcnemar_p=round(mcnemar_exact(len(g2), len(l2)), 8),
                    off=int(D["B2_OFF"]["n_success"]),
                    agp=int(D["B2_AGP"]["n_success"])),
        ),
    )

    c1 = bool(agp_k >= off_k + 4)
    c2 = bool(D["B1_AGP"]["n_success"] >= D["B1_OFF"]["n_success"] and
              D["B2_AGP"]["n_success"] >= D["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = bool(boot["ci95"][0] > 0)
    clauses = {
        "C1": {"pass": c1, "value": int(agp_k - off_k),
               "rule": clause_rules["C1"]},
        "C2": {"pass": c2,
               "value": [int(D["B1_AGP"]["n_success"] -
                             D["B1_OFF"]["n_success"]),
                         int(D["B2_AGP"]["n_success"] -
                             D["B2_OFF"]["n_success"])],
               "rule": clause_rules["C2"]},
        "C3": {"pass": c3,
               "value": {"net": len(gained) - len(lost),
                         "mcnemar_p": round(p_mc, 8)},
               "rule": clause_rules["C3"]},
        "C4": {"pass": c4, "value": boot["ci95"],
               "rule": clause_rules["C4"]},
    }
    n_pass = int(sum(bool(v["pass"]) for v in clauses.values()))
    cap = bool(sel["no_nondegrading_arm"])
    if n_pass == 4 and not cap:
        verdict = "TIER-1 SUPPORT (4/4)"
    elif n_pass == 4 and cap:
        verdict = "TIER-3 CAPPED (4/4, no DEV-nondegrading arm)"
    elif n_pass >= 1:
        verdict = "TIER-3 BOUNDARY (%d/4)" % n_pass
    else:
        verdict = "TIER-3 NEGATIVE (0/4)"

    blocks = {k: arm_summary(D[k]) for k in FILES}
    mech = dict(
        B1=dict(off_never_entered=blocks["B1_OFF"]["n_never_entered_band"],
                agp_never_entered=blocks["B1_AGP"]["n_never_entered_band"],
                delta_never_entered=(blocks["B1_AGP"]["n_never_entered_band"] -
                                     blocks["B1_OFF"]["n_never_entered_band"]),
                off_mean_max_reward=blocks["B1_OFF"]["mean_max_reward"],
                agp_mean_max_reward=blocks["B1_AGP"]["mean_max_reward"]),
        B2=dict(off_never_entered=blocks["B2_OFF"]["n_never_entered_band"],
                agp_never_entered=blocks["B2_AGP"]["n_never_entered_band"],
                delta_never_entered=(blocks["B2_AGP"]["n_never_entered_band"] -
                                     blocks["B2_OFF"]["n_never_entered_band"]),
                off_mean_max_reward=blocks["B2_OFF"]["mean_max_reward"],
                agp_mean_max_reward=blocks["B2_AGP"]["mean_max_reward"]),
        note="DESCRIPTIVE ONLY. Gate rate, never-entered-090 and mean max "
             "reward may explain a result but may never rescue a failed "
             "clause or re-select tau.",
    )
    cross_round = dict(
        status="DESCRIPTIVE, DIFFERENT SEED BLOCKS - not a paired comparison",
        v329_TSA_unconditional_K5=dict(A="+7 (27/40 -> 34/40)",
                                       B="-1 (27/40 -> 26/40)",
                                       pooled="54/80 -> 60/80",
                                       mcnemar_p=0.32693958,
                                       verdict="TIER-3 BOUNDARY (1/4)"),
        v330_AGP=dict(B1="%d/40 -> %d/40" %
                          (D["B1_OFF"]["n_success"],
                           D["B1_AGP"]["n_success"]),
                      B2="%d/40 -> %d/40" %
                          (D["B2_OFF"]["n_success"],
                           D["B2_AGP"]["n_success"]),
                      pooled="%d/80 -> %d/80" % (off_k, agp_k),
                      mcnemar_p=round(p_mc, 8), verdict=verdict),
    )

    out = dict(
        kind="v3.30 AGP zero-episode verdict",
        spec="06_pusht/v330_agp_preregistration.json",
        spec_sha256=sha256(os.path.join(PDIR,
                                        "v330_agp_preregistration.json")),
        selection="06_pusht/v330_dev_selection.json",
        selection_sha256=sha256(os.path.join(PDIR,
                                             "v330_dev_selection.json")),
        runner_sha256=dict(
            OFF=spec["frozen_hashes"]["frozen_runner_110_sha256"],
            AGP=spec["frozen_hashes"]["derived_runner_160_sha256"]),
        selected_arm=arm_name, selected_tau=tau,
        implementation_drift_certificate=sel[
            "implementation_drift_certificate"],
        files=FILES,
        blocks=blocks,
        confirmatory_pooled=pooled,
        criteria=clauses,
        n_pass=n_pass,
        hard_cap_active=cap,
        verdict=verdict,
        mechanism_evidence=mech,
        cross_round_context=cross_round,
        external_replication=dict(
            status="DESCRIPTIVE ONLY - the OFF arm of a pre-registered "
                   "mechanism test; NEVER a method comparison, NEVER a "
                   "tuning result, NEVER a Tier label",
            n=80,
            n_success=off_k,
            rate=off_k / 80.0,
            wilson95=[round(x, 6) for x in wilson(off_k, 80)],
            seeds="29000..29039 + 30000..30039 (never used before v3.30)",
            reference="v3.28 pooled independent estimate 45/60 = 75.0%, "
                      "Wilson [0.6277, 0.8422]",
            note="This is an INDEPENDENT absolute-performance replication "
                 "of the byte-frozen deployable policy on 80 fresh seeds. "
                 "It neither improves nor weakens the primary elective "
                 "effect, and it is published because the OFF arm was "
                 "pre-registered regardless of the AGP verdict.",
        ),
        what_this_changes=(
            "MECHANISM EVIDENCE ONLY. The primary elective-effect number "
            "(17/20 vs 7/20, 4/4 Tier 1; v3.28 pooled 45/60) is NOT "
            "recomputed, replaced, re-weighted or inflated."
            if verdict.startswith("TIER-1") else
            "Nothing. A non-support verdict adds a falsified mechanism to "
            "the DEV/boundary record; all primary numbers are unchanged."),
        historical_results_untouched=spec["historical_results_untouched"],
        mandatory_publication=spec["mandatory_publication"],
        protocol_deviation_disclosure=spec[
            "protocol_deviation_disclosure"],
        episodes_run_by_this_script=0,
    )
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("B1 OFF %d AGP %d | B2 OFF %d AGP %d | pooled %d -> %d"
          % (D["B1_OFF"]["n_success"], D["B1_AGP"]["n_success"],
             D["B2_OFF"]["n_success"], D["B2_AGP"]["n_success"],
             off_k, agp_k))
    print("gained", len(gained), "lost", len(lost),
          "McNemar p", round(p_mc, 8), "CI", boot["ci95"])
    print("clauses", {k: v["pass"] for k, v in clauses.items()},
          "cap", cap, "->", verdict)
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
