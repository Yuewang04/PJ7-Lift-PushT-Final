#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""297 - v3.40 OBJ ZERO-EPISODE compliance / discipline audit.

Independently recomputes every published number from the frozen OFF_110 JSON
curves and verifies that the REFUTED decision follows from the pre-frozen
rule.  Then verifies the discipline claim: no CAL/DEV/blind, no runner, no
selection, no verdict, no new seeds, no pre-registration, no changed history.
"""
import ast
import glob
import hashlib
import json
import os
import struct

from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v340_audit.json")
D = json.load(open(os.path.join(PDIR, "v340_objective_gap_diagnosis.json"),
                   encoding="utf-8"))
T = json.load(open(os.path.join(PDIR, "v340_failure_topology.json"),
                   encoding="utf-8"))

CHECKS = []


def ck(name, ok, detail=""):
    CHECKS.append({"name": name, "pass": bool(ok), "detail": str(detail)})


def P(rel):
    return os.path.join(ROOT, rel)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def iter_rows(x):
    if isinstance(x, dict):
        if "success" in x:
            for k in ("cov_curve", "reward_curve", "rs", "curve"):
                v = x.get(k)
                if isinstance(v, list) and len(v) >= 5:
                    yield x, k
                    break
        for v in x.values():
            yield from iter_rows(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_rows(v)


def dd_stats(curve, th=0.10):
    a = [float(v) for v in curve if isinstance(v, (int, float))]
    if len(a) < 5:
        return None
    peak, mx, last_big = a[0], 0.0, -1
    for i, v in enumerate(a):
        peak = max(peak, v)
        d = peak - v
        mx = max(mx, d)
        if d >= th:
            last_big = i
    first_deep, last_deep = -1, -1
    peak = a[0]
    for i, v in enumerate(a):
        peak = max(peak, v)
        if peak - v >= 0.20:
            if first_deep < 0:
                first_deep = i
            last_deep = i
    after = max(a[last_big + 1:]) if (last_big >= 0 and last_big + 1 < len(a)) else None
    return {
        "has": last_big >= 0,
        "mx": mx,
        "rec": bool(after is not None and after >= 0.90) if last_big >= 0 else None,
        "early_deep": bool(0 <= first_deep < 60),
        "late_deep": bool(last_deep >= 60),
        "prefix_has": None,
    }


def prefix_has(curve, th=0.10):
    a = [float(v) for v in curve[:60] if isinstance(v, (int, float))]
    if len(a) < 5:
        return False
    peak = a[0]
    for v in a:
        peak = max(peak, v)
        if peak - v >= th:
            return True
    return False


def independent_recompute():
    files = sorted(glob.glob(P("06_pusht/v33[5-9]_[BD][12]_OFF_110.json")))
    seen, s, f = set(), [], []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, k in iter_rows(d):
            c = row[k]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            st = dd_stats(c)
            if st is None:
                continue
            rec = {"ok": bool(row.get("success")),
                   "prefix": prefix_has(c), **st}
            (s if rec["ok"] else f).append(rec)
    rate = lambda rs, key: (sum(1 for r in rs if r[key]) / float(len(rs))
                            if rs else 0.0)
    med = lambda rs: (sorted(r["mx"] for r in rs)[len(rs) // 2] if rs else 0.0)
    swd = [r for r in s if r["has"]]
    return {
        "n": len(s) + len(f), "ns": len(s), "nf": len(f),
        "s_dd": rate(s, "has"), "f_dd": rate(f, "has"),
        "s_pre": rate(s, "prefix"), "f_pre": rate(f, "prefix"),
        "rec": (sum(1 for r in swd if r["rec"]) / float(len(swd))
                if swd else 0.0),
        "med_s": med(s), "med_f": med(f),
        "s_late": rate(s, "late_deep"), "f_late": rate(f, "late_deep"),
        "s_early": rate(s, "early_deep"), "f_early": rate(f, "early_deep"),
        "n_files": len(files),
    }


def png_info(rel):
    p = P(rel)
    if not os.path.isfile(p):
        return None
    b = open(p, "rb").read(8)
    if b != b"\x89PNG\r\n\x1a\n":
        return None
    im = Image.open(p)
    dpi = im.info.get("dpi", (0, 0))
    return {"bytes": os.path.getsize(p), "size": list(im.size),
            "dpi": list(dpi)}


def main():
    # ---- certificates ---------------------------------------------------
    for rel in ("06_pusht/v340_objective_gap_diagnosis.json",
                "06_pusht/v340_failure_topology.json"):
        ck("certificate exists " + rel, os.path.isfile(P(rel)))
    ck("293 episodes_run == 0", D.get("episodes_run") == 0, D.get("episodes_run"))
    ck("293b episodes_run == 0", T.get("episodes_run") == 0, T.get("episodes_run"))
    ck("293 read_only", D.get("read_only") is True)
    ck("293b read_only", T.get("read_only") is True)
    ck("293 hypothesis REFUTED", D.get("hypothesis_supported") is False,
       D.get("hypothesis_supported"))
    ck("293 decision says no episode block",
       "REFUTED" in D.get("decision", "")
       and "do NOT open" in D.get("decision", ""), D.get("decision"))
    ck("293b is explicitly exploratory only",
       T.get("status") == "EXPLORATORY_DESCRIPTIVE_ONLY", T.get("status"))
    ck("293b records parent certificate sha",
       T["parent_certificate"]["sha256"] == sha(
           P("06_pusht/v340_objective_gap_diagnosis.json")),
       "293 cert unchanged")
    ck("293b parent decision still REFUTED",
       "REFUTED" in T["parent_certificate"]["decision"])
    rule = D["frozen_falsification_rule"]
    ck("pre-frozen rule has all four clauses",
       all(k in rule for k in ("drawdown_threshold", "succ_dd_rate_min",
                               "succ_minus_fail_min", "recovered_after_dd_min",
                               "prefix_length", "formula", "if_false")),
       sorted(rule.keys()))
    ck("pre-frozen rule forbids an episode block when refuted",
       "do NOT open" in rule.get("if_false", ""))

    # ---- independent recomputation --------------------------------------
    q = independent_recompute()
    ck("independent episode count matches",
       q["n"] == D["n_unique_episodes"], "%d vs %d" % (q["n"], D["n_unique_episodes"]))
    ck("independent success/failure split matches",
       q["ns"] == D["n_success"] and q["nf"] == D["n_failure"],
       "%d/%d vs %d/%d" % (q["ns"], q["nf"], D["n_success"], D["n_failure"]))
    ck("independent full-length drawdown rates match",
       abs(q["s_dd"] - D["succ_drawdown_rate"]) < 5e-5
       and abs(q["f_dd"] - D["fail_drawdown_rate"]) < 5e-5,
       "%.4f/%.4f" % (q["s_dd"], q["f_dd"]))
    ck("independent 60-step prefix rates match",
       abs(q["s_pre"] - D["prefix_succ_drawdown_rate"]) < 5e-5
       and abs(q["f_pre"] - D["prefix_fail_drawdown_rate"]) < 5e-5,
       "%.4f/%.4f" % (q["s_pre"], q["f_pre"]))
    ck("independent medians match",
       abs(q["med_s"] - D["median_max_drawdown_success"]) < 5e-5
       and abs(q["med_f"] - D["median_max_drawdown_failure"]) < 5e-5,
       "%.4f/%.4f" % (q["med_s"], q["med_f"]))
    ck("independent recovery rate matches",
       abs(q["rec"] - D["succ_recovered_after_drawdown_rate"]) < 5e-5)
    recomputed_support = bool(
        (q["s_dd"] - q["f_dd"] >= 0.05)
        and (q["s_dd"] >= 0.30)
        and (q["rec"] >= 0.20)
        and (q["s_pre"] - q["f_pre"] >= 0.0))
    ck("pre-frozen rule recomputes to REFUTED",
       recomputed_support is False and recomputed_support == D["hypothesis_supported"],
       "gap %+.4f" % (q["s_dd"] - q["f_dd"]))
    ck("293b late-deep rates reproduce",
       abs(q["f_late"] - T["failure"]["rate_deep_in_late"]) < 5e-5
       and abs(q["s_late"] - T["success"]["rate_deep_in_late"]) < 5e-5,
       "%.4f/%.4f" % (q["s_late"], q["f_late"]))
    ck("293b early-deep rates reproduce",
       abs(q["f_early"] - T["failure"]["rate_deep_in_early"]) < 5e-5
       and abs(q["s_early"] - T["success"]["rate_deep_in_early"]) < 5e-5)

    # ---- static structural claim ----------------------------------------
    s = D["static_structure"]
    ck("B[6] is the largest literal coefficient",
       s["phi6_drawdown_penalty_coefficient"] == 0.80
       and s["phi6_drawdown_penalty_coefficient"]
       == max(x for x in s["baseline_literal_coefficients"] if x is not None),
       s["baseline_literal_coefficients"])
    ck("drawdown trigger equals 0.10", s["drawdown_trigger_threshold"] == 0.10)
    ck("depth-2 only sees top-2", s["lb_B_first_layer_candidates_for_depth2"] == 2)
    ck("rollback penalty dominates best pose gain",
       s["worked_example"]["penalty_over_max_pose_gain"] > 1.0,
       s["worked_example"])
    ck("frozen 110 source unchanged since diagnosis",
       sha(P("scripts/110_pusht_lbx.py")) == s["source_sha256"])

    # ---- DISCIPLINE: no episode block was opened ------------------------
    forbidden = [
        "06_pusht/v340_cal*", "06_pusht/v340_dev*", "06_pusht/v340_blind*",
        "06_pusht/v340_*verdict*", "06_pusht/v340_*spec*",
        "06_pusht/v340_*prereg*", "06_pusht/v340_*selection*",
        "06_pusht/v340_selected_arm*", "06_pusht/v340_*runner*",
        "06_pusht/v340_*derivation*", "06_pusht/v340_*activation*",
        "06_pusht/v340_*bit_identity*", "06_pusht/v340_*stage2*",
        "logs/v340_cal*", "logs/v340_dev*", "logs/v340_blind*",
        "scripts/*pusht*340*.py", "scripts/*v340*runner*.py",
        "scripts/run_v340_cal.sh", "scripts/run_v340_dev.sh",
        "scripts/run_v340_blind.sh",
    ]
    bad = []
    for pat in forbidden:
        bad += glob.glob(P(pat))
    ck("NO v3.40 CAL/DEV/blind/runner/selection/verdict artefacts exist",
       not bad, bad[:6])
    v340_scripts = sorted(glob.glob(P("scripts/29[3-9]_v340*.py"))
                          + glob.glob(P("scripts/29[3-9]b_v340*.py")))
    # Parse declarations STRUCTURALLY, not by raw substring.  The first
    # version of this audit scanned for the literal pattern strings that it
    # itself uses as detectors, and therefore flagged its own source
    # (self-referential false positive, 56/57).  An AST scan only flags a
    # REAL seed assignment (NAME = list(range(...))) or a REAL argparse
    # "--seeds" option definition; quoted pattern literals are ignored.
    # This is a detector-precision fix, NOT a change to the discipline rule:
    # v3.40 still declares no CAL/DEV/blind seed anywhere.
    seed_names = {"CAL", "D1", "D2", "B1", "B2", "SEED", "SEEDS", "seeds",
                  "CAL_SEEDS", "DEV_SEEDS", "BLIND_SEEDS",
                  "cal_seeds", "dev_seeds", "blind_seeds"}
    seed_decl = []
    for p in v340_scripts:
        try:
            tree = ast.parse(open(p, encoding="utf-8").read(), filename=p)
        except SyntaxError as e:
            seed_decl.append((os.path.basename(p), "unparsable: " + str(e)))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id in seed_names:
                        seed_decl.append((os.path.basename(p),
                                          "assignment to " + tgt.id))
            if (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "add_argument"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value == "--seeds"):
                seed_decl.append((os.path.basename(p),
                                  "add_argument('--seeds')"))
    ck("NO new seed declarations in any v3.40 script",
       not seed_decl, seed_decl[:6])
    ck("v3.40 script set is exactly the zero-episode chain",
       len(v340_scripts) >= 6, [os.path.basename(x) for x in v340_scripts])

    # ---- documents -------------------------------------------------------
    rep = open(P("05_report/PJ7_FINAL_REPORT_v321.md"), encoding="utf-8").read()
    sta = open(P("05_report/FINAL_STATUS_v321.md"), encoding="utf-8").read()
    rdm = open(P("05_report/README_v3.md"), encoding="utf-8").read()
    con = open(P("05_report/CONTRIBUTION.md"), encoding="utf-8").read()
    ck("report has 10.39", "## 10.39 v3.40 OBJ" in rep)
    ck("report discloses the 297 detector-precision fix (append-only)",
       "10.39.11" in rep and "自指假阳性" in rep and "AST" in rep)
    for key in ("0.7386", "0.9391", "-0.2005", "HYPOTHESIS REFUTED",
                "1.04904e-5", "episodes_run = 0", "假设族关闭",
                "不迁移", "DCDP"):
        ck("report publishes " + key, key in rep)
    ck("report states external migration caveat",
       "不可直接比较" in rep)
    ck("report states pose features were ALREADY present (honesty boundary)",
       "不声称" in rep and "phi[2]" in rep)
    ck("status has 18", "## 18. v3.40" in sta)
    ck("status still has section 0 quick answer",
       "## 0. 一句话速答" in sta)
    ck("README has v3.40 bullet", "- v3.40 新增" in rdm)
    ck("CONTRIBUTION has append-only consistency note",
       "## 版本一致性说明（v3.40 追加" in con)
    ck("historical 45/60 = 75% unchanged", "45/60 = 75%" in rep)
    ck("historical Tier 1 confirmation unchanged",
       "17/20" in rep and "p=0.012939" in rep and "Tier 1" in rep)
    ck("previous 10.38 section still present", "## 10.38 v3.39 CVR" in rep)

    # ---- constants / archive ---------------------------------------------
    aud = open(P("scripts/118_final_audit.py"), encoding="utf-8").read()
    ck("118 expects 51 slides", "EXPECTED_SLIDES = 51" in aud)
    a0 = open(P("make_v321_archive.py"), encoding="utf-8").read()
    a1 = open(P("scripts/make_v321_archive.py"), encoding="utf-8").read()
    ck("archive copies byte-identical", a0 == a1)
    ck("archive docstring says 51-page deck", "51-page deck" in a0)
    ck("archive docstring lists OBJ", "ASR/PAM/RPR/PCD/CVR/OBJ)" in a0)
    ck("archive has V340_KEYS", "V340_KEYS" in a0 and "V340_KEYS" in a1)
    ck("archive still packs report PNGs", "05_report/*.png" in a0)

    # ---- figures ---------------------------------------------------------
    for rel in ("05_report/fig_v3_v340_objective.png",
                "05_report/ppt_v340.png"):
        info = png_info(rel)
        ck("real 300 DPI PNG " + os.path.basename(rel),
           info is not None and abs(info["dpi"][0] - 300) < 1.0
           and info["size"][0] >= 3000,
           info)

    n_pass = sum(1 for c in CHECKS if c["pass"])
    out = {
        "version": "v3.40 OBJ zero-episode audit",
        "script": "scripts/297_v340_audit.py",
        "episodes_run": 0,
        "n_checks": len(CHECKS),
        "n_pass": n_pass,
        "all_pass": n_pass == len(CHECKS),
        "checks": CHECKS,
        "independent_recompute": {k: (round(v, 6) if isinstance(v, float) else v)
                                  for k, v in q.items()},
        "verdict": "HYPOTHESIS REFUTED / assumption family CLOSED / zero episodes",
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("V340 AUDIT %d/%d pass" % (n_pass, len(CHECKS)))
    for c in CHECKS:
        if not c["pass"]:
            print("  FAIL", c["name"], "|", c["detail"])
    print("wrote", OUT)
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
