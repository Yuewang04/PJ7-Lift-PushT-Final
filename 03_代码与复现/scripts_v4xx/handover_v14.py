"""Two-arm handover v14 -- v13 wrist pose loop + grasp the HANDLE (not the head).

Facts re-measured on this stack:
  * table top site is at y=-0.45; eef0 reset y=-0.356, eef1 reset y=+0.361
    (earlier hand-written targets near y=0 were already the two-arm overlap band).
  * |handle - head| = 0.1018 m; at reset the axis is (-0.29, 0.957, 0) i.e. +y.
  * after grasp+lift the axis drifts to (-0.436, 0.894, 0.105) -> 26.6 deg off y.
    arm1's finger pads close along world x, so the handle MUST lie near y to sit
    between the pads. v4..v12 only feedbacked position, never the axis.
  * wrist response (measured, holding the hammer): rot[5] -> world +z, 0.021 rad
    per step at |a|=1; rot[4] -> world -x, 0.016 rad per step; rot[3] weak/coupled.
    => usable ANG gain ~0.015 rad/step/unit, closed loop handles the coupling.
"""
import json, argparse
import numpy as np
import robosuite as suite

GAIN = 0.0111
ANG = 0.015
PAD_DZ = 0.0037
HANDOVER_EEF1 = np.array([0.0, -0.010, 0.9463])   # arm1 eef so pads sit at z=0.95
AXIS_T = np.array([0.0, 1.0, 0.0])
GRASP_OFF = -0.030    # pinch the handle slightly head-side, leaving the far half free for arm1
DELIVER_OFF = 0.060   # the point on the handle that is handed to arm1


def base_map(arm, dw):
    if arm == 0:
        return np.array([dw[1], -dw[0], dw[2]])
    return np.array([-dw[1], dw[0], dw[2]])


def make_env(seed=60000):
    env = suite.make(env_name="TwoArmHandover", robots=["Panda", "Panda"],
                     has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, control_freq=20, horizon=1500)
    env.rng = np.random.default_rng(int(seed))
    pi = getattr(env, "placement_initializer", None)
    if pi is not None:
        pi.rng = env.rng
        for s in getattr(pi, "samplers", {}).values():
            s.rng = env.rng
    np.random.seed(int(seed))
    return env


def eef(o, a): return np.asarray(o["robot%d_eef_pos" % a], dtype=np.float64)
def grip(o, a): return float(np.sum(np.abs(np.asarray(o["robot%d_gripper_qpos" % a]))))


def geom(sim, n): return sim.data.geom_xpos[sim.model.geom_name2id(n)].copy()


def hammer_axis(sim):
    h = geom(sim, "hammer_handle"); hd = geom(sim, "hammer_head")
    v = h - hd
    return v / max(np.linalg.norm(v), 1e-9), h, hd


def step_safe(env, a):
    try:
        o, r, done, info = env.step(a)
        return o, bool(done)
    except Exception:
        return None, True


def _delta(err, mss):
    d = np.linalg.norm(err)
    if d < 1e-9: return np.zeros(3)
    return err / d * min(d, mss)


def servo(env, obs, arm, target, g_arm, g_other, max_steps=120, tol=0.006,
          mss=0.012, other_target=None):
    target = np.asarray(target, dtype=np.float64)
    ot = None if other_target is None else np.asarray(other_target, dtype=np.float64)
    for _ in range(max_steps):
        if obs is None: return obs, False
        err = target - eef(obs, arm)
        if np.linalg.norm(err) < tol: break
        a = np.zeros(14)
        a[arm * 7:arm * 7 + 3] = np.clip(base_map(arm, _delta(err, mss)) / GAIN, -1, 1)
        a[arm * 7 + 6] = g_arm
        if ot is not None:
            oerr = ot - eef(obs, 1 - arm)
            a[(1 - arm) * 7:(1 - arm) * 7 + 3] = np.clip(base_map(1 - arm, _delta(oerr, mss)) / GAIN, -1, 1)
        a[(1 - arm) * 7 + 6] = g_other
        obs, done = step_safe(env, a)
        if done: return obs, False
    if obs is None: return None, False
    return obs, bool(np.linalg.norm(target - eef(obs, arm)) < tol * 2.5)


