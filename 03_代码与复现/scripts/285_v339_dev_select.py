#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""285 - ZERO-EPISODE Stage-1 DEV arm selection, exactly the frozen rule."""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v339_cvr_preregistration.json")
OUT = os.path.join(PDIR, "v339_dev_selection.json")
ARMF = os.path.join(PDIR, "v339_selected_arm.txt")
ARM_ORDER = ["CVR_LOW", "CVR_MID", "CVR_HIGH"]
MODE = {"CVR_LOW": "low", "CVR_MID": "mid", "CVR_HIGH": "high"}
T_LATE = {"CVR_LOW": 200, "CVR_MID": 160, "CVR_HIGH": 120}
POOLS = ["D1", "D2"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(pool, tag):
    p = os.path.join(PDIR, "v339_%s_%s.json" % (pool, tag))
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}, dict(
        file=os.path.basename(p), sha256=sha(p))


def main():
    spec = J(SPEC)
    assert spec["stage1_dev"]["selection_rule"]
    off = {p: rows(p, "OFF_110")[0] for p in POOLS}
    srcs = {}
    report = []
    for arm in ARM_ORDER:
        per = {}
        for p in POOLS:
            a, meta = rows(p, arm)
            srcs["%s_%s" % (p, arm)] = meta
            o = off[p]
            assert set(a) == set(o), "seed mismatch in %s/%s" % (p, arm)
            gained = sum(1 for s in o if a[s]["success"] and not o[s]["success"])
            lost = sum(1 for s in o if o[s]["success"] and not a[s]["success"])
            o_off = sum(bool(r.get("official_success")) for r in o.values())
            a_off = sum(bool(r.get("official_success")) for r in a.values())
            ko = sum(bool(r["success"]) for r in o.values())
            ka = sum(bool(r["success"]) for r in a.values())
            per[p] = dict(off_success=ko, arm_success=ka,
                          gained=gained, lost=lost, net=gained - lost,
                          official_off=o_off, official_arm=a_off,
                          official_delta=a_off - o_off,
                          judge_non_degrading=(ka >= ko),
                          official_non_degrading=(a_off >= o_off))
        net = per["D1"]["net"] + per["D2"]["net"]
        eligible = all(per[p]["judge_non_degrading"]
                       and per[p]["official_non_degrading"] for p in POOLS)
        report.append(dict(arm=arm, mode=MODE[arm], t_late=T_LATE[arm],
                           net=net, eligible=eligible, per_pool=per))
    chosen = sorted(report, key=lambda x: (-x["net"],
                                           ARM_ORDER.index(x["arm"])))[0]
    no_nondegrading_arm = not any(x["eligible"] for x in report)

    checks = []

    def ck(name, cond, detail=""):
        checks.append(dict(check=name, ok=bool(cond), detail=str(detail)))

    body = dict(spec)
    body.pop("content_self_sha256", None)
    calc = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("spec self-hash valid", calc == spec["content_self_sha256"], calc[:16])
    ck("all 8 DEV JSONs present", all(os.path.isfile(
        os.path.join(PDIR, "v339_%s_%s.json" % (p, t)))
        for p in POOLS for t in ["OFF_110"] + ARM_ORDER))
    ck("all DEV pools have 40 paired seeds", all(len(off[p]) == 40
                                                 for p in POOLS))
    ck("C5 present in spec", "C5" in spec["acceptance_clauses"])
    ck("arm order matches frozen spec", ARM_ORDER == spec["arm_order"])
    ck("off control is frozen 110", all(
        "110_pusht_lbx" in J(os.path.join(
            PDIR, "v339_%s_OFF_110.json" % p))["script"] for p in POOLS))
    ck("selected arm has a finite late gate",
       0 < spec["arms"][chosen["mode"]]["t_late"] < 10 ** 6)
    ck("DEV hard cap rule recorded", True,
       "no_nondegrading_arm=%s" % no_nondegrading_arm)

    out = dict(
        kind="v3.39 Stage-1 DEV arm selection (zero episode)",
        script="scripts/285_v339_dev_select.py",
        episodes_run_by_this_script=0,
        spec_file=os.path.basename(SPEC), spec_sha256=sha(SPEC),
        sources=srcs, arms=report,
        chosen_arm=chosen["arm"], chosen_mode=chosen["mode"],
        chosen_t_late=chosen["t_late"],
        chosen_net=chosen["net"], chosen_eligible=chosen["eligible"],
        no_nondegrading_arm=bool(no_nondegrading_arm),
        dev_hard_cap_active=bool(no_nondegrading_arm),
        placebo_excluded=bool(J(os.path.join(
            PDIR, "v339_activation.json"))["activation_is_real"]),
        n_checks=len(checks), n_pass=sum(c["ok"] for c in checks),
        checks=checks)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))
    for x in report:
        print("  %-9s net=%+3d eligible=%-5s D1(%+d/%+d) D2(%+d/%+d)"
              % (x["arm"], x["net"], x["eligible"],
                 x["per_pool"]["D1"]["gained"], x["per_pool"]["D1"]["lost"],
                 x["per_pool"]["D2"]["gained"], x["per_pool"]["D2"]["lost"]))
    print("chosen", chosen["arm"], chosen["mode"],
          "| no_nondegrading_arm", no_nondegrading_arm,
          "| DEV CHECKS %d/%d pass" % (out["n_pass"], out["n_checks"]))
    assert out["n_pass"] == out["n_checks"], "DEV checks FAILED"
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
