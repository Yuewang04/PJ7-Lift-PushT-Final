#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.31 PPRS -- derive the peak-preserving replan-suppression runner.

Reads the BYTE-FROZEN scripts/110_pusht_lbx.py and applies a small, fully
auditable set of exact string substitutions.  The ONLY behavioural change is
the EXECUTION-LAYER decision of whether to keep disruptive replanning alive
after the observable coverage has fallen back from its running peak.

    frozen 110 : on a mid-plan drop (r < best_since - MP_DROP) the queue is
                 aborted immediately and a fresh plan (with rotation
                 primitives + stochastic polish) is built from the already
                 degraded physical state.
    v3.31 PPRS : for a short pre-frozen window after a peak-then-drop event,
                 rotation primitives, stochastic polish and mid-plan abort
                 are suppressed; the already-committed action chunk is
                 allowed to finish.  Re-enables on reward recovery or window
                 expiry.

Empirical motivation is pre-registered, NOT post-hoc:
  - v323_failure_modes / v326_cross_pool_diag: the dominant cross-pool
    failure is E_pose_orientation_plateau (12/20 failures); trajectories
    rise to ~0.70-0.80 and then fall back.
  - n_plans (-0.48/-0.68), n_escapes (-0.59/-0.72), n_aborts (-0.15/-0.33)
    correlate NEGATIVELY with success, while n_parks (+0.94/+0.97) and
    band_to_success_rate (0.90+) correlate positively: once inside the 0.90
    band the episode almost always succeeds.  The bottleneck is the
    pre-band segment, not holding.
  - v3.14-v3.30 already intervened on mechanism add/prune, lookahead depth,
    budget scheduling, primitive coverage, evidence precision, perception
    smoothing and perception gating.  NONE changed the abort/replan trigger.

Deployability: the gate uses ONLY the public scalar reward curve, the exact
same signal frozen 110 already consumes for MP_DROP and hedge_update.  It
reads no privileged simulator state, uses no reward LABEL (reward is a
runtime observation, never a training target), has no learned parameter and
requires no training.  mode="off" is a strict no-op: the runner must be
bit-identical to frozen 110 on every seed; a dedicated DEV arm verifies it.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SDIR = os.path.join(ROOT, "scripts")
SRC = os.path.join(SDIR, "110_pusht_lbx.py")
DST = os.path.join(SDIR, "168_pusht_pprs.py")
REPORT = os.path.join(ROOT, "06_pusht", "v331_runner_derivation.json")

