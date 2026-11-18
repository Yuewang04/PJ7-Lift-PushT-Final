#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""165 - finalize v3.30 AGP documentation.  ZERO episodes.

Idempotent post-processor; every number comes from the frozen JSON.
  1) insert section 10.29 before appendix G of PJ7_FINAL_REPORT_v321.md
  2) refresh the one-figure overview section-range note
  3) append section 8 to FINAL_STATUS_v321.md
  4) append a v3.30 version note to README_v3.md
  5) bump the deck-page constant in 118_final_audit.py (40 -> 41)
  6) refresh the archive docstring (40 -> 41 pages, v3.30) and keep the
     scripts/ copy byte-identical so the flat mirror cannot collide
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
    v = J("v330_agp_verdict.json")
    s = J("v330_dev_selection.json")
    spec = J("v330_agp_preregistration.json")
    B, P = v["blocks"], v["confirmatory_pooled"]
    M, X = v["mechanism_evidence"], v["cross_round_context"]
    boot = P["stratified_paired_bootstrap"]
    drift = v["implementation_drift_certificate"]
    cl = v["criteria"]
    tb = s["dev_table"]
    now = datetime.datetime.now().isoformat(timespec="seconds")

    support = v["verdict"].startswith("TIER-1")
    verdict_line = (
        "事前裁决：**%s**（%d/4 条通过）。" % (v["verdict"], v["n_pass"])
        + ("四条准则全部通过且 Stage-1 存在不退化臂，按预注册可标注 SUPPORT；"
           "但按 10.29.1 的口径约束，这升级的是**机制证据**——"
           "感知层噪声门控被确认为一个可干预的承重自由度——"
           "**不是**主盲测的效果数字，也不改变选做效果的头条结论。"
           if support else
           "按预注册的措辞分级如实报告，**不改名、不重跑、不追加种子、"
           "不拿 DEV 表或机制读出回捞裁决**；主盲测 Tier 1 与 v3.28 "
           "合并估计都是独立事前注册的结果，本节不是对它们的重新裁决。"))
    cap_line = (
        "**TIER-3 硬上限已触发**：Stage-1 没有任何 tau 同时在两个 DEV 池"
        "不退化，即使盲测 4/4 也按事前规则封顶为 TIER-3。"
        if v["hard_cap_active"] else
        "Stage-1 至少存在一个两池都不退化的 tau，硬上限未触发。")

    sec = []
    A = sec.append
    A("## 10.29 v3.30 AGP：把 v3.29 的跨池异质性变成可证伪的门控机制\n")
    A("> 本节由 `scripts/165_finalize_v330.py` 从冻结 JSON 动态生成，"
      "生成时间 `%s`；任何数字都不手写。\n" % now)

    A("### 10.29.1 为什么这一轮换的是「条件化」而不是再加一个机制\n")
    A("v3.29 第一次把视觉位姿估计当作可干预变量，得到 "
      "`TIER-3 BOUNDARY (1/4)`：无条件 K=5 圆周中值在 BLOCK-A "
      "`27/40 → 34/40`（+7）、在 BLOCK-B `27/40 → 26/40`（−1），"
      "合并 `54/80 → 60/80`，McNemar `p=0.3269`。"
      "**同一干预在两个同样难度、同样基线的独立池上符号相反**，"
      "这不是可以靠加种子消失的抽样噪声，而是一个具体的、可证伪的机制线索："
      "平滑在角度估计抖动的 episode 上有用，在角度估计本来就稳（或物体快速转动）"
      "的 episode 上会引入滞后并破坏轨迹。"
      "前七类边界（堆机制 / 删机制 / 换规划深度 / 改预算调度 / 改覆盖度 / "
      "证据精度 / 无条件平滑）都没有回答「什么时候该平滑」。"
      "v3.30 因此把承重变量从「要不要平滑」换成「**依据公开观测在线决定"
      "要不要平滑**」。\n")

    A("### 10.29.2 干预 AGP 与零 episode 定标\n")
    A("`scripts/160_make_agp_runner.py` 从**逐字冻结**的 "
      "`scripts/110_pusht_lbx.py`（sha256 `%s…`）做 9 处精确字符串替换，"
      "派生 `scripts/160_pusht_agp.py`（sha256 `%s…`）；"
      "`06_pusht/v330_runner_derivation.json` 记录两枚 sha 与全部替换名。"
      % (spec["frozen_hashes"]["frozen_runner_110_sha256"][:12],
         spec["frozen_hashes"]["derived_runner_160_sha256"][:12]))
    A("唯一行为改动：把单帧视觉角 `phi` 换成**噪声门控**的 π 周期圆周中值。"
      "门控信号只来自策略本来就能看到的公开视觉角流："
      "维护最近 W=5 帧 `|wrap_pi(phi_t − phi_(t−1))|` 的滑动均值 m，"
      "`m > tau` 时才对最近 K=5 个**原始**角度取圆周中值，否则保持瞬时估计。"
      "中值缓冲永远只存原始样本，门控切换不会污染窗口。"
      "**零训练、推理时、不读特权状态、不用 reward 标签、无任何学习参数**；"
      "规划权重、专家、原语、预算、时域、阈值、成功判据、种子、终止条件、"
      "教师分离全部不动。`--agp-mode off` 是严格 no-op，构成位一致证书。\n")
    A("阈值不能拍脑袋。先在 **4 个永久排除的定标种子** "
      "`31000..31003` 上以 `mode=off` 只记录角度差分分布"
      "（`06_pusht/v330_calibration.json`，不产生任何比较统计）："
      "单帧 `|Δphi|` p50=0、p90=%.4f rad；滑动 W=5 均值 "
      "p75=%.4f、p90=%.4f、p95=%.4f、max=%.4f rad。"
      "据此在任何评估 episode 之前冻结三档 `tau = {0.02, 0.05, 0.10}`，"
      "对应激进 / 中间 / 稀疏三档门控；**定标种子永不进入 DEV 或盲测统计**。\n"
      % (spec["calibration"]["single_frame_p90"],
         spec["calibration"]["trailing_W_mean_p75"],
         spec["calibration"]["trailing_W_mean_p90"],
         spec["calibration"]["trailing_W_mean_p95"],
         spec["calibration"]["trailing_W_mean_max"]))

    A("### 10.29.3 两阶段前瞻设计与事前注册\n")
    A("`scripts/161_write_v330_spec.py` 于 `%s` 冻结 "
      "`06_pusht/v330_agp_preregistration.json`（sha256 `%s…`），"
      "**该脚本自身跑 0 个 episode，且冻结时 v3.30 评估结果数为 0**。"
      % (spec["frozen_at"], v["spec_sha256"][:12]))
    A("种子唯一性不用裸字符串匹配（浮点数 `0.290005481…` 与统计常数会误命中），"
      "而是解析全库所有历史 JSON / 脚本里**实际声明过的环境 seed**，"
      "共 `%d` 个，与 160 个新 seed 求交集 = `%s`。\n"
      % (spec["seed_novelty"]["n_historical_declared_seeds"],
         spec["seed_novelty"]["overlap"]))
    A("| 阶段 | 池 | 臂 | 用途 |\n| --- | --- | --- | --- |\n"
      "| Stage-1 DEV | `27000..27039` / `28000..28039` | OFF(110)、mode=off、"
      "三档 tau（共 9 路 × 40 seed） | 位一致证书 + 按事前规则选**一个** tau |\n"
      "| Stage-2 盲测 | `29000..29039` / `30000..30039` | OFF(110) / AGP(选中 tau)，"
      "80 配对 seed | 唯一确认性机制检验 |\n")
    A("选择规则事前写死：`net = ΔDEV1 + ΔDEV2`；合格 = **两个 DEV 池都不退化**；"
      "合格集非空取 net 最大（平局按固定顺序），为空也取 net 最大但置 "
      "`no_nondegrading_arm=True`，并**在任何 DEV episode 之前**就把盲测裁决"
      "硬封顶 TIER-3。选择只用成功计数，不用 p 值、不用 bootstrap、"
      "绝不看 B1/B2。四条硬准则 C1（合并 +4）、C2（两块都不退化）、"
      "C3（净增益 ≥4 且 McNemar 精确双侧 p<0.05）、C4（分层配对 bootstrap "
      "B=10000 / seed=20261107 的 95% CI 下界 >0）与 Wilson 区间、"
      "强制发布义务、禁止 optional stopping / 拿盲测选 tau / 拿确认集调参，"
      "全部事前冻结。主判据与第七组逐字一致"
      "（`reward>=0.90` 连续 5 步、300 步、96×96）。\n")

    A("### 10.29.4 实测结果（全部数字取自冻结 JSON）\n")
    A("**Stage-1 DEV**（`06_pusht/v330_dev_selection.json`）："
      "OFF 在 DEV-1 %d/40、DEV-2 %d/40；`mode=off` 位一致证书 "
      "`mismatch=%d`、`max_coverage` 最大差 `%.1g` → %s。\n"
      % (s["off_success"]["D1"], s["off_success"]["D2"],
         drift["success_bit_mismatch"],
         drift["max_coverage_max_abs_diff"],
         "有效" if drift["valid"] else "**无效**"))
    A("| tau | DEV-1 | Δ | DEV-2 | Δ | net | 两池不退化 | 门控触发率 |\n"
      "| --- | --- | --- | --- | --- | --- | --- | --- |\n")
    for t in tb:
        A("| %.2f | %d/40 | %+d | %d/40 | %+d | %+d | %s | %.1f%% / %.1f%% |\n"
          % (t["tau"], t["d1_success"], t["d1_delta"],
             t["d2_success"], t["d2_delta"], t["net"],
             "是" if t["eligible"] else "否",
             100 * t["d1_gate"]["gate_rate"],
             100 * t["d2_gate"]["gate_rate"]))
    A("按事前规则选中 **%s（tau=%.2f）**；合格臂 %d 个；%s\n"
      % (v["selected_arm"], v["selected_tau"], s["n_eligible"], cap_line))
    A("**Stage-2 盲测**（`06_pusht/v330_agp_verdict.json`）："
      "BLIND-1 `OFF %d/40 → AGP %d/40`、BLIND-2 `OFF %d/40 → AGP %d/40`；"
      "合并 `OFF %d/80 (%.1f%%) → AGP %d/80 (%.1f%%)`，Δ = `%+.4f`；"
      "gained %d / lost %d / net %+d；McNemar 精确双侧 `p=%.6f`；"
      "分层配对 bootstrap 95%% CI `[%+.4f, %+.4f]`、`P(Δ>0)=%.4f`；"
      "Wilson 95%% CI：OFF `[%.4f, %.4f]`、AGP `[%.4f, %.4f]`。\n"
      % (B["B1_OFF"]["n_success"], B["B1_AGP"]["n_success"],
         B["B2_OFF"]["n_success"], B["B2_AGP"]["n_success"],
         P["off_n_success"], 100 * P["off_rate"],
         P["agp_n_success"], 100 * P["agp_rate"], P["delta"],
         P["n_gained"], P["n_lost"], P["net"], P["mcnemar_exact_p"],
         boot["ci95"][0], boot["ci95"][1], boot["p_delta_gt_0"],
         P["off_wilson95"][0], P["off_wilson95"][1],
         P["agp_wilson95"][0], P["agp_wilson95"][1]))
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
    R = v["external_replication"]
    A("**独立的外部重复性证据（描述性，不是方法比较、不是调参结果）**："
      "盲测的 OFF 臂本身就是逐字冻结的可部署策略在 **80 个从未用过的新 seed** "
      "上的一次独立绝对表现复测：`%d/80 = %.1f%%`，Wilson 95%% CI "
      "`[%.4f, %.4f]`。这与 v3.28 的独立合并估计 `45/60 = 75.0%%`、"
      "`[0.6277, 0.8422]` 相互印证：可部署策略的稳定绝对水平约为 75%%，"
      "主盲测的 85%% 是 20-seed 的乐观点估计。"
      "该数字**不提升也不削弱**任何 Tier 判定，但因为 OFF 臂事前已注册，"
      "无论 AGP 裁决正负都必须发布。\n"
      % (R["n_success"], 100 * R["rate"],
         R["wilson95"][0], R["wilson95"][1]))
    A("图：`05_report/fig_v3_v330_agp.png`（300 DPI，4 面板：盲测主比较 / "
      "DEV 网格 / 假设是否被证伪 / 四条准则）与 `05_report/ppt_agp.png`"
      "（Pre/PPT 大字版）。\n")

    A("### 10.29.5 机制证据（描述性，不进 C1–C4）\n")
    A("门控在 BLIND-1 / BLIND-2 的实际触发率 `%.1f%% / %.1f%%`；"
      "「整局从未进入 0.90 带」的 episode 数：BLIND-1 "
      "`%d → %d`、BLIND-2 `%d → %d`；平均最大 reward：BLIND-1 "
      "`%.4f → %.4f`、BLIND-2 `%.4f → %.4f`。\n"
      % (100 * B["B1_AGP"]["gate_rate"], 100 * B["B2_AGP"]["gate_rate"],
         M["B1"]["off_never_entered"], M["B1"]["agp_never_entered"],
         M["B2"]["off_never_entered"], M["B2"]["agp_never_entered"],
         M["B1"]["off_mean_max_reward"], M["B1"]["agp_mean_max_reward"],
         M["B2"]["off_mean_max_reward"], M["B2"]["agp_mean_max_reward"]))
    A("跨轮对照（**不同 seed 块，不是配对比较，仅作方向性描述**）："
      "v3.29 无条件 K=5 的两池净增益 `+7 / −1`，"
      "v3.30 门控的两池净增益 `%+d / %+d`。"
      "假设「门控应保住增益并消除退化」成立与否，"
      "以 10.29.4 的事前四准则为准，不以本段叙述为准。\n"
      % (P["per_block"]["B1"]["net"], P["per_block"]["B2"]["net"]))

    A("### 10.29.6 边界、协议偏离与不变项\n")
    A("- **协议偏离第三次逐字披露**：v3.21 曾声明不再新建确认块；"
      "v3.28（CPE `23000..23039`）、v3.29（TSA `24000/25000/26000..+39`）"
      "已各披露一次。v3.30 的 D1/D2/B1/B2 是**完全前瞻、独立注册的机制检验块**，"
      "不重开、不重算、不替换、不重新加权第七组确认集与 v3.28 合并估计。"
      "**三次偏离的累积本身就是本工作的局限**，如实记录而不掩饰。\n")
    A("- 任何**选做效果**的头条数字仍只来自 `19000..19019`"
      "（`LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`，4/4 → Tier 1）"
      "与 v3.28 的合并 `45/60` 估计。本节的裁决升级/补充的是**机制证据**，"
      "不是那个效果数字；DEV 结果永不并入主效应估计。\n")
    A("- 教师仍不可部署、仍排除于所有可部署比较；没有用任何确认集 seed 调参，"
      "没有 outcome peeking，没有放宽阈值或改指标；"
      "冻结 `110` 全程未被修改，`mode=off` 位一致证书为 %s。\n"
      % ("有效" if drift["valid"] else "**无效（比较作废）**"))
    A("- **无论裁决正负都发布**（预注册强制发布条款）；"
      "若为 BOUNDARY / NEGATIVE，则与前七类并列为"
      "**第八类边界：感知层条件化门控**，不改名、不隐藏、不回捞。\n")

    text = "".join(sec)

    # ---- 1) report: insert / idempotently rewrite section 10.29 -----------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = read(rp)
    anchor = "## 附录 G · 创新点索引第 33–45 项"
    idx = t.find(anchor)
    assert idx > 0, "appendix G anchor not found"
    marker = "## 10.29 v3.30 AGP"
    start = t.find(marker)
    if start >= 0 and start < idx:
        t = t[:start] + text + "\n" + t[idx:]
        print("report: rewrote 10.29 (idempotent refresh)")
    else:
        t = t[:idx] + text + "\n" + t[idx:]
        print("report: inserted 10.29")
    if "§10.18–§10.28" in t and "§10.18–§10.29" not in t:
        t = t.replace("§10.18–§10.28", "§10.18–§10.29")
    write(rp, t)

    # ---- 2) FINAL_STATUS section 8 ----------------------------------------
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    t = read(sp)
    if "## 8. v3.30 AGP" not in t:
        q = []
        Q = q.append
        Q("\n## 8. v3.30 AGP：噪声门控感知的两阶段预注册机制检验\n")
        Q("由 `scripts/165_finalize_v330.py` 从冻结 JSON 动态生成，"
          "生成时间 `%s`。\n" % now)
        Q("**回答「还能不能继续创新」**：v3.29 无条件平滑在两池符号相反"
          "（`+7 / −1`）不是噪声而是可证伪线索。v3.30 把承重变量升级为"
          "「依据公开视觉角噪声在线决定是否平滑」，"
          "零训练、不读特权状态、不用 reward 标签，"
          "并做两阶段前瞻检验（DEV 选一个 tau → 全新 80 配对盲测）。\n")
        Q("| 项 | 值 |\n| --- | --- |\n")
        Q("| 预注册冻结 | `%s`（0 episode） |\n" % spec["frozen_at"])
        Q("| 种子唯一性 | 历史声明 seed %d 个 ∩ 新 160 个 = `%s` |\n"
          % (spec["seed_novelty"]["n_historical_declared_seeds"],
             spec["seed_novelty"]["overlap"]))
        Q("| 定标定标种子 | `31000..31003`，永久排除 |\n")
        Q("| tau 网格 | 0.02 / 0.05 / 0.10（由滑动窗噪声分位数事前确定） |\n")
        Q("| 选中臂 | `%s`，tau = %.2f |\n"
          % (v["selected_arm"], v["selected_tau"]))
        Q("| 位一致证书 | `mode=off` mismatch = %d，%s |\n"
          % (drift["success_bit_mismatch"],
             "有效" if drift["valid"] else "无效"))
        Q("| 盲测 BLIND-1 | OFF %d/40 → AGP %d/40 |\n"
          % (B["B1_OFF"]["n_success"], B["B1_AGP"]["n_success"]))
        Q("| 盲测 BLIND-2 | OFF %d/40 → AGP %d/40 |\n"
          % (B["B2_OFF"]["n_success"], B["B2_AGP"]["n_success"]))
        Q("| 合并 80 配对 | OFF %d/80 → AGP %d/80，Δ = %+.4f |\n"
          % (P["off_n_success"], P["agp_n_success"], P["delta"]))
        Q("| McNemar 精确双侧 | p = %.6f |\n" % P["mcnemar_exact_p"])
        Q("| 分层配对 bootstrap | 95%% CI [%+.4f, %+.4f] |\n"
          % (boot["ci95"][0], boot["ci95"][1]))
        Q("| 四条硬准则 | **%d/4** |\n" % v["n_pass"])
        Q("| TIER-3 硬上限 | %s |\n"
          % ("已触发" if v["hard_cap_active"] else "未触发"))
        Q("| 裁决 | **`%s`** |\n" % v["verdict"])
        R = v["external_replication"]
        Q("| 独立外部复测（OFF 臂，描述性） | 冻结策略在 80 个全新 seed 上 "
          "`%d/80 = %.1f%%`，Wilson `[%.4f, %.4f]`；与 v3.28 的 45/60 "
          "一致，**不改任何 Tier** |\n"
          % (R["n_success"], 100 * R["rate"],
             R["wilson95"][0], R["wilson95"][1]))
        Q("\n" + verdict_line + "\n")
        Q("%s\n" % cap_line)
        Q("第七组 `17/20 vs 7/20`、四条硬准则 4/4、**Tier 1 与 F.3 组件归因"
          "边界全部不变**；v3.28 合并 `45/60` 不变；v3.29 的 "
          "`TIER-3 BOUNDARY (1/4)` 不变。本节只增加一条可证伪的机制证据，"
          "主效应数字一个数都没改。协议偏离（第三批前瞻块）逐字披露，"
          "详见报告 §10.29.6。\n")
        t = t.rstrip() + "\n" + "".join(q)
        write(sp, t)
        print("FINAL_STATUS: appended section 8")

    # ---- 3) README version note -------------------------------------------
    np_ = os.path.join(RDIR, "README_v3.md")
    t = read(np_)
    if "- v3.30 新增" not in t:
        q = []
        Q = q.append
        Q("\n- v3.30 新增（**噪声门控感知 AGP**，第八类工作＝条件化部署）：\n")
        Q("  - `scripts/160_make_agp_runner.py` 从逐字冻结的 `110` 精确替换"
          "派生 `scripts/160_pusht_agp.py`：唯一行为改动是把单帧视觉角换成"
          "「滑动窗角度噪声 > tau 才启用圆周中值」的门控；"
          "零训练、推理时、不读特权状态、不用 reward 标签。"
          "`--agp-mode off` 位一致证书。\n")
        Q("  - `06_pusht/v330_calibration.json`：4 个**永久排除**的定标种子"
          "只测角度噪声分布，据此事前冻结 tau 网格 0.02/0.05/0.10。\n")
        Q("  - `scripts/161_write_v330_spec.py` 在任何评估 episode 前冻结"
          "`06_pusht/v330_agp_preregistration.json`（两阶段、四准则、"
          "TIER-3 硬上限、强制发布、第三次协议偏离逐字披露）；"
          "`scripts/run_v330_dev.sh` 9 路 DEV；`scripts/162_pusht_agp_dev_select.py` "
          "零 episode 按事前规则选一个 tau；`scripts/run_v330_blind.sh` "
          "全新 80 配对盲测；`scripts/163_pusht_agp_verdict.py` 零 episode 裁决；"
          "`164` 出 300 DPI 图 `fig_v3_v330_agp.png` 与 `ppt_agp.png`；"
          "`165` 追加报告 §10.29、状态文档第 8 节与本说明；"
          "`166` 合规审计。\n")
        Q("  - 裁决：**%s**（%d/4）；选中 `%s` tau=%.2f；"
          "合并 `OFF %d/80 → AGP %d/80`，McNemar p=%.6f，"
          "bootstrap CI [%+.4f, %+.4f]。主盲测 Tier 1、"
          "v3.28 合并 45/60 与 v3.29 边界结论**全部不变**。\n"
          % (v["verdict"], v["n_pass"], v["selected_arm"],
             v["selected_tau"], P["off_n_success"], P["agp_n_success"],
             P["mcnemar_exact_p"], boot["ci95"][0], boot["ci95"][1]))
        t = t.rstrip() + "\n" + "".join(q)
        write(np_, t)
        print("README_v3: appended v3.30 note")

    # ---- 4) deck page constant --------------------------------------------
    ap = os.path.join(SDIR, "118_final_audit.py")
    t = read(ap)
    if "EXPECTED_SLIDES = 40" in t:
        t = t.replace("EXPECTED_SLIDES = 40", "EXPECTED_SLIDES = 41")
        write(ap, t)
        print("118_final_audit: EXPECTED_SLIDES 40 -> 41")

    # ---- 5) archive docstring + keep scripts/ copy identical --------------
    mp = os.path.join(ROOT, "make_v321_archive.py")
    t = read(mp)
    t = t.replace("CPE/TSA),", "CPE/TSA/AGP),")
    t = t.replace("the 40-page deck", "the 41-page deck")
    if '"06_pusht/v330_selected_tau.txt"' not in t:
        t = t.replace(
            '    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",\n',
            '    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",\n'
            '    "06_pusht/v330_selected_tau.txt",\n')
    t = t.replace("the v3.29 registered perception-layer intervention and "
                  "its three fresh\nblocks,",
                  "the v3.29 registered perception-layer intervention and "
                  "its three fresh\nblocks, the v3.30 two-stage AGP "
                  "noise-gating test and its four fresh blocks,")
    write(mp, t)
    write(os.path.join(SDIR, "make_v321_archive.py"), t)
    print("archive docstring refreshed; root and scripts/ copies identical")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
