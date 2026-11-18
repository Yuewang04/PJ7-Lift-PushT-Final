#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""193 - v3.33 JCAP ZERO-episode compliance audit.

Verifies the whole evidence chain: zero-episode declarations, frozen spec
hash, parsed seed novelty, runner provenance + bit identity, offline
diagnosis source evidence, log mtime ordering, 8 DEV arms, frozen selection
rule, 4 blind arms, recomputed statistics, C1-C4, DEV hard cap, the MANDATORY
official_success safety endpoint, mechanism read-outs, mandatory publication,
unchanged historical numbers, report/status/README, figure DPI, 44-page deck,
audit constant, archive docstring and root/scripts byte identity.
"""
import datetime
import glob
import hashlib
import json
import math
import os
import re
import zipfile

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "05_report")
LOGD = os.path.join(ROOT, "logs")
OUT = os.path.join(PDIR, "v333_audit.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append(dict(name=name, ok=bool(cond), detail=str(detail)[:300]))


def J(rel):
    return json.load(open(os.path.join(ROOT, rel), encoding="utf-8"))


def T(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, ctr - half), 6),
            round(min(1.0, ctr + half), 6)]


def mcnemar(a, b):
    n = a + b
    return 1.0 if n == 0 else float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def bootstrap(d1, d2, B=10000, seed=20261107):
    rng = np.random.default_rng(seed)
    m = np.empty(B)
    for i in range(B):
        m[i] = np.concatenate((d1[rng.integers(0, len(d1), len(d1))],
                               d2[rng.integers(0, len(d2), len(d2))])).mean()
    return [float(x) for x in np.percentile(m, [2.5, 97.5])]


def load_rel(rel):
    if os.path.exists(os.path.join(ROOT, rel)):
        return J(rel)
    return J(os.path.join("06_pusht", os.path.basename(rel)))


def main():
    spec = J("06_pusht/v333_jcap_preregistration.json")
    dg = J("06_pusht/v333_overshoot_diagnosis.json")
    der = J("06_pusht/v333_runner_derivation.json")
    bit = J("06_pusht/v333_bit_identity.json")
    sel = J("06_pusht/v333_dev_selection.json")
    v = J("06_pusht/v333_jcap_verdict.json")
    armf = T("06_pusht/v333_selected_arm.txt").strip().split()

    # ---------------- zero-episode declarations -------------------------
    ck("diagnosis declares 0 episodes",
       dg["episodes_run_by_this_script"] == 0)
    ck("derivation declares 0 episodes",
       der["episodes_run_by_this_script"] == 0)
    ck("spec declares 0 episodes and 0 prior results",
       spec["declarer"]["episodes_run_by_this_script"] == 0
       and spec["prior_v333_evaluation_results"] == 0
       and spec["frozen_before_any_evaluation_episode"] is True)
    ck("selection declares 0 episodes",
       sel["episodes_run_by_this_script"] == 0)
    ck("verdict declares 0 episodes",
       v["episodes_run_by_this_script"] == 0)
    ck("verdict kind is ZERO-EPISODE",
       "ZERO-EPISODE" in v["kind"])
    ck("no privileged state / training / labels anywhere",
       all(spec["runner"][k] is True for k in
           ("no_privileged_state", "no_training", "no_reward_label",
            "no_new_observation_channel", "judge_unchanged",
            "evaluator_unchanged")))

    # ---------------- frozen spec hash ----------------------------------
    body = dict(spec)
    s = body.pop("spec_sha256", None)
    r = hashlib.sha256(json.dumps(body, sort_keys=True,
                                  ensure_ascii=False).encode(
                                      "utf-8")).hexdigest()
    ck("spec self-hash matches content", s == r, s)
    ck("verdict.spec_sha256 == file sha",
       v["spec_sha256"] == sha("06_pusht/v333_jcap_preregistration.json"))
    ck("verdict.selection_sha256 == file sha",
       v["selection_sha256"] == sha("06_pusht/v333_dev_selection.json"))
    ck("verdict.runner_sha256 == derived runner sha",
       v["runner_sha256"] == sha("scripts/185_pusht_jcap.py"))
    nv = spec["seed_novelty"]
    ck("parsed seed novelty is clean",
       nv["clean"] and nv["overlap"] == []
       and nv["n_files_scanned"] >= 500
       and nv["n_historical_declared_seeds"] >= 1000,
       "files=%d hist=%d new=%d" %
       (nv["n_files_scanned"], nv["n_historical_declared_seeds"],
        nv["n_new_seeds"]))
    ck("calibration seeds blocked from evaluation",
       spec["blocked_from_evaluation"] == list(range(42000, 42004))
       and spec["calibration_episodes_before_freeze"] == 15)
    ck("spec supersedes disclosed before any evaluation episode",
       "RE-FROZEN BEFORE ANY evaluation" in spec["spec_supersedes"])

    # ---------------- runner provenance + bit identity -------------------
    ck("frozen 110 sha unchanged",
       der["frozen_sha256"] == sha("scripts/110_pusht_lbx.py")
       == "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("derived sha matches actual file",
       der["derived_sha256"] == sha("scripts/185_pusht_jcap.py"))
    ck("spec runner hashes match certificate",
       spec["runner"]["derived_sha256"] == der["derived_sha256"]
       and spec["runner"]["frozen_source_sha256"] == der["frozen_sha256"])
    ck("9 exact substitutions", der["n_substitutions"] == 9)
    ck("mode=off control path declared byte-identical",
       "byte-identical" in der["mode_off_control_path"])
    ck("bit identity certificate true on 4 blocked seeds",
       bit["bit_identity"] is True
       and bit["seeds"] == list(range(42000, 42004))
       and bit["permanently_excluded_from_all_v333_evaluation"] is True
       and all(x["bit_identical"] for x in bit["per_seed"]))
    smoke_a = load_rel("06_pusht/v333_smoke_off110.json")
    smoke_b = load_rel("06_pusht/v333_smoke_jcapoff.json")
    strip = lambda x: {k: y for k, y in x.items() if k != "jcap"}
    ck("smoke rows byte-identical except jcap metadata",
       [strip(x) for x in smoke_a["rows"]] ==
       [strip(x) for x in smoke_b["rows"]])

    # ---------------- offline diagnosis ---------------------------------
    se = dg["environment_termination"]["source_evidence"]
    ck("env source read as TEXT, not via a missing import",
       se.get("read_as_text") is True and "error" not in se)
    ck("three exact environment source lines recorded",
       all(k in se for k in (
           'self\\.success_threshold\\s*=\\s*([0-9.]+)',
           'reward\\s*=\\s*np\\.clip\\([^\\n]+',
           'terminated\\s*=\\s*is_success\\s*=\\s*coverage\\s*>\\s*'
           'self\\.success_threshold'))
       and se["read_as_text"] is True)
    ck("diagnosis aggregates match frozen curves",
       dg["aggregates"]["n_episodes"] == 480
       and dg["aggregates"]["n_official_true_success_false"] == 13
       and dg["aggregates"]["n_successes_total"] == 361)
    ck("interpretive caveat and judge pathology note present",
       "METRIC" in dg["interpretive_caveat"]
       and "unaffected" in dg["judge_pathology_note"])
    ck("v3.32 interpretation correction disclosed, numbers untouched",
       "NOT changed" in dg["correction_to_v332_interpretation"])
    ck("diagnosis source evidence hash in verdict",
       v["judge_pathology"]["diagnosis_sha256"] ==
       sha("06_pusht/v333_overshoot_diagnosis.json"))

    # ---------------- log mtime ordering --------------------------------
    def mt(rel):
        p = os.path.join(ROOT, rel)
        return os.path.getmtime(p) if os.path.exists(p) else None
    t_spec = mt("06_pusht/v333_jcap_preregistration.json")
    t_dev = mt("logs/v333_dev_run.log")
    t_dev_done = mt("logs/v333_dev_done.txt")
    t_sel = mt("06_pusht/v333_dev_selection.json")
    t_blind = mt("logs/v333_blind_run.log")
    t_blind_done = mt("logs/v333_blind_done.txt")
    ck("spec frozen BEFORE DEV run log",
       t_spec is not None and t_dev is not None and t_spec < t_dev,
       "spec=%.0f dev=%.0f" % (t_spec or 0, t_dev or 0))
    ck("DEV log before DEV done marker",
       t_dev is not None and t_dev_done is not None and t_dev <= t_dev_done)
    ck("DEV done before selection",
       t_dev_done is not None and t_sel is not None
       and t_dev_done <= t_sel)
    ck("selection before BLIND run log",
       t_sel is not None and t_blind is not None and t_sel < t_blind)
    ck("blind done marker exists",
       t_blind_done is not None and t_blind is not None
       and t_blind <= t_blind_done)
    devlog = T("logs/v333_dev_run.log")
    blindlog = T("logs/v333_blind_run.log")
    ck("DEV log contains CHECK_OK and 8 arms",
       "CHECK_OK" in devlog and "launching 8 DEV arms" in devlog
       and "dev_json_files 8" in devlog)
    ck("blind log reads the single frozen arm",
       ("selected_arm  %s" % sel["chosen_arm"]) in blindlog
       and ("selected_mode %s" % sel["chosen_mode"]) in blindlog)

    # ---------------- DEV arms ------------------------------------------
    pools = {"D1": list(range(43000, 43040)),
             "D2": list(range(44000, 44040))}
    mode_of = {"JCAP_TERM": "term", "JCAP_COMPILE": "compile",
               "JCAP_EARLY": "early"}
    dev_n = 0
    dev_ok = True
    for pool, seeds in pools.items():
        for arm in ["OFF_110", "JCAP_TERM", "JCAP_COMPILE", "JCAP_EARLY"]:
            rel = "06_pusht/v333_%s_%s.json" % (pool, arm)
            if not os.path.exists(os.path.join(ROOT, rel)):
                dev_ok = False
                continue
            d = J(rel)
            rows = d["rows"]
            ok = (len(rows) == 40
                  and [int(x["seed"]) for x in rows] == seeds
                  and (d["version"] == "v3.21" if arm == "OFF_110"
                       else d["version"] == "v3.33"
                       and d["jcap"]["mode"] == mode_of[arm]))
            dev_ok = dev_ok and bool(ok)
            dev_n += 1
    ck("8 DEV arms, 40 rows, exact seed sets and modes",
       dev_n == 8 and dev_ok, "n=%d" % dev_n)
    ck("calibration artefacts exist and did not enter DEV",
       all(os.path.exists(os.path.join(PDIR, "v333_sanity_%s.json" % m))
           for m in ("term", "compile", "early"))
       and os.path.exists(os.path.join(PDIR, "v333_sanity_compile4.json"))
       and "calibration_artefacts_ok 4/4" in devlog)

    # ---------------- selection -----------------------------------------
    ck("selection rule frozen and single arm chosen",
       sel["chosen_arm"] in mode_of
       and sel["chosen_mode"] == mode_of[sel["chosen_arm"]]
       and "no_outcome_peeking" in str(sel["selection_rule"]))
    ck("selected arm file agrees with selection",
       armf == [sel["chosen_arm"], sel["chosen_mode"]], armf)
    ck("hard cap consistent with no-nondegrading flag",
       sel["blind_verdict_hard_capped"] == sel["no_nondegrading_arm"]
       and v["hard_cap_active"] == sel["no_nondegrading_arm"])
    ck("verdict selected arm/mode matches selection",
       v["selected_arm"] == sel["chosen_arm"]
       and v["selected_mode"] == sel["chosen_mode"])

    # ---------------- blind arms ----------------------------------------
    bpools = {"B1": list(range(45000, 45040)),
              "B2": list(range(46000, 46040))}
    D = {}
    blind_ok = True
    for pool, seeds in bpools.items():
        for key, rel in (
                ("OFF", "06_pusht/v333_%s_OFF_110.json" % pool),
                ("JCAP", "06_pusht/v333_%s_JCAP.json" % pool)):
            d = J(rel)
            D[pool + "_" + key] = d
            rows = d["rows"]
            ok = (len(rows) == 40
                  and sorted(int(x["seed"]) for x in rows) == seeds
                  and (d["version"] == "v3.21" if key == "OFF"
                       else d["version"] == "v3.33"
                       and d["jcap"]["mode"] == sel["chosen_mode"]))
            blind_ok = blind_ok and bool(ok)
    ck("4 blind arms, 40 rows, exact seed sets, frozen mode",
       blind_ok and set(D) == {"B1_OFF", "B1_JCAP",
                               "B2_OFF", "B2_JCAP"})
    ck("blind seed blocks are disjoint from DEV/calibration",
       set(bpools["B1"]).isdisjoint(pools["D1"])
       and set(bpools["B2"]).isdisjoint(pools["D2"]))

    # ---------------- recomputed statistics -----------------------------
    gained, lost, d1, d2 = [], [], [], []
    for pool in ("B1", "B2"):
        bo = {int(r["seed"]): bool(r["success"])
              for r in D[pool + "_OFF"]["rows"]}
        bj = {int(r["seed"]): bool(r["success"])
              for r in D[pool + "_JCAP"]["rows"]}
        assert set(bo) == set(bj)
        for sd in sorted(bo):
            if bj[sd] and not bo[sd]:
                gained.append(sd)
            elif bo[sd] and not bj[sd]:
                lost.append(sd)
            (d1 if pool == "B1" else d2).append(int(bj[sd]) - int(bo[sd]))
    off_k = sum(1 for p in ("B1", "B2")
                for r in D[p + "_OFF"]["rows"] if r["success"])
    jc_k = sum(1 for p in ("B1", "B2")
               for r in D[p + "_JCAP"]["rows"] if r["success"])
    pmc = mcnemar(len(gained), len(lost))
    ci = bootstrap(np.asarray(d1, float), np.asarray(d2, float))
    P = v["confirmatory_pooled"]
    ck("pooled counts recompute", P["off_n_success"] == off_k
       and P["jcap_n_success"] == jc_k
       and P["n_gained"] == len(gained) and P["n_lost"] == len(lost)
       and P["net"] == len(gained) - len(lost))
    ck("McNemar exact two-sided recomputes",
       abs(P["mcnemar_exact_p"] - pmc) < 1e-7,
       "%.8f vs %.8f" % (P["mcnemar_exact_p"], pmc))
    ck("stratified paired bootstrap CI recomputes",
       all(abs(a - b) < 1e-9 for a, b in
           zip(P["stratified_paired_bootstrap"]["ci95"], ci)), ci)
    ck("Wilson intervals recompute",
       P["off_wilson95"] == wilson(off_k, 80)
       and P["jcap_wilson95"] == wilson(jc_k, 80))
    C = v["criteria"]
    c1 = jc_k >= off_k + 4
    c2 = all(sum(1 for r in D[p + "_JCAP"]["rows"] if r["success"]) >=
             sum(1 for r in D[p + "_OFF"]["rows"] if r["success"])
             for p in ("B1", "B2"))
    c3 = (len(gained) - len(lost)) >= 4 and pmc < 0.05
    c4 = ci[0] > 0
    ck("C1-C4 recompute from frozen bits",
       [C[k]["pass"] for k in ("C1", "C2", "C3", "C4")]
       == [bool(c1), bool(c2), bool(c3), bool(c4)])
    ck("n_pass consistent", v["n_pass"] == int(c1 + c2 + c3 + c4),
       v["n_pass"])

    # ---------------- MANDATORY official_success safety endpoint --------
    S = v["safety_endpoint"]
    off_o, jc_o = {}, {}
    for p in ("B1", "B2"):
        off_o[p] = sum(1 for r in D[p + "_OFF"]["rows"]
                       if r["official_success"])
        jc_o[p] = sum(1 for r in D[p + "_JCAP"]["rows"]
                      if r["official_success"])
    ck("official_success per pool recomputes",
       all(S["per_pool"][p]["off"] == off_o[p]
           and S["per_pool"][p]["jcap"] == jc_o[p] for p in ("B1", "B2")))
    degraded = [p for p in ("B1", "B2") if jc_o[p] < off_o[p]]
    ck("safety guardrail rule frozen in spec and verdict",
       "TIER-3 METRIC ARTIFACT ONLY" in
       spec["design"]["safety_endpoint"]["rule"]
       and "TIER-3 METRIC ARTIFACT ONLY" in S["rule"])
    ck("metric artefact cap logically consistent",
       S["metric_artifact_cap_active"] ==
       bool(jc_k > off_k and len(degraded) > 0)
       and S["degraded_pools"] == degraded
       and S["primary_improved"] == bool(jc_k > off_k))
    ck("verdict honours the metric artefact cap",
       (not S["metric_artifact_cap_active"])
       or v["verdict"].startswith("TIER-3 METRIC ARTIFACT ONLY"))
    ck("safety endpoint cannot rescue and never upgrades a Tier",
       "cannot rescue" in S["status"]
       and spec["design"]["safety_endpoint"]["cannot_rescue_primary"] is True)

    # ---------------- mechanism evidence --------------------------------
    keys = ["plans", "triggered", "term_trigger", "near_band_trigger",
            "judge_already_satisfied", "projected", "infeasible",
            "substituted_steps"]
    tot = {k: 0 for k in keys}
    for p in ("B1", "B2"):
        for r in D[p + "_JCAP"]["rows"]:
            j = r.get("jcap") or {}
            for k in keys:
                tot[k] += int(j.get(k, 0))
    M = v["mechanism_evidence"]["pooled_jcap_counters"]
    ck("pooled JCAP counters recompute from blind rows",
       all(M[k] == tot[k] for k in keys), tot)
    ck("zero-trigger negative is explicitly publishable",
       "zero" in v["mechanism_evidence"]["note"].lower()
       and "publishable" in v["mechanism_evidence"]["note"])
    ck("descriptive mechanism evidence cannot rescue",
       "NEVER rescue" in v["mechanism_evidence"]["note"])
    F = v["mechanism_evidence"].get("fidelity_conclusion", {})
    ck("model-fidelity conclusion frozen in verdict",
       "MODEL FIDELITY" in F.get("consequence", "")
       and "term_trigger = 0" in F.get("observation", ""))
    ck("DEV tie-break rule explicitly NOT amended after seeing counters",
       "NOT amended" in F.get("rule_integrity", "")
       and "outcome-informed" in F.get("rule_integrity", "")
       and sel["chosen_arm"] == "JCAP_TERM")
    ck("report states the placebo nature and the refusal to re-select",
       "空白对照" in T("05_report/PJ7_FINAL_REPORT_v321.md")
       and "刻意没有" in T("05_report/PJ7_FINAL_REPORT_v321.md"))

    # ---------------- secondary / external ------------------------------
    SEC = v["secondary_endpoint"]
    for p in ("B1", "B2"):
        mo = float(np.mean([r["max_coverage"]
                            for r in D[p + "_OFF"]["rows"]]))
        mj = float(np.mean([r["max_coverage"]
                            for r in D[p + "_JCAP"]["rows"]]))
        ck("secondary endpoint %s recomputes" % p,
           abs(SEC[p]["off"] - round(mo, 4)) < 1e-6
           and abs(SEC[p]["jcap"] - round(mj, 4)) < 1e-6)
    R = v["external_replication"]
    ck("external OFF replication recomputes",
       R["n"] == 80 and R["n_success"] == off_k
       and R["wilson95"] == wilson(off_k, 80))
    ck("secondary endpoints never change a Tier",
       "CANNOT rescue" in SEC["status"]
       and "NEVER changes any Tier" in R["status"])

    # ---------------- mandatory publication / unchanged history ---------
    pub = spec["design"]["publication"]
    ck("mandatory publication of negative results",
       all(pub[k] is True for k in
           ("mandatory", "negative_results_published",
            "no_optional_stopping", "no_confirmation_set_tuning",
            "no_replacing_primary_numbers",
            "primary_confirmation_block_untouched",
            "metric_gaming_disclosure_mandatory")))
    h = v["historical_results_untouched"]
    ck("historical headline numbers unchanged in verdict",
       "17/20" in h["seventh_block"] and "7/20" in h["seventh_block"]
       and "45/60" in h["v328_pooled"]
       and all(h[k].startswith("TIER-3") for k in
               ("v329", "v330", "v331", "v332")))
    rep = T("05_report/PJ7_FINAL_REPORT_v321.md")
    ck("report still carries the original Tier 1 numbers",
       "17/20" in rep and "7/20" in rep and "0.012939" in rep
       and "45/60" in rep)
    ck("what_this_changes says nothing in the headline effect",
       "NOTHING in the headline" in v["what_this_changes"])

    # ---------------- report / status / README --------------------------
    ck("report section 10.32 present",
       "## 10.32 v3.33 JCAP" in rep)
    ck("report corrects 10.31.8 in place",
       "[v3.33 更正]" in rep and "终止边界冲突" in rep)
    ck("report contains the honesty / metric-gaming boundary",
       "指标对齐" in rep and "TIER-3 METRIC ARTIFACT ONLY" in rep
       and "绝不能写成" in rep)
    ck("report contains comparability warning and source reference",
       "指标可比性警告" in rep and "gym-pusht 环境终止判据" in rep)
    ck("report overview updated to 10.32",
       "§10.18–§10.32 为准" in rep)
    ck("report protocol deviations disclosed verbatim",
       "ModuleNotFoundError" in rep and "重冻" in rep
       and "42000..42003" in rep)
    st = T("05_report/FINAL_STATUS_v321.md")
    ck("status section 11 present", "## 11. v3.33 JCAP" in st)
    rd = T("05_report/README_v3.md")
    ck("README v3.33 present", "- v3.33 新增" in rd)

    # ---------------- figure DPI + deck ---------------------------------
    try:
        from PIL import Image
        for f in ("fig_v3_v333_jcap.png", "ppt_jcap.png"):
            im = Image.open(os.path.join(RDIR, f))
            dpi = im.info.get("dpi", (0, 0))
            ck("300 DPI %s" % f,
               abs(float(dpi[0]) - 300) < 1.0 and im.size[0] >= 3000,
               "%s dpi=%s" % (im.size, dpi))
    except Exception as e:
        ck("300 DPI figures readable", False, repr(e))
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    try:
        z = zipfile.ZipFile(deck)
        slides = [n for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        ck("deck is 44 pages", len(slides) == 44, len(slides))
        stale = []
        for n in slides:
            x = z.read(n).decode("utf-8", "ignore")
            for t in re.findall(r"<a:t>([^<]*)</a:t>", x):
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", t.strip()):
                    den = int(t.strip().split("/")[-1].strip())
                    if den >= 30 and den != 44:
                        stale.append((n, t.strip()))
        ck("all footer denominators are /44", not stale, stale[:5])
    except Exception as e:
        ck("deck readable", False, repr(e))
    ck("118 audit constant is 44",
       "EXPECTED_SLIDES = 44" in T("scripts/118_final_audit.py"))
    arch = T("make_v321_archive.py")
    ck("archive docstring mentions JCAP and 44-page deck",
       "TIP/JCAP)" in arch and "the 44-page deck" in arch
       and "v333_selected_arm.txt" in arch)
    ck("root and scripts archive copies byte-identical",
       sha("make_v321_archive.py") ==
       sha("scripts/make_v321_archive.py"))
    ck("v333 log globs present in archive PATS",
       '"logs/v333_' in arch)

    n_pass = sum(1 for c in CHECKS if c["ok"])
    result = dict(
        version="v3.33", script="scripts/193_v333_audit.py",
        kind="ZERO-EPISODE COMPLIANCE AUDIT",
        episodes_run_by_this_script=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        n_checks=len(CHECKS), n_pass=n_pass,
        n_fail=len(CHECKS) - n_pass,
        checks=CHECKS,
        spec_sha256=sha("06_pusht/v333_jcap_preregistration.json"),
        verdict_sha256=sha("06_pusht/v333_jcap_verdict.json"),
        verdict=v["verdict"], n_hard_clauses_pass=v["n_pass"],
        metric_artifact_cap_active=S["metric_artifact_cap_active"])
    json.dump(result, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("V333 AUDIT %d / %d pass" % (n_pass, len(CHECKS)))
    for c in CHECKS:
        if not c["ok"]:
            print("  FAIL:", c["name"], "|", c["detail"])
    return 0 if n_pass == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
