"""拓展轴：Lift 其他形状抓取。

做法：monkey-patch robosuite Lift 模块里的 BoxObject 构造器，使官方 _load_model
原样运行时把红色方块换成红色圆柱 / 长方体。物体 name 仍为 "cube"，完全保留
cube_pos / gripper_to_cube_pos 观测键与既有判据、cal3 视觉定位接口。
其余 arena / robot / controller / camera / placement 全部走官方 suite.make('Lift')。
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")

import numpy as np
import robosuite as suite
import robosuite.environments.manipulation.lift as lift_mod
from robosuite.models.objects import BoxObject, CylinderObject

from common import CAM_SIZE, ROBOT, CONTROL_FREQ, HORIZON

_ORIG_BOX = lift_mod.BoxObject
_PATCH = {"shape": None}


def _shape_box_factory(**kwargs):
    """替换官方 BoxObject(name='cube', size_min=[.02]*3, size_max=[.022]*3, ...)。"""
    shape = _PATCH["shape"]
    if shape is None or shape == "cube":
        return _ORIG_BOX(**kwargs)
    name = kwargs.get("name", "cube")
    rgba = kwargs.get("rgba", [1, 0, 0, 1])
    material = kwargs.get("material", None)
    rng = kwargs.get("rng", None)
    if shape == "cylinder":
        # 官方 size_min/max 是 [0.020,0.020,0.020]/[0.022,...]; 圆柱取 [半径, 半高]
        return CylinderObject(name=name, size=[0.021, 0.021], rgba=rgba,
                              material=material, rng=rng)
    elif shape == "rect":
        # 长方体：沿 y 拉长为 0.030, 其余 0.015 (同体积量级)
        return _ORIG_BOX(name=name, size_min=[0.015, 0.030, 0.020],
                         size_max=[0.015, 0.030, 0.020], rgba=rgba,
                         material=material, rng=rng)
    raise ValueError("unknown shape %s" % shape)


def make_shape(shape):
    _PATCH["shape"] = shape
    lift_mod.BoxObject = _shape_box_factory
    env = suite.make(
        env_name="Lift", robots=[ROBOT], has_renderer=False, has_offscreen_renderer=True,
        use_camera_obs=True, camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=CAM_SIZE, camera_widths=CAM_SIZE,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True,
        reward_shaping=False,
    )
    # 注意：suite.make 延迟到 reset() 才真正构造 model，patch 必须保持到 reset 之后。
    # 由调用方在 env.reset() 之后调用 restore_box()，或每个进程只跑一种形状。
    return env


def restore_box():
    lift_mod.BoxObject = _ORIG_BOX


if __name__ == "__main__":
    import argparse
    from common import set_seed, segment_cube
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", default="cylinder")
    ap.add_argument("--seed", type=int, default=9000)
    a = ap.parse_args()
    env = make_shape(a.shape)
    set_seed(env, a.seed)
    obs = env.reset()
    s = segment_cube(obs["agentview_image"])
    print("shape=%s keys_ok=%s cube_pos=%s det=%s" % (
        a.shape,
        all(k in obs for k in ("cube_pos", "gripper_to_cube_pos",
                               "agentview_image", "robot0_eye_in_hand_image")),
        np.round(np.asarray(obs["cube_pos"]), 4).tolist(),
        None if s is None else (round(s[0], 1), round(s[1], 1), s[2]),
    ))
    env.close()
