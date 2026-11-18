"""PJ7 公共配置与工具。

课程要求「预先固定成功阈值、保持时长、测试初态」—— 全部在此一次性定义,
训练 / 评测 / 报告共用, 不允许在评测阶段调整。
"""
import os
import numpy as np

os.environ.setdefault("MUJOCO_GL", "egl")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_DIR = os.path.join(ROOT, "02_demos")
ACT_DIR = os.path.join(ROOT, "03_act")
EVAL_DIR = os.path.join(ROOT, "04_eval")
REPORT_DIR = os.path.join(ROOT, "05_report")
ENV_DIR = os.path.join(ROOT, "01_env_check")

# --- 环境 ---
ENV_NAME = "Lift"
ROBOT = "Panda"
CAMERA_NAME = "agentview"
CAM_SIZE = 84
CONTROL_FREQ = 20
HORIZON = 300
MAX_STEPS = 250

# --- 预先固定的评测口径 (写进 README/报告) ---
LIFT_MARGIN = 0.10       # cube 相对 reset 初始高度抬升 >= 0.10 m
HOLD_STEPS = 10          # 连续 10 个控制步 (0.5s @20Hz) 保持
GRASP_DIST_MAX = 0.10    # 且夹爪与 cube 距离 <= 0.10 m, 排除弹飞误判
TEST_SEEDS = list(range(9000, 9020))   # 20 个固定测试初态, 两档模型与 oracle 共用
DEMO_SEED0 = 5000

# --- ACT ---
CHUNK_LEN = 32
ACT_DIM = 7
N_TRAIN_DEMOS = (20, 50)


def make_env(cam_size=CAM_SIZE):
    import robosuite as suite
    env = suite.make(
        env_name=ENV_NAME,
        robots=[ROBOT],
        has_renderer=False,
        has_offscreen_renderer=True,
        use_camera_obs=True,
        camera_names=[CAMERA_NAME],
        camera_heights=cam_size,
        camera_widths=cam_size,
        control_freq=CONTROL_FREQ,
        horizon=HORIZON,
        ignore_done=True,
        reward_shaping=False,
    )
    return env


def set_seed(env, seed):
    """robosuite 1.5 用自带 Generator; 同步替换 env.rng 与 placement sampler 的 rng,
    使同一 seed 的 reset 得到完全一致的初态 (立方体位置 / 机械臂 / 首帧图像)。"""
    env.rng = np.random.default_rng(int(seed))
    pi = getattr(env, "placement_initializer", None)
    if pi is not None:
        pi.rng = env.rng
        for s in getattr(pi, "samplers", {}).values():
            s.rng = env.rng
    np.random.seed(int(seed))
    return env


def get_state(obs):
    """本体状态 16 维: 关节角 7 + 末端位置 3 + 末端四元数 4 + 夹爪 qpos 2。
    刻意不含 cube_pos —— 物体位置必须由相机图像推断, 不能泄漏 oracle 信息。"""
    return np.concatenate([
        np.asarray(obs["robot0_joint_pos"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_eef_pos"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_eef_quat"], dtype=np.float32).ravel(),
        np.asarray(obs["robot0_gripper_qpos"], dtype=np.float32).ravel(),
    ])


STATE_DIM = 16

# --- 改进方案 (aug): 追加环境提供的「夹爪->方块」相对向量 3 维 ---
# 注意: 这是本实验的简化/特权感知项, 真实机器人需由视觉定位模块估计,
# 已在 README / RESULT.md 的局限中明确说明。
STATE_DIM_AUG = 19


def get_state_aug(obs):
    return np.concatenate([
        get_state(obs),
        np.asarray(obs["gripper_to_cube_pos"], dtype=np.float32).ravel(),
    ])


def get_state_by_dim(obs, dim):
    return get_state_aug(obs) if dim == STATE_DIM_AUG else get_state(obs)


