"""v449 (Lift) 公共扩展: 锁存有效性修正 + 图像历史栈。

背景 (来自 04_eval/latch_audit.json, 全部为既有冻结结果, 未做任何新调参):
  - v3-c (`call`) 在 20 个固定测试初态上 16/20; 8 次触发锁存, 其中 4 次锁存后失败。
  - 未锁存时成功率 1.0 (4/4), 锁存后成功率 0.75 (12/16), Fisher p=0.54。
  - 4 个失败中 4 个的失败类型均为「未接近目标(末端跑偏)」且都已锁存。

机制假设: 锁存一旦发生就永久冻结特征向量。若锁存时夹爪并未真正夹住 cube
(空夹 gw~0.001, 抓住 gw~0.02-0.06, 区间重叠导致的瞬时误判), 冻结的目标点就是错的,
策略在错误目标上开环执行 -> 末端一路跑偏且无法恢复。

v449 的两个单变量修正 (均不读取任何物体状态):
  call2  : 锁存仅在「仍处于夹持区间」时有效; 离开夹持区间(空夹/松开)立即解锁重估,
           并要求连续 STABLE_N 帧满足条件才允许锁存。
  hist2  : 输入由 2 帧 RGB 通道拼接 (prev 3ch + cur 3ch) 构成, 提供短时运动信息。
           对照 hist0 = 同样的 6 通道但两帧都取当前帧, 用于排除「只是通道变多」的解释。
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import _CalStaticTracker, get_image, get_state  # noqa: E402


class CalLatchTrackerV2(_CalStaticTracker):
    """v3-c 的锁存逻辑 + 有效性校验 (解锁 + 连续帧确认)。"""

    GRIP_HELD_MIN = 0.020   # 与 v3-c 完全相同的夹持区间 (不做任何重调)
    GRIP_HELD_MAX = 0.060
    LATCH_DIST = 0.035      # 与 v3-c 完全相同的到位阈值
    STABLE_N = 3            # 连续满足条件的帧数才允许锁存

    def reset(self):
        super().reset()
        self.latched = None
        self.latch_step = None
        self.step = 0
        self.n_valid = 0
        self.n_release = 0
        self.n_latch = 0

    def estimate(self, im, eef_pos, gripper_width):
        feat, det = super().estimate(im, eef_pos)
        holding = self.GRIP_HELD_MIN < gripper_width < self.GRIP_HELD_MAX
        if self.latched is not None:
            if not holding:
                # 关键修正: 已经不在夹持区间 -> 之前那次锁存无效, 立即解锁
                self.latched = None
                self.latch_step = None
                self.n_valid = 0
                self.n_release += 1
        else:
            if holding and float(np.linalg.norm(feat)) < self.LATCH_DIST:
                self.n_valid += 1
                if self.n_valid >= self.STABLE_N:
                    self.latched = feat.copy()
                    self.latch_step = int(self.step)
                    self.n_latch += 1
            else:
                self.n_valid = 0
        self.step += 1
        if self.latched is not None:
            return self.latched.copy(), det
        return feat, det


_TRACKER = CalLatchTrackerV2()


def reset_call2():
    _TRACKER.reset()


def call2_state(obs):
    gw = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"], dtype=np.float64))))
    feat, _ = _TRACKER.estimate(get_image(obs), obs["robot0_eef_pos"], gw)
    return np.concatenate([get_state(obs), feat])


def set_stable_n(n):
    _TRACKER.STABLE_N = int(n)
