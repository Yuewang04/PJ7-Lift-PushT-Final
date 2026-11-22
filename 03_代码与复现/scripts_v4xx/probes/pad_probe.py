import importlib.util, numpy as np
spec=importlib.util.spec_from_file_location('h10','scripts_v454/handover_v10.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env=m.make_env(60001); obs=env.reset(); sim=env.sim
G=lambda n: sim.data.geom_xpos[sim.model.geom_name2id(n)].copy()
# replicate v10 up to delivery
for att,off in enumerate([np.zeros(3)]):
    obs,_=m.servo(env,obs,0,m.geom(sim,'hammer_head')+off+np.array([0,0,0.07]),-1.0,-1.0,max_steps=90)
    obs,_=m.servo(env,obs,0,m.geom(sim,'hammer_head')+off+np.array([0,0,0.004]),-1.0,-1.0,max_steps=60,tol=0.004)
    obs=m.hold(env,obs,1.0,-1.0,30)
print('ti0',env._get_task_info()[0])
obs,_=m.servo(env,obs,0,m.eef(obs,0)+np.array([0,0,0.10]),1.0,-1.0,max_steps=80,max_step_size=0.008)
obs,_=m.servo(env,obs,1,np.array([0.0,0.02,0.98]),-1.0,1.0,max_steps=110)
park=m.eef(obs,1).copy()
obs,ok,h=m.servo_handle(env,obs,0,park+np.array([0,0,0.004]),1.0,-1.0,cycles=8,steps=15,tol=0.006)
print('park',np.round(park,4).tolist(),'handle',np.round(G('hammer_handle'),4).tolist(),'ok',ok)
for nm in ['gripper1_right_finger1_pad_collision','gripper1_right_finger2_pad_collision','gripper1_right_finger1_collision','gripper1_right_finger2_collision']:
    print(' ',nm,np.round(G(nm),4).tolist())
print('eef1',np.round(m.eef(obs,1),4).tolist())
obs=m.hold(env,obs,1.0,1.0,35)
print('after close g1=%.4f ti1=%s'%(m.grip(obs,1),env._get_task_info()[1]))
for nm in ['gripper1_right_finger1_pad_collision','gripper1_right_finger2_pad_collision']:
    print('  pad',nm,np.round(G(nm),4).tolist())
print('handle after',np.round(G('hammer_handle'),4).tolist())
env.close()
