#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""189 - v3.33 JCAP Stage-1 DEV selector.  ZERO episodes.

Reads the 8 frozen 40-seed DEV JSONs, validates seed sets / modes / hashes,
applies the EXACT selection rule frozen in v333_jcap_preregistration.json,
and writes the single selected arm.  No blind result is read here.
"""
import datetime
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SPEC = os.path.join(PDIR, "v333_jcap_preregistration.json")
BIT = os.path.join(PDIR, "v333_bit_identity.json")
DERIV = os.path.join(PDIR, "v333_runner_derivation.json")
SEL = os.path.join(PDIR, "v333_dev_selection.json")
ARMF = os.path.join(PDIR, "v333_selected_arm.txt")

ARM_ORDER = ["JCAP_TERM", "JCAP_COMPILE", "JCAP_EARLY"]
MODE = {"JCAP_TERM": "term", "JCAP_COMPILE": "compile",
        "JCAP_EARLY": "early"}
POOLS = {"D1": list(range(43000, 43040)),
         "D2": list(range(44000, 44040))}


def J(rel):
    return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fname(pool, arm):
    return "06_pusht/v333_%s_%s.json" % (pool, arm)


def jcap_counters(d):
    keys = ["plans", "triggered", "term_predicted", "term_trigger",
            "near_band_trigger", "judge_already_satisfied", "short_dwell",
            "projected", "infeasible", "substituted_steps",
            "predicted_dwell_before", "predicted_dwell_after"]
    tot = {k: 0 for k in keys}
    for r in d["rows"]:
        c = r.get("jcap") or {}
        for k in keys:
            tot[k] += int(c.get(k, 0))
    return tot


def main():
    spec = J("06_pusht/v333_jcap_preregistration.json")
    bit = J("06_pusht/v333_bit_identity.json")
    der = J("06_pusht/v333_runner_derivation.json")
    assert bit["bit_identity"] is True
    assert spec["runner"]["derived_sha256"] == der["derived_sha256"]
    assert spec["runner"]["derived_sha256"] == sha(
        "scripts/185_pusht_jcap.py"), "runner changed after freeze"

    data, checks = {}, []
    for pool, seeds in POOLS.items():
        for arm in ["OFF_110"] + ARM_ORDER:
            rel = fname(pool, arm)
            d = J(rel)
            rows = d["rows"]
            got = [int(r["seed"]) for r in rows]
            k = sum(1 for r in rows if r["success"])
            checks.append(dict(
                file=os.path.basename(rel), n=len(rows),
                seed_set_ok=(got == seeds), n_success=k,
                declared_n_success=d.get("n_success"),
                version=d.get("version"),
                mode=(d.get("jcap") or {}).get("mode", "frozen-110"),
                sha256=sha(rel)))
            assert got == seeds, "%s seed set mismatch" % rel
            assert len(rows) == 40, "%s not 40 rows" % rel
            if d.get("n_success") is not None:
                assert int(d["n_success"]) == k, "%s n_success mismatch" % rel
            if arm != "OFF_110":
                assert d.get("version") == "v3.33", "%s version" % rel
                assert d["jcap"]["mode"] == MODE[arm], "%s mode" % rel
            data[(pool, arm)] = dict(d=d, k=k, rows=rows)

    table = []
    for arm in ARM_ORDER:
        per_pool = {}
        for pool in POOLS:
            per_pool[pool] = dict(
                off=data[(pool, "OFF_110")]["k"],
                arm=data[(pool, arm)]["k"],
                delta=data[(pool, arm)]["k"] - data[(pool, "OFF_110")]["k"])
        net = sum(per_pool[p]["delta"] for p in POOLS)
        degrade = [p for p in POOLS if per_pool[p]["delta"] < 0]
        table.append(dict(arm=arm, mode=MODE[arm], per_pool=per_pool,
                          net=net, degraded_pools=degrade,
                          eligible=(len(degrade) == 0),
                          mechanism={p: jcap_counters(
                              data[(p, arm)]["d"]) for p in POOLS},
                          official_success={
                              p: dict(off=sum(1 for r in data[
                                  (p, "OFF_110")]["rows"]
                                  if r["official_success"]),
                                      arm=sum(1 for r in data[
                                          (p, arm)]["rows"]
                                          if r["official_success"]))
                              for p in POOLS}))

    eligible = [x for x in table if x["eligible"]]
    no_nondegrading_arm = (len(eligible) == 0)
    pool = eligible if eligible else table
    chosen = sorted(pool, key=lambda x: (-x["net"],
                                         ARM_ORDER.index(x["arm"])))[0]

    out = dict(
        kind="v3.33 JCAP Stage-1 DEV SELECTION (ZERO episodes)",
        created_at=datetime.datetime.now().isoformat(),
        episodes_run_by_this_script=0,
        spec_content_sha256=spec["spec_sha256"],
        spec_file_sha256=sha("06_pusht/v333_jcap_preregistration.json"),
        derived_runner_sha256=sha("scripts/185_pusht_jcap.py"),
        bit_identity=bit["bit_identity"],
        selection_rule=spec["design"]["stage1_dev"]["selection_rule"] if
        "selection_rule" in spec["design"]["stage1_dev"] else
        spec["design"]["selection_rule"],
        files=checks,
        arms=table,
        eligible_arms=[x["arm"] for x in eligible],
        no_nondegrading_arm=bool(no_nondegrading_arm),
        blind_verdict_hard_capped=bool(no_nondegrading_arm),
        chosen_arm=chosen["arm"], chosen_mode=chosen["mode"],
        chosen_net=chosen["net"],
        note="Stage-2 reads ONLY v333_selected_arm.txt. No blind JSON is "
             "opened, ranked or inspected here.")
    json.dump(out, open(SEL, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    with open(ARMF, "w", encoding="utf-8") as f:
        f.write("%s %s\n" % (chosen["arm"], chosen["mode"]))
    print("CHOSEN", chosen["arm"], chosen["mode"],
          "net=%+d" % chosen["net"],
          "no_nondegrading_arm", no_nondegrading_arm)
    for x in table:
        print("  %-14s net=%+3d  D1 %+d  D2 %+d  eligible=%s" %
              (x["arm"], x["net"],
               x["per_pool"]["D1"]["delta"],
               x["per_pool"]["D2"]["delta"], x["eligible"]))
    print("wrote", SEL, "and", ARMF)


if __name__ == "__main__":
    main()
