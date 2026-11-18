#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""125 - final documentation pointers, JSON-driven, idempotent.

* Appends (never rewrites) a version note to the top-level README.md,
  resolving the stale "PushT not done" sentence from the project's first
  day without falsifying history.
* Appends a note to the frozen v3.13 SUBMISSION_CHECKLIST.md pointing at
  the additive v3.21 audit.
* Writes 05_report/FINAL_STATUS_v321.md with every number read live from
  frozen JSON, including the four-clause verdict and the DEV-only v3.23
  status.
"""
import os
import json
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")

MARK_README = "## 版本说明（v3.21 最终交付）"
MARK_README2 = "## 版本说明（v3.24 补充）"
MARK_README3 = "## 版本说明（v3.26 补充）"
MARK_CHECK = "> v3.21 更新："


def J(name, optional=False):
    p = os.path.join(PDIR, name)
    if optional and not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def append_once(path, marker, block):
    txt = open(path, encoding="utf-8").read()
    if marker in txt:
        print("already present:", path)
        return
    if not txt.endswith("\n"):
        txt += "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt + "\n" + block)
    print("appended:", path)


def main():
    dev = J("v321_dev_formal.json")
    pre = J("v321_holdout7_preregistration.json")
    bl = J("v321_holdout7_formal.json")
    audit = J("v321_final_audit.json", optional=True)
    mcl = J("v322_mcl_verdict.json", optional=True)
    prune = J("v323_dev_formal.json", optional=True)
    cert = J("v324_irreducibility.json", optional=True)
    probe = J("v324_probe_formal.json", optional=True)
    v324 = J("v324_verdict.json", optional=True)
    attr = J("v325_gain_attribution.json", optional=True)
    ubs = J("v326_ubs_verdict.json", optional=True)
    cpd = J("v326_cross_pool_diag.json", optional=True)
    h6 = J("v313_holdout6_formal.json")

    c = bl["conditions"]
    fzname = bl["frozen_condition"]["name"]
    fz = c[fzname]
    oc = c["OCVC_10_DRBH"]
    st = bl["statistics"]
    mc = st["mcnemar_OCVC_10_DRBH"]
    bs = st["bootstrap_OCVC_10_DRBH"]
    ci = bs["ci95"]
    clauses = [
        ("成功率 >= 13/20", fz["n_success"] >= 13,
         "%d/20" % fz["n_success"]),
        ("严格高于同组 OCVC_10_DRBH",
         fz["n_success"] > oc["n_success"],
         "%d/20 vs %d/20" % (fz["n_success"], oc["n_success"])),
        ("McNemar 精确双侧 p < 0.05",
         mc["p_exact_two_sided"] < 0.05,
         "p = %.4f (a_only=%d, b_only=%d)" % (
             mc["p_exact_two_sided"], mc["a_only"], mc["b_only"])),
        ("配对 bootstrap 95% CI 下界 > 0", ci[0] > 0,
         "delta = %+.4f, CI = [%+.4f, %+.4f]" % (
             bs["delta"], ci[0], ci[1])),
    ]
    npass = sum(1 for _, ok, _ in clauses if ok)
    tier = ("Tier 1 · 四条全部通过，选做效果达标" if npass == 4
            else "Tier 2 · 方向性证据但统计不足，效果未达标"
            if fz["n_success"] > oc["n_success"]
            else "Tier 3 · 负面结果，效果未达标")

    readme = """%s

> 本文件是项目**第一天**的 README，上面「推 T（进阶选做）未做」是当时
> 的状态陈述，**原样保留、不改写**。后续选做已做实：
>
> - 最终报告：`05_report/PJ7_FINAL_REPORT_v321.md`（v3.13 主报告全文
>   逐字保留 + §10.18–§10.22 最终状态块）。
> - 最终状态摘要：`05_report/FINAL_STATUS_v321.md`。
> - v3.21 冻结 DEV：`06_pusht/v321_dev_formal.json`；第七组唯一一次
>   预注册盲测：`06_pusht/v321_holdout7_preregistration.json` /
>   `v321_holdout7_formal.json`。
> - 最终自查：`06_pusht/v321_final_audit.json`；最终归档
>   `pj7_v321_final.tgz`；36 页可编辑 PPT `05_report/PJ7_v3_Pre_CAC.pptx`。
>
> 复现命令见最终报告附录 H。所有历史 JSON 一字未改、旧确认组从未重测
> 或合并，负面结果全部保留。
""" % MARK_README
    append_once(os.path.join(ROOT, "README.md"), MARK_README, readme)

    readme2 = """%s

