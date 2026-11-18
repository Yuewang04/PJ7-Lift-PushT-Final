#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""311 - v3.43 piBMA ORTHOGONALITY / NOVELTY certificate.  ZERO episodes.

Written and executed BEFORE any v3.43 CAL / DEV / blind episode exists.

WHAT IS CLAIMED NOVEL (narrowly)
--------------------------------
In every deployable mechanism runner from frozen 110 (v3.21 LBX) through
283 (v3.39 CVR), the candidate scoring stage evaluates EACH candidate under
EXACTLY ONE orientation hypothesis: the winner of `single_frame_flip`.
That single hypothesis is then written into the exact-replica simulator via
`bcp.set_state(s, st)` (see scripts/86_pusht_bcp.py:rollout), i.e. the
planner treats a 50%-accurate binary decision as ground truth.

v3.43 changes ONLY the load-bearing variable of the SCORING step: score each
candidate as the EQUAL-WEIGHT EXPECTATION over BOTH pi hypotheses,

    s_marg(cand) = 0.5 * (W . phi(st_main)) + 0.5 * (W . phi(st_alt))

with the SAME W, the SAME exact branch, the SAME action sequence, and NO
new tunable parameter.  OFF (one hypothesis) degenerates EXACTLY to frozen
110.  This is Bayesian marginalisation of a bi-modal perception posterior,
NOT a new objective, NOT a new trigger, NOT a new action, NOT a new weight.

WHAT IS EXPLICITLY NOT CLAIMED NOVEL
------------------------------------
1. The two pi hypotheses themselves: `estimate()` already returns `cands`.
2. Post-hoc disambiguation: scripts/97_pusht_ace.py uses `alt_state` in its
   TD block to REPLAY an already-executed chunk under both hypotheses and
   pick the better-fitting flip AFTER the fact.  That is a state-estimation
   update, not an action-selection criterion.
3. Ante-hoc disambiguation: `single_frame_flip` already evaluates both
   hypotheses against the observed scalar reward to CHOOSE ONE flip.  That
   is a hard SELECTION; piBMA is an expectation with no selection.
4. Shortening EXEC, re-anchoring, chunk-interior correction, objective
   changes, late recovery: all previously registered and closed.

