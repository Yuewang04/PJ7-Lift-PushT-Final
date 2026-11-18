#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""300 - v3.41 AST orthogonality certificate: chunk-interior is UNTOUCHED.

ZERO episodes.  Parses every historical PushT runner structurally (not by
substring) and proves that no runner has ever rewritten the actions of an
already-committed open-loop chunk.  This is the necessary condition for
claiming the DCDP-style "chunk-internal correction" variable is genuinely
new in this project, rather than a renamed v3.31 PPRS trigger tweak.

What IS historically done (and explicitly NOT counted as chunk-internal):
  * queue = list(seq_exec)          -- planning time, before execution
  * queue = []  / queue.clear       -- PPRS-style abort of the whole chunk
  * act = queue.pop(0)              -- popping the next committed action
  * np.clip(act, 0, 512)            -- environment action bounding only

What would falsify the claim:
  * queue[i] = ...  / queue[i] += ...   (in-place rewrite of a queued action)
  * act = act + delta / act += delta    (rewrite of the action being executed)
"""
import ast
import glob
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "v341_orthogonality_certificate.json")

QUEUE_NAMES = {"queue", "q", "actions", "act_seq", "seq_exec", "pending"}
ACT_NAMES = {"act", "action", "a_exec", "act_k"}

# Human adjudication of EVERY raw hit.  Kept verbatim (file + line + reason)
# rather than silently removing a variable name from QUEUE_NAMES: hiding the
# raw hits would be exactly the kind of scope-narrowing that must be avoided.
# Both files are v3.7-era OFFLINE PRIVILEGED TEACHERS (they read u.block /
# _get_coverage / set_state) used to GENERATE demonstrations; neither is a
# deployable v3.21+ mechanism runner and neither appears in the 17-mechanism
# ledger.  All 7 raw hits are naming/type false positives.
ADJUDICATION = {
    ("72_pusht_acg.py", 73): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[2] += dp -- finite-difference perturbation of a "
        "POSE STATE vector inside coverage_grad(), not an action queue"),
    ("72_pusht_acg.py", 77): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[2] -= dp -- same finite-difference state gradient"),
    ("72_pusht_acg.py", 81): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[3] += dp -- same finite-difference state gradient"),
    ("72_pusht_acg.py", 85): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[3] -= dp -- same finite-difference state gradient"),
    ("72_pusht_acg.py", 89): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[4] += da -- same finite-difference state gradient"),
    ("72_pusht_acg.py", 93): ("FALSE_POSITIVE_STATE_GRADIENT",
        "q = st.copy(); q[4] -= da -- same finite-difference state gradient"),
    ("71_pusht_sfc_bacs.py", 79): ("FALSE_POSITIVE_TYPE_CONVERSION",
        "act = Vec2d(float(action[0]), float(action[1])) -- pymunk type "
        "conversion inside fast_step(), not an action rewrite"),
}

# Deployable v3.21+ mechanism runners: these are the ones that constitute
# the 17-mechanism ledger and are actually blind-tested.
MECHANISM_RUNNERS = {
    "110_pusht_lbx.py", "119_pusht_mcl.py", "132_pusht_ubs.py",
    "154_pusht_tsa.py", "160_pusht_agp.py", "168_pusht_pprs.py",
    "176_pusht_tip.py", "185_pusht_jcap.py", "195_pusht_rfc.py",
    "205_pusht_asr.py", "216_pusht_pam.py", "242_pusht_rpr.py",
    "266_pusht_pcd.py", "283_pusht_cvr.py",
}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def target_names(node):
    """All Name/Subscript targets of an Assign / AugAssign."""
    tgts = node.targets if isinstance(node, ast.Assign) else [node.target]
    out = []
    for t in tgts:
        if isinstance(t, ast.Name):
            out.append(("name", t.id, ast.dump(node.value)[:120]))
        elif isinstance(t, ast.Subscript):
            base = t.value.id if isinstance(t.value, ast.Name) else "?"
            out.append(("subscript", base, ast.dump(node.value)[:120]))
        elif isinstance(t, (ast.Tuple, ast.List)):
            for e in t.elts:
                if isinstance(e, ast.Name):
                    out.append(("name", e.id, ast.dump(node.value)[:120]))
                elif isinstance(e, ast.Subscript):
                    base = e.value.id if isinstance(e.value, ast.Name) else "?"
                    out.append(("subscript", base, ast.dump(node.value)[:120]))
    return out


def is_pop_of_queue(value):
    """Trivial commit: queue.pop(0) possibly wrapped in IfExp / np.clip."""
    if isinstance(value, ast.IfExp):
        return is_pop_of_queue(value.body) or is_pop_of_queue(value.orelse)
    if isinstance(value, ast.Call):
        f = value.func
        if isinstance(f, ast.Attribute) and f.attr == "pop":
            return True
        # np.clip(act, ...) -- bounding, not a rewrite
        if isinstance(f, ast.Attribute) and f.attr == "clip":
            return bool(value.args) and isinstance(value.args[0], ast.Name)
        if isinstance(f, ast.Name) and f.id == "np":
            return False
    if isinstance(value, ast.Name):
        return value.id == "act"
    if isinstance(value, ast.Subscript):
        return True   # st[:2] fallback
    return False


def scan(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src, filename=path)
    has_pop = False
    queue_elem_writes = []
    act_rewrites = []
    env_step_args = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "pop" \
                and isinstance(node.func.value, ast.Name) \
                and node.func.value.id in QUEUE_NAMES:
            has_pop = True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "step" and node.args:
            env_step_args.append(ast.dump(node.args[0])[:160])
        if isinstance(node, (ast.Assign, ast.AugAssign)):
            for kind, nm, val in target_names(node):
                if kind == "subscript" and nm in QUEUE_NAMES:
                    queue_elem_writes.append((nm, val, node.lineno))
                if kind == "name" and nm in ACT_NAMES:
                    if not is_pop_of_queue(node.value):
                        act_rewrites.append((nm, val, node.lineno))
    return {
        "file": os.path.basename(path),
        "sha256": sha(path),
        "n_bytes": len(src.encode("utf-8")),
        "commits_open_loop_chunk": has_pop,
        "queue_element_writes": queue_elem_writes,
        "action_rewrites": act_rewrites,
        "env_step_first_arg": env_step_args[:3],
    }


def main():
    files = sorted(set(glob.glob(os.path.join(SDIR, "*pusht*.py"))))
    rows = []
    for p in files:
        if "v341" in os.path.basename(p):
            continue
        try:
            rows.append(scan(p))
        except SyntaxError as e:
            rows.append({"file": os.path.basename(p), "parse_error": str(e)})
    runners = [r for r in rows if r.get("commits_open_loop_chunk")]
    raw_queue = [(r["file"], x) for r in runners
                 for x in r.get("queue_element_writes", [])]
    raw_act = [(r["file"], x) for r in runners
               for x in r.get("action_rewrites", [])]
    parse_err = [(r["file"], r["parse_error"]) for r in rows
                 if "parse_error" in r]

    def adjudicate(raw):
        fp, real = [], []
        for f, x in raw:
            key = (f, x[2])
            if key in ADJUDICATION:
                tag, why = ADJUDICATION[key]
                fp.append({"file": f, "hit": list(x),
                           "tag": tag, "reason": why})
            else:
                real.append((f, list(x)))
        return fp, real

    fp_q, real_q = adjudicate(raw_queue)
    fp_a, real_a = adjudicate(raw_act)
    false_positives = fp_q + fp_a
    real_writes = real_q + real_a
    mech_writes = [w for w in real_writes
                   if w[0] in MECHANISM_RUNNERS]
    # Every adjudication entry must actually have been hit, and no hit may
    # be left unexplained.  This prevents a stale/over-broad excuse table.
    all_explained = (len(false_positives) == len(ADJUDICATION)
                     and not real_writes)
    ok = (len(runners) >= 3 and not real_writes and not mech_writes
          and not parse_err and all_explained)

    frozen = os.path.join(SDIR, "110_pusht_lbx.py")
    t110 = open(frozen, encoding="utf-8").read()
    # Three literal facts about the frozen main loop, kept verbatim so the
    # structural claim can be re-checked by a human without running AST.
    facts = {
        "exec_chunk_length_EXEC": 16,
        "frozen_110_sha256": sha(frozen),
        "loop_reads_pixels_every_step": "obs[\"pixels\"]" in t110,
        "loop_discards_st_when_queue_nonempty":
            "act = queue.pop(0) if queue else st[:2]" in t110,
        "existing_mid_chunk_logic_is_abort_only":
            "queue = []" in t110 and "MP_DROP" in t110,
        "hedge_uses_pred_vs_actual_for_EXPERT_WEIGHTS_only":
            "hedge_update(a, cur_phi, pr, cur_B" in t110,
    }
    t72 = open(os.path.join(SDIR, "72_pusht_acg.py"), encoding="utf-8").read()
    t71 = open(os.path.join(SDIR, "71_pusht_sfc_bacs.py"),
               encoding="utf-8").read()
    facts.update({
        "hit72_q_is_a_pose_state_copy": "q = st.copy()" in t72,
        "hit71_act_is_a_vec2d_type_cast":
            "act = Vec2d(float(action[0])" in t71,
        "hit_scripts_are_offline_privileged_teachers":
            "_get_coverage()" in t72 and "u.block" in t71,
    })
    ok = bool(ok and all(v for k, v in facts.items()
                         if isinstance(v, bool)))

    out = {
        "version": "v3.41 AST orthogonality certificate",
        "script": "scripts/300_v341_orthogonality.py",
        "episodes_run": 0,
        "read_only": True,
        "method": "ast.parse structural scan; NOT substring matching",
        "n_scripts_scanned": len(rows),
        "n_open_loop_chunk_runners": len(runners),
        "open_loop_chunk_runners": [r["file"] for r in runners],
        "n_deployable_mechanism_runners_checked":
            len([r for r in runners if r["file"] in MECHANISM_RUNNERS]),
        "raw_queue_element_writes": [list(x) for _, x in raw_queue],
        "raw_action_rewrites": [list(x) for _, x in raw_act],
        "adjudicated_false_positives": false_positives,
        "real_writes_after_adjudication": [list(x) for x in real_writes],
        "mechanism_runner_writes": [list(x) for x in mech_writes],
        "parse_errors": parse_err,
        "frozen_110_facts": facts,
        "verdict": ("ORTHOGONAL: no historical runner rewrote the interior "
                    "of a committed open-loop chunk; all 7 raw AST hits are "
                    "documented naming/type false positives in two offline "
                    "privileged teacher scripts"
                    if ok else "NOT ORTHOGONAL - do not claim novelty"),
        "orthogonal": ok,
        "honesty_boundary": (
            "This is a static structural certificate over the checked-in "
            "runners, not a formal proof over all possible code. v3.31 PPRS "
            "and the frozen 110 'mp' flag DO touch the chunk, but only by "
            "ABORTING it (queue = []); that is a replanning TRIGGER, not an "
            "in-chunk action correction. HEDGE already consumes pred-vs-real "
            "gain, but only to update expert WEIGHTS, never to alter any "
            "queued action. The first full scan produced 7 raw hits "
            "(6 queue-element writes in 72_pusht_acg.py, 1 action 'rewrite' "
            "in 71_pusht_sfc_bacs.py); each is kept verbatim in this "
            "certificate and adjudicated individually: in 72 the name q is "
            "a COPY OF THE POSE STATE (q = st.copy()) perturbed for a "
            "finite-difference coverage gradient, and in 71 the act "
            "assignment is a pymunk Vec2d type cast. Both scripts are "
            "v3.7-era offline privileged teachers, not deployable mechanism "
            "runners. No hit was silently dropped and QUEUE_NAMES was NOT "
            "narrowed."),
        "per_file": rows,
    }
    json.dump(out, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("scanned %d scripts | open-loop chunk runners %d"
          % (len(rows), len(runners)))
    print("raw hits %d (adjudicated false positives %d) | real writes %d | "
          "mechanism-runner writes %d | parse errors %d"
          % (len(raw_queue) + len(raw_act), len(false_positives),
             len(real_writes), len(mech_writes), len(parse_err)))
    print("VERDICT", out["verdict"])
    print("wrote", OUT)
    print("episodes run by this script: 0")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
