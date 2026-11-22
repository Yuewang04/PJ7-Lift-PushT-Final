import numpy as np, robosuite as suite
env = suite.make(env_name="TwoArmHandover", robots=["Panda","Panda"], has_renderer=False,
                 has_offscreen_renderer=False, use_camera_obs=False, control_freq=20, horizon=200)
obs = env.reset()
def g(a): return float(np.sum(np.abs(np.asarray(obs["robot%d_gripper_qpos"%a]))))
print("init g0=%.4f g1=%.4f" % (g(0), g(1)))
for sign in (-1.0, 1.0):
    obs = env.reset()
    for _ in range(30):
        act = np.zeros(14); act[6] = sign; act[13] = sign
        obs, r, d, i = env.step(act)
    print("sign=%+.0f -> g0=%.4f g1=%.4f" % (sign, g(0), g(1)))
env.close()
