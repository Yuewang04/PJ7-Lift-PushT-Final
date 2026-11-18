"""v450p 冻结预注册: PushT 推理侧组合 (检查点平均 / 聚合深度 / 执行端低通)。

不重训, 不改预算与判据。在 DEV 之前写入; 之后不得修改候选池与规则。
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v450p")
SCRIPTS = ["scripts/v450p_eval.py"]
CKPTS = ["results/v448/v448_temp2_48k.pt", "results/v448/v448_temp2_24k.pt",
         "results/v439/v439_act_term120_s48000.pt"]
T2 = CKPTS[0]
T2s = CKPTS[1]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


prereg = {
    "round": "v450p",
    "question": "PushT 的 19/20 是否由末端在成功域边缘抖动造成, 可部署的推理侧组合能否补上最后 1 局",
    "diagnosis": {
        "v448_failure": "10005: max_cov=0.9001 但 final_cov=0.8335, dist=0.0096, ang=0.147 —— "
                        "进过成功域却没连续保持 10 步",
        "v449p_result": "K8 时间聚合把 10005 修好, 却让 10014 倒退 (max_cov=0.8756, final_cov=0.8266), "
                        "净 19/20 不变 -> 单一平滑只是把失败点搬家",
        "hypothesis": "剩余失败是极限环式的末端抖动, 需要同时降低模型偏置 (检查点平均) 与"
                      "执行端高频振荡 (一阶低通), 而不是只做时间聚合",
    },
    "arms": {
        "BASE_K8": "TEMP2_48K, K=8, m=0.02 (上一轮选择, 对照锚点)",
        "ENS_24_48": "TEMP2_48K + TEMP2_24K 动作空间平均 (同 hist=2), K=8",
        "EMA30": "TEMP2_48K, K=8, 执行端一阶低通 beta=0.3",
        "EMA50": "TEMP2_48K, K=8, 执行端一阶低通 beta=0.5",
        "K16": "TEMP2_48K, K=16, m=0.02",
    },
    "deployable": "所有手臂只用本体状态与相机图像; 不读 T 块真值, 不使用环境覆盖率做停止判据",
    "dev_band": {"seeds": list(range(59510000, 59510032)),
                 "note": "新 DEV 带, 与 v448 (59500000-59500031) 及测试集不相交"},
    "blind_bands": {
        "official": {"seeds": list(range(10000, 10020)),
                     "note": "项目固定测试集, 第三次使用, 披露复用"},
        "fresh": {"seeds": list(range(10020, 10040)),
                  "note": "全新留出带, 此前未运行"},
    },
    "selection_rule": "DEV 32 局成功率; 并列取 mean_max_cov 更高者; 仍并列取字典序靠前",
    "decision_rule": {
        "success": "胜者在 official 与 fresh 两个带均 20/20 -> 20/20 达成",
        "partial": "仅一个带 20/20 -> 部分达成, 如实披露, 对外仍按两带较低者报告",
        "negative": "两带均 19/20 -> 诚实阴性, 保持 19/20",
        "boundary": "n=20 x2; capability_claim=False; 同一判据 (cov>=0.85, dist<=0.025, "
                    "ang<=0.25, hold=10), 预算 250 步不变",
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
path = os.path.join(OUT, "v450p_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v450p_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v450p_frozen_preregistration.json\n")
print("frozen:", digest)
print("missing:", missing)
