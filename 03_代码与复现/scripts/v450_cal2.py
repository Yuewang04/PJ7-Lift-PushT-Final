"""v450: VGE-Cal 位置相关残差修正 (cal3)。

发现过程 (v449 DEV 筛查):
  - 视觉臂 4 个失败 seed 的真实方块位置全部落在 +x 一侧 (x≈0.022-0.027);
  - DEV 32 局上 true_x 与成功率的点二列相关 r=-0.611 (p<0.001);
  - 特权状态臂 (aug) 在同 4 个 seed 上全部成功 -> 排除策略容量与示范覆盖,
    指向视觉目标点估计的位置相关系统偏差。

修正方式 (不使用任何测试/开发数据):
  在训练侧 seed 5000-5199 的 reset 首帧上, 以环境真值 cube_pos 为标签 (仅用于标定,
  与既有 A_EFF_CAL / CAL_BIAS 的拟合方式完全一致), 对
      delta = p_true - p_raw(u, v, area)
  做二次多项式岭回归。5 折交叉验证误差 3.41cm -> 0.66cm (p90 1.03cm)。
  推理时不读取任何物体状态。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import (A_EFF_CAL, CAL_BIAS, CAM_F, CAM_POS, camera_ray,  # noqa: E402
                    get_image, get_state, segment_cube)

FIT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        "results", "v449", "v449_cal_fit.json")

_FIT = json.load(open(os.path.abspath(FIT_PATH)))
_W = np.asarray(_FIT["W"], dtype=np.float64)
_U0 = float(_FIT["u_mean"])
_V0 = float(_FIT["v_mean"])
_A0 = float(_FIT["a_mean"])


def _feats(u, v, a):
    un = (u - _U0) / 100.0
    vn = (v - _V0) / 100.0
    an = (a - _A0) / 500.0
    return np.array([1.0, un, vn, an, un * vn, un ** 2, vn ** 2, an ** 2,
                     un * an, vn * an], dtype=np.float64)


def raw_p0(u, v, a):
    d0 = camera_ray(u, v)
    t = float(CAM_F * np.sqrt(A_EFF_CAL / max(a, 1.0)))
    return CAM_POS + t * d0 + CAL_BIAS


def corrected_p0(img):
    s = segment_cube(img)
    if s is None:
        return None, None
    u, v, a = float(s[0]), float(s[1]), float(s[2])
    p = raw_p0(u, v, a) + _feats(u, v, a) @ _W
    return p, (u, v, a)


class CalStaticTrackerV3:
    """v3-b 的结构 (固定目标点, 无锁存) + 修正后的绝对定标。"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.p0 = None
        self.det = None
        self.n_miss = 0

    def estimate(self, im, eef_pos):
        if self.p0 is None:
            p, det = corrected_p0(im)
            if p is not None:
                self.p0, self.det = p, det
            else:
                self.n_miss += 1
        p = self.p0 if self.p0 is not None else np.array([0.0, 0.0, 0.0])
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32), self.p0 is not None


_TRACKER = CalStaticTrackerV3()


def reset_cal3():
    _TRACKER.reset()


def cal3_state(obs):
    feat, _ = _TRACKER.estimate(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])
