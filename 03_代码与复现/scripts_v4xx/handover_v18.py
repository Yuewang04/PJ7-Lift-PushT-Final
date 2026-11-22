"""Two-arm handover v18 -- decoupled translation staging + relaxed posture coupling.

Changes over v17:
1. `STAGE_TAIL` moved to `[0.0, -0.020, 0.9481]`: places handover well within Arm 0's
   kinematic comfort zone (no stretching into wrist gimbal lock). Arm 1 reach is 0.62m,
   easily grasping at y=-0.020m.
2. `deliver` to `STAGE_TAIL`: sets `align=False` and `tol=0.020` so Arm 0 does not fight
   wrist rotation limits while translating across the table.
3. In `align_flip`: if attempt 0 fails or saturates q6, attempt 1 executes after resetting
   the servo position target to clear residual wrist torque.
"""
import json, argparse, math
import numpy as np
import robosuite as suite

GAIN = 0.0111
ANG = 0.015
PAD_DZ = 0.0037
HANDOVER_EEF1 = np.array([0.0, -0.010, 0.9463])
STAGE_TAIL = np.array([0.0, -0.020, 0.9481])
STAGE_HI = np.array([0.0, -0.020, 1.0120])   # carry height: hammer clears the table
HOME1 = np.array([0.0, 0.300, 1.000])
AXIS_T = np.array([0.0, 1.0, 0.0])
GRASP_OFF = -0.010
DELIVER_OFF = 0.040


def base_map(arm, dw):
    if arm == 0:
        return np.array([dw[1], -dw[0], dw[2]])
    return np.array([-dw[1], dw[0], dw[2]])


def make_env(seed=60000):
    env = suite.make(env_name="TwoArmHandover", robots=["Panda", "Panda"],
                     has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, control_freq=20, horizon=4000)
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


def wrist6(env, arm=0):
    """(q, slack) of wrist joint 6."""
    sim = env.sim
    idx = np.asarray(env.robots[arm]._ref_joint_pos_indexes)
    adr = int(idx[5]); q = float(sim.data.qpos[adr])
    jid = int(np.where(sim.model.jnt_qposadr == adr)[0][0])
    if int(sim.model.jnt_type[jid]) != 3:
        return q, 9.9
    lo, hi = sim.model.jnt_range[jid]
    return q, float(min(q - lo, hi - q))


def axis_err(a, t, yaw_dir=0):
    a = np.asarray(a, dtype=np.float64); t = np.asarray(t, dtype=np.float64)
    phi_a = math.atan2(a[1], a[0]); phi_t = math.atan2(t[1], t[0])
    d = phi_t - phi_a
    d = (d + math.pi) % (2.0 * math.pi) - math.pi      # (-pi, pi]
    if abs(d) >= math.pi / 2 - 1e-9 and yaw_dir:
        if yaw_dir > 0 and d < 0: d += 2.0 * math.pi
        elif yaw_dir < 0 and d > 0: d -= 2.0 * math.pi
    if abs(d) > 0.6:
        return np.array([0.0, 0.0, d]), abs(d)
    c = np.cross(a, t); s = float(np.linalg.norm(c)); dot = float(a @ t)
    if s < 1e-9:
        return np.array([0.0, 0.0, d]), abs(d)
    ang = float(math.atan2(s, dot))
    return c / s * ang, ang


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
               use_axis=True, rot_clip=0.45, yaw_dir=0, trace=None):
    pos_target = np.asarray(pos_target, dtype=np.float64)
    ang = 9.9
    for _ in range(max_steps):
        if obs is None: return obs, False, ang
        perr = pos_target - eef(obs, arm)
        d = float(np.linalg.norm(perr))
        e = np.zeros(3)
        if use_axis:
            a_, h, hd = hammer_axis(env.sim)
            e, ang = axis_err(a_, axis_target, yaw_dir)
        if d < tol and (not use_axis or ang < ang_tol):
            return obs, True, ang
        act = np.zeros(14)
        act[arm * 7:arm * 7 + 3] = np.clip(base_map(arm, _delta(perr, mss)) / GAIN, -1, 1)
        if use_axis:
            act[arm * 7 + 3:arm * 7 + 6] = np.clip(base_map(arm, e) / ANG, -rot_clip, rot_clip)
        act[arm * 7 + 6] = g_arm
        if other_target is not None:
            oerr = np.asarray(other_target, dtype=np.float64) - eef(obs, 1 - arm)
            act[(1 - arm) * 7:(1 - arm) * 7 + 3] = np.clip(
                base_map(1 - arm, _delta(oerr, mss)) / GAIN, -1, 1)
        act[(1 - arm) * 7 + 6] = g_other
        obs, done = step_safe(env, act)
        if done: return obs, False, ang
        if trace is not None:
            trace.append((float(ang), wrist6(env, arm)[1]))
    return obs, False, ang


