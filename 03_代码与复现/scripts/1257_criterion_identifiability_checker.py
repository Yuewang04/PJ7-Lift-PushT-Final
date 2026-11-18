#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M1 -- CRITERION IDENTIFIABILITY CHECKER (a reusable, ZERO-EPISODE
pre-deployment guard for dual-criterion evaluation).

WHY THIS IS A METHOD, NOT ANOTHER ROUND
--------------------------------------
PJ7 discovered (prospectively, v3.90/v3.93) that the DUAL endpoint
`row.success AND row.official_success` is STRUCTURALLY unobservable on the
original 510 runner: the runner `break`s at the project-criterion step, so the
official-success channel is sampled only inside a truncated observation window.
Eighteen blind rounds were run before this was understood. This tool turns that
finding into a REUSABLE PRE-FLIGHT CHECK that any future evaluation must pass
BEFORE a dual endpoint is used for adjudication.

The guard is a PURE FUNCTION of already-recorded row booleans. It runs NO
episode, computes NO statistic, computes NO p-value, re-runs NO policy, and
NEVER touches a confirmation set. It only reads frozen published shards.

STRICT HONESTY BOUNDARIES (asserted in the certificate)
------------------------------------------------------
* RETROSPECTIVE / DIAGNOSTIC / EXPLORATORY. NOT an adjudication, NOT a Tier,
  NOT a verdict, NOT a replication claim.
* Identifiability is NOT evidence of an effect.
  Non-identifiability is NOT evidence of an effect either.
* NO frozen verdict is changed. NO negative result is converted into a positive
  one. NO capability claim. NO p-value. NO pooled / cross-round inference.
* The classification rule is defined ONLY on 2x2 recorded booleans and is
  written down BEFORE the scan in this file; it is not tuned on the outcome.

OUTPUTS (all NEW files; no existing file is modified)
  results/identifiability_m1/criterion_identifiability_scan.json
  results/identifiability_m1/CRITERION_IDENTIFIABILITY_PROTOCOL_M1.md
  results/figures/fig_m1_identifiability_landscape.png   (300 DPI)
