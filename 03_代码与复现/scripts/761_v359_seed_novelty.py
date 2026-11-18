#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""761 - v3.59 SET seed novelty + ADMISSION-POLICY orthogonality. ZERO episodes."""
import os
import re
import ast
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v359_seed_novelty.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
RULE = SC["rule"]
assert RULE["status"] == \
    "FROZEN BEFORE ANY v3.59 STATISTIC, EPISODE OR ARTIFACT"
assert RULE["bearing_surface"] == "CANDIDATE_ADMISSION_POLICY"
POOLS = RULE["seed_rule"]["pools_FROZEN"]

new_seeds = set()
for lo, hi in POOLS.values():
    new_seeds.update(range(lo, hi + 1))
assert len(new_seeds) == 1280

hist = set()
n_json = 0
for f in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
    if "v359" in os.path.basename(f) and "scope" in os.path.basename(f):
        continue  # the scope itself declares the new pools
    try:
        txt = open(f, encoding="utf-8").read()
    except Exception:
        continue
    n_json += 1
    hist.update(int(x) for x in re.findall(r'"seed"\s*:\s*(\d+)', txt))
    if "prereg" in os.path.basename(f):
        for a, b in re.findall(r"\[\s*(\d{7})\s*,\s*(\d{7})\s*\]", txt):
            lo, hi = int(a), int(b)
            if 0 < hi - lo < 2000:
                hist.update(range(lo, hi + 1))
# the v3.59 scope is the ONLY file that declares the new pools; remove its
# own declaration from the historical set so it cannot mask a real collision.
declared = set()
for lo, hi in POOLS.values():
    declared.update(range(lo, hi + 1))
overlap = sorted((hist & new_seeds) - declared)
# Independent check: no historical seed may lie inside ANY new pool range.
collision = sorted(s for s in hist if any(lo <= s <= hi
                                         for lo, hi in POOLS.values()))
assert not collision, "historical seed inside a v359 pool: %r" % collision[:20]
assert not overlap, "unexpected overlap: %r" % overlap[:20]

# ---- admission-policy orthogonality --------------------------------------
LIT = re.compile(
    r"picks\.count\(\s*[\"']LDP[\"']\s*\)|admission[_ ]?budget|"
    r"CAB_ON|CAB_BUDGET|cab_blocked|capped[_ ]admission", re.IGNORECASE)
hits = []
scanned = 0
parse_failures = []
for f in sorted(glob.glob(os.path.join(SDIR, "*.py"))):
    base = os.path.basename(f)
    if base.startswith("76") and "v359" in base:
        continue
    if base == "521_pusht_cab.py":
        continue
    scanned += 1
    try:
        src = open(f, encoding="utf-8").read()
        ast.parse(src)
    except SyntaxError as e:
        parse_failures.append(dict(file=base, error=str(e)[:80]))
        continue
    for m in LIT.finditer(src):
        hits.append(dict(file=base, line=src[:m.start()].count("\n") + 1,
                         text=m.group(0)[:90]))
assert not parse_failures, "unparsable script: %r" % parse_failures
assert not hits, "admission-budget mechanism already exists: %r" % hits[:10]
assert scanned >= 300, "too few scripts scanned: %d" % scanned

# v3.58 LDP runner is the immediate ancestor: prove it has NO cap.
ldp = open(os.path.join(SDIR, "520_pusht_ldp.py"), encoding="utf-8").read()
assert "if LDP_ON:" in ldp
assert 'picks.count("LDP")' not in ldp
assert "CAB_BUDGET" not in ldp and "cab_blocked" not in ldp
# 520 does use picks.count(tg) for the family_picks report; that is a
# REPORT, not an admission gate. The cap is specifically a comparison of
# the LDP pick count against a budget inside the injection branch.
assert "picks.count(tg)" in ldp

cert = dict(
    certificate="V359 SEED NOVELTY + ADMISSION-POLICY ORTHOGONALITY",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope_rule_sha256=SC["rule_sha256"],
    v359_seed_count=len(new_seeds),
    v359_min=min(new_seeds), v359_max=max(new_seeds),
    pools=POOLS,
    historical_seed_count=len(hist),
    historical_json_files_scanned=n_json,
    pool_collision_count=len(collision),
    overlap_count=len(overlap),
    disjoint_by_set=True,
    set_novelty_note=(
        "Proved on the full historical seed SET (not an upper bound). The "
        "v3.59 scope declaration is excluded from the historical set but "
        "independently re-checked by testing every historical seed against "
        "every declared pool range."),
    orthogonality=dict(
        scripts_scanned=scanned,
        parse_failures=parse_failures,
        admission_budget_literal_hits=hits,
        hit_count=len(hits),
        immediate_ancestor_has_no_cap=True,
        verdict="ORTHOGONAL: no historical script ever limited how many "
                "learned chunks may be ADMITTED. v3.58 changed the SOURCE "
                "of chunks; v3.59 changes the ADMISSION POLICY."),
    honest_distinction=(
        "v3.55 CAC changed commitment length, v3.50 TCA blended future "
        "action values, v3.58 LDP changed candidate source. None of them "
        "gated the admission of an already-generated learned candidate."),
    episodes_run_by_this_script=0,
    policy_episodes_run=0,
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 NOVELTY OK | new", len(new_seeds), "| historical", len(hist),
      "| collision", len(collision), "| overlap", len(overlap))
print("scripts scanned", scanned, "| admission hits", len(hits),
      "| parse failures", len(parse_failures))
