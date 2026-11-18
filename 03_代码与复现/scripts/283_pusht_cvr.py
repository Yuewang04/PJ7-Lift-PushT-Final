#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# v3.39 CVR (SEVENTEENTH registered mechanism class).
# Counterfactual-Vetoed Late Recovery.  Derived from frozen 242 (v3.37 RPR),
# itself derived from frozen 110 (v3.21 LBX).  See 282_v339_make_runner.py
# for the exact, asserted substitution list and the derivation certificate.
#
# DECISION VARIABLE CHANGED, NOT THE ACTION: v3.37 fired a committed
# retreat/re-push on a HISTORICAL plateau statistic; it fired 52 times and
# destroyed 13 still-climbing trajectories.  Report §10.36.9 pre-registered
# the next hypothesis: gate recovery to the LATE stage and fire ONLY on
# trajectories judged unable to self-recover.  CVR implements exactly that:
# the veto uses the planner's OWN exact-replica counterfactual prediction
# (phi_of()["pred_peak"]) of its best candidate's future coverage peak.
# No extra simulation, no privileged state, no learning.
"""v3.21 LBX: depth-2 lookahead branch search for deployable PushT.

Motivation (from 06_pusht/v316_stall_diagnosis.json, READ-ONLY)
--------------------------------------------------------------
On the same 16 DEV seeds the posterior union of ALL deployable configs solves
15/16, while the best single config (UAP_NO_ROT) solves only 12/16.  A union
is NOT a deployable policy: no runtime selector may look at an episode outcome
before choosing a method.  So instead of tuning yet another single fixed
objective, RHE keeps M pre-frozen "scoring experts" alive simultaneously and
hedges their weights ONLINE, inside the episode, using only the observable
scalar reward signal.

Mechanism
---------
1. One exact SFC branch rollout per candidate extracts a shared 9-D feature
   vector phi.  All experts score the SAME rollout, so M experts cost ~M dot
   products (no extra simulator steps).
2. Each expert m is a frozen non-negative modulation vector v_m applied to a
   shared baseline coefficient vector B.  The effective coefficient vector is
       W_eff = sum_m a_m * (v_m * B),      sum_m a_m = 1
   and candidate score is  W_eff . phi.
3. After each executed chunk, the TRUE features of the six reward-observable
   dimensions are reconstructed from the observed scalar reward curve.  The
   pose/angle dimensions are NOT observable without privileged state, so their
   delta is held at zero (declared explicitly, never silently imputed).
       loss_m = ( (v_m * B) . (phi_real - phi_pred) )^2
       a_m <- normalize( a_m * exp(-eta * clip(loss_m)) ), then smooth
   Experts that lean on badly-predicted feature dimensions are automatically
   down-weighted.  This is prediction-error hedging, NOT outcome peeking.
4. Two additional ideas, each independently ablatable:
   - EXEC-ALIGNED branch scoring: features are computed over exactly the
     number of steps actually executed (default), not the full 32-step
     horizon.  --full-horizon restores the v3.15/16 convention.
   - CLIFF feature f9: penalise a predicted peak inside the narrow terminal
     band [0.945, 1.0) where the environment terminates at coverage > 0.95.
     --no-cliff zeroes its coefficient.  Targets gap case 18028.

Deployability
-------------
Control reads ONLY 96x96 RGB, agent_pos and the scalar reward.  The second
simulator is used for model-based planning only.  Teacher variants read live
privileged state and are reported as upper bounds ONLY, never as deployable.

Historical frozen results are never modified, re-scored or merged.
"""
import os
import sys
import json
import time
import argparse
import importlib.util

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import gymnasium as gym
import gym_pusht

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300
DEV_SEEDS = list(range(18000, 18040))
L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6
STAGNATION, MP_DROP = 55, 0.15

