"""Two-arm handover v12 -- place, align yaw, re-grasp.

Why this design (all points measured on this stack):
  * OSC_POSE action is base-frame; arm0 (x,y)_act -> world (+y,-x), arm1 -> (-y,+x).
    v4..v8 used pinv(J)@dw (joint space) there, inverting arm1's axes -> 20/30 fails.
  * gripper: +1 closes (0.001), -1 opens (0.079).
  * arm1 cannot reach z<=0.85 near y=-0.1, but reaches (0,0,0.82) and (0,0,0.90).
  * A zero action does not hold an arm (arm1 drifted 3 cm), so every staged servo
    actively holds both arms.
  * arm1's wrist yaw is controllable: |action[12]| = 1 -> ~5.9 deg/step.
  * Mid-air hand-off kept failing because the dangling hammer swings and its yaw is
    uncontrolled.  So v12 puts the hammer down at the table centre (a fixed,
    reachable spot), measures the resting handle axis, rotates arm1's wrist so its
    finger-closing axis is perpendicular to the handle, and only then closes.
"""
import json, argparse
import numpy as np
import robosuite as suite
import robosuite.utils.transform_utils as T

GAIN = 0.0111
DEG_PER_STEP = 5.9      # wrist yaw per unit action (measured)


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


def yaw_of(o, a=1):
    q = np.asarray(o["robot%d_eef_quat" % a])
    return float(np.degrees(T.mat2euler(T.quat2mat(q))[2]))


def wrap(x):
    return (x + 180.0) % 360.0 - 180.0


def geom(sim, n): return sim.data.geom_xpos[sim.model.geom_name2id(n)].copy()


def step_safe(env, a):
    try:
        o, r, done, info = env.step(a)
        return o, bool(done)
    except Exception:
        return None, True


def _d(arm, err, mss):
    n = np.linalg.norm(err)
    if n < 1e-9: return np.zeros(3)
    return err / n * min(n, mss)


def servo(env, obs, arm, target, gripper, other_gripper,
          max_steps=120, tol=0.006, max_step_size=0.012, other_target=None, yaw_target=None):
    """Servo `arm` to a position (and optionally a wrist yaw), actively holding the
    other arm at `other_target` when given."""
    target = np.asarray(target, dtype=np.float64)
    ot = None if other_target is None else np.asarray(other_target, dtype=np.float64)
    for _ in range(max_steps):
        if obs is None: return obs, False
        err = target - eef(obs, arm)
        pe = np.linalg.norm(err)
        ye = 0.0 if yaw_target is None else wrap(yaw_target - yaw_of(obs, arm))
        if pe < tol and abs(ye) < 4.0: break
        a = np.zeros(14)
        if pe >= tol:
            a[arm * 7:arm * 7 + 3] = np.clip(base_map(arm, _d(arm, err, max_step_size)) / GAIN, -1, 1)
        if yaw_target is not None:
            a[arm * 7 + 5] = float(np.clip(ye / DEG_PER_STEP, -0.6, 0.6))
        a[arm * 7 + 6] = gripper
        if ot is not None:
            oerr = ot - eef(obs, 1 - arm)
            a[(1 - arm) * 7:(1 - arm) * 7 + 3] = np.clip(
                base_map(1 - arm, _d(1 - arm, oerr, max_step_size)) / GAIN, -1, 1)
        a[(1 - arm) * 7 + 6] = other_gripper
        obs, done = step_safe(env, a)
        if done: return obs, False
    if obs is None: return None, False
    return obs, bool(np.linalg.norm(target - eef(obs, arm)) < tol * 2.5)


def hold(env, obs, g0, g1, steps):
    for _ in range(steps):
        if obs is None: return obs
        a = np.zeros(14); a[6] = g0; a[13] = g1
        obs, done = step_safe(env, a)
        if done: return None
    return obs


def servo_handle(env, obs, arm, handle_target, gripper, other_gripper,
                 cycles=10, steps=15, tol=0.008, max_step_size=0.008, other_target=None):
    sim = env.sim
    h = geom(sim, "hammer_handle")
    for _ in range(cycles):
        if obs is None: return obs, False, None
        h = geom(sim, "hammer_handle"); e = eef(obs, arm)
        err = np.asarray(handle_target, dtype=np.float64) - h
        if np.linalg.norm(err) < tol:
            return obs, True, h
        obs, _ = servo(env, obs, arm, e + err, gripper, other_gripper,
                       max_steps=steps, tol=0.004, max_step_size=max_step_size,
                       other_target=other_target)
    if obs is None: return None, False, None
    h = geom(sim, "hammer_handle")
    return obs, bool(np.linalg.norm(np.asarray(handle_target) - h) < tol * 1.8), h


def handle_axis(sim):
    """Horizontal unit vector from the hammer head towards the handle tip."""
    h = geom(sim, "hammer_handle"); hd = geom(sim, "hammer_head")
    v = h - hd
    v[2] = 0.0
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.array([0.0, 1.0, 0.0])


