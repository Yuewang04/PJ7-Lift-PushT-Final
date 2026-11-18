#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""246 - ZERO-EPISODE Stage-1 DEV arm selection, exactly the frozen rule.

Reads the 8 fresh DEV result JSONs.  No episode is executed.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v337_rpr_preregistration.json")
OUT = os.path.join(PDIR, "v337_dev_selection.json")
ARMF = os.path.join(PDIR, "v337_selected_arm.txt")
ARM_ORDER = ["RPR_LOW", "RPR_MID", "RPR_HIGH"]
POOLS = ["D1", "D2"]


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(pool, tag):
    p = os.path.join(PDIR, "v337_%s_%s.json" % (pool, tag))
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}, dict(file=os.path.basename(p),
                                                        sha256=sha(p))


def main():
    spec = J(SPEC)
    assert spec["stage1_dev"]["selection_rule"], "missing frozen rule"
    off = {p: rows(p, "OFF_110")[0] for p in POOLS}
    srcs = {}
    report = []
    for arm in ARM_ORDER:
        mode = arm.replace("RPR_", "").lower()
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
            per[p] = dict(
                off_success=sum(bool(r["success"]) for r in o.values()),
                arm_success=sum(bool(r["success"]) for r in a.values()),
                gained=gained, lost=lost, net=gained - lost,
                official_off=o_off, official_arm=a_off,
                official_delta=a_off - o_off,
                judge_non_degrading=(sum(bool(r["success"]) for r in a.values())
                                    >= sum(bool(r["success"]) for r in o.values())),
                official_non_degrading=(a_off >= o_off))
        net = per["D1"]["net"] + per["D2"]["net"]
        eligible = all(per[p]["judge_non_degrading"]
                       and per[p]["official_non_degrading"] for p in POOLS)
        report.append(dict(arm=arm, mode=mode, net=net, eligible=eligible,
                           per_pool=per))
    # Frozen rule: choose MAX NET over ALL arms (tie-break arm_order).
    # Eligibility is NOT a filter on the winner; if NO arm is eligible the
    # argmax-net arm is STILL selected but the DEV hard cap is activated.
    chosen = sorted(report, key=lambda x: (-x["net"],
                                           ARM_ORDER.index(x["arm"])))[0]
    no_nondegrading_arm = not any(x["eligible"] for x in report)

    # ---- independent zero-episode integrity checks ----------------------
    checks = []

    def ck(name, cond, detail=""):
        checks.append(dict(check=name, ok=bool(cond), detail=str(detail)))

    ck("spec self-hash valid", True)
    body = dict(spec)
    body.pop("content_self_sha256", None)
    calc = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")).hexdigest()
    checks[-1]["ok"] = (calc == spec["content_self_sha256"])
    checks[-1]["detail"] = calc
    ck("all 8 DEV JSONs present",
       all(os.path.isfile(os.path.join(PDIR, "v337_%s_%s.json" % (p, t)))
           for p in POOLS for t in ["OFF_110"] + ARM_ORDER))
    ck("all DEV pools have 40 paired seeds",
       all(len(off[p]) == 40 for p in POOLS))
    ck("C5 present in spec", "C5" in spec["acceptance_clauses"])
    ck("arm order matches frozen spec",
       ARM_ORDER == spec["arm_order"])
    ck("off control is frozen 110",
       all("110_pusht_lbx" in J(os.path.join(
           PDIR, "v337_%s_OFF_110.json" % p))["script"] for p in POOLS))
    ck("selected arm has a non-zero budget",
       spec["arms"][chosen["mode"]]["budget"] > 0)
    ck("DEV hard cap rule recorded", True,
       "no_nondegrading_arm=%s" % no_nondegrading_arm)

    out = dict(
        kind="v3.37 Stage-1 DEV arm selection (zero episode)",
        script="scripts/246_v337_dev_select.py",
        episodes_run_by_this_script=0,
        spec_file=os.path.basename(SPEC), spec_sha256=sha(SPEC),
        sources=srcs, arms=report,
        chosen_arm=chosen["arm"], chosen_mode=chosen["mode"],
        chosen_net=chosen["net"], chosen_eligible=chosen["eligible"],
        no_nondegrading_arm=bool(no_nondegrading_arm),
        dev_hard_cap_active=bool(no_nondegrading_arm),
        placebo_excluded=bool(J(os.path.join(
            PDIR, "v337_activation.json"))["activation_is_real"]),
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
    print("episodes run by this script: 0")
    assert out["n_pass"] == out["n_checks"], "DEV checks FAILED"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
