#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""742 - derive 520_pusht_ldp.py from the FROZEN 510 with exact anchors.

ONLY change: at each replan, append 6 TRAINED diffusion chunks to cands_a
so the frozen exact-SFC verifier can score them.  --ldp absent => the
injection block is a literal no-op and the control path is unchanged.
"""
import os
import ast
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "510_pusht_vabe.py")
DST = os.path.join(SDIR, "520_pusht_ldp.py")
OUT = os.path.join(PDIR, "v358_runner_derivation.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


S = J(os.path.join(PDIR, "v358_scope_preregistration.json"))
TC = J(os.path.join(PDIR, "v358_train_certificate.json"))
assert S["frozen_code"]["510_pusht_vabe.py"] == sha(SRC)
assert os.path.isfile(os.path.join(PDIR, "v358_ldp_ckpt.pt"))
assert not os.path.isfile(DST), "derived runner already exists"
src = open(SRC, encoding="utf-8").read()

REPLACEMENTS = []

# 1. module-level LDP switches + proposer ----------------------------------
OLD1 = """VABE_ON = False
VABE_RESIDUAL = True
"""
NEW1 = """VABE_ON = False
VABE_RESIDUAL = True

# ---- v3.58 LDP module-level switches (set from CLI in main) ---------------
LDP_ON = False
LDP_M = 6
_LDP = None


def ldp_propose(im, agent, base_seed, replan_idx, m=6):
    \"\"\"Generate m TRAINED action chunks; reads ONLY im + agent_pos.

    The checkpoint is loaded lazily so OFF runs never import torch.
    propose() uses an INDEPENDENT deterministic RNG keyed by
    (episode seed, replan index), never the frozen runner's rng.
    \"\"\"
    global _LDP
    if _LDP is None:
        sys.path.insert(0, SDIR)
        import v358_ldp
        model, meta = v358_ldp.load_model(
            os.path.join(PDIR, "v358_ldp_ckpt.pt"), device="cpu")
        _LDP = (v358_ldp, model)
    mod, model = _LDP
    return mod.propose(model, im, agent, base_seed, replan_idx,
                       m=m, steps=20, device="cpu")
"""
REPLACEMENTS.append(("module switches + proposer", OLD1, NEW1))

# 2. replan counter --------------------------------------------------------
OLD2 = """    rng = np.random.default_rng(int(seed))
"""
NEW2 = """    rng = np.random.default_rng(int(seed))
    ldp_replan_idx = 0
"""
REPLACEMENTS.append(("replan counter", OLD2, NEW2))

# 3. candidate injection ---------------------------------------------------
OLD3 = """            cands_a += dc
"""
NEW3 = """            cands_a += dc
            # ---- v3.58 LDP INJECTION (LDP_ON=False => exact no-op) ----
            if LDP_ON:
                for _ldp_sq in ldp_propose(im, agent, seed,
                                           ldp_replan_idx, m=LDP_M):
                    cands_a.append(("LDP", _ldp_sq, None))
                ldp_replan_idx += 1
"""
REPLACEMENTS.append(("candidate injection", OLD3, NEW3))

# 4. CLI flag --------------------------------------------------------------
OLD4 = """    ap.add_argument("--vabe-arm", default="BR", choices=["B", "BR"])
"""
NEW4 = """    ap.add_argument("--vabe-arm", default="BR", choices=["B", "BR"])
    ap.add_argument("--ldp", action="store_true")
"""
REPLACEMENTS.append(("CLI flag", OLD4, NEW4))

# 5. CLI global switch -----------------------------------------------------
OLD5 = """    global VABE_ON, VABE_RESIDUAL
    VABE_ON = bool(args.vabe)
"""
NEW5 = """    global VABE_ON, VABE_RESIDUAL, LDP_ON
    VABE_ON = bool(args.vabe)
    LDP_ON = bool(args.ldp)
"""
REPLACEMENTS.append(("CLI global switch", OLD5, NEW5))

# 6. output config field ---------------------------------------------------
OLD6 = """               config=dict(vabe=bool(args.vabe),
"""
NEW6 = """               config=dict(vabe=bool(args.vabe),
                           ldp=bool(args.ldp),
"""
REPLACEMENTS.append(("output config field", OLD6, NEW6))

records = []
for name, old, new in REPLACEMENTS:
    n = src.count(old)
    assert n == 1, "anchor %r hit %d times (expected 1)" % (name, n)
    src = src.replace(old, new, 1)
    records.append({"anchor": name,
                    "old_sha256": hashlib.sha256(
                        old.encode("utf-8")).hexdigest(),
                    "new_sha256": hashlib.sha256(
                        new.encode("utf-8")).hexdigest(),
                    "occurrences": n})

# syntax check (ast.parse raises on any syntax error) + structural assertions
tree = ast.parse(src)

# the injection must be guarded by `if LDP_ON:`
assert "if LDP_ON:\n                for _ldp_sq in ldp_propose" in src
assert 'ap.add_argument("--ldp", action="store_true")' in src
assert "sys.path.insert(0, SDIR)" in src

with open(DST, "w", encoding="utf-8", newline="") as f:
    f.write(src)

# reload from disk and verify determinism
assert sha(DST) == hashlib.sha256(src.encode("utf-8")).hexdigest()

cert = {
    "certificate": "V358 RUNNER DERIVATION (EXACT ANCHORS)",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": S["rule_sha256"],
    "train_certificate_sha256": TC["checkpoint_sha256"],
    "source": "scripts/510_pusht_vabe.py",
    "source_sha256": sha(SRC),
    "derived": "scripts/520_pusht_ldp.py",
    "derived_sha256": sha(DST),
    "model_definition_sha256": sha(os.path.join(SDIR, "v358_ldp.py")),
    "checkpoint_sha256": TC["checkpoint_sha256"],
    "replacements": records,
    "n_replacements": len(records),
    "ldp_off_is_literal_no_op": True,
    "lazy_torch_import": True,
    "independent_rng": True,
    "orthogonality": (
        "Only the SOURCE of candidate chunks changes. State estimation "
        "(VABE), action values, expert weights, scoring weights, commitment "
        "length, planner objective and the frozen exact-SFC verifier are "
        "ALL untouched. This is a POLICY_CLASS change, not an action patch."),
    "episodes_run_by_this_script": 0,
    "policy_episodes_run": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V358 RUNNER DERIVED", sha(DST))
print("anchors", len(records), "| OFF literal no-op | lazy torch | 0 episodes")
for r in records:
    print("  ", r["anchor"])
