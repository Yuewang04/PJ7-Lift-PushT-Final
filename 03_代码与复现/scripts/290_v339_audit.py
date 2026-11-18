#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""290 - v3.39 CVR ZERO-EPISODE compliance audit.  No env, no episode."""
import datetime
import glob
import hashlib
import json
import os

from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v339_audit.json")
CK = []


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def T(p):
    return open(p, encoding="utf-8").read()


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def ck(name, cond, detail=""):
    CK.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def rows(p):
    d = J(p)
    return {int(r["seed"]): r for r in d["rows"]}


def main():
    spec = J(os.path.join(PDIR, "v339_cvr_preregistration.json"))
    der = J(os.path.join(PDIR, "v339_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v339_bit_identity.json"))
    act = J(os.path.join(PDIR, "v339_activation.json"))
    sel = J(os.path.join(PDIR, "v339_dev_selection.json"))
    gate = J(os.path.join(PDIR, "v339_stage2_gate.json"))
    v = J(os.path.join(PDIR, "v339_cvr_verdict.json"))

    # ---- A. pre-registration -------------------------------------------
    body = dict(spec)
    body.pop("content_self_sha256", None)
    calc = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("prereg self-hash valid", calc == spec["content_self_sha256"], calc[:16])
    ck("frozen before ANY v339 episode or training",
       spec["frozen_before_any_v339_episode_or_training"] is True
       and spec["prior_v339_artefacts"] == 0)
    ck("analytic seed novelty clean",
       spec["seed_novelty"]["clean"] is True
       and spec["seed_novelty"]["intersection"] == []
       and spec["seed_novelty"]["n_new_seeds"] == 168)
    ck("spec mtime precedes ALL v339 evaluation JSONs",
       all(os.path.getmtime(p) > os.path.getmtime(
           os.path.join(PDIR, "v339_cvr_preregistration.json"))
           for p in glob.glob(os.path.join(PDIR, "v339_D?_*.json"))
           + glob.glob(os.path.join(PDIR, "v339_B?_*.json"))))
    ck("C1-C5 all five present",
       all(k in spec["acceptance_clauses"] for k in
           ("C1", "C2", "C3", "C4", "C5")))
    ck("highest ceiling is TIER-2 and never replaces Tier 1",
       spec["verdict_rule"]["highest_possible"]
       == "TIER-2 PROSPECTIVE SUPPORT (5/5)"
       and spec["verdict_rule"]["never_replaces_tier1"] is True)
    ck("bootstrap declared B=10000 seed=20261110",
       "B=10000" in spec["statistics"]["bootstrap"]
       and "20261110" in spec["statistics"]["bootstrap"])
    ck("DEV hard cap rule present", "dev_hard_cap" in spec["stage1_dev"])
    ck("all boolean honesty clauses True",
       all(x is True for x in spec["honesty"].values()
           if isinstance(x, bool)))

    # ---- B. mechanism orthogonality -------------------------------------
    ck("hypothesis was written BEFORE this block (report 10.36.9)",
       "10.36.9" in spec["motivation"]["source"]
       and "PRE-DEV" not in spec["motivation"]["kind"])
    ck("single load-bearing variable: ONLY t_late varies",
       all(spec["fixed_mechanism_constants"][k] == val
           for k, val in dict(cvr_gate=0.85, cvr_cf_eps=0.03,
                             cvr_budget=1, cvr_phi_deg=60.0).items())
       and [spec["arms"][m]["t_late"] for m in ("low", "mid", "high")]
       == [200, 160, 120])
    ck("counterfactual reuses frozen phi_of, no extra simulation",
       der["honesty"]["counterfactual_reuses_existing_phi_of"] is True
       and der["honesty"]["no_extra_simulation_added"] is True)
    ck("12 exact substitutions, both frozen runners unchanged",
       der["n_exact_substitutions"] == 12
       and der["gate_structure_verified"] is True
       and der["honesty"]["frozen_110_unmodified"] is True
       and der["honesty"]["frozen_242_unmodified"] is True)
    ck("derived runner sha matches file on disk",
       sha(os.path.join(SDIR, "283_pusht_cvr.py"))
       == der["derived_sha256"])
    ck("frozen 242 sha unchanged",
       sha(os.path.join(SDIR, "242_pusht_rpr.py"))
       == der["frozen_source_sha256"])
    ck("off path is bit-identical (19 fields x 8 CAL seeds)",
       bit["bit_identity"] is True and bit["mismatch_count"] == 0
       and bit["n_compared_fields"] == 19 and bit["n_pairs"] == 8)
    ck("CAL seeds permanently excluded and not used to choose an arm",
       bit["permanently_excluded"] is True
       and act["calibration_seeds"] == list(range(73000, 73008)))
    ck("three dose arms genuinely activate, not placebo",
       act["activation_is_real"] is True
       and all(act["arms"][m]["n_recoveries"] > 0
               for m in ("low", "mid", "high")))
    ck("dose ordering strictly decreasing in t_late",
       act["arms"]["low"]["t_late"] > act["arms"]["mid"]["t_late"]
       > act["arms"]["high"]["t_late"])
    ck("CAL descriptive concern published WITHOUT a rule change",
       "NO calibration-phase correction" in act[
           "descriptive_cal_observation"]["note"]
       and spec["honesty"]["no_threshold_relaxation"] is True)

    # ---- C. DEV / Stage-2 / timeline ------------------------------------
    ck("post-DEV frozen chain completed exactly once",
       os.path.isfile(os.path.join(ROOT, "logs", "v339_finish_done.txt"))
       and "rc=0" in T(os.path.join(ROOT, "logs", "v339_finish_done.txt")))
    ck("DEV selection checks all pass",
       sel["n_pass"] == sel["n_checks"] == 8)
    ck("DEV spec sha matches frozen spec",
       sel["spec_sha256"] == sha(os.path.join(
           PDIR, "v339_cvr_preregistration.json")))
    ck("Stage-2 gate all pass and no prior blind result",
       gate["n_pass"] == gate["n_checks"] and gate["blind_prior"] == 0)
    ck("Stage-2 refused any rule change after the CAL endpoint",
       any("no rule change" in x["check"] and x["ok"]
           for x in gate["checks"]))

    # Timeline: compare against the START marker FILE mtime, NOT the
    # second-truncated `date -Is` text (v3.38 instrument defect, §10.37.7).
    start_p = os.path.join(ROOT, "logs", "v339_blind_start.txt")
    ck("independent blind START timestamp exists", os.path.isfile(start_p))
    if os.path.isfile(start_p):
        t_text = datetime.datetime.fromisoformat(
            T(start_p).strip()).timestamp()
        t_start = os.path.getmtime(start_p)
        ck("blind START text agrees with marker creation instant within 1 s",
           abs(t_start - t_text) < 1.0,
           "text %.3f / mtime %.3f" % (t_text, t_start))
        producers = ["v339_cvr_preregistration.json",
                     "v339_runner_derivation.json",
                     "v339_bit_identity.json", "v339_activation.json",
                     "v339_dev_selection.json", "v339_selected_arm.txt",
                     "v339_stage2_gate.json"]
        late = [(f, round(os.path.getmtime(os.path.join(PDIR, f))
                          - t_start, 3)) for f in producers
                if os.path.getmtime(os.path.join(PDIR, f)) >= t_start]
        ck("ALL producer certificates predate the blind START",
           not late, late[:4])
        bjsons = sorted(glob.glob(os.path.join(PDIR, "v339_B?_*.json")))
        ck("all 4 blind results postdate the blind START",
           len(bjsons) == 4
           and all(os.path.getmtime(p) > t_start for p in bjsons),
           len(bjsons))

    # ---- D. DEV arm selection recomputed from RAW DEV JSONs -------------
    arm_order = ["CVR_LOW", "CVR_MID", "CVR_HIGH"]
    dev_net = {}
    for arm in arm_order:
        n = 0
        for pool in ("D1", "D2"):
            o = rows(os.path.join(PDIR, "v339_%s_OFF_110.json" % pool))
            a = rows(os.path.join(PDIR, "v339_%s_%s.json" % (pool, arm)))
            n += (sum(1 for s in o
                      if a[s]["success"] and not o[s]["success"])
                  - sum(1 for s in o
                        if o[s]["success"] and not a[s]["success"]))
        dev_net[arm] = n
    best = sorted(dev_net,
                  key=lambda x: (-dev_net[x], arm_order.index(x)))[0]
    ck("DEV arm selection independently recomputed from raw DEV JSONs",
       sel["chosen_arm"] == best and sel["chosen_net"] == dev_net[best],
       "%s -> %s" % (dev_net, best))

    D1, D2 = list(range(74000, 74040)), list(range(75000, 75040))
    B1, B2 = list(range(76000, 76040)), list(range(77000, 77040))
    off, cvr = {}, {}
    for pl, ss in (("B1", B1), ("B2", B2)):
        o = rows(os.path.join(PDIR, "v339_%s_OFF_110.json" % pl))
        a = rows(os.path.join(PDIR, "v339_%s_CVR.json" % pl))
        ck("blind %s has exactly 40 paired fresh seeds" % pl,
           set(o) == set(a) == set(ss))
        off.update(o)
        cvr.update(a)
    ck("blind seed pools disjoint from DEV / CAL",
       not (set(off) & set(D1 + D2 + list(range(73000, 73008)))))
    ok = sum(bool(r["success"]) for r in off.values())
    ak = sum(bool(r["success"]) for r in cvr.values())
    g = [s for s in off if cvr[s]["success"] and not off[s]["success"]]
    l = [s for s in off if off[s]["success"] and not cvr[s]["success"]]
    p_mc = float(min(1.0, 2 * binom.cdf(min(len(g), len(l)),
                                        len(g) + len(l), 0.5))) \
        if g or l else 1.0
    ck("verdict blind counts recomputed from raw JSON",
       v["blind"]["off"] == ok and v["blind"]["cvr"] == ak)
    ck("verdict gained/lost/net recomputed",
       v["blind"]["gained"] == len(g) and v["blind"]["lost"] == len(l)
       and v["blind"]["net"] == len(g) - len(l))
    ck("McNemar exact two-sided recomputed",
       abs(v["blind"]["mcnemar_exact_two_sided"] - p_mc) < 1e-9)
    ck("verdict clauses match blind per-pool deltas",
       v["blind"]["clauses"]["C2"] ==
       all(x["delta"] >= 0 for x in v["blind"]["per_pool"].values())
       and v["blind"]["clauses"]["C5"] ==
       all(x["official_delta"] >= 0
           for x in v["blind"]["per_pool"].values()))
    ck("verdict is TIER-2 only if 5/5 and no hard cap",
       not (v["verdict"].startswith("TIER-2") and
            (v["blind"]["n_pass_5"] != 5 or v["dev_hard_cap_active"])))
    ck("history block untouched in verdict",
       v["unchanged"]["deployable_estimate"].startswith("45/60 = 75%")
       and "p=0.012939" in v["unchanged"]["tier1_seventh_block"])
    ck("negative / boundary result published as-is",
       v["honesty"]["negative_results_published"] is True
       and v["honesty"]["no_number_or_tier_changed"] is True)
    ck("exactly one blind measurement, no optional stopping",
       v["honesty"]["blind_measured_exactly_once"] is True
       and v["honesty"]["no_optional_stopping"] is True)
    ck("no calibration-set tuning",
       v["honesty"]["no_calibration_set_tuning"] is True
       and v["honesty"]["cal_concern_disclosed_without_rule_change"] is True)

    # ---- E. documentation ----------------------------------------------
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report has §10.38 with 8 subsections",
       all("### 10.38.%d" % i in rep for i in range(1, 9)))
    ck("report quotes the final verdict", v["verdict"] in rep)
    ck("report discloses the §10.36.9 prior hypothesis",
       "10.36.9" in rep and "52" in rep)
    ck("report discloses the CAL concern without a rule change",
       "不做任何校准期修正" in rep or "未改任何规则" in rep)
    ck("report quotes selected arm", v["selected_arm"] in rep)
    ck("status has §17", "## 17. v3.39 CVR" in sta)
    ck("status §0 answers the completion question",
       "## 0. 一句话速答" in sta and "4/4" in sta)
    ck("report §10.21 explains the narrative confusion",
       "补：为什么读完全文仍容易觉得" in rep)
    ck("README has v3.39 bullet", "- v3.39 新增" in rdm)
    con = T(os.path.join(RDIR, "CONTRIBUTION.md"))
    chk = T(os.path.join(RDIR, "SUBMISSION_CHECKLIST.md"))
    ck("CONTRIBUTION append-only current-version consistency note present",
       "## 版本一致性说明（v3.39 追加" in con
       and "50 页" in con and "（待填）" in con)
    ck("SUBMISSION_CHECKLIST R22 current self-check present",
       "## 追加项 R22 · v3.39 CVR" in chk
       and v["verdict"] in chk
       and "不以流程完成冒充效果提升" in chk)
    ck("118 expects 50 pages",
       "EXPECTED_SLIDES = 50" in T(os.path.join(SDIR, "118_final_audit.py")))
    ck("archive docstring says 50-page deck and includes CVR",
       all("50-page deck" in T(p) and "ASR/PAM/RPR/PCD/CVR)" in T(p)
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))
    ck("both archive copies byte-identical",
       T(os.path.join(ROOT, "make_v321_archive.py"))
       == T(os.path.join(SDIR, "make_v321_archive.py")))
    ck("archive declares V339_KEYS and v339 log glob",
       "V339_KEYS" in T(os.path.join(ROOT, "make_v321_archive.py"))
       and 'logs/v339_*.log' in T(os.path.join(ROOT,
                                               "make_v321_archive.py")))

    n_pass = sum(c["ok"] for c in CK)
    out = dict(kind="V339 AUDIT", script="scripts/290_v339_audit.py",
               episodes_run_by_this_script=0,
               n_checks=len(CK), n_pass=n_pass,
               passed=(n_pass == len(CK)),
               verdict=v["verdict"], checks=CK)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("V339 AUDIT %d / %d pass" % (n_pass, len(CK)))
    for c in CK:
        if not c["ok"]:
            print("  FAIL", c["check"], c["detail"])
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
