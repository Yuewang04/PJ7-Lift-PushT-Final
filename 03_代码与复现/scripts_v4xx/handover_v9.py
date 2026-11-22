"""Two-arm handover v9 -- correct base-frame action mapping + closed-loop handle transport.

ROOT CAUSE (measured, not guessed):
  robosuite's OSC_POSE action is expressed in the ROBOT BASE frame, not world,
  and the two Pandas in TwoArmHandover are mounted with opposite yaw (+90 / -90).
  Measured one-step responses:
      arm0: action(+x) -> world(+y),  action(+y) -> world(-x)
      arm1: action(+x) -> world(+x),  action(+y) -> world(-y)
      gain ~= 0.0111 m per step at |action|=1
  v4/v5..v7 fed `pinv(J) @ dw` (a joint-space delta) into a Cartesian action slot,
  which inverted arm1's y axis and diverged for large errors -- that is why 20/30
  seeds could never grasp the handle, and why arm1's eef "flew away" in the trace.

v9 keeps the proven grasp order but:
  1) commands world-frame deltas through the measured per-arm base mapping;
  2) transports arm0 in closed loop on the HANDLE position into arm1's reachable
     band (y >= -0.03);
  3) re-adjusts the handle and retries when arm1 misses (cooperative retry).
"""
import json, argparse
import numpy as np
import robosuite as suite

GAIN = 0.0111   # metres of eef travel per step at |action| = 1 (measured)


def base_map(arm, dw):
    """world-frame delta -> robot-base-frame delta (measured empirically)."""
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


def set_action(a, arm, dw, g):
    b = base_map(arm, np.asarray(dw, dtype=np.float64))
    a[arm * 7:arm * 7 + 3] = np.clip(b / GAIN, -1, 1)
    a[arm * 7 + 3:arm * 7 + 6] = 0.0
    a[arm * 7 + 6] = g


def servo(env, obs, arm, target, gripper, other_gripper,
          max_steps=120, tol=0.006, max_step_size=0.012):
    target = np.asarray(target, dtype=np.float64)
    for _ in range(max_steps):
        if obs is None: return obs, False
        err = target - eef(obs, arm)
        dist = np.linalg.norm(err)
        if dist < tol: break
        sd = err / max(dist, 1e-9) * min(dist, max_step_size)
        a = np.zeros(14); set_action(a, arm, sd, gripper); a[(1 - arm) * 7 + 6] = other_gripper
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
                 cycles=6, steps=20, tol=0.012, max_step_size=0.010):
    """Closed loop on the HANDLE geometry: re-measure the eef->handle offset every
    cycle so the swinging hammer is actually driven to the handoff point."""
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


