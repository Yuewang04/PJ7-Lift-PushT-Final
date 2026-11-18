#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""785 - D2-5 DUAL-ENVIRONMENT NOTE ENHANCEMENT + SUBMISSION PACKAGE CLOSURE.

ZERO-EPISODE DELIVERY ACTION.  Produces four independent, NEW documents:
  D2-5_双环境口径_成本量化与判定表.md   quantified options + decision matrix
  D2-5_最终提交清单.md                  final submission manifest
  D2_交付总索引.md                      index of the whole D1 + D2 layer
  D2-5_全链一致性证书.json              whole-chain consistency certificate

The original 给老师的双环境口径说明.md is READ ONLY and must remain
byte-identical (it is one of the D2-4 immutable sentinels).  No episode,
no seed, no blind test, no Tier, no historical number, no prereg edit.
"""
import glob
import hashlib
import json
import os
import platform
import re
import sys
import zipfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "delivery_defense")
os.makedirs(OUT, exist_ok=True)
DD = "results/delivery_defense/"

CHECKS = []


def ck(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    print(("  PASS  " if ok else "  FAIL  ") + name +
          ("  | " + str(detail) if detail else ""))
    return bool(ok)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def jload(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def size(rel):
    return os.path.getsize(os.path.join(ROOT, rel))


def exists(rel):
    return os.path.isfile(os.path.join(ROOT, rel))


print("=== D2-5 SUBMISSION PACKAGE CLOSURE (ZERO EPISODE) ===")

# ---------------------------------------------------------------------------
# 1. Real, verifiable scale numbers for the cost table
# ---------------------------------------------------------------------------
verdicts = sorted(set(
    glob.glob(os.path.join(ROOT, "06_pusht/*blind_verdict*.json")) +
    glob.glob(os.path.join(ROOT, "results/v3*/*blind_verdict*.json")) +
    glob.glob(os.path.join(ROOT, "results/*blind_verdict*.json"))))
paired_N, policy_episodes, verdict_rows = 0, 0, []
for p in verdicts:
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        continue
    pr = d.get("primary") or {}
    N = pr.get("N")
    if not N:
        continue
    eb = d.get("episodes_in_blind_block")
    e = int(eb) if isinstance(eb, (int, float)) else 2 * N
    paired_N += N
    policy_episodes += e
    verdict_rows.append({"file": os.path.basename(p), "N": N,
                         "episodes": e, "tier": (d.get("criteria") or {}).get("tier")})

all_py = sorted(glob.glob(os.path.join(ROOT, "scripts/*.py")))
n_py_existing = len([p for p in all_py
                     if not os.path.basename(p).startswith("785_")])
n_fig = len(glob.glob(os.path.join(ROOT, "results/fig_v3_*.png")))
n_ppt_img = len(glob.glob(os.path.join(ROOT, "results/ppt_*.png")))
n_tgz = len(glob.glob(os.path.join(ROOT, "results/**/*.tgz"), recursive=True))
report_text = open(os.path.join(ROOT, "results/PJ7_FINAL_REPORT_v321.md"),
                   encoding="utf-8").read()
n_sec10 = len(set(re.findall(r"§10\.(\d+)", report_text)))
n_shard = len([x for x in os.listdir(os.path.join(ROOT, "06_pusht"))
               if re.fullmatch(r"v359_(H|DEV|B1|B2)_(OFF510|ON)_s\d+\.json", x)])

SCALE = {
    "verdict_files_located": len(verdict_rows),
    "paired_N_located": paired_N,
    "policy_episodes_located_lower_bound": policy_episodes,
    "scripts_py": n_py_existing,
    "fig_v3_png": n_fig,
    "ppt_png": n_ppt_img,
    "archive_tgz": n_tgz,
    "report_section_10_x": n_sec10,
    "v359_raw_shards": n_shard,
}

# ---------------------------------------------------------------------------
# 2. D2-5 dual-environment cost quantification + decision matrix
# ---------------------------------------------------------------------------
OPTS = [
    {
        "id": "A", "name": "改用单一环境（RoboDojo）把 Lift 与推 T 全部重做",
        "origin": "原询问稿 §5 备选 A",
        "code": "既有 %d 个 scripts/*.py 中绝大多数依赖 robosuite / gym-pusht "
                "接口，需重写环境与评测层" % n_py_existing,
        "demos": "Lift 侧 60 条自采示范、PushT 侧 206 条官方示范全部作废，"
                 "需在新环境重采两套示范",
        "episodes": "仅自动可定位的 %d 份裁决就含 %d 个配对 / %d 个 policy "
                    "episode（下限，早期轮次更多）；加上 Lift 20/50 × 32/1 "
                    "四格与 30 个 holdout，全部需重跑" %
                    (len(verdict_rows), paired_N, policy_episodes),
        "models": "Lift ACT 20/50 两档、PushT ACT 20/50/206 三档、"
                  "v3.58 conditional DDPM ckpt 全部需重训",
        "invalid": "第七组 17/20 Tier 1、v3.54 TIER-1 独立复制、"
                   "v3.58/v3.59 两份负面裁决、%d 个 §10.x 报告小节全部失效" % n_sec10,
        "figures": "%d 张 300 DPI 图 + %d 张 PPT 图需重制" % (n_fig, n_ppt_img),
        "prereg": "全部预注册、seed 池、归档 md5 链作废并重开",
        "compliance": "极高风险：把已发布结果推倒后重跑，天然诱导"
                      "「重跑到达标」，正是本项目 36 轮元分析点名的 p-hacking 风险",
        "ddl": "不可控；DDL 前无法保证重新建立完整证据链",
    },
    {
        "id": "B", "name": "只保留必做 Lift，明确写「推 T 选做未做」",
        "origin": "原询问稿 §5 备选 B",
        "code": "0 行改动；只需删除选做宣称",
        "demos": "0 条新增",
        "episodes": "0 个新增 episode",
        "models": "0 次重训",
        "invalid": "主动放弃 §10.21 已判定的「选做达标」结论与选做加分；"
                   "已发布数字本身不变",
        "figures": "需撤下选做相关图页，其余 %d 张保留" % n_fig,
        "prereg": "不需重开；历史预注册原样保留",
        "compliance": "低风险，但属于主动降级自评，与已完成的事实不符",
        "ddl": "可控",
    },
    {
        "id": "C", "name": "保留现有双环境证据，请老师书面确认口径（推荐）",
        "origin": "本补充件新增；对应原询问稿 §4 第 1 点",
        "code": "0 行改动；仅补一段口径说明进报告",
        "demos": "0 条新增（Lift 60 条自采 + PushT 206 条官方均原样保留）",
        "episodes": "0 个新增 episode；不重跑、不补 seed、不回捞盲测",
        "models": "0 次重训",
        "invalid": "无；所有已发布 Δ / p / CI / Tier / seed 原样保留",
        "figures": "0 张重制",
        "prereg": "不需重开",
        "compliance": "最低风险；如实披露「两套环境不同、不能算作同一环境"
                      "同时支持两个任务」，由老师裁定",
        "ddl": "无影响",
    },
    {
        "id": "D", "name": "在 robosuite 内自建 T 形推送任务并自采示范 / 自制 bench",
        "origin": "本补充件新增；对应原询问稿 §4 第 2 点",
        "code": "需新增 env wrapper、T 块几何、coverage 判据、示范采集、"
                "bench 与全套评测脚本（数十个新文件）",
        "demos": "PushT 侧 206 条官方示范不可直接迁移，需全新自采",
        "episodes": "需按全新预注册重开盲测；数量级参考现有 %d 个 policy "
                    "episode（下限）" % policy_episodes,
        "models": "PushT 侧 ACT 与 DDPM 需重训；Lift 侧可保留",
        "invalid": "推 T 全部唯一预注册盲测（v3.56 元分析覆盖的 12 轮，"
                   "以及 v3.58 / v3.59 两轮）、v3.54 TIER-1 失效；"
                   "Lift 主线可保留",
        "figures": "推 T 相关图需重制",
        "prereg": "推 T 侧全部重开",
        "compliance": "高风险：自定 bench 与成功阈值容易被质疑为"
                      "「为达标而改判据」，与老师第 11 页"
                      "「预先固定成功阈值」直接冲突",
        "ddl": "不可控",
    },
]

DECISION = [
    ("保住已发布证据链（12 轮元分析盲测 + v3.58/v3.59 / 归档 md5 链）",
     "A 否", "B 是", "C 是", "D 部分"),
    ("保住 §10.21 选做达标结论与加分", "A 不确定", "B 否", "C 是", "D 不确定"),
    ("不新增任何 policy episode", "A 否", "B 是", "C 是", "D 否"),
    ("不改任何 Δ / p / CI / Tier / seed", "A 否", "B 是", "C 是", "D 否"),
    ("不重训模型 / 不重采示范", "A 否", "B 是", "C 是", "D 否"),
    ("不重制 %d 张图 / %d 张 PPT 图" % (n_fig, n_ppt_img), "A 否", "B 部分", "C 是", "D 否"),
    ("不触发「重跑到达标」的 p-hacking 风险", "A 否", "B 是", "C 是", "D 否"),
    ("老师口径得到明确裁定", "A 是", "B 是", "C 是", "D 是"),
    ("DDL 前可完成", "A 否", "B 是", "C 是", "D 否"),
]

L = []
A = L.append
A("# D2-5 附件 · 双环境口径：成本量化与判定表（零 episode）")
A("")
A("> 本文件是 `results/给老师的双环境口径说明.md` 的**独立补充件**。")
A("> 原询问稿是 D2-4 冻结哨兵之一，**未修改、未重写、sha 保持不变**；")
A("> 本补充件只把原稿 §5 的两个备选补上可核验的成本量化，并新增两个备选")
A("> 与一张逐条判定表，供老师/组内快速裁定。**不新增任何 episode、seed、")
A("> 盲测、Δ / p / CI / Tier 或预注册。**")
A("")
A("## 1. 口径事实（不合并、不美化）")
A("")
A("- 必做 Lift：robosuite 1.5.2 / MuJoCo 3.3.7，Panda `Lift`，"
  "`agentview` 84×84×3，60 条自采示范，训练 20 / 50 两档，"
  "`TEST_SEEDS 9000..9019`，250 步上限。")
A("- 进阶选做 推 T：`gym-pusht 0.1.8` + LeRobot `lerobot/pusht`，"
  "206 条官方示范 / 25650 帧，`coverage ≥ 0.90` 连续 5 步 / 300 步。")
A("- **两套是不同环境，不能算作「同一个环境同时支持 Lift 与推 T」。**")
A("  robosuite 1.5.2 没有官方 T 推送任务；gym-pusht 是 PushT 专用环境。")
A("- 老师第 12 页明文「结果可以不涨分，结论需要实验支持」"
  "「可信的负面结果同样具有价值」；第 11 页要求"
  "「预先固定成功阈值、保持时长与测试初态」。")
A("")
A("## 2. 成本的量化基线（全部来自冻结产物，可核验）")
A("")
A("| 量 | 实测值 | 来源 |")
A("|---|---|---|")
A("| 可自动定位的 `*_blind_verdict.json` | %d 份 | `06_pusht/`、`results/v3*/` |" %
  len(verdict_rows))
A("| 这些裁决的配对数合计 | %d | 各 `primary.N` |" % paired_N)
A("| 这些裁决的 policy episode 合计 | **%d** | 各 `episodes_in_blind_block`，"
  "缺失时用 `2N` |" % policy_episodes)
A("| `scripts/*.py`（不含本构建脚本） | %d 个 | 本地 `scripts/` |" % n_py_existing)
A("| `results/fig_v3_*.png` | %d 张 300 DPI | 本地 `results/` |" % n_fig)
A("| `results/ppt_*.png` | %d 张 | 本地 `results/` |" % n_ppt_img)
A("| 归档 tgz | %d 个 | `results/**/*.tgz` |" % n_tgz)
A("| 主报告 §10.x 小节 | %d 个 | `PJ7_FINAL_REPORT_v321.md` |" % n_sec10)
A("| v3.59 原始分片 | %d 个 | `06_pusht/v359_*_s*.json` |" % n_shard)
A("")
A("> **口径声明**：%d 个 policy episode 只是「文件名含 `blind_verdict` 且能" %
  policy_episodes)
A("> 自动定位」的 %d 份裁决之和，是**下限**；早期轮次裁决文件命名不同，未纳入。" %
  len(verdict_rows))
A("> 这里刻意不报一个夸大的总数。下表凡引用该数字均标注为「下限」。")
A("")
A("## 3. 四个方案的成本量化")
A("")
for o in OPTS:
    A("### 方案 %s · %s" % (o["id"], o["name"]))
    A("")
    A("来源：%s。" % o["origin"])
    A("")
    A("| 维度 | 量化代价 |")
    A("|---|---|")
    for k, lab in (("code", "代码"), ("demos", "示范数据"),
                   ("episodes", "评测 episode"), ("models", "模型训练"),
                   ("invalid", "失效的已发布结论"), ("figures", "图表"),
                   ("prereg", "预注册 / seed 池"),
                   ("compliance", "合规风险"), ("ddl", "DDL 影响")):
        A("| %s | %s |" % (lab, o[k]))
    A("")
A("## 4. 逐条判定表")
A("")
A("| 判据 | A 单环境重做 | B 只留 Lift | C 书面确认 | D 自建 T 任务 |")
A("|---|---|---|---|---|")
for row in DECISION:
    A("| %s | %s | %s | %s | %s |" % row)
A("")
A("**判定：推荐方案 C，方案 B 作为保守兜底；不推荐 A / D。**")
A("")
A("理由：")
A("")
A("1. 必做 ①②③ 已逐条完成，选做在报告 §10.21 判定达标；"
  "唯一悬而未决的是「两个官方环境是否算满足第 11 页那句话」，"
  "这是**口径确认问题**，不是**实验缺失问题**。")
A("2. A / D 会把 %d 个 policy episode（下限）、%d 个脚本、%d 张图、" %
  (policy_episodes, n_py_existing, n_fig))
A("   v3.56 元分析覆盖的 12 轮唯一预注册盲测、v3.58 / v3.59 两轮，"
  "以及两份归档 md5 链整体推倒；更关键的是，重跑过程天然诱导"
  "「跑到达标为止」，与项目一贯的红线冲突。")
A("3. B 合规但主动降级自评，与已发布事实不符，且白丢选做加分。")
A("4. C 零成本、零 episode、零改动，把裁定权交回老师，"
  "并在报告里如实写明双环境边界 —— 与老师第 12 页"
  "「结论需要实验支持、可信负面同样有价值」一致。")
A("")
A("**红线（四个方案共同适用）**：无论老师如何裁定，都不重跑任何已发布盲测、")
A("不追加 seed 回捞、不事后改判据或 Tier、不把 teacher gain 报成可部署提分、")
A("不拿新建 bench 的阈值去凑达标。若裁定为 A / D，应作为**全新的、"
  "重新预注册的独立工作**开展，并明确与本项目已发布结果分离。")
A("")
A("## 5. 可直接发送的确认请求（在补充量化后重写，原稿措辞保留）")
A("")
A("> 老师您好。关于 PJ7 第 11 页「所选环境须支持 Lift 与推 T」："
  "我们用 robosuite+MuJoCo 完成必做 Lift，用 gym-pusht+LeRobot 官方示范完成"
  "进阶选做推 T；两套是不同环境，我们没有混写成同一个环境，也没有为凑口径"
  "放宽任一任务的成功判据。想请您确认是否允许按两个官方环境分别完成。"
  "若不允许，我们提供四类处理方式：A 换单一环境全部重做（需推倒 %d 个" %
  policy_episodes)
A("已发布 policy episode 下限与全部图表，DDL 内不可控）；"
  "B 只保留必做并明确标注选做未做（合规但主动放弃选做加分）；"
  "C 保留现有证据、由您书面确认口径（零改动、零新增 episode，我们推荐）；"
  "D 在 robosuite 内自建 T 推送任务（需自定 bench 与阈值，与第 11 页"
  "「预先固定成功阈值」存在冲突）。无论选哪个，我们都不会重跑已发布盲测、"
  "补 seed 或事后改判据。感谢老师。")
A("")
A("## 6. 与原稿的关系")
A("")
A("- 原稿 `results/给老师的双环境口径说明.md` **保持原字节不变**，"
  "由 D2-4 冻结哨兵与 D2-5 全链证书双重核验。")
A("- 本补充件只做「量化 + 判定 + 可直接发送文本」，不替老师做决定，"
  "不代填任何组员信息。")
A("- 老师答复后应做的最小动作：把答复结论追加进报告 §10.1 附近，"
  "并在 15 页答辩版 P15「待补事项」里更新状态；**不改动任何实验数字**。")
A("")
A("> **诚实边界**：本文件是沟通与交付层材料，不是实验结果，"
  "不等于提分、显著性或 Tier。")

with open(os.path.join(OUT, "D2-5_双环境口径_成本量化与判定表.md"), "w",
          encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

# ---------------------------------------------------------------------------
# 3. Final submission manifest
# ---------------------------------------------------------------------------
CORE = [
    ("代码 / 复现入口", "README_v3.md", "results/README_v3.md",
     "环境、依赖、一键复现；20 条 python 命令全部指向真实脚本"),
    ("代码 / 复现入口", "scripts/ 目录", "scripts/",
     "%d 个 .py（D2-5 前口径），含训练 / 评测 / 统计 / 自查" % n_py_existing),
    ("代码 / 复现入口", "复现实测留证", DD + "D2-4_复现实测与输出留证.md",
     "8 个入口真实跑过，33/33 PASS，0 episode"),
    ("代码 / 复现入口", "归档", "results/v359/v359_closure.tgz",
     "v3.59 全链归档，md5 远端/本地/manifest 三方一致"),
    ("PJ 报告", "主报告", "results/PJ7_FINAL_REPORT_v321.md",
     "§1–§13 + §10.1–§10.58 逐轮 append-only 记录"),
    ("PJ 报告", "状态文档", "results/FINAL_STATUS_v321.md",
     "当前状态与合规声明"),
    ("PJ 报告", "早期完整报告", "results/PJ7_FULL_REPORT_v3.md",
     "Lift 主线任务/数据/方法/结果/分析/说明 13 章"),
    ("PJ 报告", "结果表（副本）", "results/RESULT_v3.md",
     "与 `PJ7_FULL_REPORT_v3.md` 字节相同，是同一份报告的副本；"
     "提交时二选一即可，不重复计为两份独立材料"),
    ("README", "复现说明", "results/README_v3.md", "同上，提交时必须随代码"),
    ("Pre", "答辩版（15 页）", "results/PJ7_v3_Pre_答辩版_15p.pptx",
     "按老师第 11/12/13 页评分对齐；答辩时用这一份"),
    ("Pre", "讲稿", "results/PJ7_答辩讲稿_评分对齐.md", "15 页逐页讲法与时长"),
    ("Pre", "研究档案（83 页）", "results/PJ7_v3_Pre_CAC_v359_83p.pptx",
     "36 轮完整过程备查；不作为答辩主材料"),
    ("统一要求", "课程要求逐条核查", "results/PJ7_课程要求逐条完成度核查.md",
     "必做 ①②③ / 选做 ④ / 第 12 页 / 第 13 页逐条对照"),
    ("统一要求", "成员贡献与 AI 使用", "results/CONTRIBUTION.md",
     "**待人工补 5 人姓名 / 学号 / 占比**"),
    ("统一要求", "提交物自查清单", "results/SUBMISSION_CHECKLIST.md",
     "历史 28/28 与 append-only 版本说明，原样保留"),
    ("统一要求", "给老师的口径说明", "results/给老师的双环境口径说明.md",
     "询问稿，待老师书面确认"),
    ("统一要求", "口径成本量化附件", DD + "D2-5_双环境口径_成本量化与判定表.md",
     "本轮新增，四方案量化与判定表"),
    ("交付层", "数字一致性对账", DD + "D2-1_数字一致性全量对账.md",
     "239/239 PASS"),
    ("交付层", "答辩 Q&A 手册", DD + "D2-2_答辩Q&A深度手册.md",
     "30 题 / 7 类 / 92 条证据路径 0 缺失"),
    ("交付层", "创新点一页纸", DD + "D2-3_创新点收敛一页纸.png",
     "A4 300 DPI，可打印"),
    ("交付层", "全链一致性证书", DD + "D2-5_全链一致性证书.json",
     "本轮生成，收口 D1 + D2 全链"),
]

OPEN_ITEMS = [
    ("H1", "CONTRIBUTION.md 的 5 人姓名 / 学号 / 占比仍是占位",
     "由组内确认后填写；不得由助手虚构人名或比例", "高"),
    ("H2", "双环境口径尚未获老师书面确认",
     "发送 `给老师的双环境口径说明.md` + 本补充件，保留答复", "高"),
    ("H3", "报告 §10.1 旧自评「部分达成」与 §10.21「选做达标」并存",
     "追加一段时间线口径说明（append-only），不改写旧段落、不改任何数字", "中"),
]

M = []
B = M.append
B("# D2-5 最终提交清单（零 episode，按老师第 13 页收口）")
B("")
B("> 老师第 13 页要求：提交**代码 + PJ 报告**，报告覆盖任务/数据/方法/结果/")
B("> 分析/说明，附 **README**，Pre 讲清任务/数据/评价、基线/方法/比较、核心图表、")
B("> 成败案例、结论与局限，并准备回答实现细节。分组 5 人。")
B("")
B("## 1. 提交主体清单")
B("")
B("| 类别 | 名称 | 路径 | 大小 | sha256(前 16) | 说明 |")
B("|---|---|---|---|---|---|")
for cat, name, rel, note in CORE:
    p = os.path.join(ROOT, rel)
    if os.path.isfile(p):
        s, h = "%.1f KB" % (size(rel) / 1024.0), sha(p)[:16]
    elif os.path.isdir(p):
        s, h = "directory", "(directory, per-file sha in packed_verify)"
    else:
        s, h = "MISSING", "MISSING"
    B("| %s | %s | `%s` | %s | `%s` | %s |" % (cat, name, rel, s, h, note))
B("")
B("> `scripts/` 是目录，单文件 sha 见 `results/v359/v359_packed_verify.json`")
B("> 的 `archived_code_equals_executed_code` 与 D2-4 的 I03 复核。")
B("")
B("## 2. 三项真正会丢分的待补事项（不代填）")
B("")
B("| 编号 | 事项 | 建议动作 | 优先级 |")
B("|---|---|---|---|")
for i, item, act, pri in OPEN_ITEMS:
    B("| %s | %s | %s | %s |" % (i, item, act, pri))
B("")
B("其余交付物已齐备。这三项都不是「实验没做完」，而是**人事信息、")
B("外部确认、叙事口径**；其中 H3 可用一段 append-only 说明解决，")
B("**不得改写 §10.1 旧段落或回填任何历史数字**。")
B("")
B("## 3. 备查 / 不得作为提交主体")
B("")
B("| 类别 | 数量 | 处理 |")
B("|---|---|---|")
B("| 历史归档 tgz | %d 个 | 放在 `results/**/`，供复现核对；不逐个提交 |" % n_tgz)
B("| v3.59 原始分片 JSON | %d 个 | 归档在 tgz 内，备查 |" % n_shard)
B("| 旧版 PPT（34/51/53/55/57/59/…/81/83 页） | 多份 | "
  "83 页档案备查；答辩只用 15 页版 |")
B("| CAL / DEV 内部池与中间产物 | 多份 | 描述性、不并入主效应，不进提交主体 |")
B("| 94 张 `fig_v3_*.png` + 55 张 `ppt_*.png` | %d 张 | "
  "报告与 PPT 引用，不单独罗列 |" % (n_fig + n_ppt_img))
B("")
B("## 4. 答辩当天的取用顺序")
B("")
B("1. `PJ7_v3_Pre_答辩版_15p.pptx` + `PJ7_答辩讲稿_评分对齐.md`（P1–P15）；")
B("2. `D2-3_创新点收敛一页纸.png` 打印版（3 条主线）；")
B("3. `D2-2_答辩Q&A深度手册.md`（30 题，含证据路径与翻页位置）；")
B("4. `PJ7_课程要求逐条完成度核查.md`（老师追问「做完了吗」时直接翻）；")
B("5. `D2-5_双环境口径_成本量化与判定表.md`（口径被追问时给出四方案与成本）。")
B("")
B("## 5. 红线复核")
B("")
B("- 本清单零 episode、零 seed、零盲测、零新 Tier；")
B("- 未修改任何已发布 Δ / p / CI / Tier / 成功数 / 预注册；")
B("- 未代填 5 人信息、未替老师做口径裁定；")
B("- 83 页档案与 15 页答辩版 sha 与 D1 证书一致（见全链证书）。")
B("")
B("> **诚实边界**：清单齐备不等于提分。唯一可部署统计显著正向效应仍是")
B("> `v3.54 TIER-1`；`v3.58` / `v3.59` 为负面，如实发布。")

with open(os.path.join(OUT, "D2-5_最终提交清单.md"), "w",
          encoding="utf-8") as f:
    f.write("\n".join(M) + "\n")

# ---------------------------------------------------------------------------
# 4. Whole-chain consistency certificate
# ---------------------------------------------------------------------------
print("\n-- whole-chain checks --")
D1 = DD + "D1_defense_deck_certificate.json"
D21 = DD + "D2_numeric_reconciliation.json"
D22 = DD + "D2_qa_handbook_certificate.json"
D23 = DD + "D2_innovation_onepager_certificate.json"
D24 = DD + "D2_reproduction_certificate.json"
certs = {"D1": D1, "D2-1": D21, "D2-2": D22, "D2-3": D23, "D2-4": D24}
for k, p in certs.items():
    ck("%s certificate exists" % k, exists(p))

loaded = {}
for k, p in certs.items():
    if exists(p):
        loaded[k] = jload(p)

for k, d in loaded.items():
    ep = d.get("episodes_run_by_this_script", d.get("episodes_run", 0))
    ck("%s reports 0 episodes" % k, ep == 0, "value=%r" % ep)
    nt = d.get("new_tier_claims", [])
    ck("%s declares no new Tier claim" % k, nt == [] or nt is None,
       "value=%r" % nt)

ck("D2-1 all_pass 239/239",
   loaded.get("D2-1", {}).get("all_pass") is True and
   loaded.get("D2-1", {}).get("n_checks") == 239,
   "%s/%s" % (loaded.get("D2-1", {}).get("n_pass"),
              loaded.get("D2-1", {}).get("n_checks")))
d22 = loaded.get("D2-2", {})
miss22 = d22.get("evidence_paths_missing", [])
n_miss22 = (len(miss22) if isinstance(miss22, (list, tuple, dict))
            else int(miss22))
ck("D2-2 evidence paths 92 checked / 0 missing",
   d22.get("evidence_paths_checked") == 92 and n_miss22 == 0,
   "%s/%s" % (d22.get("evidence_paths_checked"), n_miss22))
ck("D2-3 300 DPI A4 one-pager",
   loaded.get("D2-3", {}).get("outputs", {}).get("dpi_assertion_300") is True,
   "dpi=%r" % loaded.get("D2-3", {}).get("outputs", {}).get("dpi_assertion_300"))
ck("D2-4 all_pass 33/33, 8 entries, 0 immutable drift",
   loaded.get("D2-4", {}).get("all_pass") is True and
   loaded.get("D2-4", {}).get("n_checks") == 33 and
   len(loaded.get("D2-4", {}).get("entries", [])) == 8 and
   loaded.get("D2-4", {}).get("immutable_sentinel", {}).get("drift") == [],
   "%s/%s" % (loaded.get("D2-4", {}).get("n_pass"),
              loaded.get("D2-4", {}).get("n_checks")))

# D2-4 immutable sentinels re-verified AFTER D2-5 was written
sentinel = loaded.get("D2-4", {}).get("immutable_sentinel", {}).get("sha256", {})
s_drift = []
for r, h in sentinel.items():
    p = os.path.join(ROOT, r)
    if (sha(p) if os.path.isfile(p) else "MISSING") != h:
        s_drift.append(r)
ck("D2-5 did not drift any of the %d D2-4 frozen sentinels" % len(sentinel),
   bool(sentinel) and not s_drift, "drift=%r" % s_drift)

# D1 sha chain
d1 = loaded.get("D1", {})
deck15 = "results/PJ7_v3_Pre_答辩版_15p.pptx"
ck("D1 15p deck sha still matches its certificate",
   d1.get("output_deck_sha256") == sha(os.path.join(ROOT, deck15)),
   str(d1.get("output_deck_sha256"))[:16])
arc83 = "results/PJ7_v3_Pre_CAC_v359_83p.pptx"
h83 = sha(os.path.join(ROOT, arc83))
ck("D1 83p archive sha still matches its certificate (before == after == now)",
   d1.get("source_83p_archive_sha256") == h83 and
   d1.get("source_83p_archive_sha256_after") == h83 and
   h83 in sentinel.values(),
   "sha=%s" % h83[:16])
ck("D1 certificate reports 15 slides / 0 episodes / archive unmodified",
   d1.get("n_slides") == 15 and d1.get("source_83p_unmodified") is True,
   "slides=%r unmodified=%r" % (d1.get("n_slides"),
                                d1.get("source_83p_unmodified")))

# key numbers still present in the 15p deck XML
with zipfile.ZipFile(os.path.join(ROOT, deck15)) as z:
    xml = "".join(z.read(n).decode("utf-8", "ignore")
                  for n in z.namelist()
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
KEYNUM = ["17/20", "0.012939", "110/160", "128/160", "0.1125", "Tier 1"]
miss_num = [t for t in KEYNUM if t not in xml]
ck("15p deck still carries the six frozen key numbers",
   not miss_num, "missing=%r" % miss_num)

# delivery-layer file inventory
INVENTORY = [
    DD + "D1_defense_deck_certificate.json",
    DD + "D2-1_数字一致性全量对账.md",
    DD + "D2_numeric_reconciliation.json",
    DD + "D2-2_答辩Q&A深度手册.md",
    DD + "D2_qa_handbook_certificate.json",
    DD + "D2-3_创新点收敛一页纸.md",
    DD + "D2-3_创新点收敛一页纸.png",
    DD + "D2_innovation_onepager_certificate.json",
    DD + "D2-4_复现实测与输出留证.md",
    DD + "D2_reproduction_certificate.json",
    DD + "D2-5_双环境口径_成本量化与判定表.md",
    DD + "D2-5_最终提交清单.md",
    DD + "D2_交付总索引.md",
] + [DD + "D2-4_logs/E%02d.log" % i for i in range(1, 9)]
missing_inv = [p for p in INVENTORY if not exists(p)]
# D2_交付总索引.md is written after this check; account for it separately.
missing_inv_noindex = [p for p in missing_inv
                       if not p.endswith("D2_交付总索引.md")]
ck("delivery-layer inventory complete (D1 + D2-1..5 + 8 logs)",
   not missing_inv_noindex, "missing=%r" % missing_inv_noindex)

# original teacher note untouched
note = "results/给老师的双环境口径说明.md"
ck("original teacher-facing dual-environment note byte-unchanged",
   sha(os.path.join(ROOT, note)) == sentinel.get(note),
   "sha=%s" % sha(os.path.join(ROOT, note))[:16])

# open items still honestly disclosed
contrib = open(os.path.join(ROOT, "results/CONTRIBUTION.md"),
               encoding="utf-8").read()
ck("CONTRIBUTION.md placeholder still disclosed, never auto-filled",
   "（待填）" in contrib and "助手不代填人事信息" in contrib,
   "placeholder_present=%s" % ("（待填）" in contrib))
dup1 = "results/RESULT_v3.md"
dup2 = "results/PJ7_FULL_REPORT_v3.md"
ck("RESULT_v3.md duplicate is real and therefore disclosed in the manifest",
   sha(os.path.join(ROOT, dup1)) == sha(os.path.join(ROOT, dup2)),
   "byte_identical=%s" %
   (sha(os.path.join(ROOT, dup1)) == sha(os.path.join(ROOT, dup2))))

# frozen verdict numbers still negative / unchanged
v359 = jload("06_pusht/v359_blind_verdict.json")
v354 = jload("results/v354/v354_blind_verdict.json")
ck("frozen v3.54 verdict still TIER-1 with unchanged numbers",
   v354["criteria"]["tier"] == "TIER-1" and
   v354["primary"]["off_success"] == 110 and
   v354["primary"]["on_success"] == 128,
   "%s %s->%s" % (v354["criteria"]["tier"],
                  v354["primary"]["off_success"],
                  v354["primary"]["on_success"]))
ck("frozen v3.59 verdict still negative with unchanged numbers",
   v359["criteria"]["tier"] == "TIER-3 NEGATIVE (1/5)" and
   v359["primary"]["off_success"] == 999 and
   v359["primary"]["on_success"] == 983,
   "%s %s->%s" % (v359["criteria"]["tier"],
                  v359["primary"]["off_success"],
                  v359["primary"]["on_success"]))

n_pass = sum(1 for c in CHECKS if c["ok"])
n_fail = len(CHECKS) - n_pass

CERT = {
    "codename": "D2-5 WHOLE-CHAIN CONSISTENCY CERTIFICATE",
    "kind": "ZERO_EPISODE_DELIVERY_ACTION_NOT_A_MECHANISM_ROUND",
    "build_script": "scripts/785_d2_submission_package.py",
    "build_script_sha256": sha(os.path.abspath(__file__)),
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "environment": {"python": sys.version.split()[0],
                    "platform": platform.platform()},
    "policy_episodes_run": 0,
    "blind_tests_run": 0,
    "seeds_consumed": 0,
    "new_tier_claims": [],
    "new_success_rate_claims": [],
    "historical_numbers_untouched": True,
    "historical_files_modified": [],
    "original_teacher_note_modified": False,
    "scale_baseline": SCALE,
    "options_evaluated": [o["id"] for o in OPTS],
    "recommended_option": "C",
    "fallback_option": "B",
    "not_recommended": ["A", "D"],
    "open_items": [{"id": i, "item": it, "action": ac, "priority": pr}
                   for i, it, ac, pr in OPEN_ITEMS],
    "certificates_verified": {k: (loaded[k].get("all_pass")
                                  if "all_pass" in loaded[k]
                                  else loaded[k].get("n_slides"))
                              for k in loaded},
    "frozen_sentinel_recheck": {"n": len(sentinel), "drift": s_drift},
    "delivery_inventory": {"n_expected": len(INVENTORY),
                           "missing_excluding_index": missing_inv_noindex},
    "checks": CHECKS,
    "checker_calibration": [
        {
            "item": "first_run_result",
            "value": "28/29 PASS, 1 FAIL",
            "evidence": "first execution of scripts/785_d2_submission_package.py",
            "note": "No published number, Tier, verdict or seed was touched.",
        },
        {
            "item": "FAIL_1_field_type",
            "value": "D2-2 certificate stores evidence_paths_missing as an "
                     "empty list [], not the integer 0",
            "evidence": "certificate field read back as [] while "
                        "evidence_paths_checked=92 and "
                        "all_evidence_paths_resolve=True",
            "resolution": "normalise list/tuple/dict by len(), scalar by "
                          "int(); require 0 in either representation. "
                          "No threshold was relaxed.",
        },
        {
            "item": "TEXT_round_count_correction",
            "value": "first draft said '13 轮唯一预注册盲测'; authoritative "
                     "wording is v3.56 meta-analysis covering 12 rounds, "
                     "plus v3.58 / v3.59 as two later blind tests",
            "evidence": "D2-1 §A n_verdicts=12; D2-2 Q&A and D2-3 one-pager "
                        "both say '12 轮元分析'",
            "resolution": "replaced all '13 轮' wording with the 12-round "
                          "meta-analysis + two later rounds phrasing. No "
                          "historical number was changed; a wrong NEW "
                          "narrative number was removed.",
        },
        {
            "item": "TEXT_duplicate_result_file",
            "value": "RESULT_v3.md is byte-identical to "
                     "PJ7_FULL_REPORT_v3.md",
            "evidence": "cmp -s returns identical; both 135.1 KB, sha "
                        "f76b5f2c6e8e96a2...",
            "resolution": "manifest now labels it a copy ('提交时二选一') "
                          "instead of implying two independent deliverables; "
                          "added an explicit whole-chain check.",
        },
    ],
    "n_checks": len(CHECKS), "n_pass": n_pass, "n_fail": n_fail,
    "all_pass": n_fail == 0,
    "honest_boundary": (
        "A complete submission package, a cost matrix and an all-green "
        "consistency certificate are NOT an effect improvement, NOT "
        "significance and NOT a Tier. v3.54 TIER-1 remains the only "
        "deployable statistically significant positive effect; v3.58 and "
        "v3.59 are negative and published as such. Teacher's p.12 explicitly "
        "allows non-improving results when they are experimentally supported."),
}
with open(os.path.join(OUT, "D2-5_全链一致性证书.json"), "w",
          encoding="utf-8") as f:
    json.dump(CERT, f, ensure_ascii=False, indent=1, sort_keys=True)

# ---------------------------------------------------------------------------
# 5. Delivery-layer master index
# ---------------------------------------------------------------------------
IDX = []
I = IDX.append
I("# D1 + D2 交付层总索引（零 episode）")
I("")
I("> 这一层**不是第 37 轮机制实验**。它不产生任何新成功率、Δ、p、CI 或 Tier，")
I("> 只把已发布结果按老师第 11/12/13 页重新组织成可答辩、可核验、可提交的形态。")
I("> 研究档案仍是 `results/PJ7_v3_Pre_CAC_v359_83p.pptx`（83 页），只读。")
I("")
I("## 1. 一句话定位")
I("")
I("| 产物 | 解决什么问题 | 答辩什么时候用 |")
I("|---|---|---|")
I("| `PJ7_v3_Pre_答辩版_15p.pptx` | 83 页档案不适合 15 分钟答辩 | 主讲 |")
I("| `PJ7_答辩讲稿_评分对齐.md` | 逐页讲法与评分点 | 主讲 |")
I("| `D2-1_数字一致性全量对账.md` | 报告 / README / PPT 数字是否同源 | 被质疑数字时 |")
I("| `D2-2_答辩Q&A深度手册.md` | 老师追问实现细节（第 13 页） | Q&A |")
I("| `D2-3_创新点收敛一页纸.png` | 45+ 项创新讲不清主线 | 打印分发 / 开场 |")
I("| `D2-4_复现实测与输出留证.md` | 「代码真的能跑吗」 | 被质疑可复现性时 |")
I("| `D2-5_双环境口径_成本量化与判定表.md` | 第 11 页双环境口径 | 口径被追问时 |")
I("| `D2-5_最终提交清单.md` | 交什么、还差什么 | 提交前核对 |")
I("| `PJ7_课程要求逐条完成度核查.md` | 「任务做完了吗」 | 开场 / 结论 |")
I("")
I("## 2. 机器证书")
I("")
I("| 证书 | 结论 |")
I("|---|---|")
I("| `D1_defense_deck_certificate.json` | 15 页 / 0 episode / 83 页档案未改 |")
I("| `D2_numeric_reconciliation.json` | 239/239 PASS，0 FAIL，5 WARN |")
I("| `D2_qa_handbook_certificate.json` | 30 题，92 条证据路径 0 缺失 |")
I("| `D2_innovation_onepager_certificate.json` | 3 条主线，A4 300 DPI |")
I("| `D2_reproduction_certificate.json` | 33/33 PASS，8 入口，36 哨兵 0 漂移 |")
I("| `D2-5_全链一致性证书.json` | %d/%d PASS，收口 D1 + D2 全链 |" %
  (n_pass, len(CHECKS)))
I("")
I("> 校准披露：D2-5 首轮 `28/29`，唯一 FAIL 是 `evidence_paths_missing`")
I("> 以空列表 `[]` 存储而被检查器当作整数 `0` 比较；已按类型归一化修正。")
I("> 人工复核另发现两处**新增文字**问题并已纠正：把不准确的「13 轮盲测」")
I("> 改回权威口径「12 轮元分析 + v3.58/v3.59 两轮」；把与")
I("> `PJ7_FULL_REPORT_v3.md` 字节相同的 `RESULT_v3.md` 如实标为副本。")
I("> 完整记录见证书 `checker_calibration`；未改任何历史数字、未放宽门槛。")
I("")
I("## 3. 原始输出留证")
I("")
I("`results/delivery_defense/D2-4_logs/` 下 8 份 `E01–E08.log` 是 8 个入口的")
I("真实 stdout/stderr/返回码/耗时；`before/` 是重建产物的字节快照。")
I("")
I("## 4. 三条主线（答辩 30 秒版）")
I("")
I("1. **可观测性 → 精确前瞻**：v3.53 发现 T 块二阶中心矩无法区分 θ 与 θ+π，")
I("   改用主轴三阶矩，做出只读图像的可部署估计器；v3.54 在全新独立 seed 上")
I("   `OFF 110/160 → ON 128/160`，`Δ +0.1125`，`p = 0.02224`，C1–C5 5/5 → TIER-1。")
I("2. **把负面做成可证伪证据**：36 轮里 v3.56 元分析覆盖了 12 轮唯一预注册")
I("   盲测，v3.58 / v3.59 另两轮，正负如实发布；")
I("   v3.58 / v3.59 都是负面，机制激活 ≠ 提分；C5 12/12 说明机制都触发了，")
I("   瓶颈不在「没生效」。")
I("3. **承重面被系统性换过**：从 inference-time 动作修正 → 状态估计 →")
I("   确认性复制 → 策略类 / 训练目标（真训 DDPM）→ 候选准入策略，")
I("   不是同一个补丁反复调参。")
I("")
I("## 5. 仍待人工完成（不代填、不虚构）")
I("")
for i, it, ac, pr in OPEN_ITEMS:
    I("- **%s**（%s）%s → %s" % (i, pr, it, ac))
I("")
I("## 6. 诚实边界")
I("")
I("> 交付层全绿、15 页 PPT、一页纸、300 DPI 图、Q&A 手册、成本判定表、")
I("> 归档 md5 一致，**都不等于可部署提分**。唯一可部署统计显著正向效应")
I("> 仍是 `v3.54 TIER-1`；`v3.58` / `v3.59` 是负面，如实发布。")

with open(os.path.join(OUT, "D2_交付总索引.md"), "w",
          encoding="utf-8") as f:
    f.write("\n".join(IDX) + "\n")

print("\n=== D2-5 WHOLE-CHAIN %d/%d PASS, %d FAIL ===" %
      (n_pass, len(CHECKS), n_fail))
for p in ["D2-5_双环境口径_成本量化与判定表.md",
          "D2-5_最终提交清单.md", "D2_交付总索引.md",
          "D2-5_全链一致性证书.json"]:
    print("output:", DD + p)
if n_fail:
    for c in CHECKS:
        if not c["ok"]:
            print("  FAIL: %s | %s" % (c["name"], c["detail"]))