# ============================================================================
# 原创改进 VGE (Visual Goal Error): 像素空间目标误差
# ----------------------------------------------------------------------------
# 动机: 基线 ACT 在闭环中「还没下降到方块就闭合夹爪」, 归因是缺少「离目标还有多远」
#       的可观测信号。上一版用环境内部的 gripper_to_cube_pos 修复了它, 但那是特权感知。
# 本方案: 只从相机 RGB 图像分割出目标, 与本体末端位置在图像平面的投影相减, 得到
#       3 维像素空间相对误差; 不读取 cube_pos / gripper_to_cube_pos 等任何物体状态。
#       相机内外参与目标尺寸是**静态标定/场景先验**, 属于传感器固有参数, 不是特权状态。
# 输入维度与特权版完全相同 (19), 因此可与其做「只改特征来源」的严格对照。
# ============================================================================
CAM_FOVY = 45.0
CAM_POS = np.array([0.5, 0.0, 1.35], dtype=np.float64)
CAM_R = np.array([[0.0, -0.706147844353306, 0.7080644193257978],
                  [1.0, 0.0, 0.0],
                  [0.0, 0.7080644193257978, 0.7061478443533059]], dtype=np.float64)
CAM_F = CAM_SIZE / (2.0 * np.tan(np.deg2rad(CAM_FOVY) / 2.0))
AREA_REF = 60.0                 # 首帧目标表观面积基准 (静态先验, 由探针标定)
STATE_DIM_VIS = 19


def segment_cube(im):
    """红色 cube 的颜色分割, 返回 (质心u, 质心v, 像素面积); 检测失败返回 None。"""
    a = np.asarray(im, dtype=np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r > 55) & (r > g + 25) & (r > b + 15) & (g < 170)
    n = int(mask.sum())
    if n < 3:
        return None
    ys, xs = np.nonzero(mask)
    return float(xs.mean()), float(ys.mean()), n


def project_eef(eef_pos):
    """把本体状态中的末端位置投影到 agentview 像素坐标 (针孔模型 + 静态标定)。"""
    p = CAM_R.T @ (np.asarray(eef_pos, dtype=np.float64) - CAM_POS)
    d = -p[2]
    if d < 1e-6:
        return CAM_SIZE / 2.0, CAM_SIZE / 2.0
    return (CAM_SIZE / 2.0 + CAM_F * p[0] / d,
            CAM_SIZE / 2.0 - CAM_F * p[1] / d)


def get_vis_feat(im, eef_pos):
    """3 维像素空间目标误差: (du, dv, 面积相对变化)。返回 (feat, detected)。"""
    ue, ve = project_eef(eef_pos)
    s = segment_cube(im)
    if s is None:                       # 目标被遮挡: 退化到中性值, 并记检测率
        uc, vc, area, detected = CAM_SIZE / 2.0, CAM_SIZE / 2.0, AREA_REF, False
    else:
        uc, vc, area, detected = s[0], s[1], s[2], True
    feat = np.array([(uc - ue) / (CAM_SIZE / 2.0),
                     (vc - ve) / (CAM_SIZE / 2.0),
                     (area - AREA_REF) / AREA_REF], dtype=np.float32)
    return feat, detected


# --- VGE-3D: 单目射线-平面反投影, 输出与特权版同语义的 3D 相对向量 ---
# Z_PLANE 是静态场景几何先验(桌面 0.8 + 台面 + cube 顶面), 由 05_vis_probe.py 标定;
# 它是环境常量, 不含任何物体状态。接近阶段 xy 定位误差约 6 mm。
Z_PLANE = 0.915


def backproject_cube(u, v):
    """像素质心 -> 与静态水平面 z=Z_PLANE 的交点 (针孔射线求交)。"""
    d_cam = np.array([(u - CAM_SIZE / 2.0) / CAM_F,
                      -(v - CAM_SIZE / 2.0) / CAM_F, -1.0])
    d_world = CAM_R @ d_cam
    t = (Z_PLANE - CAM_POS[2]) / d_world[2]
    return CAM_POS + t * d_world


