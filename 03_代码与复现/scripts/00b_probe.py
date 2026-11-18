"""诊断: 控制器语义 + 固定初态的方法 + 成功判据源码。"""
import os
os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np
import inspect
import robosuite as suite

env = suite.make(
    env_name="Lift", robots=["Panda"],
    has_renderer=False, has_offscreen_renderer=True,
    use_camera_obs=True, camera_names=["agentview"],
    camera_heights=84, camera_widths=84,
    control_freq=20, horizon=300, ignore_done=True, reward_shaping=False,
)

print("=== controller ===")
try:
    c = env.robots[0].controller
    print("type", type(c))
    print("name", getattr(c, "name", None))
    for attr in ["control_delta", "uncouple_pos_ori", "input_max", "output_max",
                 "action_limits", "kp", "dof", "use_delta", "control_type"]:
        if hasattr(c, attr):
            v = getattr(c, attr)
            print(attr, np.asarray(v).tolist() if not isinstance(v, (str, bool, int, float)) else v)
except Exception as e:
    print("controller probe err", e)

print("=== make signature (seed?) ===")
print(inspect.signature(suite.make))

print("=== reset signature ===")
print(inspect.signature(env.reset))

print("=== rng / placement ===")
print("env.rng", type(env.rng))
for attr in ["placement_initializer", "object_placement_initializer", "placement_sampler"]:
    print(attr, hasattr(env, attr), type(getattr(env, attr, None)))
pi = getattr(env, "placement_initializer", None)
if pi is not None:
    print("pi attrs", [a for a in vars(pi) if not a.startswith("__")])
    for k, s in getattr(pi, "samplers", {}).items():
        print("  sampler", k, "rng is env.rng:", getattr(s, "rng", None) is env.rng)

print("=== fixed-seed reset test ===")
def set_seed(e, seed):
    e.rng = np.random.default_rng(seed)
    pi = getattr(e, "placement_initializer", None)
    if pi is not None:
        pi.rng = e.rng
        for s in getattr(pi, "samplers", {}).values():
            s.rng = e.rng
set_seed(env, 777)
o1 = env.reset()
set_seed(env, 777)
o2 = env.reset()
print("cube_pos", o1["cube_pos"], o2["cube_pos"], "equal", np.allclose(o1["cube_pos"], o2["cube_pos"]))
print("eef_pos equal", np.allclose(o1["robot0_eef_pos"], o2["robot0_eef_pos"]))
print("image equal", np.allclose(o1["agentview_image"], o2["agentview_image"]))
set_seed(env, 778)
o3 = env.reset()
print("different seed cube", o3["cube_pos"])

print("=== _check_success source ===")
try:
    print(inspect.getsource(env._check_success))
except Exception as e:
    print("err", e)

print("=== reward source ===")
try:
    print(inspect.getsource(env.reward)[:2000])
except Exception as e:
    print("err", e)

print("=== step signature ===")
print(inspect.signature(env.step))
print("=== done ===")
