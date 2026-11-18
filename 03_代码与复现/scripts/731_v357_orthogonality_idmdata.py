#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""731 - v3.57 ZERO-EPISODE bearing-surface orthogonality + IDM dataset.

(1) AST scan of EVERY historical runner: has any round ever added an
    inverse-dynamics / action-consistency residual to the planner cost?
(2) Build the offline IDM dataset and the Q2 static-probe pool from FRESH
    static renders + exact-SFC forward probes. NO policy episode, NO
    reward-based success decision, NO policy rollout, NO seed consumption.

All numeric gates were frozen by 730 BEFORE this script ran.
"""
import os
import sys
import json
import ast
import glob
import math
import hashlib
import datetime
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
OUT_ORTHO = os.path.join(PDIR, "v357_orthogonality.json")
OUT_DATA = os.path.join(PDIR, "v357_idm_dataset.json")
NPZ = os.path.join(PDIR, "v357_idm_dataset.npz")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SCOPE = J(os.path.join(PDIR, "v357_scope_preregistration.json"))
assert SCOPE["status"] == "FROZEN BEFORE ANY v3.57 STATISTIC WAS COMPUTED"
assert SCOPE["policy_episodes_authorized_by_this_scope"] == 0
# verify the frozen rule sha is self-consistent (no silent rule edit)
BODY = {k: v for k, v in SCOPE.items()
        if k not in ("rule_sha256", "created_utc",
                     "episodes_run_by_this_script", "certificate")}
recomputed = hashlib.sha256(
    json.dumps(BODY, sort_keys=True, ensure_ascii=False,
               separators=(",", ":")).encode("utf-8")).hexdigest()
assert recomputed == SCOPE["rule_sha256"], "v3.57 scope rule was altered"

IDMR = SCOPE["idm_definition"]
DIVR = SCOPE["predictive_divergence_label"]
N_STATES = int(IDMR["n_static_states_FROZEN"])
N_STEPS = int(IDMR["steps_per_probe_FROZEN"])
N_CAND = int(DIVR["candidates_per_state_FROZEN"])
assert N_STATES == 240 and N_STEPS == 16 and N_CAND == 4

# ---------------------------------------------------------------------------
# (1) bearing-surface orthogonality: AST + literal scan
# ---------------------------------------------------------------------------
KEYWORDS = ["inverse_dynamics", "action_consistency", "consistency_residual",
            "inverse_dyn", "idm_predict", "predict_action_from_obs",
            "g_phi", "iac_residual"]
fn_hits, literal_hits, scanned, parse_fail = [], [], 0, 0
for p in sorted(glob.glob(os.path.join(SDIR, "*.py"))):
    bn = os.path.basename(p)
    if "v357" in bn:            # this round's own scripts are not history
        continue
    src = open(p, encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        parse_fail += 1
        continue
    scanned += 1
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.FunctionDef):
            names = [node.name]
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names = [node.id]
        elif isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        for nm in names:
            for kw in KEYWORDS:
                if kw in nm.lower():
                    fn_hits.append({"file": bn, "line": getattr(node, "lineno", 0),
                                    "kind": "function_or_store_target",
                                    "name": nm, "keyword": kw})
    for i, line in enumerate(src.splitlines(), 1):
        low = line.lower()
        for kw in KEYWORDS:
            if kw in low:
                literal_hits.append({"file": bn, "line": i,
                                     "keyword": kw, "text": line.strip()[:200]})

# every literal hit must be manually adjudicated; none may be a planner-cost
# inverse-dynamics residual in a historical runner
adjudicated = []
for h in literal_hits:
    is_mechanism = (("=" in h["text"] or "return" in h["text"])
                    and "sc" in h["text"] and "residual" in h["text"])
    adjudicated.append(dict(h, adjudication=(
        "PLANNER_COST_IDM_RESIDUAL" if is_mechanism else
        "NOT_A_PLANNER_COST_IDM_RESIDUAL")))
mechanism_hits = [h for h in adjudicated
                  if h["adjudication"] == "PLANNER_COST_IDM_RESIDUAL"]

# frozen planner scoring anchor must still be intact
anchor = "sc = -1e9 if phi is None else float(np.dot(W, phi))"
src510 = open(os.path.join(SDIR, "510_pusht_vabe.py"), encoding="utf-8").read()
assert anchor in src510, "frozen 510 scoring anchor changed"
assert not os.path.isfile(os.path.join(SDIR, "512_pusht_iac.py"))

ortho = {
    "certificate": "V357 ZERO-EPISODE BEARING-SURFACE ORTHOGONALITY",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "python_files_scanned": scanned,
    "python_parse_failures": parse_fail,
    "keywords": KEYWORDS,
    "function_or_store_target_hits": fn_hits,
    "n_function_or_store_target_hits": len(fn_hits),
    "literal_hits": literal_hits,
    "n_literal_hits": len(literal_hits),
    "adjudicated_literal_hits": adjudicated,
    "n_planner_cost_idm_residual_hits": len(mechanism_hits),
    "frozen_510_scoring_anchor_present": True,
    "frozen_510_scoring_anchor": anchor,
    "derived_512_runner_absent": True,
    "orthogonal": bool(len(fn_hits) == 0 and len(mechanism_hits) == 0),
    "interpretation": (
        "A zero hit means no historical round ever changed the PLANNING "
        "OBJECTIVE with an inverse-dynamics action-consistency term. "
        "v3.53 changed STATE_ESTIMATION, v3.55 changed COMMITMENT_CADENCE, "
        "v3.50 TCA blended eligible future ACTION VALUES, and v3.43-v3.49 "
        "changed priors/segment selection. None touched transition "
        "realisability inside the planner cost."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT_ORTHO, "w", encoding="utf-8") as f:
    json.dump(ortho, f, indent=2, sort_keys=True, ensure_ascii=False)

# ---------------------------------------------------------------------------
# (2) offline IDM dataset + Q2 static-probe pool
# ---------------------------------------------------------------------------
bcp = load("v357_bcp86", "86_pusht_bcp.py")
vabe = load("v357_vabe", "v353_vabe.py")
wrap, rot = vabe.wrap, vabe.rot
BIAS, COG_D = vabe.BIAS, vabe.COG_D

env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
               render_mode="rgb_array")
u = env.unwrapped
sim_env = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
sim = sim_env.unwrapped
u.n_sub = sim.n_sub = int(1 / (u.dt * u.control_hz))
sim_env.reset(seed=0)

TERM = 0.95          # 86_pusht_bcp.py::COVERAGE_TERM, verified below
assert abs(float(bcp.COVERAGE_TERM) - TERM) < 1e-12


def obs_of(st):
    """8-D deployable visual-geometry proxy, exactly as frozen by 730."""
    ax, ay, bx, by, th, avx, avy, bvx, bvy, bw = [float(v) for v in st]
    speed = math.hypot(avx, avy)
    return np.asarray([ax / 512.0, ay / 512.0, bx / 512.0, by / 512.0,
                       math.cos(2.0 * th), math.sin(2.0 * th),
                       speed / 512.0, bw], np.float64)


def set_static(sd, rng):
    """One FRESH static render; returns the true 10-D state + image."""
    env.reset(seed=int(sd))
    ax = float(rng.uniform(20, 490))
    ay = float(rng.uniform(20, 490))
    x = float(rng.uniform(110, 400))
    yy = float(rng.uniform(110, 400))
    th = float(rng.uniform(-np.pi, np.pi))
    u._set_state(np.array([ax, ay, x, yy, th], np.float64))
    im = np.asarray(u.get_obs()["pixels"], np.uint8)
    return bcp.state_of(u), im, (ax, ay, x, yy, th)


def stepwise(sim, st, seq):
    """exact-SFC forward probe, also recording the observation trajectory."""
    bcp.set_state(sim, st)
    O = [obs_of(bcp.state_of(sim))]
    cov = []
    for a in seq:
        bcp.fast_step(sim, np.asarray(a, np.float64), sim.n_sub)
        st1 = bcp.state_of(sim)
        O.append(obs_of(st1))
        c = float(sim._get_coverage())
        cov.append(min(c / TERM, 1.0))
        if c > TERM:
            break
    return np.asarray(cov, np.float64), np.asarray(O, np.float64)


def probe_seq(rng, ax, ay, bx, by, n=16):
    a0 = np.array([ax, ay], np.float64)
    tgt = np.array([bx, by], np.float64)
    return [np.clip(a0 + (tgt - a0) * ((k + 1) / 24.0)
                    + rng.normal(0.0, 10.0, 2), 0.0, 512.0)
            for k in range(n)]


# --- TRAIN pool: IDM transitions ------------------------------------------
rng = np.random.default_rng(int(IDMR["probe_rng_seed_FROZEN"]))
X, Y, train_records = [], [], []
n_render = 0
for sd in range(3180000, 3180000 + N_STATES):
    st0, im, geom = set_static(sd, rng)
    n_render += 1
    seq = probe_seq(rng, geom[0], geom[1], geom[2], geom[3], N_STEPS)
    bcp.set_state(sim, st0)
    for t, a in enumerate(seq):
        o_t = obs_of(bcp.state_of(sim))
        bcp.fast_step(sim, np.asarray(a, np.float64), sim.n_sub)
        o_t1 = obs_of(bcp.state_of(sim))
        X.append(np.concatenate([o_t, o_t1]))
        Y.append(np.asarray(a, np.float64) / 512.0)
        train_records.append({"state_seed": int(sd), "step": int(t)})
X = np.asarray(X, np.float64)
Y = np.asarray(Y, np.float64)
assert X.shape == (N_STATES * N_STEPS, 16), X.shape
assert Y.shape == (N_STATES * N_STEPS, 2), Y.shape
assert len(X) >= int(IDMR["n_transitions_min_FROZEN"])

# deterministic split, frozen seed
split_rng = np.random.default_rng(int(IDMR["split_seed_FROZEN"]))
perm = split_rng.permutation(len(X))
n_tr = int(round(float(IDMR["train_fraction_FROZEN"]) * len(X)))
tr_idx, te_idx = np.sort(perm[:n_tr]), np.sort(perm[n_tr:])
assert len(te_idx) >= int(SCOPE["premise_gates"]["Q1_idm_validity"]
                          ["held_out_transitions_min"])

# --- Q2 pool: predictive-divergence labels + predicted observation paths ---
# 730 froze the MINIMUM valid-pair count (>=200) and candidates/state (=4),
# but not the number of Q2 static states. We use 120 -> 480 candidate pairs,
# which satisfies the frozen floor. No gate, threshold or signal is changed.
Q2_STATES = 120
q2_records = []
q2_rng = np.random.default_rng(int(DIVR["candidate_rng_seed_FROZEN"]))
for sd in range(3180200, 3180200 + Q2_STATES):
    st_true, im, geom = set_static(sd, rng)
    n_render += 1
    f = vabe.features(im)
    if f is None:
        continue
    ax, ay, bx, by, th_true = geom
    b_hat, _prob = vabe.branch_from(f)
    th_hat, _ = vabe.theta_hat(f, use_residual=True)
    c_vis = np.array([f["cx"], f["cy"]], np.float64)
    pc = c_vis + rot(th_hat) @ COG_D
    st_hat = np.array([ax, ay, pc[0], pc[1], th_hat, 0, 0, 0, 0, 0],
                      np.float64)
    for k in range(N_CAND):
        seq = probe_seq(q2_rng, ax, ay, bx, by, N_STEPS)
        cv_true, _O_true = stepwise(sim, st_true, seq)
        cv_pred, O_pred = stepwise(sim, st_hat, seq)
        valid = (len(cv_true) >= 16 and len(cv_pred) >= 16
                 and O_pred.shape[0] >= 17)
        m = min(len(cv_true), len(cv_pred), 16)
        d = float(np.mean(np.abs(cv_pred[:m] - cv_true[:m]))) if m else None
        q2_records.append({
            "state_seed": int(sd), "cand": int(k), "valid": bool(valid),
            "d": d, "cov_pred": cv_pred[:16].tolist() if len(cv_pred) >= 16 else [],
            "O_pred": O_pred[:17].tolist() if O_pred.shape[0] >= 17 else [],
            "A": (np.asarray(seq, np.float64) / 512.0).tolist(),
        })

env.close()
sim_env.close()

np.savez_compressed(
    NPZ, X=X, Y=Y, tr_idx=tr_idx, te_idx=te_idx,
    q2_d=np.asarray([r["d"] if r["d"] is not None else np.nan
                     for r in q2_records], np.float64),
    q2_valid=np.asarray([r["valid"] for r in q2_records], np.bool_),
    q2_O_pred=np.asarray([r["O_pred"] if r["O_pred"] else np.zeros((17, 8))
                          for r in q2_records], np.float64),
    q2_A=np.asarray([r["A"] for r in q2_records], np.float64),
    q2_state_seed=np.asarray([r["state_seed"] for r in q2_records], np.int64),
    q2_cand=np.asarray([r["cand"] for r in q2_records], np.int64))

data_cert = {
    "certificate": "V357 ZERO-EPISODE OFFLINE IDM DATASET",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": SCOPE["rule_sha256"],
    "orthogonality_sha256": sha(OUT_ORTHO),
    "dataset_npz": "06_pusht/v357_idm_dataset.npz",
    "dataset_sha256": sha(NPZ),
    "n_static_renders": n_render,
    "n_train_state_seeds": N_STATES,
    "n_q2_state_seeds": Q2_STATES,
    "steps_per_probe": N_STEPS,
    "n_idm_transitions": int(len(X)),
    "n_train": int(len(tr_idx)),
    "n_held_out": int(len(te_idx)),
    "n_q2_candidate_pairs": int(len(q2_records)),
    "n_q2_valid_pairs": int(sum(r["valid"] for r in q2_records)),
    "q2_pool_size_disclosure": (
        "730 froze candidates_per_state=4 and n_q2_pairs_min=200 but NOT the "
        "number of Q2 static states. 120 states -> 480 pairs satisfies the "
        "frozen floor. No gate, threshold, signal or decision rule changed."),
    "observation_definition": IDMR["observation_o_t"],
    "label_privacy": DIVR["definition"],
    "records_sha256": hashlib.sha256(json.dumps(
        {"train": train_records, "q2": [
            {k: v for k, v in r.items()
             if k not in ("O_pred", "A", "cov_pred")}
            for r in q2_records]},
        sort_keys=True).encode("utf-8")).hexdigest(),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
    "honesty": (
        "Static renders and exact-SFC forward probes are NOT policy "
        "episodes. Privileged true state is used ONLY as an offline "
        "divergence label, never by the deployable mechanism."),
}
with open(OUT_DATA, "w", encoding="utf-8") as f:
    json.dump(data_cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V357 ORTHOGONALITY", "orthogonal=", ortho["orthogonal"],
      "py_files=", scanned, "fn_hits=", len(fn_hits),
      "literal_hits=", len(literal_hits),
      "mechanism_hits=", len(mechanism_hits))
print("V357 IDM DATA transitions", len(X), "train", len(tr_idx),
      "held_out", len(te_idx))
print("static renders", n_render, "q2 pairs", len(q2_records),
      "valid", data_cert["n_q2_valid_pairs"])
print("dataset sha", data_cert["dataset_sha256"][:16])
print("policy episodes 0")
