"""v449 (Lift) 冻结预注册: 在 DEV 上选臂, 测试集只盲测一次。

写入 results/v449/v449_frozen_preregistration.json 与其 sha256。
一旦写入, 后续选择规则/候选池/DEV band 不得修改; 任何改动都必须新开一轮 (v450)。
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v449")
SCRIPTS = ["scripts/v449_common_ext.py", "scripts/v449_train_hist.py",
           "scripts/v449_eval_parallel.py"]
CKPTS = ["03_act/act_call_n50_seed1111.pt", "03_act/act_call_n50_seed2222.pt",
         "03_act/act_call_n50_seed3333.pt", "03_act/act_v3d_n50_seed1111.pt",
         "03_act/act_v3d_n50_seed2222.pt", "03_act/act_v3d_n50_seed3333.pt",
         "03_act/act_call_n50_seed1111_ia.pt", "03_act/act_call_n50_seed2222_ia.pt",
         "03_act/act_call_n50_seed3333_ia.pt",
         "03_act/act_cac_CACS_n50_seed1111.pt", "03_act/act_cac_CACS_n50_seed2222.pt",
         "03_act/act_cac_CACS_n50_seed3333.pt"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


prereg = {
    "round": "v449",
    "env": "robosuite 1.5.2 + MuJoCo, Lift, agentview 84x84, 与必做主实验同一套栈",
    "baseline": {
        "name": "v3-c (call) n50 seed1111, replan=1",
        "test_success": "16/20",
        "source": "04_eval/eval_v3_multiseed.json",
    },
    "hypotheses": [
        {"id": "H1", "text": "锁存一旦抓取失败会永久冻结错误目标, 使末端跑偏",
         "status": "已在 v449_ab_test20 中证伪: call2(解锁+连续3帧确认) 与 v3-c 逐位相同 16/20, "
                   "失败 seed 全程未触发锁存, 实际失败模式是抓取时夹空 (gw->0.001, max_lift=0)"},
        {"id": "H2", "text": "两帧 RGB 历史 (hist2) 相对同通道数占位对照 (hist0) 提升接近精度",
         "test": "同 seed/步数/数据下 hist2 vs hist0 在 DEV 上的成功率差"},
        {"id": "H3", "text": "种子方差 (call 16/1/0, vis3d 5/19/5) 是主要不确定性来源, "
                             "在独立 DEV 上选臂可选出稳定优于 16/20 的策略",
         "test": "DEV 选出的臂在固定测试集上的成功率"},
    ],
    "dev_band": {"seeds": list(range(9100, 9132)), "note": "与 TEST 9000-9019 不相交, "
                                                          "此前从未用于任何 Lift 评测"},
    "test_band": {"seeds": list(range(9000, 9020)), "note": "项目固定测试集, 本轮只在最后盲测一次"},
    "candidate_pool": {
        "existing": CKPTS,
        "planned_new": [
            "act_v449_call_n50_seed{1111,2222,3333,4444}_h2_s4000  (hist2)",
            "act_v449_call_n50_seed1111_h0_s4000                     (占位对照)",
            "act_v449_call_n50_seed{1111,2222,3333}_h2_s8000          (步数扩展)",
        ],
    },
    "selection_rule": {
        "metric": "DEV 32 局成功率 (n_success) 为主, mean_max_lift 为并列时的次判据",
        "constraint": "只允许在 DEV 上排名; 测试集在选出唯一胜者前不得运行",
        "tie": "n_success 相同则取 mean_max_lift 更高者; 仍相同取 ckpt 字典序靠前者",
    },
    "decision_rule": {
        "improvement": "胜者在 TEST 上 > 16/20 记为 IMPROVEMENT_OBSERVED",
        "strong": ">= 18/20 且 DEV/TEST 排名一致则记为 ROBUST_IMPROVEMENT",
        "negative": "<= 16/20 记为 NO_IMPROVEMENT (诚实阴性), 保留 16/20 为对外成绩",
        "boundary": "n=20 的固定测试集, 置信区间宽, 不作总体能力宣称; 不做 test-set 调参",
    },
    "frozen_hashes": {},
}

os.makedirs(OUT, exist_ok=True)
for rel in SCRIPTS:
    prereg["frozen_hashes"][rel] = sha256(os.path.join(ROOT, rel))
for rel in CKPTS:
    p = os.path.join(ROOT, rel)
    prereg["frozen_hashes"][rel] = sha256(p) if os.path.exists(p) else "MISSING"

path = os.path.join(OUT, "v449_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v449_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v449_frozen_preregistration.json\n")
print("frozen:", digest)
print("candidates:", len(CKPTS), "scripts:", len(SCRIPTS))
