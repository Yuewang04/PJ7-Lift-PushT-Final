"""Unified extension environments for E6 (shapes), E7 (multi-object clutter), and E8 (two-arm handover)."""
from __future__ import annotations

import os
from typing import Tuple

import numpy as np

from .config import CAM_SIZE, CAMERA_MAIN, CAMERA_WRIST, CONTROL_FREQ, HORIZON, ROBOT
from .envs import set_seed
from .vision import _W, _poly_feats, camera_ray, CAM_F, CAM_POS, A_EFF_CAL, CAL_BIAS


def make_shape_lift_env(shape: str = "cube", dual_cam: bool = True, cam_size: int = CAM_SIZE):
    """Instantiate Lift with cube / cylinder / rect target geometry persistent across any reset() calls."""
    from robosuite.environments.manipulation.lift import Lift
    from robosuite.models.arenas import TableArena
    from robosuite.models.objects import BoxObject, CylinderObject
    from robosuite.models.tasks import ManipulationTask
    from robosuite.utils.mjcf_utils import CustomMaterial
    from robosuite.utils.placement_samplers import UniformRandomSampler

    if shape not in ("cube", "cylinder", "rect"):
        raise ValueError(f"Unsupported shape: {shape}")

    class ShapeLiftEnv(Lift):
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
            mat = CustomMaterial(
                texture="WoodRed",
                tex_name="red_shape_wood",
                mat_name="red_shape_wood_mat",
                tex_attrib={"type": "cube"},
                mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"},
            )
            if shape == "cube":
                self.cube = BoxObject(
                    name="cube", size_min=[0.020, 0.020, 0.020], size_max=[0.022, 0.022, 0.022],
                    rgba=[1, 0, 0, 1], material=mat, rng=self.rng,
                )
            elif shape == "cylinder":
                self.cube = CylinderObject(
                    name="cube", size=[0.021, 0.021], rgba=[1, 0, 0, 1], material=mat, rng=self.rng,
                )
            else:
                self.cube = BoxObject(
                    name="cube", size_min=[0.015, 0.030, 0.020], size_max=[0.015, 0.030, 0.020],
                    rgba=[1, 0, 0, 1], material=mat, rng=self.rng,
                )
            if self.placement_initializer is not None:
                self.placement_initializer.reset()
                self.placement_initializer.add_objects(self.cube)
            else:
                self.placement_initializer = UniformRandomSampler(
                    name="ObjectSampler", mujoco_objects=self.cube,
                    x_range=[-0.03, 0.03], y_range=[-0.03, 0.03], rotation=None,
                    ensure_object_boundary_in_range=False, ensure_valid_placement=True,
                    reference_pos=self.table_offset, z_offset=0.01, rng=self.rng,
                )
            self.model = ManipulationTask(
                mujoco_arena=arena,
                mujoco_robots=[robot.robot_model for robot in self.robots],
                mujoco_objects=self.cube,
            )

    cams = [CAMERA_MAIN, CAMERA_WRIST] if dual_cam else [CAMERA_MAIN]
    kwargs = dict(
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
    return ShapeLiftEnv(**kwargs)


def make_clutter_lift_env(
    n_distract: int = 2,
    layout: str = "row",
    n_red_decoys: int = 0,
    dual_cam: bool = True,
    cam_size: int = CAM_SIZE,
):
    """Instantiate Lift with controllable green/red distractor blocks (far row vs 5 cm near ring)."""
    from robosuite.environments.manipulation.lift import Lift
    from robosuite.models.arenas import TableArena
    from robosuite.models.objects import BoxObject
    from robosuite.models.tasks import ManipulationTask
    from robosuite.utils.mjcf_utils import CustomMaterial
    from robosuite.utils.placement_samplers import UniformRandomSampler

    def _mat(texture: str, tag: str):
        return CustomMaterial(
            texture=texture,
            tex_name=f"{tag}wood",
            mat_name=f"{tag}wood_mat",
            tex_attrib={"type": "cube"},
            mat_attrib={"texrepeat": "1 1", "specular": "0.4", "shininess": "0.1"},
        )

    class ClutterLiftEnv(Lift):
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

            self.cube = BoxObject(
                name="cube",
                size_min=[0.020, 0.020, 0.020],
                size_max=[0.022, 0.022, 0.022],
                rgba=[1, 0, 0, 1],
                material=_mat("WoodRed", "red_target"),
                rng=self.rng,
            )
            distractors = []
            for i in range(n_distract):
                is_red = i < n_red_decoys
                distractors.append(
                    BoxObject(
                        name=f"distractor{i}",
                        size_min=[0.020, 0.020, 0.020],
                        size_max=[0.022, 0.022, 0.022],
                        rgba=[1, 0, 0, 1] if is_red else [0, 1, 0, 1],
                        material=_mat("WoodRed" if is_red else "WoodGreen", f"dist{i}"),
                        rng=self.rng,
                    )
                )
            self.distractors = distractors
            if self.placement_initializer is not None:
                self.placement_initializer.reset()
                self.placement_initializer.add_objects([self.cube])
            else:
                self.placement_initializer = UniformRandomSampler(
                    name="ObjectSampler",
                    mujoco_objects=[self.cube],
                    x_range=[-0.03, 0.03],
                    y_range=[-0.03, 0.03],
                    rotation=None,
                    ensure_object_boundary_in_range=False,
                    ensure_valid_placement=True,
                    reference_pos=self.table_offset,
                    z_offset=0.01,
                    rng=self.rng,
                )
            self.model = ManipulationTask(
                mujoco_arena=arena,
                mujoco_robots=[robot.robot_model for robot in self.robots],
                mujoco_objects=[self.cube] + distractors,
            )

        def reset(self):
            obs = super().reset()
            ds = getattr(self, "distractors", [])
            if ds:
                target_xy = np.asarray(obs["cube_pos"], dtype=np.float64)[:2]
                z_base = float(self.table_offset[2]) + 0.021
                for i, d in enumerate(ds):
                    if layout == "near":
                        ang = 2.0 * np.pi * i / max(len(ds), 1)
                        x = float(target_xy[0] + 0.055 * np.cos(ang))
                        y = float(target_xy[1] + 0.055 * np.sin(ang))
                    else:
                        x = -0.05 + 0.10 * i
                        y = 0.10
                    qadr = self.sim.model.get_joint_qpos_addr(d.name + "_joint0")
                    if isinstance(qadr, (tuple, list)):
                        qadr = qadr[0]
                    self.sim.data.qpos[qadr : qadr + 3] = [x, y, z_base]
                    self.sim.data.qpos[qadr + 3 : qadr + 7] = [1, 0, 0, 0]
                self.sim.forward()
                obs = self._get_observations(force_update=True)
            return obs

    cams = [CAMERA_MAIN, CAMERA_WRIST] if dual_cam else [CAMERA_MAIN]
    kwargs = dict(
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
    return ClutterLiftEnv(**kwargs)


def red_connected_components(img: np.ndarray):
    """Return list of (cx, cy, area) for red connected components in an RGB image."""
    from scipy import ndimage

    a = np.asarray(img, dtype=np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r > 55) & (r > g + 25) & (r > b + 15) & (g < 170)
    lab, n = ndimage.label(mask)
    blobs = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) >= 3:
            blobs.append((float(xs.mean()), float(ys.mean()), int(len(xs))))
    return blobs


def corrected_p0_disambig(img: np.ndarray) -> Tuple[np.ndarray | None, Tuple[float, float, int] | None]:
    """Select the red connected component closest to image center (42, 42) without oracle pose."""
    blobs = red_connected_components(img)
    if not blobs:
        return None, None
    center = CAM_SIZE / 2.0
    u, v, a = blobs[0] if len(blobs) == 1 else min(blobs, key=lambda t: (t[0] - center) ** 2 + (t[1] - center) ** 2)
    d0 = camera_ray(u, v)
    t_abs = float(CAM_F * np.sqrt(A_EFF_CAL / max(float(a), 1.0)))
    raw = CAM_POS + t_abs * d0 + CAL_BIAS
    return raw + _poly_feats(u, v, float(a)) @ _W, (u, v, a)


def make_twoarm_handover_env(seed: int = 60000, use_camera: bool = True, cam_size: int = CAM_SIZE, horizon: int = 4000):
    """Instantiate official robosuite 14-DoF TwoArmHandover environment with deterministic seed sync."""
    import robosuite as suite

    cams = ["agentview", "robot0_eye_in_hand", "robot1_eye_in_hand"] if use_camera else None
    kwargs = dict(
        env_name="TwoArmHandover",
        robots=["Panda", "Panda"],
        has_renderer=False,
        has_offscreen_renderer=bool(use_camera),
        use_camera_obs=bool(use_camera),
        control_freq=CONTROL_FREQ,
        horizon=horizon,
    )
    if use_camera:
        kwargs["camera_names"] = cams
        kwargs["camera_heights"] = cam_size
        kwargs["camera_widths"] = cam_size
    if "MUJOCO_EGL_DEVICE_ID" in os.environ:
        kwargs["render_gpu_device_id"] = int(os.environ["MUJOCO_EGL_DEVICE_ID"])
    env = suite.make(**kwargs)
    return set_seed(env, seed)