class _VisualGoalTracker:
    """单目目标跟踪器: 首帧射线-平面求交锁定目标水平位置。

    Lift 是垂直抬升任务, cube 的水平位置在整条轨迹中不变; 首帧即可由图像 +
    静态标定得到 (x0,y0), 之后沿用, 从而消除物体升高后透视造成的 x 漂移。
    第三维用「静态平面高度 - 末端高度」, 与特权向量的 dz 只差一个常数,
    给策略提供精确的下降/到位信号。全程不读取 cube_pos / gripper_to_cube_pos。
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.xy = None
        self.area0 = None

    def estimate(self, im, eef_pos):
        s = segment_cube(im)
        if self.xy is None and s is not None:
            p0 = backproject_cube(s[0], s[1])
            self.xy = p0[:2].copy()
            self.area0 = float(s[2])
        if self.xy is None:                       # 首帧检测失败: 退化中性值
            p, detected = np.array([0.0, 0.0, Z_PLANE]), False
        else:
            p = np.array([self.xy[0], self.xy[1], Z_PLANE])
            detected = s is not None
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32), detected


_TRACKER = _VisualGoalTracker()


def reset_vis_tracker():
    """每个 episode / 每条示范开始时调用, 清空首帧锁定。"""
    _TRACKER.reset()


def get_vis_feat_3d(im, eef_pos):
    """纯视觉 3D 相对向量 = 单目定位的 cube - 本体末端位置。"""
    return _TRACKER.estimate(im, eef_pos)


def get_state_vis(obs):
    """V1: 像素空间目标误差 (保留作为表示选择的对照)。"""
    feat, _ = get_vis_feat(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])


def get_state_vis3d(obs):
    """V2 主方案: 单目 3D 目标定位相对向量, 不读取任何物体状态。"""
    feat, _ = get_vis_feat_3d(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])


def get_state_by_mode(obs, mode):
    """mode: base(16) / aug(19 特权) / vis(19 V1像素) / vis3d(19 V2静态平面) / cal(19 V3度量标定)。"""
    if mode == "aug":
        return get_state_aug(obs)
    if mode == "vis":
        return get_state_vis(obs)
    if mode == "vis3d":
        return get_state_vis3d(obs)
    if mode == "cal":
        return get_state_cal(obs)
    if mode == "cals":
        return get_state_cals(obs)
    if mode == "call":
        return get_state_call(obs)
    return get_state(obs)


# ============================================================================
# v3 原创: VGE-Cal —— 尺度感知的「绝对」单目目标定位
# ----------------------------------------------------------------------------
# v2 的静态平面反投影把目标高度锁在 Z_PLANE, 该值按首帧 xy 误差最小扫出, 从未
# 校准 z, 导致特征相对特权向量有 x +3.95cm / z +6.02cm 系统偏置 (z MAE 8.27cm)。
#
# v3 用针孔成像的面积-深度关系做绝对定标: a = f^2 * A_eff / t^2
#   t_abs = f * sqrt(A_eff / a0)              首帧绝对深度 (相机 z 深度参数)
#   p0    = CAM_POS + t_abs * d0 + b          首帧 3D 目标点 (xy/z 同时定标)
# 之后逐帧用面积比跟踪抬升 (Lift 垂直抬升 -> xy 锁定):
#   z_t   = CAM_POS[2] + t_abs * sqrt(a0/a_t) * d0[2] + b[2]
#   feat  = [p0.x, p0.y, z_t] - eef_pos
#
# A_eff 与 b 都是**静态标定常量**: 仅由训练示范 seed 5000..5019 的首帧拟合
# (见 18_vge_cal_probe.py), 固定测试 seed 9000..9019 完全不参与。推理时不读取
# cube_pos / gripper_to_cube_pos 等任何物体状态。训练与推理共用同一个在线类,
# 保证特征实现严格一致 (这是 v3 工程正确性的关键)。
# ============================================================================
A_EFF_CAL = 0.00305
CAL_BIAS = np.array([0.040609, 0.001977, 0.000557], dtype=np.float64)


def camera_ray(u, v):
    """像素 (u,v) -> 世界射线方向 (未归一化, 由静态相机外参决定)。"""
    d_cam = np.array([(u - CAM_SIZE / 2.0) / CAM_F,
                      -(v - CAM_SIZE / 2.0) / CAM_F, -1.0])
    return CAM_R @ d_cam


class _CalVisualGoalTracker:
    """在线尺度感知目标跟踪器。逐帧调用, 首帧自定标, 之后只用面积比。"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.a0 = None
        self.p0 = None
        self.t_abs = None
        self.d0z = None
        self.areas = []
        self.last_z = None

    def estimate(self, im, eef_pos):
        s = segment_cube(im)
        eef = np.asarray(eef_pos, dtype=np.float64)
        if s is not None:
            u, v, a = float(s[0]), float(s[1]), float(s[2])
            self.areas.append(a)
            if self.a0 is None:
                self.a0 = a
                d0 = camera_ray(u, v)
                self.t_abs = float(CAM_F * np.sqrt(A_EFF_CAL / max(a, 1.0)))
                self.p0 = CAM_POS + self.t_abs * d0 + CAL_BIAS
                self.d0z = float(d0[2])
            aa = float(np.median(self.areas[-3:]))       # 3 帧中位抑制遮挡尖峰
            ratio = float(np.sqrt(max(self.a0, 1.0) / max(aa, 1.0)))
            self.last_z = CAM_POS[2] + self.t_abs * ratio * self.d0z + CAL_BIAS[2]
        if self.p0 is None or self.last_z is None:
            p, detected = np.array([0.0, 0.0, Z_PLANE]), False
        else:
            p = np.array([self.p0[0], self.p0[1], self.last_z])
            detected = s is not None
        return (p - eef).astype(np.float32), detected


