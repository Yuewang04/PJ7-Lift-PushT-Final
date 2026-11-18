"""v451 冻结预注册: cal4 (600 帧绝对回归 + 桌面高度常数)。

在 DEV 评测之前写入; 之后不得修改候选池 / 选臂规则 / DEV band / 判据。
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v451")
SCRIPTS = ["scripts/v451_calib_fit.py", "scripts/v451_cal4.py",
           "scripts/v451_make_demos.py", "scripts/v451_train.py",
           "scripts/v451_eval.py", "scripts/v449_train_hist.py",
           "scripts/v449_eval_parallel.py"]
DATA = ["02_demos/lift_demos_cal4.hdf5", "results/v451/v451_cal_fit.json",
        "results/v451/v451_calib_samples.json"]
CKPTS = [
    "03_act/act_v451_cal4_n50_seed1111_s4000.pt",
    "03_act/act_v451_cal4_n50_seed2222_s4000.pt",
    "03_act/act_v451_cal4_n50_seed3333_s4000.pt",
    "03_act/act_v451_cal4_n50_seed4444_s4000.pt",
    "03_act/act_v450_cal3_n50_seed1111_s4000.pt",   # 上一轮最佳 (锚点)
    "03_act/act_call_n50_seed1111.pt",              # v3-c 原始部署策略 (锚点)
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


fit = json.load(open(os.path.join(ROOT, "results/v451/v451_cal_fit.json")))
prereg = {
    "round": "v451",
    "question": "Lift 的残余失败 (v450 后仍有 9003/9010) 是否来自标定样本不足与深度误差, "
                "cal4 能否继续提升",
    "diagnosis_from_v450": {
        "residual_failures": ["9003", "9010"],
        "failure_mode": "两局均为抓取时夹空 (max_lift=0.0, gw->0.001), "
                        "首帧 xy 估计误差 2.22cm / 1.67cm, 9003 另有约 2.4cm 深度误差",
        "test_positions": "9003 true_xy=(-0.0009, 0.0275), 9010 true_xy=(-0.0124, 0.0227) —— "
                          "都在 +y 远端, 与 v450 修正的 +x 侧不同, 属拟合外推区",
        "cost_note": "训练 290s/种子, 评测 3s/局, 允许按纪律再迭代一轮",
    },
    "fix": {
        "name": "cal4",
        "data": "训练侧 seed 5000-5599 的 reset 首帧 (600 条, 零漏检), 与 DEV/TEST 完全不相交",
        "model_pick": "5 折交叉验证在 {二次多项式, 单应, 单应+残差} 中选, 结果 quad 0.227cm 最优 "
                      "(homog 0.237cm, homog+quad 0.237cm) —— 单应并未胜出, 说明 v450 的误差主因是"
                      "样本量而非模型族, 如实记录",
        "cv": fit["cv"],
        "z": "方块静置, 中心高度实测恒定 0.83099 (std 0.58mm), 故 z 取常数而非回归; "
             "CV 0.50mm (cal3 的深度误差为 1-2.4cm)",
        "feature": "16 维本体 + 3 维(目标点 - 末端位置), 与 v3-b/v3-c/cal3 完全同结构, "
                   "无锁存, 判据/预算/成功阈值不变",
    },
    "dev_band": {"seeds": list(range(9180, 9212)),
                 "note": "新 DEV 带; 与 v449 (9100-9131)、v450 (9140-9171)、"
                         "TEST (9000-9019)、确认带 (9300-9319) 均不相交"},
    "primary_band": {"seeds": list(range(9300, 9320)),
                     "note": "全新留出带, 此前任何轮次均未运行; 用于本轮主判定"},
    "secondary_band": {"seeds": list(range(9000, 9020)),
                       "note": "项目固定测试集; 本轮为第三次使用, 结果仅作可比性报告, "
                               "不参与选臂, 并在披露中明确 test-set 复用"},
    "candidate_pool": CKPTS,
    "selection_rule": {
        "metric": "DEV 32 局成功率; 并列取 mean_max_lift 更高者; 仍并列取字典序靠前",
        "constraint": "选出唯一胜者前不运行 primary/secondary band",
    },
    "decision_rule": {
        "strong": "胜者在 primary band >= 19/20 且不低于 cal3 锚点 -> ROBUST_IMPROVEMENT",
        "improvement": "胜者在 primary band >= 18/20 且严格优于同带 cal3 锚点 -> IMPROVEMENT",
        "negative": "否则为诚实阴性, 对外保持 18/20",
        "boundary": "n=20, 区间宽; capability_claim=False; 无 test-set 调参; "
                    "primary 与 secondary 分开报告, 后者标注复用",
    },
    "frozen_hashes": {},
}

os.makedirs(OUT, exist_ok=True)
missing = []
for rel in SCRIPTS + DATA + CKPTS:
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        prereg["frozen_hashes"][rel] = sha256(p)
    else:
        prereg["frozen_hashes"][rel] = "MISSING"
        missing.append(rel)
path = os.path.join(OUT, "v451_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v451_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v451_frozen_preregistration.json\n")
print("frozen:", digest)
print("missing:", missing)