def servo_pose(env, obs, arm, pos_target, g_arm, g_other, axis_target=AXIS_T,
               max_steps=120, tol=0.006, ang_tol=0.14, mss=0.008, other_target=None,
               use_axis=True):
    """Servo `arm` to `pos_target` AND drive the hammer axis to `axis_target`."""
    pos_target = np.asarray(pos_target, dtype=np.float64)
    ang = 9.9
    for _ in range(max_steps):
        if obs is None: return obs, False, ang
        perr = pos_target - eef(obs, arm)
        d = float(np.linalg.norm(perr))
        if use_axis:
            a_, h, hd = hammer_axis(env.sim)
            e = np.cross(a_, axis_target)
            ang = float(np.linalg.norm(e))
        if d < tol and (not use_axis or ang < ang_tol):
            return obs, True, ang
        act = np.zeros(14)
        act[arm * 7:arm * 7 + 3] = np.clip(base_map(arm, _delta(perr, mss)) / GAIN, -1, 1)
        if use_axis:
            act[arm * 7 + 3:arm * 7 + 6] = np.clip(base_map(arm, e) / ANG, -0.45, 0.45)
        act[arm * 7 + 6] = g_arm
        if other_target is not None:
            oerr = np.asarray(other_target, dtype=np.float64) - eef(obs, 1 - arm)
            act[(1 - arm) * 7:(1 - arm) * 7 + 3] = np.clip(
                base_map(1 - arm, _delta(oerr, mss)) / GAIN, -1, 1)
        act[(1 - arm) * 7 + 6] = g_other
        obs, done = step_safe(env, act)
        if done: return obs, False, ang
    return obs, False, ang


def hold(env, obs, g0, g1, steps):
    for _ in range(steps):
        if obs is None: return obs
        a = np.zeros(14); a[6] = g0; a[13] = g1
        obs, done = step_safe(env, a)
        if done: return None
    return obs


def deliver(env, obs, park, cycles=24, steps=8, tol=0.006, align=True, verbose=False, off=None):
    if off is None: off = DELIVER_OFF
    """Alternating dual-arm servo: arm0 drives the HANDLE CENTRE onto arm1's pad
    midpoint while both the axis and arm1's park pose are actively held."""
    sim = env.sim
    ok, h = False, None
    for c in range(cycles):
        if obs is None: return obs, False, None
        a_, h, _ = hammer_axis(sim)
        tgt = park + np.array([0.0, 0.0, PAD_DZ])
        err = tgt - (h + off * a_)
        if np.linalg.norm(err) < tol:
            ok = True; break
        # keep the waiting hand exactly at park
        obs, _ = servo(env, obs, 1, park, -1.0, 1.0, max_steps=steps, tol=0.002, mss=0.010)
        if obs is None: return None, False, None
        a_, h, _ = hammer_axis(sim)
        err = tgt - (h + off * a_)
        obs, _, ang = servo_pose(env, obs, 0, eef(obs, 0) + err, 1.0, -1.0,
                                 max_steps=steps, tol=0.003, mss=0.006,
                                 other_target=park, use_axis=align)
        if verbose and (c % 4 == 0 or c > cycles - 3):
            aa, hh, _ = hammer_axis(sim)
            print("     cyc%02d eef0=%s handle=%s tail=%s err=%.3f ang=%.1fdeg g0=%.4f" % (
                c, np.round(eef(obs, 0), 3).tolist(), np.round(hh, 3).tolist(),
                np.round(hh + off * aa, 3).tolist(),
                float(np.linalg.norm(tgt - (hh + off * aa))), np.degrees(ang), grip(obs, 0)), flush=True)
    if obs is None: return None, False, None
    a_, h, _ = hammer_axis(sim)
    tgt = park + np.array([0.0, 0.0, PAD_DZ])
    ok = ok or bool(np.linalg.norm(tgt - (h + off * a_)) < tol * 1.8)
    return obs, ok, h + off * a_


