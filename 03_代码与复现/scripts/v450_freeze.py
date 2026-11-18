"""v450 冻结预注册: 位置相关标定修正 (cal3)。

在 DEV 评测之前写入, 之后不得修改选臂规则/候选池/DEV band。
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v450")
SCRIPTS = ["scripts/v450_cal2.py", "scripts/v450_make_demos.py",
           "scripts/v450_train.py", "scripts/v450_eval.py",
           "scripts/v449_train_hist.py", "scripts/v449_eval_parallel.py"]
DATA = ["02_demos/lift_demos_cal3.hdf5", "results/v449/v449_cal_fit.json"]
CKPTS = [
    "03_act/act_v450_cal3_n50_seed1111_s4000.pt",
    "03_act/act_v450_cal3_n50_seed2222_s4000.pt",
    "03_act/act_v450_cal3_n50_seed3333_s4000.pt",
    "03_act/act_v450_cal3_n50_seed4444_s4000.pt",
    "03_act/act_call_n50_seed1111.pt",
    "03_act/act_v3d_n50_seed2222.pt",
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


fit = json.load(open(os.path.join(ROOT, "results/v449/v449_cal_fit.json")))
prereg = {
    "round": "v450",
    "question": "必做 Lift 的视觉目标点估计是否存在位置相关系统偏差, 修正后能否突破 16/20",
    "discovery_from_v449": {
        "H1_latch": "证伪: call2 (解锁+连续3帧确认) 与 v3-c 逐位相同 16/20, "
                    "4 个失败 seed 全程未触发锁存, 失败模式为抓取时夹空 (gw->0.001)",
        "DEV_screen": "call_s1111 23/32, v3d_s2222 27/32, cacs_s1111 29/32; "
                      "每个方法族仅约 1/3 种子可用 (s2222/s3333 为 0-1/32)",
        "position_effect": "DEV 32 局上 true_x 与成功率点二列相关 r=-0.611 (p<0.001); "
                           "TEST 4 个失败 seed 的真实方块位置全部在 +x 一侧",
        "privileged_control": "aug (真实 gripper_to_cube_pos) 在同 4 个失败 seed 上全部成功, "
                              "排除策略容量与示范覆盖",
    },
    "fix": {
        "name": "cal3",
        "data": "训练侧 seed 5000-5199 的 reset 首帧 (200 条), 与 DEV/TEST 完全不相交",
        "label": "环境真值 cube_pos, 只用于离线标定, 推理不读取任何物体状态",
        "model": "delta = p_true - p_raw(u,v,area) 的二次多项式岭回归 (10 项, lam=1e-3)",
        "cv": {"raw_mean_m": fit["raw_mean"], "corrected_mean_m": fit["corr_mean"],
               "cv_mean_m": fit["cv_mean"], "cv_p90_m": fit["cv_p90"]},
        "feature": "16 维本体 + 3 维(修正目标点 - 末端位置), 与 v3-b/v3-c 完全同结构",
        "no_latch": "v3-c 的锁存机制在本轮移除 (v449 已证明它从不触发), 回到 v3-b 的静态目标结构",
    },
    "dev_band": {"seeds": list(range(9140, 9172)),
                 "note": "新 DEV 带, 与 v449 用过的 9100-9131 及 TEST 9000-9019 均不相交"},
    "test_band": {"seeds": list(range(9000, 9020)),
                  "note": "项目固定测试集, 只在选出唯一胜者后运行一次"},
    "candidate_pool": CKPTS,
    "selection_rule": {
        "metric": "DEV 32 局成功率为主, mean_max_lift 为并列次判据, 仍并列取字典序靠前",
        "constraint": "测试集在选出唯一胜者前不得运行; 已公开的 16/20 作为对照锚点",
    },
    "decision_rule": {
        "improvement": "胜者 TEST > 16/20 -> IMPROVEMENT_OBSERVED",
        "strong": ">= 18/20 -> ROBUST_IMPROVEMENT (需同时报告 DEV/TEST 一致性)",
        "negative": "<= 16/20 -> 诚实阴性, 对外成绩保持 16/20",
        "boundary": "n=20 固定测试集, 置信区间宽; capability_claim=False; 无 test-set 调参",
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
path = os.path.join(OUT, "v450_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v450_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v450_frozen_preregistration.json\n")
print("frozen:", digest)
print("missing:", missing)
