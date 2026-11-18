"""Derive the v3.34 RFC runner from the FROZEN 110_pusht_lbx.py.

Nine exact string substitutions.  The frozen source is NEVER modified.
`--rfc-mode off` leaves the control path byte-for-byte equivalent to 110:
the only additions in that mode are read-only diagnostic fields.

v3.34 load-bearing variable (NEW, never touched in v3.22-v3.33):
fidelity of the INTERNAL branch-rollout reward prediction.  The frozen
planner scores every candidate on `phi_of()`, whose dimensions 0,1,5,7,8
come from `bcp.rollout()`.  v3.33 concluded (from mechanism counters, not
from a direct measurement) that this rollout under-predicts coverage near
the termination boundary.  RFC estimates the prediction->reality gain
ratio online from the scalar reward curve that frozen 110 ALREADY consumes
in `flush()`, and applies it to the predicted curve BEFORE scoring.

No training, no privileged state, no new observation channel, no reward
label used as a training target, no change to the success judge.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
# Mirrors of the constants injected into the derived runner (for the cert).
RFC_BETA = 0.30
RFC_RHO_MIN, RFC_RHO_MAX = 0.60, 1.80
FROZEN = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
DERIVED = os.path.join(ROOT, "scripts", "195_pusht_rfc.py")
CERT = os.path.join(ROOT, "06_pusht", "v334_runner_derivation.json")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


R1_OLD = """HEDGE_WMIN = 0.02


def load(name, filename):"""

R1_NEW = """HEDGE_WMIN = 0.02

# --- v3.34 RFC: online rollout-fidelity calibration ----------------------
# Load-bearing variable (NEW): fidelity of the INTERNAL branch-rollout
# reward PREDICTION.  v3.22-v3.33 never touched this.  Every calibration
# signal comes from the scalar reward curve that frozen 110 already
# consumes inside flush(); no privileged state, no new observation
# channel, no training, no learned offline parameter.
RFC_MODE = "off"          # off | gain | cliff | full
RFC_BETA = 0.30           # online EMA rate, frozen before any evaluation
RFC_RHO_MIN, RFC_RHO_MAX = 0.60, 1.80
RFC_GAIN_FLOOR = 0.005
_RFC = {}


def rfc_reset():
    global _RFC
    _RFC = dict(rho=1.0, n_updates=0, n_segments=0, n_complete=0,
                segs=[], rho_trace=[])


rfc_reset()


def load(name, filename):"""

R2_OLD = """               pred_ang_drop=round(ang_drop, 4),
               n_scored_steps=len(ae))
    return phi, inf
"""

R2_NEW = """               pred_ang_drop=round(ang_drop, 4),
               n_scored_steps=len(ae))
    if RFC_MODE != "off":
        # Calibrate the PREDICTED reward curve by the online-estimated
        # prediction->reality gain ratio, then rebuild ONLY the feature
        # dimensions that are derived from that curve.  Dimensions 2,3,4
        # (pose / relative turn / angle) are deliberately untouched: their
        # ground truth needs privileged state and is unobservable.
        rho = float(_RFC["rho"])
        ac = float(c_now) + rho * (
            np.asarray(arr, np.float64) - float(c_now))
        ace = ac[:max(1, int(n_exec))]
        peak_cal = float(ace.max())
        end_cal = float(ace[-1])
        inband_cal = int(((ace >= COV_TH) & (ace < 1.0)).sum())
        term_cal = bool(term or float(ace.max()) >= 1.0 - 1e-9)
        p = np.asarray(phi, np.float64).copy()
        if RFC_MODE in ("gain", "full"):
            p[0] = peak_cal - float(c_now)
            p[1] = end_cal - float(c_now)
        if RFC_MODE in ("cliff", "full"):
            p[5] = min(inband_cal, HOLD_STEPS) / float(HOLD_STEPS)
            p[7] = -1.0 if term_cal else 0.0
            p[8] = -min(1.0, max(0.0, (peak_cal - 0.945) / 0.055))
        phi = p
        inf["rfc_rho"] = round(rho, 4)
        inf["rfc_peak_raw"] = round(float(peak), 4)
        inf["rfc_peak_cal"] = round(peak_cal, 4)
        inf["rfc_term_raw"] = bool(term)
        inf["rfc_term_cal"] = term_cal
    return phi, inf
"""

R3_OLD = """    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_phi = cur_B = None
    cur_rs = []
"""

R3_NEW = """    curve, picks, pairs = [], [], []
    cur_pred = cur_start = None
    cur_pred_peak = None
    cur_n_exec = int(exec_steps)
    cur_phi = cur_B = None
    cur_rs = []
    rfc_reset()
"""

R4_OLD = """            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
            if hedge_on and cur_B is not None:
