import numpy as np, robosuite as suite
env = suite.make(env_name="TwoArmHandover", robots=["Panda","Panda"], has_renderer=False,
                 has_offscreen_renderer=False, use_camera_obs=False, control_freq=20, horizon=400)
def run(arm, act, n=10):
    obs = env.reset(); p0 = np.asarray(obs["robot%d_eef_pos"%arm]).copy()
    for _ in range(n):
        a = np.zeros(14); a[arm*7:arm*7+3] = act; a[arm*7+6] = 1.0; a[(1-arm)*7+6] = -1.0
        obs, r, d, i = env.step(a)
        if d: break
    return np.round(np.asarray(obs["robot%d_eef_pos"%arm])-p0, 4).tolist()
print("arm1 dy+0.5 ->", run(1,[0,0.5,0]))
print("arm1 dx+0.5 ->", run(1,[0.5,0,0]))
print("arm1 dz+0.5 ->", run(1,[0,0,0.5]))
print("arm0 gain z 0.3x20 ->", run(0,[0,0,0.3],20))
env.close()
