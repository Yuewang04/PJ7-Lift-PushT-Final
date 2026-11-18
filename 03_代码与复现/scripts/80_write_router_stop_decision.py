"""v3.12 路由假设的「停止决策」落盘（零 episode、零确认初态）。

背景：`79` 冻结了最简 kNN 初态路由器，并在 honesty 里前瞻性地写明
「唯一确证证据将是脚本 81 在第六组独立初态上的一次盲测」。但同一份冻结
文件显示 DEV 留一法 15/40，与「永远直接选 OCVC」的 15/40 完全持平——
路由假设在 DEV 上已经被证伪。按本项目一贯口径，不应再消耗一组独立初态
去做一次注定没有增益的盲测。

本脚本不修改任何冻结文件、不评测任何 episode；它只是把「停止」这个决定
连同依据、时间戳与被冻结文件的哈希，追加写成一个独立、可核验的记录。
"""
import datetime
import glob
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")


def load(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


rfrz = load("v312_router_frozen.json")
rdev = load("v312_router_dev.json")
h5 = load("v311_holdout5_formal.json")

loo = int(rfrz["loo_selected"]["n_success"])
direct = int(rdev["conditions"]["OCVC_10_DRBH"]["n_success"])
dev_union = int(rdev["post_hoc_dev_oracle_union"])
k_grid = rfrz["k_grid"]

# 硬断言：路由没有带来任何 DEV 增益，且第六组独立初态从未被消耗。
assert loo == direct, "router LOO beats direct selection -> stop decision invalid"
assert dev_union > loo, "oracle union must leave headroom, else DEV data is broken"
assert rfrz["k"] in k_grid
assert not [f for f in glob.glob(os.path.join(PDIR, "*holdout6*"))], \
    "holdout-6 artifacts already exist -> do not write a stop decision"
assert not [f for f in glob.glob(os.path.join(SDIR, "81*.py"))], \
    "confirmation runner 81 already exists -> do not write a stop decision"
assert len(h5["confirmation_seeds"]) == 20 and h5["honesty"]["negative_results_retained"]

# 同组 8 条件成功集合的并集，直接从逐 seed 结果重算，不手写数字。
seeds = sorted({int(r["seed"]) for c in h5["conditions"].values()
                for r in c["rows"]})
conds = h5["conditions"]


def union(names):
    return {s for s in seeds
            if any(int(r["seed"]) == s and bool(r["success"])
                   for n in names for r in conds[n]["rows"])}


holdout5_union = len(union(list(conds)))
deployable_pair = ["OCVC_10_DRBH", h5["frozen_condition"]["name"]]
deployable_union = len(union(deployable_pair))
assert len(seeds) == 20 and holdout5_union > conds["OCVC_10_DRBH"]["n_success"]
assert deployable_union <= holdout5_union

rec = {
    "version": "v3.12-stop",
    "script": "scripts/80_write_router_stop_decision.py",
    "kind": "append-only decision record; ZERO episodes; ZERO confirmation seeds",
    "written_at": datetime.datetime.now().isoformat(),
    "decision": "STOP — the frozen kNN initial-state router is NOT deployed; "
                "a sixth independent seed block is NOT consumed.",
    "trigger": "pre-registered-style DEV falsification, not a post-hoc test-set result",
    "reason": "DEV leave-one-out of the frozen router equals always selecting "
              "OCVC_10_DRBH, so the routing hypothesis has zero measured gain "
              "before any confirmation episode. Spending another fresh seed "
              "block would be seed shopping, not confirmatory evidence.",
    "evidence": {
        "dev_n": rdev["n"],
        "loo_selected_n_success": loo,
        "loo_success_rate": rfrz["loo_selected"]["success_rate"],
        "direct_ocvc_n_success": direct,
        "dev_gain_over_direct": loo - direct,
        "dev_oracle_union": dev_union,
        "k": rfrz["k"],
        "k_grid": k_grid,
        "loo_by_k": rfrz["loo_by_k"],
        "holdout5_union_all_eight_conditions": holdout5_union,
        "holdout5_union_two_deployable_conditions": deployable_union,
        "holdout5_unsolved_by_any_condition": len(seeds) - holdout5_union,
        "holdout5_frozen_n_success": h5["conditions"][
            h5["frozen_condition"]["name"]]["n_success"],
        "holdout5_ocvc_n_success": h5["conditions"]["OCVC_10_DRBH"]["n_success"],
    },
    "supersedes": "The forward-looking sentence in "
                  "06_pusht/v312_router_frozen.json about a holdout-6 run in "
                  "script 81 is intentionally NOT executed. The frozen file "
                  "itself is left byte-for-byte unchanged.",
    "frozen_file_sha256_16": sha256(os.path.join(PDIR, "v312_router_frozen.json")),
    "router_dev_sha256_16": sha256(os.path.join(PDIR, "v312_router_dev.json")),
    "honesty": {
        "frozen_files_unmodified": True,
        "no_confirmation_episode": True,
        "no_new_seed_block_consumed": True,
        "no_confirmatory_claim": True,
        "negative_result_retained": True,
        "dev_loo_is_exploratory": True,
        "note": "The router and its LOO table remain in the archive as a "
                "credible negative result. Only its planned holdout-6 "
                "confirmation is cancelled, with the reason written down.",
    },
}

out = os.path.join(PDIR, "v312_router_stop_decision.json")
assert not os.path.isfile(out), "STOP decision already written; do not overwrite"
with open(out, "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=2)
print("[router-stop] LOO %d/%d == direct OCVC %d/%d, union %d/%d, k=%s"
      % (loo, rdev["n"], direct, rdev["n"], dev_union, rdev["n"], rfrz["k"]))
print("[router-stop] wrote", out, "| no episode, no new seed block")
