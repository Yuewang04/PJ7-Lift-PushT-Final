"""Unified robosuite + MuJoCo environments for Lift, PushT, and Zero-Oracle isolation."""
from __future__ import annotations

import os
from typing import Iterable, Tuple

import numpy as np

from .config import (
    ASSETS_DIR,
    CAM_SIZE,
    CAMERA_MAIN,
    CAMERA_WRIST,
    CONTROL_FREQ,
    HORIZON,
    LIFT_GRASP_DIST_MAX,
    LIFT_HOLD_STEPS,
    LIFT_MARGIN,
    PUSHT_HOLD_STEPS,
    PUSHT_SUCCESS_ANG,
    PUSHT_SUCCESS_COV,
    PUSHT_SUCCESS_DIST,
    ROBOT,
)

# Allow overriding headless backend via MUJOCO_GL (default: egl on Linux GPU, osmesa on CPU)
if "MUJOCO_GL" not in os.environ and os.name != "nt":
    os.environ["MUJOCO_GL"] = "egl"


def set_seed(env, seed: int):
    """Synchronize robosuite 1.5 Generator, placement samplers, and numpy RNG."""
    env.rng = np.random.default_rng(int(seed))
    pi = getattr(env, "placement_initializer", None)
    if pi is not None:
        pi.rng = env.rng
        for sampler in getattr(pi, "samplers", {}).values():
            sampler.rng = env.rng
    np.random.seed(int(seed))
    return env


