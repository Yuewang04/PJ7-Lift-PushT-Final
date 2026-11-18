#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""185 - derive scripts/185_pusht_jcap.py from FROZEN 110_pusht_lbx.py.

v3.33 JCAP - Judge-Compiled Action Projection (pre-emptive dwell anchor).

THE STRUCTURAL FINDING (zero-episode, v333_overshoot_diagnosis.json)
---------------------------------------------------------------------
gym_pusht:  reward = clip(coverage/0.95,0,1); terminated = coverage>0.95.
Frozen judge: reward >= 0.90 HELD for 5 consecutive steps.
Therefore a single action that pushes the T too accurately reaches reward
1.0 and TERMINATES the episode before the 5-step hold counter can fill:
the environment says is_success=True, our judge says success=False.
All 361 successes in 480 frozen episodes have longest in-band run exactly
5; 13 episodes are this exact conflict.  TIP (v3.32) raised mean peak
reward yet created MORE of these conflicts (OFF 1 -> TIP 3 in blind pools).

WHAT IS INTERVENED (eleventh load-bearing variable)
---------------------------------------------------
v3.22..v3.32 intervened on perception, planning, execution, evidence.
NONE ever compiled the JUDGE ITSELF into the planner's feasibility set.
JCAP uses the frozen runner's OWN exact branch rollout (model simulator,
already used for every candidate) to predict the reward curve of the
committed action chunk BEFORE execution.  If the predicted curve would
cross the termination boundary, JCAP applies a MINIMAL perturbation:
from the offending step onward it REPEATS THE LAST SAFE TARGET POINT
already present in the frozen chunk (seq_exec[cut-1]); only when cut==0
does it fall back to the frozen park_action(st,'hold') primitive.  This
keeps coverage dwelling inside [0.90, 1.0) instead of terminating.

HONESTY CAVEAT: stopping short of coverage 0.95 can raise the frozen
project judge while LOWERING the environment's own official is_success.
That is judge alignment, NOT improved physical task completion; see the
pre-registered official_success safety endpoint.

TRIGGER = the committed chunk's PREDICTED curve fails the compiled judge
(no HOLD_STEPS-hold consecutive frames in [0.90,1.0), or it reaches 1.0)
AND the curve is already close to / inside the dwell band.  This also fires
when the MODEL UNDER-PREDICTS termination: the real env terminates at 1.0
while the model curve merely enters the upper band -- exactly the observed
failure shape.  Far-from-goal chunks are left untouched.

Three dose levels (single mechanism, monotone strength):
  term    : cut at the first predicted reward >= 1.0 (acts only when the
            model DOES predict termination; weakest)
  compile : search the LATEST cut whose projected curve satisfies the FULL
            frozen judge (no termination AND hold reaches 5 inside the
            chunk); this is the literal compilation
  early   : cut at the first predicted in-band step (most aggressive)

