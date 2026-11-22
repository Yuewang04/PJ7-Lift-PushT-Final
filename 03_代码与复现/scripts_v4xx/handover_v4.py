"""Two-arm handover: proven action sequence + arm1 retry + terminated-safe.
The proven sequence (verified success on seed 60001) uses gripper=-1 during
approach/descend (closed claw pressing onto object) and holds it closed.
"""
import json, argparse
import numpy as np
import robosuite as suite

J = {
    0: np.array([[0.0, -0.0109, 0.0], [0.0110, -0.0003, -0.0013], [-0.0010, -0.0001, 0.0113]]),
    1: np.array([[0.0, 0.0109, 0.0001], [-0.0110, 0.0003, 0.0014], [-0.0009, -0.0001, 0.0112]]),
}
PINV = {k: np.linalg.pinv(v) for k, v in J.items()}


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
    a[arm*7:arm*7+3] = np.clip(PINV[arm] @ np.asarray(dw), -1, 1)
    a[arm*7+3:arm*7+6] = 0.0
    a[arm*7+6] = g


def servo(env, obs, arm, target, gripper, other_gripper, max_steps=120, tol=0.006, max_step_size=0.015):
    for _ in range(max_steps):
        if obs is None: return obs, False
        cur = eef(obs, arm); err = np.asarray(target) - cur
        dist = np.linalg.norm(err)
        if dist < tol: break
        sd = err/max(dist,1e-6)*min(dist, max_step_size)
        a = np.zeros(14); set_action(a, arm, sd, gripper); a[(1-arm)*7+6] = other_gripper
        obs, done = step_safe(env, a)
        if done: return obs, False
    if obs is None: return None, False
    return obs, bool(np.linalg.norm(np.asarray(target)-eef(obs,arm)) < tol*2.5)


def hold(env, obs, g0, g1, steps):
    for _ in range(steps):
        if obs is None: return obs
        a = np.zeros(14); a[6] = g0; a[13] = g1
        obs, done = step_safe(env, a)
        if done: return None
    return obs


def test_handover(seed, handover_y=-0.05, lift_h=0.10, arm1_retries=4):
    env = make_env(seed); obs = env.reset(); sim = env.sim
    # Arm0: approach + descend + grasp (proven sequence: -1 approach, +1 in grasp hold)
    obs, _ = servo(env, obs, 0, geom(sim,"hammer_head")+np.array([0,0,0.06]), -1.0, -1.0, max_steps=100)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"appr0_term"}
    obs, _ = servo(env, obs, 0, geom(sim,"hammer_head")+np.array([0,0,0.003]), -1.0, -1.0, max_steps=60, tol=0.004)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"desc0_term"}
    obs = hold(env, obs, 1.0, -1.0, 30)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"grasp0_term"}
    if not env._get_task_info()[0]:
        env.close(); return {"seed":int(seed),"success":False,"stage":"grasp0","g0":grip(obs,0)}

    # Arm0 lift + move to handover
    obs, _ = servo(env, obs, 0, eef(obs,0)+np.array([0,0,lift_h]), 1.0, -1.0, max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"lift0_term"}
    cur = eef(obs,0)
    obs, _ = servo(env, obs, 0, np.array([cur[0],handover_y,cur[2]]), 1.0, -1.0, max_steps=120, max_step_size=0.008)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"move0_term"}

    # Arm1 grasp handle: proven sequence with retries
    ok1, g1 = False, 0.0
    for attempt in range(arm1_retries):
        obs, _ = servo(env, obs, 1, geom(sim,"hammer_handle")+np.array([0,0,0.06]), -1.0, 1.0, max_steps=100)
        if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"appr1_term"}
        obs, _ = servo(env, obs, 1, geom(sim,"hammer_handle")+np.array([0,0,0.002]), -1.0, 1.0, max_steps=80, tol=0.004)
        if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"desc1_term"}
        obs = hold(env, obs, 1.0, 1.0, 35)   # grasp both
        if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"grasp1_term"}
        g1 = grip(obs,1); ti = env._get_task_info()
        if ti[1] and g1 > 0.04:
            ok1 = True; break
        # retry: open arm1 only, retract, re-approach
        obs = hold(env, obs, 1.0, -1.0, 25)
        if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"reopen1_term"}
        obs, _ = servo(env, obs, 1, eef(obs,1)+np.array([0,0,0.035]), 1.0, 1.0, max_steps=45)
        if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"retract1_term"}
    if not ok1:
        env.close(); return {"seed":int(seed),"success":False,"stage":"grasp1","g1":g1}

    # Arm0 release + retract
    obs = hold(env, obs, -1.0, 1.0, 25)   # open arm0
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"reopen0_term"}
    obs, _ = servo(env, obs, 0, eef(obs,0)+np.array([0,-0.08,0.03]), -1.0, 1.0, max_steps=50)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"retract0_term"}
    # Arm1 lift
    obs, _ = servo(env, obs, 1, eef(obs,1)+np.array([0,0,0.12]), 1.0, -1.0, max_steps=80, max_step_size=0.008)
    if obs is None: env.close(); return {"seed":int(seed),"success":False,"stage":"lift1_term"}
    success = bool(env._check_success())
    # hold 30 steps
    obs = hold(env, obs, 1.0, 1.0, 30)
    success_hold = bool(env._check_success()) if obs is not None else False
    ti = env._get_task_info()
    h_rel = ti[2]-ti[3]
    env.close()
    return {"seed":int(seed),"success":success,"success_hold":success_hold,"stage":"done",
            "g0":grip(obs,0) if obs is not None else -1,"g1":grip(obs,1) if obs is not None else -1,
            "h_rel":float(h_rel),"arm1_handle":bool(ti[1])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--handover-y", type=float, default=-0.05)
    ap.add_argument("--lift-h", type=float, default=0.10)
    ap.add_argument("--retries", type=int, default=4)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for s in [int(x) for x in a.seeds.split(",")]:
        try: r = test_handover(s, a.handover_y, a.lift_h, a.retries)
        except Exception as e: r = {"seed":int(s),"success":False,"stage":"exception","err":str(e)[:100]}
        rows.append(r)
        print("SEED %d succ=%s hold=%s stage=%s g1=%.3f" % (s,r.get("success"),r.get("success_hold"),r.get("stage"),r.get("g1",0)),flush=True)
    n_ok = sum(1 for r in rows if r.get("success"))
    n_hold = sum(1 for r in rows if r.get("success_hold"))
    out = {"protocol":"proven-sequence two-arm handover + arm1 retry + terminated-safe",
           "env":"TwoArmHandover","handover_y":a.handover_y,"lift_h":a.lift_h,"retries":a.retries,
           "n_ok":n_ok,"n_hold":n_hold,"n_total":len(rows),"rows":rows}
    json.dump(out, open(a.out,"w"), indent=2)
    print("SUMMARY n_ok=%d/%d n_hold=%d/%d" % (n_ok,len(rows),n_hold,len(rows)),flush=True)