"""
import ast
import glob
import json
import os
from datetime import datetime, timezone

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SHARD_DIR = os.path.join(ROOT, "06_pusht")
OUT_DIR = os.path.join(ROOT, "results", "identifiability_m1")
FIG_DIR = os.path.join(ROOT, "results", "figures")
ROUNDS = list(range(376, 394))
MIN_ROWS_FOR_PREFLIGHT = 10   # frozen BEFORE the scan; one shard = 10 rows


# ============================================================ THE GUARD
def criterion_identifiability_preflight(rows):
    """Reusable M1 guard. PURE function of recorded row booleans only.

    Returns (dual_endpoint_usable: bool, identifiability_class: str, table).
    The 2x2 table is [[n00, n01], [n10, n11]] where the first index is
    `row.success` and the second is `row.official_success`.
    """
    n = len(rows)
    n11 = n10 = n01 = 0
    for r in rows:
        s = bool(r.get("success", False))
        o = bool(r.get("official_success", False))
        if s and o:
            n11 += 1
        elif s and not o:
            n10 += 1
        elif (not s) and o:
            n01 += 1
    n00 = n - n11 - n10 - n01
    table = [[n00, n01], [n10, n11]]
    if n < MIN_ROWS_FOR_PREFLIGHT:
        return False, "INSUFFICIENT_ROWS", table
    if n11 > 0:
        return True, "COOCCURRENCE_OBSERVED", table
    if n01 > 0 and n10 > 0:
        return False, "STRUCTURAL_ZERO_COOCCURRENCE", table
    if (n01 + n11) == 0:
        return False, "OFFICIAL_CHANNEL_ABSENT", table
    if (n10 + n11) == 0:
        return False, "PROJ_CHANNEL_ABSENT", table
    return False, "ZERO_EVENTS_ALL", table


def runner_of(label, config):
    """Runner lineage inferred from NAME / CONFIG only -- NEVER from outcomes."""
    if "R510" in label:
        return "R510"
    if "R538" in label:
        return "R538_push"
    hm = config.get("htp_mode") if isinstance(config, dict) else None
    if hm and hm != "none":
        return "R538_push_like"
    return "R510_like"


# ==================================================== STATIC SOURCE LAYER
def static_early_stop_scan():
    """Independent AST check of the OBSERVATION-WINDOW truncation hypothesis.

    v1 defect (kept in criterion_identifiability_scan_v1_DEFECT.json):
      it used `any(Break inside the If subtree)`, which reported BOTH runners
      as "breaking". That was WRONG. Source fact (read verbatim):
        510: `if hold >= HOLD_STEPS: success = True; break`
             -> unconditional, top-level break.
        538: `if hold >= HOLD_STEPS and not success:
                  success = True
                  if htp_mode != "none": push_mode = True; ...  # DO NOT break
                  else: break`
             -> the only break is inside a NESTED conditional `else` that is
                taken ONLY when htp_mode == "none". On the push path there is a
                CONTINUATION path: the same episode stays alive and keeps
                pushing, so `official_success` can still be sampled later.

    Frozen syntactic definition (written BEFORE the scan, purely structural):
      For the project-criterion branch B (test contains "hold >= HOLD_STEPS"),
      observation_window_truncated := a TOP-LEVEL `break` appears in B.body
      AFTER the `success = True` assignment. A break nested inside an inner
      conditional does NOT truncate the continuation path.
    """
    import re
    out = {}
    for key, pattern in (("510", "scripts/510_pusht_vabe*.py"),
                         ("538", "scripts/538_pusht_extrinsic*.py")):
        fs = sorted(glob.glob(os.path.join(ROOT, pattern)))
        if not fs:
            out[key] = {"source_available": False}
            continue
        p = fs[0]
        src = open(p, encoding="utf-8").read()
        tree = ast.parse(src)
        branches = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.If):
                continue
            seg = ast.get_source_segment(src, node.test) or ""
            if "hold >= HOLD_STEPS" not in seg:
                continue  # project-criterion ACHIEVEMENT branch only
            idx = None
            for i, st in enumerate(node.body):
                sseg = ast.get_source_segment(src, st) or ""
                if re.search(r"\bsuccess\s*=\s*True\b", sseg):
                    idx = i
                    break
            after = node.body[idx + 1:] if idx is not None else node.body
            top_break = any(isinstance(st, ast.Break) for st in after)
            nested = [x.lineno for x in ast.walk(node)
                      if isinstance(x, ast.Break)]
            body_src = ast.get_source_segment(src, node) or ""
            push_on = "push_mode = True" in body_src
            branches.append({
                "line": node.lineno,
                "test": seg.strip()[:120],
                "success_assignment_found": idx is not None,
                "top_level_break_after_success": top_break,
                "nested_break_lines": nested,
                "push_mode_activated_in_branch": push_on,
                "continuation_path_present": (not top_break) and push_on,
            })
        out[key] = {
            "source_available": True,
            "source": os.path.relpath(p, ROOT),
            "criterion_branches": branches,
            "n_project_criterion_branches": len(branches),
            "observation_window_truncated":
                any(b["top_level_break_after_success"] for b in branches),
            "continuation_path_present":
                any(b["continuation_path_present"] for b in branches),
        }
    return out


# ================================================================ SCAN
def scan_round(v):
    fs = sorted(glob.glob(os.path.join(SHARD_DIR, "v%d*.json" % v)))
    units = {}
    n_files = 0
    for p in fs:
        o = json.load(open(p, encoding="utf-8"))
        label = o.get("label") or os.path.basename(p)
        unit = label.rsplit("_s", 1)[0]
        cfg = o.get("config") if isinstance(o.get("config"), dict) else {}
        rows = o.get("rows", [])
        if not isinstance(rows, list):
            continue
        n_files += 1
        u = units.setdefault(unit, {
            "unit": unit,
            "runner": runner_of(label, cfg),
            "n_shards": 0,
            "n_rows": 0,
            "n_success": 0,
            "n_official": 0,
            "n_r090": 0,
            "table": [[0, 0], [0, 0]],
        })
        u["n_shards"] += 1
        u["n_rows"] += len(rows)
        for r in rows:
            s = bool(r.get("success", False))
            o_ = bool(r.get("official_success", False))
            u["n_success"] += int(s)
            u["n_official"] += int(o_)
            u["n_r090"] += int(bool(r.get("reached_090", False)))
            u["table"][int(s)][int(o_)] += 1

    for u in units.values():
        t = u["table"]
        usable, cls, _ = criterion_identifiability_preflight(
            [{"success": i == 1, "official_success": j == 1}
             for i in (0, 1) for j in (0, 1)
             for _ in range(t[i][j])])
        u["dual_endpoint_usable"] = usable
        u["identifiability_class"] = cls
        u["n_dual"] = t[1][1]
        u["dual_rate"] = round(t[1][1] / u["n_rows"], 6) if u["n_rows"] else None
        u["official_rate"] = round(u["n_official"] / u["n_rows"], 6) if u["n_rows"] else None
        u["proj_rate"] = round(u["n_success"] / u["n_rows"], 6) if u["n_rows"] else None

    ul = sorted(units.values(), key=lambda x: x["unit"])
    n_rows_all = sum(u["n_rows"] for u in ul)
    n_dual_all = sum(u["n_dual"] for u in ul)
    classes = {}
    for u in ul:
        classes[u["identifiability_class"]] = classes.get(u["identifiability_class"], 0) + 1
    runners = {}
    for u in ul:
        runners[u["runner"]] = runners.get(u["runner"], 0) + 1
    # Shard filenames are prefixed v376..v393, but the PROJECT version labels
    # are v3.76..v3.93. Use the latter so certificates match every other
    # frozen artifact (v1 used "v3.%d" % v, producing the wrong "v3.389").
    return {
        "round": "v3.%d" % (v - 300),
        "n_shards": n_files,
        "n_rows": n_rows_all,
        "n_units": len(ul),
        "n_dual_rows": n_dual_all,
        "dual_rate_all_rows": round(n_dual_all / n_rows_all, 6) if n_rows_all else None,
        "class_counts": classes,
        "runner_counts": runners,
        "n_units_dual_usable": sum(1 for u in ul if u["dual_endpoint_usable"]),
        "n_units_dual_unusable": sum(1 for u in ul if not u["dual_endpoint_usable"]),
        "units": ul,
    }


# ================================================================ FIGURE
def make_figure(scan):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    os.makedirs(FIG_DIR, exist_ok=True)
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9), dpi=300)

    xs = [s["round"].replace("v3.", "") for s in scan]
    rates = [100.0 * (s["dual_rate_all_rows"] or 0.0) for s in scan]
    colors = ["#c0392b" if s["n_units_dual_usable"] == 0 else "#2471a3"
              for s in scan]
    ax.bar(range(len(xs)), rates, color=colors, width=0.68)
    ax.set_xticks(range(len(xs)))
    ax.set_xticklabels(xs, rotation=70, fontsize=6.2)
    ax.set_ylabel("DUAL co-occurrence rate over all rows (%)", fontsize=8.5)
    ax.set_title("(a) 18 frozen rounds: is the DUAL endpoint observable?",
                 fontsize=9.5, fontweight="bold")
    ax.grid(axis="y", alpha=0.3, linewidth=0.5)
    ax.tick_params(axis="y", labelsize=7.5)
    for i, s in enumerate(scan):
        if s["n_units_dual_usable"] == 0 and rates[i] == 0.0:
            ax.text(i, 1.2, "ZERO", ha="center", va="bottom",
                    fontsize=5.8, color="#c0392b", fontweight="bold")
    # Visual-review round 1 found the in-axes legend box overlapping the tops
    # of the first bars. Move it OUT of the axes into the reserved figure-space
    # above the left panel, as one compact line. Data/encoding unchanged.
    fig.text(0.125, 0.945,
             "blue: >=1 unit with observed co-occurrence      |      "
             "red: NO usable dual endpoint in ANY unit",
             fontsize=6.6, ha="left", va="top", color="#333")

    # 2x2 contingency comparison: a structurally-zero unit vs a usable unit
    def pick(rd, want_usable):
        s = next(x for x in scan if x["round"] == rd)
        for u in s["units"]:
            if u["dual_endpoint_usable"] == want_usable and u["n_rows"] >= 10:
                return rd, u
        return rd, None

    rd_a, u_a = pick("v3.89", False)
    rd_b, u_b = pick("v3.85", True)
    panels = [(rd_a, u_a, "510 runner (early break)"),
              (rd_b, u_b, "538+push runner (bank & continue)")]
    # Two annotated 2x2 grids drawn as compact text tables inside ax2.
    ax2.axis("off")
    ax2.set_title("(b) 2x2 co-occurrence structure (row.success x official)",
                  fontsize=9.5, fontweight="bold")
    for k, (rd, u, title) in enumerate(panels):
        x0 = 0.02 + k * 0.51
        if u is None:
            ax2.text(x0, 0.5, "%s\nNO MATCHING UNIT" % rd, fontsize=8)
            continue
        t = u["table"]
        ax2.text(x0, 0.92, "%s  %s" % (rd, title), fontsize=7.6,
                 fontweight="bold", va="top")
        ax2.text(x0, 0.80, u["identifiability_class"], fontsize=6.6,
                 color="#c0392b" if not u["dual_endpoint_usable"] else "#2471a3",
                 va="top")
        rows_txt = [
            ["", "off=0", "off=1"],
            ["succ=0", str(t[0][0]), str(t[0][1])],
            ["succ=1", str(t[1][0]), str(t[1][1])],
        ]
        for ri, row in enumerate(rows_txt):
            for ci, val in enumerate(row):
                ax2.text(x0 + ci * 0.135, 0.62 - ri * 0.12, val,
                         fontsize=7.2, va="top",
                         fontweight="bold" if (ri == 2 and ci == 2) else "normal",
                         color="#c0392b" if (ri == 2 and ci == 2
                                            and not u["dual_endpoint_usable"])
                         else "black")
        ax2.text(x0, 0.20, "n_rows=%d\ndual usable = %s" %
                 (u["n_rows"], u["dual_endpoint_usable"]), fontsize=6.8, va="top")

    fig.text(0.5, 0.012,
             "M1 ZERO-EPISODE DIAGNOSTIC | retrospective, NOT an adjudication | "
             "identifiability is NOT evidence of an effect | no frozen verdict changed, "
             "no p-value computed",
             ha="center", fontsize=6.4, color="#444")
    fig.subplots_adjust(bottom=0.20, wspace=0.28, top=0.88)
    out = os.path.join(FIG_DIR, "fig_m1_identifiability_landscape.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    return out


# ================================================================ REPORT
def write_report(scan, cert, fig_rel):
    zero = [s["round"] for s in scan if s["n_units_dual_usable"] == 0]
    all_usable = [s["round"] for s in scan if s["n_units_dual_unusable"] == 0]
    mixed = [s["round"] for s in scan
             if s["n_units_dual_usable"] > 0 and s["n_units_dual_unusable"] > 0]
    st = cert["static_source_layer"]
    lines = [
        "# M1 判据可识别性预检协议（零 episode · 可复用方法学工具）",
        "",
        "> 生成时间：%s（UTC）。**零 episode、零新统计量、零 p 值、零确认集使用**；"
        "只读已公开的冻结分片。本产物是 **RETROSPECTIVE / DIAGNOSTIC / EXPLORATORY** "
        "方法学工具，**不是裁决、不是 Tier、不是复制声明**。" % cert["created_utc"],
        "",
        "## 1. 为什么需要这个工具",
        "",
        "PJ7 自 v3.68 起把主终点冻结为 `genuine_dual_criterion_cooccurrence = "
        "row.success AND row.official_success`，并在 v3.76–v3.93 的 18 个盲测轮次上"
        "使用了它。直到 v3.89 的零 episode 审计与 v3.90 / v3.93 的前瞻实验才证明："
        "在原始 510 runner 上，项目判据达成步执行 `break`，episode 立刻终止，"
        "`info['is_success']` 只在**被截断的观测窗口**内被采样，因此 dual 的两个分量"
        "在该 runner 上**结构性互斥、零共现**。v3.93 的反事实回放进一步把这一归因"
        "做成可证伪的前瞻结果：施加 510 式早停后，538 的 dual 率由 0.26250 / 0.21875"
        "降为 0 / 0。",
        "",
        "18 轮之后才理解测量结构，这是本项目最昂贵的方法学教训。本工具把它固化为"
        "**任何后续评估在使用 dual 终点前必须先通过的预检**，可直接移植到别的"
        "机器人/模仿学习评估流程。",
        "",
        "## 2. 预检规则（扫描前冻结，纯函数，不看任何效应/裁决字段）",
        "",
        "```python",
        "def criterion_identifiability_preflight(rows):",
        "    # rows: already-recorded episode rows, each with the two booleans",
        "    n11 = # count(success AND official_success)",
        "    n10 = # count(success AND NOT official_success)",
        "    n01 = # count(NOT success AND official_success)",
        "    if n_rows < 10:            return False, 'INSUFFICIENT_ROWS'",
        "    if n11 > 0:                return True,  'COOCCURRENCE_OBSERVED'",
        "    if n01 > 0 and n10 > 0:   return False, 'STRUCTURAL_ZERO_COOCCURRENCE'",
        "    if n01 + n11 == 0:        return False, 'OFFICIAL_CHANNEL_ABSENT'",
        "    if n10 + n11 == 0:        return False, 'PROJ_CHANNEL_ABSENT'",
        "    return False, 'ZERO_EVENTS_ALL'",
        "```",
        "",
        "**护栏语义**：返回 `False` 时，该批数据**不得**用于 dual 终点裁决；"
        "必须换用可识别判据或修复观察窗口。规则只依赖 2×2 计数，**不能**"
        "被结果调参、不能事后挑阈值、不能把阴性改判。",
        "",
        "## 3. 静态源码层（与数据层独立互证）",
        "",
        "定义（扫描前冻结、纯语法）：在项目判据达成分支 `hold >= HOLD_STEPS` 里，"
        "若 `success = True` 之后出现**顶层** `break`，则观察窗口被截断；"
        "嵌套条件分支里的 `break` 不算——它仍留下一条继续执行路径。",
        "",
        "| runner | 源码 | 判据分支数 | `success=True` 后顶层 break | 嵌套 break 行 | push 继续路径 | 观察窗口截断 |",
        "|---|---|---|---|---|---|---|",
    ]
    for k in ("510", "538"):
        d = st.get(k, {})
        bs = d.get("criterion_branches", [])
        top = any(b["top_level_break_after_success"] for b in bs)
        nested = [n for b in bs for n in b["nested_break_lines"]]
        lines.append("| %s | `%s` | %d | %s | %s | %s | **%s** |" %
                     (k, d.get("source", "N/A"), len(bs), top,
                      nested or "[]", d.get("continuation_path_present", "N/A"),
                      d.get("observation_window_truncated", "N/A")))
    lines += [
        "",
        "源码事实（逐字）：510 在 `hold >= HOLD_STEPS` 后 `success = True; break`；"
        "538 在同一分支里把 `success` **bank** 下来，仅当 `htp_mode == \"none\"` 才 "
        "`break`，push 模式执行 `push_mode = True` 并注释 "
        "「bank the project success but DO NOT break / Keep the SAME episode "
        "alive and keep pushing」。因此 v1 检测器把 538 也标成 break 是**错误的**："
        "该缺陷快照保留在 `criterion_identifiability_scan_v1_DEFECT.json`，"
        "逐节点证据在 `1257b_static_diagnosis.py`，不静默改绿。",
        "",
        "## 4. 18 轮全量扫描结果（只读冻结分片）",
        "",
        "| 轮次 | 分片 | 行 | 单元 | dual 行 | dual 率 | 可用单元 | 不可用单元 | runner 谱系 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in scan:
        lines.append("| %s | %d | %d | %d | %d | %.4f | %d | %d | %s |" %
                     (s["round"], s["n_shards"], s["n_rows"], s["n_units"],
                      s["n_dual_rows"], s["dual_rate_all_rows"] or 0.0,
                      s["n_units_dual_usable"], s["n_units_dual_unusable"],
                      ", ".join("%s:%d" % kv for kv in sorted(s["runner_counts"].items()))))
    lines += [
        "",
        "- **全部单元都不可用**（dual 结构性不可识别）：%s" % (", ".join(zero) or "无"),
        "- **全部单元都可用**：%s" % (", ".join(all_usable) or "无"),
        "- **混合**（同一轮内 510 与 538 并存）：%s" % (", ".join(mixed) or "无"),
        "",
        "扫描合计：**%d 分片 / %d 行 / %d 单元**，"
        "其中 `%d` 个单元通过预检、`%d` 个未通过。" %
        (cert["totals"]["n_shards"], cert["totals"]["n_rows"],
         cert["totals"]["n_units"], cert["totals"]["n_units_usable"],
         cert["totals"]["n_units_unusable"]),
        "",
        "## 5. 它如何回答「为什么只有一次正分」（不粉饰）",
        "",
        "1. **唯一 Tier 1 正向**是 v3.54：`LBX_FROZEN 17/20 (85%)` vs "
        "`OCVC_10_DRBH 7/20 (35%)`，McNemar `p=0.012939`，4/4 PASS。该确认集"
        "只用过一次，之后**禁止**再用于调参或重新判分。v3.89 冻结裁决的 "
        "`scientific_position.nine_rounds_experiment_A_verdict` 明确写为 "
        "`NO_REPLICATION_OF_V354_ON_FRESH_SEEDS (9/9 rounds v3.76-v3.84)`——"
        "九轮精确对应 **v3.76–v3.84**，不是 v3.85。",
        "2. v3.76–v3.84 这九轮的 dual 率均非零（本扫描：0.07454–0.22546），"
        "其中 v3.82 / v3.83 的 18/18 单元全部观测到共现。因此这些阴性**不是**"
        "由 510 式观察窗口截断造成的测量假象；M1 只把「测量结构可识别」这一前提"
        "显式化，**不**把它们改判为阳性，也**不**宣称它们是「扎实真阴性」——"
        "可识别只说明「能测」，不说明「测得多准」。",
        "   - 必须如实标注例外：v3.76–v3.80 各有 1 个单元因行数不足被判 "
        "`INSUFFICIENT_ROWS`；v3.81 有 6/18 单元不可用（5 个 "
        "`OFFICIAL_CHANNEL_ABSENT`、1 个 `STRUCTURAL_ZERO_COOCCURRENCE`）；"
        "v3.84 有 1 个 `OFFICIAL_CHANNEL_ABSENT`。这些单元**不得**用于 dual 终点裁决。"
        "`OFFICIAL_CHANNEL_ABSENT` 仅表示「该批次官方通道无事件」，"
        "**不能**据此区分是能力问题还是测量问题——这正是 M1 的能力边界。",
        "3. v3.89 的冻结裁决是 `INCONCLUSIVE_LOW_POWER`（kind："
        "「POWER-CALIBRATED LARGER-SAMPLE REPLICATION OF v3.54; "
        "EXPLORATORY, NOT A TIER」），`runner_used = scripts/510_pusht_vabe.py`、"
        "`htp_mode_applied = NONE`。本扫描显示其 4 个单元 / 1280 行的 dual 共现为 "
        "**0**，全部为 `STRUCTURAL_ZERO_COOCCURRENCE`（`n10` 与 `n01` 均非零，"
        "即两个通道各有事件却零共现）。冻结裁决当时已在 `floor_guard` 中如实记录 "
        "「PRIMARY baseline success AND official_success == 0」并判 `non_nominable`，"
        "且在 `scientific_position` 中列明 low power 的四条禁止；"
        "但**当时并未识别其结构性成因**（510 早停导致观察窗口截断），"
        "该成因直到 v3.90 / v3.93 的前瞻实验才被证明。"
        "所以它既不能被解释为「效应低于检测限」，也不能被解释为「效应不存在」——"
        "它是**测不到**。M1 是回顾性注释，不改动 v3.89 的冻结文本。",
        "4. v3.90 在**两个全新独立池**（RI1 / RI2）上用可通约的 `row.success` "
        "（C_PROJ）判据得到 `+0.14375 / +0.15625`，Holm p "
        "`0.0096046 / 0.0040634`；但冻结裁决在每个次级项中标 "
        "`descriptive_only=true`、`no_tier_decision=true`，且 "
        "`no_tier1_nomination=true`。**本工具不改变该标注，不升级 Tier，"
        "不构造新的能力主张。**",
        "5. 一个额外的方法学互证：v3.90 / v3.92 / v3.93 每轮都同时包含 "
        "R510 与 R538_push 单元；本扫描在**零 episode、零 p 值**下独立观察到 "
        "R510 单元全部 `STRUCTURAL_ZERO_COOCCURRENCE`、R538_push 单元全部 "
        "`COOCCURRENCE_OBSERVED`（v3.90 为 4+4、v3.92 为 4+4、v3.93 为 2+2），"
        "与 v3.90 冻结裁决 `RUNNER_LINEAGE_DETERMINES_CRITERION_IDENTIFIABILITY` "
        "方向一致。这是**一致性注释**，不是新的显著性检验，也不是复制声明。",
        "",
        "## 6. 诚实边界（答辩必读）",
        "",
        "- **可识别 ≠ 有效应；不可识别 ≠ 有效应。** 本工具只判断「能否测」，"
        "不判断「有没有效」。",
        "- 不改任何冻结 verdict、不改任何历史 Tier、不重跑、不重算 p、不 pooled、"
        "不做跨轮推断、不用确认集、不做 optional stopping。",
        "- `capability_claim=False`、`not_a_tier=True`、"
        "`does_not_convert_any_negative_into_positive=True`。",
        "- 可部署策略仍是 **45/60 = 75%**（Wilson [0.6277, 0.8422]），教师上界 "
        "**54/60 = 90%** 且不可部署；v3.54 历史 TIER-1 不变。",
        "- 这是**回顾性诊断**：为了不违反预注册纪律，所有分类结果都只是"
        "方法学注释，**不进入任何裁决链**。",
        "",
        "## 7. 可复现产物",
        "",
        "- 检查器：`scripts/1257_criterion_identifiability_checker.py`",
        "- 独立复核：`scripts/1258_m1_independent_verify.py`",
        "- 证书：`results/identifiability_m1/criterion_identifiability_scan.json`",
        "- 300 DPI 图：`%s`" % fig_rel,
        "",
    ]
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "CRITERION_IDENTIFIABILITY_PROTOCOL_M1.md"),
              "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ================================================================ MAIN
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scan = [scan_round(v) for v in ROUNDS]
    static = static_early_stop_scan()
    totals = {
        "n_rounds": len(scan),
        "n_shards": sum(s["n_shards"] for s in scan),
        "n_rows": sum(s["n_rows"] for s in scan),
        "n_units": sum(s["n_units"] for s in scan),
        "n_units_usable": sum(s["n_units_dual_usable"] for s in scan),
        "n_units_unusable": sum(s["n_units_dual_unusable"] for s in scan),
        "n_dual_rows": sum(s["n_dual_rows"] for s in scan),
    }
    cert = {
        "all_pass": None,
        "all_pass_note": ("M1 intentionally does NOT self-assert all_pass; the "
                          "independent verifier 1258 recomputes every 2x2 "
                          "classification and the static AST layer from scratch "
                          "and emits m1_independent_verify.json"),
        "boundaries": {
            "capability_claim": False,
            "changes_any_frozen_verdict": False,
            "does_not_convert_any_negative_into_positive": True,
            "identifiability_is_not_evidence_of_effect": True,
            "no_confirmation_set_used": True,
            "no_cross_round_inference": True,
            "no_optional_stopping": True,
            "no_pooled_p": True,
            "non_identifiability_is_not_evidence_of_effect": True,
            "not_a_tier": True,
            "p_value_computed": False,
            "retrospective_diagnostic_exploratory": True,
        },
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "episodes_run_by_this_script": 0,
        "fresh_seeds_consumed": 0,
        "guard_rule": {
            "min_rows": MIN_ROWS_FOR_PREFLIGHT,
            "rule_frozen_before_scan": True,
            "classes": ["INSUFFICIENT_ROWS", "COOCCURRENCE_OBSERVED",
                        "STRUCTURAL_ZERO_COOCCURRENCE",
                        "OFFICIAL_CHANNEL_ABSENT", "PROJ_CHANNEL_ABSENT",
                        "ZERO_EVENTS_ALL"],
        },
        "certificate_version": "v3",
        "kind": "M1 CRITERION IDENTIFIABILITY SCAN (ZERO-EPISODE METHOD)",
        "no_frozen_file_modified": True,
        "rounds": scan,
        "scientific_changes": "NONE",
        "static_source_layer": static,
        "totals": totals,
        "version_history": [
            {"version": "v1", "exit_code": 1, "resolved": True,
             "defect": ("round label built as 'v3.%d' % v -> 'v3.389', while "
                        "pick() used project version 'v3.89'; StopIteration, "
                        "and the labels disagreed with every other frozen artifact"),
             "snapshot": "results/identifiability_m1/criterion_identifiability_scan_v1_DEFECT.json"},
            {"version": "v2", "exit_code": 0, "resolved": True,
             "defect": ("static AST layer used any(Break inside the If subtree), "
                        "falsely reporting BOTH runners as breaking; contradicts "
                        "the frozen v3.92/v3.93 source attribution"),
             "diagnosis": "scripts/1257b_static_diagnosis.py",
             "snapshot": "results/identifiability_m1/criterion_identifiability_scan_v2_STATIC_DEFECT.json"},
            {"version": "v3", "exit_code": 0, "resolved": True,
             "change": ("round labels = v3.76..v3.93; static layer distinguishes "
                        "top-level break from nested conditional break; report "
                        "claims re-checked verbatim against frozen verdict JSONs")},
        ],
        "zero_new_statistics": True,
        "zero_new_p_values": True,
    }
    with open(os.path.join(OUT_DIR, "criterion_identifiability_scan.json"),
              "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=2)
    fig = make_figure(scan)
    fig_rel = os.path.relpath(fig, ROOT)
    write_report(scan, cert, fig_rel)

    print("M1 SCAN: %d rounds / %d shards / %d rows / %d units" %
          (totals["n_rounds"], totals["n_shards"], totals["n_rows"],
           totals["n_units"]))
    print("usable units = %d, unusable = %d, dual rows = %d" %
          (totals["n_units_usable"], totals["n_units_unusable"],
           totals["n_dual_rows"]))
    for s in scan:
        print("  %s: dual_rate=%.5f usable=%d/%d runners=%s" %
              (s["round"], s["dual_rate_all_rows"] or 0.0,
               s["n_units_dual_usable"], s["n_units"], s["runner_counts"]))
    print("static:", {k: {"window_truncated": v.get("observation_window_truncated"),
                          "continuation_path": v.get("continuation_path_present"),
                          "branches": v.get("n_project_criterion_branches")}
                      for k, v in static.items()})
    print("figure:", fig_rel)


if __name__ == "__main__":
    main()
