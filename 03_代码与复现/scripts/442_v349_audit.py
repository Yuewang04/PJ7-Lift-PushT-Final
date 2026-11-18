#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""442 - v3.49 independent full-chain audit.  ZERO episodes.

Includes a FIFTH independent recomputation: re-read the 16 raw blind shard
files and recompute G/L/success/delta/p/CI from scratch, then require a
bit-for-bit match with the published verdict.  Also checks the certificate
chain, literature / bearing / preregistration / runner / PROBE / gate /
prediction / meta / verdict / figures / docs / deck / archive, and the two
narrative red lines (significant WORSENING is never an improvement; a wrong
pre-blind prediction is published).

Spin detection is LINE-LEVEL: a quoted "banned wording" inventory line is
skipped explicitly, and the v3.49-authored sections are separately checked
with a context-free (stricter) rule.  This incorporates the v3.48 420 fix.
"""
import os
import re
import json
import glob
import math
import hashlib
import datetime
from math import comb
from scipy.stats import beta, binomtest
from scipy.special import betainc
from scipy.optimize import brentq

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v349_audit.json")

CORES = [
    "v349_literature_certificate.json",
    "v349_bearing_diagnosis.json",
    "v349_orthogonality_certificate.json",
    "v349_ibc_preregistration.json",
    "v349_runner_derivation.json",
    "v349_probe_verdict.json",
    "v349_bit_identity_check.json",
    "v349_stage2_gate.json",
    "v349_prediction.json",
    "v349_meta_history.json",
    "v349_blind_started.json",
    "v349_dev_descriptive.json",
    "v349_verdict.json",
    "v349_meta_final.json",
    "v349_finalize.json",
]
FIGS = ["fig_v3_v349_ibc.png", "fig_v3_v349_meta.png",
        "ppt_v349a.png", "ppt_v349b.png"]
SPIN = ["结果为正向", "有净收益", "有效提升", "成功提分",
        "实现提分", "显著提分", "净收益只说明", "在全新 seed 上有净收益"]
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def has_spin(t):
    """Line-level: compliance-inventory lines are skipped explicitly."""
    NEG = ("≠", "不等于", "不是", "没有", "不代表", "不写成", "非")
    for line in t.splitlines():
        if any(k in line for k in ("一律不使用", "禁用措辞", "禁止使用",
                                   "等粉饰措辞")):
            continue
        for s in SPIN:
            if s in line and not any(k in line for k in NEG):
                return True
    return False


def strict_spin(t):
    """Context-free: ANY spin phrase anywhere in a v3.49-authored section."""
    return any(s in t for s in SPIN)


def exact_p(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    probs = [comb(n, i) * (0.5 ** n) for i in range(n + 1)]
    pk = probs[k]
    return min(1.0, sum(x for x in probs if x <= pk + 1e-15))


def cp_audit(g, l, alpha=0.05):
    """Fifth implementation: betainc root finding, independent of beta.ppf."""
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(brentq(
        lambda x: betainc(g, n - g + 1, x) - alpha / 2.0, 0.0, 1.0,
        xtol=1e-14))
    hi = 1.0 if l == 0 else float(brentq(
        lambda x: betainc(g + 1, l, x) - (1 - alpha / 2.0), 0.0, 1.0,
        xtol=1e-14))
    return lo, hi


def section(t, marker):
    i = t.find(marker)
    return t[i:] if i >= 0 else ""


def main():
    assert not os.path.isfile(OUT), "audit already written"
    checks = []

    def ck(name, cond):
        checks.append(dict(check=name, passed=bool(cond)))

    # ---- 1. zero-episode certificate chain ------------------------------
    for f in CORES:
        p = os.path.join(PDIR, f)
        ck("certificate exists: " + f, os.path.isfile(p))
        if os.path.isfile(p):
            d = json.load(open(p, encoding="utf-8"))
            ck("zero episodes: " + f,
               d.get("episodes_run",
                     d.get("episodes_run_by_this_script", 0)) == 0)

    V, M, LIT = J("v349_verdict.json"), J("v349_meta_final.json"), J(
        "v349_literature_certificate.json")
    DIA, ORTH = J("v349_bearing_diagnosis.json"), J(
        "v349_orthogonality_certificate.json")
    SPEC, PRED = J("v349_ibc_preregistration.json"), J("v349_prediction.json")
    GATE, DEV = J("v349_stage2_gate.json"), J("v349_dev_descriptive.json")
    PROBE, BIT = J("v349_probe_verdict.json"), J(
        "v349_bit_identity_check.json")
    DER, MARK, HIST = J("v349_runner_derivation.json"), J(
        "v349_blind_started.json"), J("v349_meta_history.json")
    FIN = J("v349_finalize.json")
    pr, cr = V["primary"], V["criteria"]

    # ---- 2. literature / attribution ------------------------------------
    sd = LIT["search_disclosure"]
    ck("second survey >= 8 searches", sd["n_searches"] >= 8)
    ck("second survey >= 12 sources", sd["n_sources_recorded"] >= 12)
    ck("full-text fetches >= 3", len(sd["full_text_fetches"]) >= 3)
    ck("no retraining / no privileged state",
       LIT["requires_retraining"] is False
       and LIT["privileged_state"] is False)
    ck("no hyperparameter fitted from outcome",
       LIT["new_hyperparameters_fitted_from_any_outcome"] == 0)
    ck("v3.48 literature omission disclosed",
       "MISSED" in sd["v348_survey_limitation_disclosed"])
    ck("non-peer-reviewed source flagged",
       "GATE-EMPIRICAL" in
       LIT["compliance"]["non_peer_reviewed_sources_flagged"])
    ck("first attribution round", "FIRST" in LIT["attribution"]["round_type"])
    ck("two falsifiable attribution branches",
       "H_A_selectivity" in
       LIT["attribution"]["falsifiable_predictions_frozen_before_blind"]
       and "H_B_signal" in
       LIT["attribution"]["falsifiable_predictions_frozen_before_blind"])
    ck("DCDP re-adjudicated as not portable",
       "DCDP-REVISITED" in LIT["rejected_ids"])
    ck("PACE not transplanted (demo-calibrated threshold)",
       "PACE" in LIT["rejected_ids"])

    # ---- 3. bearing / orthogonality -------------------------------------
    ck("third bearing surface", DIA["bearing_surface_this_round"] ==
       "INTERVENTION_SELECTIVITY")
    ck("zero prior selectivity implementations",
       DIA["prior_intervention_selectivity_hits"] == [])
    ck("derived exec lines identical",
       DIA["derived_execution_lines_identical"] is True)
    ck("v3.48 density read-only > 0.5",
       DIA["v348_published_verdict_read_only"]["intervention_density"] > 0.5)
    ck("orthogonal", ORTH["orthogonal"] is True)
    ck("26 / 1 / 1 round ledger",
       ORTH["n_planning_rounds"] == 26
       and ORTH["n_action_value_rounds"] == 1
       and ORTH["n_selectivity_rounds"] == 1)

    # ---- 4. preregistration / constants ---------------------------------
    ck("prereg zero episodes", SPEC["episodes_run"] == 0)
    ck("210 new seeds / TRAIN 0 / 80 pairs",
       SPEC["n_new_seeds"] == 210 and SPEC["n_train_seeds"] == 0
       and SPEC["n_blind_pairs"] == 80)
    ck("authoritative + coarse overlap empty",
       SPEC["authoritative_overlap"] == []
       and SPEC["coarse_scan_overlap_disclosed_non_authoritative"] == [])
    c = SPEC["mechanism"]["frozen_constants"]
    ck("frozen constants exact",
       c == dict(LAMBDA=0.25, D_CLIP=40.0, GATE_TAU=8.0, B_MAX=1,
                 REQUIRE_VALID_CENTROID_BOTH_FRAMES=True,
                 APPLY_ONLY_WHEN_QUEUE_NONEMPTY=True, EXEC=16, L=32))
    # rev1 (449): the frozen field states the same fact in different words
    # ("byte-for-byte the same residual v3.48 used" + D_CLIP=40.0).
    # Check the SEMANTIC content, not one hard-coded literal phrase.
    sig_fixed = str(SPEC["mechanism"]["signal_held_fixed_from_v348"])
    ck("signal held fixed from v3.48",
       "D_CLIP=40.0" in sig_fixed
       and ("HELD FIXED" in sig_fixed
            or "byte-for-byte the same residual" in sig_fixed))
    ck("no fitting / privileged / extra vision",
       SPEC["mechanism"]["training_or_fitting"] is False
       and SPEC["mechanism"]["privileged_state_used"] is False
       and SPEC["mechanism"]["extra_vision_calls"] == 0)
    ck("planning / scoring / hedge / judgement untouched",
       all(SPEC["mechanism"][k] is False for k in (
           "candidate_generation_changed", "scoring_changed",
           "hedge_changed", "judgement_changed")))
    ck("tier rule unchanged", SPEC["tier_rule"] ==
       "5/5 -> TIER-1; 4/5 with C2 -> TIER-2; otherwise TIER-3 NEGATIVE")
    ck("one blind test / 80 pairs / McNemar exact",
       SPEC["statistical_protocol"]["n_blind_tests"] == 1
       and SPEC["statistical_protocol"]["n_blind_pairs"] == 80
       and "McNemar exact" in SPEC["statistical_protocol"]["primary"])
    ck("meta rule 7 rounds, descriptive only",
       len(SPEC["meta_analysis_rule"]["rounds"]) == 7
       and SPEC["meta_analysis_rule"]["descriptive_only"] is True)
    ck("constants not fitted from v3.48 outcome",
       SPEC["registration_disclosure"][
           "constants_not_fitted_from_v348_outcome"] is True)
    ck("significant-WORSENING red line in honesty",
       any("significant WORSENING" in h
           for h in SPEC["honesty_commitments"]))

    # ---- 5. runner / PROBE ----------------------------------------------
    ck("frozen 110 sha unchanged",
       DER["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("10 substitutions / compile OK",
       DER["n_substitutions"] == 10 and DER["compile_ok"] is True)
    ck("derived runner sha matches",
       sha(os.path.join(SDIR, "434_pusht_ibc.py")) ==
       DER["derived_sha256"])
    ck("OFF bit identity / 0 differences",
       BIT["bit_identity"] is True and BIT["differences"] == [])
    ck("PROBE OFF inert / ON activated",
       PROBE["off_inert_field"] is True
       and sum(PROBE["on_activation"]["applied_steps"]) > 0)
    ck("PROBE budget respected",
       all(b <= v for b, v in zip(
           PROBE["on_activation"]["budget_used_chunks"],
           PROBE["on_activation"]["cv0_valid_chunks"])))
    ck("PROBE intervention density below v3.48",
       PROBE["v349_probe_intervention_per_step"] <
       PROBE["v348_read_only_density"]["density"])
    ck("PROBE is not a result / no tuning",
       PROBE["probe_is_a_result"] is False
       and "No frozen constant may be changed" in PROBE["probe_outcome_note"])

    # ---- 6. gate / prediction / marker ----------------------------------
    ck("stage-2 gate all pass", GATE["all_pass"] is True
       and GATE["n_pass"] == GATE["n_checks"])
    ck("gate blind_prior 0 / blind must run",
       GATE["blind_prior"] == 0 and GATE["blind_test_must_run"] is True)
    ck("prediction frozen before blind",
       PRED["frozen_before_blind"] is True)
    ck("prediction is NOT a gate",
       PRED["status"]["is_a_gate"] is False
       and PRED["status"]["unique_blind_test_must_run"] is True)
    ck("attribution hit rule frozen before blind",
       "FROZEN BEFORE BLIND" in
       PRED["prediction"]["attribution_hit_rule"]
       and "NOT a criterion" in
       PRED["prediction"]["attribution_hit_rule"])
    ck("blind marker one-and-only",
       MARK["one_and_only_blind_test"] is True
       and MARK["no_rerun"] and MARK["no_seed_top_up"]
       and MARK["no_rescue"] and MARK["n_blind_pairs"] == 80)
    ck("meta rule frozen before blind / 7 rounds",
       HIST["frozen_before_blind"] is True and HIST["n_rounds"] == 7)

    # ---- 7. DEV separation ----------------------------------------------
    ck("CAL permanently excluded",
       "EXCLUDED" in DEV["pools"]["CAL"]["note"])
    ck("D1/D2 descriptive only",
       all("DESCRIPTIVE ONLY" in DEV["pools"][k]["note"]
           for k in ("D1", "D2")))
    ck("DEV blind test must run", DEV["blind_test_must_run"] is True)

    # ---- 8. FIFTH independent recompute from RAW SHARDS ----------------
    G = L = 0
    off_s = on_s = 0
    nrows = 0
    for pool in ("B1", "B2"):
        ofs = sorted(glob.glob(os.path.join(
            PDIR, "v349_%s_OFF_s*.json" % pool)))
        ons = sorted(glob.glob(os.path.join(
            PDIR, "v349_%s_ON_s*.json" % pool)))
        ck("4 OFF shards for " + pool, len(ofs) == 4)
        ck("4 ON shards for " + pool, len(ons) == 4)
        a, b = [], []
        for f in ofs:
            a.extend(json.load(open(f, encoding="utf-8"))["rows"])
        for f in ons:
            b.extend(json.load(open(f, encoding="utf-8"))["rows"])
        a.sort(key=lambda r: r["seed"])
        b.sort(key=lambda r: r["seed"])
        ck("40 paired rows for " + pool, len(a) == 40 and len(b) == 40)
        ck("seed alignment for " + pool,
           [r["seed"] for r in a] == [r["seed"] for r in b])
        nrows += len(a)
        for x, y in zip(a, b):
            if not x["success"] and y["success"]:
                G += 1
            if x["success"] and not y["success"]:
                L += 1
        off_s += sum(r["success"] for r in a)
        on_s += sum(r["success"] for r in b)
    ck("80 paired rows total", nrows == 80)
    delta5 = (G - L) / 80.0
    lo5, hi5 = cp_audit(G, L)
    ci5 = [(2 * lo5 - 1) * (G + L) / 80.0,
           (2 * hi5 - 1) * (G + L) / 80.0]
    p5 = exact_p(G, L)
    ck("fifth recompute: gained/lost/off/on match verdict",
       G == pr["n_gained"] and L == pr["n_lost"]
       and off_s == pr["off_success"] and on_s == pr["on_success"])
    ck("fifth recompute: delta matches", abs(delta5 - pr["delta"]) < 1e-9)
    ck("fifth recompute: p matches",
       abs(p5 - pr["mcnemar_exact_two_sided_p"]) < 1e-7)
    ck("fifth recompute: CI matches",
       all(abs(a - b) < 1e-5 for a, b in zip(ci5, pr["delta_ci_95"])))
    ck("verdict fourth recompute matched",
       V["independent_recompute"]["match"] is True)
    ck("C1-C5 count and Tier internally consistent",
       cr["n_pass"] == sum(cr["results"].values())
       and ((cr["n_pass"] == 5 and cr["tier"] == "TIER-1")
            or (cr["n_pass"] == 4 and cr["results"]["C2"]
                and cr["tier"].startswith("TIER-2"))
            or cr["tier"].startswith("TIER-3")))
    ck("C2 from p < alpha",
       cr["results"]["C2"] == (pr["mcnemar_exact_two_sided_p"] < 0.05))
    ck("C1 from delta > 0", cr["results"]["C1"] == (pr["delta"] > 0))
    ck("mechanism observation-only",
       V["mechanism_activation"]["observation_only"] is True
       and V["mechanism_activation"]["privileged_state_used"] is False)
    ck("budget respected in blind",
       V["mechanism_activation"]["budget_used_chunks"] <=
       V["mechanism_activation"]["cv0_valid_chunks"])
    ck("verdict honest boundary",
       "≠" in V["honest_boundary"] and "显著变差" in V["honest_boundary"])

    # ---- 9. meta --------------------------------------------------------
    ck("meta 7 rounds / all N=80",
       len(M["rounds"]) == 7 and all(r["N"] == 80 for r in M["rounds"]))
    ck("meta last round is v3.49 IBC",
       M["rounds"][-1]["label"] == "v3.49 IBC")
    ck("meta rule sha equals frozen history",
       M["rule_sha256"] == HIST["rule_sha256"])
    ck("meta descriptive only", M["pooled"]["honest_boundary"] and
       M["rule"]["cannot_change_any_tier"] is True)

    # ---- 10. figures ----------------------------------------------------
    for f in FIGS:
        p = os.path.join(RDIR, f)
        ck("300 DPI figure exists: " + f, os.path.isfile(p))
        if os.path.isfile(p):
            ck("figure non-trivial size: " + f,
               os.path.getsize(p) > 60000)
    # PNG dpi check via PIL when available
    try:
        from PIL import Image
        for f in FIGS:
            p = os.path.join(RDIR, f)
            if os.path.isfile(p):
                im = Image.open(p)
                dpi = im.info.get("dpi", (0, 0))
                # rev1 (449): PNG pHYs stores 300 dpi as 299.9994 due to
                # integer pixels/metre rounding; use the SAME tolerance as
                # 441 / prep / 443 instead of a strict >= 300.
                ck("PNG dpi >= 300: " + f,
                   bool(dpi) and abs(float(dpi[0]) - 300.0) < 0.5)
    except ImportError:
        ck("PIL available for dpi check", False)

    # ---- 11. documents / narrative red lines ----------------------------
    rep = open(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(RDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(RDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report §10.48 present", "## 10.48 v3.49 IBC" in rep)
    ck("status §26 present", "## 26. v3.49 IBC" in sta)
    ck("README v3.49 entry present", "- v3.49 新增" in rdm)
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        ck("no spin phrases as conclusions: " + nm, not has_spin(t))
        ck("honest Δ-sign boundary in " + nm, BOUND in t)
    # STRICTER: v3.49-authored sections must have NO spin phrase at all.
    for nm, t, mk in (("report §10.48", rep, "## 10.48 v3.49 IBC"),
                      ("status §26", sta, "## 26. v3.49 IBC"),
                      ("README v3.49", rdm, "- v3.49 新增")):
        ck("context-free spin-free: " + nm, not strict_spin(section(t, mk)))
    ck("report discloses second literature survey",
       "DCDP" in rep and "ACPPO-Corr" in rep and "PACE" in rep)
    ck("report discloses v3.48 omission",
       "遗漏如实披露" in rep or "遗漏" in rep)
    ck("report states attribution conclusion",
       "H_B_signal" in rep or "H_A_selectivity" in rep)
    ck("report states 7-round meta is descriptive",
       "DESCRIPTIVE ONLY" in rep or "仅结构诊断" in rep)
    ck("report states no tuning from v3.48 outcome",
       "没有拿 v3.48 盲测结果调参" in rep)
    if pr["delta"] < 0 and cr["results"]["C2"]:
        for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
            ck("significant WORSENING wording in " + nm,
               "显著变差" in t or "显著有害" in t)
            ck("p<0.05 plus negative delta boundary in " + nm,
               "p<0.05 且 Δ<0" in t or "统计显著变差" in t)
    if not V["prediction_check"]["prediction_hit"]:
        ck("wrong prediction published in report", "预测错了" in rep)
        ck("wrong prediction published in status", "预测错了" in sta)
    ck("finalize certificate verdict matches",
       FIN["verdict"] == cr["tier"])
    ck("historical numbers untouched in report",
       "17/20 vs 7/20" in rep and "p=0.012939" in rep)

    # ---- 12. deck / archive (soft: final gate hard-checks) -------------
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    ck("deck file exists", os.path.isfile(deck))
    try:
        import zipfile
        with zipfile.ZipFile(deck) as z:
            nslides = len([x for x in z.namelist()
                           if re.fullmatch(r"ppt/slides/slide\d+\.xml", x)])
        ck("deck has >= 63 slides", nslides >= 63)
    except Exception:
        nslides = None
        ck("deck readable", False)
    tgz = os.path.join(ROOT, "pj7_v321_final.tgz")
    man = os.path.join(PDIR, "v321_archive_manifest.json")
    ck("archive tgz exists (soft)", os.path.isfile(tgz))
    ck("archive manifest exists (soft)", os.path.isfile(man))

    # ---- 13. producer scripts present -----------------------------------
    producers = [
        "430_v349_literature_certificate.py",
        "431_v349_bearing_diagnosis.py",
        "432_v349_spec.py",
        "433_v349_make_runner.py",
        "434_pusht_ibc.py",
        "435_v349_probe.py",
        "436_v349_pre_blind.py",
        "437_v349_meta.py",
        "438_v349_verdict.py",
        "439_v349_dev_descriptive.py",
        "440_v349_figure.py",
        "441_v349_finalize.py",
        "442_v349_audit.py",
        "443_v349_final_gate.py",
    ]
    for f in producers:
        ck("producer script present: " + f,
           os.path.isfile(os.path.join(SDIR, f)))

    n_pass = sum(1 for x in checks if x["passed"])
    doc = {
        "certificate": "v3.49 IBC independent full-chain audit",
        "created_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "episodes_run": 0,
        "checks": checks,
        "n_checks": len(checks),
        "n_pass": n_pass,
        "all_pass": n_pass == len(checks),
        "fifth_independent_recompute": {
            "method": "re-read 16 raw blind shards; exact binomial tail "
                      "+ brentq on betainc",
            "n_paired_rows": nrows,
            "n_gained": G, "n_lost": L,
            "off_success": off_s, "on_success": on_s,
            "delta": round(delta5, 6),
            "p": round(p5, 10),
            "ci": [round(x, 6) for x in ci5],
            "published": dict(delta=pr["delta"],
                              p=pr["mcnemar_exact_two_sided_p"],
                              ci=pr["delta_ci_95"], tier=cr["tier"]),
        },
        "deck_slides": nslides,
        "honest_boundary": (
            "Delta sign is NOT a verdict.  p<0.05 with Delta<0 is a "
            "statistically significant WORSENING, never an improvement or "
            "Tier-1/2.  Audit all-green is NOT an effect improvement."),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)

    print("=== V349 AUDIT %d/%d all_pass %s" %
          (n_pass, len(checks), doc["all_pass"]))
    for x in checks:
        if not x["passed"]:
            print("  FAILED:", x["check"])
    print("fifth recompute: G %d L %d delta %+.4f p %.8f CI %s tier %s"
          % (G, L, delta5, p5, [round(x, 6) for x in ci5], cr["tier"]))
    print("episodes_run 0 | ->", OUT)
    return 0 if doc["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
