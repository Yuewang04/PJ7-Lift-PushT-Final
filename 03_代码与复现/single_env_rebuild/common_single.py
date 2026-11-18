#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Single-environment common config: both Lift and PushT live in robosuite/MuJoCo."""
import os, sys
sys.path.insert(0, "/personal/wy/13_PJ7_Lift_ACT/scripts")
from common import (DEMO_DIR, ACT_DIR, EVAL_DIR, REPORT_DIR, TEST_SEEDS,
                    DEMO_SEED0, MAX_STEPS, ACT_DIM, CHUNK_LEN, CAM_SIZE,
                    CONTROL_FREQ, HORIZON, ROBOT, CAMERA_NAME,
                    STATE_DIM, STATE_DIM_AUG, get_state, get_state_aug,
                    get_state_by_dim, set_seed)
from pusht_single_env import PushTSingleEnv

PUSHT_SUCCESS_COV = 0.85
PUSHT_SUCCESS_DIST = 0.025
PUSHT_SUCCESS_ANG = 0.25
PUSHT_HOLD_STEPS = 10
PUSHT_TEST_SEEDS = list(range(10000, 10020))


def make_pusht_env(cam_size=CAM_SIZE):
    return PushTSingleEnv(
        robots=[ROBOT], gripper_types="default", controller_configs=None,
        has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
        use_object_obs=True, camera_names=[CAMERA_NAME],
        camera_heights=cam_size, camera_widths=cam_size,
        control_freq=CONTROL_FREQ, horizon=HORIZON, ignore_done=True,
        reward_shaping=False,
    )
