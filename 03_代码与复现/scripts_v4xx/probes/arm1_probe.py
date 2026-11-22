import numpy as np, robosuite as suite
env = suite.make(env_name="TwoArmHandover", robots=["Panda","Panda"], has_renderer=False,
                 has_offscreen_renderer=False, use_camera_obs=False, control_freq=20, horizon=1500)
GAIN=0.0111
def bmap(a,dw): return np.array([dw[1],-dw[0],dw[2]]) if a==0 else np.array([-dw[1],dw[0],dw[2]])
def servo(obs, arm, target, steps=120, tol=0.006, mss=0.012, tag=""):
    for k in range(steps):
        err=np.asarray(target)-np.asarray(obs["robot%d_eef_pos"%arm]); d=np.linalg.norm(err)
        if d<tol: return obs,k,True
        sd=err/max(d,1e-9)*min(d,mss)
        act=np.zeros(14); act[arm*7:arm*7+3]=np.clip(bmap(arm,sd)/GAIN,-1,1); act[arm*7+6]=-1.0; act[(1-arm)*7+6]=-1.0
        obs,r,done,i=env.step(act)
        if done: return obs,k,False
    return obs,steps,False
obs=env.reset()
print("start eef1=",np.round(obs["robot1_eef_pos"],3).tolist())
for tgt in ([0.0,0.0,0.90],[0.0,-0.10,0.85],[0.05,-0.12,0.84],[0.0,-0.10,1.00],[0.0,0.05,0.90]):
    obs,k,ok=servo(obs,1,tgt)
    print("tgt",tgt,"-> eef1",np.round(obs["robot1_eef_pos"],3).tolist(),"steps",k,"ok",ok)
env.close()
