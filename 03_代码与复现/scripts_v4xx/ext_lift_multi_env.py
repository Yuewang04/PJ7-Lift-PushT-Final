"""拓展轴：Lift 多物体（按颜色选目标）。

官方 Lift._load_model 的完整复制，只改两处：
  1) 追加 n 个绿色干扰方块（name='distractor0'..）到 task model；
  2) 目标 cube 用官方 ±0.03 sampler（保持训练分布）；干扰物通过 override reset
     用独立 sampler 放到目标区外的固定带（y≈+0.10），不挤占目标采样。

目标红色 cube 的 name / 判据 cube_pos / gripper_to_cube_pos / cal3 红色视觉分割 /
权重全部不变。测"多物体场景中能否按颜色选中目标并抬起"。
每个进程只建一种配置（patch 延迟到 reset 才生效）。
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")

import numpy as np
import robosuite as suite
import robosuite.environments.manipulation.lift as lift_mod
from robosuite.models.arenas import TableArena
from robosuite.models.objects import BoxObject
from robosuite.models.tasks import ManipulationTask
from robosuite.utils.placement_samplers import UniformRandomSampler
from robosuite.utils.mjcf_utils import CustomMaterial

from common import CAM_SIZE, ROBOT, CONTROL_FREQ, HORIZON

_ORIG_LOAD = lift_mod.Lift._load_model
_ORIG_RESET = lift_mod.Lift.reset
_PATCH = {"n_distract": 1}


def _mat(texture, name):
    return CustomMaterial(
        texture=texture, tex_name=name + "wood", mat_name=name + "wood_mat",
        tex_attrib={"type": "cube"},
        mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"},
    )


def _multi_load_model(self):
    super(lift_mod.Lift, self)._load_model()
    xpos = self.robots[0].robot_model.base_xpos_offset["table"](self.table_full_size[0])
    self.robots[0].robot_model.set_base_xpos(xpos)
    arena = TableArena(table_full_size=self.table_full_size,
                       table_friction=self.table_friction, table_offset=self.table_offset)
    arena.set_origin([0, 0, 0])

    self.cube = BoxObject(
        name="cube", size_min=[0.020, 0.020, 0.020], size_max=[0.022, 0.022, 0.022],
        rgba=[1, 0, 0, 1], material=_mat("WoodRed", "red"), rng=self.rng,
    )
    n = _PATCH["n_distract"]
    distractors = []
    for i in range(n):
        distractors.append(BoxObject(
            name="distractor%d" % i, size_min=[0.020, 0.020, 0.020],
            size_max=[0.022, 0.022, 0.022], rgba=[0, 1, 0, 1],
            material=_mat("WoodGreen", "green"), rng=self.rng,
        ))
    self.distractors = distractors
    objects = [self.cube] + distractors

    # 目标用官方 ±0.03 sampler（与训练分布一致），干扰物不进入它（避免位置冲突）
    if self.placement_initializer is not None:
        self.placement_initializer.reset()
        self.placement_initializer.add_objects([self.cube])
    else:
        self.placement_initializer = UniformRandomSampler(
            name="ObjectSampler", mujoco_objects=[self.cube],
            x_range=[-0.03, 0.03], y_range=[-0.03, 0.03], rotation=None,
            ensure_object_boundary_in_range=False, ensure_valid_placement=True,
            reference_pos=self.table_offset, z_offset=0.01, rng=self.rng,
        )
    self.model = ManipulationTask(
        mujoco_arena=arena,
        mujoco_robots=[robot.robot_model for robot in self.robots],
        mujoco_objects=objects,
    )


def _multi_reset(self):
    obs = _ORIG_RESET(self)
    ds = getattr(self, "distractors", [])
    if ds:
        # 把干扰物放到目标区外的固定带 y≈+0.10, x 分散, 互不重叠
        for i, d in enumerate(ds):
            x = -0.05 + 0.10 * i
            y = 0.10
            qpos_adr = self.sim.model.get_joint_qpos_addr(d.name + "_joint0")
            if isinstance(qpos_adr, (tuple, list)):
                qpos_adr = qpos_adr[0]
            # 关节是 free: [x,y,z,qw,qx,qy,qz]
            self.sim.data.qpos[qpos_adr:qpos_adr + 3] = [x, y, float(self.table_offset[2]) + 0.021]
            self.sim.data.qpos[qpos_adr + 3:qpos_adr + 7] = [1, 0, 0, 0]
        self.sim.forward()
        obs = self._get_observations(force_update=True)
    return obs


def make_multi(n_distract=1):
    _PATCH["n_distract"] = n_distract
    lift_mod.Lift._load_model = _multi_load_model
    lift_mod.Lift.reset = _multi_reset
    return suite.make(
        env_name="Lift", robots=[ROBOT], has_renderer=False, has_offscreen_renderer=True,
        use_camera_obs=True, camera_names=["agentview", "robot0_eye_in_hand"],
        camera_heights=CAM_SIZE, camera_widths=CAM_SIZE,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True,
        reward_shaping=False,
    )


def restore():
    lift_mod.Lift._load_model = _ORIG_LOAD
    lift_mod.Lift.reset = _ORIG_RESET


if __name__ == "__main__":
    import argparse
    from common import set_seed, segment_cube
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--seed", type=int, default=9000)
    a = ap.parse_args()
    env = make_multi(a.n)
    set_seed(env, a.seed)
    obs = env.reset()
    s = segment_cube(obs["agentview_image"])
    print("multi n=%d keys=%s cube_pos=%s det=%s" % (
        a.n,
        all(k in obs for k in ("cube_pos", "gripper_to_cube_pos",
                               "agentview_image", "robot0_eye_in_hand_image")),
        np.round(np.asarray(obs["cube_pos"]), 4).tolist(),
        None if s is None else (round(s[0], 1), round(s[1], 1), s[2]),
    ))
    env.close()