# --- v3.37 RPR (Recovery Push Reset): FIFTEENTH mechanism class ----------
# Zero-episode topology certificate 240 shows that 10 of the 13 recoverable
# failures of the deployable 60-seed estimate are GLOBAL-SEARCH / local-
# minimum failures (mean max_coverage 0.6765, n_plans 18.0, n_escapes 2.46,
# steps 272.5 vs 0.9360 / 10.24 / 0.85 / 151.8 on the 41 both-OK seeds).
# The frozen "escape" at the bottom of the loop only increments a stall
# counter; it NEVER physically resets the contact configuration.
#
# External motivation: Xie, Chen & Goldberg, "Revisiting the 'Push-T' Robot
# Manipulation Task with Agentic Robotics", arXiv:2608.18227 (2026), Table 1.
# Their four-phase plan/approach/push/RETREAT state machine uses recovery
# pushes to move the object away from configurations where useful faces are
# blocked, and reaches 96.8% mean coverage (200 seeds) vs 87.4% for the
# LeRobot diffusion-policy checkpoint.  A learned DP stalls just below the
# coverage threshold; an explicit geometric reset does not.
#
# RPR therefore changes the CONTROL STATE MACHINE, not the candidate set,
# the score, the perception, the model or the memory (v3.22-v3.36).  On
# detected stagnation it COMMITS a bounded, deliberately coverage-DECREASING
# retreat + off-goal re-approach that a greedy CEM scorer can never select.
#
# HIGH-LEVEL GATE ONLY: RPR can never fire once max_coverage has reached
# RPR_GATE, so it is STRUCTURALLY INCAPABLE of touching the terminal band --
# the exact failure mode of v3.36 PAM (which polluted already-holding seeds).
# ---- v3.39 CVR constants (declared BEFORE any evaluation) ------------
CVR_GATE = 0.85            # structurally cannot touch the terminal band
CVR_CF_EPS = 0.03          # self-recovery margin on the predicted peak
CVR_BUDGET = 1             # at most ONE committed recovery per episode
CVR_PHI_DEG = 60.0         # reuse the LEAST harmful v3.37 RPR_LOW action
CVR_ARMS = {
    "off":  dict(t_late=10 ** 6),
    "low":  dict(t_late=200),
    "mid":  dict(t_late=160),
    "high": dict(t_late=120),
}
RPR_GATE = 0.85
# Sliding-peak plateau detector.  The frozen "stall" counter (110) is NOT a
# usable stagnation signal: t_best is refreshed by every >0.01 incremental
# coverage gain, so on a 300-step stuck episode n_escapes stays 0 (measured
# on excluded CAL seed 62006).  CALIBRATION-PHASE implementation correction
# (before ANY DEV/blind episode); see 06_pusht/v337_calibration_deviation.json.
# Only the OBSERVED scalar reward curve is used; no privileged state.
RPR_WINDOW = 55
RPR_EPS = 0.02
RPR_COOLDOWN = 60
RPR_STANDOFF = 140.0
RPR_THRU = 120.0
RPR_RETREAT_STEPS = 10
RPR_PUSH_STEPS = 18
RPR_LEN = RPR_RETREAT_STEPS + RPR_PUSH_STEPS
RPR_ARMS = {
    "off":  dict(phi_deg=90.0, budget=0),
    "low":  dict(phi_deg=60.0, budget=1),
    "mid":  dict(phi_deg=90.0, budget=2),
    "high": dict(phi_deg=120.0, budget=3),
}
W_POSE0, W_POSE1 = 0.12, 0.60
W_ROT0, W_ROT1 = 0.00, 0.45
W_ANG0, W_ANG1 = 0.00, 0.55

# --- Frozen expert portfolio (declared BEFORE any evaluation) -------------
# Each v_m modulates the 9 baseline coefficients.  The uniform average of all
# six vectors is close to 1 on every dimension, so a uniform hedge reproduces
# (approximately) the v3.16 ACE baseline rather than a crippled strawman.
EXPERT_NAMES = ["COV", "POSE", "ANG", "ROT", "BAND", "SAFE"]
EXPERTS = [
    [2.0, 1.5, 0.5, 0.5, 0.5, 0.8, 1.0, 1.0, 0.3],   # COV: peak/end gain
    [0.8, 0.8, 2.0, 0.4, 0.8, 1.0, 1.0, 1.0, 1.0],   # POSE: pose error drop
    [0.8, 0.8, 1.0, 0.4, 2.2, 1.0, 1.0, 1.0, 1.0],   # ANG: analytic angle
    [1.2, 0.9, 0.8, 2.2, 0.5, 1.0, 1.0, 1.0, 1.0],   # ROT: relative turn
    [0.7, 1.2, 0.6, 0.4, 0.5, 2.0, 1.2, 1.2, 2.5],   # BAND: dwell + cliff
    [0.9, 1.0, 0.7, 0.5, 0.6, 1.0, 2.0, 2.0, 1.5],   # SAFE: rollback/term
]
# Dimensions whose ground truth is observable from scalar reward alone.
OBSERVABLE = [0, 1, 5, 6, 7, 8]
HEDGE_ETA = 6.0
HEDGE_ALPHA = 0.05
HEDGE_LOSS_CLIP = 0.05
HEDGE_WMIN = 0.02


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ace = load("rhe_ace97", "97_pusht_ace.py")
uap = ace.uap
bcp = ace.bcp
b75 = ace.b75
state_of = ace.state_of
pose_err = ace.pose_err
angle_err = ace.angle_err
park_action = ace.park_action
contact_primitives = ace.contact_primitives
rotation_primitives = ace.rotation_primitives
demo_candidates_plus = ace.demo_candidates_plus
single_frame_flip = ace.single_frame_flip
estimate = ace.estimate
build = uap.build
wrap = ace.wrap
BIAS = ace.BIAS


