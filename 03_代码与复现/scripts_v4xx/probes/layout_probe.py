import importlib.util, numpy as np
spec = importlib.util.spec_from_file_location('h11','scripts_v454/handover_v11.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env = m.make_env(60001); obs = env.reset(); sim = env.sim
G = lambda n: np.round(sim.data.geom_xpos[sim.model.geom_name2id(n)],4).tolist()
S = lambda n: np.round(sim.data.site_xpos[sim.model.site_name2id(n)],4).tolist()
print('eef0   =', np.round(m.eef(obs,0),4).tolist(), ' eef1 =', np.round(m.eef(obs,1),4).tolist())
print('table  =', S('table_top'))
h, hd = m.geom(sim,'hammer_handle'), m.geom(sim,'hammer_head')
v = h-hd
print('handle =', np.round(h,4).tolist(), ' head =', np.round(hd,4).tolist())
print('|handle-head| = %.4f' % np.linalg.norm(v), ' axis =', np.round(v/np.linalg.norm(v),3).tolist())
print('hammer body =', np.round(sim.data.body_xpos[sim.model.body_name2id('hammer')],4).tolist())
print('handle geom size =', np.round(sim.model.geom_size[sim.model.geom_name2id('hammer_handle')],4).tolist())
print('handle geoms =', [sim.model.geom_id2name(i) for i in env.hammer.handle_geoms])
print('all hammer geoms =', [sim.model.geom_id2name(i) for i in range(sim.model.ngeom) if sim.model.geom_id2name(i) and 'hammer' in sim.model.geom_id2name(i)])
print('handle_length = %.4f  head_halfsize = %.4f  top_offset = %s  height_threshold = %.4f' % (
    env.hammer.handle_length, env.hammer.head_halfsize, np.round(env.hammer.top_offset,4).tolist(), env.height_threshold))
env.close()
