#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Derive the v3.35 ASR runner from the FROZEN 110_pusht_lbx.py.

Eight exact string substitutions.  The frozen source is NEVER modified.
`--asr-mode off` leaves the control path byte-for-byte equivalent to 110:
the only additions in that mode are read-only diagnostic fields.

v3.35 load-bearing variable (NEW, never touched in v3.22-v3.34):
the RESOLUTION / SCALE of the CANDIDATE ACTION LIBRARY itself.  Every prior
round changed perception, gating, replan triggers, scoring weights or
action projection, but always scored the SAME three frozen candidate
families.  v3.35 adds a fourth axis -- push stroke magnitude -- by a
homothety about the first waypoint (approach point), so the pusher still
starts outside the T but travels a shorter or longer distance.

Mechanism is a bounded two-stage coarse-to-fine refinement:
  stage 1: score the frozen library verbatim (unchanged);
  stage 2: refine only the top-ASR_TOPK geometric candidates at the
           mode's scale ladder, then merge and re-sort.
No training, no privileged state, no new observation channel, no reward
label used as a training target, no change to the success judge.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
FROZEN = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
DERIVED = os.path.join(ROOT, "scripts", "205_pusht_asr.py")
CERT = os.path.join(ROOT, "06_pusht", "v335_runner_derivation.json")

ASR_TOPK = 6
ASR_LAM_FINE = 0.45
ASR_LAM_MID = 0.70
ASR_LAM_COARSE = 1.30
ASR_ADAPT_HI, ASR_ADAPT_MID = 0.80, 0.55


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


R1_OLD = """HEDGE_WMIN = 0.02


def load(name, filename):"""

R1_NEW = """HEDGE_WMIN = 0.02

# --- v3.35 ASR: candidate ACTION-LIBRARY scale repertoire ---------------
# Load-bearing variable (NEW): the SET of candidate action sequences, not
# how they are scored.  v3.22-v3.34 all inherited demo/contact/rotation
# families verbatim.  Here a bounded second stage refines the top-K
# geometric candidates along a push-STROKE scale ladder.
ASR_MODE = "off"           # off | fine | ladder | adapt
ASR_TOPK = 6               # number of top geometric candidates refined
ASR_LAM_FINE = 0.45        # short stroke (gentle push)
ASR_LAM_MID = 0.70
ASR_LAM_COARSE = 1.30      # long stroke (strong push)
ASR_ADAPT_HI, ASR_ADAPT_MID = 0.80, 0.55
_ASR = {}


def asr_reset():
    global _ASR
    _ASR = dict(n_refinements=0, n_extra_scored=0, n_wins=0,
                lambda_hist={}, chosen_tags=[])


asr_reset()


def asr_scale_seq(seq, lam):
    \"\"\"Homothety about the FIRST waypoint (the approach point).

    p1 is left fixed, so the pusher still approaches from the same side of
    the T; only the stroke p1->p2 is shortened/lengthened.  This never
    teleports the pusher INTO the block and never reads privileged state.
    \"\"\"
    a = np.asarray(seq, np.float64)
    if len(a) == 0 or abs(float(lam) - 1.0) < 1e-9:
        return a
    p1 = a[0].copy()
    return np.clip(p1 + float(lam) * (a - p1), 0.0, 512.0)


def asr_lambdas(c_now):
    \"\"\"Scale ladder.  `adapt` uses ONLY the observable scalar reward.\"\"\"
    if ASR_MODE == "fine":
        return [ASR_LAM_FINE]
    if ASR_MODE == "ladder":
        return [ASR_LAM_FINE, ASR_LAM_MID, ASR_LAM_COARSE]
    if ASR_MODE == "adapt":
        if float(c_now) >= ASR_ADAPT_HI:
            return [ASR_LAM_FINE]
        if float(c_now) >= ASR_ADAPT_MID:
            return [ASR_LAM_MID]
        return [ASR_LAM_COARSE]
    return []


def load(name, filename):"""

R2_OLD = """    loss_trace, weight_trace = [], []

    def flush():"""

R2_NEW = """    loss_trace, weight_trace = [], []
    asr_reset()

    def flush():"""

R3_OLD = """            scored.sort(key=lambda x: -x[0])
            # ---- LBX depth-2 exact-branch lookahead -----------------"""

R3_NEW = """            scored.sort(key=lambda x: -x[0])
            # ---- v3.35 ASR stage 2: coarse-to-fine SCALE refinement ----
            # Stage 1 above scored the FROZEN library verbatim.  Only the
            # top-ASR_TOPK geometric candidates (j is None, i.e. not demo
            # retrieval) get scale variants, so rollout cost is bounded.
            # `off` skips this block entirely -> byte-identical control.
            if ASR_MODE != "off":
                _lams = asr_lambdas(c_now)
                if _lams:
                    _geo = [x for x in scored if x[3] is None]
                    for _s0, _tg0, _sq0, _j0, _i0, _p0 in \\
                            _geo[:int(ASR_TOPK)]:
                        for _lam in _lams:
                            _sqn = asr_scale_seq(_sq0, _lam)
                            _tgn = "%s@s%.2f" % (_tg0, _lam)
                            _pn, _in = phi_of(s, st, _sqn, c_now, err0,
                                              exec_steps, full_horizon)
                            if _pn is None:
                                continue
                            _scn = float(np.dot(W, _pn))
                            scored.append((_scn, _tgn, _sqn, _j0,
                                           _in, _pn))
                            _ASR["n_extra_scored"] += 1
                            _k = str(_lam)
                            _ASR["lambda_hist"][_k] = \\
                                _ASR["lambda_hist"].get(_k, 0) + 1
                    _ASR["n_refinements"] += 1
                    scored.sort(key=lambda x: -x[0])
            # ---- LBX depth-2 exact-branch lookahead -----------------"""

