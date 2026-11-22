import importlib.util, numpy as np
spec = importlib.util.spec_from_file_location('h15','scripts_v454/handover_v15.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env = m.make_env(60002); obs = env.reset(); sim = env.sim
print('handle_length=%.4f head_halfsize=%.4f' % (env.hammer.handle_length, env.hammer.head_halfsize))
print('handle geom size', np.round(sim.model.geom_size[sim.model.geom_name2id('hammer_handle')],4).tolist())
print('head   geom size', np.round(sim.model.geom_size[sim.model.geom_name2id('hammer_head')],4).tolist())
a, h, hd = m.hammer_axis(sim)
print('handle', np.round(h,3).tolist(), 'head', np.round(hd,3).tolist(), '|v|=%.4f'%np.linalg.norm(h-hd))
print('=> handle spans %.3f .. %.3f from head centre' % (np.linalg.norm(h-hd)-env.hammer.handle_length/2,
                                                         np.linalg.norm(h-hd)+env.hammer.handle_length/2))
env.close()

for off in (0.0, 0.03, 0.05, 0.07):
    for seed in (60002, 60003):
        env = m.make_env(seed); obs = env.reset(); sim = env.sim
        got, g = False, 9.9
        for att in range(3):
            a_, hh, _ = m.hammer_axis(sim)
            pt = hh + off * a_
            obs, _ = m.servo(env, obs, 0, pt + np.array([0,0,0.075]), -1.0,-1.0, max_steps=90)
            obs, _ = m.servo(env, obs, 0, pt + np.array([0,0,0.002]), -1.0,-1.0, max_steps=70, tol=0.004)
            obs = m.hold(env, obs, 1.0, -1.0, 32)
            g = m.grip(obs,0)
            if g < 0.045 and env._get_task_info()[0]: got=True; break
            obs = m.hold(env, obs, -1.0,-1.0, 15)
        # transport quality: lift then stage
        obs, _ = m.servo(env, obs, 0, m.eef(obs,0)+np.array([0,0,0.10]), 1.0,-1.0, max_steps=80, mss=0.008)
        obs, okal, _ = m.servo_pose(env, obs, 0, m.eef(obs,0), 1.0,-1.0, max_steps=90, tol=0.004, ang_tol=0.12, mss=0.004)
        a2,_,_ = m.hammer_axis(sim)
        ang = float(np.degrees(np.arccos(np.clip(a2@m.AXIS_T,-1,1))))
        obs, okd, tail = m.deliver(env, obs, m.STAGE_TAIL, cycles=40, hold_other=np.array([0,0.24,1.06]), off=max(off+0.055,0.06))
        err = float(np.linalg.norm(m.STAGE_TAIL-tail)) if tail is not None else 9.9
        print('off=%+.3f seed=%d got0=%s g0=%.4f align=%.1fdeg stage_err=%.4f' % (off, seed, got, g, ang, err), flush=True)
        env.close()
