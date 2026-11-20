"""v478 冻结预注册：闭环伺服示范（数据层新轴）冲 PushT 20/20。

纪律：在 DEV 评测之前锁定一切可锁项。单一自由度 = 闭环教师示范的伺服参数
（gain_hold=1.0 / gain_recover=2.2 / servo_clip=0.35 / settle=12，已固化在
pusht_demos_closeloop120_v2.hdf5 中）；评测侧判据/ckpt 架构/seed 带全部冻结。
TEST 10000–10019 只在 DEV winner 过门槛后运行一次。
"""
import os
import sys
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v478")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# 锁定源文件（在 DEV 之前）
sources = {
    "demo_pool": "results/v478/pusht_demos_closeloop120_v2.hdf5",
    "demo_pool_meta": "results/v478/pusht_demos_closeloop120_v2_meta.json",
    "train_script": "scripts_v454/train_pusht_avtemp.py",
    "eval_script": "scripts_v454/eval_pusht_avtemp.py",
    "act_model": "scripts/act_model.py",
    "common_single": "single_env_rebuild/common_single.py",
    "collect_script": "scripts_v454/v478_collect_closeloop.py",
}
locked = {}
for k, rel in sources.items():
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        raise SystemExit("MISSING SOURCE: " + rel)
    locked[k] = {"path": rel, "sha256": sha256(p)}

prereg = {
    "round": "v478",
    "kind": "PushT closed-loop servo demonstration (data-layer axis) -> 20/20 attempt",
    "single_dof": "teacher demo servo params baked into pool: gain_hold=1.0, "
                  "gain_recover=2.2, servo_clip=0.35, settle=12; n=120 demos, "
                  "seed0=7000. No inference-side intervention.",
    "diagnosis": "teacher demos have ||a[:6]|| mean 1.384 at cov>=0.85 vs 1.270 below; "
                 "open-loop stage2 keeps pushing after entry -> student learns "
                 "'push after entry' -> seed 10005 enters cov .90 then spike pushes out, "
                 "falls .8335, hold resets, 250 steps exhausted.",
    "locked_sources": locked,
    "fixed": {
        "arch": "agentview temporal H=2, 6ch [av_{t-1}, av_t]; ACT+VAE, state_cal3",
        "train_steps": 48000,
        "n_demos": 120,
        "batch": 32,
        "lr": 3e-4,
        "kl_weight": 1e-2,
        "chunk_len": 32,
        "replan_eval": 1,
        "success_predicate": "cov>=0.85 AND dist<=0.025 AND ang<=0.25 AND hold>=10, max_steps=250",
        "state_input": "proprio only (no teacher cube_pos at student eval)",
    },
    "arms": [
        {"tag": "CLOSED_s1111", "ckpt": "results/v478/v478_closeloop_s1111_48k.pt", "seed": 1111},
        {"tag": "CLOSED_s2222", "ckpt": "results/v478/v478_closeloop_s2222_48k.pt", "seed": 2222},
        {"tag": "ANCHOR_v448", "ckpt": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt", "anchor": True},
        {"tag": "ANCHOR_v455", "ckpt": "results/v455/pusht_cam_s2222.pt", "anchor": True},
    ],
    "dev": {
        "seeds": list(range(59600800, 59600832)),
        "selection": "only non-anchor arms eligible; max n_ok, tie -> max mean_max_cov, "
                     "tie -> lower seed; anchors evaluated for gate only",
        "blind_gate": "winner n_ok >= 31 AND winner n_ok > max(anchor_v448, anchor_v455)",
    },
    "test": {
        "seeds": list(range(10000, 10020)),
        "once_only": True,
        "rule": "run ONCE after DEV winner selected & gate passed; no test-set tuning; "
                "no best-of-N; no retrain after TEST; independent recount of success/hold",
    },
    "boundary": "n=20 fixed test set; Wilson 95% CI wide; observed-on-this-set only; "
                "no capability claim; honest negative disclosed if gate fails or TIE.",
}

path = os.path.join(OUT, "v478_frozen_preregistration.json")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(path + ".sha", "w", encoding="utf-8", newline="\n") as f:
    f.write(digest + "\n")
print("FROZEN:", path)
print("PREREG_SHA:", digest)
print("DEV band: 59600800-59600831; TEST: 10000-10019")