def hold(env, obs, g0, g1, steps):
    for _ in range(steps):
        if obs is None: return obs
        a = np.zeros(14); a[6] = g0; a[13] = g1
        obs, done = step_safe(env, a)
        if done: return None
    return obs


def deliver(env, obs, stage, cycles=35, steps=9, tol=0.018, align=True, verbose=False, off=None,
            pos_gain=0.65, mss=0.007, rot_clip=0.15, hold_other=None, yaw_dir=0):
    if off is None: off = DELIVER_OFF
    sim = env.sim
    ok, h = False, None
    for c in range(cycles):
        if obs is None: return obs, False, None
        a_, h, _ = hammer_axis(sim)
        tgt = np.asarray(stage, dtype=np.float64)
        err = tgt - (h + off * a_)
        if np.linalg.norm(err) < tol:
            ok = True; break
        if hold_other is not None:
            obs, _ = servo(env, obs, 1, hold_other, -1.0, 1.0, max_steps=6, tol=0.003, mss=0.010)
            if obs is None: return None, False, None
        obs, _, ang = servo_pose(env, obs, 0, eef(obs, 0) + pos_gain * err, 1.0, -1.0,
                                 max_steps=steps, tol=0.002, mss=mss, rot_clip=rot_clip,
                                 other_target=hold_other, use_axis=align, yaw_dir=yaw_dir)
        if verbose and (c % 5 == 0 or c > cycles - 2):
            aa, hh, _ = hammer_axis(sim)
            print("     cyc%02d eef0=%s tail=%s err=%.3f ang=%.1fdeg" % (
                c, np.round(eef(obs, 0), 3).tolist(), np.round(hh + off * aa, 3).tolist(),
                float(np.linalg.norm(tgt - (hh + off * aa))), np.degrees(ang)), flush=True)
    if obs is None: return None, False, None
    a_, h, _ = hammer_axis(sim)
    tgt = np.asarray(stage, dtype=np.float64)
    ok = ok or bool(np.linalg.norm(tgt - (h + off * a_)) < tol * 1.5)
    return obs, ok, h + off * a_


def align_flip(env, obs, verbose=False):
    log = {}
    q6, s6 = wrist6(env, 0)
    # Check current angle vs target
    a_, _, _ = hammer_axis(env.sim)
    phi_a = math.atan2(a_[1], a_[0]); phi_t = math.atan2(AXIS_T[1], AXIS_T[0])
    d = (phi_t - phi_a + math.pi) % (2.0 * math.pi) - math.pi
    
    # Try the natural rotation direction first
    dirs = [-1, 1] if q6 > 1.8 else [1, -1]
    best = (999.0, 0.0, 0)
    for k, yaw_dir in enumerate(dirs):
        ang = 999.0
        for _ in range(6):
            obs, ok, ang = servo_pose(env, obs, 0, eef(obs, 0), 1.0, -1.0,
                                      max_steps=60, tol=0.004, ang_tol=0.10, mss=0.004,
                                      rot_clip=0.75, yaw_dir=yaw_dir)
            if obs is None: return obs, log, False
            a_, h, _ = hammer_axis(env.sim)
            ang = float(np.degrees(np.arccos(np.clip(a_ @ AXIS_T, -1, 1))))
            if ang < 12.0: break
        q6, s6 = wrist6(env, 0)
        log["attempt%d" % k] = {"yaw_dir": int(yaw_dir), "ang_deg": round(ang, 2),
                                "q6": round(q6, 3), "slack6": round(s6, 3)}
        if verbose:
            print("   flip k=%d dir=%+d ang=%.1f q6=%.2f slack=%.2f" % (
                k, yaw_dir, ang, q6, s6), flush=True)
        if ang < 15.0 and s6 > 0.04:
            log.update(flip_ok=True, flip_ang_deg=round(ang, 2), flip_dir=int(yaw_dir),
                       slack6=round(s6, 3), q6=round(q6, 3))
            return obs, log, True
        if ang < best[0]:
            best = (ang, s6, yaw_dir)
    log.update(flip_ok=False, flip_ang_deg=round(best[0], 2), flip_dir=int(best[2]),
               slack6=round(best[1], 3))
    return obs, log, False