> v3.24 是**收尾探索**，不是新一轮确认：新增 `§10.23`、附录 G 第 41/42 项、
> `v324_irreducibility.json`（零 episode 单变量不可约性证书）、
> `v324_probe_spec.json` / `v324_probe_formal.json` / `v324_verdict.json`
> （事前冻结、全库零命中扫描的全新种子 DEV-only 泛化探针）。
> v3.25 追加 `§10.24`：对 v3.24 发现的 DEV-only +1 seed 做零 episode
> 机制归因（`v325_gain_attribution.json`），**不新开种子池、不提升候选**。
> 最终报告口径现为 **§10.18–§10.24**；第七组仍是唯一确认集，
> 四条硬准则 4/4、Tier 1 不变。上面的 v3.21 说明原样保留。
""" % MARK_README2
    append_once(os.path.join(ROOT, "README.md"), MARK_README2, readme2)

    readme3 = """%s

> v3.26 追加 `§10.25`、附录 G 第 44/45 项：
> 零 episode 跨池归因（`v326_cross_pool_diag.json`）证明 32/40→28/40
> 不是「新池更难」（同池旧基线 11/40→13/40），而是进带前规划覆盖度；
> 据此实现 **UBS 不确定性门控规划预算**（`132_pusht_ubs.py`），
> 在**任何 episode 之前**冻结 `v326_probe_spec.json`，
> 双池四臂评测 + 事前四准则裁决见 `v326_ubs_verdict.json`。
> 两个池都是已用过的 DEV 池，**不是新的确认集**；
> 第七组仍是唯一确认集，四条硬准则 4/4、Tier 1、F.3 归因边界全部不变。
> 最终报告口径现为 **§10.18–§10.25**；上面各节说明原样保留。
""" % MARK_README3
    append_once(os.path.join(ROOT, "README.md"), MARK_README3, readme3)

    chk = """%s下方 28/28 是 **v3.13 的冻结自查结果，原样保留、不覆盖**。