_CAL_TRACKER = _CalVisualGoalTracker()


def reset_cal_tracker():
    """每个 episode / 每条示范开始时调用。"""
    _CAL_TRACKER.reset()


def get_vis_feat_cal(im, eef_pos):
    return _CAL_TRACKER.estimate(im, eef_pos)


def get_state_cal(obs):
    """v3 主方案: 度量标定的纯视觉 3D 相对向量, 19 维 (与特权版同维)。"""
    feat, _ = get_vis_feat_cal(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])


# --- v3-b / v3-c: 静态绝对定标 与 抓取锁存 -----------------------------------
# 关键观察 (见 17/18 探针与 02_demos/cal_meta.json): 特权向量 gripper_to_cube_pos
# 在「夹爪闭合、cube 被抓住」之后是恒定的 —— cube 与末端同步运动。而任何逐帧
# 视觉重估 (v2 静态平面 / v3-a 面积跟踪) 都会因透视与遮挡在抬升阶段产生漂移。
# 因此 v3 提供两个更贴合任务结构的估计器:
#   cals : 绝对度量定标得到的「固定」目标点, 与 v2 结构完全相同, 严格单变量对照
#   call : 在 cals 基础上, 用本体夹爪宽度 + 纯视觉到位判据检测抓取事件并锁存
#          相对向量, 之后保持恒定 (不读任何物体状态)
class _CalStaticTracker:
    """v3-b: 绝对度量定标 + 固定目标点 (无偏且稳定)。"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.p0 = None

    def estimate(self, im, eef_pos):
        s = segment_cube(im)
        if self.p0 is None and s is not None:
            u, v, a = float(s[0]), float(s[1]), float(s[2])
            d0 = camera_ray(u, v)
            t_abs = float(CAM_F * np.sqrt(A_EFF_CAL / max(a, 1.0)))
            self.p0 = CAM_POS + t_abs * d0 + CAL_BIAS
        p = self.p0 if self.p0 is not None else np.array([0.0, 0.0, Z_PLANE])
        return (p - np.asarray(eef_pos, dtype=np.float64)).astype(np.float32), self.p0 is not None


_CALS_TRACKER = _CalStaticTracker()


class _CalLatchTracker(_CalStaticTracker):
    """v3-c: 抓取锁存 (Grasp-Latched Visual Goal)。"""

    # 夹爪 qpos 绝对值之和的实测语义 (由 60 条成功示范统计):
    #   ~0.078 张开 / ~0.040 夹住 cube(手指被物体撑住) / ~0.001 空夹(两指完全合拢)
    # 因此「已抓住」不是 gw 最小, 而是落在一个中间夹持区间 —— 这一点很容易判反。
    GRIP_HELD_MIN = 0.020
    GRIP_HELD_MAX = 0.060
    LATCH_DIST = 0.035       # 纯视觉目标误差 < 3.5cm 视为已到位 (训练数据 q25≈3.1cm)

    def reset(self):
        super().reset()
        self.latched = None
        self.latch_step = None
        self.step = 0

    def estimate(self, im, eef_pos, gripper_width):
        feat, det = super().estimate(im, eef_pos)
        if (self.latched is None
                and self.GRIP_HELD_MIN < gripper_width < self.GRIP_HELD_MAX
                and float(np.linalg.norm(feat)) < self.LATCH_DIST):
            self.latched = feat.copy()
            self.latch_step = int(self.step)
        self.step += 1
        return (self.latched.copy() if self.latched is not None else feat), det


_CALL_TRACKER = _CalLatchTracker()


def reset_cals_tracker():
    _CALS_TRACKER.reset()


def reset_call_tracker():
    _CALL_TRACKER.reset()


def get_state_cals(obs):
    """v3-b: 度量定标的固定目标点 - 末端位置 (19 维)。"""
    feat, _ = _CALS_TRACKER.estimate(get_image(obs), obs["robot0_eef_pos"])
    return np.concatenate([get_state(obs), feat])


def get_state_call(obs):
    """v3-c: 度量定标 + 抓取锁存的相对向量 (19 维)。"""
    gw = float(np.sum(np.abs(np.asarray(obs["robot0_gripper_qpos"], dtype=np.float64))))
    feat, _ = _CALL_TRACKER.estimate(get_image(obs), obs["robot0_eef_pos"], gw)
    return np.concatenate([get_state(obs), feat])


def reset_all_trackers():
    """评测脚本统一入口: 所有带状态的视觉估计器都清空。"""
    reset_vis_tracker()
    reset_cal_tracker()
    reset_cals_tracker()
    reset_call_tracker()


def mode_of_config(cfg):
    """兼容旧 checkpoint (只有 aug 布尔) 与新 checkpoint (mode 字段)。"""
    return cfg.get("mode") or ("aug" if cfg.get("aug") else "base")


def get_image(obs):
    return np.asarray(obs[CAMERA_NAME + "_image"], dtype=np.uint8)


def cube_lift(obs, cube0_z):
    return float(np.asarray(obs["cube_pos"])[2] - cube0_z)


def grasp_dist(obs):
    """夹爪与 cube 的水平/三维距离, 用 gripper_to_cube_pos 观测。"""
    return float(np.linalg.norm(np.asarray(obs["gripper_to_cube_pos"])))


def is_success(obs, cube0_z, hold_counter):
    """固定判据: 抬升 >= LIFT_MARGIN, 且夹爪仍靠近物体, 且连续保持 HOLD_STEPS 步。"""
    ok = (cube_lift(obs, cube0_z) >= LIFT_MARGIN) and (grasp_dist(obs) <= GRASP_DIST_MAX)
    hold_counter = hold_counter + 1 if ok else 0
    return hold_counter >= HOLD_STEPS, hold_counter
