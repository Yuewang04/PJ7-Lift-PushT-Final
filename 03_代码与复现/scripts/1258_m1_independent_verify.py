#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1258 -- INDEPENDENT VERIFIER for the M1 criterion-identifiability scan.

FRESH PROCESS. Does NOT import 1257, does NOT reuse any in-memory state.
It re-reads every published shard in 06_pusht/v376*.json .. v393*.json and
independently recomputes:
  * the per-unit 2x2 tables and the identifiability classification,
  * the per-round aggregates and the certificate totals,
  * the static AST observation-window fact (with a DIFFERENT implementation
    from 1257: ast.Assign inspection instead of a regex),
  * the frozen verdict facts quoted in the M1 protocol report,
  * the honesty boundaries, the defect snapshots, and the 300 DPI figure.

ZERO episode, ZERO new statistic, ZERO p-value, NO file written except
results/identifiability_m1/m1_independent_verify.json.
"""
import ast
import glob
import json
import os
import re
import struct
from datetime import datetime, timezone

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SHARD_DIR = os.path.join(ROOT, "06_pusht")
M1 = os.path.join(ROOT, "results", "identifiability_m1")
CERT_PATH = os.path.join(M1, "criterion_identifiability_scan.json")
REPORT_PATH = os.path.join(M1, "CRITERION_IDENTIFIABILITY_PROTOCOL_M1.md")
FIG_PATH = os.path.join(ROOT, "results", "figures",
                        "fig_m1_identifiability_landscape.png")
CHECKER_SRC = os.path.join(ROOT, "scripts",
                           "1257_criterion_identifiability_checker.py")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "passed": bool(cond), "detail": str(detail)})


# ---------------------------------------------------------------- guard rule
_src = open(CHECKER_SRC, encoding="utf-8").read()
_m = re.search(r"MIN_ROWS_FOR_PREFLIGHT\s*=\s*(\d+)", _src)
SRC_MIN_ROWS = int(_m.group(1)) if _m else None

cert = json.load(open(CERT_PATH, encoding="utf-8"))
ck("checker_source_min_rows_parsed", SRC_MIN_ROWS is not None, SRC_MIN_ROWS)
ck("certificate_guard_min_rows_matches_checker_source",
   cert["guard_rule"]["min_rows"] == SRC_MIN_ROWS,
   "%s vs %s" % (cert["guard_rule"]["min_rows"], SRC_MIN_ROWS))
MIN_ROWS = SRC_MIN_ROWS


def classify(n, t):
    """INDEPENDENT re-implementation of the frozen 2x2 rule."""
    (n00, n01), (n10, n11) = t[0], t[1]
    if n < MIN_ROWS:
        return False, "INSUFFICIENT_ROWS"
    if n11:
        return True, "COOCCURRENCE_OBSERVED"
    if n01 and n10:
        return False, "STRUCTURAL_ZERO_COOCCURRENCE"
    if n01 + n11 == 0:
        return False, "OFFICIAL_CHANNEL_ABSENT"
    if n10 + n11 == 0:
        return False, "PROJ_CHANNEL_ABSENT"
    return False, "ZERO_EVENTS_ALL"


def runner(label, cfg):
    """INDEPENDENT re-implementation of the name/config-only lineage rule."""
    if "R510" in label:
        return "R510"
    if "R538" in label:
        return "R538_push"
    hm = cfg.get("htp_mode") if isinstance(cfg, dict) else None
    return "R538_push_like" if (hm and hm != "none") else "R510_like"


# --------------------------------------------------------- independent rescan
def rescan(v):
    fs = sorted(glob.glob(os.path.join(SHARD_DIR, "v%d*.json" % v)))
    units, n_files = {}, 0
    for p in fs:
        o = json.load(open(p, encoding="utf-8"))
        label = o.get("label") or os.path.basename(p)
        unit = label.rsplit("_s", 1)[0]
        cfg = o.get("config") if isinstance(o.get("config"), dict) else {}
        rows = o.get("rows", [])
        if not isinstance(rows, list):
            continue
        n_files += 1
        u = units.setdefault(unit, {
            "unit": unit, "runner": runner(label, cfg),
            "n_shards": 0, "n_rows": 0, "n_success": 0,
            "n_official": 0, "n_r090": 0, "table": [[0, 0], [0, 0]],
        })
        u["n_shards"] += 1
        for r in rows:
            s = bool(r.get("success", False))
            off = bool(r.get("official_success", False))
            u["n_rows"] += 1
            u["n_success"] += int(s)
            u["n_official"] += int(off)
            u["n_r090"] += int(bool(r.get("reached_090", False)))
            u["table"][int(s)][int(off)] += 1
    for u in units.values():
        usable, cls = classify(u["n_rows"], u["table"])
        u["dual_endpoint_usable"] = usable
        u["identifiability_class"] = cls
        u["n_dual"] = u["table"][1][1]
    ul = sorted(units.values(), key=lambda x: x["unit"])
    n_rows = sum(u["n_rows"] for u in ul)
    n_dual = sum(u["n_dual"] for u in ul)
    classes, runners = {}, {}
    for u in ul:
        classes[u["identifiability_class"]] = classes.get(u["identifiability_class"], 0) + 1
        runners[u["runner"]] = runners.get(u["runner"], 0) + 1
    return {
        "round": "v3.%d" % (v - 300), "n_shards": n_files, "n_rows": n_rows,
        "n_units": len(ul), "n_dual_rows": n_dual,
        "dual_rate_all_rows": round(n_dual / n_rows, 6) if n_rows else None,
        "class_counts": classes, "runner_counts": runners,
        "n_units_dual_usable": sum(1 for u in ul if u["dual_endpoint_usable"]),
        "n_units_dual_unusable": sum(1 for u in ul if not u["dual_endpoint_usable"]),
        "units": ul,
    }


recomputed = [rescan(v) for v in range(376, 394)]
ck("certificate_round_count", cert["totals"]["n_rounds"] == 18,
   cert["totals"]["n_rounds"])
ck("certificate_round_labels_v3.76_to_v3.93",
   [s["round"] for s in cert["rounds"]] ==
   ["v3.%d" % (v - 300) for v in range(376, 394)],
   [s["round"] for s in cert["rounds"]][:3])

for a, b in zip(recomputed, cert["rounds"]):
    rd = a["round"]
    for key in ("n_shards", "n_rows", "n_units", "n_dual_rows",
                "dual_rate_all_rows", "class_counts", "runner_counts",
                "n_units_dual_usable", "n_units_dual_unusable"):
        ck("%s/%s" % (rd, key), a[key] == b[key],
           "recomputed=%s certified=%s" % (a[key], b[key]))
    bu = {u["unit"]: u for u in b["units"]}
    ck("%s/unit_set" % rd, set(u["unit"] for u in a["units"]) == set(bu),
       len(bu))
    for u in a["units"]:
        v = bu.get(u["unit"])
        if not v:
            continue
        ck("%s/%s/table" % (rd, u["unit"]), u["table"] == v["table"],
           "recomputed=%s certified=%s" % (u["table"], v["table"]))
        ck("%s/%s/class" % (rd, u["unit"]),
           u["identifiability_class"] == v["identifiability_class"],
           "%s vs %s" % (u["identifiability_class"], v["identifiability_class"]))
        ck("%s/%s/usable" % (rd, u["unit"]),
           u["dual_endpoint_usable"] == v["dual_endpoint_usable"],
           "%s vs %s" % (u["dual_endpoint_usable"], v["dual_endpoint_usable"]))

tot = cert["totals"]
ck("totals/n_shards", tot["n_shards"] == sum(s["n_shards"] for s in recomputed),
   tot["n_shards"])
ck("totals/n_rows", tot["n_rows"] == sum(s["n_rows"] for s in recomputed),
   tot["n_rows"])
ck("totals/n_units", tot["n_units"] == sum(s["n_units"] for s in recomputed),
   tot["n_units"])
ck("totals/n_units_usable",
   tot["n_units_usable"] == sum(s["n_units_dual_usable"] for s in recomputed),
   tot["n_units_usable"])
ck("totals/n_units_unusable",
   tot["n_units_unusable"] == sum(s["n_units_dual_unusable"] for s in recomputed),
   tot["n_units_unusable"])
ck("totals/n_dual_rows",
   tot["n_dual_rows"] == sum(s["n_dual_rows"] for s in recomputed),
   tot["n_dual_rows"])
ck("totals/usable_plus_unusable_equals_units",
   tot["n_units_usable"] + tot["n_units_unusable"] == tot["n_units"],
   (tot["n_units_usable"], tot["n_units_unusable"], tot["n_units"]))

# ------------------------------------------- independent static AST re-check
def static_fact(rel):
    """DIFFERENT implementation from 1257: uses ast.Assign node inspection."""
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    tree = ast.parse(src)
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        test = ast.get_source_segment(src, node.test) or ""
        if "hold >= HOLD_STEPS" not in test:
            continue
        seen_success, post = False, []
        for st in node.body:
            if seen_success:
                post.append(st)
            elif isinstance(st, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == "success"
                    for t in st.targets):
                seen_success = True
        full = ast.get_source_segment(src, node) or ""
        out.append({
            "top_level_break": any(isinstance(st, ast.Break) for st in post),
            "push_activated": "push_mode = True" in full,
            "success_found": seen_success,
        })
    return out


f510 = static_fact("scripts/510_pusht_vabe.py")
f538 = static_fact("scripts/538_pusht_extrinsic.py")
ck("static/510_exactly_one_criterion_branch", len(f510) == 1, len(f510))
ck("static/538_exactly_one_criterion_branch", len(f538) == 1, len(f538))
ck("static/510_success_assignment_found", f510 and f510[0]["success_found"], f510)
ck("static/538_success_assignment_found", f538 and f538[0]["success_found"], f538)
ck("static/510_top_level_break_true", f510 and f510[0]["top_level_break"], f510)
ck("static/538_top_level_break_false", f538 and not f538[0]["top_level_break"], f538)
ck("static/510_push_not_activated", f510 and not f510[0]["push_activated"], f510)
ck("static/538_push_activated", f538 and f538[0]["push_activated"], f538)

st = cert["static_source_layer"]
ck("cert_static/510_truncated",
   st["510"]["observation_window_truncated"] is True,
   st["510"]["observation_window_truncated"])
ck("cert_static/510_no_continuation",
   st["510"]["continuation_path_present"] is False,
   st["510"]["continuation_path_present"])
ck("cert_static/538_not_truncated",
   st["538"]["observation_window_truncated"] is False,
   st["538"]["observation_window_truncated"])
ck("cert_static/538_continuation",
   st["538"]["continuation_path_present"] is True,
   st["538"]["continuation_path_present"])
ck("cert_static/old_buggy_field_removed",
   all("any_branch_breaks" not in d for d in st.values()),
   list(st.keys()))

# data layer independently corroborates the static layer
mixed = [s for s in recomputed if s["round"] in ("v3.90", "v3.92", "v3.93")]
ck("data_layer/mixed_rounds_have_both_lineages",
   all(("R510" in s["runner_counts"] or "R510_like" in s["runner_counts"])
       and ("R538_push" in s["runner_counts"] or "R538_push_like" in s["runner_counts"])
       for s in mixed),
   [(s["round"], s["runner_counts"]) for s in mixed])
ck("data_layer/v3.89_all_units_structural_zero",
   all(u["identifiability_class"] == "STRUCTURAL_ZERO_COOCCURRENCE"
       for s in recomputed if s["round"] == "v3.89" for u in s["units"]),
   next(s["class_counts"] for s in recomputed if s["round"] == "v3.89"))
ck("data_layer/v3.90_92_93_R510_all_zero_and_R538_all_observed",
   all(
       all(u["identifiability_class"] ==
           ("STRUCTURAL_ZERO_COOCCURRENCE" if u["runner"] == "R510"
            else "COOCCURRENCE_OBSERVED")
           for u in s["units"])
       for s in mixed),
   [(s["round"], s["class_counts"]) for s in mixed])

# ------------------------------------------------------------- honesty bounds
b = cert["boundaries"]
expected = {
    "capability_claim": False, "changes_any_frozen_verdict": False,
    "does_not_convert_any_negative_into_positive": True,
    "identifiability_is_not_evidence_of_effect": True,
    "no_confirmation_set_used": True, "no_cross_round_inference": True,
    "no_optional_stopping": True, "no_pooled_p": True,
    "non_identifiability_is_not_evidence_of_effect": True,
    "not_a_tier": True, "p_value_computed": False,
    "retrospective_diagnostic_exploratory": True,
}
for k, v in expected.items():
    ck("boundary/%s" % k, b.get(k) is v, "%s vs %s" % (b.get(k), v))
ck("guard_rule/frozen_before_scan", cert["guard_rule"]["rule_frozen_before_scan"] is True)
ck("guard_rule/classes_complete",
   set(cert["guard_rule"]["classes"]) ==
   {"INSUFFICIENT_ROWS", "COOCCURRENCE_OBSERVED",
    "STRUCTURAL_ZERO_COOCCURRENCE", "OFFICIAL_CHANNEL_ABSENT",
    "PROJ_CHANNEL_ABSENT", "ZERO_EVENTS_ALL"},
   cert["guard_rule"]["classes"])
for k in ("episodes_run_by_this_script", "fresh_seeds_consumed"):
    ck("zero_episode/%s" % k, cert[k] == 0, cert[k])
for k in ("zero_new_statistics", "zero_new_p_values", "no_frozen_file_modified"):
    ck("flag/%s" % k, cert[k] is True, cert[k])
ck("flag/scientific_changes_NONE", cert["scientific_changes"] == "NONE")
ck("flag/all_pass_not_self_asserted",
   cert["all_pass"] is None and "all_pass_note" in cert,
   cert["all_pass"])
ck("certificate_version_v3", cert["certificate_version"] == "v3",
   cert["certificate_version"])

# ------------------------------------------------------- defect transparency
vh = cert["version_history"]
ck("version_history/three_entries", len(vh) == 3, len(vh))
ck("version_history/v1_exit1", vh[0]["exit_code"] == 1 and vh[0]["version"] == "v1", vh[0])
ck("version_history/v2_exit0", vh[1]["exit_code"] == 0 and vh[1]["version"] == "v2", vh[1])
ck("version_history/all_resolved", all(x["resolved"] is True for x in vh),
   [x["resolved"] for x in vh])

p_v1 = os.path.join(M1, "criterion_identifiability_scan_v1_DEFECT.json")
p_v2 = os.path.join(M1, "criterion_identifiability_scan_v2_STATIC_DEFECT.json")
p_r2 = os.path.join(M1, "CRITERION_IDENTIFIABILITY_PROTOCOL_M1_v2_STATIC_DEFECT.md")
p_f2 = os.path.join(M1, "fig_m1_v2_STATIC_DEFECT.png")
for p in (p_v1, p_v2, p_r2, p_f2):
    ck("defect_snapshot/%s" % os.path.basename(p), os.path.isfile(p),
       os.path.getsize(p) if os.path.isfile(p) else "MISSING")
if os.path.isfile(p_v1):
    c1 = json.load(open(p_v1, encoding="utf-8"))
    ck("defect_snapshot/v1_wrong_round_label_preserved",
       c1["rounds"][0]["round"] == "v3.376" or c1["rounds"][13]["round"] == "v3.389",
       c1["rounds"][13]["round"])
if os.path.isfile(p_v2):
    c2 = json.load(open(p_v2, encoding="utf-8"))
    ck("defect_snapshot/v2_buggy_static_preserved",
       c2["static_source_layer"]["538"].get("any_branch_breaks") is True,
       c2["static_source_layer"]["538"].get("any_branch_breaks"))

# -------------------------------------------------- report claims vs frozen files
rep = open(REPORT_PATH, encoding="utf-8").read()
ck("report/18_round_table_rows",
   len(re.findall(r"^\| v3\.\d+ \|", rep, flags=re.M)) == 18,
   len(re.findall(r"^\| v3\.\d+ \|", rep, flags=re.M)))
for token in ("17/20", "7/20", "0.012939", "v3.76-v3.84", "0.14375",
              "0.15625", "0.0096046", "0.0040634", "45/60", "54/60",
              "INCONCLUSIVE_LOW_POWER", "STRUCTURAL_ZERO_COOCCURRENCE",
              "OFFICIAL_CHANNEL_ABSENT", "INSUFFICIENT_ROWS",
              "RUNNER_LINEAGE_DETERMINES_CRITERION_IDENTIFIABILITY",
              "DO NOT break", "测不到"):
    ck("report/contains_%s" % token, token in rep, token[:28])
ck("report/no_v2_buggy_field_name", "any_branch_breaks" not in rep)
ck("report/static_table_510_true_538_false",
   bool(re.search(r"\| 510 \|[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|\s*\*\*True\*\*", rep))
   and bool(re.search(r"\| 538 \|[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|\s*\*\*False\*\*", rep)),
   "510=True / 538=False")

v389 = json.load(open(os.path.join(ROOT, "results", "v389", "v389_blind_verdict.json"),
                      encoding="utf-8"))
v390 = json.load(open(os.path.join(ROOT, "results", "v390", "v390_blind_verdict.json"),
                      encoding="utf-8"))
v392 = json.load(open(os.path.join(ROOT, "results", "v392", "v392_blind_verdict.json"),
                      encoding="utf-8"))
v393 = json.load(open(os.path.join(ROOT, "results", "v393", "v393_blind_verdict.json"),
                      encoding="utf-8"))
ck("frozen/v389_verdict_unchanged",
   v389["verdict"] == "INCONCLUSIVE_LOW_POWER", v389["verdict"])
ck("frozen/v389_runner_is_510",
   v389["runner_used"] == "scripts/510_pusht_vabe.py", v389["runner_used"])
ck("frozen/v389_nine_rounds_v3.76-v3.84",
   "v3.76-v3.84" in v389["scientific_position"]["nine_rounds_experiment_A_verdict"],
   v389["scientific_position"]["nine_rounds_experiment_A_verdict"])
ck("frozen/v390_verdict_unchanged",
   v390["verdict"] == "RUNNER_LINEAGE_DETERMINES_CRITERION_IDENTIFIABILITY",
   v390["verdict"])
ck("frozen/v390_no_tier1_nomination", v390["no_tier1_nomination"] is True)
sec = v390["secondary_DESCRIPTIVE_ONLY"]["R510"]
ck("frozen/v390_delta_RI1_C_PROJ", sec["RI1/C_PROJ"]["delta"] == 0.14375)
ck("frozen/v390_delta_RI2_C_PROJ", sec["RI2/C_PROJ"]["delta"] == 0.15625)
ck("frozen/v390_holm_RI1", "0.0096046" in ("%.7f" % sec["RI1/C_PROJ"]["holm_adjusted_p_within_runner"]))
ck("frozen/v390_holm_RI2", "0.0040634" in ("%.7f" % sec["RI2/C_PROJ"]["holm_adjusted_p_within_runner"]))
ck("frozen/v390_all_C_PROJ_no_tier_decision",
   all(sec[k]["no_tier_decision"] is True for k in ("RI1/C_PROJ", "RI2/C_PROJ")))
ck("frozen/v392_verdict_unchanged",
   v392["verdict"] == "INCONCLUSIVE_LOW_POWER_FLOOR", v392["verdict"])
ck("frozen/v393_verdict_unchanged",
   v393["verdict"] == "OBSERVATION_WINDOW_TRUNCATION_PARTIALLY_CONFIRMED",
   v393["verdict"])

# ------------------------------------------------------------------ 300 DPI
def png_dpi(path):
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n" or not d:
        return None
    off = 8
    while off + 12 <= len(d):
        ln = struct.unpack(">I", d[off:off + 4])[0]
        typ = d[off + 4:off + 8]
        if typ == b"pHYs":
            px, py, unit = struct.unpack(">IIB", d[off + 8:off + 17])
            return (px * 0.0254, py * 0.0254, unit)
        off += 12 + ln
    return None


ck("figure/exists", os.path.isfile(FIG_PATH),
   os.path.getsize(FIG_PATH) if os.path.isfile(FIG_PATH) else "MISSING")
if os.path.isfile(FIG_PATH):
    dpi = png_dpi(FIG_PATH)
    ck("figure/has_pHYs", dpi is not None, dpi)
    if dpi:
        ck("figure/dpi_x_300", abs(dpi[0] - 300) < 0.1, dpi[0])
        ck("figure/dpi_y_300", abs(dpi[1] - 300) < 0.1, dpi[1])
        ck("figure/pHYs_unit_is_meter", dpi[2] == 1, dpi[2])
    ck("figure/size_plausible", os.path.getsize(FIG_PATH) > 50000,
       os.path.getsize(FIG_PATH))

# ------------------------------------------------------------------- verdict
passed = sum(1 for c in CHECKS if c["passed"])
out = {
    "all_pass": passed == len(CHECKS),
    "checks": CHECKS,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "does_not_import_1257": True,
    "episodes_run_by_this_script": 0,
    "fresh_process": True,
    "kind": "M1 INDEPENDENT VERIFIER (ZERO-EPISODE)",
    "n_checks": len(CHECKS),
    "n_passed": passed,
    "n_failed": len(CHECKS) - passed,
    "p_value_computed": False,
    "static_implementation_differs_from_1257": "ast.Assign inspection vs regex",
    "zero_new_p_values": True,
    "zero_new_statistics": True,
}
with open(os.path.join(M1, "m1_independent_verify.json"), "w",
          encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("1258 INDEPENDENT VERIFY: %d/%d all_pass=%s" %
      (passed, len(CHECKS), out["all_pass"]))
for c in CHECKS:
    if not c["passed"]:
        print("  FAIL %-60s %s" % (c["name"], c["detail"]))
