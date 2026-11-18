#!/usr/bin/env python
"""766 - v3.59 UNIQUE pre-registered paired blind verdict. ZERO episodes here.

Primary (and ONLY) endpoint: OFF510 (frozen v3.54 TIER-1 VABE-BR arm) vs ON
(v3.58 LDP candidate chunks + frozen CAB admission budget B=3), B1+B2,
N=1200, paired McNemar exact two-sided. C1-C5 and the Tier rule are
VERBATIM from v3.53 / frozen in 764. No pooling, no seed top-up, no re-run.
"""
import os
import sys
import json
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v359_analyze import (D, ALPHA, sha, arm, paired, dump,  # noqa: E402
                          shard_files)

PREREG_PATH = os.path.join(D, "v359_preregistration.json")
OUT = os.path.join(D, "v359_blind_verdict.json")
pre = json.load(open(PREREG_PATH, encoding="utf-8"))
assert pre["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE"
RULE = pre["rule"]
PE = RULE["primary_endpoint"]
V353 = json.load(open(os.path.join(D, "v353_preregistration.json"),
                      encoding="utf-8"))["rule"]["primary_endpoint"]
assert PE["N"] == 1200 and PE["pools"] == ["B1", "B2"]
assert PE["criteria"] == V353["criteria"]
assert PE["tier_rule"] == V353["tier_rule"]
assert RULE["mechanism"]["budget_B_FROZEN"] == 3

# ---- nothing executed may have changed after the freeze ------------------
FROZEN_PATHS = {
    "110_pusht_lbx.py": "scripts/110_pusht_lbx.py",
    "510_pusht_vabe.py": "scripts/510_pusht_vabe.py",
    "520_pusht_ldp.py": "scripts/520_pusht_ldp.py",
    "521_pusht_cab.py": "scripts/521_pusht_cab.py",
    "86_pusht_bcp.py": "scripts/86_pusht_bcp.py",
    "v353_vabe.py": "scripts/v353_vabe.py",
    "v358_ldp.py": "scripts/v358_ldp.py",
    "pusht_demos.hdf5": "06_pusht/pusht_demos.hdf5",
    "v358_ldp_ckpt.pt": "06_pusht/v358_ldp_ckpt.pt",
    "v358_scope_preregistration.json": "06_pusht/v358_scope_preregistration.json",
    "v358_train_certificate.json": "06_pusht/v358_train_certificate.json",
    "v358_runner_derivation.json": "06_pusht/v358_runner_derivation.json",
    "v358_preregistration.json": "06_pusht/v358_preregistration.json",
    "v358_blind_verdict.json": "06_pusht/v358_blind_verdict.json",
    "v358_failure_attribution.json": "06_pusht/v358_failure_attribution.json",
    "v353_preregistration.json": "06_pusht/v353_preregistration.json",
    "v359_scope_preregistration.json": "06_pusht/v359_scope_preregistration.json",
    "v359_seed_novelty.json": "06_pusht/v359_seed_novelty.json",
    "v359_runner_derivation.json": "06_pusht/v359_runner_derivation.json",
    "v359_smoke.json": "06_pusht/v359_smoke.json",
}
for key, h in RULE["frozen_sha256"].items():
    assert key in FROZEN_PATHS, "unmapped frozen artifact " + key
    assert sha(os.path.join(ROOT, FROZEN_PATHS[key])) == h, \
        "artifact changed after prereg: " + key

assert os.path.isfile(os.path.join(D, "v359_dev_screen.json")), \
    "post-hoc descriptive screen must exist (all shards finished)"
fs = shard_files()
assert len(fs) == 256, "expected 256 shards, found %d" % len(fs)

# ---- per-shard integrity + arm config ------------------------------------
for f in fs:
    d = json.load(open(f, encoding="utf-8"))
    base = os.path.basename(f)
    pool, tag = base.split("_")[1], base.split("_")[2]
    assert d["n"] == 10 and len(d["rows"]) == 10, base
    assert d["label"] == "V359_%s_%s" % (pool, tag), base
    c = d["config"]
    assert c["vabe"] is True and c["vabe_arm"] == "BR", base
    assert c["teacher"] is False, base
    if tag == "ON":
        assert c["ldp"] is True and c["cab"] is True, base
        assert c["cab_budget"] == 3, base
    else:
        assert c.get("ldp") in (None, False), base
        assert c.get("cab") in (None, False), base
    if pool in ("B1", "B2"):
        assert c["diagnose"] is False, "blind shard read privileged state: " + base

# ---- primary paired endpoint --------------------------------------------
off = arm("OFF510", "B1") + arm("OFF510", "B2")
on = arm("ON", "B1") + arm("ON", "B2")
assert len(off) == len(on) == 1200
seeds = sorted(int(r["seed"]) for r in off)
assert len(set(seeds)) == 1200
assert seeds == list(range(3300200, 3300800)) + list(range(3301000, 3301600))
assert sorted(int(r["seed"]) for r in on) == seeds
for lo, hi in ((3150000, 3151339), (3160000, 3161379),
               (3171200, 3171399), (3200000, 3200549),
               (3300000, 3300039), (3300100, 3300139)):
    assert all(not (lo <= s <= hi) for s in seeds), \
        "historical / DEV / H seed leaked into blind pools: %d-%d" % (lo, hi)

primary = paired(off, on, "B1+B2 primary: FROZEN VABE-BR vs VABE-BR+LDP+CAB(B=3)")
pools = {}
for p in ("B1", "B2"):
    q = paired(arm("OFF510", p), arm("ON", p), p)
    q.pop("per_pool", None)
    pools[p] = q
primary["per_pool"] = pools

C = {
    "C1": primary["delta"] > 0,
    "C2": primary["mcnemar_exact_two_sided_p"] < ALPHA,
    "C3": (all(v["delta"] >= 0 for v in pools.values())
           and any(v["delta"] > 0 for v in pools.values())),
    "C4": all(v["delta"] >= -1.0 / max(1, v["N"]) for v in pools.values()),
    "C5": primary["policy_changed_pairs"] >= 1,
}
npass = sum(bool(v) for v in C.values())
tier = ("TIER-1" if npass == 5 else
        "TIER-2" if (npass == 4 and C["C2"]) else
        "TIER-3 NEGATIVE (%d/5)" % npass)

# ---- mechanism activation (NOT an effect improvement) --------------------
act = 0
picks = 0
max_picks = 0
cap_ok = True
blocked = 0
admitted = 0
for r in on:
    fp = r.get("family_picks", {}) or {}
    k = int(fp.get("LDP", 0))
    if k > 0:
        act += 1
        picks += k
    max_picks = max(max_picks, k)
    if k > 3:
        cap_ok = False
    blocked += int(r.get("cab_blocked", 0) or 0)
    admitted += int(r.get("cab_admitted", 0) or 0)
assert cap_ok, "frozen B=3 admission cap was violated in the blind block"

out = dict(
    certificate="V359 UNIQUE PRE-REGISTERED BLIND VERDICT",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    design=RULE["design"],
    load_bearing_surface=RULE["load_bearing_surface"],
    codename=RULE["codename"],
    authorisation=RULE["authorisation"],
    hypothesis_source=RULE["hypothesis_source"],
    episodes_in_blind_block=2400,
    episodes_in_blind_block_note=(
        "2400 = PRIMARY two arms (OFF510 + ON) on 1200 paired seeds. "
        "Adding the 80 H + 80 DEV descriptive episodes gives 2560 total "
        "episodes, matching the frozen shard_layout in 764."),
    total_episodes_run=2560,
    episodes_run_by_this_script=0,
    preregistration_sha256=sha(PREREG_PATH),
    prereg_rule_sha256=pre["rule_sha256"],
    scope_rule_sha256=RULE["scope_rule_sha256"],
    primary_comparator=RULE["primary_comparator"],
    primary_arm=RULE["primary_arm"],
    arm_to_runner=RULE["arm_to_runner"],
    frozen_sha256=RULE["frozen_sha256"],
    power=RULE["power"],
    primary=primary,
    criteria=dict(detail=PE["criteria"], results=C, n_pass=npass, tier=tier,
                  tier_rule=PE["tier_rule"]),
    mechanism_activation=dict(
        budget_B=3,
        on_episodes_with_LDP_picks=act,
        total_LDP_picks=picks,
        max_LDP_picks_per_episode=max_picks,
        cap_never_exceeded=cap_ok,
        total_cab_blocked_replans=blocked,
        total_cab_admitted_replans=admitted,
        disclosure="Mechanism activation, cap enforcement and blocked "
                   "replans are NOT effect improvements, NOT significance, "
                   "NOT Tier-1/2 and NOT a deployable lift."),
    comparator_scope=(
        "FROZEN DESIGN LIMITATION, disclosed verbatim: OFF is the frozen "
        "v3.54 TIER-1 VABE-BR arm WITHOUT any learned chunks. ON is "
        "v3.58 LDP candidate chunks PLUS the CAB admission budget. This "
        "single paired test therefore measures the NET incremental effect "
        "of (LDP + CAB) over the frozen VABE-BR baseline. It does NOT "
        "isolate the pure effect of CAB relative to uncapped LDP; that "
        "would require a separately pre-registered independent study and "
        "is NOT claimed here. No additional arm was run, no seed was "
        "reused and no post-hoc subgroup was promoted to a primary result."),
    study_separation=dict(
        v353=dict(N=80, tier="TIER-3 NEGATIVE (4/5)",
                  p=0.052238985896110535),
        v354=dict(N=160, tier="TIER-1", p=0.022241389472860112),
        v355=dict(N=200, tier="TIER-3 NEGATIVE (4/5)"),
        v358=dict(N=300, tier="TIER-3 NEGATIVE (1/5)"),
        v359=dict(N=1200, tier=tier),
        pooling="NONE. Independent studies. No combined p value, no combined "
                "delta, no seed top-up, no episode rerun, no retroactive "
                "Tier change. v3.59 uses a completely independent seed pool "
                "and does not modify any published v3.22-v3.58 verdict."),
    honest_boundary=(
        "Delta > 0 is a NUMERIC DIRECTION ONLY - NOT significance, NOT "
        "Tier-1/2, NOT an effect improvement. p < 0.05 WITH delta < 0 is a "
        "statistically significant WORSENING. Teacher gain, training loss, "
        "checkpoint quality, mechanism activation, cap enforcement, H/DEV "
        "descriptive deltas, audit green, archive md5, 300 DPI figures and "
        "deck pages are ALL NOT deployable effect improvements. A TIER-1 "
        "here would be the NET incremental effect of LDP+CAB over the "
        "frozen v3.54 TIER-1 arm on an independent seed pool."),
    negative_result_policy=(
        "Published verbatim. No seed top-up, no rescue, no post-hoc "
        "criterion / Tier / N / B / architecture change, no re-run of the "
        "unique blind test, no back-derivation of parameters from the "
        "published blind result."),
    historical_results_untouched=dict(
        frozen_main_line="17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%",
        note="Every v3.22-v3.58 verdict is unchanged, not re-scored, not "
             "re-run and not merged."),
)
dump(out, OUT)
print("=== V359 UNIQUE BLIND VERDICT ===")
print("primary N=%d OFF=%d ON=%d delta=%.4f p=%.8g CI=%s"
      % (primary["N"], primary["off_success"], primary["on_success"],
         primary["delta"], primary["mcnemar_exact_two_sided_p"],
         [round(x, 6) for x in primary["delta_ci_95"]]))
print("gained %d lost %d changed_pairs %d"
      % (primary["gained"], primary["lost"],
         primary["policy_changed_pairs"]))
print("criteria", C, "->", tier)
print("per_pool", {k: (v["N"], v["delta"], v["off_success"],
                       v["on_success"]) for k, v in pools.items()})
print("mechanism activation %d/1200 episodes, %d LDP picks, max/ep %d, "
      "cap_ok %s, blocked %d" % (act, picks, max_picks, cap_ok, blocked))
