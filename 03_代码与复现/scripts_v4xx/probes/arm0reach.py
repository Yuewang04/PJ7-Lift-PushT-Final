import importlib.util, numpy as np
spec = importlib.util.spec_from_file_location('h13','scripts_v454/handover_v13.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env = m.make_env(60001); obs = env.reset(); sim = env.sim
print('eef0 reset =', np.round(m.eef(obs,0),3).tolist())
for tgt in ([0,-0.30,0.95],[0,-0.20,0.95],[0,-0.10,0.95],[0,-0.01,0.95],[0,0.05,0.95],[0,-0.01,0.90]):
    obs, ok = m.servo(env, obs, 0, np.array(tgt,float), -1.0, -1.0, max_steps=140, mss=0.010)
    print('tgt', tgt, '-> eef0', np.round(m.eef(obs,0),3).tolist(), 'ok', ok,
          'err %.3f' % float(np.linalg.norm(np.array(tgt,float)-m.eef(obs,0))))
env.close()
