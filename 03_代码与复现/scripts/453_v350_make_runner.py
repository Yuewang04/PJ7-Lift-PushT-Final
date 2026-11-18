"""v3.50 stage-2: derive 454_pusht_tca.py from FROZEN 110 by exact substitutions.

ZERO episodes. The frozen planner, estimate(), phi_of, hedge, and the success
criterion are byte-untouched. OFF is bit-identical to frozen 110.
"""
from __future__ import annotations

import hashlib
import json
import os
import py_compile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SRC = os.path.join(ROOT, "scripts/110_pusht_lbx.py")
DST = os.path.join(ROOT, "scripts/454_pusht_tca.py")
P = os.path.join(ROOT, "06_pusht")
FROZEN_SHA = "d7db4a55166425426f8d77448caf83c8b380749aebcfbc38f8c44b9d77902170"

src = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(src.encode()).hexdigest() == FROZEN_SHA, "frozen 110 changed!"

SUBS = []

SUBS.append((
    "frozen version tag",
    '    out = dict(version="v3.21", script="scripts/110_pusht_lbx.py",',
    '    out = dict(version="v3.50-TCA", script="scripts/454_pusht_tca.py",'))

SUBS.append((
    "TCA module constants",
    "L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6\n",
    """L, EXEC, KNN, M_DIVERSE = 32, 16, 6, 6

# ---- v3.50 TCA: frozen BEFORE the unique blind test ----
# Structures from ACT (overlapping chunks) + LeRobot (aligned blend of
# eligible future only). No value below is fitted or back-inferred.
TCA_ON = False
TCA_STRIDE = 8
TCA_BLEND_STEPS = 4
TCA_BLEND_WEIGHT = 0.5
TCA_NEVER_MODIFY_COMMITTED = True
"""))

SUBS.append((
    "per-episode TCA state",
    "    queue = []\n    hold = max_hold = 0",
    """    queue = []
    tca_prev_act = None
    tca_boundary_jump = []
    tca_fusion_l2 = []
    tca_n_replans = 0
    tca_n_blend_calls = 0
    hold = max_hold = 0"""))

SUBS.append((
    "reset due flag each step",
    '    for t in range(MAX_STEPS):\n        im = np.asarray(obs["pixels"], np.uint8)',
    '    for t in range(MAX_STEPS):\n        tca_due = False\n        im = np.asarray(obs["pixels"], np.uint8)'))

SUBS.append((
    "overlapping replan trigger",
    "        elif not queue:\n            flush()\n            c_now = float(r)",
    """        elif (not queue) or (TCA_ON and t > 0
                             and t % TCA_STRIDE == 0 and bool(queue)):
            tca_due = TCA_ON and bool(queue)
            flush()
            c_now = float(r)"""))

SUBS.append((
    "aligned blend of eligible future only",
    "            seq_exec = [np.asarray(x, np.float64) for x in seq[:exec_steps]]\n"
    "            queue = list(seq_exec)",
    """            seq_exec = [np.asarray(x, np.float64) for x in seq[:exec_steps]]
            if tca_due:
                old_q = [np.asarray(x, np.float64) for x in queue]
                new_q = list(seq_exec)
                n_ov = min(len(old_q), len(new_q))
                merged = []
                for _i in range(n_ov):
                    _qo = old_q[_i]
                    _qn = new_q[_i]
                    if _i < TCA_BLEND_STEPS:
                        _qb = ((1.0 - TCA_BLEND_WEIGHT) * _qo
                               + TCA_BLEND_WEIGHT * _qn)
                        tca_fusion_l2.append(float(
                            np.linalg.norm(_qb - _qo)))
                        tca_n_blend_calls += 1
                        merged.append(_qb)
                    else:
                        merged.append(_qn)
                if len(new_q) > n_ov:
                    merged.extend(new_q[n_ov:])
                queue = merged
                tca_n_replans += 1
            else:
                queue = list(seq_exec)"""))

SUBS.append((
    "mechanism-level boundary jump metric (observation only)",
    "        act = queue.pop(0) if queue else st[:2]\n"
    "        obs, r, term, trunc, info = env.step(",
    """        act = queue.pop(0) if queue else st[:2]
        _act_v = np.asarray(act, np.float64)
        if tca_prev_act is not None and t > 0 and t % TCA_STRIDE == 0:
            tca_boundary_jump.append(float(
                np.linalg.norm(_act_v - tca_prev_act)))
        tca_prev_act = _act_v.copy()
        obs, r, term, trunc, info = env.step("""))

