#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""178 - Stage-1 DEV selection for v3.32 TIP.  ZERO episodes.

Recomputes the pre-frozen selection rule from the nine frozen DEV JSONs,
re-verifies the mode=off bit-identity certificate, and writes the SINGLE
chosen arm to 06_pusht/v332_selected_arm.txt for the blind script.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v332_tip_preregistration.json")
OUT = os.path.join(PDIR, "v332_dev_selection.json")
ARMF = os.path.join(PDIR, "v332_selected_arm.txt")

NAMES = ["D1_OFF_110", "D1_TIP_OFF", "D1_TIP_FLIP", "D1_TIP_ANGLE",
         "D1_TIP_FULL", "D2_OFF_110", "D2_TIP_FLIP", "D2_TIP_ANGLE",
         "D2_TIP_FULL"]
ORDER = ["TIP_FLIP", "TIP_ANGLE", "TIP_FULL"]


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
    pools = spec["design"]["stage1_dev"]["pools"]
    arms = spec["arms"]
    files = {k: "06_pusht/v332_%s.json" % k for k in NAMES}
    data = {k: J(os.path.join(ROOT, v)) for k, v in files.items()}

    for k, d in data.items():
        pool = "D1" if k.startswith("D1") else "D2"
        assert len(d["rows"]) == 40, (k, len(d["rows"]))
        assert sorted(int(r["seed"]) for r in d["rows"]) == \
            sorted(pools[pool]), k + " seed set"
        if k.endswith("OFF_110"):
            assert d["version"] == "v3.21", k
        else:
            assert d["version"] == "v3.32", k
            mode = str(d["tip"]["mode"])
            if k.endswith("TIP_OFF"):
                assert mode == "off", k
            else:
                arm = k.split("_", 1)[1]
                assert mode == arms[arm]["mode"], (k, mode)
                assert int(d["tip"]["k"]) == 72, k
                assert abs(float(d["tip"]["iou_min"]) - 0.55) < 1e-9, k

    # ---- strict no-op bit-identity certificate --------------------------
    o, a = data["D1_OFF_110"], data["D1_TIP_OFF"]
    bo = {int(r["seed"]): bool(r["success"]) for r in o["rows"]}
    ba = {int(r["seed"]): bool(r["success"]) for r in a["rows"]}
    mo = {int(r["seed"]): float(r["max_coverage"]) for r in o["rows"]}
    ma = {int(r["seed"]): float(r["max_coverage"]) for r in a["rows"]}
    co = {int(r["seed"]): r["cov_curve"] for r in o["rows"]}
    ca = {int(r["seed"]): r["cov_curve"] for r in a["rows"]}
    assert set(bo) == set(ba)
    mismatch = int(sum(bo[s] != ba[s] for s in bo))
    covdiff = float(max(abs(mo[s] - ma[s]) for s in bo))
    curvediff = int(sum(co[s] != ca[s] for s in bo))
    drift = dict(valid=(mismatch == 0 and covdiff < 1e-9 and
                        curvediff == 0),
                 success_bit_mismatch=mismatch,
                 max_coverage_max_abs_diff=covdiff,
                 reward_curve_mismatch=curvediff,
                 n_paired_seeds=len(bo),
                 note="mode=off must be bit-identical to frozen 110; "
                      "otherwise the whole comparison is invalid")
    assert drift["valid"], drift
    print("DRIFT mismatch %d covdiff %.6f curvediff %d" %
          (mismatch, covdiff, curvediff))

    o1 = int(data["D1_OFF_110"]["n_success"])
    o2 = int(data["D2_OFF_110"]["n_success"])
    table = []
    for arm in ORDER:
        d1 = int(data["D1_" + arm]["n_success"])
        d2 = int(data["D2_" + arm]["n_success"])
        dd1, dd2 = d1 - o1, d2 - o2
        rows = (data["D1_" + arm]["rows"] + data["D2_" + arm]["rows"])
        fits = sum(int(r["tip"]["fits"]) for r in rows)
        frames = sum(int(r["tip"]["frames"]) for r in rows)
        table.append(dict(
            arm=arm, mode=arms[arm]["mode"],
            d1_success=d1, d1_delta=dd1,
            d2_success=d2, d2_delta=dd2, net=dd1 + dd2,
            eligible=bool(d1 >= o1 and d2 >= o2),
            template_frames=frames, template_fits=fits,
            mean_fit_iou=round(sum(float(r["tip"]["iou_sum"]) for r in rows)
                               / max(fits, 1), 4),
            fallbacks=sum(int(r["tip"]["fallbacks"]) for r in rows)))
    for t in table:
        print("%-10s mode=%-5s D1 %d (%+d) D2 %d (%+d) net=%+d "
              "iou=%.3f fallback=%d %s" %
              (t["arm"], t["mode"], t["d1_success"], t["d1_delta"],
               t["d2_success"], t["d2_delta"], t["net"],
               t["mean_fit_iou"], t["fallbacks"],
               "eligible" if t["eligible"] else "not-eligible"))

    elig = [t for t in table if t["eligible"]]
    pool = elig if elig else table
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         ORDER.index(x["arm"])))[0]
    no_nondegrading = (len(elig) == 0)
    print("CHOSEN %s mode=%s net=%+d no_nondegrading_arm=%s" %
          (chosen["arm"], chosen["mode"], chosen["net"],
           no_nondegrading))

    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))

    out = dict(
        version="v3.32", script="scripts/178_pusht_tip_dev_select.py",
        kind="ZERO-EPISODE STAGE-1 DEV SELECTION",
        episodes_run_by_this_script=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        spec_sha256=sha(SPEC), files=files,
        off_success=dict(D1=o1, D2=o2),
        implementation_drift_certificate=drift,
        dev_table=table,
        n_eligible=len(elig),
        no_nondegrading_arm=no_nondegrading,
        hard_cap_active=no_nondegrading,
        chosen=dict(arm=chosen["arm"], mode=chosen["mode"],
                    net=chosen["net"], d1_delta=chosen["d1_delta"],
                    d2_delta=chosen["d2_delta"]),
        selected_arm_file="06_pusht/v332_selected_arm.txt",
        selection_rule=spec["design"]["selection_rule"],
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
