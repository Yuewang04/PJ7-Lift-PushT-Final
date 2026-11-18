#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""202 - v3.34 RFC ZERO-EPISODE compliance audit.  Reads frozen artefacts
only; runs no episode and modifies nothing.
"""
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
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(PDIR, "v334_audit.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, ctr - half), 6),
            round(min(1.0, ctr + half), 6)]


def mcnemar(a, b):
    n = a + b
    return 1.0 if n == 0 else float(min(1.0, 2 * binom.cdf(min(a, b), n, .5)))


def boot_ci(d1, d2, B=10000, seed=20261107):
    rng = np.random.default_rng(seed)
    m = np.empty(B)
    for i in range(B):
        m[i] = np.concatenate((d1[rng.integers(0, len(d1), len(d1))],
                               d2[rng.integers(0, len(d2), len(d2))])).mean()
    lo, hi = np.percentile(m, [2.5, 97.5])
    return [float(lo), float(hi)]


CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append(dict(check=name, ok=bool(cond), detail=str(detail)))


def main():
    spec = J(os.path.join(PDIR, "v334_rfc_preregistration.json"))
    der = J(os.path.join(PDIR, "v334_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v334_bit_identity.json"))
    diag = J(os.path.join(PDIR, "v334_rfc_diagnosis.json"))
    sel = J(os.path.join(PDIR, "v334_dev_selection.json"))
    v = J(os.path.join(PDIR, "v334_rfc_verdict.json"))
    rep = T(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    sta = T(os.path.join(RDIR, "FINAL_STATUS_v321.md"))
    rdm = T(os.path.join(RDIR, "README_v3.md"))

    # ---- A zero-episode diagnosis / bit identity -----------------------
    ck("diagnosis ran zero episodes",
       diag["episodes_run_by_this_script"] == 0)
    ck("diagnosis read no privileged state",
       diag["privileged_state_read"] is False)
    ck("diagnosis modified no frozen result",
       diag["frozen_results_modified"] is False)
    ck("bit identity True / zero mismatch",
       bit["BIT_IDENTITY"] is True and bit["n_mismatch"] == 0)
    ck("bit identity compared full cov_curve",
       "cov_curve" in bit["compared_fields"])
    ck("calibration seeds permanently excluded",
       "PERMANENTLY EXCLUDED" in bit["note"])
    ck("over-prediction sustained on complete chunks",
       diag["v333_claim_test"]["over_prediction_sustained_on_complete"] is True)
    ck("under-prediction claim rejected",
       diag["v333_claim_test"]["under_prediction_sustained_on_complete"]
       is False)
    ck("truncation is NOT the explanation",
       diag["v333_claim_test"]["truncation_artefact_detected"] is False)
    ck("terminal boundary explicitly NOT determinable",
       "NOT DETERMINABLE" in diag["terminal_boundary"]["caveat"])
    ck("no >=0.90 start complete chunk in calibration",
       diag["terminal_boundary"][
           "n_complete_chunks_starting_at_or_above_090"] == 0)
    ck("measured direction is over-prediction",
       "OVER-prediction" in diag["v333_claim_test"]["measured_direction"])

    # ---- B runner provenance -------------------------------------------
    ck("frozen 110 sha unchanged",
       der["frozen_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("derived runner sha matches on disk",
       sha(os.path.join(ROOT, "scripts", "195_pusht_rfc.py"))
       == der["derived_sha256"])
    ck("nine exact substitutions", der["n_substitutions"] == 9)
    ck("frozen source unmodified", der["frozen_source_unmodified"] is True)
    ck("off-mode control path unchanged",
       der["off_mode_control_path_unchanged"] is True)
    h = der["honesty"]
    ck("no training / privileged state / new observation channel",
       h["training"] is False and h["privileged_state_read"] is False
       and h["new_observation_channel"] is False)
    ck("judge unchanged", h["success_judge_unchanged"] is True)
    m = der["mechanism"]
    ck("comparable segments only",
       "complete" in m["comparable_segments_only"])

    # ---- C spec ---------------------------------------------------------
    s = dict(spec)
    self_hash = s.pop("spec_sha256")
    payload = json.dumps(s, sort_keys=True, ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    ck("spec content self-hash",
       hashlib.sha256(payload).hexdigest() == self_hash)
    ck("frozen before any evaluation episode",
       spec["frozen_before_any_evaluation_episode"] is True)
    ck("zero prior v334 evaluation results",
       spec["prior_v334_evaluation_results"] == 0)
    ck("parsed seed novelty clean",
       spec["seed_novelty"]["clean"] is True
       and "PARSED" in spec["seed_novelty"]["method"])
    ck("seed novelty intersection empty",
       spec["seed_novelty"]["overlap"] == [])
    ck("19 calibration episodes before freeze",
       spec["calibration_episodes_before_freeze"] == 19)
    ck("calibration seeds blocked from evaluation",
       spec["blocked_from_evaluation"] == list(range(47000, 47008)))
    ck("four frozen clauses",
       all(k in spec["design"]["clauses"] for k in ("C1", "C2", "C3", "C4")))
    ck("mandatory official_success safety endpoint",
       spec["design"]["mandatory_safety_endpoint"]["mandatory"] is True)
    ck("mandatory publication of negative result",
       spec["design"]["mandatory_publication"][
           "publish_negative_or_boundary_result"] is True)
    ck("no confirmation-set tuning / no outcome peeking",
       spec["design"]["mandatory_publication"][
           "no_confirmation_set_tuning"] is True
       and spec["design"]["mandatory_publication"][
           "no_outcome_peeking"] is True)
    ck("spec corrects v3.33 interpretation in place",
       "FALSIFIED" in spec["correction_to_v333_interpretation"]["verdict"]
       and spec["correction_to_v333_interpretation"][
           "historical_files_untouched"] is True)
    ck("sixth prospective extension disclosed",
       "SIXTH" in spec["protocol_deviation_disclosure"][
           "prospective_new_blocks"])

    # ---- D temporal order ----------------------------------------------
    t_spec = os.path.getmtime(os.path.join(
        PDIR, "v334_rfc_preregistration.json"))
    devs = glob.glob(os.path.join(PDIR, "v334_D?_*.json"))
    blinds = glob.glob(os.path.join(PDIR, "v334_B?_*.json"))
    ck("8 DEV files", len(devs) == 8, len(devs))
    ck("4 blind files", len(blinds) == 4, len(blinds))
    ck("spec mtime before every DEV file",
       all(t_spec < os.path.getmtime(f) for f in devs))
    ck("DEV mtime before every blind file",
       all(max(os.path.getmtime(f) for f in devs)
           < os.path.getmtime(g) for g in blinds))
    ck("dev run log exists",
       os.path.isfile(os.path.join(ROOT, "logs", "v334_dev_run.log")))
    ck("blind run log exists",
       os.path.isfile(os.path.join(ROOT, "logs", "v334_blind_run.log")))

    # ---- E DEV / selection ---------------------------------------------
    ck("DEV selector checks all pass",
       sel["all_checks_pass"] is True and sel["n_checks"] >= 40)
    ck("DEV selected exactly one arm",
       sel["chosen_arm"] in ["RFC_GAIN", "RFC_CLIFF", "RFC_FULL"])
    ck("no non-degrading arm flag False",
       sel["no_nondegrading_arm"] is False)
    ck("blind hard cap equals DEV flag",
       sel["blind_verdict_hard_capped_at_tier3"] is False)
    armf = T(os.path.join(PDIR, "v334_selected_arm.txt")).strip()
    ck("selected arm file matches selection",
       armf == "%s %s" % (sel["chosen_arm"], sel["chosen_mode"]), armf)
    best = max(sel["arms"], key=lambda x: x["net"])
    ck("chosen arm has maximum frozen net",
       sel["chosen_arm"] == best["arm"] and sel["chosen_net"] == best["net"])
    ck("every DEV arm really activated",
       all(x["rfc_D1"]["n_updates_total"] > 0
           and x["rfc_D2"]["n_updates_total"] > 0 for x in sel["arms"]))
    ck("selection warns against placebo / rule tampering",
       "placebo" in sel["mandatory_activation_report"]
       and "NOT amended" in sel["mandatory_activation_report"],
       sel["mandatory_activation_report"][:80])

    # ---- F blind files --------------------------------------------------
    D = {k: J(os.path.join(PDIR, "v334_%s.json" % k))
         for k in ("B1_OFF_110", "B1_RFC", "B2_OFF_110", "B2_RFC")}
    for k, want in (("B1_OFF_110", list(range(50000, 50040))),
                    ("B1_RFC", list(range(50000, 50040))),
                    ("B2_OFF_110", list(range(51000, 51040))),
                    ("B2_RFC", list(range(51000, 51040)))):
        ck("%s 40 fresh seeds" % k,
           [r["seed"] for r in D[k]["rows"]] == want)
    ck("blind OFF is frozen 110",
       all(D[k]["version"] == "v3.21" for k in ("B1_OFF_110", "B2_OFF_110")))
    ck("blind RFC uses selected mode",
       all(D[k]["version"] == "v3.34"
           and D[k]["config"]["rfc_mode"] == sel["chosen_mode"]
           for k in ("B1_RFC", "B2_RFC")))

    # ---- G replicate statistics ----------------------------------------
    def bits(d):
        return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}

    gained, lost, dd1, dd2 = [], [], [], []
    for p, off, rfc, dd in (("B1", "B1_OFF_110", "B1_RFC", dd1),
                            ("B2", "B2_OFF_110", "B2_RFC", dd2)):
        bo, br = bits(D[off]), bits(D[rfc])
        for sd in sorted(bo):
            if br[sd] and not bo[sd]:
                gained.append(sd)
            elif bo[sd] and not br[sd]:
                lost.append(sd)
            dd.append(int(br[sd]) - int(bo[sd]))
    off_k = sum(r["success"] for k in ("B1_OFF_110", "B2_OFF_110")
                for r in D[k]["rows"])
    rfc_k = sum(r["success"] for k in ("B1_RFC", "B2_RFC")
                for r in D[k]["rows"])
    P = v["primary"]
    ck("pooled OFF count", P["off_n_success"] == off_k, off_k)
    ck("pooled RFC count", P["rfc_n_success"] == rfc_k, rfc_k)
    ck("gained / lost counts",
       P["n_gained"] == len(gained) and P["n_lost"] == len(lost),
       "%d/%d" % (len(gained), len(lost)))
    ck("McNemar exact p reproduced",
       abs(P["mcnemar_exact_p"] - round(mcnemar(len(gained), len(lost)), 8))
       < 1e-9)
    ci = boot_ci(np.asarray(dd1, float), np.asarray(dd2, float))
    ck("stratified bootstrap CI reproduced",
       all(abs(a - b) < 1e-9 for a, b in
           zip(ci, P["stratified_paired_bootstrap"]["ci95"])))
    ck("Wilson OFF reproduced", P["off_wilson95"] == wilson(off_k, 80))
    ck("Wilson RFC reproduced", P["rfc_wilson95"] == wilson(rfc_k, 80))
    c1 = bool(rfc_k >= off_k + 4)
    c2 = bool(v["arm_summaries"]["B1_RFC"]["n_success"]
              >= v["arm_summaries"]["B1_OFF"]["n_success"]
              and v["arm_summaries"]["B2_RFC"]["n_success"]
              >= v["arm_summaries"]["B2_OFF"]["n_success"])
    c3 = bool((len(gained) - len(lost)) >= 4
              and mcnemar(len(gained), len(lost)) < 0.05)
    c4 = bool(ci[0] > 0)
    ck("C1-C4 verdict reproduced",
       [v["clauses"][k]["pass"] for k in ("C1", "C2", "C3", "C4")]
       == [c1, c2, c3, c4])
    ck("n_clauses_pass reproduced",
       v["n_clauses_pass"] == int(c1 + c2 + c3 + c4))
    ck("verdict string consistent with clauses",
       (("TIER-1" in v["verdict"] and c1 and c2 and c3 and c4)
        or ("TIER-3" in v["verdict"])))

    # ---- H safety endpoint / caps ---------------------------------------
    S = v["safety_endpoint"]
    off_o = {p: sum(r["official_success"] for r in D[p + "_OFF_110"]["rows"])
             for p in ("B1", "B2")}
    rfc_o = {p: sum(r["official_success"] for r in D[p + "_RFC"]["rows"])
             for p in ("B1", "B2")}
    degraded = [p for p in ("B1", "B2") if rfc_o[p] < off_o[p]]
    ck("official_success per pool reproduced",
       all(S["per_pool"][p]["off"] == off_o[p]
           and S["per_pool"][p]["rfc"] == rfc_o[p] for p in ("B1", "B2")))
    ck("degraded pools consistent", S["degraded_pools"] == degraded)
    ck("metric artifact cap logically consistent",
       v["metric_artifact_cap_active"]
       == bool(rfc_k > off_k and len(degraded) > 0))
    ck("dev hard cap consistent",
       v["dev_hard_cap"] == sel["blind_verdict_hard_capped_at_tier3"])
    ck("safety endpoint cannot rescue primary",
       "cannot rescue" in S["status"])

    # ---- I mechanism evidence / correction ------------------------------
    ME = v["mechanism_evidence"]
    ck("activation is real (NOT a placebo)",
       ME["activation_is_real"] is True)
    ck("activation totals reproduced",
       ME["blind"]["B1"]["n_updates_total"]
       == sum(r["rfc"]["n_updates"] for r in D["B1_RFC"]["rows"])
       and ME["blind"]["B2"]["n_updates_total"]
       == sum(r["rfc"]["n_updates"] for r in D["B2_RFC"]["rows"]))
    ck("fidelity correction states v3.33 untouched",
       v["fidelity_correction"]["v333_numbers_clauses_tier_untouched"]
       is True)
    ck("report carries the in-place correction",
       "[v3.34 更正]" in rep)
    ck("report states sign reversal",
       "符号相反" in rep or "SIGN" in rep.upper())
    ck("report states terminal boundary not determinable",
       "不可判定" in rep)
    ck("report refuses placebo interpretation",
       "空白对照" in rep or "placebo" in rep.lower())

    # ---- J mandatory publication / historical numbers -------------------
    mp = v["mandatory_publication"]
    ck("negative/boundary result published",
       mp["publish_negative_or_boundary_result"] is True)
    ck("no post-hoc reselection / optional stopping",
       mp["no_post_hoc_arm_reselection"] is True
       and mp["no_optional_stopping"] is True)
    ck("historical main numbers frozen",
       mp["historical_main_numbers_frozen"] is True
       and "17/20 vs 7/20" in mp["seventh_block"]
       and "45/60" in mp["v328_pooled"])
    ck("report keeps 17/20 and 7/20", "17/20" in rep and "7/20" in rep)
    ck("report keeps p=0.012939", "0.012939" in rep)
    ck("report keeps 45/60", "45/60" in rep)
    ck("judge pathology disclosed", "0.90" in v["judge_pathology"]["note"])
    ck("literature comparability warning",
       "NOT directly comparable" in v["literature_comparability"]["note"]
       or "63.8" in v["literature_comparability"]["note"])

    # ---- K documents ----------------------------------------------------
    ck("report has section 10.33", "## 10.33 v3.34 RFC" in rep)
    ck("report section 10.33 has 9 subsections",
       all(("### 10.33.%d" % i) in rep for i in range(1, 10)))
    ck("report overview updated to 10.33", "§10.18–§10.33" in rep)
    ck("report reference to rollout fidelity",
       "gym-pusht 内部 rollout 保真度（v3.34" in rep)
    ck("status has section 12", "## 12. v3.34 RFC" in sta)
    ck("README has v3.34", "- v3.34 新增" in rdm)
    ck("CONTRIBUTION placeholders still user-filled",
       "（待填）" in T(os.path.join(RDIR, "CONTRIBUTION.md")))

    # ---- L figures ------------------------------------------------------
    try:
        from PIL import Image
        for name in ("fig_v3_v334_rfc.png", "ppt_rfc.png"):
            p = os.path.join(RDIR, name)
            im = Image.open(p)
            dpi = im.info.get("dpi", (0, 0))
            ck("%s exists / 300 DPI" % name,
               os.path.isfile(p) and abs(float(dpi[0]) - 300) < 2,
               "%s dpi=%s" % (im.size, dpi))
            ck("%s high resolution" % name,
               im.size[0] >= 2500 and im.size[1] >= 1200, im.size)
    except ImportError:
        ck("PIL available for DPI check", False)

    # ---- M deck ---------------------------------------------------------
    ppt = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    with zipfile.ZipFile(ppt) as z:
        slides = [n for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        slide_xml = b"".join(z.read(n) for n in slides)
        foot = re.findall(rb">\s*(\d{1,2}\s+/\s+\d{1,2})\s*<", slide_xml)
        dens = [int(x.decode().split("/")[-1].strip()) for x in foot]
        stale = [d for d in dens if d >= 30 and d != 45]
        ck("deck is 45 pages", len(slides) == 45, len(slides))
        ck("all footers are /45", len(stale) == 0 and len(dens) >= 40,
           "footers=%d stale=%s" % (len(dens), stale[:5]))
        ck("118 audit deck constant is 45",
           "EXPECTED_SLIDES = 45" in T(os.path.join(
               ROOT, "scripts", "118_final_audit.py")))
        rels44 = z.read("ppt/slides/_rels/slide44.xml.rels").decode(
            "utf-8", "ignore")
        img_targets = [x for x in re.findall(r'Target="([^"]+)"', rels44)
                       if "media/" in x]
        ck("slide44 embeds a real PNG, not an SVG placeholder",
           len(img_targets) == 1
           and img_targets[0].endswith(".png")
           and ("ppt/slides/" + img_targets[0].replace("\\", "/"))
           in z.namelist(), img_targets)

    # ---- N archive ------------------------------------------------------
    ar, ass = (os.path.join(ROOT, "make_v321_archive.py"),
               os.path.join(ROOT, "scripts", "make_v321_archive.py"))
    ck("archive root == scripts byte-identical", md5(ar) == md5(ass))
    ck("archive docstring has RFC", "CPE/TSA/AGP/PPRS/TIP/JCAP/RFC)" in T(ar))
    ck("archive docstring has 45-page deck", "the 45-page deck" in T(ar))
    ck("archive requires v334_selected_arm.txt",
       "v334_selected_arm.txt" in T(ar))
    ck("archive has v334 log glob", '"logs/v334_' in T(ar))

    n_pass = sum(c["ok"] for c in CHECKS)
    out = dict(kind="ZERO-EPISODE v3.34 RFC compliance audit",
               script="scripts/202_v334_audit.py",
               episodes_run_by_this_script=0,
               n_checks=len(CHECKS), n_pass=n_pass,
               n_fail=len(CHECKS) - n_pass,
               PASS=(n_pass == len(CHECKS)),
               verdict=v["verdict"],
               checks=CHECKS)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for c in CHECKS:
        if not c["ok"]:
            print("FAIL", c["check"], c["detail"])
    print("V334 AUDIT %d / %d pass" % (n_pass, len(CHECKS)))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
