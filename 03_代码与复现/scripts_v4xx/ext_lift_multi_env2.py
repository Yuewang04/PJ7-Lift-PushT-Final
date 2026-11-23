"""拓展轴强化版：Lift 多物体（按颜色选目标）—— 可配置布局 / 可加同色干扰。

与 ext_lift_multi_env.py 的差别只有"干扰物放哪儿、放什么颜色"，判据、目标 cube、
视觉分割、权重全部不动：
  layout="row"   历史口径：y=+0.10，x=-0.05+0.10*i（复现旧结果用）
  layout="near"  贴近目标：y=+0.08 一排 3 个（x=-0.07/0/+0.07），超过 3 个再起 y=+0.14 一排
  n_red>0        额外放 n_red 个"同色红块"（WoodRed），用来测颜色不再可分辨时是否抓错

目标 cube 仍用官方 ±0.03 sampler；干扰物在 reset 时用 qpos 直接摆到目标区外，
不参与 sampler，因此不改变目标的初始分布。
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
_PATCH = {"n_distract": 1, "layout": "row", "n_red": 0}


def _mat(texture, name):
    return CustomMaterial(
        texture=texture, tex_name=name + "wood", mat_name=name + "wood_mat",
        tex_attrib={"type": "cube"},
        mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"},
    )


def _load_model(self):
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
    n_green = _PATCH["n_distract"]
    n_red = _PATCH["n_red"]
    distractors = []
    for i in range(n_green):
        distractors.append(BoxObject(
            name="distractor%d" % i, size_min=[0.020, 0.020, 0.020],
            size_max=[0.022, 0.022, 0.022], rgba=[0, 1, 0, 1],
            material=_mat("WoodGreen", "green"), rng=self.rng,
        ))
    for i in range(n_red):
        distractors.append(BoxObject(
            name="redherring%d" % i, size_min=[0.020, 0.020, 0.020],
            size_max=[0.022, 0.022, 0.022], rgba=[1, 0, 0, 1],
            material=_mat("WoodRed", "red2"), rng=self.rng,
        ))
    self.distractors = distractors
    objects = [self.cube] + distractors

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


def _slots(n, layout):
    """返回 n 个干扰物的 (x, y) 世界坐标。"""
    if layout == "row":
        # 历史口径：y=+0.10，x 每隔 0.10 一个
        return [(-0.05 + 0.10 * i, 0.10) for i in range(n)]
    if layout == "near":
        # 贴近目标：第一排 y=+0.08 放 3 个，第二排 y=+0.14，再往上加排
        out = []
        per_row = 3
        xs = [-0.07, 0.0, 0.07]
        for i in range(n):
            r, c = divmod(i, per_row)
            out.append((xs[c], 0.08 + 0.06 * r))
        return out
    raise ValueError("unknown layout: %s" % layout)


def _reset(self):
    obs = _ORIG_RESET(self)
    ds = getattr(self, "distractors", [])
    if ds:
        coords = _slots(len(ds), _PATCH["layout"])
        for (x, y), d in zip(coords, ds):
            qpos_adr = self.sim.model.get_joint_qpos_addr(d.name + "_joint0")
            if isinstance(qpos_adr, (tuple, list)):
                qpos_adr = qpos_adr[0]
            self.sim.data.qpos[qpos_adr:qpos_adr + 3] = [
                float(x), float(y), float(self.table_offset[2]) + 0.021]
            self.sim.data.qpos[qpos_adr + 3:qpos_adr + 7] = [1, 0, 0, 0]
        self.sim.forward()
        obs = self._get_observations(force_update=True)
    return obs


def make_multi(n_distract=1, layout="row", n_red=0):
    _PATCH["n_distract"] = n_distract
    _PATCH["layout"] = layout
    _PATCH["n_red"] = n_red
    lift_mod.Lift._load_model = _load_model
    lift_mod.Lift.reset = _reset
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
    ap.add_argument("--layout", default="row")
    ap.add_argument("--n-red", type=int, default=0)
    ap.add_argument("--seed", type=int, default=9000)
    a = ap.parse_args()
    env = make_multi(a.n, a.layout, a.n_red)
    set_seed(env, a.seed)
    obs = env.reset()
    s = segment_cube(obs["agentview_image"])
    print("multi n=%d layout=%s n_red=%d cube_pos=%s det=%s" % (
        a.n, a.layout, a.n_red,
        np.round(np.asarray(obs["cube_pos"]), 4).tolist(),
        None if s is None else (round(float(s[0]), 1), round(float(s[1]), 1), s[2])))
    import imageio.v2 as imageio
    imageio.imwrite("/tmp/multi_%s_%d_%d.png" % (a.layout, a.n, a.n_red),
                    np.asarray(obs["agentview_image"]))
    env.close()