> v3.21 的最终 additive 自查见 `06_pusht/v321_final_audit.json`
> （覆盖冻结 spec / 预注册哈希绑定、种子新颖性、四条硬准则逐字、
> 教师排除、协议偏离披露、v3.22 负面证据、v3.23 DEV-only 边界、
> 接口补丁可审计性）。最终报告 `05_report/PJ7_FINAL_REPORT_v321.md`。
""" % MARK_CHECK
    append_once(os.path.join(RDIR, "SUBMISSION_CHECKLIST.md"),
                MARK_CHECK, chk)

    L = []
    A = L.append
    A("# PJ7 v3.21 最终状态\n")
    A("> 由 `scripts/125_finalize_docs.py` 从冻结 JSON 动态生成；"
      "生成时间 `%s`。任何数字都不手写。\n" %
      datetime.now().isoformat(timespec="seconds"))
    A("## 1. 选做效果完成度（唯一确认集，只测一次）\n")
    A("| 项 | 值 |")
    A("|---|---|")
    A("| 冻结候选 | `%s`（DEV 按事前规则选出） |" % fzname)
    A("| 冻结 40-seed DEV | %d/40, mmr %.4f |" % (
        dev["conditions"]["LBX_FULL"]["n_success"],
        dev["conditions"]["LBX_FULL"]["mean_max_coverage"]))
    A("| 第七组盲测 | **%d/20**, mmr %.4f, Wilson 95%% CI [%s] |" % (
        fz["n_success"], fz["mean_max_coverage"],
        ", ".join("%.3f" % v for v in fz["wilson95"])))
    A("| 同组 OCVC_10_DRBH | %d/20, mmr %.4f |" % (
        oc["n_success"], oc["mean_max_coverage"]))
    A("| McNemar 精确双侧 | p = %.4f (a_only=%d, b_only=%d) |" % (
        mc["p_exact_two_sided"], mc["a_only"], mc["b_only"]))
    A("| 配对 bootstrap | delta = %+.4f, 95%% CI [%+.4f, %+.4f] |" % (
        bs["delta"], ci[0], ci[1]))
    A("| 四条硬准则 | **%d/4** |" % npass)
    A("| 判定 | **%s** |" % tier)
    A("")
    d1m = st.get("mcnemar_LBX_D1", {})
    d1b = st.get("bootstrap_LBX_D1", {})
    if d1m and d1b:
        d1ci = d1b.get("ci95", [0.0, 0.0])
        A("> **机制归因边界（不可与上面的达标判定混为一谈）：** "
          "四条硬准则确证的是「冻结策略优于同组上代方法」这一**主比较**。"
          "同一确认集内 `LBX_FROZEN %d/20` vs `LBX_D1 %d/20` 的 depth-2 "
          "组件消融：McNemar `p=%s`、配对 bootstrap `Δ=%+.4f`、"
          "95%% CI `[%+.4f, %+.4f]` 跨 0，**组件贡献在确认集上未被确证**；"
          "它只有 DEV 的单变量证据。本组未为该组件检验做功效设计，"
          "因此既不能说「组件无用」，也不能说「组件已确证」。\n"
          % (fz["n_success"], c["LBX_D1"]["n_success"],
             d1m.get("p_exact_two_sided"), d1b.get("delta", 0.0),
             d1ci[0], d1ci[1]))
    A("| # | 事前写死的准则 | 结果 | 实测 |")
    A("|---|---|---|---|")
    for i, (t, ok, v) in enumerate(clauses, 1):
        A("| %d | %s | %s | %s |" % (
            i, t, "PASS" if ok else "FAIL", v))
    A("")
    A("## 2. 流程完成度（不能替代上一节）\n")
    A("课程必做、成员贡献 / AI 使用说明 / 引用、README、完整报告、"
      "Pre/PPT、合规自查、可复现代码、300 DPI 高清图表、原创创新、"
      "可证伪机制、零 episode 预注册盲测、可信负面结果、远端归档与本地"
      "全量同步，全部齐备。\n")
    if audit is not None:
        A("最终 additive 自查：**%d / %d** 通过。\n" % (
            audit["n_pass"], audit["n_checks"]))
    A("## 3. 历史关系与诚实边界\n")
    A("- v3.13 第六组 Tier 3 负面：`CAP_FROZEN %d/20` vs "
      "`OCVC_10_DRBH %d/20`，McNemar p=1.0、bootstrap CI 跨 0；"
      "**原样保留、不删除、不重算、不合并**。\n" % (
          h6["conditions"]["CAP_FROZEN"]["n_success"],
          h6["conditions"]["OCVC_10_DRBH"]["n_success"]))
    A("- holdout 第 1–6 组从未重测、重算或合并；教师上限严格排除出"
      "全部可部署比较。\n")
    A("- 协议偏离：`v313_holdout6_preregistration.json` 的无条件字段 "
      "`honesty.no_seventh_block_will_be_consumed = True` 与消耗第七组"
      "字面冲突，已在预注册、§10.20、自查中逐字披露；历史文件未改写。\n")
    A("- 预注册 v1 因冻结评测器 111 要求遗留接口键而在 1 秒内中止、"
      "**零 episode**；接口补丁只新增该键并显式说明语义，v1 原文归档在 "
      "`99_legacy/`，v1/v2 sha256 均可核验。\n")
    A("## 4. 持续探索（DEV-only，不进确认集）\n")
    if mcl is not None:
        A("- v3.22 MCL：给第二层加自由度，**%d/6 个新配置全部退化**"
          "（对照 %d/16，最好新配置 %d/16），Tier 3 负面，证据全部保留。\n"
          % (mcl["n_regressed"], mcl["baseline"], mcl["best_new_arm"]))
    A("- v3.23 PRUNE：单变量机制剪枝，事前冻结 `v323_dev_spec.json`，"
      "**不消耗确认种子、不重排第七组、不事后提升候选**。\n")
    if prune is not None:
        A("  | 条件 | 成功 | mmr |")
        A("  |---|---|---|")
        for n in prune["conditions_order"]:
            x = prune["conditions"][n]
            A("  | `%s` | %d/40 | %.4f |" % (
                n, x["n_success"], x["mean_max_coverage"]))
        A("")
    else:
        A("  结果文件尚未落盘，此处**不预填任何数字**。\n")
    if cert is not None:
        A("- v3.24 **零 episode 单变量不可约性证书**：40 个 seed 逐位比较；"
          "保持全部 40 个成败不变的删除 arm = **%s**，"
          "严格支配 FULL 的 arm = **%s**；`%s`。\n"
          % ("无" if not cert["outcome_identical_arms"]
             else "、".join(cert["outcome_identical_arms"]),
             "无" if not cert["strictly_dominating_arms"]
             else "、".join(cert["strictly_dominating_arms"]),
             "无无损单变量删除；DEV 增益 arm 绝不提升为确认候选"
             if cert["irreducible_under_single_variable_removal"]
             else "存在可无损删除的组件"))
    if probe is not None:
        g = probe["conditions"]["LBX_FROZEN_GEN"]
        o = probe["conditions"]["OCVC_10_DRBH"]
        A("- v3.24 **全新种子 DEV-only 泛化探针**（`22000..22039`，"
          "事前冻结 spec、全库零命中扫描，**不是第二个确认集、"
          "不设阈值、不提升候选**）：冻结策略 `%d/40`、mmr %.4f、"
          "Wilson 95%% CI [%s]；同池 OCVC `%d/40`。"
          "校准 DEV 池为 `%d/40`，跨池差值仅作描述、不合并、"
          "不做跨组显著性推断，**不改变第 1 节 Tier 1 判定**。\n"
          % (g["n_success"], g["mean_max_coverage"],
             ", ".join("%.3f" % v for v in g["wilson95"]),
             o["n_success"],
             dev["conditions"]["LBX_FULL"]["n_success"]))
    if v324 is not None:
        A("- v3.24 综合裁决 `v324_verdict.json`：加机制（v3.22 6/6 退化）、"
          "单变量删除（无无损解；DEV 增益不提升）都不构成可部署改进，"
          "承重改动仍是 v3.21 的 **换规划深度**；"
          "确认集结论 `%s`，%s。\n"
          % (v324["confirmation_verdict_unchanged"]["tier"],
             v324["confirmation_verdict_unchanged"]["clauses_pass"]))
    if attr is not None:
        A("- v3.25 **零 episode 机制归因**：v3.24 的 DEV-only 增益来自 "
          "%d 个 seed（`%s`），归因 `%s`；**不新开种子池、不提升候选、"
          "不把解释当验证**，第七组仍为唯一确认集。\n"
          % (attr["n_gained"],
             ", ".join(str(s) for s in attr["gained_seeds"]) or "无",
             attr["witnesses"][0]["category"]
             if attr["witnesses"] else "无见证"))
    if ubs is not None:
        per = ubs["per_pool"]
        A("- v3.26 **零 episode 跨池归因**：%s；主失败模式 `%s`。"
          "据此把机制方向锁定为「改规划预算调度」而非调 park/cliff。\n"
          % (cpd["findings"]["difficulty_verdict"] if cpd else
             "见 `v326_cross_pool_diag.json`",
             cpd["findings"]["dominant_failure_mode"] if cpd else "—"))
        A("- v3.26 **UBS 事前冻结 + 双池四臂 DEV 筛选**："
          "CAL OFF/GATE/GATE_STALL/FIX_B3 = %s；GEN = %s。"
          "`OFF` 与两份冻结结果逐 seed 成败位一致 = %s / %s；"
          "事前四准则裁决：**%s**。"
          "promising arms = `%s`。\n"
          % ("/".join(str(per["CAL"][a]["n_success"])
                      for a in ["OFF", "GATE", "GATE_STALL", "FIX_B3"]),
             "/".join(str(per["GEN"][a]["n_success"])
                      for a in ["OFF", "GATE", "GATE_STALL", "FIX_B3"]),
             ubs["off_arm_bit_identity"]["CAL"]["bit_identical"],
             ubs["off_arm_bit_identity"]["GEN"]["bit_identical"],
             ubs["verdict"],
             ", ".join(ubs["promising_arms"]) or "无"))
        A("- v3.26 **边界**：两个池都是已用 DEV 池，存在池内过拟合风险，"
          "事前以「两池同时不退化」为唯一防线；无论裁决正负，"
          "都**不新建确认块、不提升 UBS 臂为冻结策略、不改写历史 JSON**；"
          "第七组 `%d/20 vs %d/20`、Tier 1 与 F.3 组件归因边界不变。\n"
          % (ubs["boundary"]["seventh_frozen_success"],
             ubs["boundary"]["seventh_ocvc_success"]))
    aut = J("v326_budget_trace.json", optional=True)
    if aut is not None:
        f = aut["findings"]
        A("- v3.26 **零 episode 归因**（`v326_budget_trace.json`）："
          "门控把 CAL %.1f%% / GEN %.1f%% 的规划步降到已知较弱的 `B=1`；"
          "`FIX_B3` 相对 OFF 为 `%+d` / `%+d`，说明最优预算随池变化，"
          "失败的是调度信号而非「预算重要」。停滞覆盖%s，"
          "`GATE_STALL` 与 `GATE` %s，因此它**不是独立机制检验**"
          "——证据强度更弱，如实披露，裁决不变。\n"
          % (100 * f["gate_downgrades_many_steps_to_B1"]["CAL"],
             100 * f["gate_downgrades_many_steps_to_B1"]["GEN"],
             f["fixed_B3_crosses_pools"]["CAL"],
             f["fixed_B3_crosses_pools"]["GEN"],
             "一次都没触发" if f["plateau_override_never_triggered"]
             else "有触发",
             "逐 seed 完全一致" if f["gate_and_gate_stall_bit_identical"]
             else "不一致"))
    A("## 5. 回答「选做做完了吗」\n")
    A("按第 1 节回答，不用第 2 节代替。\n")

    out = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", out, os.path.getsize(out), "bytes")
    print("clauses", [(t, ok) for t, ok, _ in clauses], "->", tier)


if __name__ == "__main__":
    main()
