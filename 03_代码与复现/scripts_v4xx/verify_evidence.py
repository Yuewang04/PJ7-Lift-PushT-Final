"""Recompute every aggregate in the evidence folder from the per-episode rows.

Purpose: the package's numbers must be verifiable without trusting the prose.
This script reads each JSON in 05_关键证据/, finds the per-episode list
(`rows` / `rollouts` / `episodes`), recounts successes, and compares with any
declared aggregate (`n_ok`, `n_success`, `summaries.n_success`, ...).  Any
mismatch is reported as FAIL.

Usage:
    python verify_evidence.py            # check the folder next to this script
    python verify_evidence.py <dir>
"""
import json
import os
import sys

ROW_KEYS = ("rows", "rollouts", "episodes", "results")
AGG_KEYS = ("n_ok", "n_success", "n_episodes", "n_total", "success_rate")


def get_rows(d):
    for k in ROW_KEYS:
        if isinstance(d.get(k), list):
            return k, d[k]
    return None, None


def declared(d):
    out = {}
    for k in AGG_KEYS:
        if isinstance(d.get(k), (int, float)):
            out[k] = d[k]
    s = d.get("summaries")
    if isinstance(s, dict):
        for k in ("n_success", "n_episodes", "success_rate"):
            if isinstance(s.get(k), (int, float)):
                out["summaries." + k] = s[k]
    return out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(root, "..", "..", "05_关键证据")) if root.endswith("scripts_v4xx") else root
    files = sorted(f for f in os.listdir(root) if f.endswith(".json"))
    bad = 0
    checked = 0
    for f in files:
        p = os.path.join(root, f)
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception as e:
            print("SKIP  %-52s (unreadable: %s)" % (f, e))
            continue
        if not isinstance(d, dict):
            continue
        rk, rows = get_rows(d)
        if rows is None:
            continue
        ok = sum(1 for r in rows if isinstance(r, dict) and r.get("success"))
        n = len(rows)
        decl = declared(d)
        msgs = []
        for k, v in decl.items():
            if k in ("n_ok", "n_success", "summaries.n_success") and int(v) != ok:
                msgs.append("%s=%s but rows give %d" % (k, v, ok))
            if k in ("n_total", "n_episodes", "summaries.n_episodes") and int(v) != n:
                msgs.append("%s=%s but rows have %d" % (k, v, n))
            if k in ("success_rate", "summaries.success_rate") and abs(float(v) - ok / max(n, 1)) > 0.002:
                msgs.append("%s=%.4f but rows give %.4f" % (k, float(v), ok / max(n, 1)))
        checked += 1
        if msgs:
            bad += 1
            print("FAIL  %-52s %d/%d  <- %s" % (f, ok, n, "; ".join(msgs)))
        else:
            print("ok    %-52s %d/%d" % (f, ok, n))
    print("\nchecked %d files, %d mismatch" % (checked, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