R4_OLD = """            sc, tag, seq, j, inf, phi = scored[0]
            s1_pure = (float(np.dot(W, phi))"""

R4_NEW = """            sc, tag, seq, j, inf, phi = scored[0]
            if ASR_MODE != "off" and "@s" in str(tag):
                _ASR["n_wins"] += 1
                _ASR["chosen_tags"].append(str(tag))
            s1_pure = (float(np.dot(W, phi))"""

R5_OLD = """                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                cov_curve=curve)"""

R5_NEW = """                gain_prediction=dict(n_segments=len(pairs),
                                     pearson_r=round(corr, 4)
                                     if corr is not None else None),
                asr=dict(mode=ASR_MODE, topk=ASR_TOPK,
                         n_refinements=_ASR["n_refinements"],
                         n_extra_scored=_ASR["n_extra_scored"],
                         n_wins=_ASR["n_wins"],
                         lambda_hist=dict(_ASR["lambda_hist"]),
                         chosen_tags=list(_ASR["chosen_tags"])),
                cov_curve=curve)"""

R6_OLD = """    ap.add_argument("--out", default=None)
    args = ap.parse_args()
"""

R6_NEW = """    ap.add_argument("--out", default=None)
    ap.add_argument("--asr-mode", default="off",
                    choices=["off", "fine", "ladder", "adapt"])
    ap.add_argument("--asr-topk", type=int, default=ASR_TOPK)
    args = ap.parse_args()
    globals()["ASR_MODE"] = args.asr_mode
    globals()["ASR_TOPK"] = int(args.asr_topk)
"""

R7_OLD = """                           lb_n2=args.lb_n2),
"""

R7_NEW = """                           lb_n2=args.lb_n2,
                           asr_mode=args.asr_mode,
                           asr_topk=int(args.asr_topk)),
"""

R8_OLD = """    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",
"""

R8_NEW = """    out = dict(version="v3.35", script="scripts/205_pusht_asr.py",
"""

REPL = [
    ("R1 asr globals + helpers", R1_OLD, R1_NEW),
    ("R2 per-episode reset", R2_OLD, R2_NEW),
    ("R3 stage-2 scale refinement", R3_OLD, R3_NEW),
    ("R4 scaled-candidate win counter", R4_OLD, R4_NEW),
    ("R5 row asr block", R5_OLD, R5_NEW),
    ("R6 cli args", R6_OLD, R6_NEW),
    ("R7 config record", R7_OLD, R7_NEW),
    ("R8 version tag", R8_OLD, R8_NEW),
]


def main():
    src = open(FROZEN, encoding="utf-8").read()
    frozen_sha = sha(FROZEN)
    text = src
    applied = []
    for name, old, new in REPL:
        n = text.count(old)
        if n != 1:
            raise SystemExit("ANCHOR FAIL %s: count=%d" % (name, n))
        text = text.replace(old, new, 1)
        applied.append(name)
    compile(text, DERIVED, "exec")
    with open(DERIVED, "w", encoding="utf-8") as f:
        f.write(text)
    cert = dict(
        kind="v3.35 ASR runner derivation certificate",
        frozen_source="scripts/110_pusht_lbx.py",
        frozen_sha256=frozen_sha,
        derived="scripts/205_pusht_asr.py",
        derived_sha256=sha(DERIVED),
        n_substitutions=len(applied),
        substitutions=applied,
        frozen_source_unmodified=True,
        off_mode_control_path_unchanged=True,
        mechanism=dict(
            name="ASR - Adaptive Scale Repertoire",
            load_bearing_variable="candidate ACTION LIBRARY stroke scale / "
                                  "resolution (generation, not selection)",
            untried_by="v3.22-v3.34",
            modes=["off", "fine", "ladder", "adapt"],
            transform="homothety about the first waypoint; approach point "
                      "fixed, stroke p1->p2 scaled",
            lambdas=dict(fine=ASR_LAM_FINE, mid=ASR_LAM_MID,
                         coarse=ASR_LAM_COARSE),
            adapt_bands=dict(hi=ASR_ADAPT_HI, mid=ASR_ADAPT_MID,
                             signal="observable scalar reward c_now ONLY"),
            topk=ASR_TOPK,
            extra_rollouts_per_plan="topk * len(ladder), bounded and "
                                    "independent of library size"),
        motivation="06_pusht/v335_failure_attribution.json: 19/21 frozen "
                   "OFF blind failures never reached 0.90, 0/21 in the "
                   "near-miss band, late-40 max reward 0.5525, and random "
                   "CEM polish wins 72.7% of all plans.",
        honesty=dict(
            training=False,
            privileged_state_read=False,
            new_observation_channel=False,
            reward_used_as_training_label=False,
            success_judge_unchanged=True,
            historical_results_modified=False,
            note="off mode adds read-only diagnostic fields only; scoring, "
                 "action selection, hedge, park and judge are byte-identical "
                 "to frozen 110."))
    with open(CERT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("DERIVED", DERIVED)
    print("frozen_sha", frozen_sha)
    print("derived_sha", cert["derived_sha256"])
    print("substitutions", len(applied), "SYNTAX OK")


if __name__ == "__main__":
    main()
