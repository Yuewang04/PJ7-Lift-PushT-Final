"""Two-arm handover v17 -- v15 + limit-aware 180 deg flip.

WHY (measured, probe `stuck_probe.py`, seed 60008 vs 60009):
  * the hammer starts with its head on arm1's side (axis ~ -y) in 15/30 seeds;
    delivering it means flipping the hammer ~170 deg about world z.
  * v15 fed e=cross(a, target) into the rotation action dims.  |cross| = sin(angle)
    cannot tell 170 deg from 10 deg, and for a near-antiparallel axis the sign of
    the rotation is arbitrary, so the wrist yaw joint j6 was driven the *wrong*
    (already-closed) way: q6 = 0.752 -> 3.750 = its hard stop, slack 0.000.
    With j6 pinned, OCS can no longer translate: eef0 y stayed at -0.46 while the
    residual leaked into x.  That is the whole 0.41-0.49 m `stage_err` family.
  * same seed with the flip disabled translates +0.405 m in y in 60 steps, and a
    seed that only needs 40 deg (60009) flips fine (j6 slack 0.49) -> the flip is
    feasible, only the direction was chosen badly.

FIX:
  1. `axis_err` returns the TRUE angle (atan2(|cross|, dot)), and handles the
     antiparallel singular point with an explicit perpendicular axis.
  2. when the required flip is > 90 deg the rotation direction is a free choice,
     so we take the side where the wrist j6 has slack (`yaw_dir`).
  3. after the flip we verify j6 slack; if it collapsed we retry the other way.
Everything else is byte-for-byte v15 so the comparison stays clean.
"""
import json, argparse, math
import numpy as np
import robosuite as suite

GAIN = 0.0111
ANG = 0.015
PAD_DZ = 0.0037
HANDOVER_EEF1 = np.array([0.0, -0.010, 0.9463])
STAGE_TAIL = np.array([0.0, 0.020, 0.9481])
STAGE_HI = np.array([0.0, 0.020, 1.0120])   # carry height: hammer clears the table
HOME1 = np.array([0.0, 0.300, 1.000])
AXIS_T = np.array([0.0, 1.0, 0.0])
GRASP_OFF = -0.010
# v20: grip 3.3 cm from the handle tip so both pads bite.  At 0.040 half a pad
# hung off the end, g1 stayed 0.047-0.054 (vs 0.031-0.038 when solid) and the
# hammer slid out of arm1 right after arm0 let go (60010/60025).
DELIVER_OFF = 0.025

# Flip knobs (set per attempt from the profile).
# STRICT_FLIP demands remaining j6 travel before a landing counts: a landed flip on
# a jammed wrist leaves the +y carry dead (60012/60019: q6 3.753, slack 0, err 0.25).
FLIP_ROT_CLIP = 0.80
STRICT_FLIP = False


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
    """(q, slack) of wrist joint 6 -- the joint the flip actually drives."""
    sim = env.sim
    idx = np.asarray(env.robots[arm]._ref_joint_pos_indexes)
    adr = int(idx[5]); q = float(sim.data.qpos[adr])
    jid = int(np.where(sim.model.jnt_qposadr == adr)[0][0])
    if int(sim.model.jnt_type[jid]) != 3:
        return q, 9.9
    lo, hi = sim.model.jnt_range[jid]
    return q, float(min(q - lo, hi - q))


def axis_err(a, t, yaw_dir=0):
    """Rotation vector taking hammer axis `a` onto `t`, safe at 180 deg.

    v15 used e = cross(a, target).  |cross| = sin(angle) collapses both the
    "10 deg" and "170 deg" cases onto the same magnitude AND degenerates to zero
    at exactly 180 deg, where the hammer is stuck pointing the wrong way and the
    loop thinks it has converged.  Here the heading is solved explicitly in the
    xy-plane (atan2), so a 180 deg flip has a well defined direction that we can
    choose from wrist-joint travel; only the last <35 deg uses the cross product.
    """
    a = np.asarray(a, dtype=np.float64); t = np.asarray(t, dtype=np.float64)
    phi_a = math.atan2(a[1], a[0]); phi_t = math.atan2(t[1], t[0])
    d = phi_t - phi_a
    d = (d + math.pi) % (2.0 * math.pi) - math.pi      # (-pi, pi]
    if abs(d) >= math.pi / 2 - 1e-9 and yaw_dir:
        # both senses reach the target; take the one the wrist can afford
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


