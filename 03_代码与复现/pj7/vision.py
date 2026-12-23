"""Visual estimators (VGE-Cal3), CoordConv grid, and Lambertian color augmentation."""
from __future__ import annotations

import colorsys
import json
import numpy as np

from .config import ASSETS_DIR, CAM_SIZE, CAMERA_MAIN
from .envs import get_proprio_state

# Static pinhole calibration constants (from robosuite agentview camera + training seeds 5000..5199)
CAM_FOVY = 45.0
CAM_POS = np.array([0.5, 0.0, 1.35], dtype=np.float64)
CAM_R = np.array([
    [0.0, -0.706147844353306, 0.7080644193257978],
    [1.0, 0.0, 0.0],
    [0.0, 0.7080644193257978, 0.7061478443533059],
], dtype=np.float64)
CAM_F = CAM_SIZE / (2.0 * np.tan(np.deg2rad(CAM_FOVY) / 2.0))
A_EFF_CAL = 0.00305
CAL_BIAS = np.array([0.040609, 0.001977, 0.000557], dtype=np.float64)

_FIT = json.loads((ASSETS_DIR / "v449_cal_fit.json").read_text(encoding="utf-8"))
_W = np.asarray(_FIT["W"], dtype=np.float64)
_U0 = float(_FIT["u_mean"])
_V0 = float(_FIT["v_mean"])
_A0 = float(_FIT["a_mean"])

# Normalized 84x84 CoordConv coordinate channels (2, 84, 84)
_LIN = np.linspace(-1.0, 1.0, CAM_SIZE, dtype=np.float32)
_YY, _XX = np.meshgrid(_LIN, _LIN, indexing="ij")
COORD2_NP = np.stack([_XX, _YY], axis=0)


def segment_cube(im: np.ndarray):
    """Red-cube heuristic segmentation (used ONLY by v456; CoordConv-ACT v3 uses zero segmentation)."""
    a = np.asarray(im, dtype=np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r > 55) & (r > g + 25) & (r > b + 15) & (g < 170)
    n = int(mask.sum())
    if n < 3:
        return None
    ys, xs = np.nonzero(mask)
    return float(xs.mean()), float(ys.mean()), n


def camera_ray(u: float, v: float) -> np.ndarray:
    d_cam = np.array([(u - CAM_SIZE / 2.0) / CAM_F, -(v - CAM_SIZE / 2.0) / CAM_F, -1.0])
    return CAM_R @ d_cam


def _poly_feats(u: float, v: float, a: float) -> np.ndarray:
    un = (u - _U0) / 100.0
    vn = (v - _V0) / 100.0
    an = (a - _A0) / 500.0
    return np.array([1.0, un, vn, an, un * vn, un ** 2, vn ** 2, an ** 2, un * an, vn * an], dtype=np.float64)


def corrected_p0(img: np.ndarray):
    s = segment_cube(img)
    if s is None:
        return None, None
    u, v, a = float(s[0]), float(s[1]), float(s[2])
    d0 = camera_ray(u, v)
    t_abs = float(CAM_F * np.sqrt(A_EFF_CAL / max(a, 1.0)))
    raw = CAM_POS + t_abs * d0 + CAL_BIAS
    return raw + _poly_feats(u, v, a) @ _W, (u, v, a)


