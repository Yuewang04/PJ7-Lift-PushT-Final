"""PJ7 必做①: robosuite Lift 环境验证 (相机 / 控制 / reset)。

在远端 /personal/wy/13_PJ7_Lift_ACT 下运行:
  CUDA_VISIBLE_DEVICES=1 MUJOCO_GL=egl .venv/bin/python scripts/00_env_check.py
"""
import os
import json
import traceback

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("MUJOCO_EGL_DEVICE_ID", "0")

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "01_env_check")
os.makedirs(OUT, exist_ok=True)

report = {}


def main():
    import robosuite as suite
    import robosuite

    report["robosuite_version"] = robosuite.__version__
    try:
        import mujoco
        report["mujoco_version"] = mujoco.__version__
    except Exception as e:
        report["mujoco_version"] = "ERR " + str(e)

    try:
        from robosuite.controllers import load_controller_config
        cfg = load_controller_config(default_controller="OSC_POSE")
        report["controller"] = "OSC_POSE"
    except Exception as e:
        report["controller_load_error"] = str(e)
        cfg = None

    env = suite.make(
        env_name="Lift",
        robots=["Panda"],
        controller_configs=cfg,
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        camera_names=["agentview"],
        camera_heights=128,
        camera_widths=128,
        control_freq=20,
        horizon=300,
        ignore_done=True,
        reward_shaping=False,
    )
    report["action_dim"] = int(env.action_dim)
    report["horizon"] = int(env.horizon)
    report["control_freq"] = float(env.control_freq)
    report["has_check_success"] = hasattr(env, "_check_success")

    # --- reset 可复现性 ---
    np.random.seed(1234)
    o1 = env.reset()
    np.random.seed(1234)
    o2 = env.reset()
    keys = sorted(o1.keys())
    report["obs_keys"] = keys
    report["obs_shapes"] = {k: list(np.asarray(v).shape) for k, v in o1.items()}
    report["obs_dtypes"] = {k: str(np.asarray(v).dtype) for k, v in o1.items()}
    same = []
    for k in keys:
        same.append(bool(np.allclose(np.asarray(o1[k]), np.asarray(o2[k]))))
    report["reset_reproducible"] = dict(zip(keys, same))

    # --- 相机观测 ---
    img_key = [k for k in o1 if k.endswith("_image")]
    report["image_keys"] = img_key
    if img_key:
        from PIL import Image
        im = np.asarray(o1[img_key[0]])
        report["image_first_shape"] = list(im.shape)
        report["image_first_minmax"] = [int(im.min()), int(im.max())]
        Image.fromarray(im).save(os.path.join(OUT, "camera_agentview_reset.png"))

    # --- 单步控制: 零动作 ---
    for i in range(5):
        o, r, d, info = env.step(np.zeros(env.action_dim))
    report["step_zero_ok"] = True
    report["done_after_5_zero_steps"] = bool(d)

    # --- 夹爪方向验证: 先 +1 再 -1, 各 15 步, 看 finger qpos 变化 ---
    def gripper_width(o):
        for k in o:
            if "gripper_qpos" in k:
                return float(np.sum(np.abs(np.asarray(o[k]).flatten())))
        return float("nan")

    w0 = gripper_width(o)
    for i in range(15):
        a = np.zeros(env.action_dim)
        a[-1] = 1.0
        o, r, d, info = env.step(a)
    w_plus = gripper_width(o)
    for i in range(15):
        a = np.zeros(env.action_dim)
        a[-1] = -1.0
        o, r, d, info = env.step(a)
    w_minus = gripper_width(o)
    report["gripper_width"] = {"initial": w0, "after_+1_15steps": w_plus, "after_-1_15steps": w_minus}
    report["gripper_close_action_sign"] = 1.0 if w_plus < w_minus else -1.0

    # --- 相机在动作后仍可读 + 保存第二帧 ---
    if img_key:
        from PIL import Image
        Image.fromarray(np.asarray(o[img_key[0]])).save(os.path.join(OUT, "camera_agentview_after_action.png"))

    env.close()
    report["status"] = "OK"


try:
    main()
except Exception:
    report["status"] = "FAILED"
    report["traceback"] = traceback.format_exc()

with open(os.path.join(OUT, "env_check.json"), "w") as f:
    json.dump(report, f, indent=2, ensure_ascii=False, default=str)
print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
