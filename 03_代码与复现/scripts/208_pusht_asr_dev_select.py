#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.35 ZERO-EPISODE DEV arm selection.  Reads the 8 frozen DEV JSONs and
the already-frozen spec.  Applies the FROZEN rule verbatim; no re-ranking,
no outcome-informed amendment, no evaluation episode is run here.
"""
import json, os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v335_asr_preregistration.json")
SEL = os.path.join(PDIR, "v335_dev_selection.json")
ARMF = os.path.join(PDIR, "v335_selected_arm.txt")

ARM_ORDER = ["ASR_FINE", "ASR_LADDER", "ASR_ADAPT"]
ARM_MODE = dict(ASR_FINE="fine", ASR_LADDER="ladder",
                ASR_ADAPT="adapt")
D1 = list(range(53000, 53040))
D2 = list(range(54000, 54040))
FILES = dict(
    OFF_110=dict(D1="v335_D1_OFF_110.json", D2="v335_D2_OFF_110.json"),
    ASR_FINE=dict(D1="v335_D1_ASR_FINE.json", D2="v335_D2_ASR_FINE.json"),
    ASR_LADDER=dict(D1="v335_D1_ASR_LADDER.json",
                    D2="v335_D2_ASR_LADDER.json"),
    ASR_ADAPT=dict(D1="v335_D1_ASR_ADAPT.json",
                   D2="v335_D2_ASR_ADAPT.json"),
)


def J(p):
    return json.load(open(p, encoding="utf-8"))


def succ(d):
    return sum(bool(r["success"]) for r in d["rows"])


def official(d):
    return sum(bool(r["official_success"]) for r in d["rows"])


def asr_stat(d):
    rows = d["rows"]
    extra = [int(r["asr"]["n_extra_scored"]) for r in rows]
    wins = [int(r["asr"]["n_wins"]) for r in rows]
    refs = [int(r["asr"]["n_refinements"]) for r in rows]
    return dict(n_extra_scored_total=sum(extra),
                n_wins_total=sum(wins),
                n_refinements_total=sum(refs),
                n_episodes_with_zero_extra=sum(x == 0 for x in extra),
                n_episodes_with_zero_wins=sum(x == 0 for x in wins),
                mean_extra_per_episode=round(
                    sum(extra) / max(1, len(extra)), 2))


def main():
    spec = J(SPEC)
    assert spec["frozen_before_any_evaluation_episode"] is True
    assert spec["seed_novelty"]["clean"] is True
    assert list(spec["arms"].keys()) == ["OFF_110"] + ARM_ORDER

    data, checks = {}, []

    def ck(name, cond, extra=""):
        checks.append(dict(check=name, ok=bool(cond), detail=str(extra)))
        if not cond:
            raise SystemExit("DEV CHECK FAILED: %s %s" % (name, extra))

    for arm, fl in FILES.items():
        data[arm] = {}
        for pool, seeds in (("D1", D1), ("D2", D2)):
            p = os.path.join(PDIR, fl[pool])
            ck("%s/%s exists" % (arm, pool), os.path.isfile(p), p)
            d = J(p)
            data[arm][pool] = d
            ck("%s/%s n==40" % (arm, pool), len(d["rows"]) == 40,
               len(d["rows"]))
            got = [int(r["seed"]) for r in d["rows"]]
            ck("%s/%s seeds" % (arm, pool), got == seeds,
               "%s..%s" % (got[0], got[-1]))
            ck("%s/%s n_success==sum" % (arm, pool),
               d["n_success"] == succ(d), d["n_success"])
            if arm == "OFF_110":
                ck("%s/%s frozen 110" % (arm, pool),
                   d["version"] == "v3.21"
                   and d["script"] == "scripts/110_pusht_lbx.py",
                   d["version"])
            else:
                ck("%s/%s asr mode" % (arm, pool),
                   d["version"] == "v3.35"
                   and d["script"] == "scripts/205_pusht_asr.py"
                   and d["config"]["asr_mode"] == ARM_MODE[arm],
                   d["config"].get("asr_mode"))
                ck("%s/%s asr block present" % (arm, pool),
                   all("asr" in r for r in d["rows"]))
                ck("%s/%s topk==6" % (arm, pool),
                   d["config"]["asr_topk"] == 6,
                   d["config"].get("asr_topk"))

    off = dict(D1=succ(data["OFF_110"]["D1"]),
               D2=succ(data["OFF_110"]["D2"]))
    arms = []
    for arm in ARM_ORDER:
        k1 = succ(data[arm]["D1"]) - off["D1"]
        k2 = succ(data[arm]["D2"]) - off["D2"]
        arms.append(dict(
            arm=arm, mode=ARM_MODE[arm],
            succ_D1=succ(data[arm]["D1"]),
            succ_D2=succ(data[arm]["D2"]),
            delta_D1=k1, delta_D2=k2, net=k1 + k2,
            eligible=(k1 >= 0 and k2 >= 0),
            official_D1=official(data[arm]["D1"]),
            official_D2=official(data[arm]["D2"]),
            asr_D1=asr_stat(data[arm]["D1"]),
            asr_D2=asr_stat(data[arm]["D2"])))

    eligible = [x for x in arms if x["eligible"]]
    no_nondegrading_arm = (len(eligible) == 0)
    pool = eligible if not no_nondegrading_arm else arms
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         ARM_ORDER.index(x["arm"])))[0]

    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))

    out = dict(
        kind="ZERO-EPISODE v3.35 DEV selection",
        script="scripts/208_pusht_asr_dev_select.py",
        episodes_run_by_this_script=0,
        spec_sha256=spec["spec_sha256"],
        frozen_rule=spec["design"]["stage1_dev"]["selection_rule"],
        arm_order=ARM_ORDER,
        off=dict(succ_D1=off["D1"], succ_D2=off["D2"]),
        arms=arms,
        eligible_arms=[x["arm"] for x in eligible],
        no_nondegrading_arm=no_nondegrading_arm,
        blind_verdict_hard_capped_at_tier3=no_nondegrading_arm,
        chosen_arm=chosen["arm"],
        chosen_mode=chosen["mode"],
        chosen_net=chosen["net"],
        chosen_activation=dict(D1=chosen["asr_D1"],
                               D2=chosen["asr_D2"]),
        mandatory_activation_report=(
            "If the selected arm has n_extra_scored == 0 on either DEV "
            "pool, it is published as an implementation placebo.  The "
            "frozen tie-break rule is NOT amended after seeing activation "
            "counters."),
        files=FILES,
        checks=checks,
        n_checks=len(checks),
        all_checks_pass=all(c["ok"] for c in checks))
    with open(SEL, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("DEV CHECKS", out["n_checks"], "/", out["n_checks"], "pass")
    print("OFF", off)
    for x in arms:
        print(" ", x["arm"], "D1", x["succ_D1"], "D2", x["succ_D2"],
              "net", x["net"], "eligible", x["eligible"],
              "extra", x["asr_D1"]["n_extra_scored_total"],
              x["asr_D2"]["n_extra_scored_total"],
              "wins", x["asr_D1"]["n_wins_total"],
              x["asr_D2"]["n_wins_total"])
    print("CHOSEN", chosen["arm"], chosen["mode"],
          "net=%+d" % chosen["net"],
          "no_nondegrading_arm", no_nondegrading_arm)
    print("wrote", SEL, "and", ARMF)


if __name__ == "__main__":
    main()
