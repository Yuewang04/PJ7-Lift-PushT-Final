"""Scripted oracle teachers used ONLY for offline demonstration collection."""
from __future__ import annotations

import numpy as np
from .config import ACT_DIM


class ScriptedLift:
    """4-stage scripted Panda teacher for Lift demonstration collection."""

    ABOVE_Z = 0.10
    GRASP_Z = 0.015
    LIFT_TARGET_Z = 0.22
    GAIN = 2.0
    STAGE_TIMEOUT = (90, 90, 20, 110)

    def __init__(self):
        self.reset(np.zeros(3))

    def reset(self, cube0: np.ndarray):
        self.cube0 = np.asarray(cube0, dtype=np.float64).copy()
        self.stage = 0
        self.stage_t = 0

    def _goto(self, obs: dict, target: np.ndarray):
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        a = np.zeros(ACT_DIM, dtype=np.float32)
        a[:3] = np.clip((target - eef) / 0.05 * self.GAIN, -1.0, 1.0)
        return a, eef

    def act(self, obs: dict) -> np.ndarray:
        cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        grip = -1.0
        if self.stage == 0:
            target = cube + np.array([0.0, 0.0, self.ABOVE_Z])
            a, eef = self._goto(obs, target)
            if (np.linalg.norm((target - eef)[:2]) < 0.012 and abs(target[2] - eef[2]) < 0.018) or self.stage_t >= self.STAGE_TIMEOUT[0]:
                self.stage, self.stage_t = 1, 0
        elif self.stage == 1:
            target = cube + np.array([0.0, 0.0, self.GRASP_Z])
            a, eef = self._goto(obs, target)
            if abs(target[2] - eef[2]) < 0.012 or self.stage_t >= self.STAGE_TIMEOUT[1]:
                self.stage, self.stage_t = 2, 0
        elif self.stage == 2:
            a, _ = self._goto(obs, np.asarray(obs["robot0_eef_pos"]))
            grip = 1.0
            if self.stage_t >= self.STAGE_TIMEOUT[2]:
                self.stage, self.stage_t = 3, 0
        else:
            target = self.cube0 + np.array([0.0, 0.0, self.LIFT_TARGET_Z])
            a, _ = self._goto(obs, target)
            grip = 1.0
        a[6] = grip
        self.stage_t += 1
        return a


class ScriptedPushT:
    """4-stage scripted Panda teacher for single-environment PushT demonstration collection."""

    GAIN = 2.0
    APPROACH_BACK = 0.065
    APPROACH_Z = 0.055
    PUSH_Z = 0.004
    PUSH_AHEAD = 0.120
    TARGET = np.array([0.12, 0.0, 0.81])

    def __init__(self):
        self.reset()

    def reset(self):
        self.stage = 0
        self.stage_t = 0

    def _goto(self, obs: dict, target: np.ndarray):
        eef = np.asarray(obs["robot0_eef_pos"], dtype=np.float64)
        a = np.zeros(ACT_DIM, dtype=np.float32)
        a[:3] = np.clip((target - eef) / 0.05 * self.GAIN, -1.0, 1.0)
        a[6] = -1.0
        return a, eef

    def act(self, obs: dict) -> np.ndarray:
        cube = np.asarray(obs["cube_pos"], dtype=np.float64)
        d = self.TARGET[:2] - cube[:2]
        n = float(np.linalg.norm(d))
        d = d / n if n > 1e-6 else np.array([1.0, 0.0])
        if self.stage == 0:
            target = cube - np.array([d[0] * self.APPROACH_BACK, d[1] * self.APPROACH_BACK, -self.APPROACH_Z])
            a, eef = self._goto(obs, target)
            if (np.linalg.norm((target - eef)[:2]) < 0.014 and abs(target[2] - eef[2]) < 0.02) or self.stage_t >= 80:
                self.stage, self.stage_t = 1, 0
        elif self.stage == 1:
            target = cube - np.array([d[0] * 0.035, d[1] * 0.035, -self.PUSH_Z])
            a, eef = self._goto(obs, target)
            if abs(target[2] - eef[2]) < 0.012 or self.stage_t >= 60:
                self.stage, self.stage_t = 2, 0
        elif self.stage == 2:
            target = cube + np.array([d[0] * self.PUSH_AHEAD, d[1] * self.PUSH_AHEAD, -self.PUSH_Z])
            a, _ = self._goto(obs, target)
            if self.stage_t >= 150:
                self.stage, self.stage_t = 3, 0
        else:
            a = np.zeros(ACT_DIM, dtype=np.float32)
            a[6] = -1.0
        self.stage_t += 1
        return a
