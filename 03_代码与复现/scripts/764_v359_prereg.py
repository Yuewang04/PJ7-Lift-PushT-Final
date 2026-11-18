#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""764 - v3.59 UNIQUE pre-registered paired blind test (ZERO episodes).

MUST run BEFORE any H / DEV / B1 / B2 shard exists. Locks byte-for-byte
every executed artifact, the admission budget B=3, the arm-to-runner map,
the shard layout, N=1200, C1-C5 (verbatim v3.53), the Tier rule, seed
novelty, the prospective power analysis and every honesty boundary.
"""
import os
import json
import glob
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v359_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


for pat in ("v359_H_*_s*.json", "v359_DEV_*_s*.json",
            "v359_B1_*_s*.json", "v359_B2_*_s*.json",
            "v359_blind_verdict.json", "v359_dev_screen.json",
            "v359_audit.json", "v359_final_gate.json",
            "v359_figure_certificate.json"):
    hits = sorted(glob.glob(os.path.join(PDIR, pat)))
    assert not hits, "prereg must precede %s: %r" % (pat, hits)

SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
RULE0 = SC["rule"]
NV = J(os.path.join(PDIR, "v359_seed_novelty.json"))
DV = J(os.path.join(PDIR, "v359_runner_derivation.json"))
SM = J(os.path.join(PDIR, "v359_smoke.json"))
V353 = J(os.path.join(PDIR, "v353_preregistration.json"))
V358P = J(os.path.join(PDIR, "v358_preregistration.json"))

assert RULE0["status"] == \
    "FROZEN BEFORE ANY v3.59 STATISTIC, EPISODE OR ARTIFACT"
assert RULE0["mechanism"]["budget_B_FROZEN"] == 3
assert RULE0["primary_endpoint"]["N_FROZEN"] == 1200
assert RULE0["primary_endpoint"]["criteria"] == \
    V353["rule"]["primary_endpoint"]["criteria"]
assert RULE0["primary_endpoint"]["tier_rule"] == \
    V353["rule"]["primary_endpoint"]["tier_rule"]
assert RULE0["primary_endpoint"]["criteria"] == \
    V358P["rule"]["primary_endpoint"]["criteria"]
assert NV["disjoint_by_set"] and NV["pool_collision_count"] == 0
assert NV["orthogonality"]["hit_count"] == 0
assert DV["n_replacements"] == 7 and DV["budget_B"] == 3
assert DV["cab_off_is_literal_no_op"] is True
assert SM["off520_vs_off521_cov_curve_identical"] is True
assert SM["cap_verified"] is True and SM["mechanism_activated"] is True
assert SM["episodes_run"] == 8
assert SM["seeds"] == [3300000, 3300001]

FROZEN = dict(RULE0["frozen_v358_artifacts"])
FROZEN.update({
    "521_pusht_cab.py": sha(os.path.join(SDIR, "521_pusht_cab.py")),
    "v359_scope_preregistration.json": sha(os.path.join(
        PDIR, "v359_scope_preregistration.json")),
    "v359_seed_novelty.json": sha(os.path.join(
        PDIR, "v359_seed_novelty.json")),
    "v359_runner_derivation.json": sha(os.path.join(
        PDIR, "v359_runner_derivation.json")),
    "v359_smoke.json": sha(os.path.join(PDIR, "v359_smoke.json")),
    "v353_preregistration.json": sha(os.path.join(
        PDIR, "v353_preregistration.json")),
    "v358_blind_verdict.json": sha(os.path.join(
        PDIR, "v358_blind_verdict.json")),
    "v358_failure_attribution.json": sha(os.path.join(
        PDIR, "v358_failure_attribution.json")),
})
assert FROZEN["521_pusht_cab.py"] == DV["derived_sha256"]
assert FROZEN["520_pusht_ldp.py"] == DV["source_sha256"]
assert FROZEN["v358_ldp_ckpt.pt"] == DV["checkpoint_sha256"]
for k, rel in (("510_pusht_vabe.py", "scripts/510_pusht_vabe.py"),
               ("520_pusht_ldp.py", "scripts/520_pusht_ldp.py"),
               ("521_pusht_cab.py", "scripts/521_pusht_cab.py"),
               ("v358_ldp.py", "scripts/v358_ldp.py"),
               ("v358_ldp_ckpt.pt", "06_pusht/v358_ldp_ckpt.pt"),
               ("v353_vabe.py", "scripts/v353_vabe.py"),
               ("86_pusht_bcp.py", "scripts/86_pusht_bcp.py"),
               ("110_pusht_lbx.py", "scripts/110_pusht_lbx.py")):
    assert FROZEN[k] == sha(os.path.join(ROOT, rel)), k

ARM_MAP = {
    "OFF510": "scripts/510_pusht_vabe.py --vabe --vabe-arm BR. FROZEN "
              "v3.54 TIER-1 arm, PRIMARY comparator, no learned chunks.",
    "ON": "scripts/521_pusht_cab.py --vabe --vabe-arm BR --ldp --cab. "
          "FROZEN v3.58 LDP candidates with a capped admission budget "
          "B=3; everything else byte-identical to 520.",
}

RULE = {
    "version": "v3.59",
    "codename": "CAB / Capped Admission Budget",
    "type": RULE0["type"],
    "design": "ONE unique pre-registered paired blind test, incremental "
              "OFF510 (frozen v3.54 TIER-1 VABE-BR) vs ON (v3.58 LDP + "
              "capped admission B=3), B1+B2, N=1200.",
    "load_bearing_surface": RULE0["bearing_surface"],
    "mechanism": dict(RULE0["mechanism"]),
    "hypothesis_source": dict(RULE0["hypothesis_source"]),
    "authorisation": RULE0["authorisation"],
    "primary_comparator": "FROZEN v3.54 TIER-1 arm VABE-BR (OFF510)",
    "primary_arm": "v3.58 LDP + CAB admission budget B=3",
    "arm_to_runner": ARM_MAP,
    "pools": RULE0["seed_rule"]["pools_FROZEN"],
    "primary_endpoint": {
        "N": 1200,
        "pools": ["B1", "B2"],
        "paired": True,
        "statistic": "McNemar exact two-sided on paired per-seed success",
        "delta": "(gained - lost) / N",
        "ci": "95% delta CI, VERBATIM frozen formula from v355_analyze / "
              "v358_analyze (beta-quantile on discordant pairs)",
        "criteria": dict(RULE0["primary_endpoint"]["criteria"]),
        "tier_rule": RULE0["primary_endpoint"]["tier_rule"],
        "single_run": "ONE test. No pooling, no seed top-up, no re-run, "
                      "no post-hoc N / criterion / Tier / budget change.",
        "criteria_verbatim_from": "v353_preregistration.json rule.primary_endpoint",
    },
    "power": dict(RULE0["power"]),
    "dev": RULE0["primary_endpoint"]["dev"],
    "H": "DESCRIPTIVE ONLY development pool.",
    "CAL": "PERMANENTLY EXCLUDED",
    "teacher": "NO teacher arm in the primary endpoint.",
    "seed_novelty": dict(
        method="full historical seed SET disjointness + admission-policy "
               "AST/literal orthogonality (761)",
        v359_seed_count=NV["v359_seed_count"],
        historical_seed_count=NV["historical_seed_count"],
        pool_collision_count=NV["pool_collision_count"],
        orthogonality_hit_count=NV["orthogonality"]["hit_count"],
        scripts_scanned=NV["orthogonality"]["scripts_scanned"],
        prior_max_N=300, v359_primary_N=1200),
    "shard_layout": dict(RULE0["shard_layout"]),
    "smoke": dict(
        off_bit_equivalence=SM["off520_vs_off521_cov_curve_identical"],
        cap_verified=SM["cap_verified"],
        budget_B=SM["budget_B"],
        on520_ldp_picks=SM["on520_ldp_picks"],
        on521_ldp_picks=SM["on521_ldp_picks"],
        on521_cab_blocked=SM["on521_cab_blocked"],
        episodes_run=SM["episodes_run"],
        seeds=SM["seeds"]),
    "honesty_boundaries": list(RULE0["red_lines"]),
    "failure_rule": RULE0["failure_rule"],
    "history_untouched": dict(RULE0["history_untouched"]),
    "pre_preregistration_disclosure": (
        "Before this preregistration ONLY zero-policy-episode or "
        "development-smoke artifacts exist: 760 scope freeze, 761 seed "
        "novelty + orthogonality, 762 textual runner derivation, 521 "
        "derived runner, 763 OFF bit-equivalence + mechanism-activation "
        "smoke. The smoke used ONLY H-pool seeds 3300000 and 3300001 "
        "(8 development episodes across 4 arms) to prove OFF520 == OFF521 "
        "bit-for-bit and that the B=3 cap is enforced (ON520 picks [2,5] "
        "-> ON521 picks [2,3], 12 replans blocked). NO B1/B2 seed was "
        "touched, NO blind episode was run, NO episode outcome was used "
        "to select B, N, the checkpoint, architecture, criteria or Tier. "
        "The frozen VABE-BR estimator and the v3.58 DDPM checkpoint were "
        "NOT retrained, NOT re-thresholded and NOT inspected against any "
        "policy outcome. The B=3 hypothesis comes from the v3.58 "
        "ZERO-EPISODE post-hoc attribution and is tested here on a "
        "completely independent seed pool."),
    "frozen_sha256": FROZEN,
    "scope_rule_sha256": SC["rule_sha256"],
    "episodes_run_by_this_script": 0,
}

body = dict(
    certificate="V359 UNIQUE PRE-REGISTERED BLIND TEST",
    status="FROZEN BEFORE THE FIRST BLIND EPISODE",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    rule=RULE,
)
body["rule_sha256"] = hashlib.sha256(
    json.dumps(RULE, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(body, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 PREREG FROZEN", OUT)
print("rule_sha256", body["rule_sha256"])
print("B=3 | N=1200 | 256 shards / 2560 episodes | episodes 0")
for k in ("521_pusht_cab.py", "520_pusht_ldp.py", "v358_ldp_ckpt.pt",
          "v359_scope_preregistration.json"):
    print("  ", k, FROZEN[k][:16])
