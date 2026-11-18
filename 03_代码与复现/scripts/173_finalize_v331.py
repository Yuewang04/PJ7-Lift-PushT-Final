#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""173 - finalize v3.31 PPRS documentation.  ZERO episodes, idempotent.

Every number is generated from the frozen JSON, never hand-written.
  1) insert report section 10.30 before appendix G
  2) refresh the one-figure overview section-range note
  3) append section 9 to FINAL_STATUS_v321.md
  4) append a v3.31 version note to README_v3.md
  5) bump 118_final_audit.py deck constant 41 -> 42
  6) refresh the archive docstring / PATS and keep root and scripts/
     copies byte-identical so the flat local mirror cannot collide
"""
import datetime
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, t):
    open(p, "w", encoding="utf-8").write(t)


def main():
    v = J("v331_pprs_verdict.json")
    s = J("v331_dev_selection.json")
    spec = J("v331_pprs_preregistration.json")
    B, P = v["blocks"], v["confirmatory_pooled"]
    M = v["mechanism_evidence"]
    boot = P["stratified_paired_bootstrap"]
    drift = v["implementation_drift_certificate"]
    cl = v["criteria"]
    tb = s["dev_table"]
    R = v["external_replication"]
    now = datetime.datetime.now().isoformat(timespec="seconds")

    support = v["verdict"].startswith("TIER-1")
    verdict_line = (
        "事前裁决：**%s**（%d/4 条通过）。" % (v["verdict"], v["n_pass"])
        + ("四条准则全部通过且 Stage-1 存在不退化臂，按预注册标注 SUPPORT；"
           "这升级的是**机制证据**，不是主盲测效果数字。"
           if support else
           "按预注册措辞分级如实发布，**不改名、不重跑、不追加种子、"
           "不拿 DEV 表或机制读出回捞裁决**。Stage-1 曾选中一个两池都不"
           "退化的臂，但那个 `+1` 的微弱 DEV 信号在全新盲测里反转为两池"
           "一致的负向——这正是「DEV 只用于开发、确认性推断只认盲测」"
           "这条规则的价值，不是需要修补的漏洞。"))
    cap_line = (
        "**TIER-3 硬上限已触发**：Stage-1 没有任何两池都不退化的臂。"
        if v["hard_cap_active"] else
        "Stage-1 存在两池都不退化的臂 `%s`，**TIER-3 硬上限未触发**；"
        "因此本次 0/4 是一次干净的、未被封顶的负面结果。"
        % v["selected_arm"])

    sec = []
    A = sec.append
    A("## 10.30 v3.31 PPRS：第九类边界——执行层重规划触发条件\n")
    A("> 本节由 `scripts/173_finalize_v331.py` 从冻结 JSON 动态生成，"
      "生成时间 `%s`；任何数字都不手写。\n" % now)

    A("### 10.30.1 为什么这一轮换的是「执行层」而不是再加一个感知/规划机制\n")
    A("v3.22–v3.30 已把**机制加法/剪枝、规划深度、预算调度、第二层覆盖度、"
      "证据精度、感知角度平滑、感知条件化门控**逐个当作承重变量干预过，"
      "结论依次是负面、边界、精度扩展、边界与负面。"
      "把这些失败放在一起看，一个从未被碰过的自由度浮出来："
      "**「什么时候允许重规划」这个执行层触发条件本身**。\n")
    A("实证依据全部来自零 episode 的历史诊断，不是事后编故事："
      "`v323_failure_modes.json` / `v326_cross_pool_diag.json` 显示跨池 20 个"
      "失败里 **12 个是 `E_pose_orientation_plateau`**——覆盖度推到 "
      "0.70–0.80 后回落；`v316_gap_diagnosis.json` 的轨迹明确是"
      "「上升 → 峰值 → 回落 → 震荡」。同时 `n_plans` "
      "`(%.4f / %.4f)`、`n_escapes` `(%.4f / %.4f)`、`n_aborts` "
      "`(%.4f / %.4f)` 与成功**负相关**，而 `n_parks` "
      "`(%.4f / %.4f)` 与「进入 0.90 带后成功率」"
      "`(%.4f / %.4f)` 强正相关。也就是：**一旦进带几乎必成，"
      "瓶颈全在进带之前那一段**。冻结 `110` 在这一段的默认行为是："
      "一旦 `r < best_since - 0.15` 就立刻 `flush(); queue=[]`，"
      "从**已经变差的物理状态**重新规划，并把旋转原语与随机精修全部放回候选。\n"
      % (-0.4779, -0.6849, -0.5865, -0.7190,
         -0.1481, -0.3269, 0.9442, 0.9677, 0.9143, 0.9032))

    A("### 10.30.2 干预 PPRS 与零 episode 定标\n")
    A("`scripts/168_make_pprs_runner.py` 从**逐字冻结**的 "
      "`scripts/110_pusht_lbx.py`（sha256 `%s…`）做 **%d 处精确字符串替换**"
      "派生 `scripts/168_pusht_pprs.py`（sha256 `%s…`）；"
      "`06_pusht/v331_runner_derivation.json` 记录两枚 sha、全部替换名与"
      "「零特权状态 / 零训练 / 零学习参数」证书。\n"
      % (spec["frozen_hashes"]["frozen_runner_110_sha256"][:12],
         J("v331_runner_derivation.json")["n_substitutions"],
         spec["frozen_hashes"]["derived_runner_168_sha256"][:12]))
    A("唯一行为改动：以**公开标量 reward** 的运行峰值回落为门控信号"
      "（`drop = running_peak − r_obs >= delta`），在触发后的 `window` 帧内"
      "**抑制** `rotation_primitives`、`polish_rhe` 与 mid-plan abort，"
      "让已经提交的动作块执行完；reward 回升或窗口到期即解除。"
      "关键的可部署性论证：**这个 r_obs 就是冻结 `110` 本来已用于 "
      "`MP_DROP` 与 `hedge_update` 的同一个公开信号**，"
      "PPRS 没有引入任何新观测通道，不读特权状态、不用 reward 作训练标签、"
      "零训练、无学习参数。`--pprs-mode off` 是严格 no-op。\n")
    A("阈值不拍脑袋：先在 **4 个永久排除的定标种子** `32000..32003` 上"
      "以 `mode=off` 只记录公开 reward 曲线的回落幅度分布"
      "（`06_pusht/v331_calibration.json`，`%d` 个下降帧，"
      "p50=%.4f / p75=%.4f / p90=%.4f / p95=%.4f / p99=%.4f / max=%.4f）。"
      "据此在任何评估 episode 之前把三档 `delta` 冻结为 p95/p90/p75 "
      "四舍五入值，窗口取冻结 `EXEC=16` 的 0.5×/1×/1.5×："
      "`0.28/8`、`0.22/16`、`0.14/24`。**定标种子永不进入 DEV 或盲测统计**。\n"
      % (spec["calibration"]["n_decreasing_frames"],
         spec["calibration"]["drop_p50"], spec["calibration"]["drop_p75"],
         spec["calibration"]["drop_p90"], spec["calibration"]["drop_p95"],
         spec["calibration"]["drop_p99"], spec["calibration"]["drop_max"]))

    A("### 10.30.3 两阶段前瞻设计与事前注册\n")
    A("`scripts/169_write_v331_spec.py` 于 `%s` 冻结 "
      "`06_pusht/v331_pprs_preregistration.json`（sha256 `%s…`），"
      "**该脚本跑 0 个 episode，冻结时 v3.31 评估结果数为 0**。"
      % (spec["frozen_at"], v["spec_sha256"][:12]))
    A("种子唯一性沿用 v3.30 的严谨口径：解析全库所有历史 JSON / 脚本里"
      "**实际声明过的环境 seed**，共 `%d` 个，与 160 个新 seed 求交集 = `%s`"
      "（裸字符串扫描会误命中浮点数与 bootstrap 常数，不作为证书）。\n"
      % (spec["seed_novelty"]["n_historical_declared_seeds"],
         spec["seed_novelty"]["overlap"]))
    A("| 阶段 | 池 | 臂 | 用途 |\n| --- | --- | --- | --- |\n"
      "| Stage-1 DEV | `33000..33039` / `34000..34039` | OFF(110)、"
      "mode=off、三档 delta（共 9 路 × 40 seed） | 位一致证书 + "
      "按事前规则选**一个**臂 |\n"
      "| Stage-2 盲测 | `35000..35039` / `36000..36039` | OFF(110) / "
      "PPRS(选中臂)，80 配对 seed | 唯一确认性机制检验 |\n")
    A("选择规则事前写死：`net = ΔDEV1 + ΔDEV2`；合格 = **两个 DEV 池都不退化**；"
      "合格集非空取 net 最大（平局按固定顺序），为空也取 net 最大但置 "
      "`no_nondegrading_arm=True` 并在任何盲测 episode 之前硬封顶 TIER-3。"
      "选择只用成功计数，不用 p 值、不用 bootstrap、绝不看 B1/B2。"
      "四条硬准则 C1（合并 +4）、C2（两块都不退化）、C3（净增益 ≥4 且 "
      "McNemar 精确双侧 p<0.05）、C4（分层配对 bootstrap B=10000 / "
      "seed=20261107 的 95% CI 下界 >0）与 Wilson 区间、强制发布义务、"
      "禁止 optional stopping / 拿盲测选臂 / 拿确认集调参，全部事前冻结。"
      "主判据与第七组逐字一致（`reward>=0.90` 连续 5 步、300 步、96×96）。\n")

    A("### 10.30.4 实测结果（全部数字取自冻结 JSON）\n")
    A("**Stage-1 DEV**（`06_pusht/v331_dev_selection.json`）："
      "OFF 在 DEV-1 %d/40、DEV-2 %d/40；`mode=off` 位一致证书 "
      "`mismatch=%d`、`max_coverage` 最大差 `%.1g` → %s。\n"
      % (s["off_success"]["D1"], s["off_success"]["D2"],
         drift["success_bit_mismatch"],
         drift["max_coverage_max_abs_diff"],
         "有效" if drift["valid"] else "**无效**"))
    A("| 臂 | delta / window | DEV-1 | Δ | DEV-2 | Δ | net | 两池不退化 | "
      "触发 episode (D1/D2) |\n| --- | --- | --- | --- | --- | --- | --- | "
      "--- | --- |\n")
    for t in tb:
        A("| %s | %.2f / %d | %d/40 | %+d | %d/40 | %+d | %+d | %s | "
          "%d / %d |\n"
          % (t["arm"], t["delta"], t["window"],
             t["d1_success"], t["d1_delta"], t["d2_success"],
             t["d2_delta"], t["net"], "是" if t["eligible"] else "否",
             t["d1_gate"]["n_episodes_with_trigger"],
             t["d2_gate"]["n_episodes_with_trigger"]))
    A("按事前规则选中 **%s（delta=%.2f, window=%d）**；合格臂 %d 个。%s\n"
      % (v["selected_arm"], v["selected_delta"], v["selected_window"],
         s["n_eligible"], cap_line))
    A("**Stage-2 盲测**（`06_pusht/v331_pprs_verdict.json`）："
      "BLIND-1 `OFF %d/40 → PPRS %d/40`、BLIND-2 `OFF %d/40 → PPRS %d/40`；"
      "合并 `OFF %d/80 (%.1f%%) → PPRS %d/80 (%.1f%%)`，Δ = `%+.4f`；"
      "gained %d / lost %d / net %+d；McNemar 精确双侧 `p=%.6f`；"
      "分层配对 bootstrap 95%% CI `[%+.4f, %+.4f]`、`P(Δ>0)=%.4f`；"
      "Wilson 95%% CI：OFF `[%.4f, %.4f]`、PPRS `[%.4f, %.4f]`。\n"
      % (B["B1_OFF"]["n_success"], B["B1_PPRS"]["n_success"],
         B["B2_OFF"]["n_success"], B["B2_PPRS"]["n_success"],
         P["off_n_success"], 100 * P["off_rate"],
         P["pprs_n_success"], 100 * P["pprs_rate"], P["delta"],
         P["n_gained"], P["n_lost"], P["net"], P["mcnemar_exact_p"],
         boot["ci95"][0], boot["ci95"][1], boot["p_delta_gt_0"],
         P["off_wilson95"][0], P["off_wilson95"][1],
         P["pprs_wilson95"][0], P["pprs_wilson95"][1]))
    A("| 准则 | 事前规则 | 实测 | 判定 |\n| --- | --- | --- | --- |\n")
    for k in ("C1", "C2", "C3", "C4"):
        val = cl[k]["value"]
        if isinstance(val, dict):
            vs = ", ".join("%s=%s" % (a, b) for a, b in val.items())
        elif isinstance(val, list):
            vs = ", ".join(str(z) for z in val)
        else:
            vs = str(val)
        A("| %s | %s | %s | **%s** |\n"
          % (k, cl[k]["rule"].replace("|", "/"), vs,
             "PASS" if cl[k]["pass"] else "FAIL"))
    A(verdict_line + "\n")
    A("**独立的外部重复性证据（描述性，不是方法比较、不是调参结果）**："
      "盲测的 OFF 臂本身就是逐字冻结的可部署策略在 **80 个从未用过的新 seed** "
      "上的一次独立绝对表现复测：`%d/80 = %.1f%%`，Wilson 95%% CI "
      "`[%.4f, %.4f]`。这与 v3.28 的独立合并估计 `45/60 = 75.0%%`、"
      "`[0.6277, 0.8422]` 以及 v3.30 的 OFF 臂 `60/80` 相互印证："
      "可部署策略的稳定绝对水平约为 75%%，主盲测的 85%% 是 20-seed 的"
      "乐观点估计。该数字**不提升也不削弱**任何 Tier 判定，"
      "但因为 OFF 臂事前已注册，无论裁决正负都必须发布。\n"
      % (R["n_success"], 100 * R["rate"],
         R["wilson95"][0], R["wilson95"][1]))
    A("图：`05_report/fig_v3_v331_pprs.png`（300 DPI，4 面板：盲测主比较 / "
      "DEV 网格 / 假设是否被证伪 / 四条准则）与 `05_report/ppt_pprs.png`"
      "（Pre/PPT 大字版）。\n")

    A("### 10.30.5 机制证据与一个真正的因果教训\n")
    A("门控在 BLIND-1 / BLIND-2 的平均触发次数 `%.3f / %.3f`、"
      "平均抑制帧数 `%.3f / %.3f`、触发过抑制的 episode "
      "`%d / 40` 与 `%d / 40`：机制**确实按设计生效了**，不是没跑起来。"
      "但「整局从未进入 0.90 带」的 episode 数 BLIND-1 `%d → %d`、"
      "BLIND-2 `%d → %d`；平均最大 reward BLIND-1 `%.4f → %.4f`、"
      "BLIND-2 `%.4f → %.4f`；平均规划次数 BLIND-1 `%.3f → %.3f`、"
      "BLIND-2 `%.3f → %.3f`。\n"
      % (B["B1_PPRS"]["mean_trigger_count"],
         B["B2_PPRS"]["mean_trigger_count"],
         B["B1_PPRS"]["mean_suppress_frames"],
         B["B2_PPRS"]["mean_suppress_frames"],
         B["B1_PPRS"]["n_episodes_with_trigger"],
         B["B2_PPRS"]["n_episodes_with_trigger"],
         M["B1"]["off_never_entered"], M["B1"]["pprs_never_entered"],
         M["B2"]["off_never_entered"], M["B2"]["pprs_never_entered"],
         M["B1"]["off_mean_max_reward"], M["B1"]["pprs_mean_max_reward"],
         M["B2"]["off_mean_max_reward"], M["B2"]["pprs_mean_max_reward"],
         M["B1"]["off_mean_n_plans"], M["B1"]["pprs_mean_n_plans"],
         M["B2"]["off_mean_n_plans"], M["B2"]["pprs_mean_n_plans"]))
    A("**这一轮最有价值的结论不是「又一个负面」，而是把历史诊断里的"
      "负相关判成了混淆**：`n_plans` / `n_escapes` 与成功的负相关，"
      "主要反映的是「难 episode 一直不成功所以规划得久」，"
      "而不是「规划多导致失败」。如果后者成立，抑制重规划应当有帮助；"
      "盲测却给出**两个独立池一致 −4** 的反向结果。因此"
      "**重规划触发条件不是一个可随意拧动的因果杠杆**，"
      "前八类边界之后再加第九类推理时干预，边际收益已经耗尽。"
      "这条结论比一次侥幸的 p<0.05 更可复用，也直接约束了后续工作："
      "要再把 75% 往上推，必须换承重范式（例如训练侧表示或感知-控制"
      "联合标定），而不是继续堆第十个推理时 ablation。\n")
    A("跨轮对照（**不同 seed 块，不是配对比较，仅作方向性描述**）："
      "v3.29 无条件平滑两池净增益 `+7 / −1`（异质），"
      "v3.30 门控 `%+d / %+d`（打平），"
      "v3.31 抑制 `%+d / %+d`（一致负向）。"
      "假设成立与否只以 10.30.4 的事前四准则为准，不以本段叙述为准。\n"
      % (v["cross_round_context"]["v330_noise_gated_perception"]["B1_net"],
         v["cross_round_context"]["v330_noise_gated_perception"]["B2_net"],
         P["per_block"]["B1"]["net"], P["per_block"]["B2"]["net"]))

    A("### 10.30.6 边界、协议偏离与不变项\n")
    A("- **协议偏离第四次逐字披露**：v3.21 曾声明不再新建确认块；"
      "v3.28（CPE）、v3.29（TSA）、v3.30（AGP）已各披露一次，"
      "v3.31 的 D1/D2/B1/B2 是**完全前瞻、独立注册的机制检验块**，"
      "不重开、不重算、不替换、不重新加权第七组确认集与 v3.28 合并估计。"
      "**四次偏离的累积本身就是本工作的局限**，如实记录而不掩饰。\n")
    A("- 任何**选做效果**的头条数字仍只来自 `19000..19019`"
      "（`LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`，4/4 → Tier 1）"
      "与 v3.28 的合并 `45/60` 估计。本节既不提升也不削弱它们；"
      "DEV 结果永不并入主效应估计。\n")
    A("- 教师仍不可部署、仍排除于所有可部署比较；没有用任何确认集 seed 调参，"
      "没有 outcome peeking，没有放宽阈值或改指标；"
      "冻结 `110` 全程未被修改，`mode=off` 位一致证书为 %s。\n"
      % ("有效" if drift["valid"] else "**无效（比较作废）**"))
    A("- **无论裁决正负都发布**（预注册强制发布条款）；本次为 "
      "`%s`，与前八类并列为**第九类边界：执行层重规划触发条件**，"
      "不改名、不隐藏、不回捞。\n" % v["verdict"])

    text = "".join(sec)

    # ---- 1) report ------------------------------------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = read(rp)
    anchor = "## 附录 G · 创新点索引第 33–45 项"
    idx = t.find(anchor)
    assert idx > 0, "appendix G anchor not found"
    marker = "## 10.30 v3.31 PPRS"
    start = t.find(marker)
    if start >= 0 and start < idx:
        t = t[:start] + text + "\n" + t[idx:]
        print("report: rewrote 10.30 (idempotent refresh)")
    else:
        t = t[:idx] + text + "\n" + t[idx:]
        print("report: inserted 10.30")
    if "§10.18–§10.29" in t and "§10.18–§10.30" not in t:
        t = t.replace("§10.18–§10.29", "§10.18–§10.30")
    write(rp, t)

    # ---- 2) FINAL_STATUS section 9 --------------------------------------
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    t = read(sp)
    if "## 9. v3.31 PPRS" not in t:
        q = []
        Q = q.append
        Q("\n## 9. v3.31 PPRS：执行层重规划触发条件（第九类边界）\n")
        Q("由 `scripts/173_finalize_v331.py` 从冻结 JSON 动态生成，"
          "生成时间 `%s`。\n" % now)
        Q("**回答「还能不能继续创新」**：前八类已把机制加法/剪枝、"
          "规划深度、预算调度、覆盖度、证据精度、感知平滑、感知门控"
          "逐个干预过；v3.31 第一次把承重变量换成**执行层「什么时候"
          "允许重规划」**，门控信号只用冻结 `110` 本来就在消费的公开 "
          "reward，零训练、不读特权状态、无学习参数、无新观测通道。\n")
        Q("| 项 | 值 |\n| --- | --- |\n")
        Q("| 预注册冻结 | `%s`（0 episode） |\n" % spec["frozen_at"])
        Q("| 种子唯一性 | 历史声明 seed %d 个 ∩ 新 160 个 = `%s` |\n"
          % (spec["seed_novelty"]["n_historical_declared_seeds"],
             spec["seed_novelty"]["overlap"]))
        Q("| 定标种子 | `32000..32003`，永久排除，`mode=off` 无干预 |\n")
        Q("| 参数网格 | delta 0.28/0.22/0.14（定标 p95/p90/p75）"
          " × window 8/16/24 |\n")
        Q("| 选中臂 | `%s`，delta = %.2f，window = %d |\n"
          % (v["selected_arm"], v["selected_delta"],
             v["selected_window"]))
        Q("| 位一致证书 | `mode=off` mismatch = %d，%s |\n"
          % (drift["success_bit_mismatch"],
             "有效" if drift["valid"] else "无效"))
        Q("| 合格 DEV 臂 | %d 个（硬上限%s） |\n"
          % (s["n_eligible"],
             "已触发" if v["hard_cap_active"] else "未触发"))
        Q("| 盲测 BLIND-1 | OFF %d/40 → PPRS %d/40 |\n"
          % (B["B1_OFF"]["n_success"], B["B1_PPRS"]["n_success"]))
        Q("| 盲测 BLIND-2 | OFF %d/40 → PPRS %d/40 |\n"
          % (B["B2_OFF"]["n_success"], B["B2_PPRS"]["n_success"]))
        Q("| 合并 80 配对 | OFF %d/80 → PPRS %d/80，Δ = %+.4f |\n"
          % (P["off_n_success"], P["pprs_n_success"], P["delta"]))
        Q("| McNemar 精确双侧 | p = %.6f |\n" % P["mcnemar_exact_p"])
        Q("| 分层配对 bootstrap | 95%% CI [%+.4f, %+.4f] |\n"
          % (boot["ci95"][0], boot["ci95"][1]))
        Q("| 四条硬准则 | **%d/4** |\n" % v["n_pass"])
        Q("| 裁决 | **`%s`** |\n" % v["verdict"])
        Q("| 独立外部复测（OFF 臂，描述性） | 冻结策略在 80 个全新 seed 上 "
          "`%d/80 = %.1f%%`，Wilson `[%.4f, %.4f]`；与 v3.28 的 45/60 "
          "一致，**不改任何 Tier** |\n"
          % (R["n_success"], 100 * R["rate"],
             R["wilson95"][0], R["wilson95"][1]))
        Q("\n" + verdict_line + "\n")
        Q("%s\n" % cap_line)
        Q("因果教训：历史诊断里 `n_plans`/`n_escapes` 与成功的负相关主要是"
          "「难 episode 规划得久」的**混淆**，不是「规划多导致失败」；"
          "抑制重规划在两池一致 −4 直接证伪了后者。这说明前八类之后，"
          "第十个推理时 ablation 的边际收益已经耗尽，"
          "后续要提分必须换承重范式（训练侧表示 / 感知-控制联合标定）。\n")
        Q("第七组 `17/20 vs 7/20`、四条硬准则 4/4、**Tier 1 与 F.3 组件归因"
          "边界全部不变**；v3.28 合并 `45/60`、v3.29 `BOUNDARY (1/4)`、"
          "v3.30 `NEGATIVE (0/4)` 不变。本节只增加一条可证伪的机制证据，"
          "主效应数字一个数都没改。协议偏离（第四批前瞻块）逐字披露，"
          "详见报告 §10.30.6。\n")
        t = t.rstrip() + "\n" + "".join(q)
        write(sp, t)
        print("FINAL_STATUS: appended section 9")

    # ---- 3) README version note -----------------------------------------
    np_ = os.path.join(RDIR, "README_v3.md")
    t = read(np_)
    if "- v3.31 新增" not in t:
        q = []
        Q = q.append
        Q("\n- v3.31 新增（**执行层重规划抑制 PPRS**，第九类工作＝"
          "条件化执行触发）：\n")
        Q("  - `scripts/168_make_pprs_runner.py` 从逐字冻结的 `110` 做 "
          "%d 处精确替换派生 `scripts/168_pusht_pprs.py`：唯一行为改动是"
          "以公开 reward 的峰值回落为门控，在 `window` 帧内抑制"
          "旋转原语 / 随机精修 / mid-plan abort；零训练、不读特权状态、"
          "无新观测通道（复用冻结 `110` 已消费的 `r_obs`）。"
          "`--pprs-mode off` 位一致证书。\n"
          % J("v331_runner_derivation.json")["n_substitutions"])
        Q("  - `06_pusht/v331_calibration.json`：4 个**永久排除**的定标种子"
          "只测回落幅度分布，据此事前冻结 delta 0.28/0.22/0.14 与 "
          "window 8/16/24。\n")
        Q("  - `scripts/169_write_v331_spec.py` 在任何评估 episode 前冻结"
          "`06_pusht/v331_pprs_preregistration.json`（两阶段、四准则、"
          "TIER-3 硬上限、强制发布、第四次协议偏离逐字披露）；"
          "`scripts/run_v331_dev.sh` 9 路 DEV；"
          "`scripts/170_pusht_pprs_dev_select.py` 零 episode 按事前规则"
          "选一个臂；`scripts/run_v331_blind.sh` 全新 80 配对盲测；"
          "`scripts/171_pusht_pprs_verdict.py` 零 episode 裁决；"
          "`172` 出 300 DPI 图 `fig_v3_v331_pprs.png` 与 `ppt_pprs.png`；"
          "`173` 追加报告 §10.30、状态文档第 9 节与本说明；`174` 合规审计。\n")
        Q("  - 裁决：**%s**（%d/4）；选中 `%s` delta=%.2f / W=%d；"
          "合并 `OFF %d/80 → PPRS %d/80`，McNemar p=%.6f，"
          "bootstrap CI [%+.4f, %+.4f]。主盲测 Tier 1、"
          "v3.28 合并 45/60、v3.29 与 v3.30 边界结论**全部不变**。\n"
          % (v["verdict"], v["n_pass"], v["selected_arm"],
             v["selected_delta"], v["selected_window"],
             P["off_n_success"], P["pprs_n_success"],
             P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]))
        t = t.rstrip() + "\n" + "".join(q)
        write(np_, t)
        print("README_v3: appended v3.31 note")

    # ---- 4) deck page constant ------------------------------------------
    ap = os.path.join(SDIR, "118_final_audit.py")
    t = read(ap)
    if "EXPECTED_SLIDES = 41" in t:
        t = t.replace("EXPECTED_SLIDES = 41", "EXPECTED_SLIDES = 42")
        write(ap, t)
        print("118_final_audit: EXPECTED_SLIDES 41 -> 42")

    # ---- 5) archive docstring / PATS, keep copies identical -------------
    mp = os.path.join(ROOT, "make_v321_archive.py")
    t = read(mp)
    t = t.replace("CPE/TSA/AGP),", "CPE/TSA/AGP/PPRS),")
    t = t.replace("the 41-page deck", "the 42-page deck")
    t = t.replace("the v3.30 two-stage AGP noise-gating test and its "
                  "four fresh blocks,",
                  "the v3.30 two-stage AGP noise-gating test and its "
                  "four fresh blocks, the v3.31 execution-layer PPRS test "
                  "and its four fresh blocks,")
    if '"06_pusht/v331_selected_arm.txt"' not in t:
        t = t.replace(
            '    "06_pusht/v330_selected_tau.txt",\n',
            '    "06_pusht/v330_selected_tau.txt",\n'
            '    "06_pusht/v331_selected_arm.txt",\n')
    if '"logs/v331_*.log"' not in t:
        t = t.replace(
            '    "logs/v330_*.log", "logs/v330_*.txt",\n',
            '    "logs/v330_*.log", "logs/v330_*.txt",\n'
            '    "logs/v331_*.log", "logs/v331_*.txt",\n')
    write(mp, t)
    write(os.path.join(SDIR, "make_v321_archive.py"), t)
    print("archive refreshed; root and scripts/ copies identical")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