def test_handover(seed, drop_z=0.86, lift_h=0.16, verbose=False):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}

    # ---------- 1. arm0 grasps the head ----------
    got0 = False
    for att, off in enumerate([np.zeros(3), np.array([0.006, 0.0, 0.0]), np.array([-0.006, 0.0, 0.0]),
                               np.array([0.0, 0.006, 0.0]), np.array([0.0, -0.006, 0.0])]):
        obs, _ = servo(env, obs, 0, geom(sim, "hammer_head") + off + np.array([0, 0, 0.07]),
                       -1.0, -1.0, max_steps=90)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "appr0_term"}
        obs, _ = servo(env, obs, 0, geom(sim, "hammer_head") + off + np.array([0, 0, 0.004]),
                       -1.0, -1.0, max_steps=60, tol=0.004)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "desc0_term"}
        obs = hold(env, obs, 1.0, -1.0, 30)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0_term"}
        if env._get_task_info()[0]:
            got0 = True; break
        obs = hold(env, obs, -1.0, -1.0, 15)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen0_term"}
    if not got0:
        env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0", "g0": grip(obs, 0)}
    log["grasp0_att"] = att

    # ---------- 2. lift, carry to the table centre, put it down ----------
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0,
                   max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift0_term"}
    obs, ok_h, h = servo_handle(env, obs, 0, np.array([0.0, 0.0, drop_z]), 1.0, -1.0,
                                cycles=12, steps=15, tol=0.010)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "carry_term"}
    log["place_ok"] = bool(ok_h)
    log["place_handle"] = np.round(geom(sim, "hammer_handle"), 3).tolist()

    # ---------- 3. release and retract arm0 ----------
    obs = hold(env, obs, -1.0, -1.0, 20)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "release_term"}
    away = eef(obs, 0) + np.array([0.0, -0.10, 0.08])
    obs, _ = servo(env, obs, 0, away, -1.0, -1.0, max_steps=70)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract0_term"}
    obs = hold(env, obs, -1.0, -1.0, 25)      # let the hammer settle
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "settle_term"}

    # ---------- 4. measure the resting handle, align arm1's yaw, grasp ----------
    hpos = geom(sim, "hammer_handle"); u = handle_axis(sim)
    theta_u = np.degrees(np.arctan2(u[1], u[0]))
    tgt_yaw = theta_u + 90.0          # closing axis (local x) perpendicular to the handle
    log["handle_rest"] = np.round(hpos, 3).tolist()
    log["handle_axis_deg"] = round(float(theta_u), 1)
    log["target_yaw"] = round(float(wrap(tgt_yaw)), 1)
    if verbose:
        print("   rest handle=%s axis=%.0fdeg yaw->%.0f (cur %.0f)" %
              (np.round(hpos, 3).tolist(), theta_u, wrap(tgt_yaw), yaw_of(obs, 1)), flush=True)

    ok1, g1, att = False, 0.0, -1
    for att, (dyaw, dz) in enumerate([(0.0, 0.010), (0.0, -0.002), (18.0, 0.010), (-18.0, 0.010)]):
        tgt = geom(sim, "hammer_handle")
        approach = tgt + np.array([0.0, 0.0, 0.11])
        obs, _ = servo(env, obs, 1, approach, -1.0, -1.0, max_steps=110,
                       yaw_target=wrap(tgt_yaw + dyaw))
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "appr1_term"}
        obs, _ = servo(env, obs, 1, geom(sim, "hammer_handle") + np.array([0.0, 0.0, dz]),
                       -1.0, -1.0, max_steps=80, tol=0.004, max_step_size=0.008,
                       yaw_target=wrap(tgt_yaw + dyaw))
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "desc1_term"}
        # actively close while holding position
        for _ in range(30):
            obs, _ = servo(env, obs, 1, eef(obs, 1), 1.0, -1.0, max_steps=1, tol=0.001,
                           max_step_size=0.004, yaw_target=yaw_of(obs, 1))
            if obs is None: break
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "close1_term"}
        g1 = grip(obs, 1); ti = env._get_task_info()
        if verbose:
            print("   att%d dyaw=%.0f dz=%+.3f eef1=%s handle=%s g1=%.3f ti1=%s" %
                  (att, dyaw, dz, np.round(eef(obs, 1), 3).tolist(),
                   np.round(geom(sim, "hammer_handle"), 3).tolist(), g1, ti[1]), flush=True)
        if ti[1]:
            ok1 = True; break
        obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.10]), -1.0, -1.0, max_steps=50)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retry1_term"}
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1", "g1": g1}
        r.update(log); return r
    log["grasp1_att"] = att

    # ---------- 5. lift with arm1 ----------
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, lift_h]), 1.0, -1.0,
                   max_steps=90, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift1_term"}
    success = bool(env._check_success())
    obs = hold(env, obs, -1.0, 1.0, 30)
    success_hold = bool(env._check_success()) if obs is not None else False
    ti = env._get_task_info()
    env.close()
    r = {"seed": int(seed), "success": success, "success_hold": success_hold, "stage": "done",
         "g0": grip(obs, 0) if obs is not None else -1,
         "g1": grip(obs, 1) if obs is not None else -1,
         "h_rel": float(ti[2] - ti[3]), "arm1_handle": bool(ti[1])}
    r.update(log)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--drop-z", type=float, default=0.86)
    ap.add_argument("--lift-h", type=float, default=0.16)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for s in [int(x) for x in a.seeds.split(",")]:
        try:
            r = test_handover(s, a.drop_z, a.lift_h, a.verbose)
        except Exception as e:
            r = {"seed": int(s), "success": False, "stage": "exception", "err": str(e)[:120]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s g1=%.3f axis=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"),
            r.get("g1", 0) or 0, r.get("handle_axis_deg")), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v12 place-align-regrasp (base-frame action + wrist yaw alignment)",
           "env": "TwoArmHandover", "drop_z": a.drop_z, "lift_h": a.lift_h,
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
