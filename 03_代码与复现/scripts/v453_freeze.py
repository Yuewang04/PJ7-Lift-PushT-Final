"""v453 冻结预注册: cal4 假设的最终裁决 —— 100 局扩带配对检验。

v452 结果: 40 局主带上 cal4 39/40 vs cal3 原生 35/40, 配对 4-0, 但精确二项
双侧 p=0.125 未达 0.05 (n=40 下 4-0 的最小可达 p 即 0.125)。方向与机制预测
一致 (收益集中在目标点误差 0.3-1cm 的临界局; 官方带 2-0 修复 9003/9010)。

v452 预注册已写明: "若未来扩大留出带, 预期配对功效足以区分 —— 留作开放方向"。
本轮按此执行最终裁决, 并附带防 p-hacking 终结条款: **无论结果如何, cal4 线
在本轮后终结, 不再以任何理由继续扩带**。

样本量依据: v452 主带 discordant 率约 4/40=10%; 100 局期望 discordant n=10,
若 10-0 则 p=0.002, 9-1 则 p=0.02, 8-2 则 p=0.109 —— 达到显著需要
discordant>=9 且 cal4 侧失败 <=1, 与观察到的方向偏斜相符才可能触发。
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v453")
SCRIPTS = ["scripts/v451_cal4.py", "scripts/v451_eval.py",
           "scripts/v450_cal2.py", "scripts/v450_eval.py",
           "scripts/finalize_v452.py"]
DATA = ["results/v452/v452_final_verdict.json",
        "04_eval/v452_primary.json",
        "04_eval/v452_anchor_cal3_prim.json"]
CKPTS = [
    "03_act/act_v451_cal4_n50_seed4444_s4000.pt",
    "03_act/act_v450_cal3_n50_seed1111_s4000.pt",
]
ARMS = {
    "cal4_s4444": {"ckpt": CKPTS[0], "evaluator": "scripts/v451_eval.py (tracker=cal4, 原生)"},
    "cal3_native_s1111": {"ckpt": CKPTS[1], "evaluator": "scripts/v450_eval.py (tracker=cal3, 原生)"},
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


prereg = {
    "round": "v453",
    "question": "v452 的 4-0 方向一致是否为真实效应: 100 局扩带能否达到配对显著性",
    "v452_result": {
        "primary_band": [9300, 9339],
        "cal4_s4444": "39/40", "cal3_native": "35/40",
        "discordant": "4 win / 0 lose",
        "exact_binomial_two_sided_p": 0.125,
        "verdict": "NEGATIVE (n=40 功效不足)",
        "secondary_note": "官方带 cal4 20/20 vs cal3 18/20, 2-0, 修好 9003/9010 零倒退",
    },
    "arms": ARMS,
    "primary_band": {"seeds": list(range(9400, 9500)),
                     "note": "全新留出带 100 局, 任何轮次均未运行; 本轮唯一主判定依据"},
    "selection_rule": "无需选臂: 两臂 ckpt 与 v452 完全相同且已冻结; "
                      "各臂必须用各自原生管线评测 (cal4->v451_eval, cal3->v450_eval), "
                      "禁止跨特征运行 (v452 方法错误教训)",
    "decision_rule": {
        "authority": "扩带上 cal4 总成功率严格高于 cal3 且配对 win>lose 且 "
                     "精确二项双侧 p<0.05 -> cal4 成为权威 Lift ckpt; "
                     "对外成绩更新为其官方带既有记录 20/20 (引用 v452_secondary.json, "
                     "不新增测试集运行), 并披露官方带使用历史 (v450 盲测/v451 复核/"
                     "v452 机制核对/v453 引用)",
        "negative_final": "否则 cal4 线终结: 对外永久保持 v450 18/20, "
                          "不再以任何理由扩大样本量重试 (防 p-hacking)",
        "boundary": "n=100 (primary); capability_claim=False; 无 test-set 调参; "
                    "判定只依据扩带, 官方带不参与",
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
path = os.path.join(OUT, "v453_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v453_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v453_frozen_preregistration.json\n")
print("frozen:", digest, "missing:", missing)
