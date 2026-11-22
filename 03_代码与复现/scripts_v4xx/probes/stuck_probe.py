"""Probe: why does arm0 stall at y=-0.46 when transporting +y?

For a failing seed (60008) and a succeeding seed (60009) we replay v15's
grasp -> lift -> align, then command a pure +y translation and watch:
  * how far eef0 actually moves in y per 10 steps
  * robot0 joint values vs their limits (is a joint saturated?)
  * the same experiment WITHOUT the 180-deg yaw alignment (to isolate the
    hypothesis that the axis-alignment loop parks the wrist on a joint limit).
"""
import importlib.util, numpy as np, sys, json

spec = importlib.util.spec_from_file_location('h15', 'scripts_v454/handover_v15.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def joints(env):
    """qpos of arm0 + per-joint distance to the nearest MuJoCo hinge limit (rad)."""
    sim = env.sim
    idx = np.asarray(env.robots[0]._ref_joint_pos_indexes)
    q = np.asarray(sim.data.qpos[idx], dtype=np.float64)
    slack = np.full(len(idx), 9.9)
    for k, adr in enumerate(idx):
        jid = int(np.where(sim.model.jnt_qposadr == adr)[0][0])
        if int(sim.model.jnt_type[jid]) == 3:  # hinge
            lo, hi = sim.model.jnt_range[jid]
            slack[k] = min(q[k] - lo, hi - q[k])
    return q, None, None, slack


def run(seed, do_align, dy_steps=60, tag=""):
    env = m.make_env(seed); obs = env.reset(); sim = env.sim
    log = {"seed": seed, "align": do_align, "tag": tag}
    # grasp handle
    got0, g0v = False, 9.9
    for att in range(7):
        a_, hh, _ = m.hammer_axis(sim)
        pt = hh + m.GRASP_OFF * a_
        obs, _ = m.servo(env, obs, 0, pt + np.array([0, 0, 0.075]), -1.0, -1.0, max_steps=90)
        if obs is None: return log
        obs, _ = m.servo(env, obs, 0, pt + np.array([0, 0, 0.002]), -1.0, -1.0, max_steps=70, tol=0.004)
        if obs is None: return log
        obs = m.hold(env, obs, 1.0, -1.0, 32)
        if obs is None: return log
        g0v = m.grip(obs, 0)
        if g0v < 0.066 and env._get_task_info()[0]:
            got0 = True; break
        obs = m.hold(env, obs, -1.0, -1.0, 15)
        if obs is None: return log
    if not got0:
        log["grasp0"] = False; return log
    log["grasp0"] = True; log["g0"] = round(g0v, 4)
    # lift
    obs, _ = m.servo(env, obs, 0, m.eef(obs, 0) + np.array([0, 0, 0.10]), 1.0, -1.0,
                     max_steps=80, mss=0.008)
    if obs is None: return log
    a_, h, _ = m.hammer_axis(sim)
    log["after_lift"] = {"eef0": np.round(m.eef(obs, 0), 3).tolist(),
                         "axis": np.round(a_, 3).tolist(),
                         "ang_to_y": round(float(np.degrees(np.arccos(np.clip(a_ @ m.AXIS_T, -1, 1)))), 1)}
    q, lo, hi, slack = joints(env)
    log["after_lift"]["qpos"] = np.round(q, 3).tolist()
    log["after_lift"]["slack"] = np.round(slack, 3).tolist()

    if do_align:
        for k in range(3):
            obs, ok, ang = m.servo_pose(env, obs, 0, m.eef(obs, 0), 1.0, -1.0,
                                        max_steps=60, tol=0.004, ang_tol=0.12, mss=0.004)
            if obs is None: return log
        a_, h, _ = m.hammer_axis(sim)
        q, lo, hi, slack = joints(env)
        log["after_align"] = {"ok": bool(ok), "axis": np.round(a_, 3).tolist(),
                              "ang_to_y": round(float(np.degrees(np.arccos(np.clip(a_ @ m.AXIS_T, -1, 1)))), 1),
                              "qpos": np.round(q, 3).tolist(), "slack": np.round(slack, 3).tolist()}

    # pure +y command
    y0 = float(m.eef(obs, 0)[1]); trace = []
    for i in range(dy_steps):
        act = np.zeros(14)
        act[0:3] = np.clip(m.base_map(0, np.array([0.0, 0.006, 0.0])) / m.GAIN, -1, 1)
        act[6] = 1.0; act[13] = -1.0
        obs, done = m.step_safe(env, act)
        if obs is None: break
        if i % 10 == 9:
            q, lo, hi, slack = joints(env)
            trace.append({"i": i, "eef0": np.round(m.eef(obs, 0), 3).tolist(),
                          "dy": round(float(m.eef(obs, 0)[1]) - y0, 3),
                          "min_slack": round(float(slack.min()), 3),
                          "argmin": int(np.argmin(slack)), "qpos": np.round(q, 2).tolist()})
    log["plus_y"] = trace
    env.close()
    return log


if __name__ == "__main__":
    out = []
    for seed in (60008, 60009):
        for al in (True, False):
            r = run(seed, al, tag="align" if al else "noalign")
            out.append(r)
            print("SEED %d align=%s grasp0=%s" % (seed, al, r.get("grasp0")), flush=True)
            print("   after_lift", r.get("after_lift"), flush=True)
            if "after_align" in r: print("   after_align", r["after_align"], flush=True)
            for t in r.get("plus_y", []): print("   ", t, flush=True)
    json.dump(out, open("/tmp/stuck_probe.json", "w"), indent=2)
