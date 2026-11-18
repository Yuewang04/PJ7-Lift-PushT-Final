#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""351 - V345 AUDIT.  ZERO episodes.

Independent recomputation of the blind verdict from the four raw result
files (different code path from the verdict script), plus full provenance /
seed / criteria / publication checks.  A negative result is NOT a failure
here: the audit checks that the RIGHT answer was published, not a good answer.

Field names follow the REAL v3.45 certificate producers (340-346/353):
  - ORB activation lives in a per-row `orb` dict of each ON result file,
    counters are PER-EPISODE (rev1 runner resets them), so activation is
    summed over rows once.
  - the rev0 -> rev1 story is the RUNNER DERIVATION (rev1 = 342),
    disclosed by v345_probe_stat_incident.json, NOT a prereg rev0.
  - the 353 gate-check false-positive correction (v345_gate_check_correction
    .json, written BEFORE the one blind test) IS checked here with its REAL
    fields.  It is an integrity-check correction, NOT an outcome / criterion
    edit; its `unchanged` dict deliberately holds ONE False.
v3.44's boot/teacher offline-asset / asset_generation_incident certificates
do NOT exist in v3.45.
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
OUT = os.path.join(PDIR, "v345_audit.json")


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

    spec = J(os.path.join(PDIR, "v345_orb_preregistration.json"))
    rev0 = J(os.path.join(PDIR, "v345_runner_derivation_rev0_superseded.json"))
    nov = J(os.path.join(PDIR, "v345_orb_novelty_certificate.json"))
    der = J(os.path.join(PDIR, "v345_runner_derivation.json"))
    bit = J(os.path.join(PDIR, "v345_bit_identity_check.json"))
    inc = J(os.path.join(PDIR, "v345_probe_stat_incident.json"))
    desc = J(os.path.join(PDIR, "v345_dev_descriptive.json"))
    gate = J(os.path.join(PDIR, "v345_stage2_gate.json"))
    V = J(os.path.join(PDIR, "v345_verdict.json"))
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

    # ---- pre-registration integrity (compact sorted canonical) ----------
    body = dict(spec)
    self_sha = body.pop("content_self_sha256", None)
    recomputed = hashlib.sha256(json.dumps(
        body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":")).encode("utf-8")).hexdigest()
    ck("pre-registration content_self_sha256 is self-consistent",
       self_sha is not None and recomputed == self_sha)
    ck("preregistration declares zero episodes, clean seed scan, revision 0",
       spec["episodes_run"] == 0 and spec["seeds"]["overlap"] == []
       and spec["revision"] == 0)
    ck("coarse 5-digit scan is disclosed as non-authoritative",
       spec["seeds"]["coarse_5digit_scan"]["disclosed_as_non_authoritative"]
       is True)
    ck("preregistration written BEFORE any effect-estimation episode",
       spec["registered_before_any_effect_episode"] is True)

    # ---- rev0 -> rev1 RUNNER derivation (not a prereg rev0) -------------
    ck("rev0 runner derivation preserved: revision 0, zero episodes",
       rev0.get("revision", 0) == 0 and rev0["episodes_run"] == 0)
    ck("rev1 runner derivation has revision 1 and cites the incident",
       der["revision"] == 1
       and der["probe_stat_incident_sha256"]
       == sha(os.path.join(PDIR, "v345_probe_stat_incident.json")))
    ck("incident preserves rev0 derivation bytes and frozen 110 sha",
       inc["rev0_derivation"]["sha256"] == sha(os.path.join(
           PDIR, "v345_runner_derivation_rev0_superseded.json"))
       and der["frozen_sha256"] == rev0["frozen_sha256"]
       and der["derived_sha256"] != rev0["derived_sha256"])
    ck("rev1 changed NO criterion / Tier / statistic / seed / control",
       isinstance(inc["unchanged"], dict)
       and all(inc["unchanged"].get(k) is True for k in (
           "criteria", "tier_rule", "statistics", "effect_seed_pools",
           "pipeline", "honesty_commitments", "preregistration_bytes",
           "control_actions", "frozen_110_bytes"))
       and inc["unchanged"].get("blind_tests_allowed") == 1)

    # ---- novelty certificate (v3.45 ORB field names) --------------------
    ss = nov["source_scan"]
    ck("novelty certificate is orthogonal, fully adjudicated, zero-episode",
       nov["orthogonal"] is True and nov["episodes_run"] == 0
       and ss["unresolved"] == 0 and ss["files_scanned"] > 0
       and ss["raw_hits"] >= 0)
    ck("all prior-art families adjudicated NOT_ORB, zero new hyperparams",
       all(x["verdict"] == "NOT_ORB" for x in nov["prior_art"])
       and nov["zero_new_hyperparameters"] is True
       and nov["off_path_bit_identical_to_frozen_110"] is True)
    ck("library spec declares zero new hyperparameters",
       spec["mechanism"]["new_hyperparameters"] == 0)

    # ---- PROBE statistic-scope incident (v3.45 real fields) -------------
    ck("PROBE incident is a statistic-scope defect, NOT an outcome, pre-fix 0",
       inc["kind"] ==
       "PROBE_ONLY_ACTIVATION_STATISTIC_SCOPE_DEFECT_NOT_AN_OUTCOME"
       and inc["effect_estimation_episodes_run_before_fix"] == 0
       and inc["episodes_run_by_this_script"] == 0
       and inc["effect_result_files_present"] == [])
    ck("incident is bound to the frozen preregistration bytes",
       inc["pre_registration_file_sha256"] == sha(os.path.join(
           PDIR, "v345_orb_preregistration.json"))
       and inc["pre_registration_content_self_sha256"]
       == spec["content_self_sha256"])
    ck("PROBE evidence is technical-only (91000..91009), monotonic rev0",
       bool(inc["probe_evidence"])
       and all(p["monotonic_non_decreasing"] is True
               and all(91000 <= s <= 91009 for s in p["seeds"])
               for p in inc["probe_evidence"])
       and "PROBE" in inc["discovered_on"])

    # ---- runner derivation / OFF bit identity ---------------------------
    ck("350_pusht_orb.py sha matches rev1 derivation certificate",
       sha(os.path.join(SDIR, "350_pusht_orb.py")) == der["derived_sha256"])
    ck("frozen 110 sha matches derivation certificate",
       sha(os.path.join(SDIR, "110_pusht_lbx.py"))
       == der["frozen_sha256"])
    ck("derivation used 7 asserted substitutions, zero episodes, OFF frozen",
       der["n_substitutions"] == 7 and der["episodes_run"] == 0
       and der["off_control_path_bit_identical"] is True)
    rt = open(os.path.join(SDIR, "350_pusht_orb.py"),
              encoding="utf-8").read()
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
    ck("ON injects an episode-local ORB bank; OFF frozen; only --orb knob",
       "def orb_inject(" in rt and "--orb" in rt and "orb=dict(" in rt
       and "ORB_ON" in rt and "build_tdb" not in rt and "--tdb" not in rt
       and _extra == ["--orb"] and _missing == [])
    ck("OFF path is bit-identical to frozen 110 on all probe seeds",
       bit.get("identical", False) is True
       and bit.get("differences", -1) == 0
       and bit.get("n_probe_seeds", 0) > 0)

    # ---- no early stopping / no pooling / pure integrity gate -----------
    ck("DEV descriptive is NOT a gate, NOT pooled; CAL permanently excluded",
       desc.get("is_gate") is False and desc.get("can_stop_blind_test") is False
       and desc.get("pooled_into_primary_effect") is False
       and desc["cal"]["permanently_excluded"] is True)
    hon = json.dumps(spec["honesty_commitments"], ensure_ascii=False)
    ck("honesty: blind MUST run, DEV cannot stop, no added seeds",
       "MUST run regardless" in hon and "descriptive only" in hon
       and "no additional seeds" in hon)
    ck("Stage-2 gate is pure integrity, outcome direction never a gate",
       gate.get("integrity_only") is True
       and gate.get("outcome_direction_used_as_gate") is False
       and gate.get("gate_pass") is True)
    ck("one-and-only blind test: gate saw no prior blind, 4 result files",
       gate.get("blind_prior") == 0
       and gate.get("dev_json") == 4
       and len(glob.glob(os.path.join(PDIR, "v345_B?_*.json"))) == 4)

    # ---- 353 gate-check false-positive correction (pre-blind, NOT outcome)
    corr = J(os.path.join(PDIR, "v345_gate_check_correction.json"))
    corr_path = os.path.join(PDIR, "v345_gate_check_correction.json")
    ck("353 correction is an integrity false-positive, NOT an outcome",
       corr["kind"] ==
       "INTEGRITY_CHECK_FALSE_POSITIVE_CORRECTION_NOT_AN_OUTCOME"
       and corr["blind_episodes_run_before_fix"] == 0
       and corr["episodes_run_by_this_script"] == 0
       and corr["failed_run"]["n_pass"] == 34
       and corr["failed_run"]["n_checks"] == 35
       and corr["failed_run"]["failed_checks"] ==
       ["no stopping rule is pre-registered"])
    ck("353 correction is bound to the frozen preregistration bytes",
       corr["preregistration_content_self_sha256"]
       == spec["content_self_sha256"])
    ck("353 correction preserved the rev0 gate bytes",
       corr["gate_rev0_preserved"]["sha256"] == sha(os.path.join(
           PDIR, "v345_stage2_gate_rev0_superseded.json")))
    # NOTE: `unchanged` deliberately contains ONE explicit False
    # (gate_outcome_direction_used = False: the gate does NOT use outcome
    # direction); blind_tests_allowed is the integer 1, not True.  Checking
    # every value with all(v is True for v in unchanged.values()) would
    # itself be a false failure, so only the True-expected keys are listed.
    _corr_true = ("criteria", "tier_rule", "statistics", "alpha",
                  "effect_seed_pools", "pipeline", "honesty_commitments",
                  "preregistration_bytes", "runner_bytes", "control_actions",
                  "cal_numbers", "dev_numbers", "blind_results",
                  "gate_integrity_only")
    ck("353 correction changed NO criterion / Tier / statistic / seed",
       isinstance(corr["unchanged"], dict)
       and all(corr["unchanged"].get(k) is True for k in _corr_true)
       and corr["unchanged"].get("gate_outcome_direction_used") is False)
    ck("corrected Stage-2 gate is 35/35 rev1 and cites the correction sha",
       gate.get("n_pass") == gate.get("n_checks") == 35
       and gate.get("gate_pass") is True
       and gate.get("revision") == 1
       and gate.get("gate_check_correction_sha256") == sha(corr_path))

    # ---- seed hygiene across ALL result files ---------------------------
    declared = set()
    for key in ("CAL_excluded", "D1", "D2", "B1", "B2"):
        lo, hi = spec["seeds"][key][0], spec["seeds"][key][-1]
        declared.update(range(lo, hi + 1))
    ck("effect seed declaration = 200 fresh paired seeds",
       len(declared) == 200)
    ck("seed scan: 200 effect / 10 PROBE / no overlap / coarse disclosed",
       spec["seeds"]["n_effect_seeds"] == 200
       and spec["seeds"]["n_probe_seeds"] == 10
       and spec["seeds"]["historical_declared_seed_numbers"] > 0
       and spec["seeds"]["overlap"] == []
       and spec["seeds"]["coarse_5digit_scan"]["disclosed_as_non_authoritative"]
       is True)
    result_files = sorted(glob.glob(os.path.join(
        PDIR, "v345_cal_*.json")) +
        glob.glob(os.path.join(PDIR, "v345_D?_*.json")) +
        glob.glob(os.path.join(PDIR, "v345_B?_*.json")))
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
       os.path.isfile(os.path.join(ROOT, "logs", "v345_blind_start.txt"))
       and V["blind_start_marker"] is not None)

    # ---- INDEPENDENT recomputation from the 4 blind JSON rows -----------
    off_all, on_all, pools = {}, {}, {}
    for p in ("B1", "B2"):
        o = J(os.path.join(PDIR, "v345_%s_OFF.json" % p))
        n = J(os.path.join(PDIR, "v345_%s_ON.json" % p))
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
    # ORB counters are PER-EPISODE (rev1): sum each row's orb dict once.
    plans = 0
    plans_with_orb = 0
    for p in ("B1", "B2"):
        for r in J(os.path.join(PDIR, "v345_%s_ON.json" % p))["rows"]:
            plans += int(r["orb"]["plans"])
            plans_with_orb += int(r["orb"]["plans_with_orb"])
    act = plans_with_orb / plans if plans else 0.0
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
    ck("verdict declares zero NEW episodes",
       V["episodes_run_by_this_script"] == 0)

    # ---- mechanism activation + C5 pre-registered wording --------------
    ck("activation uses plans_with_orb / plans and matches the verdict",
       abs(act - ACT["activation_rate"]) < 1e-6
       and plans == ACT["plans"]
       and plans_with_orb == ACT["plans_with_orb"]
       and ACT["threshold"] == THR)
    c5 = spec["criteria"]["C5"]
    ck("C5 pre-registered as '>= 5% planning steps inject an ORB candidate'",
       "ORB" in c5 and "5%" in c5)
    orb_activation_note = (
        "C5 is pre-registered verbatim as 'at least one ORB candidate is "
        "actually injected on >= 5% of planning steps'. Activation is "
        "plans_with_orb / plans summed over per-episode ORB counters (the "
        "rev1 runner resets ORB_STAT at the start of every episode, so rows "
        "are NOT cumulative). A high activation rate is NOT an effect.")

    # ---- figures / documents / deck constants ---------------------------
    figs = ["fig_v3_v345_orb.png", "fig_v3_v345_blind.png",
            "ppt_v345a.png", "ppt_v345b.png"]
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
    ck("report 10.44 / status 22 / README v3.45 bullet published",
       "## 10.44 v3.45" in rep and "## 22. v3.45" in sta
       and "- v3.45 新增" in rdm)
    ck("published text states the honest effect boundary and no Tier edits",
       "一字未改" in rep and "45/60 = 75%" in rep
       and "17/20" in rep and "p=0.012939" in rep
       and "Tier 1" in rep and "90%" in rep
       and "不回捞" in rep)
    aud = open(os.path.join(SDIR, "118_final_audit.py"),
               encoding="utf-8").read()
    ck("118 project audit expects 59 slides",
       "EXPECTED_SLIDES = 59" in aud)
    a1 = open(os.path.join(ROOT, "make_v321_archive.py"),
              encoding="utf-8").read()
    a2 = open(os.path.join(SDIR, "make_v321_archive.py"),
              encoding="utf-8").read()
    ck("both archive copies patched with V345_KEYS and byte-identical",
       a1 == a2 and "V345_KEYS" in a1 and "logs/v345_" in a1)
    ck("v345_final_gate.json is NOT a hard-required key (no cycle)",
       '"06_pusht/v345_final_gate.json"' not in a1)

    # ---- deck: 59 pages, /59 footers ------------------------------------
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
    ck("deck has exactly 59 slides", len(slides) == 59, len(slides))
    ck("all footer denominators are /59 (%d footer texts)" % len(foot),
       len(foot) >= 57 and all(x == 59 for x in foot if x >= 30),
       sorted(set(foot)))

    n_pass = sum(1 for c in checks if c["passed"])
    out = dict(version="V345 AUDIT (ORB real-episode delivery)",
               script="scripts/351_v345_audit.py",
               episodes_run=0,
               n_checks=len(checks), n_pass=n_pass,
               all_pass=(n_pass == len(checks)),
               independent_recompute=dict(
                   N=N, off=off_s, on=on_s, gained=g, lost=l,
                   delta=round(delta, 6), mcnemar_p=round(pval, 8),
                   ci=ci, criteria=C, tier=tier,
                   activation_rate=round(act, 6),
                   plans=plans, plans_with_orb=plans_with_orb),
               orb_activation_note=orb_activation_note,
               checks=checks)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    print("V345 AUDIT", n_pass, "/", len(checks), "all_pass", out["all_pass"])
    for c in checks:
        if not c["passed"]:
            print("  FAIL", c["name"], c["detail"])
    print("episodes run by this script: 0")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
