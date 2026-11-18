#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""170 - Stage-1 DEV selection for v3.31 PPRS.  ZERO episodes.

Recomputes the pre-frozen selection rule from the nine frozen DEV JSONs,
verifies the mode=off bit-identity certificate, and writes the SINGLE chosen
(delta, window) to 06_pusht/v331_selected_arm.txt for the blind script.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v331_pprs_preregistration.json")
OUT = os.path.join(PDIR, "v331_dev_selection.json")
ARMF = os.path.join(PDIR, "v331_selected_arm.txt")

NAMES = ["D1_OFF_110", "D1_PPRS_OFF", "D1_PPRS_LO", "D1_PPRS_MID",
         "D1_PPRS_HI", "D2_OFF_110", "D2_PPRS_LO", "D2_PPRS_MID",
         "D2_PPRS_HI"]


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    spec = J(SPEC)
    grid = spec["stage1_dev"]["param_grid"]
    pools = spec["stage1_dev"]["pools"]
    files = {k: "06_pusht/v331_%s.json" % k for k in NAMES}
    data = {k: J(os.path.join(ROOT, v)) for k, v in files.items()}

    # ---- configuration / seed integrity ---------------------------------
    for k, d in data.items():
        pool = "D1" if k.startswith("D1") else "D2"
        assert len(d["rows"]) == 40, (k, len(d["rows"]))
        assert sorted(int(r["seed"]) for r in d["rows"]) == \
            sorted(pools[pool]), k + " seed set"
        if k.endswith("OFF_110"):
            assert d["version"] == "v3.21", k
        else:
            assert d["version"] == "v3.31-PPRS", k
            mode = d["config"]["pprs"]["mode"]
            if k.endswith("PPRS_OFF"):
                assert mode == "off", k
            else:
                arm = k.split("_", 1)[1]
                assert mode == "on", k
                g = grid[arm]
                assert abs(float(d["config"]["pprs"]["delta"]) -
                           float(g["delta"])) < 1e-9, k
                assert int(d["config"]["pprs"]["window"]) == \
                    int(g["window"]), k

    # ---- strict no-op bit-identity certificate --------------------------
    o, a = data["D1_OFF_110"], data["D1_PPRS_OFF"]
    bo = {int(r["seed"]): bool(r["success"]) for r in o["rows"]}
    ba = {int(r["seed"]): bool(r["success"]) for r in a["rows"]}
    mo = {int(r["seed"]): float(r["max_coverage"]) for r in o["rows"]}
    ma = {int(r["seed"]): float(r["max_coverage"]) for r in a["rows"]}
    assert set(bo) == set(ba)
    mismatch = int(sum(bo[s] != ba[s] for s in bo))
    covdiff = float(max(abs(mo[s] - ma[s]) for s in bo))
    drift = dict(valid=(mismatch == 0 and covdiff < 1e-9),
                 success_bit_mismatch=mismatch,
                 max_coverage_max_abs_diff=covdiff,
                 n_paired_seeds=len(bo),
                 note="mode=off must be bit-identical to frozen 110; "
                      "otherwise the whole comparison is invalid")
    print("DRIFT mismatch %d covdiff %.1f" % (mismatch, covdiff))

    o1 = int(o["n_success"])
    o2 = int(data["D2_OFF_110"]["n_success"])
    order = ["PPRS_LO", "PPRS_MID", "PPRS_HI"]

    def gate(tag):
        rows = data[tag]["rows"]
        ps = [r.get("pprs", {}) for r in rows]
        return dict(
            mean_trigger_count=round(float(sum(
                p.get("trigger_count", 0) for p in ps)) / len(ps), 3),
            mean_suppress_frames=round(float(sum(
                p.get("suppress_frames", 0) for p in ps)) / len(ps), 3),
            n_episodes_with_trigger=int(sum(
                1 for p in ps if p.get("trigger_count", 0) > 0)),
            mean_reached_090=round(float(sum(
                1 for r in rows if r["reached_090"])) / len(rows), 4))

    table = []
    for arm in order:
        g = grid[arm]
        d1 = int(data["D1_" + arm]["n_success"])
        d2 = int(data["D2_" + arm]["n_success"])
        dd1, dd2 = d1 - o1, d2 - o2
        table.append(dict(
            arm=arm, delta=float(g["delta"]), window=int(g["window"]),
            d1_success=d1, d1_delta=dd1, d2_success=d2, d2_delta=dd2,
            net=dd1 + dd2,
            eligible=bool(d1 >= o1 and d2 >= o2),
            d1_gate=gate("D1_" + arm), d2_gate=gate("D2_" + arm)))
    for t in table:
        print("%-9s delta=%.2f win=%d  D1 %d (%+d) D2 %d (%+d) "
              "net=%+d %s" %
              (t["arm"], t["delta"], t["window"], t["d1_success"],
               t["d1_delta"], t["d2_success"], t["d2_delta"], t["net"],
               "eligible" if t["eligible"] else "not-eligible"))

    elig = [t for t in table if t["eligible"]]
    pool = elig if elig else table
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         order.index(x["arm"])))[0]
    no_nondegrading = (len(elig) == 0)
    print("CHOSEN %s delta=%.2f window=%d no_nondegrading_arm=%s" %
          (chosen["arm"], chosen["delta"], chosen["window"],
           no_nondegrading))

    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %.6f %d\n" %
                (chosen["arm"], chosen["delta"], chosen["window"]))

    out = dict(
        version="v3.31", script="scripts/170_pusht_pprs_dev_select.py",
        kind="ZERO-EPISODE STAGE-1 DEV SELECTION",
        episodes_run_by_this_script=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        spec_sha256=sha(SPEC),
        files=files,
        off_success=dict(D1=o1, D2=o2),
        implementation_drift_certificate=drift,
        dev_table=table,
        n_eligible=len(elig),
        no_nondegrading_arm=no_nondegrading,
        hard_cap_active=no_nondegrading,
        chosen=dict(arm=chosen["arm"], delta=chosen["delta"],
                    window=chosen["window"], net=chosen["net"]),
        selected_arm_file="06_pusht/v331_selected_arm.txt",
        selection_rule=spec["selection_rule"]["verbatim"],
        blind_seeds_used_for_selection=False,
        p_values_used_for_selection=False,
        note="If hard_cap_active is True the blind verdict is capped at "
             "TIER-3 before any blind episode, exactly as pre-registered.")
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("wrote", OUT, "and", ARMF)
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