def test_handover(seed, lift_h=0.10, verbose=False):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}
    a0, h0, hd0 = hammer_axis(sim)
    log["axis_reset"] = np.round(a0, 3).tolist()

    # ---- 1. arm0 grasp the head (open -> descend -> force close) ----
    got0, g0v = False, 9.9
    for att, off in enumerate([np.zeros(3), np.array([0.006, 0, 0]), np.array([-0.006, 0, 0]),
                               np.array([0, 0.006, 0]), np.array([0, -0.006, 0]),
                               np.array([0, 0, 0.006]), np.array([0, 0, -0.006])]):
        a_, hh, _ = hammer_axis(sim)
        pt = hh + GRASP_OFF * a_ + off
        obs, _ = servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "appr0_term"}
        obs, _ = servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "desc0_term"}
        obs = hold(env, obs, 1.0, -1.0, 32)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0_term"}
        g0v = grip(obs, 0)
        if verbose:
            print("   grasp0 att=%d g0=%.4f ti0=%s eef0=%s" % (
                att, g0v, env._get_task_info()[0], np.round(eef(obs, 0), 3).tolist()), flush=True)
        # a REAL pinch closes to ~0.026 on a 1.3 cm handle; ~0.080 means fingers blocked open
        if g0v < 0.066 and env._get_task_info()[0]:
            got0 = True; break
        obs = hold(env, obs, -1.0, -1.0, 15)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen0_term"}
    if not got0:
        env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0", "g0": g0v}
    log["grasp0_att"] = att
    log["g0"] = round(grip(obs, 0), 4)

    # ---- 2. lift ----
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, lift_h]), 1.0, -1.0,
                   max_steps=80, mss=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift0_term"}
    a1, h1, _ = hammer_axis(sim)
    log["axis_after_lift"] = np.round(a1, 3).tolist()
    log["handle_after_lift"] = np.round(h1, 3).tolist()

    # ---- 3. wrist pose: drive the hammer axis back onto +y (keep position) ----
    obs, ok_al, ang_left = servo_pose(env, obs, 0, eef(obs, 0), 1.0, -1.0,
                                      max_steps=90, tol=0.004, ang_tol=0.14, mss=0.004)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "align_term"}
    a2, h2, _ = hammer_axis(sim)
    log["axis_aligned"] = np.round(a2, 3).tolist()
    log["align_ok"] = bool(ok_al)
    log["align_ang_deg"] = round(float(np.degrees(np.arccos(np.clip(a2 @ AXIS_T, -1, 1)))), 2)
    if verbose:
        print("   align ok=%s axis %s -> %s  ang=%.1f deg  handle=%s" % (
            ok_al, np.round(a1, 3).tolist(), np.round(a2, 3).tolist(),
            log["align_ang_deg"], np.round(h2, 3).tolist()), flush=True)

    # ---- 4. park arm1 at the handover point with an open claw ----
    obs, ok_p, _ = servo_pose(env, obs, 1, HANDOVER_EEF1, -1.0, 1.0, max_steps=140,
                           tol=0.006, mss=0.012, other_target=eef(obs, 0), use_axis=False)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "park1_term"}
    park = eef(obs, 1).copy()
    log["arm1_park"] = np.round(park, 3).tolist()
    log["park_ok"] = bool(ok_p)
    if verbose:
        print("   park1 ok=%s park=%s (target %s)" % (ok_p, np.round(park, 3).tolist(),
                                                      np.round(HANDOVER_EEF1, 3).tolist()), flush=True)

    # ---- 5. deliver the handle centre into arm1's pad midpoint ----
    obs, okd, hd_ = deliver(env, obs, park, verbose=verbose)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver_term"}
    tgt = park + np.array([0.0, 0.0, PAD_DZ])
    log["deliver_ok"] = bool(okd)
    log["deliver_err"] = round(float(np.linalg.norm(tgt - hd_)), 4)
    log["handle_delivered"] = np.round(hd_, 4).tolist()
    if verbose:
        print("   deliver ok=%s err=%.4f handle=%s padmid=%s" % (
            okd, log["deliver_err"], np.round(hd_, 4).tolist(), np.round(tgt, 4).tolist()), flush=True)

    # ---- 6. arm1 closes on the handle ----
    ok1, g1, ti = False, 0.0, (False, False)
    for attempt in range(3):
        obs, _, _ = servo_pose(env, obs, 1, park, 1.0, 1.0, max_steps=35, tol=0.002,
                            mss=0.006, other_target=eef(obs, 0), use_axis=False)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp1_term"}
        ti = env._get_task_info(); g1 = grip(obs, 1)
        if ti[1]:
            ok1 = True; break
        obs, _, _ = servo_pose(env, obs, 1, park, -1.0, 1.0, max_steps=20, tol=0.004,
                            mss=0.008, other_target=eef(obs, 0), use_axis=False)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen1_term"}
        obs, okd, hd_ = deliver(env, obs, park, cycles=12)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver2_term"}
    log["g1"] = round(g1, 4)
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1"}; r.update(log); return r
    log["grasp1_att"] = attempt
    if verbose: print("   grasp1 OK att=%d g1=%.4f" % (attempt, g1), flush=True)

    # ---- 7. arm0 releases and retreats, arm1 lifts ----
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, -0.12, 0.06]), -1.0, 1.0,
                   max_steps=70, mss=0.008, other_target=park)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract0_term"}
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0,
                   max_steps=90, mss=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift1_term"}
    success = bool(env._check_success())
    ti = env._get_task_info()
    log["h_rel"] = round(float(ti[2] - ti[3]), 4)
    log["arm1_handle"] = bool(ti[1]); log["arm0_grasp"] = bool(ti[0])
    obs = hold(env, obs, 1.0, 1.0, 30)
    success_hold = bool(env._check_success()) if obs is not None else False
    env.close()
    r = {"seed": int(seed), "success": success, "success_hold": success_hold, "stage": "done"}
    r.update(log)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--lift-h", type=float, default=0.10)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for s in [int(x) for x in a.seeds.split(",")]:
        try:
            r = test_handover(s, a.lift_h, a.verbose)
        except Exception as e:
            r = {"seed": int(s), "success": False, "stage": "exception", "err": str(e)[:160]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s align=%s deliv=%s g1=%.3f h_rel=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"),
            r.get("align_ang_deg"), r.get("deliver_err"), r.get("g1", 0) or 0, r.get("h_rel")), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v14 base-frame action + wrist axis close loop (-> +y) + real handle pinch + point-on-handle delivery",
           "env": "TwoArmHandover", "gain": GAIN, "ang_gain": ANG, "pad_dz": PAD_DZ,
           "handover_eef1": HANDOVER_EEF1.tolist(), "axis_target": AXIS_T.tolist(),
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
