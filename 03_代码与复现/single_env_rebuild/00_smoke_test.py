#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单一环境重做的冒烟测试：实例化 PushTSingleEnv，确认相机观测形状、coverage 接口、reset 与连续 step 可用。

验证 Lift 与 PushT 共用同一 robosuite / MuJoCo 仿真栈；不采集示范、不训练、不评测成功率。
"""
import os, numpy as np
from pusht_single_env import PushTSingleEnv

env = PushTSingleEnv(
    robots="Panda", gripper_types="default", controller_configs=None,
    has_renderer=False, has_offscreen_renderer=True, use_camera_obs=True,
    use_object_obs=True, camera_names="agentview",
    camera_heights=84, camera_widths=84, control_freq=20, horizon=300,
)
obs = env.reset()
img = obs["agentview_image"]
print("SMOKE_OK", img.shape, sorted(obs.keys())[:12])
print("COVERAGE", env.coverage())
for _ in range(5):
    obs, r, done, info = env.step(np.zeros(7))
print("STEPS_OK", r, done)
env.close()
