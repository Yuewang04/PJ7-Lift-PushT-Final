"""Two-arm handover v10 -- "deliver into the waiting hand".

Lessons measured on this stack (all verified, not assumed):
  * OSC_POSE action is in the ROBOT BASE frame; the two Pandas are mounted with
    opposite yaw.  arm0: (x,y)_act -> world (+y,-x);  arm1: (x,y)_act -> world (-y,+x).
    v4..v8 fed pinv(J)@dw (joint-space) into that Cartesian slot, which inverted
    arm1's axes -- the direct cause of 20/30 failures.
  * gripper: +1 closes (|qpos| -> 0.001), -1 opens (-> 0.079).
  * arm1 workspace (opposed config): reaches [0,0,0.90] and [0,-0.10,1.00], but
    cannot reach z<=0.85 near y=-0.1 (eef saturates, x drifts to -0.21).
    => the handoff must happen high (z >= 0.92) and near y ~ 0.

Strategy v10: park arm1 high above the handoff point with an OPEN claw, then drive
arm0's hammer in closed loop on the HANDLE so the handle ends up just inside
arm1's waiting claw; close arm1, release arm0, lift with arm1.  Arm1 never has to
chase a swinging object, which is what made v4-v8 fragile.
"""
import json, argparse
import numpy as np
import robosuite as suite

GAIN = 0.0111


def base_map(arm, dw):
    if arm == 0:
        return np.array([dw[1], -dw[0], dw[2]])
    return np.array([-dw[1], dw[0], dw[2]])


def make_env(seed=60000):
    env = suite.make(env_name="TwoArmHandover", robots=["Panda", "Panda"],
                     has_renderer=False, has_offscreen_renderer=False,
                     use_camera_obs=False, control_freq=20, horizon=1200)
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


def step_safe(env, a):
    try:
        o, r, done, info = env.step(a)
        return o, bool(done)
    except Exception:
        return None, True


def servo(env, obs, arm, target, gripper, other_gripper,
          max_steps=120, tol=0.006, max_step_size=0.012):
    target = np.asarray(target, dtype=np.float64)
    for _ in range(max_steps):
        if obs is None: return obs, False
        err = target - eef(obs, arm)
        dist = np.linalg.norm(err)
        if dist < tol: break
        sd = err / max(dist, 1e-9) * min(dist, max_step_size)
        a = np.zeros(14)
        b = base_map(arm, sd)
        a[arm * 7:arm * 7 + 3] = np.clip(b / GAIN, -1, 1)
        a[arm * 7 + 6] = gripper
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
                 cycles=10, steps=15, tol=0.010, max_step_size=0.008):
    """Closed loop on the HANDLE geometry (not the eef): the hammer swings, so an
    open-loop eef target computed once can never place the handle accurately."""
    sim = env.sim
    h = geom(sim, "hammer_handle")
    for _ in range(cycles):
        if obs is None: return obs, False, None
        h = geom(sim, "hammer_handle"); e = eef(obs, arm)
        err = np.asarray(handle_target, dtype=np.float64) - h
        if np.linalg.norm(err) < tol:
            return obs, True, h
        obs, _ = servo(env, obs, arm, e + err, gripper, other_gripper,
                       max_steps=steps, tol=0.004, max_step_size=max_step_size)
    if obs is None: return None, False, None
    h = geom(sim, "hammer_handle")
    return obs, bool(np.linalg.norm(np.asarray(handle_target) - h) < tol * 1.8), h


def test_handover(seed, lift_h=0.10, verbose=False):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}

    # ---------- 1. arm0: open claw, approach head, descend, force-close ----------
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

    # ---------- 2. arm0 lift ----------
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, lift_h]), 1.0, -1.0,
                   max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift0_term"}
    log["handle_after_lift"] = np.round(geom(sim, "hammer_handle"), 3).tolist()

    # ---------- 3. park arm1 high with an open claw ----------
    obs, _ = servo(env, obs, 1, np.array([0.0, 0.02, 0.98]), -1.0, 1.0, max_steps=110)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "park1_term"}
    park = eef(obs, 1).copy()
    log["arm1_park"] = np.round(park, 3).tolist()

    # ---------- 4. drive the HANDLE into the waiting claw ----------
    ok_h, h = False, None
    for k, dz in enumerate([-0.020, -0.010, 0.000, -0.032]):
        htarget = park + np.array([0.0, 0.0, dz])
        obs, ok_h, h = servo_handle(env, obs, 0, htarget, 1.0, -1.0, cycles=8, steps=15, tol=0.010)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver_term"}
        if verbose:
            print("   deliver dz=%+.3f ok=%s handle=%s park=%s" %
                  (dz, ok_h, np.round(geom(sim, "hammer_handle"), 3).tolist(), np.round(park, 3).tolist()),
                  flush=True)
        if ok_h: break
    log["handle_delivered"] = np.round(geom(sim, "hammer_handle"), 3).tolist()
    log["deliver_ok"] = bool(ok_h)

    # ---------- 5. close arm1 on the handle ----------
    ok1, g1 = False, 0.0
    for attempt in range(3):
        obs = hold(env, obs, 1.0, 1.0, 35)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp1_term"}
        g1 = grip(obs, 1); ti = env._get_task_info()
        if ti[1] and g1 > 0.02:
            ok1 = True; break
        # nudge the handle a little deeper into the claw and retry
        obs = hold(env, obs, 1.0, -1.0, 20)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen1_term"}
        obs, ok_h, h = servo_handle(env, obs, 0, park + np.array([0.0, 0.0, -0.012 - 0.008 * attempt]),
                                    1.0, -1.0, cycles=5, steps=15, tol=0.008)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver2_term"}
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1", "g1": g1}
        r.update(log); return r
    log["grasp1_att"] = attempt

    # ---------- 6. arm0 releases, arm1 lifts ----------
    obs = hold(env, obs, -1.0, 1.0, 25)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen0_term"}
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, -0.10, 0.06]), -1.0, 1.0, max_steps=60)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract0_term"}
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.14]), 1.0, -1.0,
                   max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift1_term"}
    success = bool(env._check_success())
    obs = hold(env, obs, 1.0, 1.0, 30)
    success_hold = bool(env._check_success()) if obs is not None else False
    ti = env._get_task_info()
    h_rel = ti[2] - ti[3]
    env.close()
    r = {"seed": int(seed), "success": success, "success_hold": success_hold, "stage": "done",
         "g0": grip(obs, 0) if obs is not None else -1,
         "g1": grip(obs, 1) if obs is not None else -1,
         "h_rel": float(h_rel), "arm1_handle": bool(ti[1])}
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
            r = {"seed": int(s), "success": False, "stage": "exception", "err": str(e)[:120]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s g1=%.3f deliv=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"),
            r.get("g1", 0) or 0, r.get("handle_delivered")), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v10 deliver-into-waiting-hand (base-frame action + closed-loop handle)",
           "env": "TwoArmHandover", "gain": GAIN, "lift_h": a.lift_h,
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
