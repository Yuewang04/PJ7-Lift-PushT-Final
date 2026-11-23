#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""老师布置任务逐条自检：文件存在性 + 权威数字复算。

这不是又一份自我陈述：CI 每次 push 都会真实打开证据 JSON、重新数一遍成功局，
任何证据缺失或数字与 README 口径不符都会让本脚本以非零码退出。

用法：
    python 03_代码与复现/scripts_v4xx/verify_task_completion.py

输出：20 项任务的 Markdown 状态表 + 汇总行。
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def load(rel: str) -> dict:
    p = ROOT / rel
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def assertions() -> list[tuple[str, str, object, object]]:
    """(任务编号, 检查说明, 实测值, 期望值)"""
    out: list[tuple[str, str, object, object]] = []

    lift = load("05_关键证据/v456_blind_test.json")["summaries"]
    out += [
        ("T04", "Lift 测试局数", lift["n_episodes"], 20),
        ("T04", "Lift 成功局数", lift["n_success"], 20),
    ]

    pt = load("03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json")
    pt_res = pt["results"]["act_pusht_v448_temp2_48k_h2"]
    out += [
        ("T06", "PushT TEST 局数", pt_res["n_total"], 20),
        ("T06", "PushT TEST 成功局数", pt_res["n_ok"], 19),
    ]
    # v480 数据层方案新带证伪(第七十六轮): winner 28 < 锚 29, 支撑"不消耗TEST"
    v480repl = load("05_关键证据/ext_v480_fresh_band_replication.json")
    out += [
        ("T06", "v480 新带 EDGE_s2222 成功数（证伪）", v480repl["fresh_band"]["EDGE_s2222"]["n_ok"], 28),
        ("T06", "v480 新带 ANCHOR_v448 成功数（对照）", v480repl["fresh_band"]["ANCHOR_v448"]["n_ok"], 29),
    ]

    lift_rand = load("05_关键证据/ext_lift_randinit_200.json")["summaries"]
    out += [
        ("T17", "Lift 随机初态局数", lift_rand["n_episodes"], 200),
        ("T17", "Lift 随机初态成功数", lift_rand["n_success"], 198),
    ]
    pt_rand = load("05_关键证据/ext_pusht_randinit_300.json")
    pt_rescue = load("05_关键证据/ext_pusht_randinit_300_rescued.json")
    out += [
        ("T17", "PushT R=1 原始基线（非恢复版）", pt_rand["n_ok"], 262),
        ("T17", "PushT lift_peg 恢复版（同带机制参考）", pt_rescue["n_success"], 266),
    ]
    for band, expected in (("71300", 98), ("71400", 98)):
        d = load(f"05_关键证据/ext_pusht_dualhorizon_fresh100_union_{band}.json")
        out.append(("T17", f"PushT 全新种子带 {band} 并集成功数", d["n_ok"], expected))

    shape = load("05_关键证据/ext_v482_shape_generality_paired.json")
    out += [
        ("T18", "三形状总局数", shape["totals"]["n"], 270),
        ("T18", "三形状升级后成功数", shape["totals"]["new"], 268),
        ("T18", "cube 成功数", shape["per_shape"]["cube"]["new_total"], 88),
        ("T18", "cylinder 成功数", shape["per_shape"]["cylinder"]["new_total"], 90),
        ("T18", "rect 成功数", shape["per_shape"]["rect"]["new_total"], 90),
    ]

    multi = load("05_关键证据/ext_v483_multi_hard.json")
    by_tag = {g["tag"]: g for g in multi["groups"]}
    for tag, expected in (("row_n2", 60), ("row_n3", 60), ("near_n3", 48), ("row_n2_red1", 0)):
        out.append(("T19", f"干扰组 {tag} 成功数（原始）", by_tag[tag]["n_success"], expected))
    # 第七十四轮 v486：同色组加入视觉消歧后的并列分支，原始 0/60 仍保留在上方断言
    v486 = load("05_关键证据/ext_v486_red_disambig.json")
    out.append(("T19", "同色组 v486 消歧后成功数", v486["result"]["n_success"], 58))

    dual = load("05_关键证据/ext_twoarm_handover_dual30_e2e.json")
    fresh = load("05_关键证据/ext_twoarm_handover_dual30_newband_60100.json")
    out += [
        ("T20", "双臂原带成功数", dual["n_ok"], 30),
        ("T20", "双臂全新带成功数", fresh["n_ok"], 28),
        ("T20", "双臂两批合计", dual["n_ok"] + fresh["n_ok"], 58),
    ]
    return out


