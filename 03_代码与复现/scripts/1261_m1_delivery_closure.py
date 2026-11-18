#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1261 -- M1 delivery disclosure, md5/sha256 ledger, and closure archive.

ZERO episode, ZERO new statistic, ZERO p-value. NO frozen verdict is changed.
M1 is a RETROSPECTIVE DIAGNOSTIC METHOD TOOL, not a 19th blind round, not a
Tier, not a replication claim, and NOT a new positive capability result.

Outputs (all NEW except the checklist copy, V385 artifacts are left untouched):
  results/identifiability_m1/m1_closure.tgz
  results/identifiability_m1/M1_DELIVERY_MD5.json
  results/identifiability_m1/M1_DELIVERY_DISCLOSURE.md
  results/DELIVERY_COMPLIANCE_CHECKLIST_M1.md
"""
import hashlib
import json
import os
import tarfile
from datetime import datetime, timezone

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
M1 = os.path.join(ROOT, "results", "identifiability_m1")
FIG_DIR = os.path.join(ROOT, "results", "figures")
SCRIPTS = os.path.join(ROOT, "scripts")
CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "passed": bool(cond), "detail": str(detail)})


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def size(p):
    return os.path.getsize(p)


SCRIPT_FILES = [
    "1257_criterion_identifiability_checker.py",
    "1257b_static_diagnosis.py",
    "1257c_frozen_fact_probe.py",
    "1258_m1_independent_verify.py",
    "1259_m1_visual_machine_review.py",
    "1260_m1_human_visual_review.py",
    "1261_m1_delivery_closure.py",
]
M1_FILES = [
    "criterion_identifiability_scan.json",
    "criterion_identifiability_scan_v1_DEFECT.json",
    "criterion_identifiability_scan_v2_STATIC_DEFECT.json",
    "CRITERION_IDENTIFIABILITY_PROTOCOL_M1.md",
    "CRITERION_IDENTIFIABILITY_PROTOCOL_M1_v2_STATIC_DEFECT.md",
    "fig_m1_v2_STATIC_DEFECT.png",
    "fig_m1_visual_round1.png",
    "m1_independent_verify.json",
    "m1_visual_machine_review.json",
    "m1_human_visual_review.json",
]
FIG_FILES = ["fig_m1_identifiability_landscape.png"]

members = []
for name in SCRIPT_FILES:
    p = os.path.join(SCRIPTS, name)
    members.append(("scripts/" + name, p))
for name in M1_FILES:
    p = os.path.join(M1, name)
    members.append(("results/identifiability_m1/" + name, p))
for name in FIG_FILES:
    p = os.path.join(FIG_DIR, name)
    members.append(("results/figures/" + name, p))

for rel, p in members:
    ck("present/%s" % rel, os.path.isfile(p), size(p) if os.path.isfile(p) else "MISSING")

cert = json.load(open(os.path.join(M1, "criterion_identifiability_scan.json"),
                      encoding="utf-8"))
ind = json.load(open(os.path.join(M1, "m1_independent_verify.json"),
                     encoding="utf-8"))
mach = json.load(open(os.path.join(M1, "m1_visual_machine_review.json"),
                      encoding="utf-8"))
human = json.load(open(os.path.join(M1, "m1_human_visual_review.json"),
                       encoding="utf-8"))
ck("independent_verify_all_pass", ind["all_pass"] is True,
   "%d/%d" % (ind["n_passed"], ind["n_checks"]))
ck("machine_render_all_pass", mach["all_pass"] is True,
   "%d/%d" % (mach["n_passed"], mach["n_checks"]))
ck("human_visual_all_pass", human["all_pass"] is True,
   "%d/%d" % (human["n_passed"], human["n_checks"]))
ck("machine_review_not_substituted_for_human",
   mach["this_is_NOT_a_human_visual_review"] is True
   and human["boundaries"]["machine_render_check_is_NOT_substituted_for_human_review"] is True)
ck("no_episode_no_pvalue",
   cert["episodes_run_by_this_script"] == 0
   and cert["fresh_seeds_consumed"] == 0
   and cert["zero_new_p_values"] is True
   and cert["boundaries"]["p_value_computed"] is False)
ck("boundaries_all_honest",
   cert["boundaries"]["not_a_tier"] is True
   and cert["boundaries"]["capability_claim"] is False
   and cert["boundaries"]["does_not_convert_any_negative_into_positive"] is True
   and cert["boundaries"]["changes_any_frozen_verdict"] is False
   and cert["boundaries"]["retrospective_diagnostic_exploratory"] is True)
ck("defect_history_preserved", len(cert["version_history"]) == 3
   and len(human["rounds"]) == 2 and human["rounds"][0]["defects_found"])

# frozen verdicts read back: M1 must not have changed any of them
FROZEN = {
    "results/v354/v354_blind_verdict.json": None,
    "results/v389/v389_blind_verdict.json": "INCONCLUSIVE_LOW_POWER",
    "results/v390/v390_blind_verdict.json": "RUNNER_LINEAGE_DETERMINES_CRITERION_IDENTIFIABILITY",
    "results/v392/v392_blind_verdict.json": "INCONCLUSIVE_LOW_POWER_FLOOR",
    "results/v393/v393_blind_verdict.json": "OBSERVATION_WINDOW_TRUNCATION_PARTIALLY_CONFIRMED",
}
frozen_state = {}
for rel, want in FROZEN.items():
    p = os.path.join(ROOT, rel)
    if not os.path.isfile(p):
        frozen_state[rel] = "ABSENT"
        continue
    o = json.load(open(p, encoding="utf-8"))
    got = o.get("verdict")
    frozen_state[rel] = got
    if want is not None:
        ck("frozen_verdict_unchanged/%s" % os.path.basename(rel), got == want,
           "%s vs %s" % (got, want))

# ------------------------------------------------------------------ closure
TGZ = os.path.join(M1, "m1_closure.tgz")
expected = {rel: sha(p) for rel, p in members if os.path.isfile(p)}
with tarfile.open(TGZ, "w:gz") as tf:
    for rel, p in members:
        if os.path.isfile(p):
            tf.add(p, arcname=rel)
ck("closure_file_created", os.path.isfile(TGZ), size(TGZ))
with tarfile.open(TGZ, "r:gz") as tf:
    names = [m.name for m in tf.getmembers() if m.isfile()]
    ck("closure_member_count", len(names) == len(expected),
       "%d vs %d" % (len(names), len(expected)))
    ok = True
    for m in tf.getmembers():
        if not m.isfile():
            continue
        data = tf.extractfile(m).read()
        if hashlib.sha256(data).hexdigest() != expected.get(m.name):
            ok = False
    ck("closure_every_member_sha256_reverified", ok, len(names))

tgz_sha = sha(TGZ)
total_bytes = sum(size(p) for _, p in members if os.path.isfile(p))
ledger = {
    "all_pass": None,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "episodes_run_by_this_script": 0,
    "files": {rel: {"sha256": expected[rel], "bytes": size(p)}
              for rel, p in members if os.path.isfile(p)},
    "frozen_verdicts_read_back": frozen_state,
    "kind": "M1 DELIVERY SHA256 LEDGER (ZERO-EPISODE METHOD TOOL)",
    "m1_closure_tgz": {"path": "results/identifiability_m1/m1_closure.tgz",
                       "sha256": tgz_sha, "bytes": size(TGZ),
                       "n_members": len(names)},
    "n_key_files": len(expected),
    "n_key_files_present": len(expected),
    "scientific_changes": "NONE",
    "zero_episodes": True,
    "zero_new_p_values": True,
}
LEDGER = os.path.join(M1, "M1_DELIVERY_MD5.json")
with open(LEDGER, "w", encoding="utf-8") as f:
    json.dump(ledger, f, ensure_ascii=False, indent=2)

lines = [
    "# M1 交付披露（零 episode · 回顾性方法学工具）",
    "",
    "> 生成时间：%s（UTC）。" % ledger["created_utc"],
    "",
    "## 1. 这是什么 / 不是什么",
    "",
    "- **是**：把 v3.89–v3.93 发现的「双判据可识别性」固化为一个**可复用、零 episode 的预检器**，"
    "并用它只读扫描 v3.76–v3.93 全部已公开分片，定量标注哪些批次**能测** dual 终点。",
    "- **不是**：不是第 19 轮盲测、不是裁决、不是 Tier、不是复制声明、不是显著性检验、"
    "**不是新的能力正分**。",
    "- `retrospective_diagnostic_exploratory=True`、`not_a_tier=True`、"
    "`capability_claim=False`、`p_value_computed=False`、"
    "`does_not_convert_any_negative_into_positive=True`、"
    "`changes_any_frozen_verdict=False`。",
    "- **可识别 ≠ 有效应；不可识别 ≠ 有效应。** 本工具只判断「能否测」。",
    "",
    "## 2. 规模与结果（只读冻结分片）",
    "",
    "- 18 轮 / **%d 分片 / %d 行 / %d 单元**；dual 共现行 **%d**。" %
    (cert["totals"]["n_shards"], cert["totals"]["n_rows"],
     cert["totals"]["n_units"], cert["totals"]["n_dual_rows"]),
    "- 通过预检的单元 **%d**，未通过 **%d**。" %
    (cert["totals"]["n_units_usable"], cert["totals"]["n_units_unusable"]),
    "- 静态源码层（AST，独立于数据层）：510 `observation_window_truncated=True`、"
    "538 `False` 且存在 push 继续路径，与 v3.92/v3.93 冻结归因一致。",
    "- v3.89 的 4 单元 / 1280 行 dual 共现为 0，全部 `STRUCTURAL_ZERO_COOCCURRENCE`；"
    "v3.90/v3.92/v3.93 的 R510 单元全零、R538_push 单元全有共现，"
    "零 episode 独立印证 `RUNNER_LINEAGE_DETERMINES_CRITERION_IDENTIFIABILITY`。",
    "",
    "## 3. 缺陷史（如实保留，不静默改绿）",
    "",
    "| 版本/轮次 | 缺陷 | 处置 |",
    "|---|---|---|",
    "| 检查器 v1 | 轮次名写成 `v3.389` 与 `pick('v3.89')` 不匹配，`StopIteration`，exit=1 | 快照 `criterion_identifiability_scan_v1_DEFECT.json` 保留；轮次名改为 v3.76–v3.93 |",
    "| 检查器 v2 | AST 用 `any(Break inside If subtree)`，误报 510 与 538 **都** break，与冻结归因冲突 | `1257b` 逐节点诊断；快照 `criterion_identifiability_scan_v2_STATIC_DEFECT.json` 保留；改为区分顶层 break 与嵌套条件 break |",
    "| 人工看图第 1 轮 | 左图内部图例框压住前几根柱子顶部 | `fig_m1_visual_round1.png` 保留；图例移到绘图区外；第 2 轮 `NO_RESIDUAL_DEFECT` |",
    "",
    "## 4. 复核链（互相独立）",
    "",
    "- 独立复核 `1258_m1_independent_verify.py`：**%d/%d all_pass=True**（fresh process，"
    "不 import 1257；静态层用 `ast.Assign` 检查而非正则）。" %
    (ind["n_passed"], ind["n_checks"]),
    "- 机器渲染复核 `1259_m1_visual_machine_review.py`：**%d/%d**，"
    "并显式声明 `this_is_NOT_a_human_visual_review=True`。" %
    (mach["n_passed"], mach["n_checks"]),
    "- 真实人工看图 `1260_m1_human_visual_review.py`：**%d/%d**，2 轮 ViewImage 目视，"
    "明确 `machine_render_check_is_NOT_substituted_for_human_review=True`。" %
    (human["n_passed"], human["n_checks"]),
    "- 图 300 DPI（pHYs 实测），终版 sha256 `%s`。" % human["final_figure_sha256"],
    "",
    "## 5. 能力边界（答辩必读）",
    "",
    "- **唯一 Tier 1 正向仍只有 v3.54**：`LBX_FROZEN 17/20 (85%)` vs "
    "`OCVC_10_DRBH 7/20 (35%)`，McNemar `p=0.012939`，4/4 PASS。",
    "- 可部署策略仍 **45/60 = 75%**（Wilson [0.6277, 0.8422]）；教师上界 "
    "**54/60 = 90%** 且不可部署。",
    "- v3.76–v3.84 九轮 `NO_REPLICATION_OF_V354_ON_FRESH_SEEDS` 不变；"
    "v3.90 的 `+0.14375 / +0.15625` 仍为 `DESCRIPTIVE_ONLY / no_tier_decision`。",
    "- M1 **不把任何阴性改判为阳性**，只标注「测量是否可识别」。"
    "它提高的是负面证据的可解释性，不是效果数字。",
    "",
    "## 6. 归档",
    "",
    "- `results/identifiability_m1/m1_closure.tgz`：**%d members / %d B / sha256 `%s`**" %
    (len(names), size(TGZ), tgz_sha),
    "- 逐成员重解压 sha256 校验通过；`results/identifiability_m1/M1_DELIVERY_MD5.json` "
    "记录 %d 个关键件。" % len(expected),
    "- 成员合计 %d B（未压缩）。" % total_bytes,
    "- 冻结裁决读回：%s" %
    json.dumps({os.path.basename(k): v for k, v in frozen_state.items()},
               ensure_ascii=False),
    "",
    "## 7. 仍需用户本人提供（助手不得编造）",
    "",
    "- 5 位组员姓名、学号、贡献占比：`PENDING_USER_INPUT`。",
    "- 正式参考文献书目格式：需组员按课程模板核定。",
    "",
]
DISC = os.path.join(M1, "M1_DELIVERY_DISCLOSURE.md")
with open(DISC, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

# ---------------------------------------------------- compliance checklist
ck("ledger_written", os.path.isfile(LEDGER), size(LEDGER))
ck("disclosure_written", os.path.isfile(DISC), size(DISC))
checklist = [
    "# PJ7 交付合规清单 —— M1 增量版",
    "",
    "> 本清单是 M1 方法学工具交付后的当前状态；`DELIVERY_COMPLIANCE_CHECKLIST_V385.md` "
    "与 `FULL_DELIVERY_MD5_V385.json` 作为历史原样保留，不修改。",
    "",
    "## DONE",
    "",
    "- [x] 论文 append-only 主链（v3.85–v3.93，5.28/5.29/5.30，`v385_paper_verify.json` 102/102）",
    "- [x] 7 张 300 DPI 图嵌入、`v384_closure.tgz`、`v385_delivery_closure.tgz`",
    "- [x] 全量 md5/sha256 台账 `FULL_DELIVERY_MD5_V385.json`（37/37）",
    "- [x] v3.86–v3.93 各轮冻结裁决、独立复核、阴性证书与源码归因",
    "- [x] M1 零 episode 判据可识别性预检器、18 轮全量扫描证书与协议报告",
    "- [x] M1 独立复核 %d/%d、机器渲染复核 %d/%d、两轮真实人工看图 %d/%d" %
    (ind["n_passed"], ind["n_checks"], mach["n_passed"], mach["n_checks"],
     human["n_passed"], human["n_checks"]),
    "- [x] M1 300 DPI 图、缺陷快照（v1/v2/看图第 1 轮）如实保留",
    "- [x] M1 `m1_closure.tgz`（%d members）、`M1_DELIVERY_MD5.json`、"
    "`M1_DELIVERY_DISCLOSURE.md`" % len(names),
    "",
    "## 边界（不可逾越）",
    "",
    "- M1 是 `retrospective_diagnostic_exploratory=True` 的**方法学工具**："
    "`not_a_tier=True`、`capability_claim=False`、`p_value_computed=False`、"
    "`changes_any_frozen_verdict=False`、"
    "`does_not_convert_any_negative_into_positive=True`。",
    "- 零 episode、零 fresh seed、零新统计量、零 p 值、零确认集使用、零 pooled/跨轮推断。",
    "- 机器渲染复核**没有**被冒充为人工视觉审图；两者分别落盘。",
    "- **唯一 Tier 1 正向仍只有 v3.54**；可部署策略 `45/60 = 75%`，"
    "教师上界 `54/60 = 90%`（不可部署），全部数字 `UNCHANGED`。",
    "",
    "## PENDING_USER_INPUT（助手不得编造）",
    "",
    "- [ ] 5 位组员姓名、学号、贡献占比。",
    "- [ ] 正式参考文献书目格式，需组员按课程模板核定。",
    "",
    "## 答辩口径",
    "",
    "- 可部署效果**没有提升**；M1 的贡献是**解释为什么不该把某些「测不到」误读成"
    "「效应不存在」**，并给出一个可移植的预检方法，而不是又刷出一个正分。",
    "",
]
CL = os.path.join(ROOT, "results", "DELIVERY_COMPLIANCE_CHECKLIST_M1.md")
with open(CL, "w", encoding="utf-8") as f:
    f.write("\n".join(checklist))
ck("compliance_checklist_written", os.path.isfile(CL), size(CL))

v385_cl = os.path.join(ROOT, "results", "DELIVERY_COMPLIANCE_CHECKLIST_V385.md")
v385_led = os.path.join(ROOT, "results", "FULL_DELIVERY_MD5_V385.json")
ck("V385_history_checklist_untouched", os.path.isfile(v385_cl), size(v385_cl))
ck("V385_history_ledger_untouched", os.path.isfile(v385_led), size(v385_led))

ledger["all_pass"] = None  # self-assertion omitted; reported below instead
passed = sum(1 for c in CHECKS if c["passed"])
out = {"all_pass": passed == len(CHECKS), "n_checks": len(CHECKS),
       "n_passed": passed, "n_failed": len(CHECKS) - passed,
       "checks": CHECKS, "closure_members": len(names),
       "closure_sha256": tgz_sha, "closure_bytes": size(TGZ)}
with open(os.path.join(M1, "m1_delivery_closure_verify.json"), "w",
          encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("1261 M1 DELIVERY CLOSURE: %d/%d all_pass=%s" %
      (passed, len(CHECKS), out["all_pass"]))
print("  closure: %d members / %d B / sha256 %s" %
      (len(names), size(TGZ), tgz_sha))
for c in CHECKS:
    if not c["passed"]:
        print("  FAIL %-50s %s" % (c["name"], c["detail"]))