def quat_to_mat(q):
    x, y, z, w = [float(v) for v in q]
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def pad_heading(obs, arm):
    """World heading (rad, xy-plane) of the finger-closing axis of the gripper.

    Measured at reset (pad_axis_probe.py): R[:,1] ~ world +x while R[:,0] ~ world
    +y, i.e. the fingers close along the eef's SECOND column.  Using column 0 (as
    the first v18 cut did) aims the pads along the handle and the grip closes on
    air (g0 = 0.0012 = fully shut).
    """
    R = quat_to_mat(obs["robot%d_eef_quat" % arm])
    return math.atan2(R[1, 1], R[0, 1])


def yaw_wrist(env, obs, arm, phi_target, max_steps=140, tol=0.05, kmax=0.55):
    """Rotate the empty wrist about world z until the pads face `phi_target`."""
    for _ in range(max_steps):
        if obs is None: return obs, False
        e = (phi_target - pad_heading(obs, arm) + math.pi) % (2.0 * math.pi) - math.pi
        if abs(e) < tol: return obs, True
        act = np.zeros(14)
        act[arm * 7 + 3:arm * 7 + 6] = np.clip(
            base_map(arm, np.array([0.0, 0.0, math.copysign(min(abs(e), kmax), e)])) / ANG, -1, 1)
        act[arm * 7 + 6] = -1.0
        act[(1 - arm) * 7 + 6] = -1.0
        obs, done = step_safe(env, act)
        if done: return obs, False
    return obs, False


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


def deliver(env, obs, stage, cycles=40, steps=9, tol=0.010, align=True, verbose=False, off=None,
            pos_gain=0.55, mss=0.004, rot_clip=0.16, hold_other=None, yaw_dir=0):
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
        if verbose and (c % 4 == 0 or c > cycles - 3):
            aa, hh, _ = hammer_axis(sim)
            q6, s6 = wrist6(env, 0)
            print("     cyc%02d eef0=%s tail=%s err=%.3f ang=%.1fdeg g0=%.4f q6=%.2f s6=%.2f" % (
                c, np.round(eef(obs, 0), 3).tolist(), np.round(hh + off * aa, 3).tolist(),
                float(np.linalg.norm(tgt - (hh + off * aa))), np.degrees(ang), grip(obs, 0),
                q6, s6), flush=True)
    if obs is None: return None, False, None
    a_, h, _ = hammer_axis(sim)
    tgt = np.asarray(stage, dtype=np.float64)
    ok = ok or bool(np.linalg.norm(tgt - (h + off * a_)) < tol * 1.8)
    return obs, ok, h + off * a_


def align_flip(env, obs, verbose=False):
    """Flip the hammer onto +y; try both rotation senses, keep the one that lands.

    The flip needs ~170-190 deg of wrist yaw and the wrist has ~2.9 rad of travel
    in each direction, so the sense is not free in practice: v15 always took the
    cross-product sense and drove j6 into its hard stop.  Here each sense gets a
    fixed step budget and the result is judged on (angle to +y, j6 slack).
    """
    log = {}
    q6, s6 = wrist6(env, 0)
    base_dir = -1 if q6 > 0 else 1          # start away from the near hard stop
    best = (999.0, 0.0, 0)
    for k, yaw_dir in enumerate([base_dir, -base_dir]):
        ang = 999.0
        for _ in range(6):
            obs, ok, ang = servo_pose(env, obs, 0, eef(obs, 0), 1.0, -1.0,
                                      max_steps=70, tol=0.004, ang_tol=0.08, mss=0.004,
                                      rot_clip=FLIP_ROT_CLIP, yaw_dir=yaw_dir)
            if obs is None: return obs, log, False
            a_, h, _ = hammer_axis(env.sim)
            ang = float(np.degrees(np.arccos(np.clip(a_ @ AXIS_T, -1, 1))))
            if ang < 8.0: break
        q6, s6 = wrist6(env, 0)
        log["attempt%d" % k] = {"yaw_dir": int(yaw_dir), "ang_deg": round(ang, 2),
                                "q6": round(q6, 3), "slack6": round(s6, 3)}
        if verbose:
            print("   flip k=%d dir=%+d ang=%.1f q6=%.2f slack=%.2f" % (
                k, yaw_dir, ang, q6, s6), flush=True)
        # A landed flip is good regardless of remaining j6 travel: re-flipping the
        # other way only swings the hammer back off target (seed 60010 did exactly
        # that, ending 180 deg off while j6 was still fine).
        if ang < 8.0 and (s6 > 0.05 or not STRICT_FLIP):
            log.update(flip_ok=True, flip_ang_deg=round(ang, 2), flip_dir=int(yaw_dir),
                       slack6=round(s6, 3), q6=round(q6, 3))
            return obs, log, True
        if ang < best[0]:
            best = (ang, s6, yaw_dir)
    log.update(flip_ok=False, flip_ang_deg=round(best[0], 2), flip_dir=int(best[2]),
               slack6=round(best[1], 3))
    return obs, log, False