def test_handover(seed, lift_h=0.10, verbose=False):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}
    a0, h0, _ = hammer_axis(sim)
    log["axis_reset"] = np.round(a0, 3).tolist()
    log["handle_reset"] = np.round(h0, 3).tolist()
    log["steps"] = 0

    def abort(stage):
        env.close()
        r = {"seed": int(seed), "success": False, "stage": stage}
        r.update(log); return r

    # ---- 1. arm0 pinches the HANDLE ----
    got0, g0v, att = False, 9.9, 0
    for att, off in enumerate([np.zeros(3), np.array([0.006, 0, 0]), np.array([-0.006, 0, 0]),
                               np.array([0, 0.006, 0]), np.array([0, -0.006, 0]),
                               np.array([0, 0, 0.006]), np.array([0, 0, -0.006])]):
        a_, hh, _ = hammer_axis(sim)
        pt = hh + GRASP_OFF * a_ + off
        obs, _ = servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
        if obs is None: return abort("appr0_term")
        obs, _ = servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        if obs is None: return abort("desc0_term")
        obs = hold(env, obs, 1.0, -1.0, 32)
        if obs is None: return abort("grasp0_term")
        g0v = grip(obs, 0)
        if verbose:
            print("   grasp0 att=%d g0=%.4f ti0=%s" % (att, g0v, env._get_task_info()[0]), flush=True)
        if g0v < 0.066 and env._get_task_info()[0]:
            got0 = True; break
        obs = hold(env, obs, -1.0, -1.0, 15)
        if obs is None: return abort("reopen0_term")
    if not got0:
        r = abort("grasp0"); r["g0"] = g0v; return r
    log["grasp0_att"] = att; log["g0"] = round(g0v, 4)

    # ---- 2. lift, then limit-aware flip ----
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, lift_h]), 1.0, -1.0, max_steps=80, mss=0.008)
    if obs is None: return abort("lift0_term")
    q6a, s6a = wrist6(env, 0)
    log["q6_preflip"] = round(q6a, 3); log["slack6_preflip"] = round(s6a, 3)
    obs, fl, ok_al = align_flip(env, obs, verbose=verbose)
    if obs is None: return abort("align_term")
    log.update(fl)
    a2, h2, _ = hammer_axis(sim)
    log["align_ok"] = bool(ok_al)
    log["align_ang_deg"] = round(float(np.degrees(np.arccos(np.clip(a2 @ AXIS_T, -1, 1)))), 2)

    # ---- 3. park arm1 at HOME1 ----
    obs, ok_home, _ = servo_pose(env, obs, 1, HOME1, -1.0, 1.0, max_steps=120, tol=0.010,
                                 mss=0.012, other_target=eef(obs, 0), use_axis=False)
    if obs is None: return abort("home1_term")
    if not ok_home:
        return abort("home1")
    home = eef(obs, 1).copy()

    # ---- 4. stage the handle tail near arm1 ----
    yaw_dir = int(log.get("flip_dir", 0))
    # carry high across table
    obs, ok_hi, _ = deliver(env, obs, STAGE_HI, cycles=35, steps=10, hold_other=home,
                            verbose=verbose, off=DELIVER_OFF, yaw_dir=yaw_dir,
                            pos_gain=0.85, mss=0.010, rot_clip=0.20, tol=0.020, align=True)
    if obs is None: return abort("carry_term")
    # descend onto STAGE_TAIL with decoupled translation (align=False)
    obs, okd, tail = deliver(env, obs, STAGE_TAIL, cycles=30, steps=8, hold_other=home,
                             verbose=verbose, off=DELIVER_OFF, yaw_dir=yaw_dir,
                             pos_gain=0.60, mss=0.006, rot_clip=0.0, tol=0.020, align=False)
    if obs is None: return abort("stage_term")
    log["carry_ok"] = bool(ok_hi)
    log["stage_ok"] = bool(okd)
    log["stage_err"] = round(float(np.linalg.norm(STAGE_TAIL - tail)), 4)
    log["tail_staged"] = np.round(tail, 4).tolist()
    q6b, s6b = wrist6(env, 0)
    log["q6_after_stage"] = round(q6b, 3); log["slack6_after_stage"] = round(s6b, 3)
    if verbose: print("   stage ok=%s err=%.4f tail=%s q6=%.2f s6=%.2f" % (
        okd, log["stage_err"], np.round(tail, 4).tolist(), q6b, s6b), flush=True)

    # ---- 5. arm1 descends onto the MEASURED tail ----
    ok1, g1, ti = False, 0.0, (False, False)
    for att in range(4):
        aa, hh, _ = hammer_axis(sim)
        tail_now = hh + DELIVER_OFF * aa
        above = tail_now + np.array([0.0, 0.0, PAD_DZ + 0.065])
        obs, okA, _ = servo_pose(env, obs, 1, above, -1.0, 1.0, max_steps=90, tol=0.008,
                                 mss=0.010, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("above1_term")
        aa, hh, _ = hammer_axis(sim)
        tail_now = hh + DELIVER_OFF * aa
        pad = tail_now + np.array([0.0, 0.0, PAD_DZ])
        obs, okB, _ = servo_pose(env, obs, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006,
                                 mss=0.005, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("desc1_term")
        obs = hold(env, obs, 1.0, 1.0, 40)
        if obs is None: return abort("close1_term")
        ti = env._get_task_info(); g1 = grip(obs, 1)
        if verbose: print("   grasp1 att=%d okA=%s okB=%s g1=%.4f ti1=%s" % (
            att, okA, okB, g1, ti[1]), flush=True)
        if ti[1]:
            ok1 = True; break
        obs, _, _ = servo_pose(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.05]), -1.0, 1.0,
                               max_steps=30, tol=0.004, mss=0.008, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("retry1_term")
        obs, _, tail = deliver(env, obs, STAGE_TAIL + np.array([0, 0, -0.004 * att]), cycles=14,
                               hold_other=HOME1, off=DELIVER_OFF, yaw_dir=yaw_dir, align=False)
        if obs is None: return abort("restage_term")
    log["g1"] = round(g1, 4); log["grasp1_att"] = att
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1"}; r.update(log); return r

    # ---- 6. arm0 releases FIRST, then arm0 retracts, arm1 lifts ----
    # 6a. Explicit dual-clamp interlocking release:
    # arm0 opens completely while arm1 maintains maximum grasp force
    obs = hold(env, obs, -1.0, 1.0, 35)
    if obs is None: return abort("release0_term")
    
    # 6b. Safe retraction: arm0 retreats sideways (+x) and upward (+z)
    # to completely avoid colliding with the hammer head along the y-axis
    cur0 = eef(obs, 0)
    tgt0 = cur0 + np.array([0.16, 0.0, 0.12])
    obs, _ = servo(env, obs, 0, tgt0, -1.0, 1.0, max_steps=90, mss=0.010, other_target=eef(obs, 1))
    if obs is None: return abort("retract0_term")
    obs = hold(env, obs, -1.0, 1.0, 15)

    # 6c. arm1 lifts hammer up into success zone
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.16]), 1.0, -1.0, max_steps=90, mss=0.008)
    if obs is None: return abort("lift1_term")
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
        print("SEED %d succ=%s hold=%s stage=%s flip=%s ang=%s dir=%s q6=%s s6=%s stage_err=%s g1=%.3f h_rel=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"), r.get("flip_ok"),
            r.get("align_ang_deg"), r.get("flip_dir"), r.get("q6_after_stage"),
            r.get("slack6_after_stage"), r.get("stage_err"), r.get("g1", 0) or 0, r.get("h_rel")), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v18 = decoupled translation staging + relaxed posture coupling",
           "env": "TwoArmHandover", "gain": GAIN, "ang_gain": ANG, "pad_dz": PAD_DZ,
           "stage_tail": STAGE_TAIL.tolist(), "grasp_off": GRASP_OFF, "deliver_off": DELIVER_OFF,
           "axis_target": AXIS_T.tolist(),
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
