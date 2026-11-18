#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""763 - v3.59 OFF bit-equivalence + CAB mechanism-activation smoke.

Uses ONLY H-pool seeds 3300000 / 3300001 (8 development episodes).
Proves (a) 521 without --cab is bit-identical to frozen 520, and
(b) with --cab the per-episode LDP admission count is capped at B=3.
These are development-pool episodes, disclosed in the preregistration.
"""
import os
import json
import glob
import hashlib
import datetime
import subprocess

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
PY = os.path.join(ROOT, ".venv_pusht", "bin", "python")
OUT = os.path.join(PDIR, "v359_smoke.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
RULE = SC["rule"]
B = RULE["mechanism"]["budget_B_FROZEN"]
assert B == 3
assert RULE["seed_rule"]["pools_FROZEN"]["H"] == [3300000, 3300039]

CMDS = {
    "off520": ("scripts/520_pusht_ldp.py --vabe --vabe-arm BR", False),
    "off521": ("scripts/521_pusht_cab.py --vabe --vabe-arm BR", False),
    "on520": ("scripts/520_pusht_ldp.py --vabe --vabe-arm BR --ldp", True),
    "on521": ("scripts/521_pusht_cab.py --vabe --vabe-arm BR --ldp --cab",
              True),
}
SEEDS = [3300000, 3300001]
env = dict(os.environ)
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
          "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    env[k] = "1"

outs = {}
procs = []
for name, (cmd, _) in CMDS.items():
    path = os.path.join(PDIR, "v359_smoke_%s.json" % name)
    assert not os.path.isfile(path), "smoke output exists: " + path
    argv = [PY] + cmd.split() + [
        "--seeds"] + [str(s) for s in SEEDS] + [
        "--label", "V359_SMOKE_" + name.upper(), "--out", path]
    log = open(os.path.join(ROOT, "logs", "v359_smoke_%s.log" % name), "w")
    procs.append((name, path, subprocess.Popen(
        argv, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT), log))
for name, path, p, log in procs:
    rc = p.wait()
    log.close()
    assert rc == 0, "smoke %s failed rc=%d" % (name, rc)
    assert os.path.isfile(path) and os.path.getsize(path) > 0
    outs[name] = J(path)

# ---- (a) OFF bit-equivalence ---------------------------------------------
eq = []
for a, b in zip(outs["off520"]["rows"], outs["off521"]["rows"]):
    assert int(a["seed"]) == int(b["seed"])
    eq.append(a.get("cov_curve") == b.get("cov_curve"))
assert all(eq), "OFF520 != OFF521 cov_curve: %r" % eq
assert outs["off521"]["config"]["cab"] is False
assert outs["off520"]["config"]["ldp"] is False
assert outs["off521"]["config"]["ldp"] is False

# ---- (b) CAB mechanism activation ----------------------------------------
rows520 = outs["on520"]["rows"]
rows521 = outs["on521"]["rows"]
picks520 = [int((r.get("family_picks") or {}).get("LDP", 0)) for r in rows520]
picks521 = [int((r.get("family_picks") or {}).get("LDP", 0)) for r in rows521]
assert max(picks521) <= B, "cap violated: %r" % picks521
assert outs["on521"]["config"]["cab"] is True
assert outs["on521"]["config"]["cab_budget"] == B
blocked = [int(r.get("cab_blocked", 0)) for r in rows521]
changed = sum(1 for a, b in zip(rows520, rows521)
              if a.get("cov_curve") != b.get("cov_curve"))

cert = dict(
    certificate="V359 OFF BIT-EQUIVALENCE + CAB MECHANISM ACTIVATION SMOKE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope_rule_sha256=SC["rule_sha256"],
    seeds=SEEDS,
    episodes_run=len(CMDS) * len(SEEDS),
    episode_pool="H (DESCRIPTIVE ONLY development pool)",
    off520_vs_off521_cov_curve_identical=all(eq),
    off520_vs_off521_per_seed=eq,
    config=dict(
        off520=outs["off520"]["config"],
        off521=outs["off521"]["config"],
        on521=outs["on521"]["config"]),
    budget_B=B,
    on520_ldp_picks=picks520,
    on521_ldp_picks=picks521,
    on521_max_ldp_picks=max(picks521),
    on521_cab_blocked=blocked,
    on520_vs_on521_changed_pairs=changed,
    mechanism_activated=(max(picks521) <= B and
                         any(x > 0 for x in picks521)),
    cap_verified=(max(picks521) <= B),
    smoke_outputs={k: sha(os.path.join(PDIR, "v359_smoke_%s.json" % k))
                   for k in CMDS},
    honest_boundary=(
        "Mechanism activation and OFF bit-equivalence are NOT effect "
        "improvements, NOT significance and NOT a Tier. They only prove "
        "the derived runner is correct and the cap is enforced."),
    policy_episodes_run=len(CMDS) * len(SEEDS),
    episodes_run_by_this_script=len(CMDS) * len(SEEDS),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 SMOKE | OFF520==OFF521", all(eq),
      "| B=%d | ON520 picks %s -> ON521 picks %s"
      % (B, picks520, picks521))
print("cab_blocked", blocked, "| changed pairs", changed,
      "| cap_verified", cert["cap_verified"])