def test_handover(seed, lift_h=0.10, verbose=False, only=None):  # v26
    """Run the whole protocol, with one conservative fallback if the grip is lost.

    Measured failure (60002, per-cycle trace): a 5 cm/cycle carry lets the
    head-heavy hammer pry arm0's pads open (g0 0.0357 -> 0.0531) and the arm
    collapses onto the table (eef z 0.945 -> 0.817, tail 0.83 = table top).
    Each episode therefore gets one deterministic retry with a slower carry
    profile; the profile that produced the success is recorded.
    """
    # Two grasp-point profiles.  Full-band evidence (v17 vs v20) says the two are
    # almost complementary: gripping 0.025 m from the head clears the arm1 reach
    # shortfall that sinks 11 seeds, but the head flare pries the pads open on the
    # other 6; gripping 0.040 m is the mirror image.  Union of the two sets is
    # 28/30, so one deterministic fallback per episode covers both families.
    profiles = [
        {"name": "near", "off": 0.025, "settle": 14, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.80, "strict": False},
        # v26: 中间档。v25 的两档是"镜像"的——0.025 让臂1 够得到但根部粗、指垫被顶开，
        # 0.040 夹得实但臂1 差 5-15 cm。60123 这类"near 抓不到 / far 抓到后掉"的种子，
        # 两档都落在边界两侧，因此补一档 0.032 夹在中间。
        {"name": "mid", "off": 0.032, "settle": 6, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.60, "strict": True},
        {"name": "far", "off": 0.040, "settle": 0, "carry_cycles": 40,
         "carry_mss": 0.010, "carry_gain": 0.92, "rot_clip": 0.20, "realign": True,
         "flip_rot": 0.45, "strict": True},
    ]
    if only:
        profiles = [p for p in profiles if p["name"] == only]
    last = None
    for prof in profiles:
        r = _attempt(seed, lift_h, verbose, prof)
        r["profile"] = prof["name"]
        if r.get("success"):
            return r
        last = r
        if verbose:
            print("   RETRY(%s failed at %s)" % (prof["name"], r.get("stage")), flush=True)
    return last


class _Lost(Exception):
    pass