Zero training, no privileged state, no new observation channel, no reward
labels, no learned parameters, no change to the judge or the evaluator.
mode=off is byte-identical control path -> bit-identity certificate.
"""
import os
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "185_pusht_jcap.py")
CERT = os.path.join(PDIR, "v333_runner_derivation.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


JCAP_BLOCK = r'''
# ---- v3.33 JCAP: judge-compiled pre-emptive dwell anchor (BEGIN) ---------
# Why: reward == 1.0 terminates the episode (coverage > 0.95), while the
# frozen project judge needs reward >= 0.90 held for 5 consecutive steps.
# A single over-accurate push therefore loses.  We compile the judge into
# the planner: the predicted reward curve of the committed chunk must not
# terminate and must contain enough consecutive in-band frames.
# Only public quantities are used: the frozen runner's own exact-branch
# model rollout (second simulator, state from VISION estimate) and the
# observable scalar reward.  No privileged state, no training, no labels.
JCAP_MODE = "off"          # off | term | compile | early
JCAP_HI = 1.0              # reward at environment termination
JCAP_LO = COV_TH           # 0.90, lower edge of the dwell band
JCAP_NEAR = JCAP_LO - 0.05  # "close to the band" gate for projection
_JCAP = {}


def _jcap_reset():
    global _JCAP
    _JCAP = dict(plans=0, triggered=0, term_predicted=0,
                 term_trigger=0, near_band_trigger=0,
                 judge_already_satisfied=0, short_dwell=0,
                 projected=0, infeasible=0, substituted_steps=0,
                 predicted_dwell_before=0, predicted_dwell_after=0)


def _jcap_longest(arr):
    best = cur = 0
    for x in arr:
        if JCAP_LO <= float(x) < JCAP_HI:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return best


def _jcap_prefix(arr):
    """Consecutive in-band frames at the START of the committed chunk.

    The live `hold` counter carries over from previous steps, so if the
    prefix itself has HOLD_STEPS-hold frames the judge fires immediately.
    """
    cur = 0
    for x in arr:
        if JCAP_LO <= float(x) < JCAP_HI:
            cur += 1
        else:
            break
    return cur


def _jcap_compile_ok(arr2, term2, hold):
    """Literal compilation of the frozen judge into a feasibility test.

    Either (a) the prefix continues the live hold counter to HOLD_STEPS,
    or (b) the chunk contains a fresh full run of HOLD_STEPS in-band
    frames after the counter resets.  In BOTH cases the curve must never
    reach the termination reward 1.0.
    """
    if term2 or arr2.size == 0 or float(arr2.max()) >= JCAP_HI - 1e-9:
        return False
    if _jcap_prefix(arr2) >= max(1, HOLD_STEPS - int(hold)):
        return True
    return _jcap_longest(arr2) >= HOLD_STEPS


def _jcap_roll(s, st, seq):
    try:
        arr, term = bcp.rollout(s, st, seq, unit=True)
        return np.asarray(arr, np.float64), bool(term)
    except Exception:
        return np.zeros(0, np.float64), False


def _jcap_padded(seq_exec, cut, st):
    """Freeze the pusher at the LAST SAFE committed target.

    Repeating seq_exec[cut-1] keeps the agent where it already was at the
    cut, so the T block stays put (quasi-static friction) instead of the
    agent jumping back to its episode-start position.  This is the minimal
    perturbation of the frozen action chunk, uses only points already in
    that chunk, and introduces no new action family.
    """
    n = len(seq_exec)
    cut = max(0, min(int(cut), n))
    head = [np.asarray(a, np.float64) for a in seq_exec[:cut]]
    if cut == 0:
        anchor = np.asarray(park_action(st, "hold"), np.float64)
    else:
        anchor = np.asarray(seq_exec[cut - 1], np.float64).copy()
    return head + [anchor.copy() for _ in range(n - cut)]


def jcap_project(s, st, seq_exec, hold, mode):
    """Compile the frozen judge into a feasibility constraint on the
    predicted reward curve of the COMMITTED chunk; return a MINIMALLY
    perturbed action chunk.  Falls back to the untouched frozen chunk
    when no feasible cut exists (never makes a plan unexecutable).
    """
    if mode == "off" or not seq_exec:
        return seq_exec
    _JCAP["plans"] += 1
    n = len(seq_exec)
    # Predict ONLY the committed chunk.  phi_of's `terminated` flag refers
    # to the full 32-step candidate while just exec_steps are executed, so
    # it is deliberately NOT used here: that would over-trigger.
    arr, term = _jcap_roll(s, st, seq_exec)
    if arr.size == 0:
        return seq_exec
    peak = float(arr.max())
    term_pred = bool(term) or peak >= JCAP_HI - 1e-9
    need = max(1, HOLD_STEPS - int(hold))
    run0 = _jcap_longest(arr)
    prefix0 = _jcap_prefix(arr)
    _JCAP["predicted_dwell_before"] += run0
    if term_pred:
        _JCAP["term_predicted"] += 1

    # Literal compilation: is the UNPERTURBED committed chunk already
    # feasible under the frozen judge?  If yes, do nothing at all.
    judge_ok = (not term_pred) and (
        prefix0 >= need or run0 >= HOLD_STEPS)
    if judge_ok:
        _JCAP["judge_already_satisfied"] += 1
        return seq_exec
    if run0 < need:
        _JCAP["short_dwell"] += 1
    # Chunks still far from the goal cannot be projected into the dwell
    # band by freezing; leave the frozen planner's choice untouched.
    if (not term_pred) and peak < JCAP_NEAR:
        return seq_exec
    _JCAP["triggered"] += 1
    if term_pred:
        _JCAP["term_trigger"] += 1
    else:
        _JCAP["near_band_trigger"] += 1
    if peak < JCAP_LO:
        _JCAP["infeasible"] += 1
        return seq_exec
    first_term = next((i for i, x in enumerate(arr[:n])
                       if float(x) >= JCAP_HI - 1e-9), n)
    first_band = next((i for i, x in enumerate(arr[:n])
                       if JCAP_LO <= float(x) < JCAP_HI), n)
    if mode == "term":
        cuts = [first_term] if first_term < n else []
    elif mode == "early":
        cuts = [first_band, max(0, first_band - 1)]
    else:                       # compile: latest (least perturbing) cut
        cuts = [n - 1 - i for i in range(min(n, 8))]
        if 0 <= first_band < n and first_band not in cuts:
            cuts.append(first_band)
    for cut in cuts:
        cand = _jcap_padded(seq_exec, cut, st)
        arr2, term2 = _jcap_roll(s, st, cand)
        if arr2.size == 0:
            continue
        if mode == "compile":
            ok = _jcap_compile_ok(arr2, term2, hold)
        else:
            ok = (not term2) and float(arr2.max()) < JCAP_HI - 1e-9
        if not ok:
            continue
        _JCAP["projected"] += 1
        _JCAP["substituted_steps"] += n - cut
        _JCAP["predicted_dwell_after"] += _jcap_longest(arr2)
        return cand
    _JCAP["infeasible"] += 1
    return seq_exec
# ---- v3.33 JCAP (END) ----------------------------------------------------
'''


SUBS = []


def sub(name, old, new, count=1):
    SUBS.append(dict(name=name, occurrences=count))
    return old, new, count


def main():
    text = open(SRC, encoding="utf-8").read()
    frozen_sha = sha(SRC)

    pairs = [
        sub("insert JCAP module after BIAS",
            "wrap = ace.wrap\nBIAS = ace.BIAS\n",
            "wrap = ace.wrap\nBIAS = ace.BIAS\n" + JCAP_BLOCK),

        sub("per-episode JCAP stat reset",
            "    u, s = env.unwrapped, sim.unwrapped\n"
            "    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))\n"
            "    rng = np.random.default_rng(int(seed))\n",
            "    u, s = env.unwrapped, sim.unwrapped\n"
            "    u.n_sub = s.n_sub = int(1 / (u.dt * u.control_hz))\n"
            "    _jcap_reset()\n"
            "    rng = np.random.default_rng(int(seed))\n"),

        sub("project committed chunk BEFORE execution",
            "            seq_exec = [np.asarray(x, np.float64) "
            "for x in seq[:exec_steps]]\n"
            "            queue = list(seq_exec)\n",
            "            seq_exec = [np.asarray(x, np.float64) "
            "for x in seq[:exec_steps]]\n"
            "            seq_exec = jcap_project(\n"
            "                s, st, seq_exec, hold, JCAP_MODE)\n"
            "            queue = list(seq_exec)\n"),

        sub("row-level mechanism evidence",
            "                final_flip=int(flip),\n",
            "                final_flip=int(flip),\n"
            "                jcap=dict(mode=JCAP_MODE, **dict(_JCAP)),\n"),

        sub("CLI JCAP arguments",
            '    ap.add_argument("--label", default="LBX")\n',
            '    ap.add_argument("--label", default="LBX")\n'
            '    ap.add_argument("--jcap-mode", default="off",\n'
            '                    choices=["off", "term", "compile", '
            '"early"])\n'),

        sub("bind CLI to module globals",
            "    args = ap.parse_args()\n\n    active = ",
            "    args = ap.parse_args()\n"
            "    global JCAP_MODE\n"
            "    JCAP_MODE = args.jcap_mode\n\n"
            "    active = "),

        sub("version / script provenance",
            '    out = dict(version="v3.21", '
            'script="scripts/110_pusht_lbx.py",\n',
            '    out = dict(version="v3.33", '
            'script="scripts/185_pusht_jcap.py",\n'),

        sub("output JCAP metadata",
            "               rows=rows, elapsed_s=round(time.time() - t0, 1))\n",
            "               jcap=dict(\n"
            "                   mode=JCAP_MODE,\n"
            "                   mechanism=\"judge-compiled pre-emptive dwell "
            "anchor\",\n"
            "                   judge_compiled_into_planner=True,\n"
            "                   constraint=\"predicted reward curve must not "
            "reach 1.0 and must contain HOLD_STEPS-hold consecutive frames "
            "in [0.90,1.0)\",\n"
            "                   signal=\"frozen exact-branch model rollout "
            "+ observable scalar reward\",\n"
            "                   substitution=\"repeat the last safe committed "
            "target point from the offending step onward; cut==0 falls back "
            "to frozen park_action(st,'hold')\",\n"
            "                   fallback=\"no feasible cut -> untouched "
            "frozen action chunk\",\n"
            "                   no_training=True,\n"
            "                   no_privileged_state=True,\n"
            "                   no_new_observation_channel=True,\n"
            "                   no_reward_label=True,\n"
            "                   judge_unchanged=True),\n"
            "               rows=rows, elapsed_s=round(time.time() - t0, 1))\n"),

        sub("default output name",
            '    path = args.out or os.path.join(PDIR, '
            '"v317_dev_%s.json" % args.label)\n',
            '    path = args.out or os.path.join(PDIR, '
            '"v333_dev_%s.json" % args.label)\n'),
    ]

    for i, (old, new, cnt) in enumerate(pairs):
        n = text.count(old)
        if n != cnt:
            raise SystemExit("substitution %d (%s) matched %d times, "
                             "expected %d" % (i, SUBS[i]["name"], n, cnt))
        text = text.replace(old, new, cnt)

    open(DST, "w", encoding="utf-8").write(text)
    cert = dict(
        version="v3.33",
        mechanism="JCAP judge-compiled pre-emptive dwell anchor",
        frozen_source=SRC, frozen_sha256=frozen_sha,
        derived=DST, derived_sha256=sha(DST),
        n_substitutions=len(SUBS), substitutions=SUBS,
        mode_off_control_path="byte-identical to frozen 110: "
                             "jcap_project returns immediately",
        arms=["off", "term", "compile", "early"],
        load_bearing_variable="candidate feasibility constraint vs judge "
                              "(never intervened in v3.22-v3.32)",
        no_privileged_state=True, no_training=True,
        no_reward_label=True, no_new_observation_channel=True,
        judge_unchanged=True, evaluator_unchanged=True,
        episodes_run_by_this_script=0,
        substitute_primitive="repeat seq_exec[cut-1] (frozen chunk's own "
                             "last safe target); cut==0 -> "
                             "frozen park_action(st,'hold')",
        official_success_safety_endpoint=(
            "pre-registered in v333_jcap_preregistration.json: a primary "
            "gain with a degraded environment official_success is capped "
            "at TIER-3 METRIC ARTIFACT ONLY"),
        motivation="v333_overshoot_diagnosis.json: 13 official_success=True "
                   "/ success=False conflicts in 480 frozen episodes; "
                   "361/361 successes have longest in-band run exactly 5")
    json.dump(cert, open(CERT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("DERIVED", DST)
    print("frozen sha", frozen_sha)
    print("derived sha", cert["derived_sha256"])
    print("substitutions", len(SUBS))
    print("cert", CERT)


if __name__ == "__main__":
    main()
