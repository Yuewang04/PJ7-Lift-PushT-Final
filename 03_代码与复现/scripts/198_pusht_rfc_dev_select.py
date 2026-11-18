"""v3.34 ZERO-EPISODE DEV arm selection.  Reads the 8 frozen DEV JSONs and
the already-frozen spec.  Applies the FROZEN rule verbatim; no re-ranking,
no outcome-informed amendment, no evaluation episode is run here.
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v334_rfc_preregistration.json")
SEL = os.path.join(PDIR, "v334_dev_selection.json")
ARMF = os.path.join(PDIR, "v334_selected_arm.txt")

ARM_ORDER = ["RFC_GAIN", "RFC_CLIFF", "RFC_FULL"]
ARM_MODE = dict(RFC_GAIN="gain", RFC_CLIFF="cliff", RFC_FULL="full")
D1 = list(range(48000, 48040))
D2 = list(range(49000, 49040))
FILES = dict(
    OFF_110=dict(D1="v334_D1_OFF_110.json", D2="v334_D2_OFF_110.json"),
    RFC_GAIN=dict(D1="v334_D1_RFC_GAIN.json", D2="v334_D2_RFC_GAIN.json"),
    RFC_CLIFF=dict(D1="v334_D1_RFC_CLIFF.json", D2="v334_D2_RFC_CLIFF.json"),
    RFC_FULL=dict(D1="v334_D1_RFC_FULL.json", D2="v334_D2_RFC_FULL.json"),
)


def J(p):
    return json.load(open(p, encoding="utf-8"))


def succ(d):
    return sum(bool(r["success"]) for r in d["rows"])


def official(d):
    return sum(bool(r["official_success"]) for r in d["rows"])


def rfc_stat(d):
    rows = d["rows"]
    ups = [int(r["rfc"]["n_updates"]) for r in rows]
    rhos = [float(r["rfc"]["rho"]) for r in rows]
    return dict(n_updates_total=sum(ups),
                n_episodes_with_zero_updates=sum(x == 0 for x in ups),
                mean_final_rho=round(sum(rhos) / max(1, len(rhos)), 4),
                min_final_rho=round(min(rhos), 4),
                max_final_rho=round(max(rhos), 4))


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
                ck("%s/%s rfc mode" % (arm, pool),
                   d["version"] == "v3.34"
                   and d["script"] == "scripts/195_pusht_rfc.py"
                   and d["config"]["rfc_mode"] == ARM_MODE[arm],
                   d["config"].get("rfc_mode"))
                ck("%s/%s rfc block present" % (arm, pool),
                   all("rfc" in r for r in d["rows"]))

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
            rfc_D1=rfc_stat(data[arm]["D1"]),
            rfc_D2=rfc_stat(data[arm]["D2"])))

    eligible = [x for x in arms if x["eligible"]]
    no_nondegrading_arm = (len(eligible) == 0)
    pool = eligible if not no_nondegrading_arm else arms
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         ARM_ORDER.index(x["arm"])))[0]

    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))

    out = dict(
        kind="ZERO-EPISODE v3.34 DEV selection",
        script="scripts/198_pusht_rfc_dev_select.py",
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
        chosen_activation=dict(D1=chosen["rfc_D1"],
                               D2=chosen["rfc_D2"]),
        mandatory_activation_report=(
            "If the selected arm has n_updates == 0 on either DEV pool, "
            "it is published as an implementation placebo.  The frozen "
            "tie-break rule is NOT amended after seeing activation "
            "counters."),
        files={a: fl for a, fl in FILES.items()},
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
              "updates", x["rfc_D1"]["n_updates_total"],
              x["rfc_D2"]["n_updates_total"],
              "rho", x["rfc_D1"]["mean_final_rho"])
    print("CHOSEN", chosen["arm"], chosen["mode"],
          "net=%+d" % chosen["net"],
          "no_nondegrading_arm", no_nondegrading_arm)
    print("wrote", SEL, "and", ARMF)


if __name__ == "__main__":
    main()
