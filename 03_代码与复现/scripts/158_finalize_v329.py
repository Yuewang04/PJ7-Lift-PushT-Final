#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""158 - finalize v3.29 TSA documentation.  ZERO episodes.

Idempotent post-processor; every number is read from the frozen verdict JSON.
  1) insert section 10.28 before appendix G of PJ7_FINAL_REPORT_v321.md
  2) refresh the section-range note in the one-figure overview
  3) append section 7 to FINAL_STATUS_v321.md
  4) append a v3.29 version note to README_v3.md
"""
import datetime
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, t):
    open(p, "w", encoding="utf-8").write(t)


def main():
    v = J("v329_tsa_verdict.json")
    spec = J("v329_tsa_preregistration.json")
    h = J("v321_holdout7_formal.json")
    B, P, M, D = (v["blocks"], v["confirmatory_pooled"],
                  v["mechanism_evidence"], v["dose_response"])
    boot = P["stratified_paired_bootstrap"]
    drift = v["implementation_drift_certificate"]
    cl = v["criteria"]
    now = datetime.datetime.now().isoformat()

    sup = "TIER-1 SUPPORT" if v["n_pass"] == 4 else (
        "PARTIAL" if v["n_pass"] == 3 else "TIER-3 BOUNDARY")
    scope_line = (
        "本节的 `TIER-1 SUPPORT` 升级的是**机制证据**，不是那个效果数字。"
        if v["n_pass"] == 4 else
        "本节的 `%s` 补充的是**机制边界证据**（感知层时序稳定化在两个"
        "独立块上不能稳定迁移），不是那个效果数字，也不构成效果提升。"
        % sup)
    verdict_line = (
        f"事前裁决：**{v['verdict']}**（{v['n_pass']}/4 条通过）。"
        + ("四条准则全部通过，感知层被确认为一个**可干预的承重自由度**；"
           "但按 10.28.1 的口径约束，这升级的是**机制证据**，"
           "不是主盲测的效果数字。"
           if v["n_pass"] == 4 else
           "按预注册的措辞分级如实报告，**不改名、不重跑、不追加种子、"
           "不拿剂量-响应曲线回捞裁决**；主盲测 Tier 1 与 v3.28 合并估计"
           "都是独立事前注册的结果，本节不是对它们的重新裁决。"))

    sec = []
    A = sec.append
    A("## 10.28 v3.29 TSA：第一次把「视觉位姿估计」当作可干预变量\n")
    A("### 10.28.1 为什么换承重链路，而不是再做第八个规划器 ablation\n")
    A("v3.22–v3.27 六轮 DEV 探索，加上 v3.28 的证据精度扩展，已经把规划器"
      "一侧的边界收敛完：加机制退化、删机制无无损解、换规划深度是唯一承重项、"
      "改预算调度与改第二层覆盖度均被证伪。**继续在下游调参只会得到第七个"
      "负面结果**，而且任何拿确认集调参的行为都会直接毁掉 Tier 1 证据。\n")
    A("v3.28 给出了换链路的依据：特权教师上界在主块和独立扩展块上**都是 90%**"
      "（18/20 与 36/40），可部署策略却从 85% 掉到 70%。教师用 `obs_type=state`"
      "的真值，可部署策略只有 96×96 RGB + `agent_pos`。"
      "因此落差不在任务难度，而在**无特权状态 → 视觉位姿估计**这一段；"
      "而此前七轮没有任何一轮把估计器本身当作可干预变量。\n")
    A("具体到代码：`scripts/75_pusht_visual_se2_cal.py` 的 `visual_pose()` 每帧"
      "从颜色掩膜的连通域图像矩独立算 T 的主轴角 "
      "`phi = 0.5·atan2(2μ11, μ20−μ02)`，**完全单帧、无时序一致性**；"
      "`97_pusht_ace.py` 的 `estimate()` 又独立重算一次，结果 `st[4]` 直接进规划器。"
      "遮挡或接近对称时 `μ20−μ02→0`，这个角会剧烈抖动。"
      "主块 3 个失败 seed 全部 `max_hold=0`（**整局从未进过 0.90 带**）且教师"
      "全部成功——这是「进带前」而非「进带后」的问题，与估计器噪声假设一致。\n")

    A("### 10.28.2 干预：TSA（零训练、推理时、π 周期圆周中值）\n")
    A("`phi_t ← wrap_π(phi_t + median_j wrap_π(phi_j − phi_t))`，"
      "对最近 K 帧的视觉角度做**π 周期**圆周中值（π 周期是因为主轴角本身有"
      "π 歧义，由 `single_frame_flip` 消歧；用 2π 周期会在 flip 切换时出错）。"
      "**零训练、零参数拟合、不读任何特权状态、纯推理时**；"
      "规划器权重、专家组合、原语、分支预算 `B`/`n2`、前瞻深度、horizon、"
      "终止悬崖与成功判据**逐字不变**。\n")
    A("实现以可审计的方式派生：`scripts/154_make_tsa_runner.py` 读逐字冻结的 "
      "`scripts/110_pusht_lbx.py`，做 **9 处精确字符串替换**（每处断言只命中一次），"
      "生成 `scripts/154_pusht_tsa.py` 与 "
      "`06_pusht/v329_runner_derivation.json`（含两个 runner 的 sha256）。"
      "其中同帧缓存保证每帧只向中值缓冲写**一个**样本，"
      "且 flip 消歧与状态估计读到的是**同一个**稳定化角。"
      "`K=1` 是严格 no-op。\n")
    A(f"**实现漂移证书（事前写死，不是事后检查）**：BLOCK-A 上 "
      f"`154 --tsa-k 1` 与 `110` 的逐 seed 成败位 "
      f"`mismatch = {drift['success_bit_mismatch']}`，"
      f"`max_coverage` 最大绝对差 `{drift['max_coverage_max_abs_diff']}`，"
      f"{drift['n_pairs']} 对全部一致 → "
      f"`{'证书有效' if drift['valid'] else '证书失败，本轮比较作废'}`。"
      "因此 `K=5` 上的任何差异都只能归因于感知干预本身。\n")

    A("### 10.28.3 三块前瞻设计与事前注册\n")
    A(f"`06_pusht/v329_tsa_preregistration.json` 在 "
      f"`{spec['frozen_at']}`、**任何 v3.29 episode 之前**冻结，"
      f"`prior_v329_results = {spec['prior_v329_results']}`，"
      f"三个种子块 `{', '.join(spec['seed_novelty_evidence']['declared_blocks'])}` "
      "在全部既有结果 JSON 中零命中。K=5、C1–C4、统计量与"
      "「无论结果如何必须发布」全部写死：\n")
    A("| 块 | seed | 角色 | 臂 |")
    A("| --- | --- | --- | --- |")
    A("| A | 24000..24039 | 确认层 1 | `OFF` / `TSA_K1`（漂移证书）/ `TSA_K5` |")
    A("| B | 25000..25039 | 确认层 2（独立复核） | `OFF` / `TSA_K5` |")
    A("| C | 26000..26039 | **事前声明的探索性剂量-响应** | `OFF` / `K=3` / `K=9` |")
    A("")
    A("C 块只作描述，**不参与 C1–C4、不用于挑 K、不用于回捞裁决**。"
      "成功判据仍是 `reward>=0.90` 连续 5 步 / 300 步 / band `[0.90,1.0)`，"
      "与 `scripts/common.py` 完全一致。\n")

    A("### 10.28.4 实测结果（全部数字取自冻结 JSON）\n")
    A("配图：`05_report/fig_v3_v329_tsa.png`（300 DPI 四面板：确认性主比较、"
      "进带机制、探索性剂量-响应、四条准则）与 `05_report/ppt_tsa.png`。\n")
    A("| 块 | OFF | TSA K=5 | 差 |")
    A("| --- | --- | --- | --- |")
    for tag, ok, tk in (("A", "A_OFF", "A_TSA_K5"),
                        ("B", "B_OFF", "B_TSA_K5")):
        a, b = B[tag][ok]["n_success"], B[tag][tk]["n_success"]
        A(f"| {tag} | {a}/40 | {b}/40 | {b - a:+d} |")
    A(f"| **合并 A+B** | **{P['off_n_success']}/80** | "
      f"**{P['tsa_n_success']}/80** | "
      f"**{P['tsa_n_success'] - P['off_n_success']:+d}** |")
    A("")
    A(f"合并成功率 `{P['off_rate']:.1%} → {P['tsa_rate']:.1%}`"
      f"（`Δ = {P['delta']:+.4f}`）；OFF Wilson 95% CI "
      f"`[{P['off_wilson95'][0]:.4f}, {P['off_wilson95'][1]:.4f}]`，"
      f"TSA `[{P['tsa_wilson95'][0]:.4f}, {P['tsa_wilson95'][1]:.4f}]`。"
      f"逐 seed `gained = {P['n_gained']}`、`lost = {P['n_lost']}`、"
      f"`net = {P['net']:+d}`；McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`；"
      f"分层配对 bootstrap（B=10000, seed=20261107, 块内重采样）"
      f"`Δ = {boot['pooled_delta']:+.4f}`、95% CI "
      f"`[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`。\n")
    A("| 准则 | 事前规则 | 实测 | 结果 |")
    A("| --- | --- | --- | --- |")

    def fmtval(x):
        if isinstance(x, dict):
            return "net=%+d, p=%.6f" % (x["net"], x["mcnemar_p"])
        if isinstance(x, (list, tuple)):
            return ", ".join("%g" % z for z in x)
        return str(x)

    for k in ("C1", "C2", "C3", "C4"):
        c = cl[k]
        A(f"| `{k}` | {c['rule']} | `{fmtval(c['value'])}` | "
          f"{'**PASS**' if c['pass'] else 'FAIL'} |")
    A("")
    A(verdict_line + "\n")

    A("### 10.28.5 机制证据与探索性剂量-响应\n")
    A("假设针对的是**能否进带**，不是进带后能否保持。"
      "`reached_090`（整局是否曾达到 0.90）是直接读出量，"
      "以下只作描述、不进入 C1–C4：\n")
    A("| 块 | OFF 进带 | TSA 进带 | 差 | OFF 从未进带 | TSA 从未进带 |")
    A("| --- | --- | --- | --- | --- | --- |")
    for tag in ("A", "B"):
        m = M[tag]
        A(f"| {tag} | {m['off_reached_090']}/40 | {m['tsa_reached_090']}/40 | "
          f"{m['delta_reached_090']:+d} | {m['off_never_entered']} | "
          f"{m['tsa_never_entered']} |")
    A("")
    A("BLOCK-C 剂量-响应（**探索性**）："
      + "、".join("%s `%d/40`" % (k, n) for k, n in D["arms"])
      + f"；单调不减 = `{D['monotone_non_decreasing']}`。"
      "该曲线**不用于**选择 K、不加权确认性比较、不改变裁决。\n")

    A("### 10.28.6 边界、协议偏离与不变项\n")
    A("- **协议偏离逐字披露**：v3.21 曾声明不再新建确认块；v3.28 已披露一次"
      "（23000..23039）。v3.29 的三块是**完全前瞻、独立注册**的感知层机制检验，"
      "**不重开、不重算、不替换、不重新加权**第七组预注册确认集。")
    A("- 任何**选做效果**的头条数字仍只来自 "
      f"`19000..19019`（`LBX_FROZEN "
      f"{h['conditions']['LBX_FROZEN']['n_success']}/20` vs "
      f"`OCVC_10_DRBH {h['conditions']['OCVC_10_DRBH']['n_success']}/20`，"
      "4/4 → Tier 1）与 v3.28 的合并 45/60 估计。" + scope_line)
    A("- 教师仍不可部署、仍排除于所有可部署比较；"
      "本节没有用任何确认集 seed 调参，没有 outcome peeking，"
      "没有放宽阈值或改指标。")
    A("- **无论裁决正负都发布**（预注册的强制发布条款）；"
      "若为 BOUNDARY，则与前六类并列为**第七类边界：感知层时序稳定化**。\n")

    # ---- 1) insert before appendix G -------------------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = read(rp)
    anchor = "## 附录 G "
    idx = t.find(anchor)
    assert idx > 0, "appendix G anchor not found"
    start = t.find("## 10.28 v3.29 TSA")
    if 0 <= start < idx:
        t = t[:start] + "\n".join(sec) + "\n" + t[idx:]
        print("report: rewrote 10.28 (idempotent refresh)")
    else:
        t = t[:idx] + "\n".join(sec) + "\n" + t[idx:]
        print("report: inserted 10.28")
    write(rp, t)
    t = read(rp)
    if "§10.18–§10.27" in t and "§10.18–§10.28" not in t:
        t = t.replace("§10.18–§10.27", "§10.18–§10.28")
        write(rp, t)
        print("report: refreshed section range")
    # ---- 2) FINAL_STATUS -------------------------------------------------
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    t = read(sp)
    if "## 7. v3.29 TSA" not in t:
        B2 = []
        q = B2.append
        q("\n## 7. v3.29 TSA：感知层第一次被当作可干预变量\n")
        q(f"- 事前注册 `{spec['frozen_at']}`，`prior_v329_results = 0`；"
          "三个全新种子块零命中；K=5 与 C1–C4 写死，无论正负都发布。")
        q("- 干预：`phi` 的 π 周期圆周中值（最近 K 帧），零训练、推理时、"
          "不读特权状态；派生 runner 由冻结 `110` 经 9 处精确替换生成，"
          f"K=1 位一致证书 `mismatch = {drift['success_bit_mismatch']}`"
          f"（{drift['n_pairs']} 对，valid={drift['valid']}）。")
        q(f"- 合并 A+B：`OFF {P['off_n_success']}/80 → "
          f"TSA {P['tsa_n_success']}/80`（{P['delta']:+.4f}），"
          f"McNemar `p={P['mcnemar_exact_p']:.6f}`，"
          f"bootstrap CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`。")
        q(f"- 裁决：**{v['verdict']}**（{v['n_pass']}/4）。"
          "剂量-响应为探索性，不参与裁决。")
        q("- 第七组 17/20 vs 7/20、4/4、Tier 1、F.3 机制归因边界、"
          "v3.28 合并 45/60 与 PARTIAL 3/4 **全部不变**；"
          "本协议偏离（新建前瞻块）已逐字披露，见报告 §10.28.6。\n")
        t = t.rstrip() + "\n" + "\n".join(B2)
        write(sp, t)
        print("FINAL_STATUS: appended section 7")
    else:
        print("FINAL_STATUS: section 7 already present, skipped")

    # ---- 3) README -------------------------------------------------------
    mp = os.path.join(RDIR, "README_v3.md")
    t = read(mp)
    if "v3.29 新增" not in t:
        N = []
        n = N.append
        n("\n- v3.29 新增（**感知层**前瞻检验，不是第八个规划器 ablation）：")
        n("  - `scripts/154_make_tsa_runner.py` 从逐字冻结的 "
          "`scripts/110_pusht_lbx.py` 精确替换生成 `scripts/154_pusht_tsa.py`，"
          "唯一行为改动是视觉角度的 π 周期圆周中值；"
          "`06_pusht/v329_runner_derivation.json` 记录两个 sha256 与 9 处替换。")
        n("  - `scripts/155_write_v329_spec.py` 在任何 episode 前冻结 "
          "`06_pusht/v329_tsa_preregistration.json`；"
          "`scripts/run_v329_blocks.sh` 跑 A/B/C 三块 8 臂；"
          "`scripts/156_pusht_tsa_verdict.py` 零 episode 裁决；"
          "`157` 出 300 DPI 图 `fig_v3_v329_tsa.png` 与 PPT 资产 `ppt_tsa.png`；"
          "`158` 追加报告 §10.28、状态文档第 7 节与本说明。")
        n(f"  - 裁决：**{v['verdict']}**（{v['n_pass']}/4）；"
          f"合并 A+B `OFF {P['off_n_success']}/80 → TSA {P['tsa_n_success']}/80`；"
          "K=1 位一致证书与协议偏离已如实披露。"
          "主盲测 Tier 1 与 v3.28 合并估计**不变**。")
        t = t.rstrip() + "\n" + "\n".join(N) + "\n"
        write(mp, t)
        print("README_v3: appended v3.29 note")
    else:
        print("README_v3: v3.29 note already present, skipped")

    print("DONE", now)


if __name__ == "__main__":
    main()
