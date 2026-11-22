import numpy as np, robosuite as suite
env = suite.make(env_name="TwoArmHandover", robots=["Panda","Panda"], has_renderer=False,
                 has_offscreen_renderer=False, use_camera_obs=False, control_freq=20, horizon=400)
print("action_dim=", env.action_dim, "n_action=", env.action_dim)
rc = env.robots[0].composite_controller
print("composite=", type(rc).__name__, [n for n,_ in getattr(rc,"all_controllers",{}).items()] if hasattr(rc,"all_controllers") else "")
def run(act, n=10):
    obs = env.reset(); p0 = np.asarray(obs["robot0_eef_pos"]).copy()
    for _ in range(n):
        a = np.zeros(14); a[0:6] = act; a[6] = 1.0; a[13] = -1.0
        obs, r, d, i = env.step(a)
        if d: break
    return np.round(np.asarray(obs["robot0_eef_pos"])-p0, 4).tolist()
for name, act in [("dy+0.5",[0,0.5,0,0,0,0]), ("dy-0.5",[0,-0.5,0,0,0,0]),
                  ("dz+0.5",[0,0,0.5,0,0,0]), ("dx+0.5",[0.5,0,0,0,0,0])]:
    print(name, "-> dp", run(act))
env.close()
