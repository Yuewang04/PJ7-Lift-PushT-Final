#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""770 - v3.59 INDEPENDENT full-chain audit. ZERO episodes by this script.

Re-derives the primary endpoint, both pools, C1-C5 and the Tier from the
256 RAW shards WITHOUT importing 765 / 766 / 767 / 768. Re-hashes every
certificate, every 300 DPI figure, the binary append-only prefixes of the
three authoritative documents, the 83-page deck and all historical archives.
"""
import os
import sys
import json
import glob
import math
import re
import hashlib
import zipfile
import datetime

from PIL import Image
from scipy.stats import beta

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
SDIR = os.path.join(ROOT, "scripts")
V = os.path.join(RDIR, "v359")
OUT = os.path.join(V, "v359_audit.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:300]})
    return bool(cond)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def mcnemar(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    return float(min(1.0, 2.0 *
                     sum(math.comb(n, i) for i in range(k + 1)) / float(2 ** n)))


def dci(g, l, N):
    n = g + l
    if n == 0:
        return [0.0, 0.0]
    lo = float(beta.ppf(0.025, g, l + 1)) if g > 0 else 0.0
    hi = float(beta.ppf(0.975, g + 1, l)) if l > 0 else 1.0
    return [(2 * lo - 1) * n / N, (2 * hi - 1) * n / N]


# ---- certificates ---------------------------------------------------------
SC = J(os.path.join(PDIR, "v359_scope_preregistration.json"))
NV = J(os.path.join(PDIR, "v359_seed_novelty.json"))
DV = J(os.path.join(PDIR, "v359_runner_derivation.json"))
SM = J(os.path.join(PDIR, "v359_smoke.json"))
PRE = J(os.path.join(PDIR, "v359_preregistration.json"))
DSCR = J(os.path.join(PDIR, "v359_dev_screen.json"))
VRD = J(os.path.join(PDIR, "v359_blind_verdict.json"))
FIG = J(os.path.join(V, "v359_figure_certificate.json"))
DOCS = J(os.path.join(V, "v359_docs_certificate.json"))
DECK = J(os.path.join(V, "v359_deck_certificate.json"))

RULE = PRE["rule"]
P = VRD["primary"]
CR = VRD["criteria"]
POOLS = P["per_pool"]
ACT = VRD["mechanism_activation"]
TIER = CR["tier"]

ck("scope status frozen before any artifact",
   SC["rule"]["status"] ==
   "FROZEN BEFORE ANY v3.59 STATISTIC, EPISODE OR ARTIFACT")
ck("prereg status frozen before first blind episode",
   PRE["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE")
ck("prereg 0 episodes", RULE["episodes_run_by_this_script"] == 0)
ck("scope 0 policy episodes", SC["rule"]["policy_episodes_run"] == 0)
ck("prereg rule sha256 self-consistent",
   hashlib.sha256(json.dumps(RULE, sort_keys=True, ensure_ascii=False)
                  .encode("utf-8")).hexdigest() == PRE["rule_sha256"])
ck("prereg scope sha links scope file",
   RULE["scope_rule_sha256"] == SC["rule_sha256"])
ck("budget B frozen = 3", RULE["mechanism"]["budget_B_FROZEN"] == 3)
ck("primary N frozen = 1200", RULE["primary_endpoint"]["N"] == 1200)
V353 = J(os.path.join(PDIR, "v353_preregistration.json"))["rule"]["primary_endpoint"]
ck("C1-C5 verbatim from v353",
   RULE["primary_endpoint"]["criteria"] == V353["criteria"])
ck("tier rule verbatim from v353",
   RULE["primary_endpoint"]["tier_rule"] == V353["tier_rule"])
ck("verdict criteria verbatim",
   CR["detail"] == V353["criteria"])
ck("verdict tier rule verbatim", CR["tier_rule"] == V353["tier_rule"])
ck("seed novelty disjoint by SET", NV["disjoint_by_set"] is True)
ck("seed novelty overlap 0", NV["overlap_count"] == 0)
ck("seed novelty pool collision 0", NV["pool_collision_count"] == 0)
ck("orthogonality hit count 0", NV["orthogonality"]["hit_count"] == 0)
ck("orthogonality scripts scanned 601",
   NV["orthogonality"]["scripts_scanned"] == 601,
   NV["orthogonality"]["scripts_scanned"])
ck("runner derivation 7 anchors", DV["n_replacements"] == 7)
ck("runner derivation B=3", DV["budget_B"] == 3)
ck("runner derivation literal no-op", DV["cab_off_is_literal_no_op"] is True)
ck("runner derived sha matches file",
   sha(os.path.join(SDIR, "521_pusht_cab.py")) == DV["derived_sha256"])
ck("runner source sha matches 520",
   sha(os.path.join(SDIR, "520_pusht_ldp.py")) == DV["source_sha256"])
ck("smoke OFF bit-equivalent", SM["off520_vs_off521_cov_curve_identical"])
ck("smoke cap verified", SM["cap_verified"] is True)
ck("smoke mechanism activated", SM["mechanism_activated"] is True)
ck("smoke only H seeds", SM["seeds"] == [3300000, 3300001])
ck("smoke 8 development episodes", SM["episodes_run"] == 8)
ck("smoke ON520 picks uncapped > 3", max(SM["on520_ldp_picks"]) > 3,
   SM["on520_ldp_picks"])
ck("smoke ON521 picks capped <= 3", max(SM["on521_ldp_picks"]) <= 3,
   SM["on521_ldp_picks"])

# ---- every frozen artifact unchanged -------------------------------------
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
for k, h in RULE["frozen_sha256"].items():
    ck("frozen unchanged " + k,
       k in FROZEN_PATHS and
       sha(os.path.join(ROOT, FROZEN_PATHS[k])) == h)

# ---- shard inventory and integrity ---------------------------------------
SHARD_RE = re.compile(r"v359_(H|DEV|B1|B2)_(OFF510|ON)_s(\d+)\.json")
shards = sorted(f for f in glob.glob(os.path.join(PDIR, "v359_*.json"))
                if SHARD_RE.fullmatch(os.path.basename(f)))
ck("256 raw shards", len(shards) == 256, len(shards))
EXPECT = {"H": (3300000, 4), "DEV": (3300100, 4),
          "B1": (3300200, 60), "B2": (3301000, 60)}
for pool, (base, nsh) in EXPECT.items():
    for tag in ("OFF510", "ON"):
        for i in range(nsh):
            p = os.path.join(PDIR, "v359_%s_%s_s%d.json" % (pool, tag, i))
            ck("shard exists %s %s s%d" % (pool, tag, i), os.path.isfile(p))

# temporal evidence: prereg written before every shard
prereg_ts = datetime.datetime.fromisoformat(
    PRE["created_utc"]).timestamp()
ck("prereg precedes every shard (mtime)",
   all(os.path.getmtime(f) > prereg_ts for f in shards))

rows = {}
for f in shards:
    base = os.path.basename(f)
    m = SHARD_RE.fullmatch(base)
    pool, tag, i = m.group(1), m.group(2), int(m.group(3))
    d = J(f)
    ok_n = (d["n"] == 10 and len(d["rows"]) == 10)
    ok_lab = (d["label"] == "V359_%s_%s" % (pool, tag))
    c = d["config"]
    ok_cfg = (c["vabe"] is True and c["vabe_arm"] == "BR"
              and c["teacher"] is False)
    if tag == "ON":
        ok_cfg = ok_cfg and c["ldp"] is True and c["cab"] is True \
            and c["cab_budget"] == 3
    else:
        ok_cfg = ok_cfg and c.get("ldp") in (None, False) \
            and c.get("cab") in (None, False)
    if pool in ("B1", "B2"):
        ok_cfg = ok_cfg and c["diagnose"] is False
    ok_seed = all(int(r["seed"]) ==
                  EXPECT[pool][0] + i * 10 + j
                  for j, r in enumerate(
                      sorted(d["rows"], key=lambda r: int(r["seed"]))))
    ck("shard %s %s s%d structure" % (pool, tag, i),
       ok_n and ok_lab, "%s n=%s label=%s" % (base, d["n"], d["label"]))
    ck("shard %s %s s%d config+seeds" % (pool, tag, i),
       ok_cfg and ok_seed, base)
    rows.setdefault((pool, tag), []).extend(d["rows"])

for key in rows:
    rows[key].sort(key=lambda r: int(r["seed"]))
ck("H 40 / arm", len(rows[("H", "OFF510")]) == 40)
ck("DEV 40 / arm", len(rows[("DEV", "OFF510")]) == 40)
ck("B1 600 / arm", len(rows[("B1", "OFF510")]) == 600)
ck("B2 600 / arm", len(rows[("B2", "OFF510")]) == 600)

# ---- independent primary recomputation ------------------------------------
off = rows[("B1", "OFF510")] + rows[("B2", "OFF510")]
on = rows[("B1", "ON")] + rows[("B2", "ON")]
off.sort(key=lambda r: int(r["seed"]))
on.sort(key=lambda r: int(r["seed"]))
ck("paired 1200 episodes", len(off) == len(on) == 1200)
seeds = [int(r["seed"]) for r in off]
ck("blind seed set exact",
   seeds == list(range(3300200, 3300800)) + list(range(3301000, 3301600)))
ck("paired seeds aligned", seeds == [int(r["seed"]) for r in on])
ck("seeds unique", len(set(seeds)) == 1200)
for lo, hi in ((3150000, 3151339), (3160000, 3161379),
               (3171200, 3171399), (3200000, 3200549),
               (3300000, 3300039), (3300100, 3300139)):
    ck("no historical/DEV seed leak %d-%d" % (lo, hi),
       all(not (lo <= s <= hi) for s in seeds))

om = {int(r["seed"]): bool(r["success"]) for r in off}
nm = {int(r["seed"]): bool(r["success"]) for r in on}
g = sum(1 for s in seeds if (not om[s]) and nm[s])
l = sum(1 for s in seeds if om[s] and (not nm[s]))
d = (g - l) / 1200
pv = mcnemar(g, l)
ci = dci(g, l, 1200)
changed = sum(1 for a, b in zip(off, on)
              if a.get("cov_curve") != b.get("cov_curve"))
ck("gained recomputed", g == P["gained"], "%d vs %d" % (g, P["gained"]))
ck("lost recomputed", l == P["lost"], "%d vs %d" % (l, P["lost"]))
ck("delta recomputed", abs(d - P["delta"]) < 1e-12)
ck("McNemar p recomputed",
   abs(pv - P["mcnemar_exact_two_sided_p"]) < 1e-12)
ck("delta CI recomputed",
   all(abs(a - b) < 1e-12 for a, b in zip(ci, P["delta_ci_95"])))
ck("off success recomputed",
   sum(om.values()) == P["off_success"])
ck("on success recomputed",
   sum(nm.values()) == P["on_success"])
ck("changed pairs recomputed",
   changed == P["policy_changed_pairs"])

pool_stats = {}
for pool in ("B1", "B2"):
    o = rows[(pool, "OFF510")]
    n = rows[(pool, "ON")]
    gg = sum(1 for a, b in zip(o, n) if (not a["success"]) and b["success"])
    ll = sum(1 for a, b in zip(o, n) if a["success"] and (not b["success"]))
    q = POOLS[pool]
    ck("%s delta recomputed" % pool,
       abs((gg - ll) / 600 - q["delta"]) < 1e-12)
    ck("%s gained/lost recomputed" % pool,
       (gg, ll) == (q["gained"], q["lost"]))
    pool_stats[pool] = (gg - ll) / 600

C = {
    "C1": d > 0,
    "C2": pv < 0.05,
    "C3": (all(v >= 0 for v in pool_stats.values())
           and any(v > 0 for v in pool_stats.values())),
    "C4": all(v >= -1.0 / 600 for v in pool_stats.values()),
    "C5": changed >= 1,
}
npass = sum(bool(v) for v in C.values())
tier2 = ("TIER-1" if npass == 5 else
         "TIER-2" if (npass == 4 and C["C2"]) else
         "TIER-3 NEGATIVE (%d/5)" % npass)
for c in ("C1", "C2", "C3", "C4", "C5"):
    ck("criterion %s recomputed" % c, bool(C[c]) == bool(CR["results"][c]),
       "%s recomputed=%s published=%s" % (c, C[c], CR["results"][c]))
ck("n_pass recomputed", npass == CR["n_pass"])
ck("tier recomputed", tier2 == TIER, tier2)

# ---- cap enforcement, independently --------------------------------------
max_k = 0
cap_ok = True
act = 0
picks = 0
blocked = 0
for r in on:
    k = int((r.get("family_picks", {}) or {}).get("LDP", 0))
    max_k = max(max_k, k)
    if k > 3:
        cap_ok = False
    if k > 0:
        act += 1
        picks += k
    blocked += int(r.get("cab_blocked", 0) or 0)
ck("cap never exceeded (max picks <= 3)", cap_ok, max_k)
ck("max picks matches verdict",
   max_k == ACT["max_LDP_picks_per_episode"])
ck("activation episodes matches verdict",
   act == ACT["on_episodes_with_LDP_picks"])
ck("total LDP picks matches verdict", picks == ACT["total_LDP_picks"])
ck("blocked replans matches verdict",
   blocked == ACT["total_cab_blocked_replans"])
ck("mechanism actually activated", act > 0)
ck("blocked replans > 0", blocked > 0)
ck("C5 true = policy actually changed", changed >= 1)

# ---- descriptive screen integrity (NOT pooled) ---------------------------
for pool in ("H", "DEV"):
    q = DSCR["pools"][pool]
    o = rows[(pool, "OFF510")]
    n = rows[(pool, "ON")]
    gg = sum(1 for a, b in zip(o, n) if (not a["success"]) and b["success"])
    ll = sum(1 for a, b in zip(o, n) if a["success"] and (not b["success"]))
    ck("%s descriptive delta recomputed" % pool,
       abs((gg - ll) / 40 - q["delta"]) < 1e-12)
ck("dev screen DESCRIPTIVE ONLY",
   DSCR["status"] == "DESCRIPTIVE ONLY - NOT A STOPPING RULE")
ck("dev screen computed after all shards",
   DSCR["computed_after_all_256_shards"] is True)
ck("dev screen 0 episodes", DSCR["episodes_run_by_this_script"] == 0)
ck("dev screen cap never exceeded (H+DEV)",
   DSCR["mechanism_activation"]["cap_never_exceeded"] is True)

# ---- figures --------------------------------------------------------------
ck("7 figures", FIG["n_figures"] == 7 and len(FIG["figures"]) == 7,
   FIG["n_figures"])
ck("figure independent rederivation declared",
   FIG["independent_rederivation_from_256_raw_shards"] is True)
ck("figure 0 episodes", FIG["episodes_run_by_this_script"] == 0)
for e in FIG["figures"]:
    p = os.path.join(RDIR, e["file"])
    ok = os.path.isfile(p) and sha(p) == e["sha256"]
    if ok:
        with Image.open(p) as im:
            ok = (abs(im.info.get("dpi", (0, 0))[0] - 300) < 0.01
                  and list(im.size) == e["pixels"])
    ck("figure 300 DPI + sha " + e["file"], ok)
for fn in ("ppt_v359_a.png", "ppt_v359_b.png"):
    p = os.path.join(RDIR, fn)
    if os.path.isfile(p):
        with Image.open(p) as im:
            ck("deck page size " + fn,
               im.size[0] >= 3000 and im.size[1] >= 1500, im.size)

# ---- docs: binary append-only prefix verification -------------------------
ck("docs report sha", sha(os.path.join(
    RDIR, "V359_CAB_ADMISSION_BUDGET_REPORT.md")) == DOCS["report_sha256"])
ck("docs round report sha", sha(os.path.join(
    V, "V359_轮次报告.md")) == DOCS["round_report_sha256"])
ck("docs all prefix checks passed", DOCS["all_prefix_checks_passed"] is True)
ck("docs verdict published verbatim",
   DOCS["verdict_published_verbatim"] is True)
ck("docs wording generated from verdict",
   DOCS["wording_generated_from_frozen_verdict"] is True)
ck("docs comparator scope disclosed",
   DOCS["comparator_scope_disclosed"] is True)
ck("docs tier equals verdict", DOCS["verdict_tier"] == TIER)
ck("docs 0 episodes", DOCS["episodes_run_by_this_script"] == 0)
for c in DOCS["append_only"]:
    p = os.path.join(RDIR, c["file"])
    b = open(p, "rb").read()
    ck("append-only prefix " + c["file"],
       len(b) >= c["bytes_before"] + c["bytes_appended"]
       and hashlib.sha256(b[:c["bytes_before"]]).hexdigest() ==
       c["prefix_sha256_before"], c["file"])
    payload = b[c["bytes_before"]:c["bytes_before"] + c["bytes_appended"]]
    try:
        txt = payload.decode("utf-8")
    except UnicodeDecodeError:
        txt = ""
    ck("append-only payload intact " + c["file"],
       len(payload) == c["bytes_appended"] and "v3.59" in txt,
       c["file"])
    ck("appended text contains verdict Tier " + c["file"],
       TIER in txt)

# ---- deck -----------------------------------------------------------------
DSTP = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v359_83p.pptx")
SRCP = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v358_81p.pptx")
ck("83-page deck exists", os.path.isfile(DSTP))
ck("81-page sealed deck exists", os.path.isfile(SRCP))
if os.path.isfile(DSTP):
    ck("deck sha matches certificate",
       sha(DSTP) == DECK["output_deck_sha256"])
    with zipfile.ZipFile(DSTP) as z:
        names = z.namelist()
        sl = [n for n in names
              if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        ck("deck 83 slides", len(sl) == 83, len(sl))
        svg = [t for n in names
               if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(r'Target="([^"]+)"',
                                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        ck("deck no SVG", not svg)
    with zipfile.ZipFile(SRCP) as zo, zipfile.ZipFile(DSTP) as zn:
        hist = [n for n in zo.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        ck("historical slide XML byte-identical",
           all(zo.read(n) == zn.read(n) for n in hist), len(hist))
ck("deck certificate 81->83",
   DECK["source_slides"] == 81 and DECK["output_slides"] == 83)
ck("deck historical XML flag",
   DECK["historical_slide_xml_byte_identical"] is True)
ck("deck no SVG flag", DECK["svg_placeholders"] == 0)
ck("deck 0 episodes", DECK["episodes_run_by_this_script"] == 0)
for r in DECK["appended_pages"]:
    ck("deck page sha " + r["image"],
       sha(os.path.join(RDIR, r["image"])) == r["sha256"])

# ---- executed scripts archived-readiness + hash inventory ----------------
EXEC = sorted(glob.glob(os.path.join(SDIR, "7??_v359_*.py")))
EXEC += [os.path.join(SDIR, "v359_analyze.py"),
         os.path.join(SDIR, "run_v359_shard.sh"),
         os.path.join(SDIR, "run_v359_all.sh"),
         os.path.join(SDIR, "521_pusht_cab.py"),
         os.path.join(SDIR, "510_pusht_vabe.py"),
         os.path.join(SDIR, "520_pusht_ldp.py"),
         os.path.join(SDIR, "v358_ldp.py"),
         os.path.join(SDIR, "v353_vabe.py")]
ck(">= 16 executed scripts present", len(EXEC) >= 16, len(EXEC))
for p in EXEC:
    ck("script present " + os.path.basename(p), os.path.isfile(p))
ck("shard runner has --cab flag",
   "--cab" in open(os.path.join(SDIR, "521_pusht_cab.py"),
                   encoding="utf-8").read())
ck("OFF runner path in shard script",
   "510_pusht_vabe.py" in open(os.path.join(
       SDIR, "run_v359_shard.sh"), encoding="utf-8").read())
ck("ON runner path in shard script",
   "521_pusht_cab.py" in open(os.path.join(
       SDIR, "run_v359_shard.sh"), encoding="utf-8").read())

# ---- historical archives unchanged ---------------------------------------
hist = []
for pvf in sorted(glob.glob(os.path.join(RDIR, "v35*",
                                        "*_packed_verify.json"))):
    if os.sep + "v359" + os.sep in pvf:
        continue
    j = J(pvf)
    folder = os.path.dirname(pvf)
    for key, prefix in (("closure_tgz_md5", "closure"),
                        ("evidence_tgz_md5", "evidence")):
        exp = j.get(key)
        if not exp:
            continue
        cand = glob.glob(os.path.join(folder, "*_" + prefix + ".tgz"))
        if len(cand) == 1:
            got = md5(cand[0])
            hist.append(dict(file=os.path.relpath(cand[0], RDIR),
                             expected=exp, actual=got, match=got == exp))
            ck("historical archive md5 " + os.path.basename(cand[0]),
               got == exp, got)
ck("historical archives enumerated", len(hist) >= 6, len(hist))
ck("all historical archives unchanged", all(h["match"] for h in hist))

# ---- honesty / red lines --------------------------------------------------
ck("no CAL shard", not glob.glob(os.path.join(PDIR, "v359_CAL_*")))
ck("no B3 / top-up shard", not glob.glob(os.path.join(PDIR, "v359_B3_*")))
ck("exactly 256 shards (no extras)", len(shards) == 256)
ck("total episodes 2560", VRD["total_episodes_run"] == 2560)
ck("blind block 2400", VRD["episodes_in_blind_block"] == 2400)
ck("verdict 0 episodes", VRD["episodes_run_by_this_script"] == 0)
ck("comparator scope limitation disclosed",
   "does NOT isolate" in VRD["comparator_scope"])
ck("no pooling in study separation",
   VRD["study_separation"]["pooling"].startswith("NONE"))
ck("negative result policy present",
   "No seed top-up" in VRD["negative_result_policy"])
ck("honest boundary present",
   "NOT significance" in VRD["honest_boundary"])
ck("v358 tier unchanged in v359 verdict",
   VRD["study_separation"]["v358"]["tier"] ==
   "TIER-3 NEGATIVE (1/5)")
ck("v354 tier unchanged in v359 verdict",
   VRD["study_separation"]["v354"]["tier"] == "TIER-1")
ck("mechanism activation not a lift",
   "NOT" in ACT["disclosure"])

n_ok = sum(1 for c in CHECKS if c["pass"])
out = dict(
    certificate="V359 INDEPENDENT FULL-CHAIN AUDIT",
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    scope_rule_sha256=SC["rule_sha256"],
    prereg_rule_sha256=PRE["rule_sha256"],
    verdict_tier=TIER,
    rederived=dict(gained=g, lost=l, delta=d,
                   mcnemar_exact_two_sided_p=pv, delta_ci_95=ci,
                   changed_pairs=changed, criteria=C,
                   n_pass=npass, tier=tier2,
                   per_pool_delta=pool_stats),
    n_shards=len(shards),
    n_scripts=len(EXEC),
    historical_archives=hist,
    n_checks=len(CHECKS), n_ok=n_ok,
    all_pass=(n_ok == len(CHECKS)),
    checks=CHECKS,
    chain_fix_disclosure="NONE. First run.",
    scientific_changes="NONE",
    policy_episodes_run=2560,
    episodes_run_by_this_script=0,
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V359 AUDIT %d/%d all_pass=%s" %
      (n_ok, len(CHECKS), out["all_pass"]))
print("rederived delta %+.4f p %.8g tier %s" % (d, pv, tier2))
for c in CHECKS:
    if not c["pass"]:
        print("  FAIL:", c["name"], "|", c["detail"])
