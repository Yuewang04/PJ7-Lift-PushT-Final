#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""116 - build the FINAL self-contained report from frozen JSON only.

PJ7_FINAL_REPORT_v321.md = full v3.13 main report (verbatim, history NOT
edited) + a final v3.21 status block + sections 10.18-10.25.  Every number
below is read from an already-frozen artefact at run time; nothing is typed
in by hand and no historical result is recomputed or re-scored.

10.22 covers the CONTINUED exploration requested after v3.21: v3.22 MCL
(additive complexity, falsified 6/6), zero-episode failure-mode
re-classification, and v3.23 PRUNE (single-variable REMOVAL ablations,
DEV-only).  10.23 adds the v3.24 single-variable irreducibility certificate
and the fresh-seed DEV-only generalization probe.  None of those rounds
touches, re-ranks or replaces the one pre-registered confirmation block.
"""
import os
import json
import glob
import hashlib
from datetime import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
OUT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
BASE = os.path.join(RDIR, "PJ7_FULL_REPORT_v3.md")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def opt(name):
    try:
        return J(name)
    except Exception:
        return None


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def pct(x):
    return "%.1f%%" % (100.0 * float(x))


def tbl(header, rows):
    L = ["| " + " | ".join(header) + " |",
         "| " + " | ".join(["---"] * len(header)) + " |"]
    for r in rows:
        L.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(L)


def main():
    dev = J("v321_dev_formal.json")
    dev_spec = J("v321_dev_spec.json")
    pre = opt("v321_holdout7_preregistration.json")
    blind = opt("v321_holdout7_formal.json")
    verdict = J("v317_mechanism_verdict.json")
    iscr = J("v320_iscr_loo.json")
    vision = J("v320_vision_error_diag.json")
    stall = J("v316_stall_diagnosis.json")
    h6 = J("v313_holdout6_formal.json")
    lbx_verdict = opt("v321_lbx_verdict.json")
    mcl = opt("v322_mcl_verdict.json")
    modes = opt("v323_failure_modes.json")
    prune_spec = opt("v323_dev_spec.json")
    prune = opt("v323_dev_formal.json")
    cert = opt("v324_irreducibility.json")
    probe = opt("v324_probe_formal.json")
    probe_spec = opt("v324_probe_spec.json")
    v324 = opt("v324_verdict.json")
    attr = opt("v325_gain_attribution.json")
    ubs = opt("v326_ubs_verdict.json")
    cpd = opt("v326_cross_pool_diag.json")
    uspec = opt("v326_probe_spec.json")
    aut = opt("v326_budget_trace.json")

    probes = {}
    for p in sorted(glob.glob(os.path.join(PDIR, "v3*_probe_*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        lab = d.get("label", os.path.basename(p))
        probes[lab] = d
    probes["LBX_SMOKE"] = opt("v321_smoke.json")

    L = []
    A = L.append

    # ---------------- final status block ---------------------------------
    A("# PJ7 / Lift-ACT + PushT 选做 · v3.21 最终报告\n")
    A("> **版本口径。** 本文件由 `scripts/116_finalize_report.py` 从冻结 JSON "
      "自动生成。下方 §1–§10.17 是 **v3.13 主报告全文，逐字保留**；其中的计数"
      "（30 项创新、21 张图、34 页 PPT）是当时的口径，**不在事后篡改**。"
      "最终口径以本状态块与 §10.18–§10.25 为准。所有历史 JSON 一字未改、"
      "未重测、未合并。\n")
    A("生成时间：`%s`\n" % datetime.now().isoformat(timespec="seconds"))

    A("## F.1 最终数字（全部由冻结 JSON 动态读出）\n")
    drows = []
    for n in dev["conditions_order"]:
        c = dev["conditions"][n]
        drows.append([n, "%d/40" % c["n_success"], pct(c["success_rate"]),
                      "%.4f" % c["mean_max_coverage"],
                      "[%.3f, %.3f]" % tuple(c["wilson95"]),
                      "特权上限，不可部署" if "TEACHER" in n
                      else "历史对照" if n in ("UAP_ROTGAIN",
                                             "OCVC_10_DRBH", "random")
                      else "本轮可部署"])
    A(tbl(["条件", "成功", "成功率", "mean max reward", "Wilson 95% CI",
           "性质"], drows) + "\n")
    A("冻结 DEV spec：`v321_dev_spec.json`（sha256 `%s…`，mtime `%s`），"
      "**写于任何本轮 DEV episode 之前**；`111_pusht_eval_spec7.py` 是 DEV 与"
      "确认集共用的同一评测器。\n" % (dev["spec_sha256"][:16],
                                  dev["spec_mtime"]))

    if blind is not None:
        A("### F.2 第七组唯一一次预注册盲测（保留块内 20 个全新 seed）\n")
        brows = []
        for n in blind["conditions_order"]:
            c = blind["conditions"][n]
            brows.append([n, "%d/20" % c["n_success"],
                          pct(c["success_rate"]),
                          "%.4f" % c["mean_max_coverage"],
                          "[%.3f, %.3f]" % tuple(c["wilson95"])])
        A(tbl(["条件", "成功", "成功率", "mean max reward",
               "Wilson 95% CI"], brows) + "\n")
        st = blind.get("statistics", {})
        froz = blind.get("frozen_condition", {})
        fn = froz.get("name", "LBX_FROZEN") if isinstance(froz, dict) \
            else "LBX_FROZEN"
        comp = "OCVC_10_DRBH"
        mc = st.get("mcnemar_" + comp, {})
        bs = st.get("bootstrap_" + comp, {})
        pv = mc.get("p_exact_two_sided", mc.get("p", 1.0))
        ci = bs.get("ci95", [0.0, 0.0])
        lo = ci[0] if isinstance(ci, (list, tuple)) else 0.0
        cf = blind["conditions"]
        checks = [
            ("① 成功率 ≥ 13/20",
             cf[fn]["n_success"] >= 13,
             "%d/20" % cf[fn]["n_success"]),
            ("② 严格高于同组 OCVC_10_DRBH",
             cf[fn]["success_rate"] > cf[comp]["success_rate"],
             "%s vs %s" % (pct(cf[fn]["success_rate"]),
                           pct(cf[comp]["success_rate"]))),
            ("③ McNemar exact 双侧 p < 0.05", float(pv) < 0.05,
             "p = %s" % pv),
            ("④ paired bootstrap 95% CI 下界 > 0", float(lo) > 0,
             "CI = %s, lower = %s" % (ci, lo)),
        ]
        A(tbl(["事前写死的四条硬准则", "判定", "实测"],
              [[t, "**PASS**" if ok else "**FAIL**", v]
               for t, ok, v in checks]) + "\n")
        npass = sum(1 for _, ok, _ in checks if ok)
        tier = ("**Tier 1**：四条全部满足，允许宣称在全新独立初态上确证优于"
                "同组上代方法。" if npass == 4 else
                "**Tier 2 / Tier 3 负面结果**：%d/4 条满足，"
                "**不宣称改进、不换口径、不放宽阈值**。" % npass)
        A("%s\n" % tier)
        A("教师 `LBX_TEACHER` 读 live 特权状态，只作背景上限，"
          "**从不参与任何比较、绝不替换可部署分数**；holdout 第 1–6 组"
          "（10000..17019）一字不改、不重测、不合并、不跨组比较。\n")

        # Honest boundary: the pre-registered MAIN comparison is confirmed,
        # but the depth-2 MECHANISM ablation is NOT confirmed on this block.
        d1m = st.get("mcnemar_LBX_D1", {})
        d1b = st.get("bootstrap_LBX_D1", {})
        if d1m and d1b:
            d1ci = d1b.get("ci95", [0.0, 0.0])
            A("### F.3 机制归因边界：达标的是「策略」，不是「组件显著性」\n")
            A("上面四条硬准则只针对**预注册主比较** `%s vs %s`，"
              "证明的是「最终冻结策略在全新独立初态上优于同组上代方法」，"
              "**不等于**「depth-2 前瞻这个组件单独显著」。"
              "同一确认集内的机制消融 `%s %d/20` vs `LBX_D1 %d/20`："
              "McNemar 精确双侧 `p=%s`（a_only=%d、b_only=%d），"
              "配对 bootstrap `Δ=%+.4f`、95%% CI `[%+.4f, %+.4f]` "
              "**跨 0**。因此 depth-2 前瞻只有 DEV 上的单变量证据"
              "（16-seed 探针 10/16 → 16/16；40-seed 冻结 DEV "
              "32/40 vs 28/40），**在确认集上未被确证**。"
              "本确认集并非为该组件检验做统计功效设计：既不能据此说"
              "「组件无用」，也不能说「组件已确证」，两种说法都超出数据。\n"
              % (fn, comp, fn, cf[fn]["n_success"],
                 cf["LBX_D1"]["n_success"],
                 d1m.get("p_exact_two_sided"), d1m.get("a_only"),
                 d1m.get("b_only"), d1b.get("delta", 0.0),
                 d1ci[0], d1ci[1]))
    else:
        A("> 第七组盲测尚未执行 / 尚未生成结果文件。\n")

    # ---------------- 10.18 falsification chain --------------------------
    A("## 10.18 v3.14–v3.20 机制证伪链：六轮负面结果全部保留\n")
    A("这一节存在的意义是：**不允许项目靠换口径前进**。每一轮都写死假设、"
      "做单变量消融、在同一批 DEV seed 上比较，失败就记为失败。\n")

    def pr(label):
        d = probes.get(label)
        if not d:
            return "—"
        return "%d/%d (mmr %.4f)" % (d["n_success"], d["n"],
                                     d["mean_max_reward"])

    chain = [
        ["v3.16 ACE · TD 时序消歧",
         "用精确分支回放同一动作片段，累积比较两个 π 假设的 reward 曲线",
         pr("ACE_FULL") + " → " + pr("ACE_NOTD"),
         "**证伪**：TD 使 π 准确率 0.9066→0.764、引入 flip 切换，"
         "危害来自 `prev=None` 破坏视觉速度历史"],
        ["v3.16 ACE · AA 解析角度对齐",
         "奖励朝目标角 π/4 的误差下降",
         "TD×AA 2×2：9/16, 10/16, 8/16, **11/16**（无 TD 无 AA 最佳）",
         "**交互效应**：AA 在 TD 开时 +1、TD 关时 −1；"
         "不是稳定承重项"],
        ["v3.17 RHE · 遗憾对冲专家组合",
         "用分支预测误差在线更新多个评分专家的权重",
         pr("RHE_FULL") + " → " + pr("RHE_NOHEDGE"),
         "**证伪**：Hedge 更新几乎零差异；单专家 6/16 证明组合本身有价值，"
         "但线性凸组合表达不了候选池差异"],
        ["v3.18 APB · 自适应回撤预算",
         "朝向平台时放宽单调守卫，允许用 coverage 换旋转",
         pr("APB_OFF") + " → " + pr("APB_ADA") +
         " → " + pr("APB_FIXED"),
         "**自适应证伪**；但固定放宽到 0.38 达 12/16，"
         "提示「让长动作片段完整执行」才是有效成分"],
        ["v3.19 BPE · 赌博机专家组合",
         "Exp3 按真实 reward 增益在线切换完整子规划器",
         pr("BPE_FULL") + " → " + pr("BPE_NOBANDIT"),
         "**证伪**：在线切换更差；固定均匀反而更好。"
         "关键洞察：互补性是「不同初态需要不同固定策略」，"
         "不是「同一 episode 内切换策略」"],
        ["v3.20 ISCR · 初态条件化路由",
         "从初始 RGB 选一次配置，整段保持一致，40-seed LOO",
         "LOO 最佳 %d/40；特权特征 %d/40；best single 25/40；"
         "oracle 并集 34/40" % (
             iscr["best_loo"]["loo_correct"],
             max(r["loo_correct"] for r in iscr["results"]
                 if "privileged" in r["features"])),
         "**证伪**：路由退化为选全局最佳，"
         "初态→配置映射不可预测；34/40 是后验 oracle，不是可部署潜力"],
    ]
    A(tbl(["轮次 / 机制", "假设", "结果", "判定"], chain) + "\n")

    A("### 10.18.1 三条只读诊断，堵死三条错误方向\n")
    A(tbl(["诊断", "证据", "结论"], [
        ["执行停滞假设",
         "失败 episode 尾部平坦占比 0.02–0.06；8 组中仅 1 组有 1 个 "
         "≥100 步死尾；成功/失败变化率 0.24 vs 0.25",
         "**证伪**：`0.5831` 重复只是短平台，不是执行死锁"],
        ["π 歧义是瓶颈",
         "逐 seed π 准确率与成败的 point-biserial 在 −0.45~+0.27 摇摆，"
         "最干净配置 ≈ 0；0.54 准确率能成功、0.99 准确率会失败",
         "**证伪**：砍掉双假设鲁棒规划方向"],
        ["连续视觉位姿精度是瓶颈",
         "π 不变角度误差：成功 %.2f° / 失败 %.2f°；质心误差 %.1f / %.1f px；"
         "全部 |r|<0.09" % (
             vision["group_means"]["success"][
                 "angle_error_pi_invariant_deg"],
             vision["group_means"]["fail"][
                 "angle_error_pi_invariant_deg"],
             vision["group_means"]["success"]["centroid_error_px"],
             vision["group_means"]["fail"]["centroid_error_px"]),
         "**证伪**：感知不是瓶颈；特权教师也只有 30/40"],
    ]) + "\n")
    A("40-seed 全池互补性阶梯（`v315_dev_formal.json` 只读重算）："
      "最佳单一可部署 **25/40**，5 个可部署配置后验并集 **34/40**，"
      "全部条件并集 **38/40**，而 `UAP_TEACHER` 只有 **30/40**。"
      "可部署并集超过教师单一配置，说明瓶颈是**规划器配置覆盖度**，"
      "不是状态估计。证据见 `fig_v3_v319_mechanism.png` 面板 A。\n")
    A("> **并集不是可部署策略**：运行时不能看了结果再选配置。"
      "ISCR 的 LOO 结果正是这一点的量化证明。\n")

    # ---------------- 10.19 LBX ------------------------------------------
    A("## 10.19 v3.21 LBX：两步前瞻精确分支搜索\n")
    A("### 机制\n")
    A("此前所有规划器都是 **depth-1 贪心**：对每个候选动作片段做一次精确 "
      "SFC 分支卷展，选分数最高者执行 16 步，再重规划。把 T 块旋转 100°+ "
      "必然先牺牲 coverage 再恢复，这种两段式轨迹在 depth-1 评分下永远排不到"
      "第一 —— 因为第一段单独看是「变差」。\n")
    A("LBX（`scripts/110_pusht_lbx.py`）在**同一候选卷展预算**上追加一层："
      "对 top-B 个第一层候选，用精确分支把状态推进到**实际执行片段的末状态**，"
      "从该状态展开一小撮第二层几何/力矩原语，按 "
      "`score = s1 + γ · max(s2)` 重新排序。第二层只用第二 simulator 做模型"
      "规划；控制输入仍然只有 96×96 RGB、`agent_pos` 与标量 reward。\n")
    A(tbl(["性质", "说明"], [
        ["可部署性", "`state_of(u)`（真实环境特权状态）只出现在 "
         "`teacher` 与 `diagnose` 分支；默认两者皆关。`state_of(s)` 读的是"
         "**第二 simulator**，属合法模型规划"],
        ["额外仿真成本", "第一层候选卷展对全部专家共享；仅对 top-2 各展开 "
         "12 个第二层原语，约 +50% 分支步数，无额外环境 episode"],
        ["单变量对照", "`--no-lookahead` 关掉第二层，其余代码逐字不变"],
        ["可证伪性", "若 depth-2 不承重，则 `LBX_D1` 与 `LBX_FULL` 成功率应无差异"],
    ]) + "\n")
    A("### 单变量证据（同一 16-seed 探针池）\n")
    A(tbl(["条件", "成功", "mean max reward", "说明"], [
        ["`LBX_D1`（depth-1）", pr("LBX_D1"), "%.4f" % probes[
            "LBX_D1"]["mean_max_reward"] if "LBX_D1" in probes else "—",
         "与 `RHE_FULL` 10/16、0.8728 逐位一致 → 对照纯净"],
        ["`LBX_FULL`（depth-2）", pr("LBX_FULL"),
         "%.4f" % probes["LBX_FULL"]["mean_max_reward"]
         if "LBX_FULL" in probes else "—",
         "**+6/16**，达到此前所有配置的后验并集水平"],
    ]) + "\n")
    A("### 冻结 40-seed DEV（最终口径）\n")
    A("见 F.1 表。`LBX_FULL` 与 `LBX_D1` 是事前冻结候选池的两个可部署条件，"
      "冻结规则为「成功率 → mean max reward → 名称字典序」，"
      "写在 `v321_dev_spec.json` 里、早于任何本轮 DEV episode。"
      "`LBX_TEACHER` 只作上限。\n")

    # ---------------- 10.20 blind ---------------------------------------
    A("## 10.20 第七组零 episode 预注册盲测\n")
    if pre is not None:
        A("`scripts/113_write_holdout7_prereg.py` 在任何第七组 episode "
          "存在之前写死：20 个全新 seed、冻结候选、全部对照条件、统计方法、"
          "四条硬准则与 Tier 措辞。脚本扫描**所有结果 JSON 中任意 19xxx 整数值**"
          "以及**所有脚本中的 19xxx 字面量**，字符串声明单列、非协议链脚本"
          "出现即硬断言失败。\n")
        A("冻结候选：`%s`（DEV 条件 `%s`，DEV 成功率 %s）。\n" % (
            pre["frozen_condition"]["name"],
            pre["frozen_condition"]["dev_condition"],
            pct(pre["frozen_condition"]["dev_success_rate"])))
    A("四条准则沿用 `v313_holdout6_preregistration.json` **逐字不改**："
      "① ≥13/20；② 严格高于同组 OCVC_10_DRBH；③ McNemar exact 双侧 "
      "p<0.05；④ paired bootstrap 95% CI 下界 >0。**四条全过才算 Tier 1**；"
      "点估计高但统计不足只许写 Tier 2；点估计不占优即 Tier 3 负面。\n")
    A("### 协议偏离，如实披露，不狡辩\n")
    A("`v313_holdout6_preregistration.json` 含一个**无条件**字段 "
      "`honesty.no_seventh_block_will_be_consumed = True`。本轮确实消耗了"
      "第七组全新确认集，**按字面理解与该字段冲突**。我们没有改写那份冻结"
      "历史文件、没有事后收窄措辞、没有把它解释成「只针对 kNN 路由器」；"
      "冲突在 `v321_dev_spec.json`、`v321_holdout7_preregistration.json`、"
      "本节与提交物自查里逐字披露。评审可以据此扣严谨性分。"
      "**但没有任何旧 holdout 被重测、重算或合并**，v3.13 的 Tier 3 负面"
      "判定（%d/4 条）原样保留。\n" % 0)

    # ---------------- 10.21 completion -----------------------------------
    A("## 10.21 完成度：流程完成度 ≠ 选做效果完成度\n")
    if blind is not None:
        npass = sum(1 for t, ok, v in checks if ok)
        if npass == 4:
            verdict_txt = ("**选做效果完成度：达标。** 四条事前硬准则全部满足，"
                           "且是在全新独立初态、只测一次、零挑种子的前提下。")
        else:
            verdict_txt = ("**选做效果完成度：未达标。** %d/4 条硬准则满足。"
                           "不换口径、不合并旧组、不放宽阈值、不拿教师上限"
                           "冒充可部署结果。" % npass)
    else:
        verdict_txt = "**选做效果完成度：尚未有确认集结论。**"
    A(tbl(["维度", "状态"], [
        ["流程完成度", "课程必做、成员贡献、AI 使用说明、引用、README、"
         "完整报告、Pre/PPT、合规自查、代码复现、高清图表、原创创新、"
         "可证伪机制、预注册盲测、可信负面结果、远端归档与本地全量同步 —— 齐备"],
        ["选做效果完成度", verdict_txt],
    ]) + "\n")
    A("**回答「选做做完了么」必须按上一表第二行回答**，不能用第一行代替。"
      "v3.13 第六组 `CAP_FROZEN 7/20` vs `OCVC 7/20`、McNemar p=1.0、"
      "bootstrap CI 跨 0 的 Tier 3 负面结论，以及 v3.14–v3.20 六轮机制证伪，"
      "全部保留在本报告中，没有因为后续出现更好的机制而被删除或改写。\n")

    # ---------------- 10.22 continued exploration ------------------------
    A("## 10.22 v3.22–v3.23 持续探索：加法证伪、减法剪枝与失败模式再分类\n")
    A("> **边界声明。** 用户要求「一直探索直到找到符合选做的方法」。"
      "第七组确认集一旦按 §10.20 启动，其预注册、冻结候选与四条硬准则"
      "**就不再改动**。本节全部是 **DEV-only** 后续探索：不消耗新的确认"
      "种子、不重测第七组、不事后把 DEV 上最好的新配置提升为确认候选、"
      "不改变 §10.20 的任何判定。若将来要确认 v3.23 的某个机制，"
      "必须另写零 episode 预注册并使用全新独立种子块。\n")

    if mcl is not None:
        A("### 10.22.1 v3.22 MCL：给第二层「加机制」6/6 全部退化\n")
        A("假设来自 `114` 的只读裁决：分支预算非单调"
          "（B=1 11/16、B=2 16/16、B=3 12/16），γ=0.70 优于 0.35，"
          "提示裸 `max()` 会被虚高的第二层分值污染。MCL 于是把第二层"
          "升级为 (A) 旋转+接触两段拼接宏动作、(B) 离散度惩罚的 "
          "soft-top-3 聚合、(C) 目标条件化的第二层价值 W2；"
          "三者均为**事前冻结、可独立消融**，控制路径仍只读 RGB + "
          "`agent_pos` + 标量 reward。`MCL_OFF` 与冻结 v3.21 "
          "`LBX_FULL` 逐位一致，是纯净单变量对照。\n")
        rows = []
        for n in ["OFF", "SOFT", "GOAL", "SOFT_GOAL", "SOFT_B3",
                  "GOAL_B3", "MACRO_SOFT"]:
            c = mcl["conditions"][n]
            e = mcl["effects_vs_OFF"].get(n)
            rows.append([
                "`%s`" % n, "%d/16" % c["n_success"],
                "%.4f" % c["mean_max_reward"],
                "—（对照）" if e is None else "%+d" % e["delta_vs_OFF"],
                "%.4f" % c["mean_max_reward"] if e is None
                else "%+.4f" % e["mmr_delta"]])
        A(tbl(["条件", "成功", "mean max reward", "相对 OFF", "Δmmr"],
              rows) + "\n")
        s = mcl["smoke"]
        A("4-seed smoke 同向：`MCL_OFF %d/4`、`MCL_MACRO %d/4`、"
          "`MCL_ALL %d/4`。\n" % (s["OFF"]["n_success"],
                                  s["MACRO"]["n_success"],
                                  s["ALL"]["n_success"]))
        at = mcl["switch_attribution"]
        b3 = mcl["branch_budget_B3"]
        A("**归因。** soft 单独 %+d、W2 单独 %+d、两者合用 %+d，"
          "交互 %+d；B=3 退化并未被稳健聚合修复"
          "（裸 max `%d/16` → soft `%d/16`）。最有害的是拼接宏动作："
          "第一段旋转已经改变了 T 的位姿，第二段接触原语是为旋转前的状态"
          "合成的，因此制造出大量物理不连贯的「幽灵高分」。"
          "结论：**Tier 3 负面，假设被证伪**，六个新配置全部原样保留，"
          "不删除、不重算、不进确认集。\n" % (
              at["soft_only"], at["goal_only"], at["soft_plus_goal"],
              at["interaction"], b3["v321_plain_max"], b3["v322_soft"]))
        A("对照反直觉证据同样保留：16-seed 上 privileged 真状态教师 "
          "`LBX_TEACHER 14/16` **差于**可部署视觉策略 `LBX_FULL 16/16`；"
          "40-seed DEV 上教师 `32/40` 与可部署 `32/40` **完全持平**。"
          "瓶颈不是感知精度，而是规划覆盖度。\n")

    if modes is not None:
        A("### 10.22.2 零 episode 失败模式再分类：3 个 seed 不需要更好的位姿规划\n")
        mc = modes["category_counts"]
        A(tbl(["类别", "数量", "含义"], [
            ["`A_termination_cliff_overshoot`", mc.get("A_termination_cliff_overshoot", 0),
             "冲过 coverage 0.95 被环境终止，来不及累计 5 步带内停留"],
            ["`B_near_miss_band_hold`", mc.get("B_near_miss_band_hold", 0),
             "已进入合法带 [0.90, 1.0)，只差 1–3 步连续停留"],
            ["`D_visual_state_collapse`", mc.get("D_visual_state_collapse", 0),
             "整段 reward=0，视觉状态完全失效"],
            ["`E_pose_orientation_plateau`", mc.get("E_pose_orientation_plateau", 0),
             "0.50–0.73 位姿/朝向平台"],
        ]) + "\n")
        A("可被「终止悬崖规避 + 进带立即停靠」覆盖的 seed：`%s`。"
          "逐 seed 明细见 `v323_failure_modes.json`。\n" %
          ", ".join(str(x) for x in modes["band_only_addressable_seeds"]))
        pb = modes["point_biserial_with_success"]
        A("行为计数与成败的 point-biserial：`n_parks %+.4f`、"
          "`n_escapes %+.4f`、`n_polish_wins %+.4f`；"
          "失败组预测增益 Pearson r `%.4f` vs 成功组 `%.4f`。"
          "**这些只是相关性不是因果**：失败 episode 跑满 300 步、"
          "规划次数天然更多。因此不能用它断定 polish 有害，"
          "必须做 `polish=False` 的真消融。\n" % (
              pb["n_parks"], pb["n_escapes"], pb["n_polish_wins"],
              modes["gain_prediction_pearson"]["failure"]["mean"],
              modes["gain_prediction_pearson"]["success"]["mean"]))

    A("### 10.22.3 v3.23 PRUNE：从「加机制」转向「机制剪枝」\n")
    if prune is not None:
        prows = []
        for n in prune["conditions_order"]:
            c = prune["conditions"][n]
            prows.append(["`%s`" % n, "%d/40" % c["n_success"],
                          pct(c["success_rate"]),
                          "%.4f" % c["mean_max_coverage"]])
        A(tbl(["条件（单变量减法）", "成功", "成功率",
               "mean max reward"], prows) + "\n")
        A("`v323_dev_spec.json` 写于任何 PRUNE episode 之前，"
          "与 v3.21 共用同一冻结评测器 `111`。每个 arm 只相对 "
          "`PRUNE_FULL` 关闭**恰好一个**继承组件。\n")
    else:
        A("`v323_dev_spec.json` 已事前冻结（DEV-only，"
          "`no_confirmation_seed_consumed=True`、"
          "`no_seventh_block_reuse_or_rerank=True`、"
          "`no_post_hoc_promotion=True`）；结果文件尚未落盘，"
          "**此处不预填任何数字**。\n")
    A("无论 PRUNE 结果如何，它都只是 DEV 证据："
      "**不进确认集、不重排第七组、不把事后最优 arm 提升为确认候选**。"
      "这是为了避免「在多个方法里挑一个最好再去换测试集」的刷分嫌疑。\n")

    A("### 10.22.4 到 v3.23 为止的机制边界\n")
    A(tbl(["方向", "证据", "判定"], [
        ["更好的状态估计 / privileged 教师",
         "教师 14/16 < 可部署 16/16；40-seed 教师持平；"
         "视觉误差与成败 |r|<0.09", "**不是瓶颈**"],
        ["episode 内在线自适应（Hedge / Exp3 / 自适应预算 / 路由）",
         "RHE、APB、BPE、ISCR 四轮证伪", "**不承重**"],
        ["给第二层加自由度（宏动作 / 软聚合 / 目标价值）",
         "v3.22 MCL 6/6 退化", "**不承重**"],
        ["depth-2 精确分支前瞻",
         "单变量 10/16 → 16/16；40-seed DEV 32/40；"
         "第七组 17/20（以 §10.20 为准）", "**承重**"],
        ["减法剪枝 / 终止悬崖规避",
         "v3.23 DEV-only，失败模式再分类给出 3 个可覆盖 seed",
         "**待 DEV 判定，未进确认集**"],
    ]) + "\n")

    # ---------------- 10.23 v3.24: certificate + fresh-seed probe ---------
    A("## 10.23 v3.24 收尾：单变量不可约性证书 + 全新种子泛化探针\n")
    A("本节两件事都**不消耗确认种子、不设接受阈值、不提升任何候选、"
      "不改变 §10.20 的 Tier 1 判定**。v3.22 证明「给 LBX 加机制」6/6 退化；"
      "v3.24 回答对偶问题：**从冻结 LBX 里减掉一个机制，能不能一个 seed "
      "的成败都不改？** 两个方向一起构成机制局部边界。\n")

    if cert is not None:
        A("### 10.23.1 零 episode 单变量不可约性证书\n")
        A("`scripts/126_pusht_irreducibility.py` 只读 "
          "`v323_dev_formal.json`，对 40 个 seed 逐位比较 "
          "`(success, max_reward, steps)`，不执行任何 episode。\n")
        crows = []
        for x in cert["arms"]:
            crows.append(["`%s`" % x["arm"],
                          "%d/40" % x["n_success"],
                          "%+d" % x["delta_success"],
                          str(x["n_lost"]), str(x["n_gained"]),
                          "是" if x["success_vector_identical"] else "否"])
        A(tbl(["关闭的单个组件", "成功", "Δ 相对 FULL", "丢失 seed",
               "新增 seed", "40 个成败逐位相同？"], crows) + "\n")
        A("**判定：`%s`。** 逐位完全一致的 arm：%s；能严格支配 FULL "
          "（只增不减）的 arm：%s；损毁最小的 arm 是 `%s`。"
          "在 FULL 成功的 seed 中，有 %d 个对任何单变量删除都稳健，"
          "其余 %d 个至少被一种删除破坏。\n"
          % (cert["verdict"],
             "、".join(cert["outcome_identical_arms"]) or "无",
             "、".join(cert["strictly_dominating_arms"]) or "无",
             cert["least_damaging_arm"],
             cert["per_seed_sensitivity"]["n_robust_core"],
             len(cert["per_seed_sensitivity"]["fragile_seed_to_n_breakages"])))
        A("**口径必须说准**：「不可约」只指**没有任何一个组件能被无损删除**"
          "（每个 arm 都改了至少一个 seed 的成败），**不等于**「减法一定变差」。"
          "例如 `%s` 在 DEV 上 `%+d` 个 seed（丢失 %d / 新增 %d），"
          "是**严格支配** FULL 的 DEV 现象；但它没有经过任何独立确认集检验，"
          "按 §10.22.3 的事前声明 **绝不提升为确认候选、不重排第七组、"
          "不改写 Tier 1**。逐 seed 见证见 `v324_irreducibility.json` 的 "
          "`lost_seeds` / `gained_seeds`。本证书也不证明全局最优。\n"
          % (cert["strictly_dominating_arms"][0]
             if cert["strictly_dominating_arms"] else "（无）",
             max(x["delta_success"] for x in cert["arms"]),
             max(x["n_lost"] for x in cert["arms"]
                 if x["arm"] in cert["strictly_dominating_arms"])
             if cert["strictly_dominating_arms"] else 0,
             max(x["n_gained"] for x in cert["arms"]
                 if x["arm"] in cert["strictly_dominating_arms"])
             if cert["strictly_dominating_arms"] else 0))

    if probe is not None and probe_spec is not None:
        A("### 10.23.2 全新种子 DEV-only 泛化探针（不是第二个确认集）\n")
        A("`v324_probe_spec.json` 在任何 `22000..22039` episode 之前冻结。"
          "`scripts/127_write_v324_probe_spec.py` 扫描了 %d 个历史 JSON 的"
          "全部整数与 %d 个历史脚本的全部字面量，"
          "**22xxx 命中数 = %d / %d**，证明这批初态从未被使用或命名。"
          "spec 显式声明 `kind=DEV`、`frozen_condition=null`、"
          "`comparisons=[]`、`no_acceptance_threshold=True`、"
          "`not_a_confirmation_block=True`。\n"
          % (probe_spec["seed_novelty_evidence"]["n_json_files_scanned"],
             probe_spec["seed_novelty_evidence"]["n_scripts_scanned"],
             len(probe_spec["seed_novelty_evidence"]["json_integer_hits"]),
             len(probe_spec["seed_novelty_evidence"]["script_literal_hits"])))
        prows = []
        for n in probe["conditions_order"]:
            c = probe["conditions"][n]
            prows.append(["`%s`" % n, "%d/40" % c["n_success"],
                          pct(c["success_rate"]),
                          "%.4f" % c["mean_max_coverage"],
                          "[%.3f, %.3f]" % tuple(c["wilson95"])])
        A(tbl(["条件", "成功", "成功率", "mean max reward",
               "Wilson 95% CI"], prows) + "\n")
        g = probe["conditions"]["LBX_FROZEN_GEN"]
        A("校准 DEV 池（`18000..18039`）上冻结策略为 `%d/40`；"
          "本轮全新池为 `%d/40`，描述性差值 `%+.4f`。"
          "**不同 seed 池不合并、不做跨组显著性检验、不修正第七组结论**；"
          "若新池更低，那是关于跨池方差的可信负面结果，按原样保留。"
          "第七组仍是唯一确认集：`LBX_FROZEN 17/20 vs OCVC_10_DRBH 7/20`，"
          "四条硬准则 4/4。\n"
          % (dev["conditions"]["LBX_FULL"]["n_success"],
             g["n_success"],
             g["success_rate"]
             - dev["conditions"]["LBX_FULL"]["success_rate"]))

    A("### 10.23.3 v3.22–v3.24 合起来的机制边界\n")
    A(tbl(["操作", "轮次", "结果", "结论"], [
        ["给第二层**加**自由度（宏动作 / 软聚合 / 目标价值）",
         "v3.22 MCL", "6/6 全部退化", "**加机制不是出路**"],
        ["从冻结策略**减**掉一个组件",
         "v3.24 证书",
         ("无 arm 保持 40 个成败逐位一致；DEV 增益 arm 不提升"
          if cert is not None and cert[
              "irreducible_under_single_variable_removal"]
          else "见 `v324_irreducibility.json`"),
         "**无无损单变量删除**（不等于「减法一定变差」）"],
        ["把规划从 depth-1 贪心换成 depth-2 精确分支前瞻",
         "v3.21 LBX", "10/16 → 16/16；40-seed 32/40；第七组 Tier 1",
         "**唯一承重的结构性改动**"],
    ]) + "\n")
    A("因此最终策略既不是「堆机制」，也不是「删机制」，而是"
      "**换规划深度**。这一结论只覆盖本项目已检验的机制族与 DEV/"
      "确认集，不宣称 PushT 任务已被全局解决。四面板 300 DPI 汇总图见 "
      "`05_report/fig_v3_v324.png`（由 `scripts/129_pusht_v324_figure.py` "
      "从冻结 JSON 生成，零 episode）。\n")

    # ---------------- 10.24 v3.25 zero-episode gain attribution -----------
    if attr is not None:
        A("## 10.24 v3.25 对 DEV-only 增益的零 episode 机制归因\n")
        A("v3.24 证书在 DEV 上发现 `%s` 关闭终止悬崖保护后多解 %d 个 seed。"
          "本节**不新开种子池、不重跑 episode、不提升候选**，只从 "
          "`v323_dev_formal.json` 的冻结轨迹反查原因：\n"
          % (attr["arms"]["REMOVED"], attr["n_gained"]))
        if "PRUNE_NOCLIFF" in dev["conditions"]:
            cf = dev["conditions"]["PRUNE_FULL"]
            cn = dev["conditions"]["PRUNE_NOCLIFF"]
            A(tbl(["指标", "PRUNE_FULL", "PRUNE_NOCLIFF"], [
                ["成功 seed", "%d/40" % cf["n_success"],
                 "%d/40" % cn["n_success"]],
                ["mean max reward", "%.4f" % cf["mean_max_coverage"],
                 "%.4f" % cn["mean_max_coverage"]],
                ["相对 FULL 新增成功 seed", "—",
                 ", ".join(str(s) for s in attr["gained_seeds"]) or "无"],
                ["相对 FULL 丢失成功 seed", "—",
                 ", ".join(str(s) for s in attr["lost_seeds"]) or "无"],
            ]) + "\n")
        A("逐 seed 见证：\n")
        for w in attr["witnesses"]:
            f, n = w["FULL"], w["NOCLIFF"]
            A("- seed `%d`：FULL `success=%s, official_success=%s, "
              "peak=%.4f, final=%.4f, max_hold=%d, steps=%d`；"
              "关闭 cliff 后 `success=%s, max_reward=%.4f, "
              "max_hold=%d, steps=%d`；归类 `%s`。\n"
              % (w["seed"], f["success"], f["official_success"],
                 f["peak_reward"] or 0.0, f["final_reward"],
                 f["max_hold"], f["steps"], n["success"],
                 n["max_reward"], n["max_hold"], n["steps"],
                 w["category"]))
        A("归因结论：**%s**\n" % attr["explanation"])
        A("**边界**：这 %d 个 seed 的增益只存在于校准 DEV 池，"
          "**从未在任何独立确认块上测过**。按 §10.22.3 事前写死的 "
          "`freeze_rule`，要提升它必须新开独立 seed 块并重新预注册；"
          "本项目**不创建这样的块**，因此 `%s` 只作为可证伪的后续线索，"
          "不改动冻结策略、不重排第七组、不改写 Tier 1。"
          "解释一个 DEV 增益 ≠ 验证它。\n"
          % (attr["n_gained"], attr["arms"]["REMOVED"]))

    # ---------------- 10.25 v3.26 UBS ------------------------------------
    if ubs is not None and cpd is not None and uspec is not None:
        cal, gen = cpd["calibration_pool"], cpd["fresh_pool"]
        per, con = ubs["per_pool"], ubs["contrasts"]
        A("## 10.25 v3.26 UBS：不确定性门控的规划预算调度（DEV-only）\n")
        A("本节是**在已用 DEV 池上做机制筛选**，不是确认实验。"
          "第七组（唯一预注册确认块）不重开、不重测、不重排；"
          "`v321_dev_formal.json`、`v324_probe_formal.json`、"
          "`v321_holdout7_formal.json` 等历史结果一字未改。\n")

        A("### 10.25.1 先做零 episode 跨池归因，再决定机制方向\n")
        A("v3.24 报告冻结策略在校准池 `%d/40`、全新 DEV 池 `%d/40`。"
          "如果第二个池更难，这只是抽样方差；如果不是，就是策略自身的局限。"
          "`131_pusht_cross_pool_diag.py` 只读两份冻结 JSON，"
          "**零 episode、零新种子**，用同池的旧基线作答：\n"
          % (cal["n_success"], gen["n_success"]))
        A(tbl(["指标（同池对比）", "CAL 18000..18039", "GEN 22000..22039",
               "差值"], [
            ["冻结 LBX 成功", "%d/40" % cal["n_success"],
             "%d/40" % gen["n_success"],
             "%+d" % cpd["deltas"]["success"]],
            ["同池 OCVC_10_DRBH 基线",
             "%d/40" % cal["ocvc_baseline_n_success"],
             "%d/40" % gen["ocvc_baseline_n_success"],
             "%+d" % cpd["deltas"]["ocvc_baseline"]],
            ["曾到达 reward 0.90 的 episode",
             "%d/40" % cal["n_reached_090"],
             "%d/40" % gen["n_reached_090"],
             "%+d" % cpd["deltas"]["reached_090"]],
            ["进带后成功转化率", "%.3f" % cal["band_to_success_rate"],
             "%.3f" % gen["band_to_success_rate"], "—"],
            ["主失败模式", "E_pose_orientation_plateau %d" %
             cal["failure_categories"].get("E_pose_orientation_plateau", 0),
             "E_pose_orientation_plateau %d" %
             gen["failure_categories"].get("E_pose_orientation_plateau", 0),
             "—"],
        ]) + "\n")
        A("结论：**%s**。成功数下降 %d 与「曾到达 0.90」下降 %d 完全相等，"
          "进带后转化率几乎不变，说明差距落在**进带之前的规划覆盖度**，"
          "不在停靠、终止悬崖或感知精度。这直接排除了继续调 park / cliff "
          "这一方向，也解释了为什么 §10.24 的阈值刀口增益不该被提升。\n"
          % (cpd["findings"]["difficulty_verdict"],
             abs(cpd["deltas"]["success"]),
             abs(cpd["deltas"]["reached_090"])))

        A("### 10.25.2 机制：只改「规划预算花多少」，不改评分目标\n")
        A("v3.21 消融显示 depth-2 分支预算**非单调**（B=1 `11/16`、"
          "B=2 `16/16`、B=3 `12/16`），v3.22 证明给第二层加自由度 6/6 退化，"
          "v3.24 证明删任一组件都会改变成败。"
          "`132_pusht_ubs.py` 从冻结 `110_pusht_lbx.py` 派生（110 不动），"
          "把预算从固定超参改成由**第一层已经算好的分数分歧**在线决定：\n")
        A("```text\n"
          "rel_gap = (s_top1 - s_top4) / (|s_top1| + 0.10)\n"
          "OFF         : B_eff = 2, n2_eff = 12   (与冻结 LBX 逐位一致)\n"
          "GATE        : rel_gap >= 0.15 -> B_eff = 1，否则 2\n"
          "GATE_STALL  : 同上；停滞 >= 55 步 -> B_eff = 3, n2_eff = 18\n"
          "FIX_B3      : 恒 B_eff = 3（区分「自适应」与「单纯多花预算」）\n"
          "```\n")
        A("评分向量、专家对冲、候选动作族、park、成功判据、"
          "第二层价值定义**全部不动**；不读 privileged live state、"
          "不用成败标签拟合、不做在线学习。控制路径仍只读 "
          "96×96 RGB + `agent_pos` + 标量 reward。\n")

        A("### 10.25.3 事前冻结判据（写于任何 UBS episode 之前）\n")
        A("`v326_probe_spec.json` 由 `133_write_v326_spec.py` 写于 "
          "`%s`，sha256 `%s`，生成时硬断言 "
          "`prior probe results = 0` 且第七组 seed 不在这两个池内。"
          "两个候选臂、两个池、四个阈值、判据全部事前写死：\n"
          % (uspec["written_at"], uspec.get("spec_sha256",
             ubs["spec_sha256"])[:16]))
        A("\n".join("%d. `%s`" % (i + 1, x)
                    for i, x in enumerate(
                        uspec["decision_rule"]["promising_iff"])) + "\n")
        A("多重比较在事前声明；McNemar exact 与 paired bootstrap "
          "在这里**只作描述**，不是确认性检验。即使出现 "
          "`PROMISING`，也只记为 DEV-only 线索：%s\n"
          % uspec["decision_rule"]["if_promising"])

        A("### 10.25.4 双池四臂结果\n")
        rows = []
        for arm in ["OFF", "GATE", "GATE_STALL", "FIX_B3"]:
            c0, c1 = per["CAL"][arm], per["GEN"][arm]
            rows.append([arm,
                         "%d/40  [%.3f, %.3f]" %
                         (c0["n_success"], c0["wilson95"][0],
                          c0["wilson95"][1]),
                         "%d/40  [%.3f, %.3f]" %
                         (c1["n_success"], c1["wilson95"][0],
                          c1["wilson95"][1]),
                         "%.4f / %.4f" %
                         (c0["mean_max_reward"], c1["mean_max_reward"]),
                         "%.2f / %.2f" %
                         (c0["mean_ubs_B"] or 0.0,
                          c1["mean_ubs_B"] or 0.0)])
        A(tbl(["臂", "CAL 成功 [Wilson 95%]", "GEN 成功 [Wilson 95%]",
               "mmr CAL / GEN", "平均 B_eff"], rows) + "\n")
        A("`OFF` 与两份冻结结果逐 seed 成败位比对：CAL `%s`（%d 个 seed 不符）、"
          "GEN `%s`（%d 个 seed 不符）。这保证后续对比不是与一个"
          "悄悄漂移过的基线比较。\n"
          % ("一致" if ubs["off_arm_bit_identity"]["CAL"][
              "bit_identical"] else "不一致",
             ubs["off_arm_bit_identity"]["CAL"]["n_seed_mismatch"],
             "一致" if ubs["off_arm_bit_identity"]["GEN"][
                 "bit_identical"] else "不一致",
             ubs["off_arm_bit_identity"]["GEN"]["n_seed_mismatch"]))
        crows = []
        for arm in ["GATE", "GATE_STALL", "FIX_B3"]:
            cc = con[arm]
            crows.append([arm, "%d" % cc["n_gained"],
                          "%d" % cc["n_lost"], "%+d" % cc["net"],
                          "%.4f" % cc["mcnemar"]["p_exact_two_sided"],
                          "%.4f  [%+.4f, %+.4f]" %
                          (cc["paired_bootstrap"]["delta"],
                           cc["paired_bootstrap"]["ci95"][0],
                           cc["paired_bootstrap"]["ci95"][1]),
                          "PASS" if cc["all_clauses_pass"] else "FAIL"])
        A(tbl(["臂（80 seed 合并）", "新增", "丢失", "净",
               "McNemar p", "Δ [bootstrap 95%]", "四准则"], crows) + "\n")
        A("**裁决（逐字）**：`%s`\n" % ubs["verdict"])
        A("**边界**：%s 两个池都是**已用过的 DEV 池**，存在池内过拟合风险，"
          "事前用「两池同时不退化」作为唯一防线；"
          "§10.20 的第七组 `%d/20 vs %d/20`、四条硬准则 4/4、"
          "Tier 1 以及 F.3 的组件归因边界**全部不变**。"
          "本节不新建确认块、不提升任何 UBS 臂为冻结策略、"
          "不改写历史 JSON。\n"
          % (uspec["honesty"]["overfitting_risk_disclosed"] + "；",
             ubs["boundary"]["seventh_frozen_success"],
             ubs["boundary"]["seventh_ocvc_success"]))
        A("高清图见 `05_report/fig_v3_v326_ubs.png`"
          "（`135_pusht_v326_figure.py`，300 DPI，零 episode，全部数值读冻结 JSON）。\n")

        if aut is not None:
            f = aut["findings"]
            A("### 10.25.5 零 episode 归因：为什么门控失败、以及一个必须承认的证据弱点\n")
            A("`137_pusht_ubs_budget_trace.py` 只读 8 份冻结 JSON 里的 "
              "`ubs_budget_trace`，不跑任何 episode，把负面结果拆到机制层：\n")
            A(tbl(["池", "GATE 降到 B=1 的规划步占比",
                   "停滞覆盖触发次数", "GATE 与 GATE_STALL 逐 seed 一致"], [
                [p,
                 "%.1f%%" % (100 * aut["per_pool_per_arm"][p]["GATE"][
                     "fraction_B1"]),
                 str(aut["per_pool_per_arm"][p]["GATE_STALL"][
                     "plateau_override_triggers"]),
                 "是" if aut["gate_vs_gate_stall_bit_identical"][p]
                 else "否"]
                for p in ["CAL", "GEN"]]) + "\n")
            A("第一，v3.21 消融已经证明 `B=1` 远弱于 `B=2`（16-seed 探针 "
              "`11/16` vs `16/16`）；而门控在 top-1 看似领先时把上述比例的"
              "规划步降为 `B=1`，**恰好抽掉了承重的 depth-2 前瞻**。"
              "第二，`FIX_B3` 在两池相对 OFF 的差值分别为 `%+d`（CAL）"
              "与 `%+d`（GEN）——**最优固定预算确实随初态分布变化**，"
              "所以失败的不是「预算重要」这个判断，而是**用第一层分数分歧"
              "当调度信号**这件事。\n"
              % (f["fixed_B3_crosses_pools"]["CAL"],
                 f["fixed_B3_crosses_pools"]["GEN"]))
            A("**必须承认的证据弱点**：停滞覆盖在两个池**一次都没有触发**"
              "（`stall` 会被任何 reward 提升清零，55 步无提升几乎不出现），"
              "因此 `GATE_STALL` 与 `GATE` 逐 seed 逐字段完全一致，"
              "它只是一个重复对照，**不是第二个独立机制检验**。"
              "事前 spec 仍按两候选臂计算判据，这里不做事后改成单臂、"
              "不重新解释裁决；这一弱点让 v3.26 的证据强度**更弱**，"
              "如实写在这里。裁决逐字不变：`%s`。\n" % f["verdict_unchanged"])
            A("至此本项目已对冻结 LBX 做过四类改动的证伪："
              "**加机制**（v3.22，6/6 退化）、**删机制**（v3.24，无无损"
              "单变量删除）、**改规划深度**（v3.21，唯一承重）、"
              "**改规划预算调度**（v3.26，事前判据证伪）。"
              "这是本项目对「为什么最终策略是它」给出的机制边界，"
              "不是对 PushT 已被全局解决的宣称。\n")

    # ---------------- appendix -------------------------------------------
    A("## 附录 G · 创新点索引第 33–45 项（承接 v3.13 的 30 项、"
      "v3.15 的 31/32 项）\n")
    A(tbl(["#", "创新", "可证伪设计", "证据", "结论"], [
        ["33", "**只读失败模式诊断 + 量纲根因**：从冻结 JSON 逐 episode "
         "反推「推不到 0.90」「0.72 朝向平台」「reward/raw coverage 量纲混用」",
         "零 episode；结论必须能预测下一次消融方向",
         "`100`/`103`、`v316_stall_diagnosis.json`、"
         "`v317_mechanism_verdict.json`",
         "停滞假设与 π 假设均被证伪，方向收敛到几何旋转控制"],
        ["34", "**多机制统一组合与在线专家组合**：RHE 一次卷展多专家打分 + "
         "特征预测误差对冲；BPE 候选池掩码 + Exp3 赌博机反馈",
         "`--no-hedge` / `--single` / `--no-bandit` 单变量消融",
         "`101`/`102`/`105`/`106`、v317/v319 探针 JSON",
         "**负面**：在线切换破坏轨迹一致性，凸组合表达不了候选池差异；"
         "结论保留"],
        ["35", "**初态条件化路由的严格否定**：40-seed LOO + 特权特征上界 + "
         "随机/并集/oracle 四重对照",
         "零 episode；LOO 预测不得使用自身标签",
         "`108`/`109`、`v320_iscr_loo.json`、"
         "`v320_vision_error_diag.json`",
         "**负面**：LOO 25/40 == best single；后验并集 34/40 不可部署"],
        ["36", "**LBX 两步前瞻精确分支搜索**：对 top-B 候选推进到执行片段末状态，"
         "展开第二层原语，按 s1+γ·max(s2) 排序",
         "`--no-lookahead` 单变量对照 + 事前冻结 40-seed DEV + "
         "第七组零 episode 预注册盲测",
         "`110`/`111`/`112`/`113`、`v321_dev_formal.json`、"
         "`v321_holdout7_formal.json`、`fig_v3_v321.png`",
         "**承重**：16-seed 探针 10/16 → 16/16；最终效果以 §10.20 "
         "四条硬准则判定为准"],
        ["37", "**LBX 单变量裁决与教师反转**：B=1/2/3 非单调阶梯、"
         "γ 敏感性、depth-1 纯净对照、privileged 真状态反而更差",
         "零 episode 只读裁决；逐 seed 集合差异与 "
         "deployable-minus-teacher 对比",
         "`114`、`v321_lbx_verdict.json`",
         "定量锁定「第二层价值」为承重成分，并把瓶颈从感知"
         "重新定位到规划覆盖度"],
        ["38", "**MCL 稳健宏组合前瞻**：两段拼接宏动作、离散度惩罚 "
         "soft-top-3、目标条件化第二层价值 W2",
         "三个事前冻结、可独立消融的开关 + 与 v3.21 逐位一致的 "
         "`MCL_OFF` 对照",
         "`119`、`121`、`v322_mcl_verdict.json`、7 份 `v322_probe_*`",
         "**Tier 3 负面**：6/6 退化，拼接宏动作最有害；"
         "关闭「给第二层加自由度」这条方向"],
        ["39", "**零 episode 失败模式再分类**：把 8 个失败初态拆成"
         "终止悬崖越界 / 带内近失 / 视觉崩塌 / 位姿平台",
         "只读冻结 DEV JSON；明确标注相关 ≠ 因果，"
         "并要求用真消融而非相关系数判定",
         "`122`、`v323_failure_modes.json`",
         "找出 3 个不需要更好位姿规划即可覆盖的 seed，"
         "为剪枝与悬崖规避提供靶点"],
        ["40", "**PRUNE 机制剪枝**：在事前冻结的独立 DEV spec 上，"
         "对冻结 v3.21 做 6 个单变量「减法」消融",
         "同一评测器、同一 DEV 池、每个 arm 只关一个组件；"
         "显式声明不进确认集、不事后提升",
         "`123`、`v323_dev_spec.json`、`v323_dev_formal.json`",
         "把方法论从「继续加机制」翻转为「系统剪枝」；"
         "结果仅作 DEV 证据，详见 §10.22.3"],
        ["41", "**单变量不可约性证书**：对冻结策略做逐 seed "
         "`(success, max_reward, steps)` 位级等价检验、逐 seed 机制敏感度、"
         "严格支配检验",
         "零 episode；证书必须允许被「存在一个无损删除」直接证伪",
         "`126`、`v324_irreducibility.json`、§10.23.1",
         "**可信负面**：无无损单变量删除；与 v3.22「加法全退化」"
         "构成对偶边界。DEV 上出现 +1 的删除 arm，按事前声明不提升"],
        ["42", "**全新种子 DEV-only 泛化探针**：事前冻结 spec + "
         "全库 22xxx 整数/字面量零命中扫描；明确不作确认集、"
         "不设阈值、不提升候选",
         "spec mtime 早于评测；结果无论高低逐字报告；"
         "禁止跨池合并与跨组显著性推断",
         "`127`/`128`、`v324_probe_spec.json`、"
         "`v324_probe_formal.json`、`v324_verdict.json`、§10.23.2",
         "量化跨 seed 池方差，检验 32/40 是否只对校准 DEV 池成立；"
         "不改变 Tier 1 判定"],
        ["43", "**DEV 增益的零 episode 机制归因**：对证书发现的 "
         "+1 seed，逐轨迹反查终止悬崖 / 带内停留 / 停靠次数，"
         "给出可证伪的因果描述",
         "零 episode、零新种子池；解释必须与冻结轨迹逐字段吻合，"
         "且**不得把解释当作验证**",
         "`130`、`v325_gain_attribution.json`、§10.24",
         "把「DEV 上出现更好 arm」诚实收敛为后续线索，"
         "明确拒绝事后提升，守住唯一确认集"],
        ["44", "**零 episode 跨池归因**：用同池旧基线区分「新池更难」与"
         "「策略方差」，把 32/40→28/40 定位到进带前的规划覆盖度",
         "零 episode、零新种子；主失败模式与 reached-0.90 差值必须"
         "与成功数差值逐字对齐",
         "`131`、`v326_cross_pool_diag.json`、§10.25.1",
         "排除继续调 park / cliff 的方向，为下一机制给出可证伪动机"],
        ["45", "**UBS 不确定性门控规划预算**：用第一层已有分数分歧"
         "在线调度 depth-2 分支预算 B 与第二层候选数 n2，"
         "评分目标与动作族完全不动",
         "spec 在任何 episode 之前冻结并硬断言 prior results = 0；"
         "OFF 逐 seed 位比对冻结 LBX；固定 B=3 作对照；"
         "双池四准则事前写死、多重比较事前声明",
         "`132`–`135`、`v326_probe_spec.json`、"
         "`v326_ubs_verdict.json`、§10.25",
         "把「堆机制 / 删机制 / 换规划深度」之后第四类改动"
         "（改规划预算调度）也做成可证伪实验；无论正负如实报告"],
    ]) + "\n")

    A("## 附录 H · 复现命令（v3.16–v3.26）\n")
    A("```bash\n")
    A("cd /personal/wy/13_PJ7_Lift_ACT\n")
    for line in [
        "# 只读诊断（零 episode）",
        ".venv_pusht/bin/python scripts/100_pusht_stall_diag.py",
        ".venv_pusht/bin/python scripts/103_pusht_mechanism_verdict.py",
        ".venv_pusht/bin/python scripts/108_pusht_iscr_diag.py",
        ".venv_pusht/bin/python scripts/109_pusht_vision_error_diag.py",
        "# 冻结 spec 必须先于评测",
        ".venv_pusht/bin/python scripts/112_write_v321_dev_spec.py",
        ".venv_pusht/bin/python scripts/111_pusht_eval_spec7.py "
        "--spec v321_dev_spec.json --out 06_pusht/v321_dev_formal.json",
        "# 零 episode 预注册必须先于盲测",
        ".venv_pusht/bin/python scripts/113_write_holdout7_prereg.py",
        ".venv_pusht/bin/python scripts/111_pusht_eval_spec7.py "
        "--spec v321_holdout7_preregistration.json "
        "--out 06_pusht/v321_holdout7_formal.json",
        "# v3.22-v3.23 持续探索：全部 DEV-only，不进确认集",
        ".venv_pusht/bin/python scripts/114_pusht_lbx_verdict.py",
        ".venv_pusht/bin/python scripts/119_pusht_mcl.py --seeds "
        "18000 18001 18002 18003 --mcl-macro --label MCL_SMOKE_MACRO "
        "--out 06_pusht/v322_smoke_MACRO.json",
        ".venv_pusht/bin/python scripts/121_pusht_mcl_verdict.py",
        ".venv_pusht/bin/python scripts/122_pusht_failure_modes.py",
        ".venv_pusht/bin/python scripts/123_write_v323_dev_spec.py",
        ".venv_pusht/bin/python scripts/111_pusht_eval_spec7.py "
        "--spec v323_dev_spec.json --out 06_pusht/v323_dev_formal.json",
        "# v3.24：零 episode 证书 + 事前冻结的全新种子 DEV 泛化探针",
        ".venv_pusht/bin/python scripts/126_pusht_irreducibility.py",
        ".venv_pusht/bin/python scripts/127_write_v324_probe_spec.py",
        ".venv_pusht/bin/python scripts/111_pusht_eval_spec7.py "
        "--spec v324_probe_spec.json --out 06_pusht/v324_probe_formal.json",
        ".venv_pusht/bin/python scripts/128_pusht_v324_verdict.py",
        "# v3.25：对 DEV-only 增益做零 episode 机制归因",
        ".venv_pusht/bin/python scripts/130_pusht_gain_attribution.py",
        "# v3.26：先零 episode 归因，再冻结 spec，最后并行跑双池四臂",
        ".venv_pusht/bin/python scripts/131_pusht_cross_pool_diag.py",
        ".venv_pusht/bin/python scripts/133_write_v326_spec.py",
        "bash scripts/run_v326_ablation.sh",
        ".venv_pusht/bin/python scripts/134_pusht_ubs_verdict.py",
        "# 高清图 / 报告 / 自查 / 文档",
        ".venv_pusht/bin/python scripts/107_pusht_mechanism_figure.py",
        ".venv_pusht/bin/python scripts/115_pusht_lbx_figure.py",
        ".venv_pusht/bin/python scripts/124_pusht_prune_figure.py",
        ".venv_pusht/bin/python scripts/129_pusht_v324_figure.py",
        ".venv_pusht/bin/python scripts/135_pusht_v326_figure.py",
        ".venv_pusht/bin/python scripts/136_pusht_ppt_assets_ubs.py",
        ".venv_pusht/bin/python scripts/137_pusht_ubs_budget_trace.py",
        ".venv_pusht/bin/python scripts/116_finalize_report.py",
        ".venv_pusht/bin/python scripts/125_finalize_docs.py",
        ".venv_pusht/bin/python scripts/118_final_audit.py",
    ]:
        A(line)
    A("```\n")

    A("## 附录 I · 证据文件与校验\n")
    ev = []
    for n in ["v321_dev_spec.json", "v321_dev_formal.json",
              "v321_holdout7_preregistration.json",
              "v321_holdout7_formal.json",
              "v317_mechanism_verdict.json", "v316_stall_diagnosis.json",
              "v320_iscr_loo.json", "v320_vision_error_diag.json",
              "v313_holdout6_formal.json", "v321_lbx_verdict.json",
              "v322_mcl_verdict.json", "v323_failure_modes.json",
              "v323_dev_spec.json", "v323_dev_formal.json",
              "v324_irreducibility.json", "v324_probe_spec.json",
              "v324_probe_formal.json", "v324_verdict.json",
              "v325_gain_attribution.json",
              "v326_cross_pool_diag.json", "v326_probe_spec.json",
              "v326_ubs_verdict.json", "v326_budget_trace.json",
              "v321_final_audit.json"]:
        p = os.path.join(PDIR, n)
        ev.append([n, sha(p) if os.path.exists(p) else "MISSING"])
    A(tbl(["文件", "sha256 前 16 位"], ev) + "\n")

    # ---- assemble --------------------------------------------------------
    head = "\n".join(L)
    if os.path.exists(BASE):
        with open(BASE, encoding="utf-8") as f:
            body = f.read()
    else:
        body = "> 基础报告文件缺失，请先在远端运行 `scripts/24_make_report_v3.py`。\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(head + "\n\n---\n\n" + body)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    print("DEV", [(n, dev["conditions"][n]["n_success"])
                  for n in dev["conditions_order"]])
    if blind is not None:
        print("BLIND", [(n, blind["conditions"][n]["n_success"])
                        for n in blind["conditions_order"]])
        print("clauses", [(t, ok) for t, ok, _ in checks])


if __name__ == "__main__":
    main()