def baseline(g, rotgain=True, aa=True, cliff=True):
    """Shared coefficient vector B.  g = stall factor in [0, 1]."""
    k_pose = W_POSE0 + W_POSE1 * g
    k_rot = (W_ROT0 + W_ROT1 * g) if rotgain else W_ROT0
    k_ang = (W_ANG0 + W_ANG1 * g) if aa else W_ANG0
    return np.asarray([0.35, 0.15, k_pose, k_rot, k_ang,
                       0.30, 0.80, 0.60, 0.35 if cliff else 0.0],
                      np.float64)


def eff_coeffs(a, B, vs):
    W = np.zeros(9, np.float64)
    for w, v in zip(a, vs):
        W += float(w) * (np.asarray(v, np.float64) * B)
    return W


def phi_of(s, st, seq, c_now, err0, n_exec, full_horizon=False):
    """One exact branch rollout -> shared 9-D feature vector + diagnostics."""
    arr, term = bcp.rollout(s, st, seq, unit=True)
    if len(arr) == 0:
        return None, {}
    st_end = state_of(s)
    err_drop = float(err0 - pose_err(st_end))
    dth = abs(float(wrap(float(st_end[4]) - float(st[4]))))
    rot_gain = min(dth / (np.pi / 2.0), 1.0)
    ang_drop = (angle_err(st[4]) - angle_err(st_end[4])) / np.pi
    ae = arr if full_horizon else arr[:max(1, int(n_exec))]
    peak, end, mn = float(ae.max()), float(ae[-1]), float(ae.min())
    inband = int(((ae >= COV_TH) & (ae < 1.0)).sum())
    phi = np.asarray([
        peak - c_now,
        end - c_now,
        err_drop,
        rot_gain,
        ang_drop,
        min(inband, HOLD_STEPS) / float(HOLD_STEPS),
        -max(0.0, c_now - mn - 0.10),
        -1.0 if term else 0.0,
        -min(1.0, max(0.0, (peak - 0.945) / 0.055)),
    ], np.float64)
    inf = dict(pred_gain=round(peak - c_now, 4),
               pred_peak=round(peak, 4), pred_end=round(end, 4),
               pred_inband=inband, pred_min=round(mn, 4),
               terminated=bool(term), pose_drop=round(err_drop, 4),
               pred_dth_deg=round(float(np.degrees(dth)), 2),
               pred_ang_drop=round(ang_drop, 4),
               n_scored_steps=len(ae))
    return phi, inf


def real_phi(cur_rs, start, phi_pred):
    """Observed features.  Only OBSERVABLE dimensions are overwritten."""
    arr = np.asarray(cur_rs, np.float64)
    p = np.asarray(phi_pred, np.float64).copy()
    mx, mn, last = float(arr.max()), float(arr.min()), float(arr[-1])
    p[0] = mx - start
    p[1] = last - start
    p[5] = min(int(((arr >= COV_TH) & (arr < 1.0)).sum()),
               HOLD_STEPS) / float(HOLD_STEPS)
    p[6] = -max(0.0, start - mn - 0.10)
    p[7] = -1.0 if mx >= 0.999 else 0.0
    p[8] = -min(1.0, max(0.0, (mx - 0.945) / 0.055))
    # p[2] (pose), p[3] (relative turn), p[4] (angle) deliberately LEFT at
    # their branch predictions: their ground truth needs privileged state.
    return p


def hedge_update(a, phi_pred, phi_real, B, vs,
                 eta=HEDGE_ETA, alpha=HEDGE_ALPHA,
                 clip=HEDGE_LOSS_CLIP):
    delta = np.asarray(phi_real, np.float64) - np.asarray(phi_pred, np.float64)
    delta[[i for i in range(9) if i not in OBSERVABLE]] = 0.0
    losses = []
    for v in vs:
        coef = np.asarray(v, np.float64) * B
        losses.append(float(np.dot(coef, delta) ** 2))
    L = np.minimum(np.asarray(losses, np.float64), float(clip))
    w = np.asarray(a, np.float64) * np.exp(-float(eta) * L)
    w = np.maximum(w, HEDGE_WMIN)
    w = w / w.sum()
    w = (1.0 - float(alpha)) * w + float(alpha) / len(w)
    w = w / w.sum()
    return w, [round(x, 6) for x in L.tolist()]


