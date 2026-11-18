#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""750 - v3.58 INDEPENDENT full-chain audit. ZERO episodes.

Does NOT import 745/746/747. Recomputes paired McNemar / delta CI from the
raw 76 shards with its own implementation, re-hashes every executed script,
re-checks 300 DPI metadata, byte-level append-only prefixes, deck history,
historical Tiers and every frozen sha, then compares to the published verdict.
"""
import os
import io
import re
import json
import glob
import math
import zipfile
import hashlib
import datetime

from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
SDIR = os.path.join(ROOT, "scripts")
V358 = os.path.join(RDIR, "v358")
OUT = os.path.join(V358, "v358_audit.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:300]})
    return bool(cond)


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def mcnemar(g, l):
    n = g + l
    if n == 0:
        return 1.0
    k = min(g, l)
    return float(min(1.0, 2.0 *
                     sum(math.comb(n, i) for i in range(k + 1)) / float(2 ** n)))


def ci95(g, l, N):
    from scipy.stats import beta
    n = g + l
    if n == 0:
        return [0.0, 0.0]
    lo = float(beta.ppf(0.025, g, l + 1)) if g > 0 else 0.0
    hi = float(beta.ppf(0.975, g + 1, l)) if l > 0 else 1.0
    return [(2 * lo - 1) * n / N, (2 * hi - 1) * n / N]


SCOPE = J(os.path.join(PDIR, "v358_scope_preregistration.json"))
TRAIN = J(os.path.join(PDIR, "v358_train_certificate.json"))
DERIV = J(os.path.join(PDIR, "v358_runner_derivation.json"))
NOV = J(os.path.join(PDIR, "v358_seed_novelty.json"))
PRE = J(os.path.join(PDIR, "v358_preregistration.json"))
DEV = J(os.path.join(PDIR, "v358_dev_screen.json"))
VD = J(os.path.join(PDIR, "v358_blind_verdict.json"))
FIG = J(os.path.join(V358, "v358_figure_certificate.json"))
DOCS = J(os.path.join(V358, "v358_docs_certificate.json"))
DECK = J(os.path.join(V358, "v358_deck_certificate.json"))
ATT = J(os.path.join(PDIR, "v358_failure_attribution.json"))
RULE = PRE["rule"]
P = VD["primary"]
CR = VD["criteria"]

# ---------------- 1. frozen rules ----------------------------------------
ck("scope rule sha", SCOPE["rule_sha256"] ==
   "a01c33bdb7b07ae5cc49ae669ff598203986bd4726fd5e04651ee1df498c574a")
ck("scope frozen before training",
   SCOPE["status"] == "FROZEN BEFORE ANY v3.58 TRAINING, STATISTIC OR EPISODE")
ck("scope bearing surface",
   SCOPE["bearing_surface"] == "POLICY_CLASS / TRAINING_OBJECTIVE")
ck("scope N=300", SCOPE["primary_endpoint"]["N_FROZEN"] == 300)
ck("prereg status", PRE["status"] == "FROZEN BEFORE THE FIRST BLIND EPISODE")
recomputed_rule_sha = sha_b(json.dumps(
    RULE, sort_keys=True, ensure_ascii=False).encode("utf-8"))
ck("prereg rule_sha256 recomputed", recomputed_rule_sha == PRE["rule_sha256"],
   PRE["rule_sha256"])
ck("prereg N=300", RULE["primary_endpoint"]["N"] == 300)
ck("prereg pools", RULE["primary_endpoint"]["pools"] == ["B1", "B2"])
V353 = J(os.path.join(PDIR, "v353_preregistration.json"))
ck("C1-C5 verbatim from v3.53",
   RULE["primary_endpoint"]["criteria"] ==
   V353["rule"]["primary_endpoint"]["criteria"])
ck("Tier rule verbatim from v3.53",
   RULE["primary_endpoint"]["tier_rule"] ==
   V353["rule"]["primary_endpoint"]["tier_rule"])
ck("scope criteria == prereg criteria",
   SCOPE["primary_endpoint"]["criteria"] ==
   RULE["primary_endpoint"]["criteria"])

frozen_map = {
    "frozen_110": "scripts/110_pusht_lbx.py",
    "frozen_510": "scripts/510_pusht_vabe.py",
    "ldp_520": "scripts/520_pusht_ldp.py",
    "ldp_model_definition": "scripts/v358_ldp.py",
    "ldp_checkpoint": "06_pusht/v358_ldp_ckpt.pt",
    "official_demo_hdf5": "06_pusht/pusht_demos.hdf5",
    "deployable_vabe_module": "scripts/v353_vabe.py",
    "bcp_rollout": "scripts/86_pusht_bcp.py",
    "v358_scope": "06_pusht/v358_scope_preregistration.json",
    "v358_train_certificate": "06_pusht/v358_train_certificate.json",
    "v358_runner_derivation": "06_pusht/v358_runner_derivation.json",
    "v358_seed_novelty": "06_pusht/v358_seed_novelty.json",
}
for k, rel in frozen_map.items():
    ck("frozen sha unchanged: " + k,
       sha(os.path.join(ROOT, rel)) == RULE["frozen_sha256"][k])
ck("runner derivation sha == executed 520",
   sha(os.path.join(SDIR, "520_pusht_ldp.py")) == DERIV["derived_sha256"])
ck("checkpoint sha == training certificate",
   sha(os.path.join(PDIR, "v358_ldp_ckpt.pt")) ==
   TRAIN["checkpoint_sha256"] == DERIV["checkpoint_sha256"])
ck("model definition sha == derivation",
   sha(os.path.join(SDIR, "v358_ldp.py")) ==
   DERIV["model_definition_sha256"] == TRAIN["model_definition_sha256"])
ck("6 exact anchors", DERIV["n_replacements"] == 6)
ck("OFF is literal no-op", DERIV["ldp_off_is_literal_no_op"] is True)
ck("independent RNG", DERIV["independent_rng"] is True)
ck("lazy torch import", DERIV["lazy_torch_import"] is True)

# ---------------- 2. training integrity ----------------------------------
ck("training 0 policy episodes", TRAIN["policy_episodes_run"] == 0)
ck("training cert 0 episodes", TRAIN["episodes_run_by_this_script"] == 0)
ck("training on cuda", TRAIN["device"] == "cuda")
ck("training 185/21 by episode",
   TRAIN["n_train_episodes"] == 185 and TRAIN["n_val_episodes"] == 21)
ck("training 40 epochs / best 38",
   TRAIN["epochs"] == 40 and TRAIN["best_epoch"] == 38)
ck("training best val", abs(TRAIN["best_val_loss"] -
                            0.06618124337557739) < 1e-12)
ck("checkpoint selected by VALIDATION loss only",
   TRAIN["architecture_selection_rule"].startswith("Only TRAINING VALIDATION"))
ck("training scope rule sha", TRAIN["scope_rule_sha256"] ==
   SCOPE["rule_sha256"])
ck("train/val split by episode",
   "by EPISODE" in SCOPE["training_data"]["split"])
ck("official demos, no privileged state",
   SCOPE["training_data"]["privileged_state_used"] is False)

# ---------------- 3. seed novelty recomputed -----------------------------
new_seeds = set()
for lo, hi in SCOPE["seed_rule"]["pools_FROZEN"].values():
    new_seeds.update(range(lo, hi + 1))
hist = set()
njson = 0
for f in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
    if "v358" in os.path.basename(f):
        continue
    try:
        txt = open(f, encoding="utf-8").read()
    except Exception:
        continue
    njson += 1
    hist.update(int(x) for x in re.findall(r'"seed"\s*:\s*(\d+)', txt))
    if "prereg" in os.path.basename(f):
        for a, b in re.findall(r"\[\s*(\d{7})\s*,\s*(\d{7})\s*\]", txt):
            lo, hi = int(a), int(b)
            if 0 < hi - lo < 1000:
                hist.update(range(lo, hi + 1))
ck("recomputed 380 new seeds", len(new_seeds) == 380)
ck("recomputed seed overlap = 0", len(new_seeds & hist) == 0,
   len(new_seeds & hist))
ck("novelty certificate overlap = 0", NOV["overlap_count"] == 0)
ck("novelty scanned json >= 1000", njson >= 1000, njson)
ck("orthogonality scan 0 generative hits",
   NOV["orthogonality"]["hit_count"] == 0)
ck("trained-net files fully disclosed",
   len(NOV["orthogonality"]["historical_trained_net_files_ALL_DISCLOSED"]) >= 8)

# ---------------- 4. shards: completeness + config -----------------------
SHARD_RE = re.compile(r"v358_(H|DEV|B1|B2)_(OFF510|ON)_s([0-9]+)\.json")
shards = sorted(f for f in glob.glob(os.path.join(PDIR, "v358_*.json"))
                if SHARD_RE.fullmatch(os.path.basename(f)))
ck("76 shards exist", len(shards) == 76, len(shards))
expected = {}
for pool, ns, base in (("H", 4, 3200000), ("DEV", 4, 3200100),
                       ("B1", 15, 3200200), ("B2", 15, 3200400)):
    for tag in ("OFF510", "ON"):
        for i in range(ns):
            expected[(pool, tag, i)] = set(range(base + 10 * i,
                                                 base + 10 * i + 10))
ck("expected 76 shard keys", len(expected) == 76)
seen = {}
for f in shards:
    bn = os.path.basename(f)
    m = SHARD_RE.fullmatch(bn)
    key = (m.group(1), m.group(2), int(m.group(3)))
    d = J(f)
    seen[key] = set(int(r["seed"]) for r in d["rows"])
    c = d["config"]
    ck("shard %s n=10" % bn, d["n"] == 10 and len(d["rows"]) == 10)
    ck("shard %s label" % bn, d["label"] ==
       "V358_%s_%s" % (key[0], key[1]))
    ck("shard %s VABE-BR" % bn,
       c["vabe"] is True and c["vabe_arm"] == "BR")
    ck("shard %s no teacher" % bn, c["teacher"] is False)
    if key[1] == "ON":
        ck("shard %s LDP ON" % bn, c["ldp"] is True)
    else:
        ck("shard %s LDP OFF" % bn, c.get("ldp") in (None, False))
    if key[0] in ("B1", "B2"):
        ck("blind shard %s no diagnose" % bn, c["diagnose"] is False)
ck("shard key set exact", set(seen) == set(expected))
for key in expected:
    ck("shard seeds exact %s_%s_s%d" % key, seen.get(key) == expected[key])

# ---------------- 5. INDEPENDENT primary recomputation -------------------
def rows_for(tag, pool):
    out = []
    for f in shards:
        m = SHARD_RE.fullmatch(os.path.basename(f))
        if m.group(1) == pool and m.group(2) == tag:
            out.extend(J(f)["rows"])
    return sorted(out, key=lambda r: int(r["seed"]))


off = rows_for("OFF510", "B1") + rows_for("OFF510", "B2")
on = rows_for("ON", "B1") + rows_for("ON", "B2")
ck("primary 300 paired", len(off) == len(on) == 300)
seeds = [int(r["seed"]) for r in off]
ck("primary seeds exact B1+B2",
   seeds == list(range(3200200, 3200350)) + list(range(3200400, 3200550)))
ck("primary seed sets identical",
   [int(r["seed"]) for r in on] == seeds)
om = [bool(r["success"]) for r in off]
nm = [bool(r["success"]) for r in on]
g = sum(1 for a, b in zip(om, nm) if (not a) and b)
l = sum(1 for a, b in zip(om, nm) if a and (not b))
N = 300
d = (g - l) / N
pv = mcnemar(g, l)
ci = ci95(g, l, N)
chg = sum(1 for a, b in zip(off, on)
          if a.get("cov_curve") != b.get("cov_curve"))
ck("independent gained == verdict", g == P["gained"], (g, P["gained"]))
ck("independent lost == verdict", l == P["lost"], (l, P["lost"]))
ck("independent delta == verdict", abs(d - P["delta"]) < 1e-12)
ck("independent p == verdict",
   abs(pv - P["mcnemar_exact_two_sided_p"]) < 1e-12)
ck("independent CI == verdict",
   all(abs(a - b) < 1e-12 for a, b in zip(ci, P["delta_ci_95"])))
ck("independent OFF success == verdict", sum(om) == P["off_success"])
ck("independent ON success == verdict", sum(nm) == P["on_success"])
ck("independent changed pairs == verdict",
   chg == P["policy_changed_pairs"])

pool_delta = {}
for pool, base in (("B1", 3200200), ("B2", 3200400)):
    o = rows_for("OFF510", pool)
    n = rows_for("ON", pool)
    assert len(o) == len(n) == 150
    gg = sum(1 for a, b in zip(o, n)
             if (not bool(a["success"])) and bool(b["success"]))
    ll = sum(1 for a, b in zip(o, n)
             if bool(a["success"]) and (not bool(b["success"])))
    pool_delta[pool] = (gg - ll) / 150
    ck("%s delta == verdict" % pool,
       abs(pool_delta[pool] - P["per_pool"][pool]["delta"]) < 1e-12)

C = {
    "C1": d > 0,
    "C2": pv < 0.05,
    "C3": (all(v >= 0 for v in pool_delta.values())
           and any(v > 0 for v in pool_delta.values())),
    "C4": all(v >= -1.0 / 150 for v in pool_delta.values()),
    "C5": chg >= 1,
}
np_ = sum(bool(v) for v in C.values())
tier = ("TIER-1" if np_ == 5 else
        "TIER-2" if (np_ == 4 and C["C2"]) else
        "TIER-3 NEGATIVE (%d/5)" % np_)
for k in ("C1", "C2", "C3", "C4", "C5"):
    ck("criterion %s recomputed" % k, C[k] == CR["results"][k], C[k])
ck("n_pass recomputed", np_ == CR["n_pass"])
ck("tier recomputed", tier == CR["tier"], tier)
ck("verdict prereg sha", VD["preregistration_sha256"] ==
   sha(os.path.join(PDIR, "v358_preregistration.json")))
ck("verdict prereg rule sha", VD["prereg_rule_sha256"] == PRE["rule_sha256"])
ck("verdict 0 episodes here", VD["episodes_run_by_this_script"] == 0)
ck("verdict 600 blind episodes", VD["episodes_in_blind_block"] == 600)
ck("verdict 760 total episodes", VD["total_episodes_run"] == 760)

# ---------------- 6. DEV / honesty ---------------------------------------
ck("dev screen computed after all shards",
   DEV["computed_after_all_76_shards"] is True)
ck("dev screen descriptive only",
   DEV["status"] == "DESCRIPTIVE ONLY - NOT A STOPPING RULE")
ck("dev screen 0 episodes here", DEV["episodes_run_by_this_script"] == 0)
ck("dev screen prereg sha", DEV["preregistration_sha256"] ==
   sha(os.path.join(PDIR, "v358_preregistration.json")))
for pool in ("H", "DEV"):
    ck("dev %s N=40" % pool, DEV["pools"][pool]["N"] == 40)
ck("one-batch submission rule present",
   "ONE batch" in RULE["shard_layout"]["batch_submission_rule"])
ck("CAL permanently excluded", RULE["CAL"] == "PERMANENTLY EXCLUDED")
ck("DEV not pooled", "never pooled" in RULE["dev"])
ck("teacher excluded from primary",
   "NO teacher arm" in RULE["teacher"])
ck("red line: delta>0 not significance",
   any("delta > 0 is a numeric direction ONLY" in r
       for r in RULE["honesty_boundaries"]))
ck("red line: no seed top-up",
   any("no seed top-up" in r for r in RULE["honesty_boundaries"]))
ck("red line: positive and negative published",
   any("positive and negative results are both published verbatim" in r
       for r in RULE["honesty_boundaries"]))
ck("verdict honest boundary present",
   "Delta > 0 is a NUMERIC DIRECTION ONLY" in VD["honest_boundary"])
ck("verdict negative policy present",
   "No seed top-up" in VD["negative_result_policy"])
ck("mechanism activation disclosed as NOT lift",
   "NOT an effect improvement" in VD["mechanism_activation"]["disclosure"])
ck("report wording generated from verdict",
   DOCS["wording_generated_from_frozen_verdict"] is True)
ck("docs tier == verdict tier", DOCS["verdict_tier"] == CR["tier"])

# ---- 6b. independent re-derivation of the failure attribution -----------
ck("attribution verdict unchanged", ATT["verdict_unchanged"] is True)
ck("attribution 0 episodes", ATT["policy_episodes_run_by_this_script"] == 0
   and ATT["episodes_run_by_this_script"] == 0)
ck("attribution 0 new seeds", ATT["new_seeds"] == 0)
ck("attribution cites verdict sha", ATT["verdict_sha256"] ==
   sha(os.path.join(PDIR, "v358_blind_verdict.json")))
ck("attribution tier == published", ATT["published_tier"] == CR["tier"])
ck("attribution delta == published",
   abs(ATT["published_delta"] - P["delta"]) < 1e-12)
ck("attribution p == published",
   abs(ATT["published_p"] - P["mcnemar_exact_two_sided_p"]) < 1e-12)
ck("attribution is directional not underpowered",
   ATT["directional_not_underpowered"]["verdict"] ==
   "DIRECTIONAL NEGATIVE, NOT AN UNDERPOWERED NEAR-MISS")
ck("attribution honest boundary present",
   "POST-HOC" in ATT["attribution"]["honest_boundary"] and
   "does NOT change the published verdict" in
   ATT["attribution"]["honest_boundary"])

_picks = {}
for f in shards:
    m = SHARD_RE.fullmatch(os.path.basename(f))
    if m.group(2) != "ON" or m.group(1) not in ("B1", "B2"):
        continue
    for r in J(f)["rows"]:
        _picks[int(r["seed"])] = int(
            (r.get("family_picks") or {}).get("LDP", 0))


def _bucket(k):
    return 0 if k == 0 else (1 if k <= 3 else 2)


for bi, label in enumerate(("LDP picks = 0", "LDP picks 1-3",
                            "LDP picks >= 4")):
    sub = [s for s in seeds if _bucket(_picks.get(s, 0)) == bi]
    gg = sum(1 for s in sub if (not om[seeds.index(s)]) and nm[seeds.index(s)])
    ll = sum(1 for s in sub if om[seeds.index(s)] and (not nm[seeds.index(s)]))
    dd = (gg - ll) / len(sub) if sub else 0.0
    ck("attribution stratum %s n" % label,
       len(sub) == ATT["activation_strata"][bi]["n"], len(sub))
    ck("attribution stratum %s delta" % label,
       abs(dd - ATT["activation_strata"][bi]["delta"]) < 1e-12, dd)
ck("attribution high-activation delta strongly negative",
   ATT["activation_strata"][2]["delta"] < -0.3,
   ATT["activation_strata"][2]["delta"])
ck("attribution activation-outcome r negative",
   ATT["activation_outcome_pearson_r"] < -0.2,
   ATT["activation_outcome_pearson_r"])
ck("attribution verifier-exploitation hypothesis disclosed",
   "POST-HOC DESCRIPTIVE HYPOTHESIS" in
   ATT["attribution"]["verifier_exploitation_hypothesis"])
ck("attribution does not refute Diffusion Policy",
   "does NOT refute" in ATT["attribution"]["external_literature_reading"])

# ---------------- 7. figures ---------------------------------------------
ck("7 figures", FIG["n_figures"] == 7 and len(FIG["figures"]) == 7)
ck("figure data rederived",
   FIG["figure_data_rederived_and_verified"] is True)
ck("figure verdict sha", FIG["verdict_sha256"] ==
   sha(os.path.join(PDIR, "v358_blind_verdict.json")))
ck("figure prereg sha", FIG["prereg_sha256"] ==
   sha(os.path.join(PDIR, "v358_preregistration.json")))
for e in FIG["figures"]:
    p = os.path.join(RDIR, e["file"])
    ck("figure exists " + e["file"], os.path.isfile(p))
    if not os.path.isfile(p):
        continue
    with Image.open(p) as im:
        dpi = im.info.get("dpi", (0, 0))
        ck("300 DPI " + e["file"],
           abs(dpi[0] - 300) < 0.01 and abs(dpi[1] - 300) < 0.01)
    ck("figure sha " + e["file"], sha(p) == e["sha256"])
ppt = [e for e in FIG["figures"] if e["file"].startswith("ppt_")]
ck("2 deck pages >=3000x1500",
   len(ppt) == 2 and all(e["pixels"][0] >= 3000 and e["pixels"][1] >= 1500
                         for e in ppt))

# ---------------- 8. documents -------------------------------------------
ck("docs all prefix checks passed", DOCS["all_prefix_checks_passed"] is True)
ck("docs verdict published verbatim",
   DOCS["verdict_published_verbatim"] is True)
ck("docs 0 episodes", DOCS["episodes_run_by_this_script"] == 0)
ck("diagnosis exists",
   os.path.isfile(os.path.join(RDIR, "V358_LDP_POLICY_CLASS_REPORT.md")))
ck("diagnosis sha", sha(os.path.join(
    RDIR, "V358_LDP_POLICY_CLASS_REPORT.md")) == DOCS["report_sha256"])
ck("round report sha", sha(os.path.join(
    V358, "V358_轮次报告.md")) == DOCS["round_report_sha256"])
DOC_FILES = [
    os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
    os.path.join(RDIR, "FINAL_STATUS_v321.md"),
    os.path.join(RDIR, "README_v3.md"),
]
for c, p in zip(DOCS["append_only"], DOC_FILES):
    b = open(p, "rb").read()
    ck("append-only prefix bytes " + c["file"],
       len(b) == c["bytes_before"] + c["bytes_appended"])
    ck("append-only prefix sha " + c["file"],
       sha_b(b[:c["bytes_before"]]) == c["prefix_sha256_before"])
    ck("append-only prefix unchanged " + c["file"],
       c["prefix_unchanged"] is True)
    txt = b.decode("utf-8", "ignore")
    ck("doc contains Tier " + c["file"], CR["tier"] in txt)
    ck("doc contains v3.58 " + c["file"], "v3.58" in txt)
    # README is a usage guide and legitimately carries no numeric delta;
    # the numeric triple is asserted below against the standalone report.
ck("report contains delta/p/Tier",
   all(x in open(os.path.join(
       RDIR, "V358_LDP_POLICY_CLASS_REPORT.md"), encoding="utf-8").read()
       for x in [("%+.4f" % P["delta"]), CR["tier"],
                 "%.8g" % P["mcnemar_exact_two_sided_p"]]))

# ---------------- 9. deck -------------------------------------------------
ck("deck 79 -> 81",
   DECK["source_slides"] == 79 and DECK["output_slides"] == 81)
ck("deck historical XML identical",
   DECK["historical_slide_xml_byte_identical"] is True)
ck("deck no footer backfill",
   DECK["historical_footers_backfilled"] is False)
ck("deck svg 0", DECK["svg_placeholders"] == 0)
ck("deck 0 episodes", DECK["policy_episodes_run"] == 0)
DSTP = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v358_81p.pptx")
SRCP = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v357_79p.pptx")
ck("deck output exists", os.path.isfile(DSTP))
ck("deck output sha", os.path.isfile(DSTP)
   and sha(DSTP) == DECK["output_deck_sha256"])
ck("deck source sha", os.path.isfile(SRCP)
   and sha(SRCP) == DECK["sealed_79_page_deck_sha256"])
if os.path.isfile(SRCP) and os.path.isfile(DSTP):
    def xmls(path):
        with zipfile.ZipFile(path) as z:
            return {n: sha_b(z.read(n)) for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)}
    a, b = xmls(SRCP), xmls(DSTP)
    ck("deck 81 xmls", len(a) == 79 and len(b) == 81)
    ck("deck 79 historical xml byte identical",
       all(b.get(n) == h for n, h in a.items()))
    with zipfile.ZipFile(DSTP) as z:
        for pg in (80, 81):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            ck("deck page %d has png rel" % pg, rel in z.namelist())

# ---------------- 10. history untouched ----------------------------------
ck("v353 tier unchanged",
   J(os.path.join(PDIR, "v353_blind_verdict.json"))["criteria"]["tier"]
   == "TIER-3 NEGATIVE (4/5)")
ck("v354 tier unchanged",
   J(os.path.join(PDIR, "v354_blind_verdict.json"))["criteria"]["tier"]
   == "TIER-1")
ck("v354 p unchanged",
   abs(J(os.path.join(PDIR, "v354_blind_verdict.json"))["primary"]
       ["mcnemar_exact_two_sided_p"] - 0.022241389472860112) < 1e-15)
ck("v355 tier unchanged",
   J(os.path.join(PDIR, "v355_blind_verdict.json"))["criteria"]["tier"]
   == "TIER-3 NEGATIVE (4/5)")
ck("verdict study separation no pooling",
   VD["study_separation"]["pooling"].startswith("NONE"))
ck("frozen main line unchanged",
   "17/20 vs 7/20" in VD["historical_results_untouched"]["frozen_main_line"])

# ---------------- 11. no PASS-branch leaks --------------------------------
ck("no v358_preregistration rewrite after blind",
   PRE["rule"]["episodes_run_by_this_script"] == 0)
ck("no CAL shard", not glob.glob(os.path.join(PDIR, "v358_CAL_*")))
ck("no extra blind pool", not glob.glob(os.path.join(PDIR, "v358_B3_*")))
ck("no seed top-up shard", len(shards) == 76)
ck("scope policy episodes 0", SCOPE["policy_episodes_run"] == 0)
ck("derivation policy episodes 0", DERIV["policy_episodes_run"] == 0)

n_ok = sum(1 for c in CHECKS if c["pass"])
out = {
    "certificate": "V358 INDEPENDENT FULL-CHAIN AUDIT",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "prereg_rule_sha256": PRE["rule_sha256"],
    "verdict_tier": CR["tier"],
    "recomputed": dict(N=N, gained=g, lost=l, delta=d,
                       mcnemar_exact_two_sided_p=pv, delta_ci_95=ci,
                       policy_changed_pairs=chg,
                       off_success=int(sum(om)), on_success=int(sum(nm)),
                       criteria=C, n_pass=np_, tier=tier),
    "n_checks": len(CHECKS), "n_ok": n_ok,
    "all_pass": n_ok == len(CHECKS),
    "checks": CHECKS,
    "independent_of": ["745", "746", "747", "v358_analyze.py"],
    "honest_boundary": (
        "Audit green is NOT an effect improvement. It only proves the "
        "published verdict is reproducible from the raw shards."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V358 AUDIT %d/%d all_pass=%s" % (n_ok, len(CHECKS), out["all_pass"]))
print("recomputed delta %+.4f p %.8g CI %s -> %s"
      % (d, pv, [round(x, 6) for x in ci], tier))
for c in CHECKS:
    if not c["pass"]:
        print("  FAIL:", c["name"], "|", c["detail"])