class CalStaticTrackerV3:
    """First-frame calibrated visual target estimator (zero privileged cube_pos access)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.p0 = None
        self.det = None

    def estimate(self, im: np.ndarray, eef_pos: np.ndarray):
        if self.p0 is None:
            p, det = corrected_p0(im)
            if p is not None:
                self.p0, self.det = p, det
        p = self.p0 if self.p0 is not None else np.zeros(3, dtype=np.float64)
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32), self.p0 is not None

    def state(self, obs: dict) -> np.ndarray:
        feat, _ = self.estimate(np.asarray(obs[CAMERA_MAIN + "_image"], dtype=np.uint8), obs["robot0_eef_pos"])
        return np.concatenate([get_proprio_state(obs), feat])


class CalLatchTracker:
    """First-frame pinhole calibration + grasp-latched visual target estimator (E2 obs/state_call)."""

    GRIP_HELD_MIN = 0.020
    GRIP_HELD_MAX = 0.060
    LATCH_DIST = 0.035

    def __init__(self):
        self.reset()

    def reset(self):
        self.p0 = None
        self.latched = None

    def estimate(self, im: np.ndarray, eef_pos: np.ndarray, gripper_width: float):
        if self.p0 is None:
            s = segment_cube(im)
            if s is not None:
                u, v, a = float(s[0]), float(s[1]), float(s[2])
                d0 = camera_ray(u, v)
                t_abs = float(CAM_F * np.sqrt(A_EFF_CAL / max(a, 1.0)))
                self.p0 = CAM_POS + t_abs * d0 + CAL_BIAS
        p = self.p0 if self.p0 is not None else np.array([0.0, 0.0, 0.915], dtype=np.float64)
        feat = (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32)
        if (
            self.latched is None
            and self.GRIP_HELD_MIN < gripper_width < self.GRIP_HELD_MAX
            and float(np.linalg.norm(feat)) < self.LATCH_DIST
        ):
            self.latched = feat.copy()
        return (self.latched.copy() if self.latched is not None else feat), self.p0 is not None

    def state(self, obs: dict) -> np.ndarray:
        gw = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"], dtype=np.float64))))
        feat, _ = self.estimate(np.asarray(obs[CAMERA_MAIN + "_image"], dtype=np.uint8), obs["robot0_eef_pos"], gw)
        return np.concatenate([get_proprio_state(obs), feat])


def single_cam_3ch(obs: dict) -> np.ndarray:
    """Return float32 [0,1] CHW tensor of shape (3, 84, 84) = [agentview]."""
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    return np.ascontiguousarray(av.transpose(2, 0, 1))


def dual_cam_6ch(obs: dict) -> np.ndarray:
    """Return float32 [0,1] CHW tensor of shape (6, 84, 84) = [agentview, wrist]."""
    av = np.asarray(obs["agentview_image"], dtype=np.float32) / 255.0
    wr = np.asarray(obs["robot0_eye_in_hand_image"], dtype=np.float32) / 255.0
    return np.ascontiguousarray(np.concatenate([av, wr], axis=2).transpose(2, 0, 1))


def dual_cam_coord_8ch(obs: dict) -> np.ndarray:
    """Return float32 CHW tensor of shape (8, 84, 84) = [agentview, wrist, xx, yy]."""
    return np.ascontiguousarray(np.concatenate([dual_cam_6ch(obs), COORD2_NP], axis=0))


def _recolor_cube_lambertian(cam: np.ndarray, target_rgb: np.ndarray) -> np.ndarray:
    red_ex = cam[0] - np.maximum(cam[1], cam[2])
    w = np.clip((red_ex - 0.06) / 0.13, 0.0, 1.0)
    mask = w > 0.25
    ref_hi = max(float(np.percentile(cam[0][mask], 92)), 0.35) if np.any(mask) else 0.55
    shade = np.clip(cam[0] / ref_hi, 0.18, 1.15)
    recol = np.clip(target_rgb[:, None, None] * shade[None, :, :] + 0.02, 0.0, 1.0)
    return cam * (1.0 - w[None, :, :]) + recol * w[None, :, :]


def apply_lambertian_aug_v3(im_6hw: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """28% native red / 56% Lambertian full-HSV object recolor / 16% luminance grayscale."""
    p = float(rng.random())
    out = im_6hw.copy()
    if p < 0.28:
        return out
    if p < 0.84:
        h = float(rng.uniform(0.0, 1.0))
        s = float(rng.uniform(0.55, 1.0))
        v = float(rng.uniform(0.55, 0.98))
        rgb = np.array(colorsys.hsv_to_rgb(h, s, v), dtype=np.float32)
        out[:3] = _recolor_cube_lambertian(out[:3], rgb)
        out[3:6] = _recolor_cube_lambertian(out[3:6], rgb)
        return out
    for sl in (slice(0, 3), slice(3, 6)):
        c = out[sl]
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        out[sl] = np.stack([lum, lum, lum], axis=0)
    return out
