"""v451: VGE-Cal v4 —— 绝对位置回归 + 桌面平面高度常数 (cal4)。

与 cal3 (v450) 的差别只有两处, 都是同一物理事实的更正确写法:
  1) 训练侧标定样本从 200 增至 600 (seed 5000-5599), 5 折 CV xy 误差
     0.66cm -> 0.227cm (p90 0.374cm);
  2) 方块静置于桌面, 中心高度实测恒定 (z=0.83099, std 0.58mm), 因此不再
     回归 z 而是直接取常数, 消除 cal3 里 1-2.4cm 的深度误差。

特征结构与策略输入维数不变 (16 本体 + 3 目标点), 判据/预算/成功阈值全不变。
推理时不读取任何物体状态。
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import get_image, get_state, segment_cube  # noqa: E402

FIT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                        "results", "v451", "v451_cal_fit.json")

_FIT = json.load(open(os.path.abspath(FIT_PATH)))
_W = np.asarray(_FIT["W_quad"], dtype=np.float64)   # 10 x 2
_U0 = float(_FIT["norm"]["u0"])
_V0 = float(_FIT["norm"]["v0"])
_A0 = float(_FIT["norm"]["a0"])
_Z = float(_FIT["z"]["const"])


def _feats(u, v, a):
    un = (u - _U0) / 100.0
    vn = (v - _V0) / 100.0
    an = (a - _A0) / 500.0
    return np.array([1.0, un, vn, an, un * vn, un ** 2, vn ** 2, an ** 2,
                     un * an, vn * an], dtype=np.float64)


def corrected_p0(img):
    s = segment_cube(img)
    if s is None:
        return None, None
    u, v, a = float(s[0]), float(s[1]), float(s[2])
    xy = _feats(u, v, a) @ _W
    return np.array([xy[0], xy[1], _Z], dtype=np.float64), (u, v, a)


class CalStaticTrackerV4:
    """固定目标点 (首帧估计), 无锁存; 与 cal3 结构一致, 只换标定。"""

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
        p = self.p0 if self.p0 is not None else np.array([0.0, 0.0, _Z])
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32), self.p0 is not None


_TRACKER = CalStaticTrackerV4()


def reset_cal4():
    _TRACKER.reset()


def cal4_state(obs):
    feat, _ = _TRACKER.estimate(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])
