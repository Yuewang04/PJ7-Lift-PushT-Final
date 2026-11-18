#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""419 - READ-ONLY diagnosis of the V348 AUDIT 104/105 failure.

Reproduces 415's rev0 has_spin() decision on the authoritative documents,
prints every SPIN hit with 60-char context on BOTH sides, and classifies the
hit as (a) a real positive assertion or (b) a quoted / negated phrase inside
a "banned wording" compliance statement.  ZERO episodes.  Writes NO
certificate and changes NO scientific anchor.
"""
import io
import re
import sys

SPIN = ["结果为正向", "有净收益", "有效提升", "成功提分",
        "实现提分", "显著提分", "净收益只说明", "在全新 seed 上有净收益"]
NEG = ("≠", "不等于", "不是", "没有", "不代表", "不写成", "非")


def has_spin_rev0(t):
    """Exact copy of 415 rev0 has_spin(), extended to report the hit."""
    for s in SPIN:
        for m in re.finditer(re.escape(s), t):
            ctx = t[max(0, m.start() - 14):m.start()]
            if not any(k in ctx for k in NEG):
                return True, s, m.start(), ctx
    return False, None, None, None


def scan(path):
    t = io.open(path, encoding="utf-8").read()
    verdict = has_spin_rev0(t)
    print("FILE", path, "bytes", len(t))
    print("  rev0_has_spin", verdict[0], "hit", verdict[1],
          "offset", verdict[2], "rev0_left14", repr(verdict[3]))
    total = 0
    for s in SPIN:
        for m in re.finditer(re.escape(s), t):
            total += 1
            before = t[max(0, m.start() - 60):m.start()]
            after = t[m.end():m.end() + 60]
            quoted = ("「" in t[max(0, m.start() - 2):m.start()] or
                      "「" in t[max(0, m.start() - 1):m.start()])
            print("  HIT", repr(s), "offset", m.start(), "quoted_before", quoted)
            print("    BEFORE", repr(before))
            print("    AFTER ", repr(after))
    print("  TOTAL_HITS", total)
    return t


if __name__ == "__main__":
    for p in sys.argv[1:]:
        scan(p)
