#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""219 - v3.36 ZERO-EPISODE DEV arm selection.

Reads the 8 frozen DEV JSONs and the already-frozen 218 spec.  Applies the
FROZEN selection rule verbatim; no re-ranking, no outcome-informed amendment,
no evaluation episode is run here.  Selection uses ONLY the project judge,
exactly as pre-registered; official_success is recorded descriptively.
"""
import json, os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v336_pam_preregistration.json")
SEL = os.path.join(PDIR, "v336_dev_selection.json")
ARMF = os.path.join(PDIR, "v336_selected_arm.txt")

ARM_ORDER = ["PAM_LOW", "PAM_MID", "PAM_HIGH"]
ARM_MODE = dict(PAM_LOW="low", PAM_MID="mid", PAM_HIGH="high")
D1 = list(range(58000, 58040))
D2 = list(range(59000, 59040))
FILES = dict(
    OFF_110=dict(D1="v336_D1_OFF_110.json", D2="v336_D2_OFF_110.json"),
    PAM_LOW=dict(D1="v336_D1_PAM_LOW.json", D2="v336_D2_PAM_LOW.json"),
    PAM_MID=dict(D1="v336_D1_PAM_MID.json", D2="v336_D2_PAM_MID.json"),
    PAM_HIGH=dict(D1="v336_D1_PAM_HIGH.json", D2="v336_D2_PAM_HIGH.json"),
)


def J(p):
    return json.load(open(p, encoding="utf-8"))


def succ(d):
    return sum(bool(r["success"]) for r in d["rows"])


def official(d):
    return sum(bool(r["official_success"]) for r in d["rows"])


def pam_stat(d):
    rows = d["rows"]
    def total(k):
        return sum(int(r["pam"][k]) for r in rows)
    return dict(n_activations_total=total("n_activations"),
                n_updates_total=total("n_updates"),
                n_decays_total=total("n_decays"),
                n_gate_closes_total=total("n_gate_closes"),
                n_wins_total=total("n_wins"),
                n_episodes_with_zero_updates=sum(
                    int(r["pam"]["n_updates"]) == 0 for r in rows),
                mean_mu_norm=round(
                    sum(float(r["pam"]["mu_norm"]) for r in rows)
                    / max(1, len(rows)), 4))


def main():
    spec = J(SPEC)
    assert spec["frozen_before_any_evaluation_episode"] is True
    assert spec["prior_v336_evaluation_results"] == 0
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
               "%s..%s" % (got[0] if got else "-", got[-1] if got else "-"))
            ck("%s/%s n_success==sum" % (arm, pool),
               d["n_success"] == succ(d), d["n_success"])
            if arm == "OFF_110":
                ck("%s/%s frozen 110" % (arm, pool),
                   d["version"] == "v3.21"
                   and d["script"] == "scripts/110_pusht_lbx.py",
                   d["version"])
            else:
                ck("%s/%s pam mode" % (arm, pool),
                   d["version"] == "v3.36"
                   and d["script"] == "scripts/216_pusht_pam.py"
                   and d["config"]["pam_mode"] == ARM_MODE[arm],
                   d["config"].get("pam_mode"))
                ck("%s/%s pam block present" % (arm, pool),
                   all("pam" in r for r in d["rows"]))
                ck("%s/%s gate==0.85" % (arm, pool),
                   all(abs(float(r["pam"]["gate"]) - 0.85) < 1e-9
                       for r in d["rows"]))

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
            pam_D1=pam_stat(data[arm]["D1"]),
            pam_D2=pam_stat(data[arm]["D2"])))

    eligible = [x for x in arms if x["eligible"]]
    no_nondegrading_arm = (len(eligible) == 0)
    pool = eligible if not no_nondegrading_arm else arms
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         ARM_ORDER.index(x["arm"])))[0]

    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))

    placebo = (chosen["pam_D1"]["n_updates_total"] == 0
               or chosen["pam_D2"]["n_updates_total"] == 0)
    out = dict(
        kind="ZERO-EPISODE v3.36 DEV selection",
        script="scripts/219_pusht_pam_dev_select.py",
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
        chosen_activation=dict(D1=chosen["pam_D1"], D2=chosen["pam_D2"]),
        selected_arm_is_implementation_placebo=placebo,
        mandatory_activation_report=(
            "If the selected arm has n_updates == 0 on either DEV pool, it "
            "is published as an implementation placebo.  The frozen "
            "tie-break rule is NOT amended after seeing activation "
            "counters (v3.33 rule-integrity lesson)."),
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
              "updates", x["pam_D1"]["n_updates_total"],
              x["pam_D2"]["n_updates_total"],
              "gate_closes", x["pam_D1"]["n_gate_closes_total"],
              x["pam_D2"]["n_gate_closes_total"])
    print("CHOSEN", chosen["arm"], chosen["mode"],
          "net=%+d" % chosen["net"],
          "no_nondegrading_arm", no_nondegrading_arm,
          "placebo", placebo)
    print("wrote", SEL, "and", ARMF)


if __name__ == "__main__":
    main()
