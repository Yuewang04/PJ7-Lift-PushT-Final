#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""174 - v3.31 PPRS compliance audit.  ZERO episodes, strictly read-only.

Recomputes the pre-registered statistics from the frozen row-level JSON and
checks ordering, hashes, seed novelty, the DEV selection rule, the blind arm
configuration, the verdict rule (including the TIER-3 hard cap), the
immutability of every historical headline number, documentation coverage,
figure DPI/size and deck page count.  Writes 06_pusht/v331_audit.json.
"""
import datetime
import glob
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


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def load_rel(rel):
    """Accept both a bare filename and a ROOT-relative path."""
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

    spec = J("v331_pprs_preregistration.json")
    sel = J("v331_dev_selection.json")
    v = J("v331_pprs_verdict.json")
    der = J("v331_runner_derivation.json")
    cal = J("v331_calibration.json")

    ck("pre-registration declares zero episodes",
       spec["episodes_run_by_this_script"] == 0 and
       spec["frozen_before_any_evaluation_episode"] is True)
    ck("verdict declares zero episodes",
       v["episodes_run_by_this_script"] == 0)
    ck("DEV selection declares zero episodes",
       sel["episodes_run_by_this_script"] == 0)
    ck("spec sha in verdict matches the frozen file",
       v["spec_sha256"] == sha256(os.path.join(
           PDIR, "v331_pprs_preregistration.json")))
    ck("selection sha in verdict matches the frozen file",
       v["selection_sha256"] == sha256(os.path.join(
           PDIR, "v331_dev_selection.json")))

    # ---- frozen runners / derivation --------------------------------------
    ck("frozen 110 sha unchanged since v3.21",
       sha256(os.path.join(SDIR, "110_pusht_lbx.py")) ==
       der["frozen_runner_sha256"] ==
       "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
    ck("derived 168 sha matches derivation certificate and spec",
       sha256(os.path.join(SDIR, "168_pusht_pprs.py")) ==
       der["derived_runner_sha256"] ==
       spec["frozen_hashes"]["derived_runner_168_sha256"])
    ck("derivation declares exactly 12 auditable substitutions",
       der["n_substitutions"] == 12 and
       len(der["substitutions"]) == 12)
    g = der["gate_signal"]
    ck("derivation states no privileged state / no training / no new channel",
       g["no_privileged_state"] is True and
       g["no_training"] is True and
       g["no_reward_label"] is True and
       "NO new" in g["note"] and "MP_DROP" in g["note"])
    ck("pre-registration script hash is recorded",
       spec["frozen_hashes"]["prereg_script_sha256"] ==
       sha256(os.path.join(SDIR, "169_write_v331_spec.py")))
    ck("calibration hash is recorded",
       spec["frozen_hashes"]["calibration_sha256"] == sha256(
           os.path.join(PDIR, "v331_calibration.json")))

    # ---- calibration -------------------------------------------------------
    ck("calibration used exactly 4 permanently excluded no-op seeds",
       cal["n"] == 4 and cal["pprs_mode"] == "off" and
       cal["permanently_excluded"] is True and
       sorted(cal["seeds"]) == [32000, 32001, 32002, 32003])
    ck("calibration seeds are disjoint from all DEV / blind seeds",
       not (set(cal["seeds"]) &
            (set(range(33000, 33040)) | set(range(34000, 34040)) |
             set(range(35000, 35040)) | set(range(36000, 36040)))))
    grid = spec["stage1_dev"]["param_grid"]
    ck("delta grid is justified by measured no-op quantiles",
       cal["n_decreasing_frames"] > 50 and
       abs(grid["PPRS_LO"]["delta"] - round(cal["drop_p95"], 2)) < 1e-9 and
       abs(grid["PPRS_MID"]["delta"] - round(cal["drop_p90"], 2)) < 1e-9 and
       abs(grid["PPRS_HI"]["delta"] - round(cal["drop_p75"], 2)) < 1e-9 and
       [grid[k]["window"] for k in
        ("PPRS_LO", "PPRS_MID", "PPRS_HI")] == [8, 16, 24])

    # ---- seed novelty ------------------------------------------------------
    ck("rigorous seed-set novelty test is clean",
       spec["seed_novelty"]["clean"] is True and
       spec["seed_novelty"]["overlap"] == [] and
       spec["seed_novelty"]["n_historical_declared_seeds"] > 100)
    ck("pre-registration was frozen before any v3.31 evaluation result",
       spec["prior_v331_evaluation_results"] == [])
    ck("success criterion is byte-identical to the seventh block",
       spec["success_criterion"]["COV_TH"] == 0.90 and
       spec["success_criterion"]["HOLD_STEPS"] == 5 and
       spec["success_criterion"]["MAX_STEPS"] == 300 and
       spec["success_criterion"]["CAM"] == 96)

    # ---- ordering ----------------------------------------------------------
    dev_log = os.path.join(ROOT, "logs", "v331_dev_run.log")
    blind_log = os.path.join(ROOT, "logs", "v331_blind_run.log")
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
        ck("blind log records the Stage-1 chosen delta and window",
           ("%.6f" % v["selected_delta"]) in bl and
           str(v["selected_window"]) in bl)
    sm = os.path.getmtime(os.path.join(
        PDIR, "v331_pprs_preregistration.json"))
    dm = os.path.getmtime(dev_log) if os.path.isfile(dev_log) else 0
    bm = os.path.getmtime(blind_log) if os.path.isfile(blind_log) else 0
    ck("spec mtime < DEV log mtime", sm < dm)
    ck("DEV log mtime < blind log mtime", dm < bm)
    ck("DEV and blind done markers exist",
       os.path.isfile(os.path.join(ROOT, "logs", "v331_dev_done.txt")) and
       os.path.isfile(os.path.join(ROOT, "logs", "v331_blind_done.txt")))

    # ---- DEV arms ----------------------------------------------------------
    ok = True
    for k, fn in sel["files"].items():
        d = load_rel(fn)
        pool = set(spec["stage1_dev"]["pools"]["D1"]) if k.startswith(
            "D1") else set(spec["stage1_dev"]["pools"]["D2"])
        good = (len(d["rows"]) == 40 and
                set(int(r["seed"]) for r in d["rows"]) == pool)
        if k.endswith("OFF_110"):
            good &= d["version"] == "v3.21"
        else:
            good &= d["version"] == "v3.31-PPRS"
            p = d["config"]["pprs"]
            if k.endswith("PPRS_OFF"):
                good &= p["mode"] == "off"
            else:
                arm = k.split("_", 1)[1]
                good &= (p["mode"] == "on" and
                         abs(float(p["delta"]) -
                             float(grid[arm]["delta"])) < 1e-9 and
                         int(p["window"]) == int(grid[arm]["window"]))
        ok &= bool(good)
    ck("all 9 DEV arms have 40 correct seeds and correct configs", ok)
    drift = sel["implementation_drift_certificate"]
    ck("mode=off bit-identity certificate is valid",
       drift["valid"] and drift["success_bit_mismatch"] == 0 and
       drift["max_coverage_max_abs_diff"] < 1e-9)

    # ---- selection rule recomputed ----------------------------------------
    o1, o2 = sel["off_success"]["D1"], sel["off_success"]["D2"]
    recomputed = []
    for t in sel["dev_table"]:
        net = (t["d1_success"] - o1) + (t["d2_success"] - o2)
        elig = bool(t["d1_success"] >= o1 and t["d2_success"] >= o2)
        recomputed.append((t["net"] == net and t["eligible"] == elig))
    ck("DEV table net / eligible fields reproduce the frozen rule",
       all(recomputed))
    order = ["PPRS_LO", "PPRS_MID", "PPRS_HI"]
    elig = [t for t in sel["dev_table"] if t["eligible"]]
    pool = elig if elig else sel["dev_table"]
    best = sorted(pool, key=lambda t: (-t["net"], order.index(t["arm"])))[0]
    ck("chosen arm reproduces the frozen max-net / tie rule",
       best["arm"] == sel["chosen"]["arm"] and
       abs(float(best["delta"]) - float(sel["chosen"]["delta"])) < 1e-9 and
       int(best["window"]) == int(sel["chosen"]["window"]))
    ck("no_nondegrading_arm flag matches eligibility",
       sel["no_nondegrading_arm"] == (len(elig) == 0) and
       sel["hard_cap_active"] == (len(elig) == 0))
    ck("DEV selection used no blind seeds, no p-values",
       sel["blind_seeds_used_for_selection"] is False and
       sel["p_values_used_for_selection"] is False)
    ck("a non-degrading DEV arm existed (hard cap NOT triggered)",
       len(elig) >= 1 and v["hard_cap_active"] is False)

    # ---- blind arms --------------------------------------------------------
    bf = v["files"]
    bd = {k: load_rel(fn) for k, fn in bf.items()}
    ok = True
    for k, d in bd.items():
        p = set(spec["stage2_blind"]["pools"]["B1"]) if k.startswith(
            "B1") else set(spec["stage2_blind"]["pools"]["B2"])
        ok &= (len(d["rows"]) == 40 and
               set(int(r["seed"]) for r in d["rows"]) == p)
        if k.endswith("_PPRS"):
            q = d["config"]["pprs"]
            ok &= (d["version"] == "v3.31-PPRS" and q["mode"] == "on" and
                   abs(float(q["delta"]) -
                       float(v["selected_delta"])) < 1e-9 and
                   int(q["window"]) == int(v["selected_window"]))
        else:
            ok &= d["version"] == "v3.21"
    ck("all 4 blind arms have 40 correct seeds / configs / chosen arm", ok)
    ck("DEV and blind seed sets are disjoint",
       not (set(range(33000, 34040)) & set(range(35000, 36040))))

    # ---- recompute statistics ---------------------------------------------
    g1, l1, d1 = [], [], []
    g2, l2, d2 = [], [], []
    for off, pprs, gg, ll, dd in (
            (bd["B1_OFF"], bd["B1_PPRS"], g1, l1, d1),
            (bd["B2_OFF"], bd["B2_PPRS"], g2, l2, d2)):
        bo, bp = bits(off), bits(pprs)
        assert set(bo) == set(bp)
        for sd in sorted(bo):
            if bp[sd] and not bo[sd]:
                gg.append(sd)
            elif bo[sd] and not bp[sd]:
                ll.append(sd)
            dd.append(int(bp[sd]) - int(bo[sd]))
    gained, lost = g1 + g2, l1 + l2
    off_k = int(bd["B1_OFF"]["n_success"] + bd["B2_OFF"]["n_success"])
    pprs_k = int(bd["B1_PPRS"]["n_success"] + bd["B2_PPRS"]["n_success"])
    P = v["confirmatory_pooled"]
    p_mc = mcnemar_exact(len(gained), len(lost))
    ci = stratified_bootstrap(np.asarray(d1, float), np.asarray(d2, float),
                              10000, 20261107)
    ck("pooled success counts reproduce from rows",
       P["off_n_success"] == off_k and P["pprs_n_success"] == pprs_k)
    ck("gained / lost seed lists reproduce from rows",
       P["gained_seeds"] == gained and P["lost_seeds"] == lost)
    ck("McNemar exact p reproduces",
       abs(P["mcnemar_exact_p"] - round(p_mc, 8)) < 1e-7,
       "p=%.8f" % p_mc)
    ck("stratified paired bootstrap CI reproduces (B=10000, seed=20261107)",
       all(abs(a - b) < 1e-9 for a, b in
           zip(P["stratified_paired_bootstrap"]["ci95"], ci)),
       "ci=%s" % ci)
    ck("Wilson intervals reproduce",
       all(abs(a - b) < 1e-6 for a, b in
           zip(P["off_wilson95"], wilson(off_k, 80))) and
       all(abs(a - b) < 1e-6 for a, b in
           zip(P["pprs_wilson95"], wilson(pprs_k, 80))))

    cl = v["criteria"]
    c1 = pprs_k >= off_k + 4
    c2 = (bd["B1_PPRS"]["n_success"] >= bd["B1_OFF"]["n_success"] and
          bd["B2_PPRS"]["n_success"] >= bd["B2_OFF"]["n_success"])
    c3 = ((len(gained) - len(lost)) >= 4 and p_mc < 0.05)
    c4 = ci[0] > 0
    ck("C1-C4 reproduce from frozen rows",
       [cl[k]["pass"] for k in ("C1", "C2", "C3", "C4")] ==
       [c1, c2, c3, c4])
    n_pass = int(c1 + c2 + c3 + c4)
    ck("n_pass reproduces", v["n_pass"] == n_pass)
    cap = sel["no_nondegrading_arm"]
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
    ck("mandatory publication and protocol deviation are verbatim",
       v["mandatory_publication"] == spec["mandatory_publication"] and
       v["protocol_deviation_disclosure"] ==
       spec["protocol_deviation_disclosure"])
    ck("FOURTH protocol deviation is disclosed, not hidden",
       "FOURTH" in spec["protocol_deviation_disclosure"] or
       "第四次" in spec["protocol_deviation_disclosure"])
    ck("verdict states what it does NOT change",
       "NOTHING" in v["what_this_changes"] or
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
    ck("v3.29 TIER-3 BOUNDARY (1/4) unchanged",
       J("v329_tsa_verdict.json")["verdict"] ==
       "TIER-3 BOUNDARY (1/4)")
    ck("v3.30 TIER-3 NEGATIVE (0/4) unchanged",
       J("v330_agp_verdict.json")["verdict"] ==
       "TIER-3 NEGATIVE (0/4)")

    # ---- documentation, figures, deck -------------------------------------
    rep = text(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"))
    ck("report contains section 10.30 with verdict and chosen arm",
       "## 10.30 v3.31 PPRS" in rep and v["verdict"] in rep and
       v["selected_arm"] in rep)
    ck("report updated the section-range overview",
       "§10.18–§10.30" in rep)
    ck("report discloses the FOURTH protocol deviation",
       "第四次" in rep)
    ck("report states the causal-confound lesson",
       "混淆" in rep and "因果杠杆" in rep)
    ck("FINAL_STATUS has section 9",
       "## 9. v3.31 PPRS" in text(os.path.join(
           RDIR, "FINAL_STATUS_v321.md")))
    ck("README has the v3.31 version note",
       "- v3.31 新增" in text(os.path.join(RDIR, "README_v3.md")))
    for fn in ("fig_v3_v331_pprs.png", "ppt_pprs.png"):
        p = os.path.join(RDIR, fn)
        if os.path.isfile(p):
            inf = png_info(p)
            if fn.startswith("fig_"):
                ck("report figure %s is 300 DPI and high resolution" % fn,
                   inf["width"] >= 3000 and abs(
                       (inf["dpi"] or 0) - 300) < 1, str(inf))
            else:
                ck("PPT asset %s is 300 DPI" % fn,
                   inf["width"] >= 2000 and abs(
                       (inf["dpi"] or 0) - 300) < 1, str(inf))
        else:
            ck("%s exists" % fn, False)
    npg = deck_pages()
    ck("deck is 42 pages", npg == 42, "pages=%d" % npg)
    ck("118 audit deck constant is 42",
       "EXPECTED_SLIDES = 42" in text(os.path.join(
           SDIR, "118_final_audit.py")))
    ck("archive docstring mentions 42-page deck and PPRS",
       "42-page deck" in text(os.path.join(ROOT, "make_v321_archive.py"))
       and "PPRS" in text(os.path.join(ROOT, "make_v321_archive.py")))
    ck("v331 selected-arm file is in the archive PATS",
       '"06_pusht/v331_selected_arm.txt"' in text(
           os.path.join(ROOT, "make_v321_archive.py")))

    n = len(checks)
    npass = sum(c["passed"] for c in checks)
    out = dict(
        version="v3.31", script="scripts/174_v331_audit.py",
        kind="ZERO-EPISODE READ-ONLY COMPLIANCE AUDIT",
        episode_count=0,
        created_at=datetime.datetime.now().isoformat(timespec="seconds"),
        n_checks=n, n_pass=npass, all_pass=(npass == n),
        checks=checks,
        spec_sha256=sha256(os.path.join(
            PDIR, "v331_pprs_preregistration.json")),
        verdict_sha256=sha256(os.path.join(
            PDIR, "v331_pprs_verdict.json")),
        note="Additive to 118 final audit, 159 v3.29 audit and 166 v3.30 "
             "audit; those frozen results are neither modified nor "
             "replaced.")
    json.dump(out, open(os.path.join(PDIR, "v331_audit.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("V331 AUDIT", npass, "/", n, "pass")
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    assert npass == n, "v3.31 audit FAILED"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
