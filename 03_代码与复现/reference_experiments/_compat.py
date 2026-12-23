"""Compatibility bridge wiring legacy reference_experiments scripts to self-contained pj7 package."""
from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import numpy as np

if os.name != "nt":
    os.environ.setdefault("MUJOCO_GL", "egl")

REF_DIR = Path(__file__).resolve().parent
CODE_DIR = REF_DIR.parent
REPO_ROOT = CODE_DIR.parent
for _p in (str(REF_DIR), str(CODE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pj7 import config as _cfg  # noqa: E402
from pj7 import envs as _envs  # noqa: E402
from pj7 import eval_pusht as _ep  # noqa: E402
from pj7 import ext_envs as _ext  # noqa: E402
from pj7 import models as _models  # noqa: E402
from pj7 import vision as _vis  # noqa: E402


def register_legacy_modules() -> None:
    """Populate sys.modules aliases so archived E5-E8 scripts import cleanly with zero server paths."""
    if "act_model" not in sys.modules:
        m = types.ModuleType("act_model")
        m.ACT = _models.ACT
        sys.modules["act_model"] = m

    if "common" not in sys.modules:
        m = types.ModuleType("common")
        m.ACT_DIM = _cfg.ACT_DIM
        m.CAM_SIZE = _cfg.CAM_SIZE
        m.CHUNK_LEN = _cfg.CHUNK_LEN
        m.CONTROL_FREQ = _cfg.CONTROL_FREQ
        m.GRASP_DIST_MAX = _cfg.LIFT_GRASP_DIST_MAX
        m.HOLD_STEPS = _cfg.LIFT_HOLD_STEPS
        m.HORIZON = _cfg.HORIZON
        m.LIFT_MARGIN = _cfg.LIFT_MARGIN
        m.MAX_STEPS = _cfg.MAX_STEPS
        m.ROBOT = _cfg.ROBOT
        m.STATE_DIM = _cfg.STATE_DIM_PROPRIO
        m.A_EFF_CAL = _vis.A_EFF_CAL
        m.CAM_F = _vis.CAM_F
        m.CAM_POS = _vis.CAM_POS
        m.CAL_BIAS = _vis.CAL_BIAS
        m.camera_ray = _vis.camera_ray
        m.segment_cube = _vis.segment_cube
        m.set_seed = _envs.set_seed
        m.get_state = _envs.get_proprio_state
        m.get_image = lambda obs: np.asarray(obs[_cfg.CAMERA_MAIN + "_image"], dtype=np.uint8)
        m.cube_lift = lambda obs, cz0: float(np.asarray(obs["cube_pos"])[2] - cz0)

        def _grasp_dist(obs):
            if "gripper_to_cube_pos" in obs:
                return float(np.linalg.norm(np.asarray(obs["gripper_to_cube_pos"])))
            return float(np.linalg.norm(np.asarray(obs["robot0_eef_pos"]) - np.asarray(obs["cube_pos"])))

        def _is_success(obs, cz0, hold):
            ok, new_hold, _, _ = _envs.lift_metrics(obs, cz0, hold)
            return ok, new_hold

        m.grasp_dist = _grasp_dist
        m.is_success = _is_success
        sys.modules["common"] = m

    if "common_single" not in sys.modules:
        m = types.ModuleType("common_single")
        m.CONTROL_FREQ = _cfg.CONTROL_FREQ
        m.HORIZON = _cfg.HORIZON
        m.PUSHT_HOLD_STEPS = _cfg.PUSHT_HOLD_STEPS
        m.ROBOT = _cfg.ROBOT
        m.get_state = _envs.get_proprio_state
        m.set_seed = _envs.set_seed
        sys.modules["common_single"] = m

    if "pusht_single_env" not in sys.modules:
        m = types.ModuleType("pusht_single_env")
        m.PushTSingleEnv = _envs._build_pusht_class()
        sys.modules["pusht_single_env"] = m

    if "v450_cal2" not in sys.modules:
        m = types.ModuleType("v450_cal2")
        m._W = _vis._W
        m._feats = _vis._poly_feats
        m.raw_p0 = lambda u, v, a: (
            _vis.CAM_POS
            + float(_vis.CAM_F * np.sqrt(_vis.A_EFF_CAL / max(float(a), 1.0))) * _vis.camera_ray(u, v)
            + _vis.CAL_BIAS
        )
        m.corrected_p0 = _vis.corrected_p0
        _tracker_state = {"p0": None}

        def _reset_cal3():
            _tracker_state["p0"] = None

        def _cal3_state(obs):
            if _tracker_state["p0"] is None:
                p, _ = m.corrected_p0(np.asarray(obs[_cfg.CAMERA_MAIN + "_image"], dtype=np.uint8))
                if p is not None:
                    _tracker_state["p0"] = p
            p0 = _tracker_state["p0"] if _tracker_state["p0"] is not None else np.zeros(3, dtype=np.float64)
            feat = (p0 - np.asarray(obs["robot0_eef_pos"], dtype=np.float64)).astype(np.float32)
            return np.concatenate([_envs.get_proprio_state(obs), feat])

        m.reset_cal3 = _reset_cal3
        m.cal3_state = _cal3_state
        sys.modules["v450_cal2"] = m

    if "v449_eval_parallel" not in sys.modules:
        m = types.ModuleType("v449_eval_parallel")

        def _classify_fail(max_lift, max_hold, gwidth, gdist, success):
            if success:
                return "success"
            if gdist > 0.06:
                return "F1_reach_miss"
            if max_lift < 0.03:
                return "F2_grasp_slip"
            return "F3_lift_short"

        m.classify_fail = _classify_fail
        sys.modules["v449_eval_parallel"] = m

    if "ext_lift_shape_env" not in sys.modules:
        m = types.ModuleType("ext_lift_shape_env")
        m.make_shape = _ext.make_shape_lift_env
        sys.modules["ext_lift_shape_env"] = m

    if "ext_eval_lift_shape_locked" not in sys.modules:
        m = types.ModuleType("ext_eval_lift_shape_locked")

        def _locked_xy_yaw(seed):
            rng = np.random.default_rng(int(seed) + 991_000)
            return float(rng.uniform(-0.025, 0.025)), float(rng.uniform(-0.025, 0.025)), float(rng.uniform(-np.pi, np.pi))

        def _apply_lock(env, x, y, yaw):
            body = env.cube_body_id
            qadr = env.sim.model.jnt_qposadr[env.sim.model.body_jntadr[body]]
            z = float(env.sim.data.qpos[qadr + 2])
            env.sim.data.qpos[qadr : qadr + 7] = np.array(
                [x, y, z, np.cos(yaw / 2), 0.0, 0.0, np.sin(yaw / 2)], dtype=np.float64
            )
            env.sim.forward()
            return (round(x, 6), round(y, 6), round(z, 6), round(yaw, 6))

        class _ShapeStaticTrackerV3:
            def __init__(self, shape_scale=1.03):
                self.shape_scale = shape_scale
                self.p0 = None

            def reset(self):
                self.p0 = None

            def estimate(self, im, eef_pos):
                if self.p0 is None:
                    seg = _vis.segment_cube(im)
                    if seg is not None:
                        u, v, a = float(seg[0]), float(seg[1]), float(seg[2])
                        d0 = _vis.camera_ray(u, v)
                        t = float(_vis.CAM_F * np.sqrt((_vis.A_EFF_CAL * self.shape_scale) / max(a, 1.0)))
                        raw_p = _vis.CAM_POS + t * d0 + _vis.CAL_BIAS
                        self.p0 = raw_p + _vis._poly_feats(u, v, a) @ _vis._W
                p = self.p0 if self.p0 is not None else np.zeros(3, dtype=np.float64)
                return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32)

        m.locked_xy_yaw = _locked_xy_yaw
        m.apply_lock = _apply_lock
        m.ShapeStaticTrackerV3 = _ShapeStaticTrackerV3
        sys.modules["ext_eval_lift_shape_locked"] = m

    if "ext_lift_multi_env2" not in sys.modules:
        m = types.ModuleType("ext_lift_multi_env2")
        m.make_multi = _ext.make_clutter_lift_env
        sys.modules["ext_lift_multi_env2"] = m

    if "run_pusht_vis_recovery" not in sys.modules:
        m = types.ModuleType("run_pusht_vis_recovery")
        m.VisPushTNet = _models.VisPushTNet
        m.make_coord_8ch = _vis.dual_cam_coord_8ch
        sys.modules["run_pusht_vis_recovery"] = m

    if "eval_pusht_avtemp" not in sys.modules:
        m = types.ModuleType("eval_pusht_avtemp")
        m.load_model = _models.load_act_checkpoint
        m.make_env = lambda: _envs.make_pusht_env(dual_cam=True)
        m.av_chw = _ep._av_chw
        m.stack_av = lambda buf, h=2: _ep._stack_av(buf)
        sys.modules["eval_pusht_avtemp"] = m


register_legacy_modules()
