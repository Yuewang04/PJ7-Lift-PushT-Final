# -*- coding: utf-8 -*-
"""汇总第六十九轮之二：形状增量重训（v485）在全新带 72600-72629 的三形状配对结果。"""
import json, glob, os, hashlib

HERE = os.path.dirname(__file__)
BASE = os.path.join(HERE, "v485")

out = {
    "experiment": "v485 形状增量重训：cube 示范 50→80 条，在全新带 72600-72629 上配对复验",
    "date": "2026-11-23",
    "question": "v482 在 cube 带 72400 上有 2 局失败（72407/72411），补 30 条 cube 示范能否把 cube 补到满分？会给其他形状带来什么代价？",
    "design": {
        "pool_old": "cube50 + cylinder30 = 80 条（v482 用）",
        "pool_new": "cube50 + cube_extra30 + cylinder30 = 110 条",
        "cube_extra_seeds": "8500-8529（与历史采集 8000-8099 / 9000-9029 不相交）",
        "pool_sha256": "74c8a281592f21e47e8553036bcb7bca01849f850bdcfbba9d227210feb25098",
        "train": "warm-start v482, lr 1e-4, 3000 步, batch 32, CPU, seed 3333",
        "ckpt_sha256": "cf2622c5ccd4b27e0406b32d209bed8881c1f9d5b5ca54f7c0e166cc49a70f8c",
        "eval_band": "72600-72629（全新，未参与任何训练或调参）",
        "protocol": "cube/cylinder 用 gripfb；rect 用 antistall25（stall_wait=25），与历史分形状口径一致",
    },
    "results": {},
}

for tag in ["v482", "v485"]:
    row = {}
    for shape in ["cube", "cylinder", "rect"]:
        p = os.path.join(BASE, f"{tag}_{shape}_72600.json")
        d = json.load(open(p, encoding="utf8"))
        s = d["summaries"]
        row[shape] = {
            "n_success": s["n_success"], "n_episodes": s["n_episodes"],
            "rate": round(s["success_rate"], 4),
            "fail_seeds": [r["seed"] for r in d["rollouts"] if not r["success"]],
            "per_seed": [[r["seed"], bool(r["success"])] for r in d["rollouts"]],
        }
    row["total"] = {"n_success": sum(row[s]["n_success"] for s in ["cube", "cylinder", "rect"]),
                    "n_episodes": 90,
                    "rate": round(sum(row[s]["n_success"] for s in ["cube", "cylinder", "rect"]) / 90, 4)}
    out["results"][tag] = row

# 机制：v485 的 rect 失败长什么样
d = json.load(open(os.path.join(BASE, "v485_rect_72600.json"), encoding="utf8"))
fails = [r for r in d["rollouts"] if not r["success"]]
out["mechanism_rect_fail"] = {
    "n_fail": len(fails),
    "all_max_lift_zero": all(r["max_lift"] < 1e-3 for r in fails),
    "all_gripper_closed_to_limit": all(r["final_gripper_width"] < 2e-3 for r in fails),
    "final_grasp_dist_range": [round(min(r["final_grasp_dist"] for r in fails), 3),
                               round(max(r["final_grasp_dist"] for r in fails), 3)],
    "grip_fb_trigger_step_range": [min(r["grip_fb_trigger_step"] for r in fails),
                                   max(r["grip_fb_trigger_step"] for r in fails)],
    "note": "9 个失败局全部 max_lift=0、夹爪闭合到 0.001、末端最终停在距目标 0.57-0.86 m 处"
            "——即策略在接近阶段就把末端送去了错误位置，抓的是空气，与 v483 三形状混合时 cube 崩掉的签名一致",
    "raw": [{k: r[k] for k in ["seed", "max_lift", "final_gripper_width", "final_grasp_dist",
                               "grip_fb_trigger_step", "anti_stall_steps"]} for r in fails],
}

s = json.dumps(out, ensure_ascii=False, indent=1)
p = os.path.join(HERE, "ext_v485_shape_incremental.json")
open(p, "w", encoding="utf8").write(s)
print("wrote", p, len(s))
print("sha16", hashlib.sha256(s.encode()).hexdigest()[:16])
for tag in ["v482", "v485"]:
    r = out["results"][tag]
    print("%s: cube %d/30  cyl %d/30  rect %d/30  total %d/90 (%.1f%%)" % (
        tag, r["cube"]["n_success"], r["cylinder"]["n_success"],
        r["rect"]["n_success"], r["total"]["n_success"], 100 * r["total"]["rate"]))
