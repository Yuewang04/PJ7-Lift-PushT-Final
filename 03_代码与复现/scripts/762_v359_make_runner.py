#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""762 - derive 521_pusht_cab.py from the FROZEN v3.58 runner 520.

ONE mechanism change: gate the LDP injection with a capped admission
budget. --cab absent => literal no-op, control path bit-identical to 520.
Zero episodes.
"""
import os
import ast
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "520_pusht_ldp.py")
DST = os.path.join(SDIR, "521_pusht_cab.py")
OUT = os.path.join(PDIR, "v359_runner_derivation.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
D358 = J(os.path.join(PDIR, "v358_runner_derivation.json"))
RULE = SC["rule"]
assert RULE["status"] == \
    "FROZEN BEFORE ANY v3.59 STATISTIC, EPISODE OR ARTIFACT"
assert RULE["mechanism"]["budget_B_FROZEN"] == 3
assert RULE["frozen_v358_artifacts"]["520_pusht_ldp.py"] == sha(SRC) == \
    D358["derived_sha256"]
assert not os.path.isfile(DST), "derived runner already exists"
src = open(SRC, encoding="utf-8").read()

R = []

# 1. module-level switches -------------------------------------------------
OLD1 = """LDP_ON = False
LDP_M = 6
_LDP = None
"""
NEW1 = """LDP_ON = False
LDP_M = 6
_LDP = None

# ---- v3.59 CAB: capped ADMISSION budget (set from CLI in main) ------------
CAB_ON = False
CAB_BUDGET = 3
"""
R.append(("module switches", OLD1, NEW1))

# 2. per-episode counters --------------------------------------------------
OLD2 = """    curve, picks, pairs = [], [], []
"""
NEW2 = """    curve, picks, pairs = [], [], []
    cab_admitted = 0
    cab_blocked = 0
"""
R.append(("per-episode counters", OLD2, NEW2))

# 3. the ONLY mechanism change: gated injection ----------------------------
OLD3 = """            # ---- v3.58 LDP INJECTION (LDP_ON=False => exact no-op) ----
            if LDP_ON:
                for _ldp_sq in ldp_propose(im, agent, seed,
                                           ldp_replan_idx, m=LDP_M):
                    cands_a.append(("LDP", _ldp_sq, None))
                ldp_replan_idx += 1
"""
NEW3 = """            # ---- v3.59 CAB: capped admission of learned chunks ----
            if LDP_ON:
                if (not CAB_ON) or picks.count("LDP") < CAB_BUDGET:
                    for _ldp_sq in ldp_propose(im, agent, seed,
                                               ldp_replan_idx, m=LDP_M):
                        cands_a.append(("LDP", _ldp_sq, None))
                    cab_admitted += 1
                else:
                    cab_blocked += 1
                ldp_replan_idx += 1
"""
R.append(("gated injection", OLD3, NEW3))

# 4. row-level mechanism evidence -----------------------------------------
OLD4 = """                family_picks={tg: picks.count(tg) for tg in sorted(set(picks))},
"""
NEW4 = """                family_picks={tg: picks.count(tg) for tg in sorted(set(picks))},
                cab_admitted=int(cab_admitted), cab_blocked=int(cab_blocked),
"""
R.append(("row mechanism fields", OLD4, NEW4))

# 5. CLI flag --------------------------------------------------------------
OLD5 = """    ap.add_argument("--ldp", action="store_true")
"""
NEW5 = """    ap.add_argument("--ldp", action="store_true")
    ap.add_argument("--cab", action="store_true")
"""
R.append(("CLI flag", OLD5, NEW5))

# 6. CLI global switch -----------------------------------------------------
OLD6 = """    global VABE_ON, VABE_RESIDUAL, LDP_ON
    VABE_ON = bool(args.vabe)
    LDP_ON = bool(args.ldp)
"""
NEW6 = """    global VABE_ON, VABE_RESIDUAL, LDP_ON, CAB_ON
    VABE_ON = bool(args.vabe)
    LDP_ON = bool(args.ldp)
    CAB_ON = bool(args.cab)
"""
R.append(("CLI global switch", OLD6, NEW6))

# 7. output config field ---------------------------------------------------
OLD7 = """               config=dict(vabe=bool(args.vabe),
                           ldp=bool(args.ldp),
"""
NEW7 = """               config=dict(vabe=bool(args.vabe),
                           ldp=bool(args.ldp),
                           cab=bool(args.cab),
                           cab_budget=int(CAB_BUDGET),
"""
R.append(("output config field", OLD7, NEW7))

records = []
for name, old, new in R:
    n = src.count(old)
    assert n == 1, "anchor %r hit %d times (expected 1)" % (name, n)
    src = src.replace(old, new, 1)
    records.append({"anchor": name,
                    "old_sha256": hashlib.sha256(
                        old.encode("utf-8")).hexdigest(),
                    "new_sha256": hashlib.sha256(
                        new.encode("utf-8")).hexdigest(),
                    "occurrences": n})

ast.parse(src)
assert 'picks.count("LDP") < CAB_BUDGET' in src
assert "cab_blocked += 1" in src
assert "ldp_replan_idx += 1" in src
assert 'ap.add_argument("--cab", action="store_true")' in src
assert "CAB_BUDGET = 3" in src
# everything else must be byte-identical to 520 outside the 7 anchors
old_src = open(SRC, encoding="utf-8").read()
assert old_src.count("def run(") == src.count("def run(")
assert old_src.count("np.dot(W, phi)") == src.count("np.dot(W, phi)")

with open(DST, "w", encoding="utf-8", newline="") as f:
    f.write(src)
assert sha(DST) == hashlib.sha256(src.encode("utf-8")).hexdigest()

cert = dict(
    certificate="V359 RUNNER DERIVATION (EXACT ANCHORS)",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope_rule_sha256=SC["rule_sha256"],
    source="scripts/520_pusht_ldp.py",
    source_sha256=sha(SRC),
    derived="scripts/521_pusht_cab.py",
    derived_sha256=sha(DST),
    v358_vabe_510_sha256=sha(os.path.join(SDIR, "510_pusht_vabe.py")),
    checkpoint_sha256=sha(os.path.join(PDIR, "v358_ldp_ckpt.pt")),
    model_definition_sha256=sha(os.path.join(SDIR, "v358_ldp.py")),
    budget_B=3,
    replacements=records,
    n_replacements=len(records),
    cab_off_is_literal_no_op=True,
    rng_invariant=(
        "ldp_replan_idx increments at EVERY replan even when the injection "
        "is blocked, so the DDIM RNG sequence before the cap is identical "
        "to v3.58."),
    orthogonality=(
        "Only the ADMISSION POLICY changes. Chunk source, checkpoint, "
        "model, state estimation, action values, verifier, weights and "
        "commitment cadence are all untouched."),
    mechanism_activation_invariant=(
        "For every ON episode, family_picks['LDP'] <= 3; cab_blocked > 0 "
        "on episodes that would otherwise have exceeded the budget."),
    episodes_run_by_this_script=0,
    policy_episodes_run=0,
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 RUNNER DERIVED", sha(DST))
print("anchors", len(records), "| B=3 | CAB off literal no-op | 0 episodes")
for r in records:
    print("  ", r["anchor"])
