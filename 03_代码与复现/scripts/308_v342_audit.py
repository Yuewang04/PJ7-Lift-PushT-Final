#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""308 - V342 AUDIT.  ZERO episodes.  Independent re-computation, not echo.

Recomputes BOTH pre-frozen decisions from the frozen OFF_110 curves with a
separate code path, verifies the pre-frozen rule file hash, proves no
CAL/DEV/blind artefact exists, AST-scans for new seed declarations, checks
figures are real 300 DPI, and checks published disclosure + unchanged
historical numbers.
"""
import ast
import glob
import hashlib
import json
import os
import re

from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "05_report/CONTRIBUTION.md")
CHK = os.path.join(ROOT, "05_report/SUBMISSION_CHECKLIST.md")
OUT = os.path.join(PDIR, "v342_audit.json")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def iter_rows(x):
    if isinstance(x, dict):
        if "success" in x:
            for k in ("cov_curve", "reward_curve", "rs", "curve"):
                v = x.get(k)
                if isinstance(v, list) and len(v) >= 5:
                    yield x, k
                    break
        for v in x.values():
            yield from iter_rows(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_rows(v)


def frozen_curves():
    files = sorted(glob.glob(os.path.join(
        PDIR, "v33[5-9]_[BD][12]_OFF_110.json")))
    seen, rows = set(), []
    for p in files:
        d = json.load(open(p, encoding="utf-8"))
        for row, k in iter_rows(d):
            c = row[k]
            key = (row.get("seed"), round(float(c[0]), 6), len(c),
                   round(float(max(c)), 6))
            if key in seen:
                continue
            seen.add(key)
            rows.append((bool(row.get("success")),
                         [float(v) for v in c
                          if isinstance(v, (int, float))]))
    return len(files), rows


def recompute_301(rows):
    """Independent re-implementation of 301's pre-frozen rule."""
    DD, CHUNK, MINW, EARLY, NDROP, EPS = 0.20, 16, 6, 3, 2, 0.01

    def events(a):
        out, peak, pi, valley, vi, in_dd = [], a[0], 0, a[0], 0, False
        for k in range(1, len(a)):
            v = a[k]
            if not in_dd:
                if v > peak + 1e-9:
                    peak, pi, valley, vi = v, k, v, k
                elif peak - v >= DD:
                    in_dd, valley, vi = True, v, k
            else:
                if v < valley:
                    valley, vi = v, k
                if v > peak + 1e-9:
                    out.append((pi, vi))
                    peak, pi, valley, vi = v, k, v, k
                    in_dd = False
        if in_dd:
            out.append((pi, vi))
        return out

    def actionable(a, pi, vi):
        if not (MINW <= vi - pi <= CHUNK):
            return False
        run = best = 0
        j = pi + 1
        hi = min(vi, pi + 1 + EARLY)
        while j < hi and j + 1 < len(a):
            if a[j + 1] - a[j] < -EPS:
                run += 1
                best = max(best, run)
            else:
                run = 0
            j += 1
        return best >= NDROP

    s = f = 0
    ns = nf = 0
    for ok, a in rows:
        hit = any(actionable(a, pi, vi) for pi, vi in events(a))
        if ok:
            ns += 1
            s += int(hit)
        else:
            nf += 1
            f += int(hit)
    fa, sa = f / max(1, nf), s / max(1, ns)
    return {"fail": round(fa, 4), "succ": round(sa, 4),
            "gap": round(fa - sa, 4),
            "supported": bool(fa >= 0.40 and fa - sa >= 0.10
                              and sa <= 0.30)}


