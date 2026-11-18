"""v449p 冻结预注册: PushT 推理侧时间聚合。在 DEV 之前写入。"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v449p")
SCRIPTS = ["scripts/v449p_eval_agg.py"]
CKPTS = ["results/v448/v448_temp2_48k.pt", "results/v448/v448_temp4_48k.pt",
         "results/v439/v439_act_term120_s48000.pt"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


prereg = {
    "round": "v449p",
    "question": "选做 PushT 能否从 19/20 推到 20/20",
    "observation_from_v448": {
        "winner": "TEMP2_48K / H=2 / replan=1 -> 19/20 (95%)",
        "only_failure": {"seed": 10005, "final_dist": 0.0096, "final_ang": 0.147,
                         "final_cov": 0.8335, "max_cov": 0.9001,
                         "threshold": "cov>=0.85 且 dist<=0.025 且 ang<=0.25, 连续保持 10 步",
                         "reading": "位置与角度均在判据内, 唯一不达标项是覆盖率, "
                                    "说明失败发生在最后对齐的抖动而非可达性"},
    },
    "intervention": {
        "name": "temporal ensembling (推理侧, 不重训)",
        "detail": "replan=1 时相邻动作块对同一时刻存在重叠预测; 对当前 t 取最近 K 个块的预测"
                  "做指数加权平均 (权重 exp(-m*(t-s))), 聚合后再反归一化",
        "why_cheap": "不改训练/不改 ckpt/不改协议, 只在推理时平滑",
    },
    "protocol_unchanged": {"max_steps": 250, "hold_steps": 10,
                           "criteria": "cov>=0.85 and dist<=0.025 and ang<=0.25",
                           "note": "不延长预算、不放松判据"},
    "dev_band": {"seeds": list(range(59500000, 59500032)),
                 "note": "新 DEV 带, 与 v448 用过的 58000000-58000031 及 TEST 10000-10019 不相交"},
    "test_band": {"seeds": list(range(10000, 10020)),
                  "note": "项目固定测试集, 只在选出唯一胜者后运行一次"},
    "candidate_pool": [
        {"name": "TEMP2_48K_K1", "ckpt": CKPTS[0], "K": 1, "m": 0.0,
         "role": "基线 (应与 v448 盲测逐位一致)"},
        {"name": "TEMP2_48K_K4", "ckpt": CKPTS[0], "K": 4, "m": 0.01},
        {"name": "TEMP2_48K_K8", "ckpt": CKPTS[0], "K": 8, "m": 0.02},
        {"name": "TEMP4_48K_K4", "ckpt": CKPTS[1], "K": 4, "m": 0.01},
        {"name": "ANCHOR_v439_K4", "ckpt": CKPTS[2], "K": 4, "m": 0.01,
         "role": "对照: 看在 v439 上是否同样有效"},
    ],
    "selection_rule": {
        "metric": "DEV 32 局成功率为主, mean_max_cov 为并列次判据, 仍并列取 K 小者",
        "constraint": "测试集在选出唯一胜者前不得运行",
    },
    "decision_rule": {
        "improvement": "胜者 TEST > 19/20 -> IMPROVEMENT_OBSERVED",
        "perfect": "20/20 -> 记为 20/20 观察值, 但必须说明 n=20 的置信区间仍宽",
        "negative": "<= 19/20 -> 诚实阴性, 对外保持 19/20",
    },
    "frozen_hashes": {},
}

os.makedirs(OUT, exist_ok=True)
missing = []
for rel in SCRIPTS + CKPTS:
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        prereg["frozen_hashes"][rel] = sha256(p)
    else:
        prereg["frozen_hashes"][rel] = "MISSING"
        missing.append(rel)
path = os.path.join(OUT, "v449p_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v449p_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v449p_frozen_preregistration.json\n")
print("frozen:", digest, "missing:", missing)
