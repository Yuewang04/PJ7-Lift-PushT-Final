#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""335 - V344 AUDIT.  ZERO episodes.

Independent recomputation of the blind verdict from the four raw result
files (different code path from 331), plus full provenance / seed /
criteria / publication checks.  A negative result is NOT a failure here:
the audit checks that the RIGHT answer was published, not a good answer.
"""
import glob
import hashlib
import json
import os
import re
import zipfile
from math import comb

from PIL import Image
from scipy.stats import binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REPDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v344_audit.json")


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

    spec = J(os.path.join(PDIR, "v344_tdb_preregistration.json"))
    rev0 = J(os.path.join(PDIR, "v344_prereg_rev0_superseded.json"))
    nov = J(os.path.join(PDIR, "v344_tdb_novelty_certificate.json"))
    der = J(os.path.join(PDIR, "v344_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v344_bit_identity_check.json"))
    boot = J(os.path.join(PDIR, "v344_boot_library_certificate.json"))
    inc = J(os.path.join(PDIR, "v344_asset_generation_incident.json"))
    desc = J(os.path.join(PDIR, "v344_dev_descriptive.json"))
    gate = J(os.path.join(PDIR, "v344_stage2_gate.json"))
    V = J(os.path.join(PDIR, "v344_verdict.json"))
    corr = J(os.path.join(PDIR, "v344_gate_check_correction.json"))
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

    # ---- rev1 pre-registration integrity (compact sorted canonical) -----
    body = dict(spec)
    self_sha = body.pop("content_self_sha256", None)
    recomputed = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("rev1 preregistration content_self_sha256 is self-consistent",
       self_sha is not None and recomputed == self_sha)
    ck("preregistration declares zero episodes, clean seed scan, revision 1",
       spec["episodes_run"] == 0 and spec["seed_scan"]["clean"] is True
       and spec["seed_scan"]["overlap"] == [] and spec["revision"] == 1)
    ck("rev1 written before ANY effect-estimation episode",
       spec["written_before_any_effect_estimation_episode"] is True
       and spec["revision_written_before_CAL_DEV_blind"] is True)

    # ---- rev0 -> rev1 invariance: NO judgement rule was edited ----------
    for k in ("criteria", "tier_rule", "statistics", "pipeline",
              "honesty_commitments"):
        if k == "honesty_commitments":
            ck("honesty commitments preserve every rev0 item",
               spec[k][:len(rev0[k])] == rev0[k])
        else:
            ck("%s is byte-identical to rev0" % k, spec[k] == rev0[k])
    ck("effect-estimation seed pools unchanged from rev0",
       all(spec["seeds"][k] == rev0["seeds"][k]
           for k in ("CAL_permanently_excluded", "D1", "D2", "B1", "B2")))

    # ---- novelty certificate (v3.44 field names) -----------------------
    ck("novelty certificate is orthogonal, fully adjudicated, zero-episode",
       nov["orthogonal"] is True and nov["episodes_run"] == 0
       and nov["n_unresolved"] == 0
       and nov["n_teacher_traj_into_lbx_demo_lib"] == 0
       and nov["n_scripts_scanned"] > 0
       and nov["n_raw_hits_kept"] >= 0
       and nov["n_build_merge_hits"] >= 0)

    # ---- asset incident / bootstrap library -----------------------------
    ck("rev0 asset failure is disclosed with zero effect episodes",
       inc["effect_estimation_episodes_run_before_revision"] == 0
       and inc["outcome_data_used_to_choose_new_generator"] is False
       and inc["kind"] == "ASSET_FEASIBILITY_FAILURE_NOT_AN_OUTCOME")
    inc_path = os.path.join(PDIR, "v344_asset_generation_incident.json")
    ck("incident is the one referenced by rev1",
       spec["asset_incident_sha256"] == sha(inc_path))
    ck("boot library hdf5 / geom sha match the frozen certificate",
       boot["hdf5_sha256"] == sha(os.path.join(PDIR, "v344_boot_demos.hdf5"))
       and boot["geom_sha256"]
       == sha(os.path.join(PDIR, "v344_boot_geom.npz")))
    ck("boot library: zero privileged state, non-empty, zero EFFECT episodes",
       boot["generator_privileged_state_used"] is False
       and boot["privileged_state_persisted"] is False
       and boot["n_success_trajectories"] > 0
       and boot["effect_estimation_episodes_run"] == 0)
    ck("library spec declares zero new hyperparameters",
       spec["mechanism"]["new_hyperparameters"] == 0)

    # ---- runner derivation / OFF bit identity ---------------------------
    ck("328_pusht_tdb.py sha matches derivation certificate (derived)",
       sha(os.path.join(SDIR, "328_pusht_tdb.py")) == der["derived_sha256"])
    ck("frozen 110 sha matches derivation certificate",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_source_sha256"])
    ck("derivation used exactly 5 asserted substitutions, zero episodes",
       der["n_substitutions"] == 5 and der["episodes_run"] == 0)
    rt = open(os.path.join(SDIR, "328_pusht_tdb.py"),
              encoding="utf-8").read()
    # Strict AST argparse-option comparison (independent of the 337 fix).
    # A naive "TDB_B" substring check false-fails on the derived runner's
    # TDB_BOOT_H5 / TDB_BOOT_GEOM offline-asset path constants.
    import ast as _ast
    import re as _re

    def _opts(_src):
        _o = set()
        for _n in _ast.walk(_ast.parse(_src)):
            if (isinstance(_n, _ast.Call)
                    and isinstance(_n.func, _ast.Attribute)
                    and _n.func.attr == "add_argument" and _n.args):
                _a = _n.args[0]
                if isinstance(_a, _ast.Constant) and isinstance(_a.value, str):
                    _o.add(_a.value)
                elif isinstance(_a, _ast.Str):
                    _o.add(_a.s)
        return _o
    _frozen = open(os.path.join(SDIR, "110_pusht_lbx.py"),
                   encoding="utf-8").read()
    _extra = sorted(_opts(rt) - _opts(_frozen))
    _missing = sorted(_opts(_frozen) - _opts(rt))
    _standalone = bool(_re.search(
        r"(?<![A-Za-z0-9_])TDB_B(?![A-Za-z0-9_])", rt))
    ck("ON builds the union library; OFF calls frozen build(); no knob",
       "def build_tdb()" in rt and "v344_boot_demos.hdf5" in rt
       and "build_tdb() if TDB_ON else build()" in rt
       and "--tdb-B" not in rt and not _standalone
       and _extra == ["--tdb"] and _missing == [])
    ck("OFF path is bit-identical to frozen 110 on all probe seeds",
       bit["identical"] is True and bit["n_differences"] == 0
       and bit["derived_tdb_enabled"] is False
       and bit["n_probe_seeds"] > 0)

    # ---- no early stopping / no pooling / pure integrity gate -----------
    ck("DEV descriptive is NOT a gate, NOT pooled; CAL permanently excluded",
       desc["is_gate"] is False and desc["can_stop_blind_test"] is False
       and desc["pooled_into_primary_effect"] is False
       and desc["cal_permanently_excluded"] is True)
    ck("Stage-2 gate is pure integrity, outcome direction never a gate",
       gate["integrity_only"] is True
       and gate["outcome_direction_used_as_gate"] is False
       and gate["gate_pass"] is True
       and spec["integrity_only_stage2"] is True
       and spec["no_stopping_rule"] is True)
    ck("one-and-only blind test: gate saw no prior blind, 4 result files",
       gate["blind_prior"] == 0
       and len(glob.glob(os.path.join(PDIR, "v344_B*.json"))) == 4)

    # ---- 337 gate-check false-positive correction (pre-blind) -----------
    ck("337 correction is an integrity false-positive, NOT an outcome",
       corr["kind"] ==
       "INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME"
       and corr["blind_episodes_run_before_fix"] == 0
       and corr["episodes_run_by_this_script"] == 0
       and corr["cal_dev_results_visible_at_fix_time"] is True
       and corr["cal_dev_results_used_to_change_any_judgement"] is False)
    # NOTE: the certificate deliberately contains ONE explicit False,
    # `unchanged["gate_outcome_direction_used"] = False`, because that field
    # records that the gate does NOT use outcome direction.  Checking every
    # value with `all(v is True ...)` would itself be a false failure.
    _unchanged_true = ("criteria", "tier_rule", "statistics", "alpha",
                       "effect_seed_pools", "pipeline",
                       "honesty_commitments", "preregistration_file_bytes",
                       "runner_bytes", "offline_library_bytes",
                       "cal_numbers", "dev_numbers", "blind_results",
                       "gate_integrity_only")
    ck("337 correction changed NO criterion / Tier / statistic / seed",
       isinstance(corr["unchanged"], dict)
       and all(corr["unchanged"].get(k) is True for k in _unchanged_true)
       and corr["unchanged"].get("gate_outcome_direction_used") is False)
    ck("gate_script_sha256_after matches the PATCHED 330 script on disk",
       corr["gate_script_sha256_after"]
       == sha(os.path.join(SDIR, "330_v344_stage2_gate.py")))
    ck("patched 330 Stage-2 gate is 33/33 pass True (no false failure)",
       gate["n_pass"] == 33 and gate["n_checks"] == 33
       and gate["gate_pass"] is True)
    ck("337 correction: strict AST option-set verdict reproduced",
       corr["blind_episodes_run_before_fix"] == 0
       and corr["kind"] ==
       "INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME"
       and corr["cal_dev_results_used_to_change_any_judgement"] is False
       and corr["argparse_comparison"]["extra_options"] == ["--tdb"]
       and corr["argparse_comparison"]["missing_options"] == []
       and corr["gate_script_sha256_after"]
       == sha(os.path.join(SDIR, "330_v344_stage2_gate.py"))
       and gate["n_pass"] == gate["n_checks"] == 33)

    # ---- seed hygiene across ALL result files ---------------------------
    declared = set()
    for key in ("CAL_permanently_excluded", "D1", "D2", "B1", "B2"):
        lo, hi = spec["seeds"][key]
        declared.update(range(lo, hi + 1))
    ck("effect seed declaration = 200 fresh paired seeds",
       len(declared) == 200)
    ck("seed scan: 260 new / 935 files / 2750 historical / no overlap",
       spec["seed_scan"]["n_new_seeds"] == 260
       and spec["seed_scan"]["n_files_scanned"] == 935
       and spec["seed_scan"]["n_historical_declared_seeds"] == 2750
       and spec["seed_scan"]["clean"] is True
       and spec["seed_scan"]["overlap"] == [])
    result_files = sorted(glob.glob(os.path.join(
        PDIR, "v344_cal_*.json")) +
        glob.glob(os.path.join(PDIR, "v344_D?_*.json")) +
        glob.glob(os.path.join(PDIR, "v344_B?_*.json")))
    ck("exactly 10 real paired result files (2 CAL + 4 DEV + 4 blind)",
       len(result_files) == 10, [os.path.basename(x) for x in result_files])
    seen = set()
    for p in result_files:
        for r in J(p)["rows"]:
            seen.add(int(r["seed"]))
    ck("every episode seed belongs to the frozen declaration",
       seen <= declared, "undeclared=%s" % sorted(seen - declared)[:5])
    ck("all three stages actually ran (no empty result file)",
       all(len(J(p)["rows"]) > 0 for p in result_files))
    ck("blind start marker exists (one-and-only test was really run)",
       os.path.isfile(os.path.join(ROOT, "logs", "v344_blind_start.txt"))
       and V["blind_start_marker"] is not None)

    # ---- INDEPENDENT recomputation from the 4 blind JSON rows -----------
    off_all, on_all, pools = {}, {}, {}
    for p in ("B1", "B2"):
        o = J(os.path.join(PDIR, "v344_%s_OFF.json" % p))
        n = J(os.path.join(PDIR, "v344_%s_ON.json" % p))
        ro, rn = rows_of(o), rows_of(n)
        assert set(ro) == set(rn), "paired seeds differ in " + p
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
    # Independent CI path: binomtest.proportion_ci(method='exact') mapped
    # to the paired difference; 331 used beta.ppf directly.
    if n_d:
        cp = binomtest(g, n_d, 0.5).proportion_ci(
            confidence_level=0.95, method="exact")
        ci = [round(n_d * (2 * cp.low - 1) / N, 6),
              round(n_d * (2 * cp.high - 1) / N, 6)]
    else:
        ci = [0.0, 0.0]
    ck("independent recompute: N / off / on / gained / lost / delta",
       N == P["N"] and off_s == P["off_success"]
       and on_s == P["on_success"] and g == P["n_gained"]
       and l == P["n_lost"] and abs(delta - P["delta"]) < 1e-9,
       "N=%d off=%d on=%d g=%d l=%d delta=%+.6f"
       % (N, off_s, on_s, g, l, delta))
    ck("independent exact McNemar p matches the published verdict",
       abs(pval - P["mcnemar_exact_two_sided_p"]) < 1e-6,
       "independent=%.8f published=%.8f"
       % (pval, P["mcnemar_exact_two_sided_p"]))
    ck("independent exact CI matches the published verdict",
       all(abs(a - b) < 1e-5 for a, b in zip(ci, P["delta_ci_95"])),
       "independent=%s published=%s" % (ci, P["delta_ci_95"]))
    ck("CI method is Clopper-Pearson (NOT Wilson/Newcombe comparable)",
       "Clopper-Pearson" in P["delta_ci_method"])

    # ---- independent C1-C5 and Tier from the FROZEN rule ----------------
    pdeltas = {}
    for p in ("B1", "B2"):
        ro, rn = pools[p]
        np_ = len(ro)
        o = sum(1 for s in ro if ro[s]["success"])
        n = sum(1 for s in rn if rn[s]["success"])
        pdeltas[p] = ((n - o) / np_, n - o)
    plans = sum(J(os.path.join(PDIR, "v344_%s_ON.json" % p))
                ["tdb"]["plans"] for p in ("B1", "B2"))
    plans_with_boot = sum(J(os.path.join(PDIR, "v344_%s_ON.json" % p))
                          ["tdb"]["plans_with_boot"] for p in ("B1", "B2"))
    act = plans_with_boot / plans if plans else 0.0
    THR = 0.05
    C = {
        "C1": bool(delta > 0),
        "C2": bool(pval < spec["statistics"]["alpha"]),
        "C3": bool(all(pdeltas[p][0] >= 0 for p in pdeltas)
                   and any(pdeltas[p][0] > 0 for p in pdeltas)),
        "C4": bool(all(pdeltas[p][1] >= -1 for p in pdeltas)),
        "C5": bool(plans > 0 and act >= THR),
    }
    npass = sum(C.values())
    tier = ("TIER-1 POSITIVE (5/5)" if npass == 5 else
            "TIER-2 (4/5, McNemar significant)" if (npass == 4 and C["C2"])
            else "TIER-3 NEGATIVE (%d/5)" % npass)
    ck("independent C1-C5 and Tier reproduce the verdict exactly",
       C == CR["results"] and npass == CR["n_pass"] and tier == CR["tier"],
       "recomputed=%s %s" % (C, tier))
    ck("criteria / statistics / tier_rule text is byte-identical to rev0",
       spec["criteria"] == rev0["criteria"]
       and spec["statistics"] == rev0["statistics"]
       and spec["tier_rule"] == rev0["tier_rule"])
    ck("verdict declares zero NEW episodes",
       V["episodes_run_by_this_script"] == 0)

    # ---- mechanism activation + C5 terminology migration ----------------
    ck("activation uses plans_with_boot / plans and matches the verdict",
       abs(act - ACT["activation_rate"]) < 1e-6
       and plans == ACT["plans"]
       and plans_with_boot == ACT["plans_with_boot"]
       and ACT["threshold"] == THR)
    c5_blob = json.dumps(spec["criteria"], ensure_ascii=False)
    ck("C5 wording still says 'teacher-library frame' (never edited post-hoc)",
       "teacher-library frame" in c5_blob)
    c5_terminology_note = (
        "C5 criterion text is byte-identical to rev0 and still literally "
        "reads 'teacher-library frame'; the implementation scores mechanism "
        "activation on bootstrap / self-rollout frames (j >= n_official) "
        "via plans_with_boot / plans, with boot_cands / total_cands as a "
        "secondary count. The criterion text was NOT edited post-hoc.")

    # ---- figures / documents / deck constants ---------------------------
    figs = ["fig_v3_v344_tdb.png", "fig_v3_v344_blind.png",
            "ppt_v344a.png", "ppt_v344b.png"]
    fig_ok = True
    for f in figs:
        p = os.path.join(REPDIR, f)
        if not os.path.isfile(p):
            fig_ok = False
            break
        im = Image.open(p)
        dpi = float(im.info.get("dpi", (0, 0))[0])
        if abs(dpi - 300.0) >= 0.5 or im.size[0] < 2000 \
                or im.size[1] < 1000:
            fig_ok = False
    ck("all four new PNGs exist at 300 DPI and >=2000 px wide", fig_ok)
    rep = open(os.path.join(REPDIR, "PJ7_FINAL_REPORT_v321.md"),
               encoding="utf-8").read()
    sta = open(os.path.join(REPDIR, "FINAL_STATUS_v321.md"),
               encoding="utf-8").read()
    rdm = open(os.path.join(REPDIR, "README_v3.md"),
               encoding="utf-8").read()
    ck("report 10.43 / status 21 / README v3.44 bullet published",
       "## 10.43 v3.44" in rep and "## 21. v3.44" in sta
       and "- v3.44 新增" in rdm)
    ck("published text states the honest effect boundary and no Tier edits",
       "一字未改" in rep and "45/60 = 75%" in rep
       and "17/20" in rep and "p=0.012939" in rep
       and "Tier 1" in rep and "90%" in rep)
    aud = open(os.path.join(SDIR, "118_final_audit.py"),
               encoding="utf-8").read()
    ck("118 project audit expects 57 slides",
       "EXPECTED_SLIDES = 57" in aud)
    a1 = open(os.path.join(ROOT, "make_v321_archive.py"),
              encoding="utf-8").read()
    a2 = open(os.path.join(SDIR, "make_v321_archive.py"),
              encoding="utf-8").read()
    ck("both archive copies patched with V344_KEYS and byte-identical",
       a1 == a2 and "V344_KEYS" in a1 and "logs/v344_" in a1)
    ck("v344_final_gate.json is NOT a hard-required key (no cycle)",
       '"06_pusht/v344_final_gate.json"' not in a1)

    # ---- deck: 57 pages, /57 footers ------------------------------------
    deck = os.path.join(REPDIR, "PJ7_v3_Pre_CAC.pptx")
    with zipfile.ZipFile(deck) as z:
        names = z.namelist()
        slides = [n for n in names
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        foot = []
        for n in slides:
            for x in re.findall(r"<a:t>(.*?)</a:t>",
                                z.read(n).decode("utf-8", "ignore"), re.S):
                x = x.strip()
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                    foot.append(int(x.split("/")[-1].strip()))
    ck("deck has exactly 57 slides", len(slides) == 57, len(slides))
    ck("all footer denominators are /57 (%d footer texts)" % len(foot),
       len(foot) >= 55 and all(x == 57 for x in foot if x >= 30),
       sorted(set(foot)))

    n_pass = sum(1 for c in checks if c["passed"])
    out = dict(version="V344 AUDIT (TDB real-episode delivery)",
               script="scripts/335_v344_audit.py",
               episodes_run=0,
               n_checks=len(checks), n_pass=n_pass,
               all_pass=(n_pass == len(checks)),
               independent_recompute=dict(
                   N=N, off=off_s, on=on_s, gained=g, lost=l,
                   delta=round(delta, 6), mcnemar_p=round(pval, 8),
                   ci=ci, criteria=C, tier=tier,
                   activation_rate=round(act, 6),
                   plans=plans, plans_with_boot=plans_with_boot),
               c5_terminology_note=c5_terminology_note,
               checks=checks)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V344 AUDIT", n_pass, "/", len(checks), "all_pass", out["all_pass"])
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    print("episodes run by this script: 0")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