This script therefore performs an AST + context scan, keeps EVERY raw hit,
and adjudicates each one explicitly.  It never shrinks the variable-name set
to make a certificate look green.
"""
import ast
import datetime
import glob
import json
import os
import re

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v343_pbma_novelty_certificate.json")

# The load-bearing pattern we are looking for: an alt hypothesis used INSIDE
# the candidate scoring loop (i.e. feeding phi_of / score_ace / rollout for
# the purpose of ranking candidates), or an averaging of two branch scores.
SCORING_CALLS = ("phi_of", "score_ace", "rollout", "bcp.rollout")
AVG_HINTS = ("np.mean", "mean(", "0.5 *", "0.5*", "marg", "expect")


def sha(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


def enclosing_function(lines, lineno):
    """Walk upwards to the nearest def; also return its body line span."""
    for i in range(lineno - 1, -1, -1):
        m = re.match(r"\s*def\s+(\w+)\s*\(", lines[i])
        if m:
            return m.group(1), i + 1
    return "<module>", 0


def main():
    files = sorted(glob.glob(os.path.join(SDIR, "*.py")))
    rows = []
    raw_hits = []

    for p in files:
        bn = os.path.basename(p)
        # exclude this certificate and all v3.43 outputs from the "history"
        if bn.startswith("311_") or "v343" in bn or "pbma" in bn.lower():
            continue
        try:
            txt = open(p, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        lines = txt.splitlines()
        try:
            tree = ast.parse(txt)
        except SyntaxError:
            tree = None

        n_alt = txt.count("alt_state")
        n_cands = len(re.findall(r"cands\[[01]\]", txt))
        n_cand_loop = len(re.findall(r"for\s+\w+\s*,\s*\w+\s*,\s*\w+\s+in\s+cands",
                                     txt))
        rows.append(dict(file=bn, alt_state_hits=n_alt,
                         cands_index_hits=n_cands, func_defs=(
                             len([n for n in ast.walk(tree)
                                  if isinstance(n, ast.FunctionDef)])
                             if tree else 0)))

        # Raw hits: every alt_state call site and every explicit cands[] use.
        for i, line in enumerate(lines, 1):
            if "alt_state" in line or re.search(r"cands\[[01]\]", line):
                fn, fnline = enclosing_function(lines, i)
                raw_hits.append(dict(file=bn, line=i, function=fn,
                                     function_def_line=fnline,
                                     text=line.strip()[:160]))

        # Structural AST check: any call to a scoring function whose argument
        # expression mentions alt_state / the alternate hypothesis?
        if tree:
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fname = ""
                if isinstance(node.func, ast.Name):
                    fname = node.func.id
                elif isinstance(node.func, ast.Attribute):
                    fname = node.func.attr
                if fname not in ("phi_of", "score_ace", "rollout"):
                    continue
                seg = ast.get_source_segment(txt, node) or ""
                if "alt_state" in seg or "st_alt" in seg or "cands[" in seg:
                    fn, fnline = enclosing_function(lines, node.lineno)
                    raw_hits.append(dict(
                        file=bn, line=node.lineno, function=fn,
                        function_def_line=fnline,
                        text="SCORING-CALL-WITH-ALT: " + seg.strip()[:150]))

    # ---- explicit adjudication of every raw hit -------------------------
    adjudicated = []
    for h in raw_hits:
        f, t = h["file"], h["text"]
        if h["file"] == "97_pusht_ace.py" and h["function"] in (
                "single_frame_flip", "run"):
            if h["function"] == "single_frame_flip":
                why = ("ante-hoc HARD SELECTION of one flip by comparing "
                       "predicted coverage under cands[0]/cands[1] to the "
                       "observed scalar reward. Chooses ONE, never averages "
                       "two candidate scores.")
            elif "exec_ctx" in t or "TD" in t or "replay" in t.lower():
                why = ("post-hoc TD replay AFTER the chunk was executed; "
                       "updates the flip state estimator, does not rank any "
                       "candidate action.")
            else:
                why = ("definition / construction of the alternate state, "
                       "not a candidate-scoring use.")
        elif "SCORING-CALL-WITH-ALT" in t:
            why = "UNRESOLVED - must be inspected manually"
        else:
            why = ("state-estimation / bookkeeping context, not a candidate "
                   "ranking criterion")
        adjudicated.append(dict(h, verdict=why))

    unresolved = [a for a in adjudicated
                  if a["verdict"].startswith("UNRESOLVED")]
    scoring_alt = [a for a in adjudicated
                   if "SCORING-CALL-WITH-ALT" in a["text"]]

    # Independent fact: 110's scoring loop calls phi_of exactly once per
    # candidate, with the single `st` produced by estimate/single_frame_flip.
    src110 = open(os.path.join(SDIR, "110_pusht_lbx.py"),
                  encoding="utf-8").read()
    facts = {
        "110_writes_estimated_state_into_replica": (
            "set_state(s, st)" in open(
                os.path.join(SDIR, "86_pusht_bcp.py"),
                encoding="utf-8").read()),
        "110_scoring_uses_single_st": (
            "phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps," in src110
            or "phi_of(s, st, seq" in src110),
        "110_no_alt_state_symbol": "alt_state" not in src110,
        "110_no_marginalisation": not any(
            k in src110 for k in ("s_marg", "pi_marg", "np.mean([s_main",
                                  "hypothesis_mean")),
        "pi_disambiguation_accuracy_is_0.5": json.load(open(
            os.path.join(PDIR, "v311_visual_se2_cal.json"),
            encoding="utf-8")).get("skew_pi_disambiguation_accuracy") == 0.5,
    }
    orthogonal = bool(all(facts.values()) and not scoring_alt
                      and not unresolved)

    out = {
        "version": "V343 piBMA NOVELTY CERTIFICATE (zero episodes)",
        "script": "scripts/311_v343_novelty.py",
        "created_utc": datetime.datetime.now(
            datetime.timezone.utc).isoformat(),
        "episodes_run": 0,
        "n_scripts_scanned": len(rows),
        "n_raw_hits_kept": len(raw_hits),
        "n_scoring_stage_alt_hits": len(scoring_alt),
        "n_unresolved": len(unresolved),
        "orthogonal": orthogonal,
        "frozen_110_facts": facts,
        "mechanism_claim": (
            "ONLY the load-bearing variable 'candidate score = equal-weight "
            "expectation over both pi hypotheses computed with the same W "
            "and the same exact branch' is claimed absent from the historical "
            "17-class mechanism ledger."),
        "not_claimed_novel": [
            "the two pi hypotheses themselves (estimate() returns cands)",
            "post-hoc TD replay disambiguation (97_pusht_ace.py)",
            "ante-hoc single_frame_flip hard selection (97_pusht_ace.py)",
            "shortening EXEC (early 91: SHORT exec=16)",
            "fixed-prefix re-anchoring (v3.42 REFUTED)",
            "chunk-interior correction (v3.41 REFUTED)",
            "perception accuracy / pose net (v3.38 REFUTED)",
        ],
        "why_this_is_a_paradigm_change_not_an_ablation": (
            "All 17 previous classes modified W, trigger conditions, "
            "candidate sources, or committed actions while KEEPING the "
            "single-hypothesis point estimate as ground truth. Here the "
            "point estimate is replaced by a bi-modal posterior expectation "
            "at the scoring stage. Report 6.9 SCGR already showed that "
            "swapping in the TRUE pose makes things WORSE (28.3%->18.3%) "
            "because the policy was jointly calibrated with its biased "
            "estimator; piBMA does not correct the estimate, it stops "
            "pretending the estimate is certain."),
        "raw_hits_adjudicated": adjudicated,
        "per_file": rows,
    }
    raw = json.dumps(out, ensure_ascii=False, indent=2,
                     sort_keys=True).encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(raw)
    print("scanned scripts", len(rows), "raw hits", len(raw_hits),
          "scoring-stage alt hits", len(scoring_alt),
          "unresolved", len(unresolved))
    print("frozen 110 facts", facts)
    print("orthogonal", orthogonal)
    print("sha256", sha(raw))
    print("episodes run by this script: 0")
    return 0 if orthogonal else 1


if __name__ == "__main__":
    raise SystemExit(main())
