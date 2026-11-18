#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scripted privileged PushT policy: approach, descend, push, hold."""
import numpy as np
from common_single import ACT_DIM

GAIN = 2.0
APPROACH_BACK = 0.065
APPROACH_Z = 0.055
PUSH_Z = 0.004
PUSH_AHEAD = 0.120
TARGET = np.array([0.12, 0.0, 0.81])


class ScriptedPushT:
    def __init__(self, verbose=False):
        self.verbose = verbose
        self.reset()

    def reset(self):
        self.stage = 0
        self.stage_t = 0
        self.t = 0

    def _goto(self, obs, target):
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        a = np.zeros(ACT_DIM, dtype=np.float32)
        a[:3] = np.clip((target - eef) / 0.05 * GAIN, -1.0, 1.0)
        a[6] = -1.0
        return a, eef

    def act(self, obs, env=None):
        cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        d = TARGET[:2] - cube[:2]
        n = np.linalg.norm(d)
        d = d / n if n > 1e-6 else np.array([1.0, 0.0])
        if self.stage == 0:
            target = cube - np.array([d[0]*APPROACH_BACK, d[1]*APPROACH_BACK, -APPROACH_Z])
            a, eef = self._goto(obs, target)
            horiz = np.linalg.norm((target - eef)[:2])
            if (horiz < 0.014 and abs(target[2] - eef[2]) < 0.02) or self.stage_t >= 80:
                self._advance(1)
        elif self.stage == 1:
            target = cube - np.array([d[0]*0.035, d[1]*0.035, -PUSH_Z])
            a, eef = self._goto(obs, target)
            if abs(target[2] - eef[2]) < 0.012 or self.stage_t >= 60:
                self._advance(2)
        elif self.stage == 2:
            target = cube + np.array([d[0]*PUSH_AHEAD, d[1]*PUSH_AHEAD, -PUSH_Z])
            a, eef = self._goto(obs, target)
            if self.stage_t >= 150:
                self._advance(3)
        else:
            a = np.zeros(ACT_DIM, dtype=np.float32)
            a[6] = -1.0
        self.t += 1
        self.stage_t += 1
        if self.verbose and env is not None and self.t % 25 == 0:
            cov, dist, ang = env.coverage()
            print("t=%3d stage=%d eef=%s cube=%s cov=%.3f dist=%.3f ang=%.3f" % (
                self.t, self.stage, np.round(obs["robot0_eef_pos"], 3),
                np.round(cube, 3), cov, dist, ang), flush=True)
        return a

    def _advance(self, s):
        self.stage = s
        self.stage_t = 0
