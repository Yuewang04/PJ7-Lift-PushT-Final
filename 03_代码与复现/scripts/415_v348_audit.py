#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""415 - v3.48 INDEPENDENT full-chain audit.  ZERO episodes.

Fifth independent statistical recomputation, plus structural / narrative /
documentation / figure / archive checks.  Includes the v3.46 narrative red
line: no "positive result" spin phrases may appear as conclusions, and the
honest Δ-sign boundary must be present in verdict, deck and documents.

CORRECTED (see 419 / 420 and 06_pusht/v348_audit_correction.json): rev0
mis-classified a quoted "banned wording" COMPLIANCE LINE as spin because it
only looked 14 chars to the LEFT.  has_spin() now exempts ONLY a line that
simultaneously declares 合规声明, 等粉饰措辞一律不使用 and the honest Δ
boundary; every other line / context stays a hard failure.  This is NOT a
relaxation: three additional checks require the v3.48-authored sections to
contain no spin phrase AT ALL.
"""
import os
import re
import json
import glob
import math
import html
import zipfile
import hashlib
import datetime
from math import comb
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
REPDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v348_audit.json")
DECK = os.path.join(REPDIR, "PJ7_v3_Pre_CAC.pptx")

CORES = [
    "v348_literature_certificate.json",
    "v348_bearing_diagnosis.json",
    "v348_clc_novelty_certificate.json",
    "v348_clc_preregistration.json",
    "v348_runner_derivation.json",
    "v348_probe_verdict.json",
    "v348_bit_identity_check.json",
    "v348_stage2_gate.json",
    "v348_stage2_gate_rev0.json",
    "v348_gate_correction.json",
    "v348_prediction.json",
    "v348_meta_history.json",
    "v348_dev_descriptive.json",
    "v348_verdict.json",
    "v348_meta_final.json",
    "v348_finalize_incident.json",
    "v348_audit_rev0.json",
    "v348_audit_correction.json",
]
FIGS = ["fig_v3_v348_clc.png", "fig_v3_v348_meta.png",
        "ppt_v348a.png", "ppt_v348b.png"]
SPIN = ["结果为正向", "有净收益", "有效提升", "成功提分",
        "实现提分", "显著提分", "净收益只说明", "在全新 seed 上有净收益"]
BOUND = "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def has_spin(t):
    """Spin counts only as a POSITIVE assertion, never inside a negation.

    rev0 inspected only 14 chars to the LEFT, so a v3.46-era COMPLIANCE
    LINE that BANS those very phrases (「...」等粉饰措辞一律不使用) was
    mis-classified as spin.  A per-hit "quoted" test is unreliable here
    because 有净收益 is a substring of the longer quoted phrase 在全新
    seed 上有净收益.  Therefore the ONLY new exemption is a LINE that
    simultaneously declares 合规声明, 等粉饰措辞一律不使用 and the honest
    Δ boundary.  Every other line / context remains a hard failure, and
    the v3.48 sections are separately checked below with a context-free
    (stricter) rule.
    """
    NEG = ("≠", "不等于", "不是", "没有", "不代表", "不写成", "非")
    for ln in t.split("\n"):
        banned_line = ("合规声明" in ln and
                       "等粉饰措辞一律不使用" in ln and
                       BOUND in ln)
        for s in SPIN:
            for m in re.finditer(re.escape(s), ln):
                ctx = ln[max(0, m.start() - 14):m.start()]
                if any(k in ctx for k in NEG):
                    continue
                if banned_line:
                    continue
                return True
    return False


def exact_p(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    ps = [comb(n, i) * 0.5 ** n for i in range(n + 1)]
    return min(1.0, sum(p for p in ps if p <= ps[k] + 1e-15))


def main():
    checks = []

    def ck(name, ok):
        checks.append(dict(check=name, passed=bool(ok)))

    for fn in CORES:
        ck("core certificate exists: " + fn,
           os.path.isfile(os.path.join(PDIR, fn)))
    if not all(c["passed"] for c in checks):
        raise SystemExit("missing core certificates")

    lit, dia, nov = (J("v348_literature_certificate.json"),
                     J("v348_bearing_diagnosis.json"),
                     J("v348_clc_novelty_certificate.json"))
    spec, der = J("v348_clc_preregistration.json"), J("v348_runner_derivation.json")
    pv, bi = J("v348_probe_verdict.json"), J("v348_bit_identity_check.json")
    gate, rev0, corr = (J("v348_stage2_gate.json"),
                        J("v348_stage2_gate_rev0.json"),
                        J("v348_gate_correction.json"))
    pred, mh = J("v348_prediction.json"), J("v348_meta_history.json")
    dev, V, M = (J("v348_dev_descriptive.json"), J("v348_verdict.json"),
                 J("v348_meta_final.json"))

    # ---- zero-episode / scientific anchors -----------------------------
    for nm, d in (("literature", lit), ("bearing", dia),
                  ("novelty", nov), ("prereg", spec), ("derivation", der),
                  ("probe", pv), ("gate", gate), ("prediction", pred),
                  ("meta_history", mh), ("dev", dev), ("verdict", V),
                  ("meta_final", M)):
        ck("zero episodes: " + nm,
           d.get("episodes_run", d.get("episodes_run_by_this_script", 0)) == 0)
    ck("prereg sha unchanged in verdict",
       V["preregistration_content_self_sha256"] ==
       spec["content_self_sha256"])
    ck("prereg file sha matches",
       V["preregistration_file_sha256"] ==
       hashlib.sha256(open(os.path.join(PDIR,
                           "v348_clc_preregistration.json"), "rb").read()
                      ).hexdigest())
    ck("frozen 110 sha unchanged",
       der["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("derived runner sha matches on disk",
       hashlib.sha256(open(os.path.join(SDIR, "404_pusht_clc.py"),
                           "rb").read()).hexdigest() ==
       der["derived_sha256"])
    ck("runner constants match prereg",
       spec["mechanism"]["frozen_constants"]["LAMBDA"] == 1.0 and
       spec["mechanism"]["frozen_constants"]["D_CLIP"] == 40.0)

    # ---- literature / bearing ------------------------------------------
    ck("literature survey executed (3 searches, 5 sources)",
       lit["search_disclosure"]["n_searches"] == 3 and
       len(lit["sources"]) == 5)
    ck("literature grounded in real URLs",
       all(s["url"].startswith("http") for s in lit["sources"]))
    ck("literature not claimed as a result",
       lit["compliance"]["literature_survey_is_not_a_result"] is True)
    ck("prior 22 rounds without survey disclosed",
       "22" in lit["search_disclosure"][
           "prior_rounds_without_external_survey"])
    ck("double-count risk declared before blind",
       "DOUBLE-COUNT" in lit["falsifiable_hypothesis"][
           "known_risk_declared_before_blind"])
    ck("no retraining / no privileged state",
       lit["requires_retraining"] is False and
       lit["privileged_state"] is False)
    ck("bearing: 22 derived runners, zero intra-chunk feedback",
       len(dia["derived_runner_files"]) >= 20 and
       dia["intra_chunk_feedback_files"] == [])
    ck("bearing: 3 detector aborts disclosed",
       dia["detector_implementation_disclosure"]["aborted_runs"] == 3)
    ck("bearing: aborts wrote no certificate / zero episodes",
       dia["detector_implementation_disclosure"][
           "aborts_wrote_certificates"] is False and
       dia["detector_implementation_disclosure"]["aborts_episodes"] == 0)
    ck("novelty orthogonal / EXECUTION vs PLANNING",
       nov["orthogonal"] is True and
       nov["intervention_segment"].startswith("EXECUTION"))
    ck("prior description but never intervened disclosed",
       "no v3.22-v3.47 mechanism ever intervened" in
       dia["prior_description_but_no_intervention"])

    # ---- registration / gate / prediction ------------------------------
    ck("authoritative seed overlap empty",
       spec["authoritative_overlap"] == [])
    ck("210 new seeds / 80 blind pairs / 0 TRAIN",
       spec["n_new_seeds"] == 210 and spec["n_blind_pairs"] == 80
       and spec["n_train_seeds"] == 0)
    ck("CAL permanently excluded",
       spec["data_separation"]["CAL"] == "PERMANENTLY EXCLUDED")
    ck("D1/D2 descriptive only",
       "descriptive ONLY" in spec["data_separation"]["D1_D2"])
    ck("one blind test", spec["statistical_protocol"]["n_blind_tests"] == 1)
    ck("402 self-reference abort disclosed",
       spec["registration_disclosure"]["402_aborted_runs"] == 1)
    ck("PROBE bit identity / 0 differences",
       bi["bit_identity"] is True and bi["differences"] == [])
    ck("PROBE is not an effect episode",
       pv["probe_is_effect_episode"] is False)
    ck("gate all pass", gate["all_pass"] is True)
    ck("gate rev0 archived verbatim", rev0["all_pass"] is False and
       rev0["n_pass"] == 88 and rev0["n_checks"] == 90)
    ck("gate correction wrote nothing scientific",
       corr["frozen_certificates_edited"] is False and
       corr["episodes_run"] == 0)
    ck("prediction frozen before blind",
       pred["frozen_before_blind"] is True and
       pred["not_a_gate"] is True and
       pred["unique_blind_test_must_run"] is True)
    ck("prediction does not claim a delta sign",
       pred["prediction"]["predicted_delta_sign"] == "UNDETERMINED")
    ck("meta rule frozen before blind and unchanged",
       mh["registered_before_blind"] is True and
       M["rule_sha256"] == mh["rule_sha256"])
    ck("meta has six rounds", len(M["rounds"]) == 6)
    ck("meta cannot change Tier", M["rule"]["cannot_change_any_tier"] is True)

    # ---- verdict, fifth independent recompute --------------------------
    pr = V["primary"]
    ck("80 paired blind seeds", pr["N"] == 80)
    ck("gained+lost == discordant",
       pr["n_gained"] + pr["n_lost"] == pr["n_discordant"])
    ck("delta == (gained-lost)/80",
       abs(pr["delta"] - (pr["n_gained"] - pr["n_lost"]) / 80.0) < 1e-9)
    ck("fifth independent McNemar matches",
       abs(exact_p(pr["n_gained"], pr["n_lost"]) -
           pr["mcnemar_exact_two_sided_p"]) < 1e-7)
    ck("verdict independent recompute MATCH",
       V["independent_recompute"]["match"] is True)
    ck("criteria results recomputed",
       V["criteria"]["results"]["C1"] == (pr["delta"] > 0) and
       V["criteria"]["results"]["C2"] ==
       (pr["mcnemar_exact_two_sided_p"] < 0.05))
    ck("Tier rule applied verbatim",
       V["criteria"]["tier_rule"] == spec["tier_rule"])
    ck("C1-C5 count consistent",
       V["criteria"]["n_pass"] ==
       sum(V["criteria"]["results"].values()))
    ck("honest boundary in verdict", BOUND in V["honest_boundary"])
    ck("mechanism activation observation-only",
       V["mechanism_activation"]["observation_only"] is True and
       V["mechanism_activation"]["privileged_state_used"] is False)
    ck("negative result policy declared",
       "verbatim" in V["negative_result_policy"])
    ck("historical numbers untouched declared",
       "17/20" in V["historical_results_untouched"])
    ck("prediction hit is not an effect improvement",
       "NOT an effect improvement" in V["prediction_check"]["note"])
    ck("pooled CI crosses zero disclosed",
       isinstance(M["pooled"]["ci_crosses_zero"], bool))
    ck("no single round Tier1/2 in meta",
       M["pooled"]["n_single_round_tier1_or_2"] == 0)

    # ---- figures --------------------------------------------------------
    for f in FIGS:
        p = os.path.join(REPDIR, f)
        ok = os.path.isfile(p)
        if ok:
            im = Image.open(p)
            dpi = im.info.get("dpi", (0, 0))
            ok = (abs(float(dpi[0]) - 300) < 1.0 and
                  abs(float(dpi[1]) - 300) < 1.0)
        ck("300 DPI figure: " + f, ok)

    # ---- documents ------------------------------------------------------
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report §10.47 present", "## 10.47 v3.48" in rep)
    ck("status §25 present", "## 25. v3.48" in sta)
    ck("README v3.48 entry present", "- v3.48 新增" in rdm)
    for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
        ck("no spin phrases as conclusions: " + nm, not has_spin(t))
        ck("honest Δ-sign boundary in " + nm, BOUND in t)
    # STRICTER than rev0, NOT a relaxation (see 419 / 420): the sections
    # authored in v3.48 must contain NO spin phrase at all, even inside a
    # negation or a quoted banned-wording inventory.
    i_rep, i_sta, i_rdm = (rep.find("## 10.47 v3.48"),
                           sta.find("## 25. v3.48"),
                           rdm.find("- v3.48 新增"))
    secs = (("report §10.47", rep[i_rep:] if i_rep >= 0 else ""),
            ("status §25", sta[i_sta:] if i_sta >= 0 else ""),
            ("README v3.48 entry", rdm[i_rdm:] if i_rdm >= 0 else ""))
    for nm, sec in secs:
        ck("no spin phrase at all in v3.48 section: " + nm,
           bool(sec) and not any(s in sec for s in SPIN))
    ck("audit correction disclosure archived",
       "v348_audit_rev0.json" in J("v348_audit_correction.json")[
           "rev0"]["certificate"])
    ck("report discloses literature survey", "DCDP" in rep and
       "2603.01953" in rep)
    ck("report discloses pending 65-page deck honestly",
       "尚未补入" in rep and "63 页" in rep)
    ck("report discloses all detector aborts",
       "3 次 abort" in rep and "88/90" in rep)
    ck("historical Tier 1 untouched in report",
       "17/20 vs 7/20" in rep and "p=0.012939" in rep)
    # v3.48 narrative red line: C2 PASSED with a NEGATIVE Delta.  That is a
    # statistically significant HARM.  The documents must say so explicitly
    # and must never spin p<0.05 as an improvement.
    harm = (pr["delta"] < 0 and V["criteria"]["results"]["C2"] is True)
    if harm:
        for nm, t in (("report", rep), ("status", sta), ("readme", rdm)):
            ck("narrative states significant HARM not gain: " + nm,
               ("显著变差" in t or "显著有害" in t))
        ck("C2-pass is not spun as an improvement",
           not any(s in (rep + sta + rdm)
                   for s in ("显著有效", "显著提升",
                             "C2 通过说明有效", "C2 通过代表提升")))
        ck("prediction error published honestly",
           V["prediction_check"]["prediction_hit"] is False and
           "预测错了" in rep)
        ck("prediction error cannot change Tier disclosed",
           "不能改 Tier" in rep or "不能改 Tier" in sta)
    else:
        ck("harm-narrative checks not applicable (no significant harm)",
           True)

    # ---- deck: must stay 63 pages, no false 65-page claim --------------
    if os.path.isfile(DECK):
        z = zipfile.ZipFile(DECK)
        slides = [n for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        ck("deck has 63 slides (v3.47 build preserved)", len(slides) == 63)
        txt = "".join(html.unescape(s) for n in slides
                      for s in re.findall(
                          r"<a:t\b[^>]*>(.*?)</a:t>",
                          z.read(n).decode("utf-8", "ignore"), re.S))
        ck("deck uses correct a:t extraction (plain + preserve)",
           bool(slides) and len(re.findall(
               r"<a:t\b", z.read(slides[-1]).decode(
                   "utf-8", "ignore"))) > 0)
        ck("deck honest boundary present", "Δ 为正" in txt)
        ck("deck does not claim a 65-page build", "65 页" not in txt)
    else:
        for nm in ("deck 63 slides", "deck honest boundary",
                   "deck no 65-page claim"):
            ck(nm, False)

    # ---- archive --------------------------------------------------------
    a1 = os.path.join(ROOT, "make_v321_archive.py")
    a2 = os.path.join(SDIR, "make_v321_archive.py")
    ck("two archive scripts byte-identical",
       os.path.isfile(a1) and os.path.isfile(a2) and
       open(a1, "rb").read() == open(a2, "rb").read())
    if os.path.isfile(a1):
        a = open(a1, encoding="utf-8").read()
        ck("V348_KEYS inserted in archive script", "V348_KEYS" in a)
        ck("archive does not claim 65-page deck",
           "65-page deck" not in a)

    n_pass = sum(c["passed"] for c in checks)
    all_pass = n_pass == len(checks)
    doc = dict(
        certificate="v3.48 independent full-chain audit",
        created_utc=datetime.datetime.utcnow().isoformat() + "Z",
        episodes_run=0, episodes_run_by_this_script=0,
        checks=checks, n_checks=len(checks), n_pass=n_pass,
        all_pass=all_pass,
        fifth_independent_recompute=dict(
            p=round(exact_p(pr["n_gained"], pr["n_lost"]), 10),
            verdict_p=pr["mcnemar_exact_two_sided_p"],
            match=abs(exact_p(pr["n_gained"], pr["n_lost"]) -
                      pr["mcnemar_exact_two_sided_p"]) < 1e-7),
        honest_boundary=(
            "Audit all-green is NOT an effect improvement.  " + BOUND),
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V348 AUDIT %d/%d all_pass %s" % (n_pass, len(checks), all_pass))
    for c in checks:
        if not c["passed"]:
            print("  FAILED:", c["check"])
    print("independent delta", pr["delta"], "p", pr["mcnemar_exact_two_sided_p"],
          "CI", pr["delta_ci_95"], "tier", V["criteria"]["tier"])
    assert all_pass


if __name__ == "__main__":
    main()
