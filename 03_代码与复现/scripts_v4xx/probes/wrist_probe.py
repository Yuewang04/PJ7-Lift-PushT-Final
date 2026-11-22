"""Probe: after arm0 firmly grasps the hammer head, does wrist rotation actually
carry the hammer's axis?  Measures hammer axis (handle - head) before/after
10 steps of a single rotation action dim."""
import importlib.util, numpy as np, sys
spec = importlib.util.spec_from_file_location('h11', 'scripts_v454/handover_v11.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def axis(env):
    h = m.geom(env.sim, 'hammer_handle'); hd = m.geom(env.sim, 'hammer_head')
    v = h - hd; return v/np.linalg.norm(v), h

def grasp_and_lift(seed=60001):
    env = m.make_env(seed); obs = env.reset(); sim = env.sim
    for off in [np.zeros(3), np.array([0.006,0,0]), np.array([-0.006,0,0])]:
        obs,_ = m.servo(env, obs, 0, m.geom(sim,'hammer_head')+off+np.array([0,0,0.07]), -1.0,-1.0, max_steps=90)
        obs,_ = m.servo(env, obs, 0, m.geom(sim,'hammer_head')+off+np.array([0,0,0.004]), -1.0,-1.0, max_steps=60, tol=0.004)
        obs = m.hold(env, obs, 1.0, -1.0, 30)
        if obs is not None and env._get_task_info()[0]: break
        obs = m.hold(env, obs, -1.0, -1.0, 15)
    ok0 = bool(env._get_task_info()[0])
    obs,_ = m.servo(env, obs, 0, m.eef(obs,0)+np.array([0,0,0.10]), 1.0,-1.0, max_steps=80, max_step_size=0.008)
    return env, obs, ok0

# baseline: no rotation, 10 steps of pure grip-hold (does the axis drift by itself?)
env, obs, ok0 = grasp_and_lift()
a0, h0 = axis(env); print('grasp0=%s axis0=%s handle=%s' % (ok0, np.round(a0,3).tolist(), np.round(h0,3).tolist()))
for _ in range(10):
    act = np.zeros(14); act[6]=1.0; act[13]=-1.0
    obs,_,d,_ = env.step(act)
a1, h1 = axis(env); print('drift-only  axis1=%s  dangle=%.1f deg  dhandle=%.4f' % (
    np.round(a1,3).tolist(), np.degrees(np.arccos(np.clip(a0@a1,-1,1))), np.linalg.norm(h1-h0)))
env.close()

# per-dim rotation response
for idx in (3,4,5):
    env, obs, ok0 = grasp_and_lift()
    if not ok0:
        print('rot[%d]: grasp failed' % idx); env.close(); continue
    a0, h0 = axis(env)
    for _ in range(10):
        act = np.zeros(14); act[idx]=0.2; act[6]=1.0; act[13]=-1.0
        obs,_,d,_ = env.step(act)
        if d: break
    a1, h1 = axis(env)
    e = np.cross(a0,a1)
    print('rot[%d]=0.2x10 -> dangle=%.1f deg  axis=%s  dhandle=%.4f  rotvec=%s' % (
        idx, np.degrees(np.arccos(np.clip(a0@a1,-1,1))), np.round(a1,3).tolist(),
        np.linalg.norm(h1-h0), np.round(e,3).tolist()))
    env.close()