def polish_rhe(s, st, seq, c_now, err0, W, rng, n_exec,
               full_horizon=False, n=10, iters=1, sigma=24.0, nseg=8):
    Lc = len(seq)
    seg = max(1, Lc // nseg)
    base = np.asarray(seq, np.float64)
    mu = np.zeros(2 * nseg, np.float64)
    sg = float(sigma)

    def roll(delta):
        off = np.zeros((Lc, 2), np.float64)
        for i in range(Lc):
            j = min(i // seg, nseg - 1)
            off[i] = delta[2 * j:2 * j + 2]
        mod = np.clip(base + off, 0.0, 512.0)
        phi, inf = phi_of(s, st, mod, c_now, err0, n_exec, full_horizon)
        sc = -1e9 if phi is None else float(np.dot(W, phi))
        return sc, inf, (mod, phi)

    best = roll(mu)
    for _ in range(int(iters)):
        cand = [mu + rng.normal(0, sg, size=2 * nseg) for _ in range(int(n))]
        scored = [roll(d) for d in cand]
        order = sorted(range(len(cand)), key=lambda i: -scored[i][0])
        if scored[order[0]][0] > best[0]:
            best = scored[order[0]]
        mu = np.mean(np.asarray([cand[i] for i in order[:4]]), axis=0)
        sg *= 0.6
    return best[2][0], float(best[0]), best[1], best[2][1]


def rpr_recovery_sequence(st, n_rpr, phi_deg):
    """Bounded RETREAT + off-goal re-approach from a DIFFERENT contact face.

    Reads ONLY the vision-estimated block centre st[2:4] (the very same
    quantity the frozen contact_primitives uses).  No privileged state, no
    new observation channel, no reward-as-training-label, no learning.

    The push axis is rotated AWAY from the goal direction on purpose: a
    greedy CEM scorer will never select a move that initially lowers
    coverage, which is precisely why COMMITTING to it is a new variable.
    The rotation sign alternates across resets so repeated resets do not
    keep hammering the same contact face.
    """
    c = np.asarray(st[2:4], np.float64)
    d = np.asarray([256.0, 256.0], np.float64) - c
    n = float(np.linalg.norm(d))
    if n > 5.0:
        d = d / n
    else:
        a = float(st[4])
        d = np.array([np.cos(a), np.sin(a)])
    ph = np.deg2rad(float(phi_deg)) * (1.0 if int(n_rpr) % 2 == 0 else -1.0)
    w = np.array([d[0] * np.cos(ph) - d[1] * np.sin(ph),
                  d[0] * np.sin(ph) + d[1] * np.cos(ph)])
    p_far = np.clip(c + w * RPR_STANDOFF, 0.0, 512.0)
    p_near = np.clip(c - w * RPR_THRU, 0.0, 512.0)
    seq = [p_far] * RPR_RETREAT_STEPS + [p_near] * RPR_PUSH_STEPS
    return [np.asarray(x, np.float64) for x in seq]


def run(env, sim, B_demo, DEMO_C, seed,
        dds=True, polish=True, div=True, cp=True, rot_fam=True,
        adapt=True, mp=True, park=True, rotgain=True, hedge=True,
        cliff=True, full_horizon=False, active=None, single=None,
        random_weights=False, diagnose=False, teacher=False,
        eta=HEDGE_ETA, alpha=HEDGE_ALPHA, loss_clip=HEDGE_LOSS_CLIP,
        knn=KNN, m_diverse=M_DIVERSE, horizon=L, exec_steps=EXEC,
        rot_stall=1, polish_n=10, polish_iters=1, polish_sigma=24.0,
        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,
        verbose=False,
        rpr_mode="off", rpr_phi=90.0, rpr_budget=2,
        rpr_window=RPR_WINDOW, rpr_eps=RPR_EPS,
        rpr_gate=RPR_GATE,
        cvr_mode="off", cvr_t_late=10 ** 6,
        cvr_cf_eps=CVR_CF_EPS, cvr_gate=CVR_GATE,
        cvr_budget=CVR_BUDGET, cvr_phi_deg=CVR_PHI_DEG):
    u, s = env.unwrapped, sim.unwrapped
    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))
    rng = np.random.default_rng(int(seed))
    obs, info = env.reset(seed=seed)

    if active is None:
        active = list(range(len(EXPERT_NAMES)))
    if single is not None:
        active = [EXPERT_NAMES.index(single)]
    vs = [np.asarray(EXPERTS[i], np.float64) for i in active]
    names = [EXPERT_NAMES[i] for i in active]
    M = len(vs)
    a = np.ones(M, np.float64) / M
    if random_weights:
        rr = np.random.default_rng(int(seed) + 7771)
        a = rr.uniform(0.2, 1.0, size=M)
        a = a / a.sum()
    hedge_on = bool(hedge) and M > 1 and not teacher and not random_weights

    queue = []
    hold = max_hold = 0
    max_r = r = 0.0
    r_obs = None
    official = success = False
    t_best, best_seen = 0, -1.0
    n_plan = n_abort = n_park = n_escape = n_polish_win = 0
    n_rpr = 0
    last_rpr_t = -10 ** 6
    n_cvr = 0
    n_cfr_veto_pass = 0
    last_pred_peak = -1.0
    rpr_peak = -1.0
    rpr_peak_t = 0
    stall = 0
    flip = 0
    n_diag = n_diag_ok = 0
    ang_err_sum = 0.0
    prev = None
    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_phi = cur_B = None
    cur_rs = []
    best_since = None
    recent = []
    n_hedge = 0
    loss_trace, weight_trace = [], []

    def flush():
        nonlocal cur_pred, cur_start, cur_rs, cur_phi, cur_B, a, n_hedge
        if cur_pred is not None and cur_start is not None and cur_rs \
                and cur_phi is not None:
            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
            if hedge_on and cur_B is not None:
                pr = real_phi(cur_rs, cur_start, cur_phi)
                a, L = hedge_update(a, cur_phi, pr, cur_B, vs,
                                    eta=eta, alpha=alpha, clip=loss_clip)
                loss_trace.append(L)
                weight_trace.append([round(float(x), 4) for x in a])
                n_hedge += 1
        cur_pred, cur_start, cur_rs = None, None, []
        cur_phi, cur_B = None, None

    for t in range(MAX_STEPS):
        im = np.asarray(obs["pixels"], np.uint8)
        agent = np.asarray(obs["agent_pos"], np.float64)
        if teacher:
            st = state_of(u)
        else:
            vp = b75.visual_pose(im)
            cv = (np.array([vp[0], vp[1]], np.float64)
                  if vp is not None else np.array([256.0, 256.0]))
            pp = float(vp[2]) if vp is not None else 0.0
            c0 = float(wrap(pp + BIAS))
            cd = [c0, float(wrap(c0 + np.pi))]
            use_flip = single_frame_flip(s, cv, cd, agent, r_obs, flip)
            st, _cv, _cd, pc = estimate(im, agent, use_flip, prev)
            flip = int(use_flip)
            prev = dict(pc=pc.copy(), agent=agent.copy(),
                        theta=float(st[4]), flip=int(flip))
        if diagnose:
            th_true = float(state_of(u)[4])
            n_diag += 1
            e = abs(float(wrap(th_true - st[4])))
            ang_err_sum += e
            if e < np.pi / 2:
                n_diag_ok += 1

        if park and r >= COV_TH and hold < HOLD_STEPS:
            flush()
            queue = [park_action(st, "hold")] * (HOLD_STEPS + 3)
            best_since = None
            n_park += 1
        elif (str(cvr_mode) != "off" and int(t) >= int(cvr_t_late)
              and float(max_r) < float(cvr_gate)
              and int(n_cvr) < int(cvr_budget)
              and float(last_pred_peak) <= float(max_r) + float(cvr_cf_eps)
              and not queue):
            # ---- v3.39 CVR: counterfactual-vetoed LATE recovery --------
            # The DECISION to intervene is no longer a historical plateau
            # statistic.  last_pred_peak is the planner's OWN exact-replica
            # counterfactual prediction of its best candidate's future peak;
            # if even the planner predicts no self-recovery, the veto lifts
            # and the greedy-never-selected retreat phase is committed.
            flush()
            queue = rpr_recovery_sequence(st, n_cvr, cvr_phi_deg)
            n_cvr += 1
            n_cfr_veto_pass += 1
            last_rpr_t = t
            best_since = None
            picks.append("CVR")
            n_plan += 1
        elif not queue:
            flush()
            c_now = float(r)
            g = min(stall, 3) / 3.0 if adapt else 0.0
            Bc = baseline(g, rotgain=rotgain, aa=True, cliff=cliff)
            W = eff_coeffs(a, Bc, vs)
            cands_a = []
            dc = demo_candidates_plus(B_demo, DEMO_C, obs, st, knn,
                                      m_diverse if dds else 0,
                                      horizon, rng, dds=dds)
            cands_a += dc
            if cp:
                cands_a += [(tg, sq, None)
                            for tg, sq in contact_primitives(st, horizon)]
            if rot_fam and stall >= int(rot_stall):
                cands_a += list(rotation_primitives(st, horizon))
            if not cands_a:
                cands_a = demo_candidates_plus(
                    B_demo, DEMO_C, obs, st, knn, 0, horizon, rng, dds=False)
            err0 = pose_err(st)
            scored = []
            for tag, seq, j in cands_a:
                phi, inf = phi_of(s, st, seq, c_now, err0, exec_steps,
                                  full_horizon)
                sc = -1e9 if phi is None else float(np.dot(W, phi))
                if div and j is not None and j in recent:
                    sc -= 0.06
                scored.append((sc, tag, seq, j, inf, phi))
            scored.sort(key=lambda x: -x[0])
            # ---- LBX depth-2 exact-branch lookahead -----------------
            # For the top-B first-layer candidates, roll the branch out
            # to the state reached after the EXECUTED chunk, then expand
            # a small second-layer primitive set from THAT state.  A
            # two-step trajectory can deliberately give up coverage in
            # step 1 to rotate the T, then recover in step 2 -- a plan
            # a depth-1 greedy scorer can never represent.
            if lookahead and lb_B > 0 and lb_gamma > 0:
                for bi in range(min(int(lb_B), len(scored))):
                    s1, tg, sq, jj, inf1, phi1 = scored[bi]
                    if phi1 is None or s1 < -1e8:
                        continue
                    arr2, _t2 = bcp.rollout(
                        s, st, sq[:exec_steps], unit=True)
                    if len(arr2) == 0:
                        continue
                    st2 = state_of(s)
                    c2 = float(arr2[-1])
                    e2 = pose_err(st2)
                    sec = []
                    for _tg2, _sq2, _j2 in rotation_primitives(
                            st2, horizon):
                        sec.append(_sq2)
                    for _tg2, _sq2 in contact_primitives(st2, horizon):
                        sec.append(_sq2)
                    best2 = -1e9
                    for sq2 in sec[:int(lb_n2)]:
                        p2, _i2 = phi_of(s, st2, sq2, c2, e2,
                                         exec_steps, full_horizon)
                        if p2 is None:
                            continue
                        v2 = float(np.dot(W, p2))
                        if v2 > best2:
                            best2 = v2
                    if best2 > -1e8:
                        scored[bi] = (s1 + float(lb_gamma) * best2,
                                      tg, sq, jj, inf1, phi1)
                scored.sort(key=lambda x: -x[0])
            sc, tag, seq, j, inf, phi = scored[0]
            s1_pure = (float(np.dot(W, phi))
                       if phi is not None else -1e9)
            if polish and phi is not None:
                pmod, psc, pinf, pphi = polish_rhe(
                    s, st, seq, c_now, err0, W, rng, exec_steps,
                    full_horizon=full_horizon, n=polish_n,
                    iters=polish_iters, sigma=polish_sigma)
                if psc > s1_pure + 1e-6:
                    seq, sc, inf, phi = pmod, psc, pinf, pphi
                    n_polish_win += 1
            seq_exec = [np.asarray(x, np.float64) for x in seq[:exec_steps]]
            queue = list(seq_exec)
            cur_pred = inf.get("pred_gain") if inf else None
            cur_start, cur_rs = c_now, []
            cur_phi, cur_B = phi, Bc.copy()
            best_since = c_now
            picks.append(tag)
            if j is not None:
                recent = (recent + [int(j)])[-3:]
            n_plan += 1
            # v3.39 CVR: cache the planner's OWN exact-replica counterfactual
            # future peak.  phi_of() already computed it; NO extra rollout.
            last_pred_peak = (float(inf.get("pred_peak", c_now))
                              if inf else float(c_now))

        act = queue.pop(0) if queue else st[:2]
        obs, r, term, trunc, info = env.step(
            np.clip(act, 0, 512).astype(np.float32))
        r_obs = float(r)
        curve.append(round(r_obs, 4))
        if cur_rs is not None:
            cur_rs.append(r_obs)
        max_r = max(max_r, r_obs)
        if max_r > rpr_peak + float(rpr_eps):
            rpr_peak, rpr_peak_t = max_r, t
        official = official or bool(info.get("is_success", False))
        hold = hold + 1 if r_obs >= COV_TH else 0
        max_hold = max(max_hold, hold)
        if max_r > best_seen + 0.01:
            best_seen, t_best, stall = max_r, t, 0
        _rpr_active = (int(n_rpr) > 0
                       and (t - int(last_rpr_t)) <= RPR_LEN)
        best_since = (None if _rpr_active else
                      (r_obs if best_since is None
                       else max(best_since, r_obs)))

        if mp and queue and best_since is not None \
                and r_obs < best_since - MP_DROP:
            flush()
            queue = []
            best_since = None
            n_abort += 1
        if r_obs < COV_TH and (t - t_best) >= STAGNATION and not queue:
            flush()
            stall += 1
            t_best, n_escape = t, n_escape + 1
        if hold >= HOLD_STEPS:
            success = True
            break
        if term or trunc:
            break
    flush()

    if len(pairs) >= 2:
        pa = np.asarray([x[0] for x in pairs])
        qa = np.asarray([x[1] for x in pairs])
        corr = (float(np.corrcoef(pa, qa)[0, 1])
                if pa.std() > 1e-9 and qa.std() > 1e-9 else None)
    else:
        corr = None
    ml = (np.mean(np.asarray(loss_trace), axis=0).tolist()
          if loss_trace else None)
    return dict(seed=int(seed), success=bool(success), steps=t + 1,
                max_coverage=round(max_r, 4),
                final_coverage=round(float(r), 4),
                max_hold=int(max_hold), official_success=bool(official),
                reached_090=bool(max_r >= COV_TH),
                n_plans=n_plan, n_aborts=n_abort, n_parks=n_park,
                n_escapes=n_escape, n_polish_wins=n_polish_win,
                n_hedge_updates=n_hedge,
                n_rpr=int(n_rpr),
                n_cvr=int(n_cvr),
                n_cfr_veto_pass=int(n_cfr_veto_pass),
                last_pred_peak=round(float(last_pred_peak), 4),
                cvr=dict(mode=str(cvr_mode), t_late=int(cvr_t_late),
                         cf_eps=float(cvr_cf_eps), gate=float(cvr_gate),
                         budget=int(cvr_budget), phi_deg=float(cvr_phi_deg),
                         n_recoveries=int(n_cvr)),
                rpr=dict(mode=str(rpr_mode), phi_deg=float(rpr_phi),
                         budget=int(rpr_budget), gate=float(rpr_gate),
                         n_resets=int(n_rpr),
                         last_reset_t=int(last_rpr_t)),
                expert_names=list(names),
                final_expert_weights=[round(float(x), 4) for x in a],
                mean_expert_loss=[round(float(x), 6) for x in ml]
                if ml is not None else None,
                expert_weight_trace=weight_trace[:40],
                family_picks={tg: picks.count(tg) for tg in sorted(set(picks))},
                final_flip=int(flip),
                diagnosis=dict(enabled=bool(diagnose), n_frames=n_diag,
                               pi_branch_accuracy=round(
                                   n_diag_ok / max(1, n_diag), 4),
                               mean_angle_error_rad=round(
                                   ang_err_sum / max(1, n_diag), 4),
                               note="live true angle read AFTER the fact for "
                                    "diagnostics ONLY; never used in control"),
                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="*", type=int, default=DEV_SEEDS)
    for f in ("dds", "polish", "div", "cp", "rotfam", "adapt", "mp",
              "park", "rotgain", "hedge", "cliff"):
        ap.add_argument("--no-" + f, action="store_true")
    ap.add_argument("--full-horizon", action="store_true")
    ap.add_argument("--single", default=None, choices=EXPERT_NAMES)
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--random-weights", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    ap.add_argument("--teacher", action="store_true")
    ap.add_argument("--eta", type=float, default=HEDGE_ETA)
    ap.add_argument("--alpha", type=float, default=HEDGE_ALPHA)
    ap.add_argument("--loss-clip", type=float, default=HEDGE_LOSS_CLIP)
    ap.add_argument("--knn", type=int, default=KNN)
    ap.add_argument("--m-diverse", type=int, default=M_DIVERSE)
    ap.add_argument("--horizon", type=int, default=L)
    ap.add_argument("--exec", type=int, default=EXEC)
    ap.add_argument("--rot-stall", type=int, default=1)
    ap.add_argument("--no-lookahead", action="store_true")
    ap.add_argument("--lb-B", type=int, default=2)
    ap.add_argument("--lb-gamma", type=float, default=0.70)
    ap.add_argument("--lb-n2", type=int, default=12)
    ap.add_argument("--label", default="LBX")
    ap.add_argument("--rpr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
    ap.add_argument("--cvr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    active = [i for i, n in enumerate(EXPERT_NAMES)
              if n not in args.exclude]
    if not active:
        raise SystemExit("all experts excluded")
    t0 = time.time()
    B_demo, DEMO_C = build()
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    sim = gym.make("gym_pusht/PushT-v0", obs_type="state",
                   render_mode="rgb_array")
    sim.reset(seed=0)
    rows = []
    for sd in args.seeds:
        t1 = time.time()
        row = run(env, sim, B_demo, DEMO_C, sd,
                  dds=not args.no_dds, polish=not args.no_polish,
                  div=not args.no_div, cp=not args.no_cp,
                  rot_fam=not args.no_rotfam, adapt=not args.no_adapt,
                  mp=not args.no_mp, park=not args.no_park,
                  rotgain=not args.no_rotgain, hedge=not args.no_hedge,
                  cliff=not args.no_cliff,
                  full_horizon=args.full_horizon,
                  active=active, single=args.single,
                  random_weights=args.random_weights,
                  diagnose=args.diagnose, teacher=args.teacher,
                  eta=args.eta, alpha=args.alpha, loss_clip=args.loss_clip,
                  knn=args.knn, m_diverse=args.m_diverse,
                  horizon=args.horizon, exec_steps=args.exec,
                  rot_stall=args.rot_stall,
                  lookahead=not args.no_lookahead,
                  lb_B=args.lb_B, lb_gamma=args.lb_gamma,
                  lb_n2=args.lb_n2, verbose=args.verbose,
                  rpr_mode=args.rpr_mode,
                  rpr_phi=RPR_ARMS[args.rpr_mode]["phi_deg"],
                  rpr_budget=RPR_ARMS[args.rpr_mode]["budget"],
                  cvr_mode=args.cvr_mode,
                  cvr_t_late=CVR_ARMS[args.cvr_mode]["t_late"],
                  cvr_phi_deg=CVR_PHI_DEG)
        rows.append(row)
        print("[%s] seed=%d %s maxr=%.3f %.1fs"
              % (args.label, sd, "OK " if row["success"] else "-- ",
                 row["max_coverage"], time.time() - t1), flush=True)
    env.close()
    sim.close()
    ns = sum(x["success"] for x in rows)
    n090 = sum(x["reached_090"] for x in rows)
    acc = [x["diagnosis"]["pi_branch_accuracy"] for x in rows
           if x["diagnosis"]["enabled"]]
    out = dict(version="v3.39 CVR (lineage 110 -> 242 RPR -> 283)",
               script="scripts/283_pusht_cvr.py",
               label=args.label,
               kind=("DEV-only PRIVILEGED-STATE TEACHER (upper bound only)"
                     if args.teacher else "DEV-only VISION-STATE policy"),
               deployable=not args.teacher,
               config=dict(dds=not args.no_dds, polish=not args.no_polish,
                           div=not args.no_div, cp=not args.no_cp,
                           rotfam=not args.no_rotfam,
                           adapt=not args.no_adapt, mp=not args.no_mp,
                           park=not args.no_park,
                           rotgain=not args.no_rotgain,
                           hedge=not args.no_hedge, cliff=not args.no_cliff,
                           full_horizon=args.full_horizon,
                           single=args.single, exclude=args.exclude,
                           random_weights=args.random_weights,
                           diagnose=args.diagnose, teacher=args.teacher,
                           rpr_mode=args.rpr_mode,
                           rpr_arm=RPR_ARMS[args.rpr_mode],
                           cvr_mode=args.cvr_mode,
                           cvr_arm=CVR_ARMS[args.cvr_mode],
                           cvr_cf_eps=CVR_CF_EPS,
                           cvr_gate=CVR_GATE,
                           cvr_budget=CVR_BUDGET,
                           eta=args.eta, alpha=args.alpha,
                           loss_clip=args.loss_clip,
                           knn=args.knn, m_diverse=args.m_diverse,
                           horizon=args.horizon, exec=args.exec,
                           rot_stall=args.rot_stall,
                           lookahead=not args.no_lookahead,
                           lb_B=args.lb_B, lb_gamma=args.lb_gamma,
                           lb_n2=args.lb_n2),
               active_experts=[EXPERT_NAMES[i] for i in active],
               expert_vectors={EXPERT_NAMES[i]: EXPERTS[i]
                               for i in active},
               observable_feature_dims=OBSERVABLE,
               honesty=dict(
                   no_outcome_peeking=True,
                   hedge_feedback="observed scalar reward curve ONLY",
                   unobservable_dims_held_at_prediction=[2, 3, 4],
                   teacher_not_deployable=True,
                   historical_results_not_modified=True),
               dev_seeds=[args.seeds[0], args.seeds[-1]], n=len(rows),
               n_success=ns, success_rate=ns / len(rows),
               n_reached_090=n090,
               mean_max_reward=round(float(np.mean(
                   [x["max_coverage"] for x in rows])), 4),
               mean_pi_branch_accuracy=round(float(np.mean(acc)), 4)
               if acc else None,
               rows=rows, elapsed_s=round(time.time() - t0, 1))
    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" % args.label)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("=== %s %d/%d reached090=%d mmr=%s elapsed=%.1fs -> %s ==="
          % (args.label, ns, len(rows), n090, out["mean_max_reward"],
             out["elapsed_s"], path), flush=True)


if __name__ == "__main__":
    main()
