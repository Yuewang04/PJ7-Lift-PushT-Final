#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""345 - v3.45 Stage-2 INTEGRITY-ONLY gate. ZERO episodes.

Outcome direction is NEVER a gate. A bad DEV cannot stop the one blind test.
"""
import json, os, glob, hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v345_stage2_gate.json")


def L(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


checks = []


def ck(name, cond, detail=None):
    checks.append(dict(name=name, passed=bool(cond), detail=detail))
    return bool(cond)


# ---- frozen pre-registration -------------------------------------------
pre = L("v345_orb_preregistration.json")
body = {k: v for k, v in pre.items() if k != "content_self_sha256"}
recomputed = hashlib.sha256(json.dumps(
    body, ensure_ascii=False, sort_keys=True,
    separators=(",", ":")).encode("utf-8")).hexdigest()
ck("pre-registration content_self_sha256 is self-consistent",
   recomputed == pre["content_self_sha256"])
ck("pre-registration declares zero episodes", pre["episodes_run"] == 0)
ck("pre-registration registered before any effect episode",
   pre["registered_before_any_effect_episode"] is True)
ck("pre-registration revision is 0 (never revised)",
   pre.get("revision", 0) == 0)
ck("seed novelty scan is clean",
   pre["seeds"]["overlap"] == [] and pre["seeds"]["n_effect_seeds"] == 200)
ck("criteria / Tier / statistics / N are frozen",
   set(pre["criteria"]) == {"C1", "C2", "C3", "C4", "C5"}
   and pre["tier_rule"].startswith("5/5 -> TIER-1")
   and pre["statistics"]["alpha"] == 0.05
   and pre["statistics"]["N_blind"] == 80)
ck("no stopping rule is pre-registered",
   any("descriptive ONLY" in s for s in pre["pipeline"])
   and any("MUST run" in s for s in pre["honesty_commitments"]))
ck("Stage-2 is integrity-only by pre-registration",
   any("INTEGRITY-ONLY" in s for s in pre["pipeline"]))
ck("honesty commitments forbid seed appending / Tier edits / spinning",
   any("no additional seeds" in s for s in pre["honesty_commitments"])
   and any("no post-hoc change" in s for s in pre["honesty_commitments"])
   and any("green audit" in s for s in pre["honesty_commitments"]))
ck("only one blind test is allowed", pre["blind_tests_allowed"] == 1)

# ---- novelty ------------------------------------------------------------
nov = L("v345_orb_novelty_certificate.json")
ck("novelty certificate is orthogonal and fully adjudicated",
   nov["orthogonal"] is True
   and nov["source_scan"]["unresolved"] == 0
   and all(x["verdict"] == "NOT_ORB" for x in nov["prior_art"]))
ck("novelty certificate ran zero episodes", nov["episodes_run"] == 0)
ck("frozen 110 sha in novelty certificate matches disk",
   nov["frozen_110_sha256"] == sha(os.path.join(SDIR, "110_pusht_lbx.py")))

# ---- runner derivation (rev1) ------------------------------------------
der = L("v345_runner_derivation.json")
ck("derived runner sha matches derivation certificate",
   der["derived_sha256"] == sha(os.path.join(SDIR, "350_pusht_orb.py")))
ck("frozen 110 sha matches derivation certificate",
   der["frozen_sha256"] == sha(os.path.join(SDIR, "110_pusht_lbx.py")))
ck("derivation used exactly 7 asserted substitutions, zero episodes",
   der["n_substitutions"] == 7 and der["episodes_run"] == 0)
ck("derivation is rev1 after the PROBE statistic-scope fix",
   der["revision"] == 1 and der["probe_stat_incident_sha256"] is not None)

# ---- PROBE incident disclosure -----------------------------------------
inc = L("v345_probe_stat_incident.json")
ck("PROBE statistic-scope defect disclosed BEFORE any effect episode",
   inc["effect_estimation_episodes_run_before_fix"] == 0
   and inc["kind"].startswith("PROBE_ONLY")
   and inc["episodes_run_by_this_script"] == 0)
ck("incident references the same pre-registration bytes",
   inc["pre_registration_content_self_sha256"]
   == pre["content_self_sha256"])
ck("incident changed NO criterion / Tier / statistic / seed pool",
   all(inc["unchanged"][k] is True for k in
       ("criteria", "tier_rule", "statistics", "effect_seed_pools",
        "pipeline", "honesty_commitments", "preregistration_bytes",
        "control_actions", "frozen_110_bytes")))
ck("rev0 derivation bytes are preserved",
   os.path.isfile(os.path.join(PDIR,
                               "v345_runner_derivation_rev0_superseded.json"))
   and inc["rev0_derivation"]["sha256"]
   == sha(os.path.join(PDIR,
                       "v345_runner_derivation_rev0_superseded.json")))
ck("runner rev1 incident sha matches the disclosure file",
   der["probe_stat_incident_sha256"]
   == sha(os.path.join(PDIR, "v345_probe_stat_incident.json")))

# ---- ONLY the offline library changes / no tuning knob ------------------
rtxt = open(os.path.join(SDIR, "350_pusht_orb.py"),
            encoding="utf-8").read()
ck("runner adds only --orb (no tuning knob)",
   'ap.add_argument("--orb", action="store_true")' in rtxt
   and "--orb-B" not in rtxt and "--orb-k" not in rtxt
   and "orb57" not in rtxt)
ck("OFF path still calls the frozen build()",
   "B_demo, DEMO_C = build()" in rtxt)
ck("ORB bank is episode-local and starts empty every episode",
   "ORB_BANK.clear()" in rtxt
   and "for _k in ORB_STAT:" in rtxt)
ck("frozen W.phi scoring is unchanged",
   "float(np.dot(W, phi))" in rtxt)

# ---- OFF bit identity ---------------------------------------------------
bit = L("v345_bit_identity_check.json")
ck("OFF path is bit-identical to frozen 110",
   bit["identical"] is True and bit["differences"] == 0)

# ---- CAL (excluded) + DEV (descriptive) ---------------------------------
caloff, calon = L("v345_cal_OFF.json"), L("v345_cal_ON.json")
ck("CAL has 2 files of 40 seeds each, matching frozen spec",
   len(caloff["rows"]) == len(calon["rows"]) == 40
   and {int(r["seed"]) for r in caloff["rows"]}
   == set(pre["seeds"]["CAL_excluded"]))
ck("CAL ON mechanism actually ran (orb bank writes > 0)",
   sum(int((r.get("orb") or {}).get("bank_writes", 0))
       for r in calon["rows"]) > 0)
ck("CAL is declared permanently excluded",
   pre["seeds"]["CAL_excluded"] == list(range(91100, 91140)))

desc = L("v345_dev_descriptive.json")
ck("DEV descriptive is explicitly NOT a gate",
   desc["is_gate"] is False and desc["can_stop_blind_test"] is False
   and desc["pooled_into_primary_effect"] is False)
dev_json = 0
for p in ("D1", "D2"):
    o, n = L("v345_%s_OFF.json" % p), L("v345_%s_ON.json" % p)
    ro = {int(r["seed"]) for r in o["rows"]}
    rn = {int(r["seed"]) for r in n["rows"]}
    ck("%s has 40 paired fresh seeds matching frozen spec" % p,
       len(ro) == 40 and ro == rn and ro == set(pre["seeds"][p]))
    dev_json += 2
ck("two DEV pools present", dev_json == 4)

prior = sorted(glob.glob(os.path.join(PDIR, "v345_B?_*.json")))
ck("NO prior blind result exists (one-and-only test)", len(prior) == 0)

n_pass = sum(1 for c in checks if c["passed"])
corr_path = os.path.join(PDIR, "v345_gate_check_correction.json")
has_corr = os.path.isfile(corr_path)
doc = dict(
    kind="V345 STAGE-2 INTEGRITY-ONLY GATE",
    episodes_run=0,
    revision=1 if has_corr else 0,
    gate_check_correction_sha256=sha(corr_path) if has_corr else None,
    n_checks=len(checks), n_pass=n_pass,
    pass_=n_pass == len(checks), gate_pass=n_pass == len(checks),
    blind_prior=len(prior), dev_json=dev_json,
    integrity_only=True,
    outcome_direction_used_as_gate=False,
    no_stopping_rule=True,
    cal_dev_results_visible_at_gate_time=True,
    cal_dev_results_used_to_change_any_judgement=False,
    criteria_tier_statistics_seed_pools_untouched=True,
    checks=checks,
    note=("This gate checks INTEGRITY ONLY. It does not inspect, use or "
          "act on the direction or magnitude of the CAL/DEV outcomes. "
          "The one pre-registered blind test MUST run."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
for c in checks:
    if not c["passed"]:
        print("FAILED:", c["name"], c["detail"])
print("V345 STAGE-2 GATE %d / %d pass %s"
      % (n_pass, len(checks), doc["gate_pass"]))
raise SystemExit(0 if doc["gate_pass"] else 1)
