"""v3.45 rev1 incident disclosure. ZERO episodes. Read-only on results.

Run BEFORE re-deriving the runner (342).  Preserves the rev0 derivation
bytes and discloses a PROBE-only activation-statistic scope defect that was
found and fixed before ANY effect-evaluation episode existed.
"""
import os, json, glob, hashlib, shutil

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
DER = os.path.join(PDIR, "v345_runner_derivation.json")
SUP = os.path.join(PDIR, "v345_runner_derivation_rev0_superseded.json")
OUT = os.path.join(PDIR, "v345_probe_stat_incident.json")
PRE = os.path.join(PDIR, "v345_orb_preregistration.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ---- 1. no effect episode has run --------------------------------------
effect = []
for pat in ("v345_cal_*.json", "v345_D?_*.json", "v345_B?_*.json",
            "v345_*verdict*.json", "v345_stage2_gate.json"):
    effect += glob.glob(os.path.join(PDIR, pat))
assert not effect, ("effect episodes already exist", effect[:5])

# ---- 2. preserve rev0 derivation bytes ---------------------------------
assert os.path.isfile(DER), "rev0 derivation certificate missing"
if not os.path.isfile(SUP):
    shutil.copyfile(DER, SUP)
rev0 = json.load(open(DER, encoding="utf-8"))
assert rev0["episodes_run"] == 0
assert rev0.get("revision", 0) == 0
assert sha(SUP) == sha(DER)

# ---- 3. describe the defect honestly, from the actual PROBE outputs ----
probes = []
for f in ("v345_smoke_on.json", "v345_smoke2_on.json"):
    p = os.path.join(PDIR, f)
    if not os.path.isfile(p):
        continue
    d = json.load(open(p, encoding="utf-8"))
    rows = d.get("rows", [])
    plans = [r["orb"]["plans"] for r in rows]
    probes.append(dict(file=f, seeds=[r["seed"] for r in rows],
                       per_row_plans=plans,
                       monotonic_non_decreasing=all(
                           b >= a for a, b in zip(plans, plans[1:]))))
assert probes, "no PROBE output to disclose"
assert all(all(91000 <= s <= 91009 for s in p["seeds"])
           for p in probes), "PROBE seeds 91000..91009 only"

# ---- 4. pre-registration is untouched ----------------------------------
pre = json.load(open(PRE, encoding="utf-8"))
canon = {k: v for k, v in pre.items() if k != "content_self_sha256"}
recomputed = hashlib.sha256(
    json.dumps(canon, ensure_ascii=False, sort_keys=True,
               separators=(",", ":")).encode("utf-8")).hexdigest()
assert recomputed == pre["content_self_sha256"], "pre-registration altered"

doc = dict(
    kind="PROBE_ONLY_ACTIVATION_STATISTIC_SCOPE_DEFECT_NOT_AN_OUTCOME",
    version="v3.45", revision="rev0 -> rev1",
    episodes_run_by_this_script=0,
    effect_estimation_episodes_run_before_fix=0,
    effect_result_files_present=effect,
    discovered_on="PROBE technical seeds 91000..91009 ONLY "
                  "(not effect seeds, declared in the frozen 341 spec)",
    defect=("ORB_STAT was a module-level counter that was never reset "
            "between episodes, so each result row reported a RUNNING "
            "CUMULATIVE total rather than that episode's own counters. "
            "Evidence: per-row plans are monotonically non-decreasing "
            "across PROBE episodes. Had this reached the blind verdict, "
            "summing rows would have double-counted activation."),
    impact=("Activation counters only. Control actions, successes, "
            "coverage curves, seeds, criteria, Tier, statistics and the "
            "mechanism itself are unaffected. PROBE outputs are technical "
            "feasibility evidence and are NEVER used in any effect estimate."),
    fix=("Reset every ORB_STAT counter at the start of run(), so each row "
         "reports its own episode; the verdict script sums rows once. "
         "Implemented by re-running 342 to derive the rev1 runner."),
    probe_evidence=probes,
    rev0_derivation=dict(file=os.path.basename(SUP), sha256=sha(SUP),
                         derived_sha256=rev0["derived_sha256"],
                         n_substitutions=rev0["n_substitutions"]),
    pre_registration_file_sha256=sha(PRE),
    pre_registration_content_self_sha256=pre["content_self_sha256"],
    unchanged=dict(criteria=True, tier_rule=True, statistics=True,
                   effect_seed_pools=True, pipeline=True,
                   honesty_commitments=True, preregistration_bytes=True,
                   control_actions=True, frozen_110_bytes=True,
                   blind_tests_allowed=1),
    disclosure_timing="BEFORE any CAL/DEV/blind episode; not outcome peeking",
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=2)
print("rev0 preserved ->", os.path.basename(SUP), sha(SUP)[:16])
print("PROBE evidence:", [(p["file"], p["per_row_plans"]) for p in probes])
print("effect episodes before fix:", len(effect))
print("prereg self-sha:", pre["content_self_sha256"][:16], "UNCHANGED")
print("wrote", OUT, "| episodes run by this script: 0")