# 编号唯一、与 README / 00_任务完成度总览.md 的 20 行表格一一对应。
TASKS = [
    ("T01", "第 11 页", "同一仿真栈同时支持 Lift 与推 T", "done", [
        "04_合规说明/单一环境重做说明.md"]),
    ("T02", "第 11 页", "搭建环境并验证相机、控制、重置", "done", [
        "03_代码与复现/single_env_rebuild/00_smoke_test.py", "05_关键证据/env_check.json"]),
    ("T03", "第 11 页", "采集抓取抬升示范并训练 ACT", "done", [
        "03_代码与复现/scripts/01_collect_demos.py",
        "03_代码与复现/single_env_rebuild/01_collect_pusht_single.py"]),
    ("T04", "第 11 页", "测试 Lift（固定判据、固定 20 初态）", "done", [
        "05_关键证据/v456_blind_test.json"]),
    ("T05", "第 11 页", "比较示范数量 / 执行长度", "done", [
        "05_关键证据/stats_v3.json"]),
    ("T06", "第 11 页", "选做 PushT：训练、测试、成功比例与失败案例", "done", [
        "03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json"]),
    ("T07", "第 11 页", "指标与阈值、保持时长、测试初态事前固定", "done", [
        "05_关键证据/v456_blind_test.json"]),
    ("T08", "第 12 页", "披露 AI 使用环节并解释关键代码", "done", [
        "04_合规说明/AI_USAGE_DISCLOSURE.md", "03_代码与复现/CODE_INDEX.md"]),
    ("T09", "第 12 页", "交付基线 / 改进方案与验证实验，阴性结果照发", "done", [
        "01_课程设计报告/PJ7_FINAL_REPORT_v321.md"]),
    ("T10", "第 12 页", "公平评测：固定划分、测试集零调参、权重来源", "done", [
        "04_合规说明/METADATA_DRIFT_DISCLOSURE.md"]),
    ("T11", "第 12 页", "成功 / 失败案例分析并说明适用条件", "done", [
        "01_课程设计报告/PJ7_第六十九轮探索_多物体干扰的边界与失败机制.md"]),
    ("T12", "第 13 页", "可运行、可追溯的代码与 README", "done", [
        "README.md", "reproduce.sh", "reproduce.bat",
        "assets/delivery_dashboard.png",
        "03_代码与复现/scripts_v4xx/make_delivery_dashboard.py"]),
    ("T13", "第 13 页", "PJ 报告：任务 / 数据 / 方法 / 结果 / 分析 / 说明", "done", [
        "01_课程设计报告/PJ7_课程设计报告_提交版.docx"]),
    ("T14", "第 13 页", "三项说明：成员贡献 / AI 使用 / 引用来源", "partial", [
        "04_合规说明/CONTRIBUTION.md", "04_合规说明/AI_USAGE_DISCLOSURE.md",
        "04_合规说明/REFERENCES_AND_METHODS.md"]),
    ("T15", "第 13 页", "Pre 汇报材料", "done", [
        "02_Pre汇报/PJ7_v3_Pre_答辩版_15p.pptx"]),
    ("T16", "第 13 页", "分组 5 人 / DDL / presentation 周次信息", "partial", [
        "04_合规说明/CONTRIBUTION.md"]),
    ("T17", "老师鼓励拓展①", "随机初态鲁棒性", "done", [
        "05_关键证据/ext_lift_randinit_200.json",
        "05_关键证据/ext_pusht_randinit_300.json",
        "05_关键证据/ext_pusht_dualhorizon_fresh100_union_71300.json",
        "05_关键证据/ext_pusht_dualhorizon_fresh100_union_71400.json"]),
    ("T18", "老师鼓励拓展②", "物体形状迁移", "done", [
        "05_关键证据/ext_v482_shape_generality_paired.json",
        "05_关键证据/ext_v485_shape_incremental.json"]),
    ("T19", "老师鼓励拓展③", "多物体干扰视觉选择", "done", [
        "05_关键证据/ext_v483_multi_hard.json",
        "05_关键证据/ext_v486_red_disambig.json",
        "05_关键证据/ext_v487_v488_near_honest_negative.json"]),
    ("T20", "老师鼓励拓展④", "双臂接力搬运", "done", [
        "05_关键证据/ext_twoarm_handover_dual30_e2e.json",
        "05_关键证据/ext_twoarm_handover_dual30_newband_60100.json"]),
]


def main() -> int:
    errors: list[str] = []
    print("| 编号 | 来源 | 老师布置了什么 | 状态 | 证据文件数 |")
    print("|:--|:--|:--|:--:|:--:|")
    for tid, source, requirement, status, evidence in TASKS:
        missing = [p for p in evidence if not (ROOT / p).is_file()]
        if missing:
            errors.append(f"{tid}: 证据文件缺失 {missing}")
        mark = "✅ 完成" if status == "done" else "⚠️ 待本人填人事信息"
        print(f"| {tid} | {source} | {requirement} | {mark} | "
              f"{len(evidence) - len(missing)}/{len(evidence)} |")

    checks = assertions()
    for tid, label, actual, expected in checks:
        if actual != expected:
            errors.append(f"{tid}: {label} 实测 {actual!r}，README 口径 {expected!r}")

    done = sum(1 for t in TASKS if t[3] == "done")
    print()
    print(f"**汇总：{len(TASKS)} 项中 {done} 项完成、{len(TASKS) - done} 项待人工填写；"
          f"核验 {len(checks)} 个权威数字，缺失/不符 {len(errors)} 项。**")
    if errors:
        print("\n### 失败明细")
        for e in errors:
            print("- " + e)
        return 1
    print("\n所有证据文件存在，所有权威数字与 README 口径一致。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
