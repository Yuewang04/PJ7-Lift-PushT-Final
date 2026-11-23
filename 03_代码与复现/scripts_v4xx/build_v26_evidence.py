# -*- coding: utf-8 -*-
"""生成第七十一轮（双臂 v26 三档 + 拉回重试）证据 JSON。

输入：v26/oldband_merged.json、v26/newband_merged.json（远端 results/v26_handover/）
输出：ext_handover_v26_dual30.json

对照口径（第六十四轮既有结果，不重跑）：
  v18 单策略      43/60（old 未拆，new 21/30；合计 43/60）
  v25 单策略      51/60（old 27/30，new 24/30）
  A→B 并联        58/60（old 30/30，new 28/30）
"""
import hashlib
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "ext_handover_v26_dual30.json")


def load(tag):
    with open(os.path.join(BASE, "v26", f"{tag}_merged.json"), encoding="utf8") as f:
        return json.load(f)


def summarize(d, tag):
    rows = d["rows"]
    fails = [r["seed"] for r in rows if not r["success"]]
    fail_detail = []
    for r in rows:
        if r["success"]:
            continue
        fail_detail.append(dict(
            seed=r["seed"], stage=r["stage"], stage_err=r.get("stage_err"),
            pullback=r.get("stage_pullback"), retry=r.get("stage_retry"),
            align_ok=r.get("align_ok"), profile=r.get("profile"),
            g1=r.get("g1"), grasp1_att=r.get("grasp1_att"),
        ))
    prof = {}
    for r in rows:
        if r["success"]:
            prof[r["profile"]] = prof.get(r["profile"], 0) + 1
    return dict(
        tag=tag, band=f"{rows[0]['seed']}–{rows[-1]['seed']}",
        n_success=d["n_ok"], n_episodes=d["n_total"],
        rate=round(d["n_ok"] / d["n_total"], 4),
        first_attempt_success=d["near_first_ok"],
        winner_profiles=prof,
        retry_triggered=sum(1 for r in rows if r.get("stage_retry")),
        pullback_executed=sum(1 for r in rows if r.get("stage_pullback")),
        fail_seeds=fails, fail_detail=fail_detail,
        rows=[{k: r.get(k) for k in ("seed", "success", "stage", "stage_err", "profile",
                                     "stage_retry", "stage_pullback", "align_ok", "g1")}
              for r in rows],
    )


def main():
    old = summarize(load("oldband"), "oldband")
    new = summarize(load("newband"), "newband")
    doc = dict(
        experiment="双臂接力 v26：三档抓取点（near 0.025 / mid 0.032 / far 0.040）+ stage_err>0.10 拉回重试",
        date="2026-11-23",
        question="让单策略自己按臂1 可达性在 near/mid/far 三档间选择，能否把首尝试率与总分推过 A→B 并联的 58/60？",
        protocol="v26 = v25 + 第三档 mid(off=0.032) + 暂存点 stage_err>0.10 时拉回重试；每条带 30 局，"
                 "逐 seed 顺序尝试 near→mid→far，成功即停",
        ckpt="无（脚本控制器，不涉及学习权重）",
        baseline_reference=dict(
            note="以下为第六十四轮既有结果，本轮未重跑",
            v18_single="43/60（旧带未拆分，新带 21/30）",
            v25_single="51/60（旧带 27/30、新带 24/30）",
            dual_AB="58/60（旧带 30/30、新带 28/30）",
        ),
        results=dict(oldband=old, newband=new,
                     total=dict(n_success=old["n_success"] + new["n_success"],
                                n_episodes=60,
                                rate=round((old["n_success"] + new["n_success"]) / 60, 4),
                                first_attempt=old["first_attempt_success"] + new["first_attempt_success"])),
        verdict=dict(
            adopted=False,
            reason="53/60 低于 A→B 并联 58/60；首尝试 36/60 低于 v25 的 43/60-44/60 区间（旧 22、新 21）",
            mid_profile_gain="新带 6 局由 near 失败转 mid 成功，mid 档本身有效",
            pullback_harm="stage_err>0.10 触发 27 次（旧 11 / 新 16），多数落在原本能成功的局上，"
                          "导致 near 首尝试成功从 21–22/30 掉到 18/30，并新增 60109、60121 两局失败",
            geometric_limit="60122 stage_err=0.9319 m 属臂1 几何不可达，任何档位参数无法修复",
        ),
    )
    s = json.dumps(doc, ensure_ascii=False, indent=1)
    with open(OUT, "w", encoding="utf8") as f:
        f.write(s)
    print("wrote", OUT, len(s), "chars")
    print("sha16", hashlib.sha256(s.encode()).hexdigest()[:16])
    print("old", old["n_success"], "/", old["n_episodes"], "new", new["n_success"], "/", new["n_episodes"])
    print("fail old", old["fail_seeds"], "new", new["fail_seeds"])


if __name__ == "__main__":
    main()
