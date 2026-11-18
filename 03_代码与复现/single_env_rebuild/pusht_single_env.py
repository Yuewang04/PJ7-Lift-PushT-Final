#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PushT task inside the SAME robosuite / MuJoCo environment as Lift."""
import os
import numpy as np
from robosuite.environments.manipulation.lift import Lift
from robosuite.models.arenas import TableArena
from robosuite.models.objects import MujocoXMLObject
from robosuite.models.tasks import ManipulationTask
from robosuite.utils.mjcf_utils import CustomMaterial
from robosuite.utils.placement_samplers import UniformRandomSampler
from robosuite.utils.transform_utils import convert_quat

HERE = os.path.dirname(os.path.abspath(__file__))
T_XML = os.path.join(HERE, "assets", "t_object.xml")
TARGET_XML = os.path.join(HERE, "assets", "target.xml")


class PushTSingleEnv(Lift):
    """Robosuite Lift-derived PushT task sharing the exact Lift simulator stack."""

    def _load_model(self):
        ManipulationEnv = super(Lift, self)
        ManipulationEnv._load_model()
        xpos = self.robots[0].robot_model.base_xpos_offset["table"](self.table_full_size[0])
        self.robots[0].robot_model.set_base_xpos(xpos)
        arena = TableArena(
            table_full_size=self.table_full_size,
            table_friction=self.table_friction,
            table_offset=self.table_offset,
        )
        arena.set_origin([0, 0, 0])
        mat = CustomMaterial(
            texture="WoodRed", tex_name="redwood", mat_name="redwood_mat",
            tex_attrib={"type": "cube"},
            mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"},
        )
        self.cube = MujocoXMLObject(
            fname=T_XML, name="cube", joints="default", obj_type="all",
            duplicate_collision_geoms=True,
        )
        self.target = MujocoXMLObject(
            fname=TARGET_XML, name="target", joints=None, obj_type="all",
            duplicate_collision_geoms=False,
        )
        if self.placement_initializer is not None:
            self.placement_initializer.reset()
            self.placement_initializer.add_objects(self.cube)
        else:
            self.placement_initializer = UniformRandomSampler(
                name="ObjectSampler", mujoco_objects=self.cube,
                x_range=[-0.03, 0.03], y_range=[-0.03, 0.03], rotation=np.array([0.0, 0.0, 0.0]),
                ensure_object_boundary_in_range=False, ensure_valid_placement=True,
                reference_pos=self.table_offset, z_offset=0.012, rng=self.rng,
            )
        self.model = ManipulationTask(
            mujoco_arena=arena,
            mujoco_robots=[robot.robot_model for robot in self.robots],
            mujoco_objects=[self.cube, self.target],
        )

    def _setup_references(self):
        super()._setup_references()
        self.target_body_id = self.sim.model.body_name2id("target_main")

    def coverage(self):
        p = self.sim.data.body_xpos[self.cube_body_id]
        t = np.array([0.12, 0.0, 0.81], dtype=np.float64)
        q = convert_quat(np.array(self.sim.data.body_xquat[self.cube_body_id]), to="xyzw")
        yaw = np.arctan2(2 * (q[3] * q[2] + q[0] * q[1]), 1 - 2 * (q[1] ** 2 + q[2] ** 2))
        dist = float(np.linalg.norm(p[:2] - t[:2]))
        ang = float(abs(np.arctan2(np.sin(yaw), np.cos(yaw))))
        return max(0.0, 1.0 - dist / 0.12) * max(0.0, 1.0 - ang / 1.57), dist, ang

    def _check_success(self):
        cov, dist, ang = self.coverage()
        return bool(cov >= 0.85 and dist <= 0.025 and ang <= 0.25)
