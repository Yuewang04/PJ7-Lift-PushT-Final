#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""321 - V343 AUDIT.  ZERO episodes.

Independent recomputation of the blind verdict from the four raw result
files (different code path from 317), plus full provenance / seed /
criteria / publication checks.  A negative result is NOT a failure here:
the audit checks that the RIGHT answer was published, not a good answer.
"""
import glob
import hashlib
import io
import json
import os
import re
from math import comb

from PIL import Image
from scipy.stats import binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v343_audit.json")


def J(p):
    return json.load(open(p, encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows_of(d):
    return {int(r["seed"]): r for r in d["rows"]}


def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append(dict(name=name, passed=bool(cond),
                           detail=str(detail)[:240]))

    spec = J(os.path.join(PDIR, "v343_pbma_preregistration.json"))
    nov = J(os.path.join(PDIR, "v343_pbma_novelty_certificate.json"))
    der = J(os.path.join(PDIR, "v343_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v343_bit_identity_check.json"))
    desc = J(os.path.join(PDIR, "v343_dev_descriptive.json"))
    gate = J(os.path.join(PDIR, "v343_stage2_gate.json"))
    env = J(os.path.join(PDIR, "v343_runtime_env_note.json"))
    V = J(os.path.join(PDIR, "v343_verdict.json"))

    # ---- pre-registration integrity -------------------------------------
    body = dict(spec)
    self_sha = body.pop("content_self_sha256", None)
    recomputed = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, indent=2,
        sort_keys=True).encode("utf-8")).hexdigest()
    ck("312 pre-registration content_sha is self-consistent",
       self_sha is not None and recomputed == self_sha)
    ck("312 declares zero episodes and clean analytic seed novelty",
       spec["episodes_run"] == 0 and spec["seed_scan"]["clean"] is True
       and spec["seed_scan"]["overlap"] == [])
    ck("312 novelty-certificate sha matches the real certificate",
       sha(os.path.join(PDIR, "v343_pbma_novelty_certificate.json"))
       == spec["novelty_certificate_sha256"])
    ck("311 novelty certificate is orthogonal, zero-episode, 0 unresolved",
       nov["orthogonal"] is True and nov["episodes_run"] == 0
       and nov["n_unresolved"] == 0
       and nov["n_scoring_stage_alt_hits"] == 0)
    ck("311 explicitly does NOT claim post-hoc TD / hard selection novel",
       any("post-hoc TD" in s for s in nov["not_claimed_novel"])
       and any("single_frame_flip" in s for s in nov["not_claimed_novel"]))

    # ---- runner derivation ----------------------------------------------
    ck("313 derived runner sha matches the real derived file",
       sha(os.path.join(SDIR, "314_pusht_pbma.py")) == der["derived_sha256"])
    ck("313 frozen 110 sha matches the real frozen source",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_source_sha256"])
    ck("313 used exactly 9 asserted substitutions, zero episodes",
       der["n_substitutions"] == 9 and der["episodes_run"] == 0)
    rt = open(os.path.join(SDIR, "314_pusht_pbma.py"),
              encoding="utf-8").read()
    ck("only ONE behavioural change: equal-weight marginalisation, B=6",
       "0.5 * (vals[0] + vals[1])" in rt and "PBMA_B = 6" in rt
       and "--pbma-B" not in rt
       and rt.count("st_alt = ace.alt_state") == 1)
    ck("replica state is restored after marginalisation",
       "bcp.set_state(s, st)" in rt and "PBMA_STAT" in rt)
    ck("OFF path bit-identity check passes on all probe seeds",
       bit["identical"] is True and bit["n_differences"] == 0
       and bit["derived_pbma_enabled"] is False)

    # ---- runtime incident disclosure ------------------------------------
    ck("323 runtime incident disclosed BEFORE the corrected re-run",
       env["integrity"]["no_result_files_at_kill"] is True
       and env["episodes_run_by_this_script"] == 0
       and env["incident"]["observed_threads_total"] == 898)
    ck("323 declares seeds / criteria / Tier / prereg unchanged",
       all(env["integrity"][k] is True for k in
           ("seeds_unchanged", "mechanism_parameters_unchanged",
            "preregistration_file_unchanged", "criteria_and_tier_unchanged",
            "confirmation_set_untouched")))
    ck("all three run shells cap BLAS threads to 1",
       all(open(os.path.join(SDIR, s), encoding="utf-8").read().count(
           "OPENBLAS_NUM_THREADS=1") == 1
           for s in ("run_v343_cal.sh", "run_v343_dev.sh",
                     "run_v343_blind.sh")))

    # ---- no early stopping / no pooling ----------------------------------
    ck("315 DEV descriptive is NOT a gate and NOT pooled",
       desc["is_gate"] is False and desc["can_stop_blind_test"] is False
       and desc["pooled_into_primary_effect"] is False
       and desc["cal_permanently_excluded"] is True)
    g16 = open(os.path.join(SDIR, "316_v343_stage2_gate.py"),
               encoding="utf-8").read()
    ck("316 gate is integrity-only; no success-count pass condition",
       gate["integrity_only"] is True
       and gate["outcome_direction_used_as_gate"] is False
       and gate["gate_pass"] is True
       and "n_success" not in g16)
    ck("312 pipeline explicitly removes the DEV early stop",
       "NO gate" in spec["judgement"]["no_stopping_rule"]
       and "run exactly once" in spec["judgement"]["no_stopping_rule"])

    # ---- seed hygiene across ALL result files ----------------------------
    declared = set()
    for key, key2 in (("CAL_permanently_excluded", None), ("D1", None),
                      ("D2", None), ("B1", None), ("B2", None)):
        lo, hi = spec["seeds"][key]
        declared.update(range(lo, hi + 1))
    ck("312 declares exactly 200 fresh seeds",
       len(declared) == 200 == spec["seed_scan"]["n_new_seeds"])
    result_files = sorted(glob.glob(os.path.join(
        PDIR, "v343_cal_*.json")) +
        glob.glob(os.path.join(PDIR, "v343_D?_*.json")) +
        glob.glob(os.path.join(PDIR, "v343_B?_*.json")))
    ck("exactly 10 real paired result files (2 CAL + 4 DEV + 4 blind)",
       len(result_files) == 10, [os.path.basename(x) for x in result_files])
    seen = set()
    for p in result_files:
        d = J(p)
        for r in d["rows"]:
            seen.add(int(r["seed"]))
    ck("every episode seed belongs to the frozen 200-seed declaration",
       seen <= declared, "undeclared=%s" % sorted(seen - declared)[:5])
    ck("all three stages actually ran (no empty result file)",
       all(len(J(p)["rows"]) > 0 for p in result_files))

    # ---- INDEPENDENT recomputation of the blind verdict -----------------
    off_all, on_all, pools = {}, {}, {}
    for p in ("B1", "B2"):
        o, n = J(os.path.join(PDIR, "v343_%s_OFF.json" % p)), \
               J(os.path.join(PDIR, "v343_%s_ON.json" % p))
        ro, rn = rows_of(o), rows_of(n)
        assert set(ro) == set(rn)
        pools[p] = (ro, rn)
        off_all.update(ro)
        on_all.update(rn)
    N = len(off_all)
    g = sum(1 for s in off_all
            if not off_all[s]["success"] and on_all[s]["success"])
    l = sum(1 for s in off_all
            if off_all[s]["success"] and not on_all[s]["success"])
    off_s = sum(1 for s in off_all if off_all[s]["success"])
    on_s = sum(1 for s in on_all if on_all[s]["success"])
    delta = (on_s - off_s) / N
    n_d = g + l
    k = min(g, l)
    pval = 1.0 if n_d == 0 else min(
        1.0, 2.0 * sum(comb(n_d, i) for i in range(k + 1)) / (2 ** n_d))
    # Independent CI path: binomtest.proportion_ci(method='exact'),
    # mapped to the paired difference.  317 used beta.ppf directly.
    if n_d:
        cp = binomtest(g, n_d, 0.5).proportion_ci(
            confidence_level=0.95, method="exact")
        ci = [round(n_d * (2 * cp.low - 1) / N, 6),
              round(n_d * (2 * cp.high - 1) / N, 6)]
    else:
        ci = [0.0, 0.0]
    P = V["primary"]
    ck("independent recompute: N / off / on / gained / lost / delta",
       N == P["N"] and off_s == P["off_success"]
       and on_s == P["on_success"] and g == P["n_gained"]
       and l == P["n_lost"] and abs(delta - P["delta"]) < 1e-9,
       "N=%d off=%d on=%d g=%d l=%d delta=%+.6f"
       % (N, off_s, on_s, g, l, delta))
    ck("independent exact McNemar matches 317",
       abs(pval - P["mcnemar_exact_two_sided_p"]) < 1e-6,
       "independent=%.8f published=%.8f"
       % (pval, P["mcnemar_exact_two_sided_p"]))
    ck("independent exact CI matches 317",
       all(abs(a - b) < 1e-5 for a, b in zip(ci, P["delta_ci_95"])),
       "independent=%s published=%s" % (ci, P["delta_ci_95"]))

    # ---- independent C1-C5 and Tier from the FROZEN rule ----------------
    pdeltas = {}
    for p in ("B1", "B2"):
        ro, rn = pools[p]
        np_ = len(ro)
        o = sum(1 for s in ro if ro[s]["success"])
        n = sum(1 for s in rn if rn[s]["success"])
        pdeltas[p] = ((n - o) / np_, n - o)
    plans = sum(J(os.path.join(PDIR, "v343_%s_ON.json" % p))
                ["pbma"]["plans"] for p in ("B1", "B2"))
    changed = sum(J(os.path.join(PDIR, "v343_%s_ON.json" % p))
                  ["pbma"]["changed"] for p in ("B1", "B2"))
    act = changed / plans if plans else 0.0
    C = {
        "C1": bool(delta > 0),
        "C2": bool(pval < spec["judgement"]["alpha"]),
        "C3": bool(all(pdeltas[p][0] >= 0 for p in pdeltas)
                   and any(pdeltas[p][0] > 0 for p in pdeltas)),
        "C4": bool(all(pdeltas[p][1] >= -1 for p in pdeltas)),
        "C5": bool(plans > 0 and act >= 0.05),
    }
    npass = sum(C.values())
    tier = ("TIER-1 POSITIVE (5/5)" if npass == 5 else
            "TIER-2 (4/5, McNemar significant)" if (npass == 4 and C["C2"])
            else "TIER-3 NEGATIVE (%d/5)" % npass)
    ck("independent C1-C5 and Tier reproduce 317 exactly",
       C == V["criteria"]["results"]
       and npass == V["criteria"]["n_pass"]
       and tier == V["criteria"]["tier"],
       "recomputed=%s %s" % (C, tier))
    ck("312 criteria text is byte-identical to the verdict's criteria",
       spec["judgement"]["criteria"] == V["criteria"]["detail"])
    ck("317 verdict declares zero NEW episodes",
       V["episodes_run_by_this_script"] == 0)
    ck("mechanism activation rate matches the verdict",
       abs(act - V["mechanism_activation"]["changed_rate"]) < 1e-6
       and plans == V["mechanism_activation"]["plans"])
    ck("CI method disclosed as NOT comparable to earlier Wilson/Newcombe",
       "Clopper-Pearson" in P["delta_ci_method"]
       and "不可直接横向比较" in open(
           os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read())

    # ---- figures / documents / deck constants ---------------------------
    figs = ["fig_v3_v343_pbma.png", "fig_v3_v343_blind.png",
            "ppt_v343a.png", "ppt_v343b.png"]
    fig_ok = True
    for f in figs:
        p = os.path.join(REPDIR, f)
        if not os.path.isfile(p):
            fig_ok = False
            break
        im = Image.open(p)
        dpi = float(im.info.get("dpi", (0, 0))[0])
        if abs(dpi - 300.0) >= 0.5 or im.size[0] < 2000:
            fig_ok = False
    ck("all four new PNGs exist at 300 DPI and >=2000 px wide", fig_ok)
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report 10.42 / status 20 / README v3.43 bullet published",
       "## 10.42 v3.43" in rep and "## 20. v3.43" in sta
       and "- v3.43 新增" in rdm)
    ck("published text states the honest effect boundary and no Tier edits",
       "一字未改" in rep and "45/60 = 75%" in rep
       and "17/20" in rep and "p=0.012939" in rep
       and "Tier 1" in rep and "90%" in rep)
    ck("published text discloses the runtime incident",
       "线程" in rep and "v343_runtime_env_note.json" in rdm)
    aud = open(os.path.join(SDIR, "118_final_audit.py"),
               encoding="utf-8").read()
    ck("118 project audit expects 55 slides",
       "EXPECTED_SLIDES = 55" in aud)
    a1 = open(os.path.join(ROOT, "make_v321_archive.py"),
              encoding="utf-8").read()
    a2 = open(os.path.join(SDIR, "make_v321_archive.py"),
              encoding="utf-8").read()
    ck("both archive copies patched with V343_KEYS and byte-identical",
       a1 == a2 and "V343_KEYS" in a1 and "logs/v343_" in a1)
    ck("v343_final_gate.json is NOT a hard-required key (no cycle)",
       '"06_pusht/v343_final_gate.json"' not in a1)
    ck("blind start marker exists (one-and-only test was really run)",
       os.path.isfile(os.path.join(ROOT, "logs", "v343_blind_start.txt"))
       and V["blind_start_marker"] is not None)

    n_pass = sum(1 for c in checks if c["passed"])
    out = dict(version="V343 AUDIT (piBMA real-episode delivery)",
               script="scripts/321_v343_audit.py",
               episodes_run=0,
               n_checks=len(checks), n_pass=n_pass,
               all_pass=(n_pass == len(checks)),
               independent_recompute=dict(
                   N=N, off=off_s, on=on_s, gained=g, lost=l,
                   delta=round(delta, 6), mcnemar_p=round(pval, 8),
                   ci=ci, criteria=C, tier=tier,
                   activation_rate=round(act, 6)),
               checks=checks)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V343 AUDIT", n_pass, "/", len(checks), "all_pass", out["all_pass"])
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    print("episodes run by this script: 0")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