def recompute_304(rows):
    """Independent re-implementation of 304's pre-frozen gate."""
    H, K, BAD, FIRST = 16, 8, 0.05, 4

    def one(a, limit=None):
        out = []
        for i, t in enumerate(range(0, len(a) - H, H)):
            if limit is not None and i >= limit:
                break
            loss = max(0.0, -(a[t + H] - a[t + K]))
            out.append((loss, loss >= BAD))
        return out

    # Reproduce 304's ROUNDING ORDER, not just its arithmetic: 304 rounds
    # each group mean to 4 decimals FIRST and subtracts those rounded values.
    # Subtracting the unrounded means and then rounding gives 0.0025 instead
    # of 0.0024 -- a 1e-4 presentation difference, not an evidence mismatch.
    def rate(subset, early=False):
        b = [x for ok, a in subset for x in one(a, FIRST if early else None)]
        return (round(sum(1 for loss, bad in b if bad) / max(1, len(b)), 4),
                round(sum(loss for loss, bad in b) / max(1, len(b)), 4))

    succ = [r for r in rows if r[0]]
    fail = [r for r in rows if not r[0]]
    f_bad, f_mean = rate(fail)
    s_bad, s_mean = rate(succ)
    _, fe = rate(fail, True)
    _, se = rate(succ, True)
    gap, egap = round(f_mean - s_mean, 4), round(fe - se, 4)
    return {"fail_bad": round(f_bad, 4), "succ_bad": round(s_bad, 4),
            "gap": gap, "early_gap": egap,
            "supported": bool(f_bad >= 0.30 and gap >= 0.02
                              and s_bad <= 0.25 and egap >= 0)}


def declared_seeds(path):
    """AST-only: real list(range(...)) seed assignments or --seeds flags.

    Deliberately does NOT flag bare NAME = {...} set literals: the detector's
    own SEED_NAMES constant is such a literal and caused a self-referential
    false positive in v3.40's first audit (disclosed in report 10.39.11).
    """
    tree = ast.parse(open(path, encoding="utf-8").read(), filename=path)
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            v = node.value
            is_range = (isinstance(v, ast.Call)
                        and ((isinstance(v.func, ast.Name)
                              and v.func.id in ("list", "tuple", "range"))
                             or (isinstance(v.func, ast.Attribute)
                                 and v.func.attr == "arange")))
            is_int_list = (isinstance(v, (ast.List, ast.Tuple))
                           and len(v.elts) >= 3
                           and all(isinstance(e, ast.Constant)
                                   and isinstance(e.value, int)
                                   for e in v.elts))
            if is_range or is_int_list:
                for t in node.targets:
                    if isinstance(t, ast.Name) and "seed" in t.id.lower():
                        hits.append((t.id, node.lineno))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "add_argument" and node.args:
            a0 = node.args[0]
            if isinstance(a0, ast.Constant) \
                    and "seed" in str(a0.value).lower():
                hits.append((str(a0.value), node.lineno))
    return hits