SUBS.append((
    "result tca field",
    "                cov_curve=curve)",
    """                cov_curve=curve,
                tca=dict(enabled=bool(TCA_ON),
                         stride=int(TCA_STRIDE),
                         blend_steps=int(TCA_BLEND_STEPS),
                         blend_weight=float(TCA_BLEND_WEIGHT),
                         never_modify_committed=True,
                         n_replans=int(tca_n_replans),
                         n_blend_calls=int(tca_n_blend_calls),
                         n_boundary_samples=len(tca_boundary_jump),
                         mean_boundary_jump_l2=round(
                             float(np.mean(tca_boundary_jump)), 4)
                         if tca_boundary_jump else 0.0,
                         max_boundary_jump_l2=round(
                             float(np.max(tca_boundary_jump)), 4)
                         if tca_boundary_jump else 0.0,
                         mean_fusion_l2=round(
                             float(np.mean(tca_fusion_l2)), 4)
                         if tca_fusion_l2 else 0.0,
                         observation_only=True,
                         note="OFF bit-identical to frozen 110; ON fuses "
                              "eligible future only, never a popped action"))"""))

SUBS.append((
    "CLI --tca flag",
    '    ap.add_argument("--label", default="LBX")',
    '    ap.add_argument("--label", default="LBX")\n'
    '    ap.add_argument("--tca", action="store_true")'))

SUBS.append((
    "wire CLI to module flag",
    "    args = ap.parse_args()\n\n    active = [i for i, n in enumerate(EXPERT_NAMES)",
    """    args = ap.parse_args()
    global TCA_ON
    TCA_ON = bool(args.tca)

    active = [i for i, n in enumerate(EXPERT_NAMES)"""))

for label, old, new in SUBS:
    c = src.count(old)
    assert c == 1, "anchor %r matched %d times" % (label, c)
    src = src.replace(old, new, 1)

# Static OFF-equivalence checks (no episode needed)
assert "elif (not queue) or (TCA_ON" in src
assert "queue = list(seq_exec)" in src
assert src.count("b75.visual_pose(im)") == open(SRC, encoding="utf-8").read().count(
    "b75.visual_pose(im)"), "extra vision call introduced"
# The control-relevant lines are untouched except the guarded branch above.
assert "act = queue.pop(0) if queue else st[:2]" in src
assert "np.clip(act, 0, 512).astype(np.float32)" in src

open(DST, "w", encoding="utf-8", newline="\n").write(src)
py_compile.compile(DST, doraise=True)
dst_sha = hashlib.sha256(src.encode()).hexdigest()

cert = {
    "certificate": "V350 RUNNER DERIVATION",
    "episodes_run": 0,
    "frozen_sha256": FROZEN_SHA,
    "derived_sha256": dst_sha,
    "derived_path": "scripts/454_pusht_tca.py",
    "n_substitutions": len(SUBS),
    "substitution_labels": [x[0] for x in SUBS],
    "compile_ok": True,
    "off_equivalence": {
        "TCA_ON_default_False": True,
        "replan_trigger_guarded_by_TCA_ON": True,
        "blend_guarded_by_tca_due": True,
        "tca_due_requires_TCA_ON": True,
        "estimate_untouched": True,
        "phi_of_untouched": True,
        "hedge_untouched": True,
        "success_criterion_untouched": True,
        "zero_extra_vision_calls": True,
        "zero_privileged_state": True,
        "new_fields_are_observation_only": True,
    },
    "contract": {
        "never_modify_popped_action": True,
        "fusion_target": "eligible_future_queue_only",
        "note": "The ON/OFF difference is the WHOLE temporal-composition structure (overlapping replanning + aligned blend), not the blend alone. Prospectively registered as such."
    },
}
json.dump(cert, open(os.path.join(P, "v350_runner_derivation.json"), "w",
                     encoding="utf-8"), ensure_ascii=False, indent=1,
          sort_keys=True)

print("=== V350 RUNNER DERIVATION ===")
print("frozen sha256", FROZEN_SHA[:16])
print("derived sha256", dst_sha[:16])
print("substitutions", len(SUBS), "| compile OK")
print("OFF equivalence: TCA guarded, estimate/phi/hedge/criterion untouched")
print("episodes_run 0")