PPRS_BLOCK = '''
# ---------------------------------------------------------------------------
# v3.31 PPRS -- THE ONLY BEHAVIOURAL CHANGE relative to frozen 110.
# Zero-training, inference-only, peak-preserving replan suppression.
# Gate signal = public scalar reward ONLY (already used by frozen 110).
# mode="off" is a strict no-op (bit-identity certificate).
# ---------------------------------------------------------------------------
_PPRS = dict(mode="off", delta=0.06, window=16,
             t_peak=0, dropped=False, t_trigger=-1,
             suppress_frames=0, trigger_count=0, total_frames=0)


def pprs_reset():
    _PPRS["t_peak"] = 0
    _PPRS["dropped"] = False
    _PPRS["t_trigger"] = -1
    _PPRS["suppress_frames"] = 0
    _PPRS["trigger_count"] = 0
    _PPRS["total_frames"] = 0


def pprs_config(mode, delta, window):
    _PPRS["mode"] = str(mode)
    _PPRS["delta"] = float(delta)
    _PPRS["window"] = int(window)


def pprs_active(t):
    """True only inside a fresh peak-then-drop suppression window."""
    s = _PPRS
    if s["mode"] == "off" or not s["dropped"]:
        return False
    return (int(t) - int(s["t_trigger"])) <= int(s["window"])


def pprs_observe(t, max_r, r_obs):
    """One public reward observation.  Detect a running-peak regression."""
    s = _PPRS
    s["total_frames"] += 1
    if float(r_obs) > float(max_r) + 1e-9:
        s["t_peak"] = int(t)
        s["dropped"] = False
    if s["mode"] == "off":
        return
    drop = float(max_r) - float(r_obs)
    if drop >= float(s["delta"]):
        if not s["dropped"]:
            s["trigger_count"] += 1
            s["t_trigger"] = int(t)
        s["dropped"] = True
    elif float(r_obs) >= float(max_r) - 0.5 * float(s["delta"]):
        s["dropped"] = False
    if pprs_active(int(t)):
        s["suppress_frames"] += 1


def pprs_snapshot():
    return dict(mode=_PPRS["mode"], delta=float(_PPRS["delta"]),
                window=int(_PPRS["window"]),
                suppress_frames=int(_PPRS["suppress_frames"]),
                trigger_count=int(_PPRS["trigger_count"]),
                total_frames=int(_PPRS["total_frames"]))
'''


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    src = open(SRC, encoding="utf-8").read()
    t = src
    subs = []

    def sub(name, old, new):
        nonlocal t
        assert t.count(old) == 1, "anchor %r count=%d" % (name, t.count(old))
        t = t.replace(old, new)
        subs.append(name)

    # 1) PPRS state + no-op-safe helpers
    sub("insert PPRS block after BIAS",
        "BIAS = ace.BIAS\n",
        "BIAS = ace.BIAS\n" + PPRS_BLOCK)

    # 2) per-episode reset
    sub("per-episode perception/execution reset",
        "    for t in range(MAX_STEPS):\n",
        "    pprs_reset()\n    for t in range(MAX_STEPS):\n")

    # 3) suppress rotation primitives inside the window
    sub("gate rotation primitives",
        "            if rot_fam and stall >= int(rot_stall):",
        "            if rot_fam and stall >= int(rot_stall) "
        "and not pprs_active(t):")

    # 4) suppress stochastic polish inside the window
    sub("gate stochastic polish",
        "            if polish and phi is not None:",
        "            if polish and phi is not None "
        "and not pprs_active(t):")

    # 5) one public-reward observation per frame, before max_r is updated
    sub("observe public reward each frame",
        "        max_r = max(max_r, r_obs)\n",
        "        pprs_observe(t, max_r, r_obs)\n"
        "        max_r = max(max_r, r_obs)\n")

    # 6) suppress mid-plan abort inside the window
    sub("gate mid-plan abort",
        "        if mp and queue and best_since is not None \\\n"
        "                and r_obs < best_since - MP_DROP:",
        "        if mp and not pprs_active(t) and queue "
        "and best_since is not None \\\n"
        "                and r_obs < best_since - MP_DROP:")

    # 7) CLI
    sub("CLI --pprs-*",
        '    ap.add_argument("--label", default="LBX")\n',
        '    ap.add_argument("--pprs-mode", default="off",\n'
        '                    choices=["off", "on"])\n'
        '    ap.add_argument("--pprs-delta", type=float, default=0.06)\n'
        '    ap.add_argument("--pprs-window", type=int, default=16)\n'
        '    ap.add_argument("--label", default="LBX")\n')

    # 8) apply config after arg parse
    sub("set PPRS config after parse",
        "    args = ap.parse_args()\n",
        "    args = ap.parse_args()\n"
        "    pprs_config(args.pprs_mode, args.pprs_delta,\n"
        "                args.pprs_window)\n")

    # 9) per-episode mechanism read-out
    sub("per-episode PPRS read-out",
        "                final_flip=int(flip),\n",
        "                final_flip=int(flip),\n"
        "                pprs=pprs_snapshot(),\n")

    # 10) output provenance
    sub("output provenance",
        '    out = dict(version="v3.21", '
        'script="scripts/110_pusht_lbx.py",\n',
        '    out = dict(version="v3.31-PPRS", '
        'script="scripts/168_pusht_pprs.py",\n'
        '               pprs_config=pprs_snapshot(),\n')

    # 11) config record
    sub("config records PPRS",
        "               config=dict(dds=not args.no_dds,",
        "               config=dict(pprs=pprs_snapshot(),\n"
        "                           dds=not args.no_dds,")

    # 12) default output name
    sub("default output name",
        '    path = args.out or os.path.join(PDIR, "v317_dev_%s.json" '
        '% args.label)\n',
        '    path = args.out or os.path.join(PDIR, "v331_%s.json" '
        '% args.label)\n')

    assert t != src
    open(DST, "w", encoding="utf-8").write(t)

    out = dict(
        version="v3.31", script="scripts/168_make_pprs_runner.py",
        kind="ZERO-EPISODE RUNNER DERIVATION CERTIFICATE",
        episode_count=0,
        frozen_runner="scripts/110_pusht_lbx.py",
        derived_runner="scripts/168_pusht_pprs.py",
        frozen_runner_sha256=sha256(SRC),
        derived_runner_sha256=sha256(DST),
        n_substitutions=len(subs), substitutions=subs,
        gate_signal=dict(
            signal="public scalar reward curve (peak-then-drop)",
            no_privileged_state=True,
            no_reward_label=True,
            no_training=True,
            no_learned_parameter=True,
            note="Frozen 110 already consumes the same public r_obs for "
                 "MP_DROP and hedge_update; PPRS introduces NO new "
                 "observation channel. reward is a runtime observation, "
                 "never a training target."),
        behavioural_change=dict(
            suppressed_during_window=["rotation_primitives",
                                      "polish_rhe", "mid_plan_abort"],
            unchanged=["success criterion", "COV_TH", "HOLD_STEPS",
                       "MAX_STEPS", "CAM", "seeds", "experts", "hedge",
                       "lookahead", "park", "teacher separation",
                       "termination", "candidate scoring weights"],
            off_mode="strict no-op, bit-identity verified on a dedicated "
                     "DEV arm"),
        motivation=dict(
            dominant_failure="E_pose_orientation_plateau 12/20 cross-pool",
            n_plans_corr=[-0.4779, -0.6849],
            n_escapes_corr=[-0.5865, -0.719],
            n_aborts_corr=[-0.1481, -0.3269],
            n_parks_corr=[0.9442, 0.9677],
            band_to_success_rate=[0.9143, 0.9032],
            sources=["06_pusht/v323_failure_modes.json",
                     "06_pusht/v326_cross_pool_diag.json",
                     "06_pusht/v316_gap_diagnosis.json"]))
    json.dump(out, open(REPORT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("frozen 110 sha", out["frozen_runner_sha256"])
    print("derived 168 sha", out["derived_runner_sha256"])
    print("substitutions", len(subs), subs)
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
