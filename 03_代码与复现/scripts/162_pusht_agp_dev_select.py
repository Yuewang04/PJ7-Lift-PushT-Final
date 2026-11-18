"""162 - v3.30 AGP Stage-1 DEV selection.  ZERO episodes, read-only.

Implements the selection rule FROZEN in v330_agp_preregistration.json,
verbatim and without any discretion:

    net(tau)   = (succ(D1,tau) - succ(D1,OFF)) + (succ(D2,tau) - succ(D2,OFF))
    eligible   = no degradation in D1 AND no degradation in D2
    choose     = max net among eligible; ties by the fixed grid order
    if none eligible -> max net anyway, no_nondegrading_arm=True,
                        blind verdict HARD-CAPPED at TIER-3

Also emits the mode=off bit-identity certificate.  Writes
v330_dev_selection.json and v330_selected_tau.txt (consumed by the blind
runner).  Never inspects B1/B2, never opens the environment.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")

FILES = {
    "D1_OFF_110": "v330_D1_OFF_110.json",
    "D1_AGP_OFF": "v330_D1_AGP_OFF.json",
    "D1_TAU_LO": "v330_D1_TAU_LO.json",
    "D1_TAU_MID": "v330_D1_TAU_MID.json",
    "D1_TAU_HI": "v330_D1_TAU_HI.json",
    "D2_OFF_110": "v330_D2_OFF_110.json",
    "D2_TAU_LO": "v330_D2_TAU_LO.json",
    "D2_TAU_MID": "v330_D2_TAU_MID.json",
    "D2_TAU_HI": "v330_D2_TAU_HI.json",
}


def jload(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def maxcov(d):
    return {int(r["seed"]): float(r["max_coverage"]) for r in d["rows"]}


def gstat(d):
    s = d.get("agp_gate_stats") or {}
    return dict(gate_frames=int(s.get("gate_frames", 0)),
                gate_hits=int(s.get("gate_hits", 0)),
                gate_rate=float(s.get("gate_rate", 0.0)),
                trailing_W_mean_p90=s.get("win_mean_p90"))


def main():
    spec = jload("v330_agp_preregistration.json")
    assert spec["frozen_before_any_evaluation_episode"] is True
    grid = spec["stage1_dev"]["tau_grid"]
    order = list(grid.keys())
    assert order == ["TAU_LO", "TAU_MID", "TAU_HI"], "grid order changed"
    d1_seeds = set(spec["stage1_dev"]["pools"]["D1"])
    d2_seeds = set(spec["stage1_dev"]["pools"]["D2"])

    D = {k: jload(v) for k, v in FILES.items()}
    for k, d in D.items():
        assert len(d["rows"]) == 40, "%s has %d rows" % (k, len(d["rows"]))
        seeds = set(int(r["seed"]) for r in d["rows"])
        assert seeds == (d1_seeds if k.startswith("D1") else d2_seeds), \
            "%s seed set mismatch" % k
        assert d["version"] == ("v3.21" if "OFF_110" in k
                                else "v3.30-AGP"), \
            "%s wrong runner" % k
        if k.startswith("D1") and "_OFF_110" not in k:
            assert d["agp_mode"] == ("off" if k == "D1_AGP_OFF"
                                     else "gated"), "%s mode" % k
        if k.startswith("D2") and "_OFF_110" not in k:
            assert d["agp_mode"] == "gated", "%s mode" % k
        if "_TAU_" in k:
            arm = k.split("_", 1)[1]
            assert abs(float(d["agp_tau"]) - float(grid[arm])) < 1e-9, \
                "%s tau mismatch" % k
            assert int(d["agp_win"]) == 5 and int(d["agp_k"]) == 5

    # ---- implementation-drift certificate (frozen 110 vs mode=off) -------
    bo, ba = bits(D["D1_OFF_110"]), bits(D["D1_AGP_OFF"])
    assert set(bo) == set(ba)
    mismatch = int(sum(bo[s] != ba[s] for s in bo))
    mo, ma = maxcov(D["D1_OFF_110"]), maxcov(D["D1_AGP_OFF"])
    covdiff = float(max(abs(mo[s] - ma[s]) for s in bo))
    drift = dict(
        rule="D1 AGP mode=off success bits must equal frozen 110 with "
             "mismatch = 0 and max_coverage max abs diff < 1e-9",
        n_pairs=len(bo),
        success_bit_mismatch=mismatch,
        max_coverage_max_abs_diff=round(covdiff, 8),
        identical=bool(mismatch == 0 and covdiff < 1e-9),
        valid=bool(mismatch == 0 and covdiff < 1e-9),
        interpretation=("derived runner is bit-identical in mode=off; any "
                        "blind difference is attributable to the gated "
                        "perception intervention alone"
                        if mismatch == 0 and covdiff < 1e-9 else
                        "IMPLEMENTATION FAILURE -- comparison INVALID"),
    )

    o1 = int(D["D1_OFF_110"]["n_success"])
    o2 = int(D["D2_OFF_110"]["n_success"])
    table = []
    for arm in order:
        a1 = D["D1_" + arm]
        a2 = D["D2_" + arm]
        s1, s2 = int(a1["n_success"]), int(a2["n_success"])
        net = (s1 - o1) + (s2 - o2)
        eligible = bool(s1 >= o1 and s2 >= o2)
        table.append(dict(
            arm=arm, tau=float(grid[arm]),
            d1_success=s1, d2_success=s2, dev_pooled=s1 + s2,
            d1_delta=s1 - o1, d2_delta=s2 - o2,
            net=int(net), eligible=eligible,
            d1_gate=gstat(a1), d2_gate=gstat(a2),
        ))

    eligible_list = [x for x in table if x["eligible"]]
    no_nondegrading = len(eligible_list) == 0
    pool = eligible_list if eligible_list else table
    chosen = sorted(pool, key=lambda x: (-x["net"], order.index(x["arm"])))[0]

    out = dict(
        kind="v3.30 AGP Stage-1 DEV selection (zero-episode)",
        spec="06_pusht/v330_agp_preregistration.json",
        spec_sha256=sha256(os.path.join(PDIR,
                                        "v330_agp_preregistration.json")),
        files=FILES,
        implementation_drift_certificate=drift,
        off_success=dict(D1=o1, D2=o2, pooled=o1 + o2),
        tau_grid=grid,
        selection_rule=spec["stage1_dev"]["selection_rule"],
        dev_table=table,
        n_eligible=int(len(eligible_list)),
        no_nondegrading_arm=bool(no_nondegrading),
        chosen=dict(arm=chosen["arm"], tau=float(chosen["tau"]),
                    net=int(chosen["net"]),
                    dev_pooled=int(chosen["dev_pooled"])),
        hard_cap=dict(
            active=bool(no_nondegrading),
            effect="blind verdict is HARD-CAPPED at TIER-3 even if 4/4 "
                   "clauses pass" if no_nondegrading else "none",
            frozen_in="stage2_blind / verdict_rule / capped of the "
                      "pre-registration"),
        blind_seeds_used_for_selection=False,
        p_values_used_for_selection=False,
        dev_results_are="DEV-only process evidence, never merged into the "
                        "primary elective-effect estimate",
        episodes_run_by_this_script=0,
    )
    json.dump(out, open(os.path.join(PDIR, "v330_dev_selection.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    with open(os.path.join(PDIR, "v330_selected_tau.txt"), "w",
              encoding="utf-8") as f:
        f.write("%.6f\n" % float(chosen["tau"]))

    print("DRIFT mismatch", mismatch, "covdiff", round(covdiff, 8))
    for x in table:
        print("  %-8s tau=%.2f  D1 %2d (%+d)  D2 %2d (%+d)  net=%+d  %s"
              % (x["arm"], x["tau"], x["d1_success"], x["d1_delta"],
                 x["d2_success"], x["d2_delta"], x["net"],
                 "eligible" if x["eligible"] else "not-eligible"))
    print("CHOSEN", chosen["arm"], "tau", chosen["tau"],
          "no_nondegrading_arm", no_nondegrading)
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
