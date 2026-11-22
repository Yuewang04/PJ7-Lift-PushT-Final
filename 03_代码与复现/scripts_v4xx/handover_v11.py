"""Two-arm handover v11 -- actively-held waiting hand.

Measured facts on this stack (each verified by probe, not assumed):
  1. OSC_POSE actions are in the ROBOT BASE frame and the two Pandas are mounted
     with opposite yaw:  arm0 (x,y)_act -> world (+y,-x);  arm1 -> (-y,+x).
     v4..v8 fed pinv(J)@dw (joint space) into that Cartesian slot, inverting
     arm1's axes -- the direct cause of 20/30 failures.
  2. gripper: +1 closes (|qpos| -> 0.001), -1 opens (-> 0.079).
  3. arm1 workspace (opposed config) reaches [0,0,0.90], [0,-0.10,1.00], but not
     z<=0.85 near y=-0.1 (eef saturates, x drifts to -0.21) -> hand off high.
  4. arm1's finger pads sit at eef + [0,0,+0.0037] and close along world x, so the
     hammer handle (roughly along y) must be delivered at pad height.
  5. A zero action does NOT hold an arm: arm1 drifted +3 cm in z during arm0's
     delivery, which is why every attempt closed the fingers 2.5 cm under the
     handle. => both arms are actively servoed in v11.

Sequence: arm0 force-closes on the head -> lift -> arm1 parks high with an open
claw -> alternating dual-arm servo drives the handle into the pad midpoint while
arm1 holds -> arm1 actively closes -> arm0 releases -> arm1 lifts.
"""
import json, argparse
import numpy as np
import robosuite as suite

GAIN = 0.0111        # eef travel per step at |action| = 1 (measured)
PAD_DZ = 0.0037      # finger-pad height above the eef site (measured)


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


def _arm_delta(arm, err, max_step_size):
    d = np.linalg.norm(err)
    if d < 1e-9: return np.zeros(3)
    return err / d * min(d, max_step_size)


def servo(env, obs, arm, target, gripper, other_gripper,
          max_steps=120, tol=0.006, max_step_size=0.012, other_target=None):
    """Servo `arm` to `target`; if `other_target` is given, actively hold the other
    arm there too (a zero action does not hold an arm on this stack)."""
    target = np.asarray(target, dtype=np.float64)
    ot = None if other_target is None else np.asarray(other_target, dtype=np.float64)
    for _ in range(max_steps):
        if obs is None: return obs, False
        err = target - eef(obs, arm)
        dist = np.linalg.norm(err)
        if dist < tol: break
        a = np.zeros(14)
        a[arm * 7:arm * 7 + 3] = np.clip(base_map(arm, _arm_delta(arm, err, max_step_size)) / GAIN, -1, 1)
        a[arm * 7 + 6] = gripper
        if ot is not None:
            oerr = ot - eef(obs, 1 - arm)
            a[(1 - arm) * 7:(1 - arm) * 7 + 3] = np.clip(
                base_map(1 - arm, _arm_delta(1 - arm, oerr, max_step_size)) / GAIN, -1, 1)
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


def deliver_handle(env, obs, park, target, steps_per_cycle=8, cycles=20, tol=0.006):
    """Alternating dual-arm servo: arm0 drives the HANDLE (closed-loop on the geom)
    to `target` while arm1 is actively held at `park`."""
    sim = env.sim
    for _ in range(cycles):
        if obs is None: return obs, False, None
        h = geom(sim, "hammer_handle")
        err = np.asarray(target, dtype=np.float64) - h
        if np.linalg.norm(err) < tol:
            return obs, True, h
        # keep the waiting hand where it is
        obs, _ = servo(env, obs, 1, park, -1.0, 1.0, max_steps=steps_per_cycle,
                       tol=0.002, max_step_size=0.010)
        if obs is None: return None, False, None
        h = geom(sim, "hammer_handle")
        err = np.asarray(target, dtype=np.float64) - h
        obs, _ = servo(env, obs, 0, eef(obs, 0) + err, 1.0, -1.0, max_steps=steps_per_cycle,
                       tol=0.003, max_step_size=0.008, other_target=park)
    if obs is None: return None, False, None
    h = geom(sim, "hammer_handle")
    return obs, bool(np.linalg.norm(np.asarray(target) - h) < tol * 1.8), h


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

    # ---------- 4. deliver the handle into the pad midpoint ----------
    ok_h, h = False, None
    for dz in (PAD_DZ, PAD_DZ + 0.006, PAD_DZ - 0.006, PAD_DZ + 0.012):
        obs, ok_h, h = deliver_handle(env, obs, park, park + np.array([0.0, 0.0, dz]))
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver_term"}
        if verbose:
            print("   deliver dz=%+.4f ok=%s handle=%s park=%s" %
                  (dz, ok_h, np.round(geom(sim, "hammer_handle"), 4).tolist(), np.round(park, 4).tolist()),
                  flush=True)
        if ok_h: break
    log["handle_delivered"] = np.round(geom(sim, "hammer_handle"), 4).tolist()
    log["deliver_ok"] = bool(ok_h)

    # ---------- 5. arm1 actively closes on the handle ----------
    ok1, g1 = False, 0.0
    for attempt in range(3):
        obs, _ = servo(env, obs, 1, park, 1.0, 1.0, max_steps=35, tol=0.002, max_step_size=0.006)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp1_term"}
        g1 = grip(obs, 1); ti = env._get_task_info()
        if ti[1] and g1 > 0.02:
            ok1 = True; break
        obs, _ = servo(env, obs, 1, park, -1.0, 1.0, max_steps=20, tol=0.004, max_step_size=0.008)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen1_term"}
        obs, ok_h, h = deliver_handle(env, obs, park, park + np.array([0.0, 0.0, PAD_DZ + 0.008]), cycles=12)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "deliver2_term"}
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1", "g1": g1}
        r.update(log); return r
    log["grasp1_att"] = attempt

    # ---------- 6. arm0 releases, arm1 lifts ----------
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, -0.10, 0.06]), -1.0, 1.0,
                   max_steps=60, other_target=park)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract0_term"}
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.14]), 1.0, -1.0,
                   max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift1_term"}
    success = bool(env._check_success())
    obs = hold(env, obs, 1.0, 1.0, 30)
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
    out = {"protocol": "v11 base-frame action + actively-held waiting hand + handle closed loop",
           "env": "TwoArmHandover", "gain": GAIN, "pad_dz": PAD_DZ, "lift_h": a.lift_h,
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