def test_handover(seed, handover_y=0.0, lift_h=0.10, arm1_retries=3, coop_cycles=3, verbose=False):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": int(seed)}

    # ---------- arm0: approach head (open claw), descend, close ----------
    got0 = False
    for att, off in enumerate([np.zeros(3), np.array([0.006, 0.0, 0.0]), np.array([-0.006, 0.0, 0.0]),
                               np.array([0.0, 0.006, 0.0])]):
        obs, _ = servo(env, obs, 0, geom(sim, "hammer_head") + off + np.array([0, 0, 0.07]),
                       -1.0, -1.0, max_steps=90)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "appr0_term"}
        obs, _ = servo(env, obs, 0, geom(sim, "hammer_head") + off + np.array([0, 0, 0.004]),
                       -1.0, -1.0, max_steps=60, tol=0.004)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "desc0_term"}
        obs = hold(env, obs, 1.0, -1.0, 30)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0_term"}
        ti0 = env._get_task_info()[0]
        if verbose:
            print("   grasp0 att%d ti0=%s g0=%.4f head=%s eef0=%s" %
                  (att, ti0, grip(obs, 0), np.round(geom(sim, "hammer_head"), 3).tolist(),
                   np.round(eef(obs, 0), 3).tolist()), flush=True)
        if ti0:
            got0 = True; break
        obs = hold(env, obs, -1.0, -1.0, 15)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen0_term"}
    if not got0:
        env.close(); return {"seed": int(seed), "success": False, "stage": "grasp0", "g0": grip(obs, 0)}

    # ---------- arm0 lift ----------
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, 0, lift_h]), 1.0, -1.0,
                   max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "lift0_term"}
    h0 = geom(sim, "hammer_handle")
    log["handle_after_lift"] = np.round(h0, 3).tolist()

    # ---------- closed-loop transport: put the HANDLE where arm1 can reach ----------
    tgt_y = float(np.clip(handover_y, -0.03, 0.08))
    obs, ok_h, h = servo_handle(env, obs, 0, np.array([0.0, tgt_y, h0[2]]), 1.0, -1.0)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "move0_term"}
    log["handle_target_y"] = tgt_y
    log["handle_after_move"] = np.round(h, 3).tolist() if h is not None else None
    log["handle_ok"] = bool(ok_h)
    if verbose:
        print("   transport ok=%s handle=%s eef0=%s" % (ok_h, log["handle_after_move"],
                                                       np.round(eef(obs, 0), 3).tolist()), flush=True)

    # ---------- arm1 grasp (retry + cooperative re-adjust) ----------
    ok1, g1, cyc = False, 0.0, -1
    for cyc in range(coop_cycles):
        for attempt in range(arm1_retries):
            obs, _ = servo(env, obs, 1, geom(sim, "hammer_handle") + np.array([0, 0, 0.07]),
                           -1.0, 1.0, max_steps=90)
            if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "appr1_term"}
            obs, _ = servo(env, obs, 1, geom(sim, "hammer_handle") + np.array([0, 0, 0.004]),
                           -1.0, 1.0, max_steps=60, tol=0.004)
            if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "desc1_term"}
            if verbose:
                print("   cyc%d att%d eef1=%s handle=%s" % (cyc, attempt,
                      np.round(eef(obs, 1), 3).tolist(), np.round(geom(sim, "hammer_handle"), 3).tolist()), flush=True)
            obs = hold(env, obs, 1.0, 1.0, 35)
            if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "grasp1_term"}
            g1 = grip(obs, 1); ti = env._get_task_info()
            if ti[1] and g1 > 0.04:
                ok1 = True; break
            obs = hold(env, obs, 1.0, -1.0, 25)
            if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen1_term"}
            obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.04]), 1.0, 1.0, max_steps=40)
            if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract1_term"}
        if ok1:
            break
        hp = geom(sim, "hammer_handle")
        tgt_y = float(np.clip(hp[1] + 0.025, -0.03, 0.08))
        obs, ok_h, h = servo_handle(env, obs, 0, np.array([hp[0], tgt_y, hp[2]]), 1.0, 1.0,
                                    cycles=4, steps=20, tol=0.010)
        if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "coop_term"}
        log["coop_target_y"] = tgt_y
        log["coop_handle"] = np.round(geom(sim, "hammer_handle"), 3).tolist()
    if not ok1:
        env.close()
        r = {"seed": int(seed), "success": False, "stage": "grasp1", "g1": g1, "coop_cycles": cyc + 1}
        r.update(log); return r

    # ---------- arm0 release, arm1 lifts ----------
    obs = hold(env, obs, -1.0, 1.0, 25)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "reopen0_term"}
    obs, _ = servo(env, obs, 0, eef(obs, 0) + np.array([0, -0.08, 0.04]), -1.0, 1.0, max_steps=50)
    if obs is None: env.close(); return {"seed": int(seed), "success": False, "stage": "retract0_term"}
    obs, _ = servo(env, obs, 1, eef(obs, 1) + np.array([0, 0, 0.12]), 1.0, -1.0,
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
         "h_rel": float(h_rel), "arm1_handle": bool(ti[1]), "coop_cycles": cyc + 1}
    r.update(log)
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--handover-y", type=float, default=0.0)
    ap.add_argument("--lift-h", type=float, default=0.10)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--coop", type=int, default=3)
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for s in [int(x) for x in a.seeds.split(",")]:
        try:
            r = test_handover(s, a.handover_y, a.lift_h, a.retries, a.coop, a.verbose)
        except Exception as e:
            r = {"seed": int(s), "success": False, "stage": "exception", "err": str(e)[:120]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s g0=%.3f g1=%.3f hy=%s" % (
            s, r.get("success"), r.get("success_hold"), r.get("stage"),
            r.get("g0", 0) or 0, r.get("g1", 0) or 0,
            (r.get("handle_after_move") or [None, None, None])[1]), flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol": "v9 base-frame action mapping + closed-loop handle transport + cooperative retry",
           "env": "TwoArmHandover", "gain": GAIN, "handover_y": a.handover_y, "lift_h": a.lift_h,
           "arm1_retries": a.retries, "coop_cycles": a.coop,
           "n_ok": n_ok, "n_hold": n_hold, "n_total": len(rows), "rows": rows}
    json.dump(out, open(a.out, "w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok, len(rows), n_hold, len(rows)), flush=True)
