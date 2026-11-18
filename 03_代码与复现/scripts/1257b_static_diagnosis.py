#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1257b -- ZERO-EPISODE READ-ONLY diagnosis of the M1 static AST layer.

Purpose: the first successful M1 run printed static {'510': True, '538': True},
which CONTRADICTS the frozen v3.92/v3.93 source attribution (510 breaks at the
project-criterion step; 538 banks and continues). This script locates every
Break node, its enclosing structure, and every hold-related If branch, so the
detector can be corrected on FACTS rather than by assumption.

It also dumps the M1 certificate summary and the frozen verdict strings so the
M1 protocol report's quantitative claims can be checked against frozen files.

NO episode, NO statistic, NO p-value, NO file is modified.
"""
import ast
import glob
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def parent_map(tree):
    p = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            p[c] = n
    return p


def diag(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    parent = parent_map(tree)
    print("\n==== %s ====" % os.path.relpath(path, ROOT))

    print("-- all Break nodes and their ancestors --")
    for n in ast.walk(tree):
        if isinstance(n, ast.Break):
            chain = []
            q = n
            for _ in range(6):
                q = parent.get(q)
                if q is None:
                    break
                chain.append("%s@%s" % (type(q).__name__, getattr(q, "lineno", "?")))
            src_line = src.splitlines()[n.lineno - 1].strip()[:100] if n.lineno <= len(src.splitlines()) else ""
            print("  BREAK line=%d | %s" % (n.lineno, " > ".join(chain)))
            print("         src: %s" % src_line)

    print("-- all hold-related If branches --")
    for n in ast.walk(tree):
        if not isinstance(n, ast.If):
            continue
        seg = ast.get_source_segment(src, n.test) or ""
        if "HOLD_STEPS" in seg or "hold" in seg.lower():
            br = [x.lineno for x in ast.walk(n) if isinstance(x, ast.Break)]
            direct_br = [x.lineno for b in n.body for x in ast.walk(b)
                         if isinstance(x, ast.Break)]
            print("  IF line=%d test=%r" % (n.lineno, seg.strip()[:100]))
            print("       nested_break_lines=%s direct_body_break_lines=%s" % (br, direct_br))
            body_src = "\n".join(ast.get_source_segment(src, b) or "" for b in n.body)
            print("       body head: %s" % body_src.strip().replace("\n", " | ")[:220])

    print("-- lines containing the word break --")
    for i, l in enumerate(src.splitlines(), 1):
        if "break" in l:
            print("   %4d | %s" % (i, l.strip()[:130]))


for rel in ("scripts/510_pusht_vabe.py", "scripts/538_pusht_extrinsic.py"):
    diag(os.path.join(ROOT, rel))

cert_path = os.path.join(ROOT, "results", "identifiability_m1",
                        "criterion_identifiability_scan.json")
cert = json.load(open(cert_path, encoding="utf-8"))
print("\n==== M1 certificate summary ====")
print("totals:", cert["totals"])
print("static_source_layer:")
for k, v in cert["static_source_layer"].items():
    print("  %s: any_branch_breaks=%s source=%s" %
          (k, v.get("any_branch_breaks"), v.get("source")))
    for b in v.get("criterion_branches", []):
        print("     ", b)
for s in cert["rounds"]:
    print("  %-7s shards=%3d rows=%4d units=%3d dual_rows=%4d rate=%.5f usable=%2d/%2d %s" %
          (s["round"], s["n_shards"], s["n_rows"], s["n_units"], s["n_dual_rows"],
           s["dual_rate_all_rows"] or 0.0, s["n_units_dual_usable"],
           s["n_units"], s["class_counts"]))

print("\n==== v3.89 / v3.92 unit detail ====")
for rd in ("v3.89", "v3.92"):
    s = next(x for x in cert["rounds"] if x["round"] == rd)
    for u in s["units"]:
        print("  %-7s %-22s %-14s rows=%4d table=%s class=%s" %
              (rd, u["unit"], u["runner"], u["n_rows"], u["table"],
               u["identifiability_class"]))

print("\n==== frozen verdict strings (v3.76..v3.93) ====")
for v in range(376, 394):
    d = os.path.join(ROOT, "results", "v%d" % v)
    fs = sorted(glob.glob(os.path.join(d, "*verdict*.json")))
    for p in fs:
        try:
            o = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print("  v3.%d %s ERR %s" % (v - 300, os.path.basename(p), e))
            continue
        hits = {}
        for k, val in o.items():
            if isinstance(val, str) and val.upper() == val and len(val) < 90 and (
                    "VERDICT" in val or "TIER" in val or "REPLICATION" in val
                    or "CONFIRM" in val or "INCONCLUSIVE" in val
                    or "ABSENT" in val or "TRUNCATION" in val):
                hits[k] = val
        print("  v3.%d %-38s %s" % (v - 300, os.path.basename(p), hits))
