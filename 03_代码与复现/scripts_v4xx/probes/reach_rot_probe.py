import importlib.util, numpy as np, robosuite.utils.transform_utils as T
spec=importlib.util.spec_from_file_location('h11','scripts_v454/handover_v11.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
env=m.make_env(60001); obs=env.reset()
for tgt in ([0,0,0.90],[0,0,0.84],[0,0,0.82],[0,-0.05,0.83],[0.0,0.0,0.86]):
    obs,ok=m.servo(env,obs,1,np.array(tgt,float),-1.0,-1.0,max_steps=100)
    print('arm1 tgt',tgt,'-> eef',np.round(m.eef(obs,1),3).tolist(),'ok',ok)
env.close()
# rotation response
env=m.make_env(60001); obs=env.reset()
def yaw(o):
    R=np.array(o['robot1_eef_quat']); q=np.array(o['robot1_eef_quat'])
    return round(float(np.degrees(T.mat2euler(T.quat2mat(q))[2])),1)
print('yaw start',yaw(obs))
for idx in (10,11,12):
    env2=m.make_env(60001); o2=env2.reset(); y0=yaw(o2)
    for _ in range(10):
        a=np.zeros(14); a[idx]=0.2; a[13]=-1.0; a[6]=-1.0
        o2,r,d,i=env2.step(a)
    print('act[%d]=0.2 x10 -> yaw %s -> %s'%(idx,y0,yaw(o2)))
    env2.close()