def get_proprio_state(obs: dict) -> np.ndarray:
    """16-D pure proprioception: joint_pos(7) + eef_pos(3) + eef_quat(4) + gripper_qpos(2)."""
    return np.concatenate([
        np.asarray(obs["robot0_joint_pos"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_eef_pos"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_eef_quat"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_gripper_qpos"], dtype=np.float32).ravel(),
    ])


def set_cube_color(env, rgba) -> None:
    """Recolor Lift cube geoms in MuJoCo for unseen OOD color evaluation."""
    if rgba is None:
        return
    for name in ("cube_g0", "cube_g0_vis"):
        gid = env.sim.model.geom_name2id(name)
        env.sim.model.geom_matid[gid] = -1
        env.sim.model.geom_rgba[gid] = rgba
    env.sim.forward()


def lift_metrics(obs: dict, cube0_z: float, hold: int) -> Tuple[bool, int, float, float]:
    """Evaluate frozen Lift criterion: lift >= 0.10m & grasp_dist <= 0.10m for 10 consecutive steps."""
    lift = float(np.asarray(obs["cube_pos"])[2] - cube0_z)
    if "gripper_to_cube_pos" in obs:
        gdist = float(np.linalg.norm(np.asarray(obs["gripper_to_cube_pos"])))
    else:
        gdist = float(np.linalg.norm(np.asarray(obs["robot0_eef_pos"]) - np.asarray(obs["cube_pos"])))
    ok = (lift >= LIFT_MARGIN) and (gdist <= LIFT_GRASP_DIST_MAX)
    hold = hold + 1 if ok else 0
    return hold >= LIFT_HOLD_STEPS, hold, lift, gdist


def make_lift_env(dual_cam: bool = True, cam_size: int = CAM_SIZE):
    """Instantiate official robosuite Lift environment."""
    import robosuite as suite

    cams = [CAMERA_MAIN, CAMERA_WRIST] if dual_cam else [CAMERA_MAIN]
    kwargs = dict(
        env_name="Lift",
        robots=[ROBOT],
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        camera_names=cams,
        camera_heights=cam_size,
        camera_widths=cam_size,
        control_freq=CONTROL_FREQ,
        horizon=HORIZON,
        ignore_done=True,
        reward_shaping=False,
    )
    if "MUJOCO_EGL_DEVICE_ID" in os.environ:
        kwargs["render_gpu_device_id"] = int(os.environ["MUJOCO_EGL_DEVICE_ID"])
    return suite.make(**kwargs)


def _build_pusht_class():
    from robosuite.environments.manipulation.lift import Lift
    from robosuite.models.arenas import TableArena
    from robosuite.models.objects import MujocoXMLObject
    from robosuite.models.tasks import ManipulationTask
    from robosuite.utils.placement_samplers import UniformRandomSampler
    from robosuite.utils.transform_utils import convert_quat

    t_xml = str(ASSETS_DIR / "t_object.xml")
    target_xml = str(ASSETS_DIR / "target.xml")

    class PushTSingleEnv(Lift):
        """PushT task inside the exact same robosuite/MuJoCo stack as Lift."""

        def _load_model(self):
            super(Lift, self)._load_model()
            xpos = self.robots[0].robot_model.base_xpos_offset["table"](self.table_full_size[0])
            self.robots[0].robot_model.set_base_xpos(xpos)
            arena = TableArena(
                table_full_size=self.table_full_size,
                table_friction=self.table_friction,
                table_offset=self.table_offset,
            )
            arena.set_origin([0, 0, 0])
            self.cube = MujocoXMLObject(
                fname=t_xml, name="cube", joints="default", obj_type="all",
                duplicate_collision_geoms=True,
            )
            self.target = MujocoXMLObject(
                fname=target_xml, name="target", joints=None, obj_type="all",
                duplicate_collision_geoms=False,
            )
            if self.placement_initializer is not None:
                self.placement_initializer.reset()
                self.placement_initializer.add_objects(self.cube)
            else:
                self.placement_initializer = UniformRandomSampler(
                    name="ObjectSampler", mujoco_objects=self.cube,
                    x_range=[-0.03, 0.03], y_range=[-0.03, 0.03],
                    rotation=np.array([0.0, 0.0, 0.0]),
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
            cov = max(0.0, 1.0 - dist / 0.12) * max(0.0, 1.0 - ang / 1.57)
            return float(cov), dist, ang

        def _check_success(self):
            cov, dist, ang = self.coverage()
            return bool(
                cov >= PUSHT_SUCCESS_COV
                and dist <= PUSHT_SUCCESS_DIST
                and ang <= PUSHT_SUCCESS_ANG
            )

    return PushTSingleEnv


def make_pusht_env(dual_cam: bool = True, cam_size: int = CAM_SIZE):
    """Instantiate PushTSingleEnv sharing the exact Panda + OSC_POSE + agentview stack."""
    PushTSingleEnv = _build_pusht_class()
    cams = [CAMERA_MAIN, CAMERA_WRIST] if dual_cam else [CAMERA_MAIN]
    kwargs = dict(
        robots=[ROBOT],
        gripper_types="default",
        controller_configs=None,
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        use_object_obs=True,
        camera_names=cams,
        camera_heights=cam_size,
        camera_widths=cam_size,
        control_freq=CONTROL_FREQ,
        horizon=HORIZON,
        ignore_done=True,
        reward_shaping=False,
    )
    if "MUJOCO_EGL_DEVICE_ID" in os.environ:
        kwargs["render_gpu_device_id"] = int(os.environ["MUJOCO_EGL_DEVICE_ID"])
    return PushTSingleEnv(**kwargs)


def pusht_metrics(env, hold: int) -> Tuple[bool, int, float, float, float]:
    """Evaluate frozen PushT criterion: cov>=0.85, dist<=0.025, ang<=0.25 for 10 steps."""
    cov, dist, ang = env.coverage()
    ok = (cov >= PUSHT_SUCCESS_COV) and (dist <= PUSHT_SUCCESS_DIST) and (ang <= PUSHT_SUCCESS_ANG)
    hold = hold + 1 if ok else 0
    return hold >= PUSHT_HOLD_STEPS, hold, cov, dist, ang


class ZeroOracleEnvProxy:
    """Hard __slots__ observation firewall that blocks .sim / object-pose privilege leaks.

    Only exposes whitelisted camera images and robot proprioception keys to the policy.
    """

    __slots__ = ("_env", "_allowed_prefixes")

    def __init__(self, env, allowed_prefixes: Iterable[str] = ("robot0_", "robot1_", "agentview_image", "frontview_image")):
        self._env = env
        self._allowed_prefixes = tuple(allowed_prefixes)

    def _filter(self, obs: dict) -> dict:
        return {
            k: v for k, v in obs.items()
            if k.startswith(self._allowed_prefixes) and ("cube" not in k) and ("hammer" not in k)
        }

    def reset(self) -> dict:
        return self._filter(self._env.reset())

    def step(self, action):
        obs, _, done, _ = self._env.step(action)
        return self._filter(obs), 0.0, bool(done), {}

    def __getattr__(self, name: str):
        raise PermissionError(f"ZeroOracleEnvProxy blocked privileged attribute access: '{name}'")