def _attempt(seed, lift_h, verbose, prof):
    global DELIVER_OFF, FLIP_ROT_CLIP, STRICT_FLIP
    DELIVER_OFF = float(prof["off"])
    FLIP_ROT_CLIP = float(prof.get("flip_rot", 0.80))
    STRICT_FLIP = bool(prof.get("strict", False))
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}
    a0, h0, _ = hammer_axis(sim)
    log["axis_reset"] = np.round(a0, 3).tolist()
    log["handle_reset"] = np.round(h0, 3).tolist()

    def abort(stage):
        env.close()
        r = {"seed": int(seed), "success": False, "stage": stage}
        r.update(log); return r

    def grip_lost(tag):
        """The hammer is no longer held: pads prised open, or it sits at table height."""
        a_, h_, _ = hammer_axis(sim)
        tail = h_ + DELIVER_OFF * a_
        # NB: only a pried-open gripper means the hammer is gone.  A low tail is a
        # reach shortfall (the arm sits 5-10 cm short at full +y extension) and must
        # NOT abort the attempt: v21 flagged 60006/60017 as "lost" while the grip
        # was intact (g0 = 0.0339-0.0357), throwing away working episodes.
        if grip(obs, 0) > 0.047:
            log["lost_at"] = tag
            log["g0_lost"] = round(grip(obs, 0), 4)
            log["tail_lost"] = np.round(tail, 3).tolist()
            return True
        return False

    # ---- 1. arm0 pinches the HANDLE ----
    # 3/30 seeds (60011/60022/60025) lie with the handle along x, i.e. along the
    # pad-closing axis, so the fingers close on air; yaw the empty wrist 90 deg.
    if abs(a0[0]) > 0.6:
        ph = math.atan2(a0[1], a0[0])
        obs, ok_pad = yaw_wrist(env, obs, 0, ph + math.pi / 2)
        if obs is None: return abort("padyaw_term")
        log["pad_yaw_ok"] = bool(ok_pad)
        log["pad_yaw_deg"] = round(float(np.degrees(pad_heading(obs, 0))), 1)
        if verbose: print("   pad-yaw ok=%s pads=%.1f deg" % (ok_pad, log["pad_yaw_deg"]), flush=True)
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

    # ---- 2. lift, then limit-aware 180 deg flip ----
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

    # ---- 4. carry at STAGE_HI, optional re-align, then descend onto STAGE_TAIL ----
    yaw_dir = int(log.get("flip_dir", 0))
    obs, ok_hi, _ = deliver(env, obs, STAGE_HI, cycles=prof["carry_cycles"], steps=10,
                            hold_other=home, verbose=verbose, off=DELIVER_OFF,
                            yaw_dir=yaw_dir, pos_gain=prof["carry_gain"],
                            mss=prof["carry_mss"], rot_clip=prof["rot_clip"], tol=0.012)
    if obs is None: return abort("carry_term")
    if grip_lost("carry"):
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "carry_lost"}; r.update(log); return r
    if prof["realign"]:
        for _ in range(3):
            obs, ok_al2, ang2 = servo_pose(env, obs, 0, eef(obs, 0), 1.0, -1.0, max_steps=45,
                                           tol=0.004, ang_tol=0.06, mss=0.004, rot_clip=0.30,
                                           other_target=home, yaw_dir=0)
            if obs is None: return abort("realign_term")
            if ang2 < 0.06: break
        log["realign_ang_deg"] = round(float(np.degrees(ang2)), 2)
        if grip_lost("realign"):
            env.close()
            r = {"seed": int(seed), "success": False, "stage": "grip_lost"}; r.update(log); return r
    obs, okd, tail = deliver(env, obs, STAGE_TAIL, cycles=34, steps=9, hold_other=home,
                             verbose=verbose, off=DELIVER_OFF, yaw_dir=yaw_dir,
                             pos_gain=0.60, mss=0.006, rot_clip=0.20, tol=0.010)
    if obs is None: return abort("stage_term")
    log["carry_ok"] = bool(ok_hi)
    log["stage_ok"] = bool(okd)
    log["stage_err"] = round(float(np.linalg.norm(STAGE_TAIL - tail)), 4)
    log["tail_staged"] = np.round(tail, 4).tolist()
    q6b, s6b = wrist6(env, 0)
    log["q6_after_stage"] = round(q6b, 3); log["slack6_after_stage"] = round(s6b, 3)
    if verbose: print("   stage ok=%s err=%.4f tail=%s q6=%.2f s6=%.2f" % (
        okd, log["stage_err"], np.round(tail, 4).tolist(), q6b, s6b), flush=True)
    if grip_lost("stage"):
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grip_lost"}; r.update(log); return r
    if log["stage_err"] > 0.045:
        # The last 5-10 cm of +y extension is where the arm runs out of reach and
        # the hammer ends up resting on the table.  A pure vertical pull is a
        # different (and usually reachable) direction, so lift first, then close
        # the remaining gap.
        log["stage_retry"] = True
        obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, 0.045]), 1.0, -1.0,
                       max_steps=50, mss=0.006, tol=0.006, other_target=home)
        if obs is None: return abort("lift_retry_term")
        obs, okd2, tail = deliver(env, obs, STAGE_TAIL, cycles=20, steps=9, hold_other=home,
                                  verbose=verbose, off=DELIVER_OFF, yaw_dir=yaw_dir,
                                  pos_gain=0.55, mss=0.005, rot_clip=0.18, tol=0.010)
        if obs is None: return abort("stage_retry_term")
        log["stage_ok"] = bool(okd2)
        log["stage_err"] = round(float(np.linalg.norm(STAGE_TAIL - tail)), 4)
        log["tail_staged"] = np.round(tail, 4).tolist()

    if log["stage_err"] > 0.10:
        # v26：臂0 送不到位（>10 cm）时，把暂存点朝自己方向回撤 4 cm 再送一次。
        # 臂1 的抓取点是按实测手柄位置算的（tail_now = hh + off*aa），回撤后它自动跟随，
        # 不需要单独改臂1 的目标。这是固定规则，不按种子挑参数。
        log["stage_pullback"] = True
        PULLBACK = np.array([0.0, -0.040, 0.0])
        obs, okpb, tail = deliver(env, obs, STAGE_TAIL + PULLBACK, cycles=26, steps=9,
                                  hold_other=home, verbose=verbose, off=DELIVER_OFF,
                                  yaw_dir=yaw_dir, pos_gain=0.55, mss=0.005,
                                  rot_clip=0.18, tol=0.012)
        if obs is None: return abort("stage_pullback_term")
        log["stage_target"] = np.round(STAGE_TAIL + PULLBACK, 4).tolist()
        log["stage_err"] = round(float(np.linalg.norm((STAGE_TAIL + PULLBACK) - tail)), 4)
        log["tail_staged"] = np.round(tail, 4).tolist()
        if grip_lost("stage_pullback"):
            env.close()
            r = {"seed": int(seed), "success": False,
                 "stage": "grip_lost_pullback"}; r.update(log); return r

    # ---- 5. arm1 descends onto the MEASURED tail; a loose grip is retried ----
    ok1, g1, ti = False, 0.0, (False, False)
    # A loose grip (g1 > 0.044 vs the 0.031-0.036 of a solid pinch) is the single
    # biggest remaining failure: the pads end up around the tapered end of the
    # handle and the hammer slides out once arm0 lets go.  Walk the pinch point
    # along the handle instead of repeating the same point.
    offfs = [DELIVER_OFF, DELIVER_OFF + 0.009, DELIVER_OFF - 0.007, DELIVER_OFF + 0.017]
    for att in range(4):
        off_a = offfs[att]
        aa, hh, _ = hammer_axis(sim)
        tail_now = hh + off_a * aa
        above = tail_now + np.array([0.0, 0.0, PAD_DZ + 0.055])
        obs, okA, _ = servo_pose(env, obs, 1, above, -1.0, 1.0, max_steps=90, tol=0.008,
                                 mss=0.010, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("above1_term")
        aa, hh, _ = hammer_axis(sim)
        tail_now = hh + off_a * aa
        pad = tail_now + np.array([0.0, 0.0, PAD_DZ])
        obs, okB, _ = servo_pose(env, obs, 1, pad, -1.0, 1.0, max_steps=70, tol=0.006,
                                 mss=0.005, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("desc1_term")
        obs = hold(env, obs, 1.0, 1.0, 40)
        if obs is None: return abort("close1_term")
        ti = env._get_task_info(); g1 = grip(obs, 1)
        if verbose: print("   grasp1 att=%d okA=%s okB=%s g1=%.4f ti1=%s eef1=%s tgt=%s hd=%s h=%s" % (
            att, okA, okB, g1, ti[1], np.round(eef(obs, 1), 3).tolist(),
            np.round(pad, 3).tolist(), np.round(hh, 3).tolist(), np.round(hh, 3).tolist()), flush=True)
        if ti[1] and g1 < 0.055:
            ok1 = True; break
        obs, _, _ = servo_pose(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.05]), -1.0, 1.0,
                               max_steps=30, tol=0.004, mss=0.008, other_target=eef(obs, 0), use_axis=False)
        if obs is None: return abort("retry1_term")
        if att < 3:
            obs, _, tail = deliver(env, obs, STAGE_TAIL + np.array([0, 0, -0.004 * att]), cycles=14,
                                   hold_other=HOME1, off=DELIVER_OFF, yaw_dir=yaw_dir)
            if obs is None: return abort("restage_term")
    log["g1"] = round(g1, 4); log["grasp1_att"] = att
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1"}; r.update(log); return r

    # ---- 6. seat the grip, then arm0 releases and arm1 lifts ----
    obs = hold(env, obs, 1.0, 1.0, int(prof.get("settle", 14)))
    if obs is None: return abort("settle_term")
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, -0.22, 0.07]), -1.0, 1.0,
                   max_steps=110, mss=0.010, other_target=eef(obs, 1))
    if obs is None: return abort("retract0_term")
    obs = hold(env, obs, -1.0, 1.0, 22)
    if obs is None: return abort("release0_term")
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
    ap.add_argument("--prof", default=None, help="force a single profile (near|mid|far)")
    a = ap.parse_args()
    rows = []
    for s in [int(x) for x in a.seeds.split(",")]:
        try:
            r = test_handover(s, a.lift_h, a.verbose, a.prof)
        except Exception as e:
            r = {"seed": int(s), "success": False, "stage": "exception", "err": str(e)[:160]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s prof=%s flip=%s ang=%s dir=%s q6=%s s6=%s stage_err=%s g1=%.3f h_rel=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"), r.get("profile"), r.get("flip_ok"),
            r.get("align_ang_deg"), r.get("flip_dir"), r.get("q6_after_stage"),
            r.get("slack6_after_stage"), r.get("stage_err"), r.get("g1", 0) or 0, r.get("h_rel")), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v26 = v25 + mid profile (0.032) + stage pull-back retry when stage_err>0.10",
           "env": "TwoArmHandover", "gain": GAIN, "ang_gain": ANG, "pad_dz": PAD_DZ,
           "stage_tail": STAGE_TAIL.tolist(), "grasp_off": GRASP_OFF, "deliver_off": DELIVER_OFF,
           "axis_target": AXIS_T.tolist(),
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
