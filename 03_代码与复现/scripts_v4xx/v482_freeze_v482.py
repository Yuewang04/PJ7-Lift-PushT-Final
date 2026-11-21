"""v482 冻结预注册：示范"到位保持段"（数据层根因修复）冲 PushT 20/20。

诊断：权威池 pusht_demos_term120.hdf5 每条示范在成功瞬间截断，最后一刻动作范数
仍 1.4~1.6（教师还在满推），学生从未见过"到位后如何稳住" -> seed 10005 推到 cov .90
又被推出、hold 归零。

单一自由度：示范池 = term120 前缀（逐位重放一致）+ 12 步保持尾巴
（hold_gain=1.0, hold_back=-0.04, hold_z=0.004, need=12）；架构/超参/steps/seed/判据
与 v448 完全一致。TEST 10000–10019 只在 DEV winner 过门槛后运行一次。

轮次说明：本实验最初误用 v481 编号，但 v481 已被同日 yaw 角度精修实验占用并结案
（PREREG_SHA 9b991aa3…，DEV 带 59600896–59600927）。为彻底避免 DEV 带与编号冲突，
改号为 v482，DEV 带改用 59601000–59601031（服务器全量扫描确认 32 个 seed 全空闲）。
"""
import os
import sys
import json
import hashlib

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
OUT = os.path.join(ROOT, "results/v482")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


sources = {
    "demo_pool": "results/v482/pusht_demos_holdtail120.hdf5",
    "demo_pool_meta": "results/v482/pusht_demos_holdtail120_meta.json",
    "source_pool": "results/v439/pusht_demos_term120.hdf5",
    "train_script": "scripts/v449_train_hist.py",
    "eval_script": "single_env_rebuild/eval_pusht_temporal.py",
    "act_model": "scripts/act_model.py",
    "common_single": "single_env_rebuild/common_single.py",
    "holdtail_gen": "scripts_v454/v482_make_holdtail.py",
}
locked = {}
for k, rel in sources.items():
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        raise SystemExit("MISSING SOURCE: " + rel)
    locked[k] = {"path": rel, "sha256": sha256(p)}

prereg = {
    "round": "v482",
    "kind": "PushT demo hold-tail (data-layer root-cause fix) -> 20/20 attempt",
    "single_dof": "demo pool = term120 prefix (bit-exact replay) + 12-step hold tail "
                  "(hold_gain=1.0, hold_back=-0.04, hold_z=0.004, hold_need=12). "
                  "Architecture / hparams / steps / seeds / success predicate identical to v448.",
    "diagnosis": "term120 demos truncate at first success with ||a[:6]|| still 1.4-1.6 "
                 "(teacher keeps full push); student never saw 'how to hold after entry' "
                 "-> seed 10005 reaches cov .90 then gets pushed out, falls .8335, hold=0.",
    "locked_sources": locked,
    "fixed": {
        "arch": "agentview temporal H=2, 6ch [av_{t-1}, av_t]; ACT+VAE, state base 16",
        "train_steps": 48000,
        "n_demos": 117,
        "batch": 32,
        "lr": 3e-4,
        "kl_weight": 1e-2,
        "chunk_len": 32,
        "replan_eval": 1,
        "success_predicate": "cov>=0.85 AND dist<=0.025 AND ang<=0.25 AND hold>=10, max_steps=250",
        "state_input": "proprio only (no teacher cube_pos at student eval)",
    },
    "arms": [
        {"tag": "HOLD_s1111", "ckpt": "03_act/act_v481_base_n117_seed1111_h2_s48000.pt", "seed": 1111},
        {"tag": "HOLD_s2222", "ckpt": "03_act/act_v481_base_n117_seed2222_h2_s48000.pt", "seed": 2222},
        {"tag": "ANCHOR_v448", "ckpt": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt", "anchor": True},
        {"tag": "ANCHOR_v455", "ckpt": "results/v455/pusht_cam_s2222.pt", "anchor": True},
    ],
    "dev": {
        "seeds": list(range(59601000, 59601032)),
        "selection": "only non-anchor arms eligible; max n_ok, tie -> max mean_max_cov, "
                     "tie -> lower seed; anchors evaluated for gate only",
        "blind_gate": "winner n_ok >= 31 AND winner n_ok > max(anchor_v448, anchor_v455)",
    },
    "test": {
        "seeds": list(range(10000, 10020)),
        "once_only": True,
        "rule": "run ONCE after DEV winner selected & gate passed; no test-set tuning; "
                "no best-of-N; no retrain after blind test",
    },
    "notes": [
        "Round renumbered v481 -> v482: v481 was already consumed by the same-day yaw "
        "refinement experiment (DEV band 59600896-59600927).",
        "DEV band 59601000-59601031 verified free by full-tree scan (1426 used 596xxxxx "
        "seeds, 32-seed run at 59601000 empty).",
        "Hold tail is generated only from seeds in the training-side pool (5000+), never from DEV/TEST.",
        "If gate fails: zero TEST consumed, verdict HONEST_NEGATIVE_ZERO_TEST.",
    ],
    "capability_claim": False,
}

os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, "v482_frozen_preregistration.json")
with open(path, "w") as f:
    json.dump(prereg, f, indent=2, ensure_ascii=False)
digest = sha256(path)
with open(path + ".sha", "w") as f:
    f.write(digest + "\n")
print("PREREG_SHA", digest)
print("DEV", prereg["dev"]["seeds"][0], prereg["dev"]["seeds"][-1])
print("TEST", prereg["test"]["seeds"][0], prereg["test"]["seeds"][-1])
print("arms", [a["tag"] for a in prereg["arms"]])
