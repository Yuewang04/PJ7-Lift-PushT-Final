#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""182 - v3.32 TIP compliance audit.  ZERO episodes, strictly read-only.

Recomputes the pre-registered statistics from frozen row-level JSON and
checks ordering, hashes, seed novelty, the perception diagnostic, the
mode=off bit-identity certificate, the DEV selection rule, the blind arm
configuration, C1-C4 / hard cap / verdict, the immutability of every
historical headline number, the GitHub literature section and comparability
warning, figure DPI and deck page count.  Writes 06_pusht/v332_audit.json.
"""
import datetime
import hashlib
import json
import math
import os
import struct
import zipfile

import numpy as np
from scipy.stats import binom

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
FROZEN110 = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def load_rel(rel):
    q = os.path.join(ROOT, rel)
    if not os.path.isfile(q):
        q = os.path.join(PDIR, rel)
    return json.load(open(q, encoding="utf-8"))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def text(p):
    return open(p, encoding="utf-8").read()


def png_info(p):
    with open(p, "rb") as f:
        d = f.read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    i, w, hh, dpi = 8, None, None, None
    while i + 8 <= len(d):
        ln = struct.unpack(">I", d[i:i + 4])[0]
        typ = d[i + 4:i + 8]
        body = d[i + 8:i + 8 + ln]
        if typ == b"IHDR":
            w, hh = struct.unpack(">II", body[:8])
        elif typ == b"pHYs":
            px, py, unit = struct.unpack(">IIB", body[:9])
            if unit == 1:
                dpi = round(px * 0.0254, 2)
        i += 12 + ln
        if typ == b"IEND":
            break
    return dict(width=w, height=hh, dpi=dpi)


def deck_pages():
    p = os.path.join(RDIR, "PJ7_v3_Pre_CAC.pptx")
    if not os.path.isfile(p):
        return -1
    with zipfile.ZipFile(p) as z:
        return len([x for x in z.namelist()
                    if x.startswith("ppt/slides/slide")
                    and x.endswith(".xml")])


def wilson(k, n, z=1.96):
    p = k / n
    den = 1.0 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, ctr - half), min(1.0, ctr + half))


def mcnemar_exact(a, b):
    n = a + b
    if n == 0:
        return 1.0
    return float(min(1.0, 2.0 * binom.cdf(min(a, b), n, 0.5)))


def stratified_bootstrap(d1, d2, B, seed):
    rng = np.random.default_rng(seed)
    means = np.empty(B, dtype=float)
    for i in range(B):
        i1 = rng.integers(0, len(d1), len(d1))
        i2 = rng.integers(0, len(d2), len(d2))
        means[i] = np.concatenate((d1[i1], d2[i2])).mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    return [float(lo), float(hi)]


def bits(d):
    return {int(r["seed"]): bool(r["success"]) for r in d["rows"]}


def main():
    checks = []

    def ck(name, ok, detail=""):
        checks.append(dict(name=name, passed=bool(ok), detail=str(detail)))

    spec = J("v332_tip_preregistration.json")
    sel = J("v332_dev_selection.json")
    v = J("v332_tip_verdict.json")
    der = J("v332_runner_derivation.json")
    dg = J("v332_perception_diagnostic.json")
    design = spec["design"]
    P = v["confirmatory_pooled"]

    # ---- zero-episode declarations ---------------------------------------
    ck("pre-registration declares zero episodes",
       spec["declarer"]["episodes_run_by_this_script"] == 0 and
       spec["frozen_before_any_evaluation_episode"] is True)
    ck("verdict / selection declare zero episodes",
       v["episodes_run_by_this_script"] == 0 and
       sel["episodes_run_by_this_script"] == 0)
    ck("perception diagnostic declares zero episodes",
       dg["episodes_rolled_out"] == 0)
    ck("runner derivation declares zero episodes",
       der["episodes_run_by_this_script"] == 0)
    ck("spec sha in verdict matches frozen file",
       v["spec_sha256"] == sha256(os.path.join(
           PDIR, "v332_tip_preregistration.json")))
    ck("selection sha in verdict matches frozen file",
       v["selection_sha256"] == sha256(os.path.join(
           PDIR, "v332_dev_selection.json")))
    ck("runner sha in verdict matches derived file",
       v["runner_sha256"] == sha256(os.path.join(SDIR, "176_pusht_tip.py")))
    p = dict(spec)
    p.pop("spec_sha256", None)
    recomputed = hashlib.sha256(json.dumps(
        p, sort_keys=True, ensure_ascii=False).encode(
            "utf-8")).hexdigest()
    ck("spec payload sha256 reproduces",
       recomputed == spec["spec_sha256"], "sha=" + recomputed[:16])

    # ---- runner provenance ------------------------------------------------
    ck("frozen 110 sha unchanged since v3.21",
       sha256(os.path.join(SDIR, "110_pusht_lbx.py")) ==
       der["frozen_sha256"] == FROZEN110)
    ck("derived 176 sha matches derivation certificate and verdict",
       sha256(os.path.join(SDIR, "176_pusht_tip.py")) ==
       der["derived_sha256"] == v["runner_sha256"])
    ck("derivation declares exactly 9 auditable substitutions",
       der["n_substitutions"] == 9 and len(der["substitutions"]) == 9)
    ck("derivation states no privileged state / training / reward label",
       der["no_privileged_state"] is True and
       der["no_training"] is True and
       der["no_reward_label"] is True and
       der["no_new_observation_channel"] is True)
    ck("spec records the offline diagnostic and derivation hashes",
       spec["offline_evidence"]["diagnostic_sha256"] == sha256(
           os.path.join(PDIR, "v332_perception_diagnostic.json")) and
       spec["runner"]["derivation_sha256"] == sha256(
           os.path.join(PDIR, "v332_runner_derivation.json")))

    # ---- offline perception diagnostic ------------------------------------
    ck("diagnostic used 4 permanently excluded seeds, 96 static frames",
       dg["calibration_seeds"] == [37000, 37001, 37002, 37003] and
       dg["n"] == 96 and
       spec["blocked_from_evaluation"][:4] == dg["calibration_seeds"])
    ck("template fit genuinely improves angle accuracy",
       dg["template_abs_err_deg"]["median"] <
       dg["moment_abs_err_deg"]["median"] / 2 and
       dg["pi_branch_agreement"] >= 0.98 and
       dg["template_iou_median"] > 0.85)
    ck("ground truth was offline-only, never in control",
       "offline" in dg["ground_truth_used"] and
       "never in control" in dg["ground_truth_used"])
    ck("smoke seeds are declared and permanently excluded",
       spec["blocked_from_evaluation"][4:8] ==
       [37004, 37005, 37006, 37007])

    # ---- seeds / judge -----------------------------------------------------
    ck("rigorous seed-set novelty test is clean",
       spec["seed_novelty"]["clean"] is True and
       spec["seed_novelty"]["overlap"] == [] and
       spec["seed_novelty"]["n_historical_declared_seeds"] > 1000)
    ck("no v3.32 evaluation result existed at freeze time",
       spec["prior_v332_evaluation_results"] == 0)
    j = design["judge"]
    ck("success criterion is byte-identical to the seventh block",
       j["COV_TH"] == 0.90 and j["HOLD_STEPS"] == 5 and
       j["MAX_STEPS"] == 300 and j["CAM"] == 96)
    pools = design["stage1_dev"]["pools"]
    bpools = design["stage2_blind"]["pools"]
    allnew = set(pools["D1"] + pools["D2"] + bpools["B1"] + bpools["B2"])
    ck("all four evaluation pools have 40 unique fresh seeds",
       all(len(x) == 40 and len(set(x)) == 40
           for x in (pools["D1"], pools["D2"],
                     bpools["B1"], bpools["B2"])) and
       len(allnew) == 160)
    ck("calibration / smoke seeds do not collide with evaluation pools",
       not (set(spec["blocked_from_evaluation"]) & allnew))

    # ---- ordering ----------------------------------------------------------
    dev_log = os.path.join(ROOT, "logs", "v332_dev_run.log")
    blind_log = os.path.join(ROOT, "logs", "v332_blind_run.log")
    ck("DEV and blind run logs exist",
       os.path.isfile(dev_log) and os.path.isfile(blind_log))
    if os.path.isfile(dev_log):
        ck("DEV log records the frozen spec sha",
           v["spec_sha256"][:16] in text(dev_log))
    if os.path.isfile(blind_log):
        bl = text(blind_log)
        ck("blind log records frozen spec sha and selection sha",
           v["spec_sha256"][:16] in bl and
           v["selection_sha256"][:16] in bl)
        ck("blind log records the single DEV-selected arm and mode",
           v["selected_arm"] in bl and v["selected_mode"] in bl)
    sm = os.path.getmtime(os.path.join(
        PDIR, "v332_tip_preregistration.json"))
    dm = os.path.getmtime(dev_log) if os.path.isfile(dev_log) else 0
    bm = os.path.getmtime(blind_log) if os.path.isfile(blind_log) else 0
    ck("spec mtime < DEV log mtime", sm < dm)
    ck("DEV log mtime < blind log mtime", dm < bm)
    ck("DEV and blind done markers exist",
       os.path.isfile(os.path.join(ROOT, "logs", "v332_dev_done.txt")) and
       os.path.isfile(os.path.join(ROOT, "logs", "v332_blind_done.txt")))

    # ---- DEV arms ----------------------------------------------------------
    ok = True
    for k, fn in sel["files"].items():
        d = load_rel(fn)
        pool = set(pools["D1"] if k.startswith("D1") else pools["D2"])
        good = (len(d["rows"]) == 40 and
                set(int(r["seed"]) for r in d["rows"]) == pool)
        if k.endswith("OFF_110"):
            good &= d["version"] == "v3.21"
        else:
            good &= d["version"] == "v3.32"
            mode = str(d["tip"]["mode"])
            if k.endswith("TIP_OFF"):
                good &= mode == "off"
            else:
                arm = k.split("_", 1)[1]
                good &= (mode == spec["arms"][arm]["mode"] and
                         int(d["tip"]["k"]) == 72)
        ok &= bool(good)
    ck("all 9 DEV arms have 40 correct seeds and correct configs", ok)
    drift = sel["implementation_drift_certificate"]
    ck("mode=off bit-identity certificate is valid (incl. reward curves)",
       drift["valid"] and drift["success_bit_mismatch"] == 0 and
       drift["max_coverage_max_abs_diff"] < 1e-9 and
       drift["reward_curve_mismatch"] == 0)

    # ---- selection rule recomputed ----------------------------------------
    o1, o2 = sel["off_success"]["D1"], sel["off_success"]["D2"]
    recomputed = []
    for t in sel["dev_table"]:
        net = (t["d1_success"] - o1) + (t["d2_success"] - o2)
        elig = bool(t["d1_success"] >= o1 and t["d2_success"] >= o2)
        recomputed.append((t["net"] == net and t["eligible"] == elig))
    ck("DEV table net / eligible fields reproduce the frozen rule",
       all(recomputed))
    order = ["TIP_FLIP", "TIP_ANGLE", "TIP_FULL"]
    elig = [t for t in sel["dev_table"] if t["eligible"]]
    pool = elig if elig else sel["dev_table"]
    best = sorted(pool, key=lambda t: (-t["net"], order.index(t["arm"])))[0]
    ck("chosen arm reproduces the frozen max-net / tie rule",
       best["arm"] == sel["chosen"]["arm"] and
       best["mode"] == sel["chosen"]["mode"])
    ck("no_nondegrading_arm / hard_cap flags match eligibility",
       sel["no_nondegrading_arm"] == (len(elig) == 0) and
       sel["hard_cap_active"] == (len(elig) == 0) and
       v["hard_cap_active"] == (len(elig) == 0))
    ck("DEV selection used no blind seeds, no p-values",
       sel["blind_seeds_used_for_selection"] is False and
       sel["p_values_used_for_selection"] is False)
    ck("a non-degrading DEV arm existed (hard cap NOT triggered)",
       len(elig) >= 1 and v["hard_cap_active"] is False)

    # ---- blind arms --------------------------------------------------------
    bd = {k: load_rel(fn) for k, fn in v["files"].items()}
    ok = True
    for k, d in bd.items():
        pp = set(bpools["B1"] if k.startswith("B1") else bpools["B2"])
        ok &= (len(d["rows"]) == 40 and
               set(int(r["seed"]) for r in d["rows"]) == pp)
        if k.endswith("_TIP"):
            ok &= (d["version"] == "v3.32" and
                   str(d["tip"]["mode"]) == v["selected_mode"] and
                   int(d["tip"]["k"]) == 72)
        else:
            ok &= d["version"] == "v3.21"
    ck("all 4 blind arms have 40 correct seeds / configs / chosen arm", ok)
    dev_all = set(pools["D1"] + pools["D2"])
    blind_all = set(bpools["B1"] + bpools["B2"])
    ck("DEV and blind seed sets are disjoint",
       not (dev_all & blind_all) and len(dev_all) == 80 and
       len(blind_all) == 80)

    # ---- recompute statistics ---------------------------------------------
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for off, tip, gg, ll, dd in (
            (bd["B1_OFF"], bd["B1_TIP"], g1, l1, d1),
            (bd["B2_OFF"], bd["B2_TIP"], g2, l2, d2)):
        bo, bp = bits(off), bits(tip)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(bd["B1_OFF"]["n_success"] + bd["B2_OFF"]["n_success"])
    tip_k = int(bd["B1_TIP"]["n_success"] + bd["B2_TIP"]["n_success"])
    p_mc = mcnemar_exact(len(gained), len(lost))
    ci = stratified_bootstrap(np.asarray(d1, float), np.asarray(d2, float),
                              10000, 20261107)
    ck("pooled success counts reproduce from rows",
       P["off_n_success"] == off_k and P["tip_n_success"] == tip_k)
    ck("gained / lost seed lists reproduce from rows",
       P["gained_seeds"] == gained and P["lost_seeds"] == lost)
    ck("McNemar exact p reproduces",
       abs(P["mcnemar_exact_p"] - round(p_mc, 8)) < 1e-7)
    ck("stratified paired bootstrap CI reproduces (B=10000, seed=20261107)",
       all(abs(a - b) < 1e-9 for a, b in
           zip(P["stratified_paired_bootstrap"]["ci95"], ci)))
    ck("Wilson intervals reproduce",
       all(abs(a - b) < 1e-6 for a, b in
           zip(P["off_wilson95"], wilson(off_k, 80))) and
       all(abs(a - b) < 1e-6 for a, b in
           zip(P["tip_wilson95"], wilson(tip_k, 80))))

    cl = v["criteria"]
    c1 = tip_k >= off_k + 4
    c2 = (bd["B1_TIP"]["n_success"] >= bd["B1_OFF"]["n_success"] and
          bd["B2_TIP"]["n_success"] >= bd["B2_OFF"]["n_success"])
    c3 = ((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = ci[0] > 0
    ck("C1-C4 reproduce from frozen rows",
       [cl[k]["pass"] for k in ("C1", "C2", "C3", "C4")] ==
       [c1, c2, c3, c4])
    n_pass = int(c1 + c2 + c3 + c4)
    ck("n_pass reproduces", v["n_pass"] == n_pass)
    cap = sel["hard_cap_active"]
    expected = ("TIER-1 SUPPORT (4/4)" if n_pass == 4 and not cap else
                "TIER-3 CAPPED (4/4, no DEV-nondegrading arm)"
                if n_pass == 4 and cap else
                "TIER-3 BOUNDARY (%d/4)" % n_pass if n_pass >= 1 else
                "TIER-3 NEGATIVE (0/4)")
    ck("verdict string matches the pre-frozen rule (incl. hard cap)",
       v["verdict"] == expected, "expected " + expected)
    R = v["external_replication"]
    ck("external replication is descriptive, 80 fresh seeds, matches OFF",
       "DESCRIPTIVE ONLY" in R["status"] and R["n"] == 80 and
       R["n_success"] == off_k and "NEVER" in R["status"])
    S = v["secondary_endpoint"]
    ck("secondary endpoint is labelled non-rescuing and both deltas > 0",
       "CANNOT rescue" in S["status"] and
       S["B1"]["delta"] > 0 and S["B2"]["delta"] > 0 and
       "TERMINAL DWELL" in S["note"])
    ME = v["mechanism_evidence"]
    ck("template fit actually ran in both blind pools with zero fallback",
       ME["B1"]["tip_template_fits"] > 1000 and
       ME["B2"]["tip_template_fits"] > 1000 and
       ME["B1"]["tip_template_fallbacks"] == 0 and
       ME["B2"]["tip_template_fallbacks"] == 0 and
       ME["B1"]["tip_mean_fit_iou"] > 0.85)
    ck("mandatory publication and protocol disclosure are verbatim",
       v["mandatory_publication"] == design["publication"] and
       v["protocol_deviation_disclosure"] ==
       spec["protocol_deviation_disclosure"])
    ck("fifth deviation AND the misused-calibration-seed note are disclosed",
       "第五次" in text(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")) and
       "33000..33003" in spec["protocol_deviation_disclosure"])
    ck("verdict states what it does NOT change",
       "UNCHANGED" in v["what_this_changes"])

    # ---- historical numbers immutable -------------------------------------
    h7 = J("v321_holdout7_formal.json")
    ck("seventh confirmation block still 17/20 vs 7/20",
       h7["conditions"]["LBX_FROZEN"]["n_success"] == 17 and
       h7["conditions"]["OCVC_10_DRBH"]["n_success"] == 7)
    v28 = J("v328_cpe_verdict.json")
    ck("v3.28 pooled 45/60 and primary Tier 1 unchanged",
       v28["pooled"]["lbx"] == "45/60" and
       v28["primary_immutable"]["verdict"] == "UNCHANGED" and
       abs(float(v28["primary_immutable"]["mcnemar_p"]) -
           0.012939) < 1e-5)
    ck("v3.29 / v3.30 / v3.31 verdicts unchanged",
       J("v329_tsa_verdict.json")["verdict"] ==
       "TIER-3 BOUNDARY (1/4)" and
       J("v330_agp_verdict.json")["verdict"] ==
       "TIER-3 NEGATIVE (0/4)" and
       J("v331_pprs_verdict.json")["verdict"] ==
       "TIER-3 NEGATIVE (0/4)")

    # ---- literature / comparability ---------------------------------------
    ck("five public sources recorded with URLs in spec and verdict",
       len(spec["motivation"]["literature"]) == 5 and
       len(v["literature"]) == 5 and
       all("url" in x and x["url"].startswith("http")
           for x in v["literature"]))
    ck("comparability warning is verbatim and states non-comparability",
       v["comparability_warning"] ==
       spec["motivation"]["comparability_warning"] and
       "NOT directly comparable" in v["comparability_warning"])
    rep = text(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    ck("report contains section 10.31 with verdict and chosen arm",
       "## 10.31 v3.32 TIP" in rep and v["verdict"] in rep and
       v["selected_arm"] in rep)
    ck("report has the related-work subsection and warning",
       "### 10.31.2" in rep and "指标可比性警告" in rep and
       "arXiv:2608.18227" in rep)
    ck("report references list includes the public PushT works",
       "PushT 公开工作与基线（v3.32" in rep)
    ck("report updated the section-range overview",
       "§10.18–§10.31" in rep)
    ck("report states the terminal-dwell causal conclusion",
       "终局保持" in rep and "不是由角度估计误差" in rep)
    ck("FINAL_STATUS has section 10",
       "## 10. v3.32 TIP" in text(os.path.join(
           RDIR, "FINAL_STATUS_v321.md")))
    ck("README has the v3.32 entry",
       "- v3.32 新增" in text(os.path.join(RDIR, "README_v3.md")))

    # ---- figures, deck, archive -------------------------------------------
    f1 = png_info(os.path.join(RDIR, "fig_v3_v332_tip.png"))
    f2 = png_info(os.path.join(RDIR, "ppt_tip.png"))
    ck("report figure is >=4000 px wide at 300 DPI",
       f1["width"] >= 4000 and f1["dpi"] >= 299)
    ck("PPT asset is 300 DPI",
       f2["width"] >= 3000 and f2["dpi"] >= 299)
    ck("deck is 43 pages", deck_pages() == 43, "pages=%d" % deck_pages())
    ck("118 audit deck constant is 43",
       "EXPECTED_SLIDES = 43" in text(os.path.join(
           SDIR, "118_final_audit.py")))
    ar = text(os.path.join(ROOT, "make_v321_archive.py"))
    ck("archive docstring mentions 43-page deck and TIP",
       "43-page deck" in ar and "TIP" in ar)
    ck("v332 selected-arm file is in the archive PATS",
       '"06_pusht/v332_selected_arm.txt"' in ar)
    ck("root and scripts archive copies are byte-identical",
       sha256(os.path.join(ROOT, "make_v321_archive.py")) ==
       sha256(os.path.join(SDIR, "make_v321_archive.py")))

    n = len(checks)
    npass = sum(c["passed"] for c in checks)
    out = dict(
        version="v3.32", script="scripts/182_v332_audit.py",
        kind="ZERO-EPISODE READ-ONLY COMPLIANCE AUDIT",
        episode_count=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        n_checks=n, n_pass=npass, all_pass=(npass == n),
        checks=checks,
        spec_sha256=sha256(os.path.join(
            PDIR, "v332_tip_preregistration.json")),
        verdict_sha256=sha256(os.path.join(
            PDIR, "v332_tip_verdict.json")),
        note="Additive to 118 final audit, 159 v3.29, 166 v3.30 and "
             "174 v3.31 audits; those frozen results are neither modified "
             "nor replaced.")
    json.dump(out, open(os.path.join(PDIR, "v332_audit.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("V332 AUDIT", npass, "/", n, "pass")
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    assert npass == n, "v3.32 audit FAILED"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
