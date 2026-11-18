#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""241 - derive the v3.37 RPR runner from the FROZEN v3.21 110 runner.

Every edit is an EXACT string replacement on the frozen source
(sha256 d7db4a55...).  The frozen file is never modified.  With
--rpr-mode off the new branch is unreachable and every original statement
is byte-for-byte unchanged, so the off control path is bit-identical.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
HERE = os.path.dirname(os.path.abspath(__file__))
REMOTE = os.path.isfile(os.path.join(ROOT, "scripts", "110_pusht_lbx.py"))
SRC = (os.path.join(ROOT, "scripts", "110_pusht_lbx.py") if REMOTE
       else os.path.join(HERE, "inputs", "110_pusht_lbx.py"))
OUT = (os.path.join(ROOT, "scripts", "242_pusht_rpr.py") if REMOTE
       else os.path.join(HERE, "242_pusht_rpr.py"))
CERT = (os.path.join(ROOT, "06_pusht", "v337_runner_derivation.json")
        if REMOTE else os.path.join(HERE, "v337_runner_derivation.json"))

FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"

REPL = []


def R(name, old, new):
    REPL.append((name, old, new))


# ---- 1. constants -------------------------------------------------------
R("constants",
  "STAGNATION, MP_DROP = 55, 0.15\n",
  '''STAGNATION, MP_DROP = 55, 0.15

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
''')

# ---- 2. recovery primitive (vision-estimated state ONLY) ---------------
R("primitive",
  "def run(env, sim, B_demo, DEMO_C, seed,\n",
  '''def rpr_recovery_sequence(st, n_rpr, phi_deg):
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
''')

# ---- 3. run() signature -------------------------------------------------
R("signature",
  """        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,
        verbose=False):
""",
  """        lookahead=True, lb_B=2, lb_gamma=0.70, lb_n2=12,
        verbose=False,
        rpr_mode="off", rpr_phi=90.0, rpr_budget=2,
        rpr_window=RPR_WINDOW, rpr_eps=RPR_EPS,
        rpr_gate=RPR_GATE):
""")

# ---- 4. counters --------------------------------------------------------
R("counters",
  """    n_plan = n_abort = n_park = n_escape = n_polish_win = 0
    stall = 0
""",
  """    n_plan = n_abort = n_park = n_escape = n_polish_win = 0
    n_rpr = 0
    last_rpr_t = -10 ** 6
    rpr_peak = -1.0
    rpr_peak_t = 0
    stall = 0
""")

# ---- 5. the committed-reset branch -------------------------------------
R("branch",
  """            n_park += 1
        elif not queue:
""",
  """            n_park += 1
        elif (str(rpr_mode) != "off" and float(max_r) < float(rpr_gate)
              and (t - int(rpr_peak_t)) >= int(rpr_window)
              and int(n_rpr) < int(rpr_budget)
              and (t - int(last_rpr_t)) >= RPR_COOLDOWN
              and not queue):
            # ---- v3.37 RPR: COMMITTED physical contact-config reset ----
            flush()
            queue = rpr_recovery_sequence(st, n_rpr, rpr_phi)
            n_rpr += 1
            last_rpr_t = t
            best_since = None
            picks.append("RPR")
            n_plan += 1
        elif not queue:
""")

# ---- 5b. sliding-peak stagnation bookkeeping (observed reward ONLY) ----
R("peak",
  """        max_r = max(max_r, r_obs)
""",
  """        max_r = max(max_r, r_obs)
        if max_r > rpr_peak + float(rpr_eps):
            rpr_peak, rpr_peak_t = max_r, t
""")

# ---- 6. keep MP guard from aborting the deliberately-declining reset ----
R("best_since",
  """        best_since = r_obs if best_since is None else max(best_since, r_obs)
""",
  """        _rpr_active = (int(n_rpr) > 0
                       and (t - int(last_rpr_t)) <= RPR_LEN)
        best_since = (None if _rpr_active else
                      (r_obs if best_since is None
                       else max(best_since, r_obs)))
""")

# ---- 7. row counters ----------------------------------------------------
R("row_counters",
  """                n_hedge_updates=n_hedge,
""",
  """                n_hedge_updates=n_hedge,
                n_rpr=int(n_rpr),
                rpr=dict(mode=str(rpr_mode), phi_deg=float(rpr_phi),
                         budget=int(rpr_budget), gate=float(rpr_gate),
                         n_resets=int(n_rpr),
                         last_reset_t=int(last_rpr_t)),
""")

# ---- 8. CLI -------------------------------------------------------------
R("cli",
  """    ap.add_argument("--label", default="LBX")
""",
  """    ap.add_argument("--label", default="LBX")
    ap.add_argument("--rpr-mode", default="off",
                    choices=["off", "low", "mid", "high"])
""")

# ---- 9. pass params -----------------------------------------------------
R("call",
  """                  lb_B=args.lb_B, lb_gamma=args.lb_gamma,
                  lb_n2=args.lb_n2, verbose=args.verbose)
""",
  """                  lb_B=args.lb_B, lb_gamma=args.lb_gamma,
                  lb_n2=args.lb_n2, verbose=args.verbose,
                  rpr_mode=args.rpr_mode,
                  rpr_phi=RPR_ARMS[args.rpr_mode]["phi_deg"],
                  rpr_budget=RPR_ARMS[args.rpr_mode]["budget"])
""")

# ---- 10. config record --------------------------------------------------
R("config",
  """                           diagnose=args.diagnose, teacher=args.teacher,
""",
  """                           diagnose=args.diagnose, teacher=args.teacher,
                           rpr_mode=args.rpr_mode,
                           rpr_arm=RPR_ARMS[args.rpr_mode],
""")

# ---- 11. version --------------------------------------------------------
R("version",
  """    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",
""",
  """    out = dict(version="v3.37 RPR (derived from frozen v3.21 110)",
               script="scripts/242_pusht_rpr.py",
""")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    raw = open(SRC, "rb").read()
    assert sha(raw) == FROZEN_SHA, "frozen 110 source sha mismatch"
    t = raw.decode("utf-8")
    applied = []
    for name, old, new in REPL:
        n = t.count(old)
        assert n == 1, "anchor %r occurs %d times (expected 1)" % (name, n)
        t = t.replace(old, new, 1)
        applied.append(dict(name=name, old_len=len(old), new_len=len(new)))
    assert "__" not in t.replace("__name__", "").replace("__main__", "")
    out = t.encode("utf-8")
    with open(OUT, "wb") as f:
        f.write(out)
    compile(t, OUT, "exec")
    cert = dict(
        kind="v3.37 RPR runner derivation certificate",
        script="scripts/241_make_rpr_runner.py",
        episodes_run_by_this_script=0,
        frozen_runner="scripts/110_pusht_lbx.py",
        frozen_sha256=FROZEN_SHA,
        derived_runner="scripts/242_pusht_rpr.py",
        derived_sha256=sha(out),
        frozen_bytes=len(raw), derived_bytes=len(out),
        n_exact_replacements=len(applied),
        replacements=applied,
        off_path_note=("rpr_mode='off' makes the new elif unreachable; "
                       "best_since guard reduces to the original expression; "
                       "frozen file untouched."),
        changed_variable=("control state machine: committed physical "
                          "retreat + off-goal re-approach after stagnation"),
        untouched=("candidate library, scoring experts, perception, "
                   "model, action-chunk length, success criterion, "
                   "reward usage, all historical results"),
    )
    with open(CERT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("derived", OUT)
    print("frozen sha", FROZEN_SHA)
    print("derived sha", sha(out))
    print("exact replacements", len(applied))
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
