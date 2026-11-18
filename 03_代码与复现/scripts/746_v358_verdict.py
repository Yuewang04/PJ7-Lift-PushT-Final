#!/usr/bin/env python
"""746 - v3.58 UNIQUE pre-registered paired blind verdict. ZERO episodes here.

Primary (and ONLY) endpoint: OFF510 (frozen v3.54 TIER-1 VABE-BR arm) vs ON
(same planner + trained conditional-DDPM candidate chunks), B1+B2, N=300,
paired McNemar exact two-sided. C1-C5 and the Tier rule are VERBATIM from
v3.53 / frozen in 744. No pooling, no seed top-up, no re-run.
"""
import os
import sys
import json
import glob
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v358_analyze import (D, ALPHA, sha, arm, paired, dump,  # noqa: E402
                          shard_files)

PREREG_PATH = os.path.join(D, "v358_preregistration.json")
OUT = os.path.join(D, "v358_blind_verdict.json")
pre = json.load(open(PREREG_PATH, encoding="utf-8"))
assert pre["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE"
RULE = pre["rule"]
PE = RULE["primary_endpoint"]
assert PE["N"] == 300 and PE["pools"] == ["B1", "B2"]
assert PE["criteria"] == json.load(open(
    os.path.join(D, "v353_preregistration.json"), encoding="utf-8")
)["rule"]["primary_endpoint"]["criteria"]
assert PE["tier_rule"] == json.load(open(
    os.path.join(D, "v353_preregistration.json"), encoding="utf-8")
)["rule"]["primary_endpoint"]["tier_rule"]

# ---- nothing executed may have changed after the freeze ------------------
for key, rel in (
        ("frozen_110", "scripts/110_pusht_lbx.py"),
        ("frozen_510", "scripts/510_pusht_vabe.py"),
        ("ldp_520", "scripts/520_pusht_ldp.py"),
        ("ldp_model_definition", "scripts/v358_ldp.py"),
        ("ldp_checkpoint", "06_pusht/v358_ldp_ckpt.pt"),
        ("official_demo_hdf5", "06_pusht/pusht_demos.hdf5"),
        ("deployable_vabe_module", "scripts/v353_vabe.py"),
        ("v358_scope", "06_pusht/v358_scope_preregistration.json"),
        ("v358_train_certificate", "06_pusht/v358_train_certificate.json"),
        ("v358_runner_derivation", "06_pusht/v358_runner_derivation.json"),
        ("v358_seed_novelty", "06_pusht/v358_seed_novelty.json")):
    assert sha(os.path.join(ROOT, rel)) == RULE["frozen_sha256"][key], \
        "artifact changed after prereg: " + key

assert os.path.isfile(os.path.join(D, "v358_dev_screen.json")), \
    "post-hoc descriptive screen must exist (all shards finished)"
fs = shard_files()
assert len(fs) == 76, "expected 76 shards, found %d" % len(fs)

# ---- per-shard integrity + arm config ------------------------------------
for f in fs:
    d = json.load(open(f, encoding="utf-8"))
    base = os.path.basename(f)
    pool, tag = base.split("_")[1], base.split("_")[2]
    assert d["n"] == 10 and len(d["rows"]) == 10, base
    assert d["label"] == "V358_%s_%s" % (pool, tag), base
    c = d["config"]
    assert c["vabe"] is True and c["vabe_arm"] == "BR", base
    assert c["teacher"] is False, base
    if tag == "ON":
        assert c["ldp"] is True, base
    else:
        assert c.get("ldp") in (None, False), base
    if pool in ("B1", "B2"):
        assert c["diagnose"] is False, "blind shard read privileged state: " + base

# ---- primary paired endpoint --------------------------------------------
off = arm("OFF510", "B1") + arm("OFF510", "B2")
on = arm("ON", "B1") + arm("ON", "B2")
assert len(off) == len(on) == 300
seeds = sorted(int(r["seed"]) for r in off)
assert len(set(seeds)) == 300
assert seeds == list(range(3200200, 3200350)) + list(range(3200400, 3200550))
assert sorted(int(r["seed"]) for r in on) == seeds
for lo, hi in ((3150000, 3151339), (3160000, 3161379),
               (3171200, 3171399), (3200000, 3200139)):
    assert all(not (lo <= s <= hi) for s in seeds), "historical/DEV seed leaked"

primary = paired(off, on, "B1+B2 primary: FROZEN VABE-BR vs VABE-BR+LDP")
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
for r in on:
    fp = r.get("family_picks", {}) or {}
    if fp.get("LDP", 0) > 0:
        act += 1
        picks += int(fp["LDP"])

out = dict(
    certificate="V358 UNIQUE PRE-REGISTERED BLIND VERDICT",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    design=RULE["design"],
    load_bearing_surface=RULE["load_bearing_surface"],
    codename=RULE["codename"],
    authorisation=RULE["authorisation"],
    episodes_in_blind_block=600,
    episodes_in_blind_block_note=(
        "600 = PRIMARY two arms (OFF510 + ON) on 300 paired seeds. "
        "Adding the 80 H + 80 DEV descriptive episodes gives 760 total "
        "episodes, matching the frozen shard_layout in 744."),
    total_episodes_run=760,
    episodes_run_by_this_script=0,
    preregistration_sha256=sha(PREREG_PATH),
    prereg_rule_sha256=pre["rule_sha256"],
    scope_rule_sha256=RULE["frozen_sha256"]["v358_scope"] and json.load(open(
        os.path.join(D, "v358_scope_preregistration.json"), encoding="utf-8")
    )["rule_sha256"],
    primary_comparator=RULE["primary_comparator"],
    primary_arm=RULE["primary_arm"],
    frozen_sha256=RULE["frozen_sha256"],
    training=RULE["training"],
    primary=primary,
    criteria=dict(detail=PE["criteria"], results=C, n_pass=npass, tier=tier,
                  tier_rule=PE["tier_rule"]),
    mechanism_activation=dict(
        on_episodes_with_LDP_picks=act, total_LDP_picks=picks,
        disclosure="Mechanism activation is NOT an effect improvement, NOT "
                   "significance, NOT Tier-1/2 and NOT a deployable lift."),
    study_separation=dict(
        v353=dict(N=80, tier="TIER-3 NEGATIVE (4/5)",
                  p=0.052238985896110535),
        v354=dict(N=160, tier="TIER-1", p=0.022241389472860112),
        v355=dict(N=200, tier="TIER-3 NEGATIVE (4/5)"),
        v358=dict(N=300, tier=tier),
        pooling="NONE. Independent studies. No combined p value, no combined "
                "delta, no seed top-up, no episode rerun, no retroactive "
                "Tier change. v3.58 confirms the INCREMENTAL effect of "
                "changing POLICY_CLASS over the already confirmed VABE-BR "
                "arm, not VABE itself and not a new absolute-level claim."),
    honest_boundary=(
        "Delta > 0 is a NUMERIC DIRECTION ONLY - NOT significance, NOT "
        "Tier-1/2, NOT an effect improvement. p < 0.05 WITH delta < 0 is a "
        "statistically significant WORSENING. Teacher gain, training loss, "
        "checkpoint quality, mechanism activation, H/DEV descriptive "
        "deltas, audit green, archive md5, 300 DPI figures and deck pages "
        "are ALL NOT deployable effect improvements. A TIER-1 here would be "
        "an incremental effect of the trained diffusion chunk policy over "
        "the frozen v3.54 TIER-1 arm."),
    negative_result_policy=(
        "Published verbatim. No seed top-up, no rescue, no post-hoc "
        "criterion / Tier / N / architecture change, no re-run of the "
        "unique blind test, no back-derivation of parameters from the "
        "published blind result."),
    historical_results_untouched=dict(
        frozen_main_line="17/20 vs 7/20, p=0.012939, Tier 1, 45/60=75%",
        note="Every v3.22-v3.57 verdict is unchanged, not re-scored, not "
             "re-run and not merged."),
)
dump(out, OUT)
print("=== V358 UNIQUE BLIND VERDICT ===")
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
print("mechanism activation %d/300 episodes, %d LDP picks" % (act, picks))
