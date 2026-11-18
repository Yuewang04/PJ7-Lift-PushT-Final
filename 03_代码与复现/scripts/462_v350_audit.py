#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.50 INDEPENDENT full-chain audit. ZERO episodes.

Fifth independent recomputation reads the 16 raw blind shards from disk and
re-derives G/L/success/Delta/p/CI, then compares with the published verdict.
Spin detection is LINE-LEVEL and scoped to the v3.50 sections only, so the
historical "禁用措辞清单" compliance sentence cannot cause a false positive.
"""
import os
import re
import glob
import json
import math
import hashlib
import datetime
import zipfile
from math import comb
from PIL import Image
from scipy.special import betainc
from scipy.optimize import brentq

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
P = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
J = lambda n: json.load(open(os.path.join(P, n), encoding="utf-8"))
T = lambda p: open(p, encoding="utf-8").read()
SHA = lambda b: hashlib.sha256(b).hexdigest()

checks = []


def ck(name, cond, detail=""):
    checks.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:160]})
    return bool(cond)


def cp5(g, l, alpha=0.05):
    n = g + l
    if n == 0:
        return 0.0, 1.0
    lo = 0.0 if g == 0 else float(brentq(
        lambda x: betainc(g, n - g + 1, x) - alpha / 2.0,
        0.0, 1.0, xtol=1e-14))
    hi = 1.0 if l == 0 else float(brentq(
        lambda x: betainc(g + 1, l, x) - (1 - alpha / 2.0),
        0.0, 1.0, xtol=1e-14))
    return lo, hi


def mcnemar5(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    pr = [comb(n, i) * (0.5 ** n) for i in range(n + 1)]
    pk = pr[k]
    return min(1.0, sum(x for x in pr if x <= pk + 1e-15))


def main():
    L = J("v350_external_sources_certificate.json")
    D = J("v350_bearing_diagnosis.json")
    O = J("v350_orthogonality_certificate.json")
    S = J("v350_tca_preregistration.json")
    DE = J("v350_runner_derivation.json")
    PB = J("v350_probe_verdict.json")
    BI = J("v350_bit_identity_check.json")
    G = J("v350_stage2_gate.json")
    PR = J("v350_prediction.json")
    H = J("v350_meta_history.json")
    MK = J("v350_blind_started.json")
    DV = J("v350_dev_descriptive.json")
    V = J("v350_verdict.json")
    M = J("v350_meta_final.json")
    F = J("v350_finalize.json")
    IX = J("v350_preverdict_fix_incident.json")

    # --- pre-verdict fix incident disclosure --------------------------------
    ck("fix incident episodes 0", IX["episodes_run"] == 0)
    ck("fix incident disclosed before outcome",
       "BEFORE ANY VERDICT" in IX["status"])
    ck("fix incident 8 defects", IX["n_defects"] == 8)
    ck("fix incident deployed == post-fix",
       IX["deployed_matches_post_fix"] is True)
    ck("fix incident criteria unchanged",
       IX["scientific_changes"]["criteria"].startswith("UNCHANGED"))
    ck("fix incident blind shards unchanged",
       IX["scientific_changes"]["blind_shards"].startswith("UNCHANGED"))
    ck("fix incident prediction sha == marker",
       IX["unchanged"]["prediction_sha256"] == MK["prediction_sha256"])

    # --- external source evidence ------------------------------------------
    ck("lit episodes 0", L["episodes_run"] == 0)
    ck("lit 28 source files", L["n_source_files"] == 28)
    ck("lit 487951 bytes", L["source_bytes"] == 487951)
    ck("lit 4 sources", L["n_sources"] == 4)
    ck("lit 4 transplantable", len(L["transplantable_structures"]) == 4)
    ck("lit zero retraining", L["requires_retraining"] is False)
    ck("lit zero privileged state", L["privileged_state"] is False)
    ck("lit no fitted hyperparameters",
       L["new_hyperparameters_fitted_from_any_outcome"] is False)
    ck("lit non-peer-reviewed flagged",
       len(L["non_peer_reviewed_sources_flagged"]) >= 1)
    ck("lit search failures disclosed",
       any("fetch failed" in x["outcome"] for x in L["searches"]))
    mf = J("v350_external_sources_manifest.json")
    ck("uploaded hash manifest 28 files", len(mf) == 28)
    ck("uploaded manifest bytes match",
       sum(x["bytes"] for x in mf) == L["source_bytes"])
    ck("every source file has a sha256",
       all(len(x["sha256"]) == 16 for x in mf))

    # --- bearing / orthogonality -------------------------------------------
    ck("bearing episodes 0", D["episodes_run"] == 0)
    ck("bearing surface TEMPORAL_COMPOSITION",
       "TEMPORAL_COMPOSITION" in D["bearing_surface_this_round"])
    ck("bearing code-level hits 0",
       len(D["prior_temporal_composition_hits_code_level"]) == 0)
    ck("bearing orthogonal", D["orthogonal"] is True)
    ck("frozen 110 overwrite fact",
       "queue = list(seq_exec)" in D["frozen_110_code_facts"]["line_410"])
    ck("orth certificate True", O["orthogonal"] is True)
    ck("orth prior temporal rounds 0",
       O["n_temporal_composition_rounds_before_this"] == 0)

    # --- preregistration ----------------------------------------------------
    K = S["constants"]
    ck("prereg episodes 0", S["episodes_run"] == 0)
    ck("prereg frozen status",
       S["status"] == "FROZEN BEFORE ANY EFFECT EPISODE")
    for k, v in (("STRIDE", 8), ("BLEND_STEPS", 4),
                 ("BLEND_WEIGHT", 0.5), ("EXEC", 16), ("L", 32)):
        ck("constant " + k, K[k] == v, K[k])
    ck("never modify committed",
       K["NEVER_MODIFY_COMMITTED_ACTIONS"] is True)
    ck("eligible future only", K["APPLY_ONLY_TO_ELIGIBLE_FUTURE"] is True)
    ck("zero training", K["ZERO_TRAINING"] is True)
    ck("zero privileged state", K["ZERO_PRIVILEGED_STATE"] is True)
    ck("210 new seeds", S["seed_novelty"]["n_new_seeds"] == 210)
    ck("TRAIN 0", S["seed_novelty"]["n_train_seeds"] == 0)
    ck("80 blind pairs", S["seed_novelty"]["n_blind_pairs"] == 80)
    ck("authoritative overlap empty",
       S["seed_novelty"]["authoritative_overlap"] == [])
    ck("5 criteria", len(S["criteria"]) == 5)
    ck("C5 nonzero fusion", "nonzero fusion" in S["criteria"]["C5"])
    ck("tier rule unchanged",
       "5/5 -> TIER-1; 4/5 with C2 -> TIER-2" in S["tier_rule"])
    ck("McNemar exact", "McNemar exact two-sided" in S["statistics"]["test"])
    ck("alpha 0.05", S["statistics"]["alpha"] == 0.05)
    ck("CAL excluded", S["two_stage"]["cal_permanently_excluded"] is True)
    ck("DEV not a gate", S["two_stage"]["dev_is_not_a_gate"] is True)
    ck("prediction frozen", S["prediction"]["frozen_before_blind"] is True)
    ck("predicted TIER-3", S["prediction"]["predicted_tier"] ==
       "TIER-3 NEGATIVE")
    ck("honesty delta>0",
       any("Delta > 0 is only a numeric direction" in x
           for x in S["honesty_boundaries"]))
    ck("honesty continuity",
       any("Improved continuity" in x for x in S["honesty_boundaries"]))
    ck("honesty incomparable",
       any("incomparable" in x for x in S["honesty_boundaries"]))
    ck("red lines >= 6", len(S["red_lines"]) >= 6)
    ck("meta rule 8 rounds", S["meta_rule"]["n_rounds"] == 8)

    # --- runner derivation and deployed bytes -------------------------------
    ck("derivation episodes 0", DE["episodes_run"] == 0)
    ck("frozen sha unchanged",
       DE["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("10 substitutions", DE["n_substitutions"] == 10)
    ck("compile ok", DE["compile_ok"] is True)
    ck("OFF equivalence declared",
       DE["off_equivalence"]["TCA_ON_default_False"] is True and
       DE["off_equivalence"]["blend_guarded_by_tca_due"] is True)
    ck("estimate/phi/hedge/criterion untouched",
       all(DE["off_equivalence"][k] for k in
           ("estimate_untouched", "phi_of_untouched", "hedge_untouched",
            "success_criterion_untouched")))
    ck("never modify popped action",
       DE["contract"]["never_modify_popped_action"] is True)
    rb = open(os.path.join(ROOT, "scripts/454_pusht_tca.py"), "rb").read()
    ck("deployed runner == derived sha", SHA(rb) == DE["derived_sha256"])
    rtext = rb.decode("utf-8")
    ck("runner default OFF", "TCA_ON = False" in rtext)
    ck("runner stride 8", rtext.count("TCA_STRIDE = 8") == 1)
    ck("runner blend steps 4", rtext.count("TCA_BLEND_STEPS = 4") == 1)
    ck("runner blend weight 0.5", rtext.count("TCA_BLEND_WEIGHT = 0.5") == 1)
    ck("runner one visual call",
       rtext.count("b75.visual_pose(im)") == 1)
    ck("runner has commitment guard",
       "act = queue.pop(0) if queue else st[:2]" in rtext)

    # --- probe / gate / prediction ------------------------------------------
    ck("bit identity True", BI["bit_identity"] is True)
    ck("bit identity 0 differences", BI["differences"] == 0)
    ck("probe not a result", PB["probe_is_a_result"] is False)
    ck("probe OFF inert", PB["off_inert_field"] is True)
    ck("probe ON enabled", PB["on_enabled"] is True)
    ck("probe activated", PB["policy_changed_on_probe"] is True)
    ck("gate all pass", G["all_pass"] is True)
    ck("gate >= 80 checks", G["n_checks"] >= 80, G["n_checks"])
    ck("gate blind prior 0", G["blind_prior"] == 0)
    ck("prediction frozen",
       PR["prediction"]["frozen_before_blind"] is True)
    ck("prediction sha matches marker",
       SHA(open(os.path.join(P, "v350_prediction.json"), "rb").read()) ==
       MK["prediction_sha256"])
    ck("meta rule sha matches marker",
       SHA(json.dumps(H["rule"], sort_keys=True).encode()) ==
       MK["meta_rule_sha256"])
    ck("meta history 8 rounds", H["n_rounds"] == 8)
    ck("meta DESCRIPTIVE ONLY", H["rule"]["descriptive_only"] is True)
    ck("marker unique blind", MK["unique_blind_test"] is True)
    ck("marker no rerun", MK["no_rerun_no_topup_no_reseeding"] is True)

    # --- DEV descriptive ----------------------------------------------------
    ck("DEV episodes 0", DV["episodes_run"] == 0)
    ck("DEV CAL excluded", DV["cal_permanently_excluded"] is True)
    ck("DEV not a gate", DV["dev_is_not_a_gate"] is True)
    ck("DEV not merged", DV["dev_not_merged_into_primary_effect"] is True)
    ck("DEV blind must run", DV["blind_test_must_run"] is True)

    # --- verdict + fourth recompute -----------------------------------------
    q, c = V["primary"], V["criteria"]
    ck("verdict episodes 0", V["episodes_run"] == 0)
    ck("verdict N=80", q["N"] == 80)
    ck("verdict 5 criteria", c["n_checks"] == 5)
    ck("C1-C5 pass count consistent",
       c["n_pass"] == sum(c["results"].values()))
    ck("tier rule verbatim", c["tier_rule"] == S["tier_rule"])
    ck("4th recompute match", V["independent_recompute"]["match"] is True)
    ck("prereg sha recorded",
       len(V["preregistration_file_sha256"]) == 64)
    ck("prereg sha == file",
       V["preregistration_file_sha256"] ==
       SHA(open(os.path.join(P, "v350_tca_preregistration.json"),
                "rb").read()))
    ck("honest boundary delta", "delta > 0 != significance" in
       V["honest_boundary"])
    ck("honest boundary harm", "WORSENING" in V["honest_boundary"])
    ck("historical results untouched",
       "17/20 vs 7/20" in V["historical_results_untouched"])
    ck("activation observation only",
       V["mechanism_activation"]["observation_only"] is True)
    ck("activation never modified popped",
       V["mechanism_activation"]["never_modified_popped_action"] is True)
    ck("mechanism metrics descriptive",
       "DESCRIPTIVE ONLY" in V["mechanism_level_metrics"]["status"])
    ck("prediction is not a criterion",
       "NOT a criterion" in V["prediction_check"]["frozen_hit_rule"])

    # --- FIFTH independent recompute: re-read 16 raw blind shards ----------
    raw = {}
    for pool in ("B1", "B2"):
        for arm in ("OFF", "ON"):
            fs = sorted(glob.glob(os.path.join(
                P, "v350_%s_%s_s*.json" % (pool, arm))))
            ck("5th shard count %s/%s" % (pool, arm), len(fs) == 4,
               len(fs))
            rs = []
            for f in fs:
                rs.extend(json.load(open(f, encoding="utf-8"))["rows"])
            rs.sort(key=lambda r: r["seed"])
            raw[(pool, arm)] = rs
    ck("5th all shards 40 rows",
       all(len(v) == 40 for v in raw.values()))
    g = l = 0
    off_s = on_s = 0
    for pool in ("B1", "B2"):
        a, b = raw[(pool, "OFF")], raw[(pool, "ON")]
        ck("5th seeds aligned " + pool,
           [r["seed"] for r in a] == [r["seed"] for r in b])
        g += sum(1 for x, y in zip(a, b)
                 if not x["success"] and y["success"])
        l += sum(1 for x, y in zip(a, b)
                 if x["success"] and not y["success"])
        off_s += sum(r["success"] for r in a)
        on_s += sum(r["success"] for r in b)
    D5 = g + l
    d5 = (g - l) / 80.0
    lo5, hi5 = cp5(g, l)
    ci5 = [(2 * lo5 - 1) * D5 / 80.0, (2 * hi5 - 1) * D5 / 80.0]
    p5 = mcnemar5(g, l)
    fifth = dict(
        n_gained=g, n_lost=l, off_success=off_s, on_success=on_s,
        delta=round(d5, 6),
        delta_ci_95=[round(x, 6) for x in ci5],
        mcnemar_exact_two_sided_p=round(p5, 8),
        published=dict(
            n_gained=q["n_gained"], n_lost=q["n_lost"],
            off_success=q["off_success"], on_success=q["on_success"],
            delta=q["delta"], p=q["mcnemar_exact_two_sided_p"],
            ci=q["delta_ci_95"], tier=c["tier"]),
        match=False)
    fifth["match"] = (
        g == q["n_gained"] and l == q["n_lost"] and
        off_s == q["off_success"] and on_s == q["on_success"] and
        abs(d5 - q["delta"]) < 1e-9 and
        abs(p5 - q["mcnemar_exact_two_sided_p"]) < 1e-7 and
        all(abs(a - b) < 1e-5 for a, b in zip(ci5, q["delta_ci_95"])))
    ck("5th recompute matches published", fifth["match"], fifth)

    # --- meta ---------------------------------------------------------------
    ck("meta 8 rounds", len(M["rounds"]) == 8)
    ck("meta last round v3.50 TCA",
       M["rounds"][-1]["label"] == "v3.50 TCA")
    ck("meta rule sha == history",
       M["rule_sha256"] == H["rule_sha256"])
    ck("meta cannot change tier",
       M["rule"]["cannot_change_any_tier"] is True)
    ck("meta descriptive", "DESCRIPTIVE ONLY" in M["statistical_note"])

    # --- figures ------------------------------------------------------------
    figs = ["fig_v3_v350_tca.png", "fig_v3_v350_meta.png",
            "ppt_v350a.png", "ppt_v350b.png"]
    for f in figs:
        path = os.path.join(RDIR, f)
        ck("figure exists " + f, os.path.isfile(path))
        if os.path.isfile(path):
            im = Image.open(path)
            dpi = im.info.get("dpi", (0, 0))
            ck("figure 300 DPI " + f,
               abs(float(dpi[0]) - 300.0) < 0.5, dpi)
            ck("figure wide " + f, im.size[0] >= 2000, im.size)

    # --- deck / docs / spin -------------------------------------------------
    deck = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    with zipfile.ZipFile(deck) as z:
        ns = len([n for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    ck("deck 63 slides", ns == 63, ns)
    ck("finalize episodes 0", F["episodes_run"] == 0)
    ck("finalize p is numeric", isinstance(F["p"], float), F["p"])

    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))
    ck("report section 10.49", "## 10.49 v3.50 TCA" in rep)
    ck("status section 27", "## 27. v3.50 TCA" in sta)
    ck("README v3.50 line", "- v3.50 新增" in rdm)
    ck("report external source evidence",
       "diffusion_unet_hybrid_image_policy.py" in rep)
    ck("report RTC paper", "arXiv:2506.07339" in rep)
    ck("report ACT ensemble", "exp(-0.01" in rep)
    ck("report no back-inference", "未由" in rep or "未扫描" in rep)
    ck("report historical Tier 1", "p=0.012939" in rep and
       "Tier 1" in rep)
    ck("report deck pending", "尚未完成" in rep)
    for nm, txt, mk in (("report", rep, "## 10.49 v3.50 TCA"),
                        ("status", sta, "## 27. v3.50 TCA"),
                        ("readme", rdm, "- v3.50 新增")):
        sec = txt[txt.find(mk):]
        ck("honest boundary in " + nm,
           "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升" in sec)
        ck("no improvement claim in " + nm, "没有提分" in sec or
           "不构成效果提升" in sec or "不是提升" in sec)
    SPIN = ["结果为正向", "有净收益", "有效提升", "成功提分",
            "实现提分", "显著提分", "在全新 seed 上有净收益"]
    for nm, txt, mk in (("report", rep, "## 10.49 v3.50 TCA"),
                        ("status", sta, "## 27. v3.50 TCA"),
                        ("readme", rdm, "- v3.50 新增")):
        sec = txt[txt.find(mk):]
        hits = [(s, ln[:100]) for ln in sec.splitlines()
                for s in SPIN if s in ln]
        ck("no spin phrase in new " + nm, len(hits) == 0, hits[:2])

    n_pass = sum(x["pass"] for x in checks)
    doc = dict(
        certificate="V350 INDEPENDENT FULL-CHAIN AUDIT",
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        episodes_run=0, episodes_run_by_this_script=0,
        n_checks=len(checks), n_pass=n_pass,
        all_pass=(n_pass == len(checks)),
        failed=[x for x in checks if not x["pass"]],
        checks=checks,
        fifth_independent_recompute=fifth,
        published_verdict=dict(
            tier=c["tier"], delta=q["delta"],
            p=q["mcnemar_exact_two_sided_p"],
            off_success=q["off_success"], on_success=q["on_success"],
            c1_c5=c["n_pass"]),
        honest_note=(
            "This audit being all-green is NOT an effect improvement. "
            "Mechanism activation, continuity metrics, literature grounding, "
            "prediction hit, archive md5 consistency and meta-analysis are "
            "NOT effect improvements."))
    json.dump(doc, open(os.path.join(P, "v350_audit.json"), "w",
                        encoding="utf-8"), ensure_ascii=False, indent=1,
              sort_keys=True)
    print("V350 AUDIT %d/%d all_pass %s" % (n_pass, len(checks),
                                            doc["all_pass"]))
    for x in doc["failed"]:
        print("  FAILED:", x["name"], x["detail"])
    print("fifth recompute match", fifth["match"],
          "| G", g, "L", l, "p", round(p5, 8))
    print("episodes_run 0")
    return 0 if doc["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
