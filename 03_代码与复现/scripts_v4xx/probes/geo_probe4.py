import importlib.util, numpy as np
spec=importlib.util.spec_from_file_location('h10','scripts_v454/handover_v10.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env=m.make_env(60001); obs=env.reset(); sim=env.sim
bid=sim.model.body_name2id('hammer_root')
print('hammer_root xmat cols=',np.round(sim.data.body_xmat[bid].reshape(3,3),3).tolist())
h=np.array(m.geom(sim,'hammer_handle')); hd=np.array(m.geom(sim,'hammer_head'))
v=h-hd; print('handle-head vector=',np.round(v,4).tolist(),' len=%.4f'%np.linalg.norm(v))
print('unit=',np.round(v/np.linalg.norm(v),3).tolist())
print('geom sizes: handle',np.round(sim.model.geom_size[sim.model.geom_name2id('hammer_handle')],4).tolist(),
      'head',np.round(sim.model.geom_size[sim.model.geom_name2id('hammer_head')],4).tolist())
# rotation response: arm1 action[3:6]
for i in range(3):
    env2=m.make_env(60001); o2=env2.reset()
    q0=np.array(o2['robot1_eef_quat'])
    for _ in range(10):
        a=np.zeros(14); a[7+i]=0.2; a[13]=-1.0; a[6]=-1.0
        o2,r,d,inf=env2.step(a)
    q1=np.array(o2['robot1_eef_quat'])
    import robosuite.utils.transform_utils as T
    dq=T.quat_multiply(q1,T.quat_inverse(q0)); ax,ang=T.quat2axisangle(dq)
    print('act[%d]=0.2 x10 -> rot axis=%s angle=%.3f rad'%(i,np.round(ax,3).tolist(),ang))
    env2.close()
env.close()