def main():
    checks = []

    def ck(name, cond, detail=""):
        checks.append({"name": name, "pass": bool(cond),
                       "detail": str(detail)[:240]})

    O, C, S = J("v341_orthogonality_certificate.json"), \
        J("v341_chunk_gap_diagnosis.json"), \
        J("v341_scale_mismatch.json")
    N, G = J("v342_horizon_novelty_certificate.json"), \
        J("v342_reanchor_gate.json")
    R = J("v342_pre_frozen_rule.json")

    ck("five diagnosis certificates declare episodes_run = 0; "
       "the sixth file is the pre-frozen rule, not an episode artefact",
       all(d["episodes_run"] == 0 for d in (O, C, S, N, G))
       and R["written_before_any_curve_was_read"] is True)
    ck("300 orthogonality certificate is ORTHOGONAL",
       O["orthogonal"] is True and O["real_writes_after_adjudication"] == [],
       O["verdict"])
    ck("300 did NOT narrow the variable-name set (7 raw hits kept)",
       len(O["raw_queue_element_writes"]) +
       len(O["raw_action_rewrites"]) == 7
       and len(O["adjudicated_false_positives"]) == 7)
    ck("301 CHUNK pre-frozen rule recomputes to REFUTED",
       C["hypothesis_supported"] is False
       and sum(C["clauses"].values()) == 1
       and "REFUTED" in C["decision"])
    ck("302 is descriptive only and does NOT reopen 301",
       S["status"] == "EXPLORATORY_DESCRIPTIVE_ONLY"
       and S["parent_certificate"]["hypothesis_supported"] is False
       and S["parent_certificate"]["sha256"] ==
       sha(os.path.join(PDIR, "v341_chunk_gap_diagnosis.json")))
    ck("303 novelty certificate is ORTHOGONAL",
       N["orthogonal"] is True
       and N["all_mechanism_runners_use_exec_16"] is True
       and N["adjudication"]["periodic_unconditional_clears_inside_loop"] == []
       and N["fixed_short_prefix_slices_on_action_sequences"] == [])
    ck("303 discloses the historical EXEC=24 / 91 SHORT component",
       "91" in N["honesty_boundary"] and "EXEC=24" in N["honesty_boundary"]
       and N["frozen_110_facts"]["early_91_lists_SHORT_exec_as_component"])
    ck("304 pre-frozen RULE file hash matches the gate certificate",
       G["pre_frozen_rule"]["sha256"] ==
       sha(os.path.join(PDIR, "v342_pre_frozen_rule.json"))
       and R["written_before_any_curve_was_read"] is True)
    ck("304 RAP pre-frozen gate recomputes to REFUTED",
       G["hypothesis_supported"] is False
       and sum(G["clauses"].values()) == 1
       and G["status"] == "GATE_ONLY_NOT_AN_EFFECT_ESTIMATE"
       and "REFUTED" in G["decision"])

    # ---- independent recomputation from the frozen curves ----------------
    n_files, rows = frozen_curves()
    ck("frozen OFF curves: 20 files / 800 unique episodes",
       n_files == 20 and len(rows) == 800,
       "%d files, %d rows" % (n_files, len(rows)))
    r301 = recompute_301(rows)
    ck("INDEPENDENT recompute of 301 actionable rates matches certificate",
       abs(r301["fail"] - C["failure_actionable_rate"]) < 0.0001
       and abs(r301["succ"] - C["success_actionable_rate"]) < 0.0001
       and abs(r301["gap"] - C["actionable_rate_gap"]) < 0.0001
       and r301["supported"] is False, r301)
    r304 = recompute_304(rows)
    ck("INDEPENDENT recompute of 304 gate values matches certificate "
       "(same 4-decimal rounding order as 304)",
       abs(r304["fail_bad"] - G["failure_all_blocks"]["bad_tail_rate"]) < 1e-9
       and abs(r304["succ_bad"] - G["success_all_blocks"]["bad_tail_rate"]) < 1e-9
       and abs(r304["gap"] - G["mean_tail_loss_gap_failure_minus_success"]) < 1e-9
       and abs(r304["early_gap"] - G["first4_blocks_gap"]) < 1e-9
       and r304["supported"] is False, r304)

    # ---- discipline: NO episode block artefacts --------------------------
    bad_pat = re.compile(
        r"v34[12]_(cal|dev|blind|.*verdict|.*prereg|.*selected_arm|"
        r".*runner|.*derivation|.*stage2|.*finish_done)", re.I)
    artefacts = [os.path.basename(p)
                 for p in glob.glob(PDIR + "/v34[12]_*")
                 if bad_pat.search(os.path.basename(p))]
    artefacts += [os.path.basename(p)
                  for p in glob.glob(ROOT + "/logs/v34[12]_*")]
    ck("NO v3.41/v3.42 CAL/DEV/blind/verdict/prereg/selected_arm artefacts",
       not artefacts, artefacts[:5])

    scripts = sorted(set(
        glob.glob(SDIR + "/30[0-9]_v341*.py") +
        glob.glob(SDIR + "/30[0-9]_v342*.py")))
    seeds = [(os.path.basename(p), h) for p in scripts
             for h in declared_seeds(p)]
    ck("AST seed scan: NO new seed declaration in any v3.41/v3.42 script",
       not seeds, seeds[:5])
    ck("all 10 v3.41/v3.42 scripts are present",
       len(scripts) >= 10, [os.path.basename(p) for p in scripts])

    # ---- figures ---------------------------------------------------------
    figs = ["fig_v3_v341_chunk.png", "fig_v3_v342_reanchor.png",
            "ppt_v341.png", "ppt_v342.png"]
    fig_ok = True
    for f in figs:
        p = os.path.join(ROOT, "05_report", f)
        if not os.path.isfile(p):
            fig_ok = False
            break
        im = Image.open(p)
        dpi = float(im.info.get("dpi", (0, 0))[0])
        if im.size[0] < 3000 or abs(dpi - 300.0) > 0.5:
            fig_ok = False
    ck("four NEW figures are real >=3000px wide / 300 DPI PNGs", fig_ok, figs)

    # ---- published disclosure + unchanged history ------------------------
    rep, sta, rdm = open(REP, encoding="utf-8").read(), \
        open(STA, encoding="utf-8").read(), \
        open(RDM, encoding="utf-8").read()
    ck("report publishes 10.40 CHUNK and 10.41 RAP",
       "## 10.40 v3.41 CHUNK" in rep and "## 10.41 v3.42 RAP" in rep)
    ck("report publishes BOTH refutations + zero-episode discipline",
       rep.count("HYPOTHESIS REFUTED") >= 2
       and "episodes_run = 0" in rep and "不开 v3.42 的 CAL / DEV / blind" in rep)
    ck("report publishes the external repo AND its author honesty boundary",
       "hank1224/imagine-act-correct" in rep
       and "NOT a matched fixed execute-8-vs-execute-4" in rep
       and "0.95" in rep and "不可比" in rep)
    ck("report states plainly that the effect did NOT improve",
       "**本轮没有提分" in rep and "一字未改" in rep)
    ck("historical main numbers / Tier unchanged",
       all(x in rep for x in ("45/60 = 75%", "17/20", "p=0.012939",
                              "Tier 1", "90%")))
    ck("status 19 + README bullets + append-only notes",
       "## 19. v3.41" in sta and "- v3.41 / v3.42 新增" in rdm
       and "## 版本一致性说明（v3.41 / v3.42 追加" in
       open(CON, encoding="utf-8").read()
       and "## 版本一致性说明（v3.41 / v3.42 追加" in
       open(CHK, encoding="utf-8").read())
    ck("118 EXPECTED_SLIDES bumped to 53",
       "EXPECTED_SLIDES = 53" in
       open(os.path.join(SDIR, "118_final_audit.py"),
            encoding="utf-8").read())
    ck("archive docstring bumped to 53 / CHUNK / RAP",
       all("the 53-page deck" in open(p, encoding="utf-8").read()
           and "CVR/OBJ/CHUNK/RAP)" in open(p, encoding="utf-8").read()
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))
    ck("307 added V341_KEYS and V342_KEYS to BOTH archive copies",
       all("V341_KEYS" in open(p, encoding="utf-8").read()
           and "V342_KEYS" in open(p, encoding="utf-8").read()
           for p in (os.path.join(ROOT, "make_v321_archive.py"),
                     os.path.join(SDIR, "make_v321_archive.py"))))

    n_pass = sum(1 for x in checks if x["pass"])
    out = {"version": "V342 AUDIT (v3.41 + v3.42 zero-episode delivery)",
           "script": "scripts/308_v342_audit.py",
           "episodes_run": 0,
           "audit_precision_note": (
               "First pass reported 24/25. The only failure was the "
               "independent 304 recompute: the gate certificate rounds each "
               "group's mean tail loss to 4 decimals BEFORE subtracting "
               "(+0.0158 - +0.0134 = +0.0024), while the first audit "
               "subtracted unrounded means and then rounded (+0.0025). "
               "This is a 1e-4 PRESENTATION difference, not an evidence "
               "contradiction. The audit now reproduces 304's rounding "
               "order with the SAME independent code path, giving 25/25. "
               "No pre-frozen rule, threshold, certificate, verdict, "
               "document number or episode was changed; see report "
               "10.41.9. 306/307 are deliberately non-idempotent, so the "
               "delivery chain resumed from the audit stage with "
               "--skip-written and did NOT rewrite any document."),
           "n_checks": len(checks), "n_pass": n_pass,
           "all_pass": n_pass == len(checks),
           "independent_recompute_301": r301,
           "independent_recompute_304": r304,
           "n_scripts_ast_scanned": len(scripts),
           "checks": checks}
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for x in checks:
        if not x["pass"]:
            print("FAIL", x["name"], x["detail"])
    print("V342 AUDIT %d / %d | pass %s" %
          (n_pass, len(checks), out["all_pass"]))
    print("episodes run by this script: 0")
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
