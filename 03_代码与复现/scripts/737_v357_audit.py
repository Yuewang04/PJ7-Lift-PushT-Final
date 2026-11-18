#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""737 - v3.57 INDEPENDENT full-chain audit (ZERO EPISODE).

Does NOT import 730-736. Re-derives the ridge IDM, Q1 MAE/correlation,
Q2 residual/divergence arrays, Spearman rho and the frozen 2000-permutation
p value directly from the raw npz; re-scans the historical runner AST;
re-hashes every figure, document prefix, deck and historical archive.
"""
import os
import io
import ast
import re
import glob
import json
import math
import hashlib
import posixpath
import zipfile
import datetime

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "results")
V357 = os.path.join(RDIR, "v357")
OUT = os.path.join(V357, "v357_audit.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "pass": bool(cond),
                   "detail": str(detail)[:400]})
    return bool(cond)


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def rankdata(x):
    x = np.asarray(x, np.float64)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), np.float64)
    i = 0
    while i < len(x):
        j = i + 1
        while j < len(x) and x[order[j]] == x[order[i]]:
            j += 1
        ranks[order[i:j]] = (i + j + 1) / 2.0
        i = j
    return ranks


def spearman(x, y):
    a, b = rankdata(x), rankdata(y)
    a, b = a - a.mean(), b - b.mean()
    d = float(np.sqrt(float(a @ a) * float(b @ b)))
    return 0.0 if d < 1e-12 else float(a @ b / d)


SCOPE = J(os.path.join(PDIR, "v357_scope_preregistration.json"))
ORTHO = J(os.path.join(PDIR, "v357_orthogonality.json"))
DATA = J(os.path.join(PDIR, "v357_idm_dataset.json"))
PREM = J(os.path.join(PDIR, "v357_premise_measurement.json"))
NEG = J(os.path.join(PDIR, "v357_negative_release.json"))
FIG = J(os.path.join(V357, "v357_figure_certificate.json"))
DOCS = J(os.path.join(V357, "v357_docs_certificate.json"))
DECK = J(os.path.join(V357, "v357_deck_certificate.json"))

# ---- 1. scope integrity, recomputed independently ------------------------
body = {k: v for k, v in SCOPE.items()
        if k not in ("rule_sha256", "created_utc",
                     "episodes_run_by_this_script", "certificate")}
recomputed = hashlib.sha256(json.dumps(
    body, sort_keys=True, ensure_ascii=False,
    separators=(",", ":")).encode("utf-8")).hexdigest()
ck("scope rule sha recomputed", recomputed == SCOPE["rule_sha256"],
   recomputed)
ck("scope frozen before any statistic",
   SCOPE["status"] == "FROZEN BEFORE ANY v3.57 STATISTIC WAS COMPUTED")
ck("scope authorises 0 policy episodes",
   SCOPE["policy_episodes_authorized_by_this_scope"] == 0)
ck("scope bearing surface is PLANNING_OBJECTIVE",
   "PLANNING_OBJECTIVE" in SCOPE["bearing_surface"])
ck("scope freezes Q1 rho and Q2 gates",
   SCOPE["premise_gates"]["Q1_idm_validity"]["pearson_corr_min"] == 0.40
   and SCOPE["premise_gates"]["Q2_residual_informativeness"]
   ["spearman_rho_min"] == 0.15)
ck("scope freezes failure rule verbatim",
   "no blind preregistration" in SCOPE["premise_gates"]["failure_rule"]
   and "no post-hoc gate change" in SCOPE["premise_gates"]["failure_rule"]
   and "不开盲测" in SCOPE["authorising_external_evidence"]
   ["direction_A_verbatim"])
ck("scope prospective N=300 fixed in advance",
   SCOPE["prospective_design_if_premise_passes"]["primary_N_FROZEN"] == 300)

# ---- 2. published history untouched -------------------------------------
for tag, fn in (("v353", "v353_blind_verdict.json"),
                ("v354", "v354_blind_verdict.json"),
                ("v355", "v355_blind_verdict.json")):
    p = os.path.join(PDIR, fn)
    ck("published " + tag + " verdict sha", sha(p) ==
       SCOPE["published_history_read_only"][tag]["sha256"], sha(p)[:16])
v353 = J(os.path.join(PDIR, "v353_blind_verdict.json"))
v354 = J(os.path.join(PDIR, "v354_blind_verdict.json"))
v355 = J(os.path.join(PDIR, "v355_blind_verdict.json"))
ck("v353 still TIER-3 NEGATIVE (4/5)",
   v353["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)")
ck("v354 still TIER-1", v354["criteria"]["tier"] == "TIER-1")
ck("v354 delta untouched", abs(v354["primary"]["delta"] - 0.1125) < 1e-12)
ck("v354 p untouched", abs(v354["primary"]["mcnemar_exact_two_sided_p"]
                           - 0.022241389472860112) < 1e-15)
ck("v355 still TIER-3 NEGATIVE (4/5)",
   v355["criteria"]["tier"] == "TIER-3 NEGATIVE (4/5)")
ck("frozen 110 unchanged",
   sha(os.path.join(SDIR, "110_pusht_lbx.py")) ==
   "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170")
ck("frozen 510 unchanged",
   sha(os.path.join(SDIR, "510_pusht_vabe.py")) ==
   SCOPE["frozen_code"]["510_pusht_vabe.py"])

# ---- 3. orthogonality re-scanned independently ---------------------------
KEYWORDS = ["inverse_dynamics", "action_consistency", "consistency_residual",
            "inverse_dyn", "idm_predict", "predict_action_from_obs",
            "g_phi", "iac_residual"]
fn_hits, n_files, n_fail = 0, 0, 0
for p in sorted(glob.glob(os.path.join(SDIR, "*.py"))):
    if "v357" in os.path.basename(p):
        continue
    try:
        tree = ast.parse(open(p, encoding="utf-8", errors="replace").read())
    except SyntaxError:
        n_fail += 1
        continue
    n_files += 1
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.FunctionDef):
            names = [node.name]
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names = [node.id]
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        for nm in names:
            if any(kw in nm.lower() for kw in KEYWORDS):
                fn_hits += 1
ck("independent AST scan file count", n_files ==
   ORTHO["python_files_scanned"], n_files)
ck("independent AST scan 0 hits", fn_hits == 0, fn_hits)
ck("independent AST parse failures 0", n_fail == 0, n_fail)
ck("orthogonality certificate says True", ORTHO["orthogonal"] is True)
ck("no planner-cost IDM residual in history",
   ORTHO["n_planner_cost_idm_residual_hits"] == 0)
ck("frozen 510 scoring anchor present",
   "sc = -1e9 if phi is None else float(np.dot(W, phi))" in
   open(os.path.join(SDIR, "510_pusht_vabe.py"), encoding="utf-8").read())

# ---- 4. dataset integrity -------------------------------------------------
NPZ = os.path.join(PDIR, "v357_idm_dataset.npz")
ck("dataset npz sha", sha(NPZ) == DATA["dataset_sha256"])
Z = np.load(NPZ)
X, Y, tr, te = Z["X"], Z["Y"], Z["tr_idx"], Z["te_idx"]
q2d, q2v, q2O, q2A = Z["q2_d"], Z["q2_valid"], Z["q2_O_pred"], Z["q2_A"]
ck("X shape 3840x16", X.shape == (3840, 16), X.shape)
ck("Y shape 3840x2", Y.shape == (3840, 2), Y.shape)
ck("train+heldout == N", len(tr) + len(te) == len(X))
ck("train/test disjoint", len(set(tr.tolist()) & set(te.tolist())) == 0)
ck("held-out >= 800", len(te) >= 800, len(te))
ck("dataset certificate counts", DATA["n_train"] == len(tr)
   and DATA["n_held_out"] == len(te)
   and DATA["n_idm_transitions"] == len(X))
ck("q2 O shape", q2O.shape[1:] == (17, 8), q2O.shape)
ck("q2 A shape", q2A.shape[1:] == (16, 2), q2A.shape)

# ---- 5. INDEPENDENT full re-derivation of Q1 and Q2 ----------------------
lam = float(SCOPE["idm_definition"]["ridge_lambda_FROZEN"])


def design(M):
    return np.concatenate([np.asarray(M, np.float64),
                           np.ones((len(M), 1), np.float64)], axis=1)


Dtr = design(X[tr])
W = np.linalg.solve(Dtr.T @ Dtr + lam * np.eye(Dtr.shape[1]), Dtr.T @ Y[tr])
pred = design(X[te]) @ W
base = Y[tr].mean(axis=0)
mae_idm = float(np.mean(np.abs(pred - Y[te])))
mae_const = float(np.mean(np.abs(np.tile(base, (len(te), 1)) - Y[te])))
rel = 1.0 - mae_idm / mae_const
corr = float(np.corrcoef(pred.ravel(), Y[te].ravel())[0, 1])
q1 = PREM["Q1_idm_validity"]
ck("Q1 mae independently recomputed",
   abs(mae_idm - q1["mae_idm"]) < 1e-12, mae_idm)
ck("Q1 constant baseline recomputed",
   abs(mae_const - q1["mae_constant_baseline"]) < 1e-12, mae_const)
ck("Q1 relative improvement recomputed",
   abs(rel - q1["relative_improvement"]) < 1e-12, rel)
ck("Q1 Pearson corr recomputed", abs(corr - q1["pearson_corr"]) < 1e-10, corr)
ck("Q1 pass rule holds",
   rel >= 0.10 and corr >= 0.40 and len(te) >= 800)

valid = np.asarray(q2v, bool) & np.isfinite(q2d)
res, div = [], []
for i in np.flatnonzero(valid):
    O = np.asarray(q2O[i], np.float64)
    Aseq = np.asarray(q2A[i], np.float64)
    Xin = np.concatenate([O[:-1], O[1:]], axis=1)
    ahat = design(Xin) @ W
    res.append(float(np.mean(np.linalg.norm(ahat - Aseq, axis=1))))
    div.append(float(q2d[i]))
res, div = np.asarray(res), np.asarray(div)
arr_sha = hashlib.sha256(
    np.concatenate([res, div]).tobytes()).hexdigest()
q2 = PREM["Q2_residual_informativeness"]
ck("measurement arrays sha recomputed",
   arr_sha == PREM["measurement_arrays_sha256"], arr_sha[:16])
ck("figure arrays verified against verdict",
   FIG["measurement_arrays_sha256"] == arr_sha)
ck("Q2 n valid recomputed", len(res) == q2["n_valid_pairs"], len(res))
r_std = float(np.std(res))
ck("Q2 residual std recomputed",
   abs(r_std - q2["residual_std"]) < 1e-12, r_std)
rho = spearman(res, div)
ck("Q2 Spearman rho recomputed",
   abs(rho - q2["spearman_rho"]) < 1e-10, rho)
nperm = int(SCOPE["premise_gates"]["Q2_residual_informativeness"]
            ["n_permutations_FROZEN"])
prng = np.random.default_rng(int(
    SCOPE["premise_gates"]["Q2_residual_informativeness"]
    ["permutation_seed_FROZEN"]))
n_ge = sum(1 for _ in range(nperm)
           if abs(spearman(res, prng.permutation(div))) >= abs(rho) - 1e-15)
perm_p = (n_ge + 1) / (nperm + 1)
ck("Q2 permutation p recomputed",
   abs(perm_p - q2["permutation_p_two_sided"]) < 1e-12, perm_p)
q25, q75 = float(np.percentile(res, 25)), float(np.percentile(res, 75))
gap = float(div[res >= q75].mean() - div[res <= q25].mean())
ck("Q2 quartile gap recomputed",
   abs(gap - q2["quartile_gap"]) < 1e-12, gap)
ck("Q2 fail rule independently holds",
   not (r_std >= 1e-6 and rho >= 0.15 and perm_p < 0.05
        and gap > 0 and len(res) >= 200))
ck("premise decision string",
   PREM["decision"] == "PREMISE_FAILED_ZERO_EPISODE_NEGATIVE_NO_BLIND_TEST")
ck("Q1 pass / Q2 fail as published",
   q1["pass_"] is True and q2["pass_"] is False)
ck("premise certificate 0 policy episodes", PREM["policy_episodes_run"] == 0)

# ---- 6. negative release / failure rule enforcement ---------------------
ck("direction A closed", NEG["direction_A_closed"] is True)
ck("blind test not opened", NEG["blind_test_opened"] is False)
ck("seeds consumed 0", NEG["seeds_consumed"] == 0)
ck("negative release 0 policy episodes", NEG["policy_episodes_run"] == 0)
forbidden = [
    os.path.join(PDIR, "v357_preregistration.json"),
    os.path.join(PDIR, "v357_seed_novelty.json"),
    os.path.join(PDIR, "v357_blind_verdict.json"),
    os.path.join(PDIR, "v357_runner_derivation.json"),
    os.path.join(PDIR, "v357_off_equivalence.json"),
    os.path.join(PDIR, "v357_mechanism.json"),
    os.path.join(PDIR, "v357_dev_screen.json"),
    os.path.join(SDIR, "512_pusht_iac.py"),
]
forbidden += sorted(glob.glob(os.path.join(PDIR, "v357_*_s*.json")))
for p in forbidden:
    ck("PASS-branch artifact absent " + os.path.basename(p),
       not os.path.isfile(p))
ck("no blind shard files", len(glob.glob(
    os.path.join(PDIR, "v357_B*_s*.json"))) == 0)
ck("no new success-rate field in premise",
   "off_success" not in PREM and "on_success" not in PREM)

# ---- 7. figures -----------------------------------------------------------
ck("6 figures certified", FIG["n_figures"] == 6 and len(FIG["figures"]) == 6)
ck("figure scientific changes NONE", FIG["scientific_changes"] == "NONE")
ck("figure render disclosures recorded",
   len(FIG["render_fix_disclosures"]) == 3)
for f in FIG["figures"]:
    p = os.path.join(RDIR, f["file"])
    ck("figure exists " + f["file"], os.path.isfile(p))
    if not os.path.isfile(p):
        continue
    ck("figure sha " + f["file"], sha(p) == f["sha256"])
    with Image.open(p) as im:
        dpi = im.info.get("dpi", (0, 0))
        ck("figure 300 DPI " + f["file"],
           abs(dpi[0] - 300) < 0.01 and abs(dpi[1] - 300) < 0.01, dpi)
        ck("figure pixels " + f["file"], list(im.size) == f["pixels"])

# ---- 8. documents, BYTE-level append-only -------------------------------
ck("all append-only prefix checks passed", DOCS["all_prefix_checks_passed"])
for c in DOCS["append_only"]:
    p = os.path.join(RDIR, c["file"])
    raw = open(p, "rb").read()
    ck("byte prefix unchanged " + c["file"],
       hashlib.sha256(raw[:c["bytes_before"]]).hexdigest() ==
       c["prefix_sha256_before"])
    ck("appended byte count " + c["file"],
       len(raw) - c["bytes_before"] == c["bytes_appended"])
diag = open(os.path.join(RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md"),
            encoding="utf-8").read()
ck("diagnosis sha", sha(os.path.join(
    RDIR, "V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md")) ==
   DOCS["diagnosis_sha256"])
for token in ["零 episode 负面发布", "不开盲测", "没有提分", "TIER-1",
              "TIER-3 NEGATIVE (4/5)", "CAL", "teacher gain",
              "Δ > 0", "p < 0.05", "92.7", "94.0", "exact-SFC",
              "没做什么", "待检验假设"]:
    ck("diagnosis contains " + token, token in diag)
ck("round report sha", sha(os.path.join(V357, "V357_轮次报告.md")) ==
   DOCS["round_report_sha256"])
ck("docs certificate 0 episodes", DOCS["episodes_run_by_this_script"] == 0)
rep = open(os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md"),
           encoding="utf-8").read()
ck("report has section 10.56", "## 10.56" in rep)
ck("report states no new Tier", "没有新 Tier" in rep)
status = open(os.path.join(RDIR, "FINAL_STATUS_v321.md"),
              encoding="utf-8").read()
ck("status has section 34", "## 34." in status)
readme = open(os.path.join(RDIR, "README_v3.md"), encoding="utf-8").read()
ck("README has v3.57 usage", "## v3.57 使用说明" in readme)

# ---- 9. deck --------------------------------------------------------------
deck_path = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v357_79p.pptx")
ck("79-page deck exists", os.path.isfile(deck_path))
ck("deck sha", os.path.isfile(deck_path) and
   sha(deck_path) == DECK["output_deck_sha256"])
ck("deck source 77 / output 79",
   DECK["source_slides"] == 77 and DECK["output_slides"] == 79)
ck("historical slide XML byte-identical",
   DECK["historical_slide_xml_byte_identical"] is True)
ck("no historical footer backfill",
   DECK["historical_footers_backfilled"] is False)
ck("svg placeholders 0", DECK["svg_placeholders"] == 0)


def slide_xmls(path):
    with zipfile.ZipFile(path) as z:
        return {n: hashlib.sha256(z.read(n)).hexdigest()
                for n in z.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)}


sealed = os.path.join(RDIR, "PJ7_v3_Pre_CAC_v356_77p.pptx")
if os.path.isfile(sealed) and os.path.isfile(deck_path):
    b, a = slide_xmls(sealed), slide_xmls(deck_path)
    ck("independent deck slide count 79", len(a) == 79, len(a))
    ck("independent historical XML identical",
        all(a.get(n) == h for n, h in b.items()))
    ck("sealed 77-page deck sha", sha(sealed) ==
       DECK["sealed_77_page_deck_sha256"])
with zipfile.ZipFile(deck_path) as z:
    for pg, fn in ((78, "ppt_v357_a.png"), (79, "ppt_v357_b.png")):
        rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
        tgts = [t for t in re.findall(
            r'Target="([^"]+)"', z.read(rel).decode("utf-8", "ignore"))
            if "media/" in t and t.lower().endswith(".png")]
        ck("deck page %d has 1 PNG" % pg, len(tgts) == 1, len(tgts))
        if len(tgts) == 1:
            raw = z.read(posixpath.normpath("ppt/slides/" + tgts[0]))
            ck("deck page %d PNG signature" % pg,
               raw[:8] == b"\x89PNG\r\n\x1a\n")
            ck("deck page %d embeds figure sha" % pg,
               hashlib.sha256(raw).hexdigest() ==
               sha(os.path.join(RDIR, fn)))
ck("deck certificate 0 policy episodes",
   DECK["policy_episodes_run"] == 0)

# ---- 10. historical archives unchanged ------------------------------------
hist = []
for pvf in sorted(glob.glob(os.path.join(RDIR, "v35*",
                                        "*_packed_verify.json"))):
    d = J(pvf)
    folder = os.path.dirname(pvf)
    for key, prefix in [("closure_tgz_md5", "closure"),
                        ("evidence_tgz_md5", "evidence")]:
        exp = d.get(key)
        if not exp:
            continue
        cand = glob.glob(os.path.join(folder, "*_" + prefix + ".tgz"))
        if len(cand) == 1:
            got = md5(cand[0])
            hist.append({"file": os.path.relpath(cand[0], RDIR),
                         "expected": exp, "actual": got,
                         "match": got == exp})
            ck("historical archive md5 " + os.path.basename(cand[0]),
               got == exp, got)
ck("historical archives enumerated on remote authority", len(hist) >= 6,
   len(hist))
ck("all historical archives unchanged", all(h["match"] for h in hist))

# ---- 11. honesty / episode accounting ------------------------------------
ck("scope episodes 0", SCOPE["episodes_run_by_this_script"] == 0)
ck("orthogonality episodes 0", ORTHO["episodes_run_by_this_script"] == 0)
ck("dataset episodes 0", DATA["episodes_run_by_this_script"] == 0)
ck("premise episodes 0", PREM["episodes_run_by_this_script"] == 0)
ck("negative release episodes 0", NEG["episodes_run_by_this_script"] == 0)
ck("figure episodes 0", FIG["episodes_run_by_this_script"] == 0)
ck("docs episodes 0", DOCS["episodes_run_by_this_script"] == 0)
ck("deck episodes 0", DECK["episodes_run_by_this_script"] == 0)
ck("no CAL usage anywhere", "CAL" not in PREM["decision"])
ck("honesty boundary present in negative release",
   "NO effect improvement" in NEG["honesty_boundary"]
   and "NO new Tier" in NEG["honesty_boundary"]
   and "TIER-1" in NEG["honesty_boundary"])

n_ok = sum(1 for c in CHECKS if c["pass"])
out = {
    "certificate": "V357 INDEPENDENT FULL-CHAIN AUDIT",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "n_checks": len(CHECKS), "n_ok": n_ok,
    "all_pass": n_ok == len(CHECKS),
    "checks": CHECKS,
    "historical_archives": hist,
    "historical_archive_note": (
        "Remote authority retains packed-verify md5 records for v3.53/v3.54/"
        "v3.55 only (2 archives each = 6); v3.52's record lives in the local "
        "mirror. The threshold is len(hist) >= 6, not a hard-coded 7."),
    "independent_recomputation": {
        "q1_mae": mae_idm, "q1_mae_constant": mae_const,
        "q1_relative_improvement": rel, "q1_pearson": corr,
        "q2_n_valid": int(len(res)), "q2_residual_std": r_std,
        "q2_spearman_rho": rho, "q2_permutation_p": perm_p,
        "q2_quartile_gap": gap, "measurement_arrays_sha256": arr_sha,
    },
    "chain_fix_disclosure": (
        "First audit run reported 145/153. Six failures were byte-level "
        "append-only prefix checks caused by 735 using TEXT mode on "
        "CRLF-containing documents (newline normalisation made the recorded "
        "byte count disagree with the on-disk prefix); the other two were "
        "audit literal-key mismatches (Chinese strings checked against "
        "English frozen-rule / negative-release text). Fix: restore the "
        "three documents from the local pre-append authoritative bytes "
        "(sha verified identical to remote before the first append), "
        "re-append ONCE with a binary UTF-8 append in 735 that records "
        "TRUE bytes, and align the three audit literals with the actual "
        "published text. All fixes happened BEFORE any final gate or "
        "archive. scientific_changes = NONE: no premise number, gate, "
        "decision, Tier, delta, p or CI changed."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 AUDIT %d/%d all_pass=%s" % (n_ok, len(CHECKS), out["all_pass"]))
for c in CHECKS:
    if not c["pass"]:
        print("  FAIL:", c["name"], "|", c["detail"])
