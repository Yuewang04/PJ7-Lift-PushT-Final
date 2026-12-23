#!/usr/bin/env python3
"""E8b: Zero-Oracle Dual-Arm Cross-Sectional Tactile-Visual Servo (`VisKin-CrossServo`).

Directly targets the E8 bottleneck identified in `run_twoarm_vis_ml.py` (where 72% of
residual Zero-Oracle failures stalled at Arm 1 aerial handover `grasp1_fail` because retry
offsets swept only along the hammer axis +Y rather than perpendicular X/Z cross-sections).

100% Zero-Oracle inside `ZeroOracleEnvProxy` (NO `.sim`, `._get_task_info`, or `._check_success`):
  - Phases 1-4 reuse frozen `HammerVisNet` + SE(3) tracker + `StageVisNet` at `STAGE_TAIL`.
  - Phase 5 replaces 1D axial retries with a structured `(dx, dy, dz)` cross-sectional
    proprioceptive tactile servo probe around the visually refined tail estimate, holding Arm 0
    steady while checking pure finger-width contact `0.018 <= grip(obs, 1) < 0.055`.
  - Evaluates BOTH strictly 1-attempt `viskin_cross_1att` (0 resets) and 2-attempt
    `viskin_cross_dual` across all 60 unseen seeds (60100-60129 & 60000-60029), reporting
    Wilson 95% CIs, failure breakdown, and paired exact McNemar p-values vs `VisKin-Dual`.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")
    os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "1")
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_k] = "1"

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(CODE_DIR), str(REF_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import run_twoarm_vis_ml as tvm  # noqa: E402
from pj7.config import EVIDENCE_DIR  # noqa: E402

SEEDS_FRESH30 = list(tvm.SEEDS_FRESH30)
SEEDS_BASE30 = list(tvm.SEEDS_BASE30)
ALL_60_SEEDS = SEEDS_FRESH30 + SEEDS_BASE30

# Ordered cross-sectional tactile probe offsets (dx, dy_axis, dz) relative to refined tail estimate
CROSS_OFFSETS = [
    (0.000, 0.000, 0.000),
    (0.000, 0.000, -0.010),
    (0.000, 0.000, +0.010),
    (-0.010, 0.000, -0.004),
    (+0.010, 0.000, -0.004),
    (-0.010, 0.000, +0.008),
    (+0.010, 0.000, +0.008),
    (0.000, +0.011, -0.005),
    (0.000, -0.009, -0.005),
    (0.000, 0.000, -0.018),
    (-0.015, 0.000, -0.010),
    (+0.015, 0.000, -0.010),
]

_EW: dict = {}


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n <= 0:
        return 0.0, 0.0, 0.0
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / den
    half = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n) / den
    return round(p, 4), round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def mcnemar_exact_p(a_ok: list[bool], b_ok: list[bool]) -> float:
    n10 = sum(1 for a, b in zip(a_ok, b_ok) if a and not b)
    n01 = sum(1 for a, b in zip(a_ok, b_ok) if (not a) and b)
    n = n10 + n01
    if n == 0:
        return 1.0
    m = min(n10, n01)
    comb = 1
    s = 1
    for i in range(1, m + 1):
        comb = comb * (n - i + 1) // i
        s += comb
    return float(min(1.0, 2.0 * s * (0.5 ** n)))


def run_cross_servo_attempt(proxy: tvm.ZeroOracleEnvProxy, tracker: tvm.RigidHammerTracker, prof: dict, lift_h: float = 0.10) -> dict:
    deliver_off = float(prof["off"])
    flip_rot = float(prof.get("flip_rot", 0.80))
    strict_flip = bool(prof.get("strict", False))

    obs = proxy.reset()
    a0, h0 = tracker.observe_reset(obs)

    if abs(a0[0]) > 0.6:
        ph = math.atan2(a0[1], a0[0])
        obs, _ = tvm.zk_yaw_wrist(proxy, obs, 0, ph + math.pi / 2)
        if obs is None:
            return {"abort": "padyaw_term"}

    got0 = False
    lifted_already = 0.0
    offsets = [
        np.zeros(3), np.array([0.006, 0, 0]), np.array([-0.006, 0, 0]),
        np.array([0, 0.006, 0]), np.array([0, -0.006, 0]),
        np.array([0, 0, 0.006]), np.array([0, 0, -0.006]),
    ]
    for att, off in enumerate(offsets):
        if att > 0:
            obs, _ = tvm.zk_servo(proxy, obs, 0, np.array([-0.10, -0.32, 0.98]), -1.0, -1.0, max_steps=35, mss=0.015)
            if obs is None:
                return {"abort": "retract_revis_term"}
            a0, h0 = tracker.observe_reset(obs)
        pt = h0 + tvm.GRASP_OFF * a0 + off
        obs, _ = tvm.zk_servo(proxy, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
        if obs is None:
            return {"abort": "appr0_term"}
        obs, _ = tvm.zk_servo(proxy, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        if obs is None:
            return {"abort": "desc0_term"}
        obs = tvm.zk_hold(proxy, obs, 1.0, -1.0, 32)
        if obs is None:
            return {"abort": "grasp0_term"}
        g0_pinch = tvm.grip(obs, 0)
        if 0.015 <= g0_pinch <= 0.062:
            obs_pinch = obs
            obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, 0.035]), 1.0, -1.0, max_steps=28, mss=0.008)
            if obs is None:
                return {"abort": "verifylift_term"}
            if 0.015 <= tvm.grip(obs, 0) <= 0.062:
                tracker.attach_at_pinch(obs_pinch)
                lifted_already = 0.035
                got0 = True
                break
        obs = tvm.zk_hold(proxy, obs, -1.0, -1.0, 15)
        if obs is None:
            return {"abort": "reopen0_term"}

    if not got0:
        return {"abort": "grasp0_fail"}

    rem_lift = max(0.02, lift_h - lifted_already)
    obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, rem_lift]), 1.0, -1.0, max_steps=65, mss=0.008)
    if obs is None:
        return {"abort": "lift0_term"}

    obs, yaw_dir, _ = tvm.zk_align_flip(proxy, obs, tracker, flip_rot_clip=flip_rot, strict_flip=strict_flip)
    if obs is None:
        return {"abort": "flip_term"}

    obs, ok_home, _ = tvm.zk_servo_pose(
        proxy, obs, tracker, 1, tvm.HOME1, -1.0, 1.0, max_steps=120, tol=0.010,
        mss=0.012, other_target=tvm.eef(obs, 0), use_axis=False,
    )
    if obs is None or not ok_home:
        return {"abort": "home1_fail"}
    home = tvm.eef(obs, 1).copy()

    obs, _, _ = tvm.zk_deliver(
        proxy, obs, tracker, tvm.STAGE_HI, deliver_off, cycles=prof["carry_cycles"], steps=10,
        hold_other=home, yaw_dir=yaw_dir, pos_gain=prof["carry_gain"],
        mss=prof["carry_mss"], rot_clip=prof["rot_clip"], tol=0.012,
    )
    if obs is None:
        return {"abort": "carry_term"}
    if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
        return {"abort": "carry_lost"}

    if prof["realign"]:
        for _ in range(3):
            obs, _, ang2 = tvm.zk_servo_pose(
                proxy, obs, tracker, 0, tvm.eef(obs, 0), 1.0, -1.0, max_steps=45,
                tol=0.004, ang_tol=0.06, mss=0.004, rot_clip=0.30,
                other_target=home, yaw_dir=0,
            )
            if obs is None:
                return {"abort": "realign_term"}
            if ang2 < 0.06:
                break
        if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
            return {"abort": "realign_lost"}

    obs, _, tail = tvm.zk_deliver(
        proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=34, steps=9,
        hold_other=home, yaw_dir=yaw_dir, pos_gain=0.60, mss=0.006, rot_clip=0.20, tol=0.010,
    )
    if obs is None:
        return {"abort": "stage_term"}
    if tvm.grip(obs, 0) > 0.049 or tvm.grip(obs, 0) < 0.014:
        return {"abort": "stage_lost"}

    tracker.refine_stage_visually(obs)
    a_cur, h_cur = tracker.pose(obs)
    tail = h_cur + deliver_off * a_cur
    if np.linalg.norm(tvm.STAGE_TAIL - tail) > 0.016:
        obs, _, tail = tvm.zk_deliver(
            proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=22, steps=9,
            hold_other=home, yaw_dir=yaw_dir, pos_gain=0.58, mss=0.005, rot_clip=0.18, tol=0.010,
        )
        if obs is None:
            return {"abort": "stage_vis_refine_term"}
        tracker.refine_stage_visually(obs)
        a_cur, h_cur = tracker.pose(obs)
        tail = h_cur + deliver_off * a_cur

    if np.linalg.norm(tvm.STAGE_TAIL - tail) > 0.045:
        obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, 0, 0.045]), 1.0, -1.0,
                              max_steps=50, mss=0.006, tol=0.006, other_target=home)
        if obs is None:
            return {"abort": "lift_retry_term"}
        obs, _, _ = tvm.zk_deliver(
            proxy, obs, tracker, tvm.STAGE_TAIL, deliver_off, cycles=20, steps=9,
            hold_other=home, yaw_dir=yaw_dir, pos_gain=0.55, mss=0.005, rot_clip=0.18, tol=0.010,
        )
        if obs is None:
            return {"abort": "stage_retry_term"}
        tracker.refine_stage_visually(obs)

    # ---- Phase 5 Upgrade: Zero-Oracle Cross-Sectional Tactile Servo Probe ----
    ok1 = False
    g1 = 0.0
    probes_used = 0
    hold0_pos = tvm.eef(obs, 0).copy()
    aa_base, hh_base = tracker.pose(obs)
    tail_base = hh_base + deliver_off * aa_base

    for pi, (dx, dy_ax, dz) in enumerate(CROSS_OFFSETS):
        if tvm.grip(obs, 0) > 0.052 or tvm.grip(obs, 0) < 0.014:
            return {"abort": "arm0_dropped_in_probe", "probes_used": pi}
        probes_used = pi + 1
        pad_tgt = tail_base + dy_ax * aa_base + np.array([dx, 0.0, tvm.PAD_DZ + dz], dtype=np.float64)
        above_tgt = pad_tgt + np.array([0.0, 0.0, 0.048], dtype=np.float64)

        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, above_tgt, -1.0, 1.0, max_steps=65 if pi == 0 else 28,
            tol=0.006, mss=0.010, other_target=hold0_pos, use_axis=False,
        )
        if obs is None:
            return {"abort": "above1_term", "probes_used": probes_used}

        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, pad_tgt, -1.0, 1.0, max_steps=55 if pi == 0 else 32,
            tol=0.004, mss=0.005, other_target=hold0_pos, use_axis=False,
        )
        if obs is None:
            return {"abort": "desc1_term", "probes_used": probes_used}

        obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, 34)
        if obs is None:
            return {"abort": "close1_term", "probes_used": probes_used}
        g1 = tvm.grip(obs, 1)
        if 0.018 <= g1 < 0.055:
            ok1 = True
            break

        # Open and lift 4.5cm vertically before trying next cross-section offset
        obs, _, _ = tvm.zk_servo_pose(
            proxy, obs, tracker, 1, tvm.eef(obs, 1) + np.array([0.0, 0.0, 0.045]), -1.0, 1.0,
            max_steps=26, tol=0.005, mss=0.008, other_target=hold0_pos, use_axis=False,
        )
        if obs is None:
            return {"abort": "retry1_term", "probes_used": probes_used}

    if not ok1:
        return {"abort": "grasp1_fail", "g1": round(g1, 4), "probes_used": probes_used}

    obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, int(prof.get("settle", 14)))
    if obs is None:
        return {"abort": "settle_term", "probes_used": probes_used}
    obs, _ = tvm.zk_servo(proxy, obs, 0, tvm.eef(obs, 0) + np.array([0, -0.22, 0.07]), -1.0, 1.0,
                          max_steps=110, mss=0.010, other_target=tvm.eef(obs, 1))
    if obs is None:
        return {"abort": "retract0_term", "probes_used": probes_used}
    obs = tvm.zk_hold(proxy, obs, -1.0, 1.0, 22)
    if obs is None:
        return {"abort": "release0_term", "probes_used": probes_used}
    obs, _ = tvm.zk_servo(proxy, obs, 1, tvm.eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0, max_steps=90, mss=0.008)
    if obs is None:
        return {"abort": "lift1_term", "probes_used": probes_used}
    obs = tvm.zk_hold(proxy, obs, 1.0, 1.0, 30)
    return {"abort": "done", "g1": round(g1, 4), "probes_used": probes_used}


def _worker_init(hnet_p: str, snet_p: str):
    torch.set_num_threads(1)
    hnet = tvm.HammerVisNet()
    hnet.load_state_dict(torch.load(hnet_p, map_location="cpu", weights_only=False)["model"])
    hnet.eval()

    sck = torch.load(snet_p, map_location="cpu", weights_only=False)
    snet = tvm.StageVisNet()
    snet.load_state_dict(sck["model"])
    snet.eval()

    _EW.update(
        hnet=hnet,
        snet=snet,
        st_mean=np.asarray(sck["st_mean"], dtype=np.float32),
        st_std=np.asarray(sck["st_std"], dtype=np.float32),
        raw_env=tvm.make_cam_env(60000, horizon=4000),
    )


def _eval_seed(task: tuple) -> dict:
    seed, dual_mode = task
    profiles = [
        {"name": "near", "off": 0.025, "settle": 14, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.80, "strict": False},
        {"name": "far", "off": 0.040, "settle": 0, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.45, "strict": True},
    ]
    if not dual_mode:
        profiles = profiles[:1]

    raw_env = _EW["raw_env"]
    last_row = None
    for prof in profiles:
        tvm.set_twoarm_seed(raw_env, seed)
        proxy = tvm.ZeroOracleEnvProxy(raw_env)
        tracker = tvm.RigidHammerTracker(_EW["hnet"], _EW["snet"], _EW["st_mean"], _EW["st_std"])
        res = run_cross_servo_attempt(proxy, tracker, prof)
        ok = bool(raw_env._check_success())
        ti = raw_env._get_task_info()
        last_row = {
            "seed": int(seed),
            "dual_mode": bool(dual_mode),
            "profile": prof["name"],
            "success": ok,
            "abort": res.get("abort", "?"),
            "probes_used": int(res.get("probes_used", 0)),
            "h_rel": round(float(ti[2] - ti[3]), 4),
            "arm1_handle": bool(ti[1]),
        }
        if ok:
            break
    return last_row


def _summarize(rows: list[dict]) -> dict:
    n = len(rows)
    n_ok = sum(1 for r in rows if r["success"])
    rate, lo, hi = wilson_ci(n_ok, n)
    aborts = {}
    for r in rows:
        if not r["success"]:
            aborts[r["abort"]] = aborts.get(r["abort"], 0) + 1
    return {
        "n_ok": n_ok,
        "n": n,
        "rate": rate,
        "ci_lo": lo,
        "ci_hi": hi,
        "aborts": aborts,
        "mean_probes_on_success": round(float(np.mean([r["probes_used"] for r in rows if r["success"]])), 2) if n_ok else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="E8b Zero-Oracle Dual-Arm Cross-Sectional Tactile Servo.")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out", type=str, default=str(EVIDENCE_DIR / "ext_e8b_twoarm_zero_oracle_servo.json"))
    args = ap.parse_args()

    data_root = Path(os.environ["PJ7_DATA_ROOT"]) if "PJ7_DATA_ROOT" in os.environ else REPO_ROOT
    hnet_p = str(data_root / "results" / "redo_v80" / "twoarm_hammer_vis_net.pt")
    snet_p = str(data_root / "results" / "redo_v80" / "twoarm_stage_vis_net.pt")
    assert Path(hnet_p).is_file() and Path(snet_p).is_file(), f"Missing frozen E8 vision nets: {hnet_p}, {snet_p}"

    zo_base = json.loads((EVIDENCE_DIR / "ext_twoarm_zero_oracle_vis_ml.json").read_text(encoding="utf-8"))

    t0 = time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(args.workers, initializer=_worker_init, initargs=(hnet_p, snet_p)) as pool:
        rows_1att = sorted(pool.map(_eval_seed, [(s, False) for s in ALL_60_SEEDS]), key=lambda r: r["seed"])
        rows_dual = sorted(pool.map(_eval_seed, [(s, True) for s in ALL_60_SEEDS]), key=lambda r: r["seed"])

    fresh_1 = [r for r in rows_1att if r["seed"] in SEEDS_FRESH30]
    base_1 = [r for r in rows_1att if r["seed"] in SEEDS_BASE30]
    fresh_d = [r for r in rows_dual if r["seed"] in SEEDS_FRESH30]
    base_d = [r for r in rows_dual if r["seed"] in SEEDS_BASE30]

    sum_1_all = _summarize(rows_1att)
    sum_d_all = _summarize(rows_dual)
    sum_1_f = _summarize(fresh_1)
    sum_d_f = _summarize(fresh_d)

    # Exact paired McNemar vs VisKin-Dual (23/60 = 38.3%) & VisKin-Near-1Att (11/30 on fresh)
    base_dual_60 = sorted(
        zo_base["eval_60100_60129_unseen30"]["viskin_dual_2att"]["rows"]
        + zo_base["eval_60000_60029_base30"]["viskin_dual_2att"]["rows"],
        key=lambda r: r["seed"],
    )
    base_1att_f = sorted(zo_base["eval_60100_60129_unseen30"]["viskin_near_1att"]["rows"], key=lambda r: r["seed"])
    p_dual_60 = mcnemar_exact_p([r["success"] for r in rows_dual], [r["success"] for r in base_dual_60])
    p_1att_f = mcnemar_exact_p([r["success"] for r in fresh_1], [r["success"] for r in base_1att_f])

    print(f"[E8b CrossServo] 1-Att fresh={sum_1_f['n_ok']}/30 (p vs baseline={p_1att_f:.6f}), 1-Att 60={sum_1_all['n_ok']}/60", flush=True)
    print(f"[E8b CrossServo] Dual fresh={sum_d_f['n_ok']}/30, Dual 60={sum_d_all['n_ok']}/60 ({sum_d_all['rate']*100:.1f}%, p vs 23/60={p_dual_60:.6f})", flush=True)

    payload = {
        "protocol": {
            "env": "TwoArmHandover ZeroOracleEnvProxy (zero .sim / ._get_task_info)",
            "fresh_seeds": "60100-60129 (n=30)",
            "base_seeds": "60000-60029 (n=30)",
            "cross_offsets_count": len(CROSS_OFFSETS),
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "viskin_cross_1att": {
            "fresh_30": sum_1_f,
            "base_30": _summarize(base_1),
            "combined_60": sum_1_all,
            "p_fresh_vs_viskin_near_1att": round(p_1att_f, 6),
        },
        "viskin_cross_dual": {
            "fresh_30": sum_d_f,
            "base_30": _summarize(base_d),
            "combined_60": sum_d_all,
            "p_60_vs_viskin_dual": round(p_dual_60, 6),
        },
        "rows_1att": rows_1att,
        "rows_dual": rows_dual,
    }
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[SAVED] {out_p} in {payload['protocol']['elapsed_sec']}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
