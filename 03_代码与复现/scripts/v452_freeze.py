"""v452 冻结预注册: 标定机制的直接检验 (cal4 vs cal3), DEV 无法区分后的定向实验。

v451 结果: 新 DEV 带 9180-9211 上 cal4_s4444 与 cal3 锚点 **都是 30/32, 失败集完全相同**
({9195, 9211}), 配对检验 p=1.0 —— 该带宽下两者不可区分, 按 v451 规则不能宣称改进。

但机制诊断给出可检验的预测: v450 之前失败的 9003/9010 的 2.2cm/1.67cm 误差是**原始标定**
下的残差; cal3 把它降到 ~0.66cm, cal4 再降到 0.227cm (p90 0.374cm)。若这两局是标定驱动,
cal4 应在同两局上转正, 且不应带来净倒退。

因此本轮把假设写死为: cal4 相对 cal3 的成功率提升只出现在「目标点误差处于 0.3-1cm 的
临界局」, 需要更大的留出带才能测出。
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v452")
SCRIPTS = ["scripts/v451_cal4.py", "scripts/v451_eval.py", "scripts/v451_calib_fit.py"]
DATA = ["results/v451/v451_cal_fit.json", "04_eval/v451_dev_screen.json"]
CKPTS = [
    "03_act/act_v451_cal4_n50_seed4444_s4000.pt",
    "03_act/act_v450_cal3_n50_seed1111_s4000.pt",
    "03_act/act_call_n50_seed1111.pt",
]
ARMS = {
    "cal4_s4444": CKPTS[0],
    "ANCHOR_cal3_s1111": CKPTS[1],
    "ANCHOR_v3c_s1111": CKPTS[2],
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


prereg = {
    "round": "v452",
    "question": "标定误差从 0.66cm 降到 0.23cm 是否带来可测的成功率提升 (v451 DEV 无法区分)",
    "v451_dev_result": {
        "band": [9180, 9211],
        "cal4_s4444": "30/32", "cal3_anchor": "30/32",
        "identical_failure_set": [9195, 9211],
        "paired_p": 1.0,
        "conclusion": "该带宽下不可区分; 按 v451 冻结规则不得宣称改进",
    },
    "mechanism_prediction": {
        "target_error": {"raw": "3.41cm (均值, v449 诊断)", "cal3": "0.66cm (CV)",
                         "cal4": "0.227cm (CV), p90 0.374cm"},
        "prediction": "cal4 的收益只出现在目标点误差处于 0.3-1cm 的临界局, 因此需要 40 局留出带; "
                      "若官方带 9003/9010 是标定驱动, cal4 应在同两局转正且净不倒退",
    },
    "arms": ARMS,
    "primary_band": {"seeds": list(range(9300, 9340)),
                     "note": "全新留出带 40 局, 任何轮次均未运行; 本轮唯一主判定依据"},
    "secondary_band": {"seeds": list(range(9000, 9020)),
                       "note": "项目固定测试集, 第三次使用; 仅作可比性与机制核对, 不参与选臂"},
    "selection_rule": "无需选臂: cal4 侧唯一代表为 v451 DEV 中最好的 cal4_s4444 (30/32), "
                      "另两臂为固定锚点; 三个 ckpt 在运行前全部冻结",
    "decision_rule": {
        "strong": "primary 成功率 >= 0.95 且相对 cal3 配对精确检验 p<0.05 -> STRONG",
        "improvement": "primary 严格优于 cal3 且配对 p<0.05 -> IMPROVEMENT",
        "negative": "否则诚实阴性, 对外保持 18/20, 并记录 cal4 在带宽内不可分辨",
        "boundary": "n=40 (primary) / 20 (secondary); capability_claim=False; 无 test-set 调参",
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
path = os.path.join(OUT, "v452_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v452_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v452_frozen_preregistration.json\n")
print("frozen:", digest, "missing:", missing)