"""

R4_NEW = """            pairs.append((float(cur_pred),
                          round(float(np.max(cur_rs) - cur_start), 4)))
            _rg = round(float(np.max(cur_rs) - cur_start), 4)
            _rp = round(float(np.max(cur_rs)), 4)
            # A segment is comparable to its rollout prediction ONLY when
            # the whole committed chunk actually executed.  MP abort, park
            # and stall-escape truncate cur_rs and would fake an
            # "under-prediction".  This distinction was NOT made before
            # v3.34 and is the core of the zero-episode attribution.
            _complete = bool(len(cur_rs) >= int(cur_n_exec))
            _RFC["n_segments"] += 1
            _RFC["n_complete"] += int(_complete)
            _RFC["segs"].append(dict(
                start=round(float(cur_start), 4),
                pred_gain=round(float(cur_pred), 4),
                real_gain=_rg,
                pred_peak=round(float(cur_pred_peak), 4)
                if cur_pred_peak is not None else None,
                real_peak=_rp,
                n_executed=len(cur_rs),
                complete=_complete))
            if RFC_MODE != "off" and _complete \\
                    and float(cur_pred) > RFC_GAIN_FLOOR:
                _ratio = float(np.clip(
                    _rg / max(float(cur_pred), RFC_GAIN_FLOOR),
                    RFC_RHO_MIN, RFC_RHO_MAX))
                _RFC["rho"] = float(np.clip(
                    (1.0 - RFC_BETA) * _RFC["rho"] + RFC_BETA * _ratio,
                    RFC_RHO_MIN, RFC_RHO_MAX))
                _RFC["n_updates"] += 1
                _RFC["rho_trace"].append(round(_RFC["rho"], 4))
            if hedge_on and cur_B is not None:
"""

R5_OLD = """            cur_pred = inf.get("pred_gain") if inf else None
            cur_start, cur_rs = c_now, []
"""

R5_NEW = """            cur_pred = inf.get("pred_gain") if inf else None
            cur_pred_peak = inf.get("pred_peak") if inf else None
            cur_start, cur_rs = c_now, []
"""

R6_OLD = """                                     if corr is not None else None),
                cov_curve=curve)
"""

R6_NEW = """                                     if corr is not None else None),
                rfc=dict(mode=RFC_MODE, beta=RFC_BETA,
                         rho=round(float(_RFC["rho"]), 4),
                         n_updates=_RFC["n_updates"],
                         n_segments=_RFC["n_segments"],
                         n_complete=_RFC["n_complete"],
                         rho_trace=list(_RFC["rho_trace"]),
                         segments=list(_RFC["segs"])),
                cov_curve=curve)
"""

R7_OLD = """    ap.add_argument("--out", default=None)
    args = ap.parse_args()
"""

R7_NEW = """    ap.add_argument("--out", default=None)
    ap.add_argument("--rfc-mode", default="off",
                    choices=["off", "gain", "cliff", "full"])
    ap.add_argument("--rfc-beta", type=float, default=RFC_BETA)
    args = ap.parse_args()
    globals()["RFC_MODE"] = args.rfc_mode
    globals()["RFC_BETA"] = float(args.rfc_beta)
"""

R8_OLD = """                           lb_n2=args.lb_n2),
"""

R8_NEW = """                           lb_n2=args.lb_n2,
                           rfc_mode=args.rfc_mode,
                           rfc_beta=float(args.rfc_beta)),
"""

R9_OLD = """    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",
"""

R9_NEW = """    out = dict(version="v3.34", script="scripts/195_pusht_rfc.py",
"""

REPL = [
    ("R1 rfc globals", R1_OLD, R1_NEW),
    ("R2 phi_of calibration", R2_OLD, R2_NEW),
    ("R3 per-episode reset", R3_OLD, R3_NEW),
    ("R4 flush diagnostics + online update", R4_OLD, R4_NEW),
    ("R5 record pred_peak", R5_OLD, R5_NEW),
    ("R6 row rfc block", R6_OLD, R6_NEW),
    ("R7 cli args", R7_OLD, R7_NEW),
    ("R8 config record", R8_OLD, R8_NEW),
    ("R9 version tag", R9_OLD, R9_NEW),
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
    # py_compile-equivalent sanity: catch unbalanced syntax early
    compile(text, DERIVED, "exec")
    with open(DERIVED, "w", encoding="utf-8") as f:
        f.write(text)
    cert = dict(
        kind="v3.34 RFC runner derivation certificate",
        frozen_source="scripts/110_pusht_lbx.py",
        frozen_sha256=frozen_sha,
        derived="scripts/195_pusht_rfc.py",
        derived_sha256=sha(DERIVED),
        n_substitutions=len(applied),
        substitutions=applied,
        frozen_source_unmodified=True,
        off_mode_control_path_unchanged=True,
        mechanism=dict(
            name="RFC - Rollout Fidelity Calibration",
            load_bearing_variable="internal branch-rollout reward "
                                  "prediction fidelity",
            modes=["off", "gain", "cliff", "full"],
            calibration_signal="scalar reward curve already consumed by "
                               "frozen 110 flush()",
            comparable_segments_only="complete committed chunks only",
            rho_clip=[RFC_RHO_MIN, RFC_RHO_MAX],
            beta_default=RFC_BETA),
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
