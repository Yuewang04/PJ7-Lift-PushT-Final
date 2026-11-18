#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v453p freeze: hold-segment demos as the single DOF.

v448 19/20, only failure seed 10005: max_cov 0.9001 (entered region) but
final_cov 0.8335 (could not hold).  Root cause candidate: the success-
terminated demo distribution never contains "how to stay in the region" --
and the scripted teacher's stage-2 push overshoots the target (PUSH_AHEAD
0.120), so the tail of every demo is 'still pushing hard at arrival'.
v442 (decay-to-zero brake) and v443 (uniform scaling) are action-mapping
axes and were negative; this round changes the DATA axis instead.

Single DOF: TERM120 pool -> HOLD150 pool (same 120 seeds, prefix asserted
byte-identical, +30 privileged contact-follow hold steps per demo).
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v453p")
SE = os.path.join(ROOT, "single_env_rebuild")
SCRIPTS = ["single_env_rebuild/collect_pusht_hold.py",
           "single_env_rebuild/v453p_prefix_check.py",
           "single_env_rebuild/train_pusht_temporal.py",
           "single_env_rebuild/eval_pusht_temporal.py",
           "single_env_rebuild/v448_dev_parallel.py",
           "single_env_rebuild/pusht_policy.py",
           "single_env_rebuild/common_single.py"]
DATA = ["results/v439/pusht_demos_term120.hdf5",
        "results/v453p/v453p_prefix_check.json"]
CKPTS = ["results/v448/v448_temp2_48k.pt"]
POOL_HOLD = "results/v453p/pusht_demos_hold150.hdf5"
ARMS = {
    "ANCHOR": {"ckpt": "results/v448/v448_temp2_48k.pt",
               "note": "v448 winner, reused, no retrain", "history": 2},
    "HOLD2_24K": {"ckpt": "results/v453p/v453p_hold2_24k.pt",
                  "n": 120, "steps": 24000, "history": 2},
    "HOLD2_48K": {"ckpt": "results/v453p/v453p_hold2_48k.pt",
                  "n": 120, "steps": 48000, "history": 2},
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


prereg = {
    "round": "v453p",
    "question": "保持段示范 (示范分布含『如何在成功域内保持』) 能否修掉 "
                "v448 的 10005 型失败 (进过成功域但 hold 不足)",
    "diagnosis": {
        "v448_only_failure": "seed 10005: max_cov 0.9001, final_cov 0.8335",
        "demo_tail_mechanism": "成功即终止示范从未展示保持行为; 教师 stage2 "
                               "PUSH_AHEAD=0.120 越过 target, 示范末段是到位仍猛推",
        "prior_negatives_not_covering": "v442 动作归零 / v443 全局缩放 / v449p "
                                        "K 聚合 / v450p EMA 均为动作映射或推理轴, "
                                        "不改变示范分布; 本轮为数据轴",
    },
    "single_dof": "TERM120 -> HOLD150: 同 120 seed, 前缀逐字节一致 (prefix check), "
                  "每条追加 30 步特权 contact-follow 保持段 (GAIN_HOLD=1.0, eef "
                  "跟随 stage1 push 位姿, 不加净推力); 学生只见观测",
    "arms": ARMS,
    "fixed": {"batch": 32, "lr": 0.0003, "kl_weight": 0.01, "seed": 1111,
              "chunk_len": 32, "cam_size": 84, "max_steps": 250},
    "dev_band": {"seeds": list(range(59600000, 59600032)),
                 "note": "全新 DEV 带, 与所有历史带不相交"},
    "selection_rule": "HOLD2_24K 与 HOLD2_48K 中 DEV n_ok 最高者进入盲测; "
                      "须同时严格高于 ANCHOR 在同带的 n_ok 才可盲测, 否则阴性",
    "decision_rule": {
        "improvement": "盲测 TEST 10000-10019 n_ok > 19 (即 20/20) 且独立复核 "
                       "逐 seed 一致 -> IMPROVEMENT, append-only 集成",
        "negative": "否则诚实阴性, 对外保持 v448 19/20; 保持段轴在本配置内终结, "
                    "不再以任何理由重试",
        "boundary": "TEST 只盲测一次; capability_claim=False; 无 test-set 调参",
    },
    "frozen_hashes": {},
}

os.makedirs(OUT, exist_ok=True)
missing = []
for rel in SCRIPTS + DATA + CKPTS + [POOL_HOLD]:
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        prereg["frozen_hashes"][rel] = sha256(p)
    else:
        prereg["frozen_hashes"][rel] = "MISSING"
        missing.append(rel)
path = os.path.join(OUT, "v453p_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(os.path.join(OUT, "v453p_frozen_preregistration_SHA256.txt"), "w") as f:
    f.write(digest + "  v453p_frozen_preregistration.json\n")
print("frozen:", digest, "missing:", missing)
