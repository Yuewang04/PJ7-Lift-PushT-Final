"""Repository-relative paths and frozen evaluation protocols for PJ7."""
from __future__ import annotations

from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
CODE_DIR = PKG_DIR.parent
REPO_ROOT = CODE_DIR.parent
ASSETS_DIR = PKG_DIR / "assets"
CKPT_DIR = CODE_DIR / "checkpoints"
if not CKPT_DIR.is_dir():
    # 提交包解压后的目录布局：02_模型权重/ 与 01_代码与README/ 同级
    _bundle_ckpt_dir = REPO_ROOT.parent / "02_模型权重"
    if _bundle_ckpt_dir.is_dir():
        CKPT_DIR = _bundle_ckpt_dir
EVIDENCE_DIR = REPO_ROOT / "05_关键证据"

# Authoritative checkpoints bundled in the repository
CKPT_LIFT_V456 = CKPT_DIR / "lift_v456_dualcam_16k.pt"
CKPT_LIFT_COORDCONV = CKPT_DIR / "lift_coordconv_v3_s1111_12k.pt"
CKPT_PUSHT_V448 = CKPT_DIR / "pusht_v448_temporal_h2_48k.pt"
CKPT_PUSHT_VIS_BRAKE = CKPT_DIR / "pusht_vis_brake_net.pt"

# Unified robosuite 1.5.2 + MuJoCo 3.3.7 simulation parameters
ROBOT = "Panda"
CAMERA_MAIN = "agentview"
CAMERA_WRIST = "robot0_eye_in_hand"
CAM_SIZE = 84
CONTROL_FREQ = 20
HORIZON = 300
MAX_STEPS = 250

# Frozen Lift criteria (E1)
LIFT_MARGIN = 0.10
LIFT_GRASP_DIST_MAX = 0.10
LIFT_HOLD_STEPS = 10
LIFT_TEST_SEEDS = list(range(9000, 9020))

# Frozen PushT criteria (E3)
PUSHT_SUCCESS_COV = 0.85
PUSHT_SUCCESS_DIST = 0.025
PUSHT_SUCCESS_ANG = 0.25
PUSHT_HOLD_STEPS = 10
PUSHT_TEST_SEEDS = list(range(10000, 10020))

# Frozen unseen color-invariance band (E4/E5)
COLOR_UNSEEN_SEEDS_50 = list(range(9600, 9650))

# ACT defaults
CHUNK_LEN = 32
ACT_DIM = 7
STATE_DIM_PROPRIO = 16
STATE_DIM_CAL3 = 19

COLOR_MAP = {
    "red": None,
    "blue": [0.06, 0.22, 0.88, 1.0],
    "green": [0.08, 0.72, 0.18, 1.0],
    "yellow": [0.90, 0.78, 0.08, 1.0],
}
