#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""371 - v3.46 TBF independent audit. ZERO episodes.

Re-derives the blind verdict from the raw paired rows with a THIRD,
independent implementation, and verifies the entire evidence chain.
A green audit is NOT an effect improvement.
"""
import datetime
import glob
import hashlib
import io
import json
import math
import os
import re
import zipfile
from scipy.stats import beta, binomtest

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT = os.path.join(PDIR, "v346_audit.json")
COUNTERS = ("plans", "plans_with_dual", "dual_rollouts", "belief_updates",
            "votes_main", "votes_alt", "belief_nonprior_plans")

checks = []


def ck(name, cond):
    checks.append(dict(check=name, passed=bool(cond)))


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rows(d):
    return {int(r["seed"]): r for r in d["rows"]}


def tbf_agg(d):
    return {k: sum(int((r.get("tbf") or {}).get(k, 0)) for r in d["rows"])
            for k in COUNTERS}


spec = J("v346_tbf_preregistration.json")
nov = J("v346_tbf_novelty_certificate.json")
diag = J("v346_bearing_diagnosis.json")
der = J("v346_runner_derivation.json")
probe = J("v346_probe_verdict.json")
bit = J("v346_bit_identity_check.json")
dev = J("v346_dev_descriptive.json")
gate = J("v346_stage2_gate.json")
V = J("v346_verdict.json")

# ---------------------------------------------------------------- 1. prereg
body = dict(spec)
body.pop("content_self_sha256", None)
canon = json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
ck("pre-registration self-sha reproduces",
   hashlib.sha256(canon).hexdigest() == spec["content_self_sha256"])
ck("pre-registration zero episodes", spec["episodes_run"] == 0)
ck("pre-registration before any effect episode",
   spec["registered_before_any_effect_episode"] is True)
ck("pre-registration allows exactly one blind test",
   spec["blind_tests_allowed"] == 1)
ck("seed pools disjoint from 3106 historical claims",
   spec["seeds"]["overlap"] == []
   and spec["seeds"]["historical_declared_seed_numbers"] > 3000)
ck("new effect seeds = 200, probe = 10",
   spec["seeds"]["n_effect_seeds"] == 200
   and spec["seeds"]["n_probe_seeds"] == 10)
ck("CAL declared permanently excluded",
   any("CAL is permanently excluded" in s
       for s in spec["honesty_commitments"]))
ck("DEV declared descriptive only",
   any("DEV is descriptive only" in s
       for s in spec["honesty_commitments"]))
ck("blind MUST run regardless of DEV",
   any("MUST run regardless" in s
       for s in spec["honesty_commitments"]))
ck("negative results published verbatim",
   any("negative results are published verbatim" in s
       for s in spec["honesty_commitments"]))
ck("criteria frozen C1..C5", set(spec["criteria"]) ==
   {"C1", "C2", "C3", "C4", "C5"})
ck("Tier rule frozen", "TIER-3 NEGATIVE" in spec["tier_rule"])
ck("alpha frozen 0.05", spec["statistics"]["alpha"] == 0.05)
ck("bearing variable is the state estimate",
   "STATE ESTIMATE" in spec["changed_variable"])
ck("zero new hyperparameters",
   spec["mechanism"]["new_hyperparameters"] == 0)
ck("no privileged state", spec["mechanism"]["deployability"].find(
   "no privileged state") >= 0)

# ------------------------------------------------- 2. diagnosis / derivation
ck("bearing diagnosis zero episodes", diag["episodes_run"] == 0)
ck("bearing structure verified all-True",
   all(diag["bearing_structure"].values()))
ck("novelty orthogonal", nov["orthogonal"] is True)
ck("novelty zero episodes", nov["episodes_run"] == 0)
ck("no prior dual-candidate rollout",
   diag["scan"]["files_with_dual_candidate_rollout"] == [])
ck("no prior conflicting work", diag["scan"]["files_with_both"] == [])
ck("frozen sha consistent across diagnosis and derivation",
   diag["frozen_runner_sha256"] == der["frozen_sha256"]
   == "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
runner_path = os.path.join(ROOT, der["derived_file"])
ck("derived runner exists and sha matches",
   os.path.isfile(runner_path) and sha(runner_path) == der["derived_sha256"])
ck("derivation used 10 asserted substitutions",
   der["n_substitutions"] == 10)
ck("derivation zero episodes", der["episodes_run"] == 0)

# ------------------------------------------------------------- 3. PROBE / OFF
ck("PROBE zero EFFECT episodes", probe["effect_episodes_run"] == 0)
ck("OFF bit identity on 23 fields x 5 seeds",
   probe["bit_identity"]["result"] is True
   and probe["bit_identity"]["n_fields"] == 23
   and probe["bit_identity"]["differences"] == [])
ck("OFF extra field inert", probe["off_inert_field"] is True)
ck("per-episode counters reset", probe["counters_reset_verified"] is True)
pa = probe["on_activation"]
ck("ON dual rollout on every planning step",
   pa["plans"] > 0 and pa["dual_rate"] == 1.0)
ck("ON belief updated from measured feedback",
   pa["belief_updates"] > 0
   and pa["votes_main"] + pa["votes_alt"] == pa["belief_updates"])
ck("ON belief left the prior",
   pa["belief_nonprior_plans"] > 0
   and pa["belief_departure_rate"] > 0.05)
ck("bit-identity certificate agrees", bit["identical"] is True)

# ------------------------------------------------------------ 4. CAL / DEV
ck("DEV is NOT a gate", dev["is_gate"] is False
   and dev["can_stop_blind_test"] is False
   and dev["pooled_into_primary_effect"] is False)
ck("CAL permanently excluded in descriptive",
   dev["cal"]["permanently_excluded"] is True)
ck("stage-2 integrity gate passed",
   gate["gate_pass"] is True
   and gate["n_pass"] == gate["n_checks"])
ck("stage-2 gate is integrity-only",
   gate["integrity_only"] is True
   and gate["outcome_direction_used_as_gate"] is False
   and gate["dev_direction_used_as_gate"] is False)
ck("stage-2 gate saw no blind results", gate["blind_prior"] == 0)

# ------------------------------------------- 5. paired result file integrity
pool_map = {"cal": "CAL_excluded", "D1": "D1", "D2": "D2",
            "B1": "B1", "B2": "B2"}
paired = {}
ok_files = True
for p, key in pool_map.items():
    for arm in ("OFF", "ON"):
        fn = "v346_%s_%s.json" % (p, arm)
        path = os.path.join(PDIR, fn)
        if not os.path.isfile(path):
            ok_files = False
            continue
        d = J(fn)
        r = rows(d)
        paired[(p, arm)] = r
        if len(r) != 40 or set(r) != set(spec["seeds"][key]):
            ok_files = False
ck("all 10 paired result files exist with the frozen 40 seeds",
   ok_files and len(paired) == 10)
ck("blind has exactly 4 result files",
   len(glob.glob(os.path.join(PDIR, "v346_B?_*.json"))) == 4)

# ------------------------------- 6. INDEPENDENT recompute of the verdict ---
off_all, on_all = {}, {}
pool_stats = {}
for p in ("B1", "B2"):
    ro, rn = paired[(p, "OFF")], paired[(p, "ON")]
    off_all.update(ro)
    on_all.update(rn)
    o = sum(1 for s in ro if ro[s]["success"])
    n = sum(1 for s in rn if rn[s]["success"])
    gg = sum(1 for s in ro if not ro[s]["success"] and rn[s]["success"])
    ll = sum(1 for s in ro if ro[s]["success"] and not rn[s]["success"])
    pool_stats[p] = dict(off=o, on=n,
                         delta=round((n - o) / 40, 6), net=gg - ll)
N = len(off_all)
g = sum(1 for s in off_all
        if not off_all[s]["success"] and on_all[s]["success"])
l = sum(1 for s in off_all
        if off_all[s]["success"] and not on_all[s]["success"])
off_s = sum(1 for s in off_all if off_all[s]["success"])
on_s = sum(1 for s in on_all if on_all[s]["success"])
delta = round((on_s - off_s) / N, 6)
n_d = g + l
# third implementation: direct exact binomial tail, not binomtest
p_hand = (1.0 if n_d == 0 else
          round(min(1.0, 2.0 * sum(math.comb(n_d, i)
                                   for i in range(min(g, l) + 1))
                    * (0.5 ** n_d)), 8))
lo = 0.0 if g == 0 else float(beta.ppf(0.025, g, n_d - g + 1))
hi = 1.0 if g == n_d else float(beta.ppf(0.975, g + 1, n_d - g))
ci = [round(n_d * (2 * lo - 1) / N, 6),
      round(n_d * (2 * hi - 1) / N, 6)]

act = {}
for k in COUNTERS:
    act[k] = sum(tbf_agg({"rows": list(paired[(p, "ON")].values())})[k]
                 for p in ("B1", "B2"))
plans = act["plans"]
departure = round(act["belief_nonprior_plans"] / plans, 6) if plans else 0.0
C = {
    "C1": bool(delta > 0),
    "C2": bool(p_hand < spec["statistics"]["alpha"]),
    "C3": bool(all(pool_stats[p]["delta"] >= 0 for p in ("B1", "B2"))
               and any(pool_stats[p]["delta"] > 0
                       for p in ("B1", "B2"))),
    "C4": bool(all(pool_stats[p]["net"] >= -1 for p in ("B1", "B2"))),
    "C5": bool(plans > 0 and departure >= 0.05
               and act["belief_updates"] >= 1),
}
npass = sum(C.values())
tier = ("TIER-1 POSITIVE (5/5)" if npass == 5 else
        "TIER-2 (4/5, McNemar significant)"
        if npass == 4 and C["C2"] else
        "TIER-3 NEGATIVE (%d/5)" % npass)

prim = V["primary"]
ck("independent N / off / on / delta match published",
   (N, off_s, on_s, delta) ==
   (prim["N"], prim["off_success"], prim["on_success"], prim["delta"]))
ck("independent McNemar p matches published",
   p_hand == prim["mcnemar_exact_two_sided_p"])
ck("independent 95% CI matches published", ci == prim["delta_ci_95"])
ck("independent C1-C5 match published", C == V["criteria"]["results"])
ck("independent Tier matches published", tier == V["criteria"]["tier"])
ck("verdict's own independent recompute also agrees",
   V["independent_recompute"]["mcnemar_p_match"] is True
   and V["independent_recompute"]["ci_match"] is True
   and V["independent_recompute"]["tier_match"] is True)
ck("verdict ran zero new episodes",
   V["episodes_run_by_this_script"] == 0)
ck("verdict cites the frozen pre-registration sha",
   V["preregistration_file_sha256"] == sha(
       os.path.join(PDIR, "v346_tbf_preregistration.json")))
ck("blind start marker recorded",
   bool(V.get("blind_start_marker")))

# ---------------------------------------------- 7. activation / attribution
ma = V["mechanism_activation"]
ck("activation counters reconcile with raw rows",
   ma["plans"] == plans
   and ma["plans_with_dual"] == act["plans_with_dual"]
   and ma["belief_updates"] == act["belief_updates"])
ck("C5 evaluated from belief departure, not injection",
   ma["belief_departure_rate"] == departure
   and ma["c5_threshold"] == 0.05)
at = V.get("mechanism_attribution") or {}
ck("mechanism attribution present and honest",
   "interpretation" in at
   and "POST-HOC" in at.get("honest_boundary", ""))
ck("bearing-paradigm note present",
   "LOAD-BEARING VARIABLE" in V["bearing_paradigm_note"])
ck("honest boundary: compliance is not a result",
   "NOT an effect improvement" in V["honest_boundary"])
ck("historical results untouched declared",
   "45/60=75%" in V["historical_results_untouched"]
   and "v3.22-v3.45" in V["historical_results_untouched"])

# ------------------------------------------------------ 8. figures / docs
try:
    from PIL import Image
except ImportError:
    Image = None
figs = ["fig_v3_v346_tbf.png", "fig_v3_v346_blind.png",
        "ppt_v346a.png", "ppt_v346b.png"]
dpi_ok = True
for f in figs:
    p = os.path.join(ROOT, "05_report", f)
    if not os.path.isfile(p) or Image is None:
        dpi_ok = False
        continue
    im = Image.open(p)
    d = im.info.get("dpi", (0, 0))
    if not (d[0] >= 299.9 and im.size[0] >= 3000):
        dpi_ok = False
ck("four 300 DPI figures exist and are wide enough", dpi_ok)

rep = open(os.path.join(ROOT, "05_report", "PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read()
sta = open(os.path.join(ROOT, "05_report", "FINAL_STATUS_v321.md"),
           encoding="utf-8").read()
rdm = open(os.path.join(ROOT, "05_report", "README_v3.md"),
           encoding="utf-8").read()
ck("report section 10.45 present exactly once",
   rep.count("## 10.45 v3.46") == 1)
ck("status section 23 present exactly once",
   sta.count("## 23. v3.46") == 1)
ck("README v3.46 entry present exactly once",
   rdm.count("- v3.46 新增") == 1)
# Inline-code Markdown wraps numbers in backticks ("教师 `90%`"), so the
# audit normalizes backticks BEFORE the literal phrase check.  This is
# semantically identical and still requires all five exact phrases.
rep_plain = rep.replace("`", "")
ck("historical numbers preserved in report",
   all(s in rep_plain for s in ("45/60 = 75%", "17/20", "p=0.012939",
                                "Tier 1", "教师 90%")))
ck("honest boundary stated in report",
   "不等于效果提升" in rep or "NOT an effect improvement" in rep)

audit118 = open(os.path.join(SDIR, "118_final_audit.py"),
                encoding="utf-8").read()
ck("project audit expects 61 slides",
   re.search(r"EXPECTED_SLIDES\s*=\s*61", audit118) is not None)

a1 = os.path.join(ROOT, "make_v321_archive.py")
a2 = os.path.join(SDIR, "make_v321_archive.py")
ck("two archive scripts byte-identical",
   os.path.isfile(a1) and os.path.isfile(a2)
   and open(a1, "rb").read() == open(a2, "rb").read())
t1 = open(a1, encoding="utf-8").read()
ck("archive has V346_KEYS and keeps V345_KEYS",
   "V346_KEYS" in t1 and "KEYS += V346_KEYS" in t1
   and "KEYS += V345_KEYS" in t1)
ck("archive PATS untouched (v3.44 hdf5 fix preserved)",
   "v344_boot_demos.hdf5" in t1
   and "v344_teacher_demos.hdf5" in t1
   and "06_pusht/*.hdf5" not in t1)

# ------------------------------------------------------------- 9. deck
deck = os.path.join(ROOT, "05_report", "PJ7_v3_Pre_CAC.pptx")
deck_ok, footers, hi_pages = False, 0, 0
if os.path.isfile(deck):
    import zipfile
    import html
    z = zipfile.ZipFile(deck)
    ns = [n for n in z.namelist()
          if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
    deck_ok = (len(ns) == 61)
    for n in ns:
        x = z.read(n).decode("utf-8", "ignore")
        ts = [html.unescape(s) for s in
              re.findall(r"<a:t>(.*?)</a:t>", x, re.S)]
        # Footer text is "10 / 61" (WITH spaces).  A bare "/61" substring
        # check matches almost nothing; use the same strict regex as
        # deck_check(), requiring an actual page-number / total footer
        # whose denominator is exactly 61.
        if any(re.fullmatch(r"\d{1,2}\s+/\s+61", s.strip())
               for s in ts):
            footers += 1
    imgs = [n for n in z.namelist()
            if re.fullmatch(r"ppt/slides/media/image\d+\.png", n)]
    hi_pages = len(imgs)
ck("deck has 61 slides", deck_ok)
ck("deck footers are 'NN / 61' on >= 59 slides", footers >= 59)
# Measured: the v3.45 59-page deck had 51 PNG assets; v3.46 adds exactly
# two image pages -> 53.  The earlier ">= 55" was a guessed threshold that
# never matched either deck.  Require >= 51 AND check the two new pages.
ck("deck embeds >= 51 image assets (v3.45 had 51, +2 new pages)",
   hi_pages >= 51)
new_pages_ok = False
if os.path.isfile(deck):
    try:
        from PIL import Image
        zz = zipfile.ZipFile(deck)
        new_pages_ok = True
        for pg in (60, 61):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            tgt = [t for t in re.findall(
                r'Target="([^"]+)"',
                zz.read(rel).decode("utf-8", "ignore"))
                if "media/" in t]
            if len(tgt) != 1 or not tgt[0].lower().endswith(".png"):
                new_pages_ok = False
                break
            im = Image.open(io.BytesIO(
                zz.read("ppt/slides/" + tgt[0])))
            dpi = float(im.info.get("dpi", (0, 0))[0])
            if not (im.size[0] >= 3000 and abs(dpi - 300.0) < 0.5):
                new_pages_ok = False
                break
    except Exception:
        new_pages_ok = False
ck("pages 60/61 each embed one 300 DPI PNG", new_pages_ok)

# -------------------------------------------- 10. narrative correction
# The verdict language must come from TIER, never from delta sign.  This
# certificate is written by 373 BEFORE 368 and must match the frozen
# verdict bytes exactly.
nc_path = os.path.join(PDIR, "v346_narrative_correction.json")
vsha = sha(os.path.join(PDIR, "v346_verdict.json"))
nc_ok = False
if os.path.isfile(nc_path):
    nc = J("v346_narrative_correction.json")
    nc_ok = (nc["episodes_run"] == 0
             and nc["frozen_verdict_sha256"] == vsha
             and nc["published_tier"] == V["criteria"]["tier"]
             and nc["published_delta"] == V["primary"]["delta"]
             and nc["published_result"]["tier"] == V["criteria"]["tier"])
ck("narrative correction disclosed, verdict bytes unchanged", nc_ok)

# ------------------------------------------ 11. audit implementation fix
# 374 discloses that the FIRST 371 run reported 67/70 because three
# DELIVERY-integrity checks were implemented incorrectly.  No scientific
# criterion, Tier, statistic or seed was touched.
ac_path = os.path.join(PDIR, "v346_audit_correction.json")
ac_ok = False
if os.path.isfile(ac_path):
    ac = J("v346_audit_correction.json")
    ac_ok = (ac["episodes_run"] == 0
             and ac["frozen_verdict_sha256"] == vsha
             and ac["failed_check_count"] == 3
             and ac["published_tier"] == V["criteria"]["tier"])
ck("audit implementation corrections disclosed", ac_ok)

n_pass = sum(c["passed"] for c in checks)
all_pass = (n_pass == len(checks))
out = dict(
    version="v3.46", kind="INDEPENDENT_FULL_CHAIN_AUDIT",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    episodes_run=0,
    script="scripts/371_v346_audit.py",
    all_pass=all_pass, n_pass=n_pass, n_checks=len(checks),
    checks=checks,
    independent_recompute=dict(
        method=("direct math.comb exact binomial tail + beta.ppf "
                "Clopper-Pearson; third independent implementation"),
        N=N, off=off_s, on=on_s, gained=g, lost=l, delta=delta,
        mcnemar_p=p_hand, ci=ci, criteria=C, tier=tier,
        activation_rate=round(act["plans_with_dual"] / plans, 6)
        if plans else 0.0,
        belief_departure_rate=departure,
        plans=plans, plans_with_dual=act["plans_with_dual"]),
    honest_boundary=("A 100% green audit, 100% dual-rollout coverage, "
                     "or a satisfying mechanism attribution is NOT an "
                     "effect improvement. Compliance is not a result."),
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)

failed = [c["check"] for c in checks if not c["passed"]]
print("=== V346 AUDIT ===")
print("V346 AUDIT %d/%d all_pass %s" % (n_pass, len(checks), all_pass))
print("%d/%d pass %s" % (n_pass, len(checks), all_pass))
if failed:
    print("FAILED:")
    for x in failed:
        print("  -", x)
print("independent delta", delta, "p", p_hand, "CI", ci, "tier", tier)
print("wrote", OUT, "| episodes run: 0")
if not all_pass:
    raise SystemExit(1)
