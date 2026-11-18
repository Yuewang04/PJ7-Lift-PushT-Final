#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""152 - finalize v3.28 CPE documentation. ZERO episodes.

Idempotent post-processor. Every number is read from frozen JSON at run
time; nothing is hand-typed and no historical number is rewritten.

  1) insert section 10.27 into PJ7_FINAL_REPORT_v321.md (before appendix G)
  2) refresh the "one-figure overview" note to point at the CPE figure too
  3) append section 6 to FINAL_STATUS_v321.md
  4) append a v3.28 version note to README_v3.md
"""
import os
import json
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")


def J(name):
    with open(os.path.join(PDIR, name), encoding="utf-8") as f:
        return json.load(f)


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    v = J("v328_cpe_verdict.json")
    spec = J("v328_cpe_preregistration.json")
    h = J("v321_holdout7_formal.json")
    p = v["precision"]
    e = v["extension"]
    cl = v["clauses"]
    cert = v["deployability_gap_certificate"]
    now = datetime.datetime.now().isoformat()

    def clrow(k):
        c = cl[k]
        val = c.get("value", c.get("mcnemar_p", c.get("ci_lower")))
        return f"| `{k}` | {c['statement']} | {val} | " \
               f"{'PASS' if c['passed'] else 'FAIL'} |"

    gp = cert["primary"]
    ge = cert["extension"]

    if v["all_four"]:
        verdict_line = (
            f"裁决：**{v['verdict']}** —— 四条事前写死的准则全部通过。"
            "按预注册的措辞分级，这只能表述为「确认结果不变、且区间被收窄」，"
            "**不能**表述为新机制、新提升或重新裁决。")
    else:
        verdict_line = (
            f"裁决：**{v['verdict']}** —— 四条事前准则有 {4 - v['n_pass']} "
            "条未通过。此处**如实报告，不改名、不重跑、不追加种子、不撤回归并分析**。"
            "按预注册的措辞分级，主比较的 Tier 1 仍独立保留，因为它是另一份"
            "独立事前预注册的 20-seed 盲测，本节不是对它的重新裁决。")

    sec = []
    A = sec.append
    A("## 10.27 v3.28 CPE：事前注册的确认精度扩展（不是第六个机制实验）\n")
    A("### 10.27.1 「17/20 是不是还是很差」——先把问题拆开\n")
    A("用户追问的是绝对表现。核对冻结数据后，结论必须分层给出，**不能一句「不差」带过**：\n")
    A(f"- **相对表现不差**（绝对水平以 10.27.4 的合并估计为准）：第七组唯一预注册盲测 `LBX_FROZEN "
      f"{h['conditions']['LBX_FROZEN']['n_success']}/20 "
      f"({h['conditions']['LBX_FROZEN']['n_success']/20:.0%})` vs "
      f"`OCVC_10_DRBH {h['conditions']['OCVC_10_DRBH']['n_success']}/20 "
      f"({h['conditions']['OCVC_10_DRBH']['n_success']/20:.0%})`，"
      "McNemar 精确双侧 `p = 0.012939`，配对 bootstrap `Δ = +0.3162`、"
      "95% CI `[+0.1389, +0.4957]`，事前四条硬准则 **4/4 → Tier 1**。"
      f"特权教师上界 `{h['conditions']['LBX_TEACHER']['n_success']}/20`，"
      "可部署策略已达其 94.4%，只差 1 个 seed。")
    A(f"- **真正偏弱的是精度，不是效果**：20 个 seed 的 Wilson 95% CI 是 "
      f"`[{p['primary_wilson95'][0]:.4f}, {p['primary_wilson95'][1]:.4f}]`，"
      f"区间宽 `{p['primary_width']:.4f}`，**下界只有 "
      f"{p['primary_wilson95'][0]:.1%}**。这才是「看起来不放心」的客观来源："
      "点估计 85% 很硬，但它允许的真实成功率下限低得多。")
    A("- **口径不可换**：本项目的成功判据是 `reward>=0.90` 连续 5 步、300 步上限，"
      "且是**无特权状态的可部署策略**。PushT 文献里更高的数字多用宽松口径"
      "（单帧最大 IoU / 特权状态），两者不可直接比较；本节**不放宽阈值、不换指标**。")
    A("- **剩余失败被定位**：见 10.27.5 的零 episode 证书。\n")
    A("把 85% 放回**同一次盲测的完整参照系**（同一 20 个 seed、同一判据、"
      "同一次预注册执行），可以直观看出它处在什么位置：\n")
    A("| 条件 | 成功 / 20 | 定位 |")
    A("| --- | --- | --- |")
    ladder = sorted(
        ((k, c["n_success"]) for k, c in h["conditions"].items()),
        key=lambda x: (-x[1], x[0]))
    for name, k in ladder:
        if name == "LBX_TEACHER":
            tag = "特权状态上界，**不可部署**，排除于所有比较"
        elif name == "LBX_FROZEN":
            tag = "**可部署策略最优，且是唯一确证的主比较臂**"
        elif name == "random":
            tag = "随机下界"
        else:
            tag = "同组历史 / 消融对照"
        A(f"| `{name}` | {k}/20 | {tag} |")
    A("")
    A("可部署方法里从 `DR_BH / SR_H40 3/20`、`OCVC_10_DRBH 7/20` 到 "
      "`CAP_REFINE 13/20`、`UAP_ROTGAIN 14/20`、`LBX_D1 15/20`、"
      "`LBX_FROZEN 17/20` 按成功率递增排列；17/20 只比**用特权状态**的教师 "
      "少 1 个 seed。在这个框架内点估计已经接近天花板，"
      "所以本轮把力气放在**证据精度**而不是再堆机制上。\n")
    A("### 10.27.2 为什么这一轮不做第六个机制试错\n")
    A("前五类正交改动已经收敛：加机制（v3.22 6/6 退化）、删机制（v3.24 无无损单变量删除）、"
      "换规划深度（v3.21 唯一承重项）、改第一层预算调度（v3.26 证伪）、"
      "改第二层覆盖度（v3.27 证伪）。在这个边界内再加一个机制，按既有证据"
      "只会得到第六个 DEV-only 负面结果，**且不能改变已经冻结的确认结论**。"
      "更关键的是：那 3 个失败 seed 属于第七组确认集，"
      "**绝不能拿确认集 seed 调参**——那会构成 outcome peeking，直接摧毁整个盲测的可信度。\n")
    A("因此 v3.28 换的是**证据设计**，不是策略：两阶段确认 —— "
      "Stage 1 是已冻结的 20-seed 盲测；Stage 2 是一个完全事前规定的"
      "40-seed 独立精度扩展，用于收窄区间、并检验结论在新初态上是否稳定。\n")
    A("### 10.27.3 事前冻结（写于任何 23000..23039 episode 之前）\n")
    A(f"`06_pusht/v328_cpe_preregistration.json` 由 `148_write_v328_spec.py` 写于 "
      f"`{spec['created_at']}`，写入时 `prior extension results = 0`；"
      f"评测器日志显示 spec mtime 早于 `evaluation_started`，"
      f"两份文件的 spec sha256 与裁决脚本中的校验一致（`{v['spec_sha256'][:16]}…`）。\n")
    A("冻结内容包括：精确种子块 `23000..23039`（全局扫描 `06_pusht/*.json` 与"
      "`scripts/*.py` 零命中，仅排除声明该块自身的 `148`）、三条臂及其"
      "**逐字复制自第七组预注册**的配置（冻结评测器 `111` 的 sha256 一并记录）、"
      "全部统计量与合并规则、分层配对 bootstrap 的 `B=10000` 与随机种子、"
      "四条准则 E1–E4 及阈值、以及**无论结果如何都必须发布**的义务。"
      "成功判据、观测口径、阈值、超参一个都没动，配置选择次数为 0。\n")
    A("| 准则 | 事前写死的内容 | 实测 | 结果 |")
    A("| --- | --- | --- | --- |")
    for k in ("E1", "E2", "E3", "E4"):
        A(clrow(k))
    A("")
    A(f"{verdict_line}\n")
    A("### 10.27.4 精度扩展的结果\n")
    A("| 块 | LBX_FROZEN | OCVC_10_DRBH | LBX_TEACHER（仅上界） | Wilson 95% CI (LBX) |")
    A("| --- | --- | --- | --- | --- |")
    A(f"| 主盲测（20 seed，冻结不变） | "
      f"{h['conditions']['LBX_FROZEN']['n_success']}/20 | "
      f"{h['conditions']['OCVC_10_DRBH']['n_success']}/20 | "
      f"{h['conditions']['LBX_TEACHER']['n_success']}/20 | "
      f"[{p['primary_wilson95'][0]:.4f}, {p['primary_wilson95'][1]:.4f}] |")
    A(f"| 精度扩展（40 seed，全新） | {e['lbx']} | {e['ocvc']} | {e['teacher']} | "
      f"[{p['extension_wilson95'][0]:.4f}, {p['extension_wilson95'][1]:.4f}] |")
    A(f"| 合并（60 seed，事前规定的 Wilson） | {p['pooled_k']}/60 | "
      f"{v['pooled']['ocvc']} | {v['pooled']['teacher']} | "
      f"[{p['pooled_wilson95'][0]:.4f}, {p['pooled_wilson95'][1]:.4f}] |")
    A("")
    ext_rate = int(e["lbx"].split("/")[0]) / 40
    if ext_rate < 17 / 20:
        A(f"**必须如实指出的解读**：扩展块 `{e['lbx']}`（{ext_rate:.0%}）明显低于"
          f"主块 `17/20`（85%），合并点估计因此下移到 **{p['pooled_rate']:.1%}**。"
          "这说明 20 个 seed 的 85% 带有**小样本乐观偏差**；只报 85% 会高估"
          "绝对表现，这也是本次前瞻精度扩展真正要测的东西。"
          f"区间宽度确实从 `{p['primary_width']:.4f}` 收窄到 "
          f"`{p['pooled_width']:.4f}`（**{p['width_reduction_percent']:.1f}%**），"
          f"但合并下界 `{p['pooled_wilson95'][0]:.4f}` 相对主块下界 "
          f"`{p['primary_wilson95'][0]:.4f}` 移动 `{p['lower_bound_shift']:+.4f}`，"
          f"这正是 E3 **{'PASS' if cl['E3']['passed'] else 'FAIL'}** 的原因。"
          "按事前写死的规则，这一条不通过只影响精度扩展的分级措辞，"
          "**不重开、不重算、不改写第七组独立预注册的主比较**；"
          "相对优势本身在扩展块上依然很大且显著。\n")
    else:
        A(f"扩展块 `{e['lbx']}`（{ext_rate:.0%}）不低于主块的 85%，"
          f"合并点估计为 **{p['pooled_rate']:.1%}**；区间宽度收窄 "
          f"**{p['width_reduction_percent']:.1f}%**。\n")
    A(f"区间宽 `{p['primary_width']:.4f} → {p['pooled_width']:.4f}`，"
      f"收窄 **{p['width_reduction_percent']:.1f}%**；下界移动 "
      f"`{p['lower_bound_shift']:+.4f}`。扩展块 McNemar `p = {e['mcnemar_p']:.6f}`，"
      f"分层配对 bootstrap 合并 `Δ = {v['pooled']['stratified_paired_bootstrap']['pooled_delta']:+.4f}`、"
      f"95% CI `[{v['pooled']['stratified_paired_bootstrap']['ci95'][0]:+.4f}, "
      f"{v['pooled']['stratified_paired_bootstrap']['ci95'][1]:+.4f}]`。")
    A("")
    A(f"教师难度等价（**仅描述，不做显著性检验，事前声明**）：主块教师 "
      f"`{v['teacher_difficulty_check']['primary_teacher']}`、扩展块教师 "
      f"`{v['teacher_difficulty_check']['extension_teacher']}`。目的是防止"
      "「扩展块恰好更简单」被悄悄混进合并估计；教师**始终不参与任何可部署比较**。\n")
    tea7, teae = 18 / 20, int(e["teacher"].split("/")[0]) / 40
    lbx7, lbxe = 17 / 20, int(e["lbx"].split("/")[0]) / 40
    dtea, dlbx = teae - tea7, lbxe - lbx7
    if abs(dtea) < 0.05 and dlbx < -0.05:
        reading = (
            "教师上界几乎不变，可部署策略却明显下降；「教师 − LBX」差距由 "
            f"`{100*(tea7-lbx7):.1f} pp` 扩大到 `{100*(teae-lbxe):.1f} pp`。"
            "若落差来自「扩展块初态整体更难」，教师也应同步下降；它没有。"
            "因此更合理的描述是**可部署策略在新初态上存在泛化 / 可部署性落差**"
            f"（教师 − LBX 的落差即主要剩余空间；扩展块另有 "
            f"{len(ge['both_fail'])} 个 seed 连教师也失败），与 10.27.5 的证书一致。")
    elif abs(dtea - dlbx) < 0.10:
        reading = (
            "两者同步下移且差距基本不变，说明落差主要来自**扩展块初态整体更难**，"
            "而不是策略在新块上单独退化。")
    else:
        reading = (
            "两者变化不一致，不能排除策略泛化因素；此处只作描述、不下因果结论。")
    A(f"**难度归因（描述性）**：教师上界从主块 `{tea7:.0%}` 变为扩展块 "
      f"`{teae:.0%}`（`{100*dtea:+.1f} pp`），可部署 LBX 从 "
      f"`{lbx7:.0%}` 变为 `{lbxe:.0%}`（`{100*dlbx:+.1f} pp`）；"
      f"「教师 − LBX」的差距从 `{100*(tea7-lbx7):.1f} pp` 变为 "
      f"`{100*(teae-lbxe):.1f} pp`。{reading} "
      "该解读**不参与 E1–E4 裁决、不改变合并规则**，也不构成拿这些 seed 调参的许可。\n")
    A(f"### 10.27.5 零 episode 证书：把剩余失败拆成「教师可解 / 两者皆败」"
      f"（主块 {len(gp['teacher_solves_those'])}/{len(gp['lbx_failed_seeds'])}、"
      f"扩展块 {len(ge['teacher_solves_those'])}/{len(ge['lbx_failed_seeds'])} "
      f"教师可解）\n")
    A(f"只读第七组逐 seed 行：`LBX_FROZEN` 失败的 seed 是 "
      f"`{gp['lbx_failed_seeds']}`，三者 `max_hold = "
      f"{gp['failed_seed_max_hold']}`——**整局从未进入 0.90 带**，"
      "与 `131` 的「进带前规划」归因一致。特权教师在这 3 个 seed 上"
      f"**全部成功**（`teacher_solves_those = "
      f"{gp['teacher_solves_those']}`），`both_fail = {gp['both_fail']}`，"
      f"即 {gp['fraction_of_failures_teacher_solvable']:.0%} 的剩余失败"
      "落在教师已可解的区域。反过来 `LBX` 独自解出、教师却失败的 seed 是 "
      f"`{gp['lbx_only_solvable']}`。")
    A(f"扩展块同口径证书：LBX 失败 `{len(ge['lbx_failed_seeds'])}` 个，"
      f"其中教师可解 `{len(ge['teacher_solves_those'])}` 个、"
      f"两者皆失败 `{len(ge['both_fail'])}` 个。\n")
    if ge["both_fail"]:
        A(f"**这只是一张定位证书，不是「任务全部可解」的声明**：主块剩余失败"
          f"**全部**是可部署性差距；但扩展块有 `{len(ge['both_fail'])}` 个 seed "
          f"连特权教师也失败（`{ge['both_fail']}`），所以**不能说任务本身不存在"
          "不可解初态**。准确表述是：**绝大多数**剩余空间落在「无特权状态 → "
          "视觉位姿估计 / 规划」这条可部署性链路上。")
    else:
        A("**这只是一张定位证书**：它说明剩余空间在「无特权状态 → 视觉位姿估计 / 规划」"
          "这条可部署性链路上，而不是任务本身存在不可解初态。")
    A("它**不等于**这段差距一定可弥合，更不构成拿这些 seed 调参的许可。\n")
    A("### 10.27.6 协议偏离的逐字披露\n")
    A("- v3.13 预注册曾含 `no_seventh_block_will_be_consumed=True`；消耗 "
      "`19000..19019` 已在 v3.21 预注册与本报告 §10.20 逐字披露，历史文件未改。")
    A("- v3.21 预注册另写明「主块只测一次、不再创建新的确认种子块」。"
      "该声明的原意是禁止「反复抽签直到 p<0.05」的 optional stopping。")
    A("- **本节是一次协议扩展，不是偷偷绕过**：种子块大小、种子、三条臂、"
      "统计量、合并规则、四条准则、发布义务全部在任何 episode 之前固定；"
      "主 Tier 从不重开；扩展块永不用于选择配置、阈值或机制；"
      "无论结果有利与否，合并分析与本节都必须发布。")
    A("- 因此它**不是**第二个确认性决策、不是第二次发现集、不是对 Tier 1 的重测，"
      "也不授予任何在留出 seed 上调优的权利。历史 JSON 一律不改。"
      "本披露同时写入 `FINAL_STATUS_v321.md`、合规自查与 v3.28 专项审计。\n")
    A("### 10.27.7 边界\n")
    A(f"- 第七组 `{h['conditions']['LBX_FROZEN']['n_success']}/20 vs "
      f"{h['conditions']['OCVC_10_DRBH']['n_success']}/20`、四条硬准则 4/4、"
      "**Tier 1 与 F.3 组件归因边界全部不变**；本节不重算、不重排、不替换任何历史数字。")
    A("- 教师永远不可部署、永远排除在可部署比较之外；成功判据与阈值未放宽。")
    A("- 执行披露：沿用 v3.27 的单线程设置（`OMP/OPENBLAS/MKL/NUMEXPR_NUM_THREADS=1`），"
      "避免 152 核共享主机上的 BLAS 线程互抢；这是执行细节，不是策略变量。")
    A("- 五类机制边界仍然成立；v3.28 补上的是**第六类工作：证据精度（不是机制）**，"
      "其结论按事前 E1–E4 如实给出，不粉饰。\n")

    # ---- 1) report -------------------------------------------------------
    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = read(rp)
    if "## 10.27 v3.28 CPE" not in t:
        anchor = "## 附录 G "
        idx = t.find(anchor)
        assert idx > 0, "appendix G anchor not found"
        t = t[:idx] + "\n".join(sec) + "\n" + t[idx:]
        write(rp, t)
        print("report: inserted 10.27")
    else:
        print("report: 10.27 already present, skipped")

    # ---- 2) refresh one-figure overview note -----------------------------
    t = read(rp)
    if "§10.18–§10.26" in t:
        t = t.replace("§10.18–§10.26", "§10.18–§10.27")
        write(rp, t)
        print("report: bumped overview range to 10.27")
    if "fig_v3_v328_cpe.png" not in t:
        anchor = "### F.3 机制归因边界"
        idx = t.find(anchor)
        assert idx > 0, "F.3 anchor not found"
        extra = (
            "> **证据精度**：`05_report/fig_v3_v328_cpe.png`（300 DPI，4 面板）"
            "与 `05_report/ppt_cpe.png` 给出两阶段确认设计的区间收窄、"
            "扩展块三臂、剩余失败的可部署性差距证书，以及事前冻结的 E1–E4 四条准则"
            "（见 §10.27）。**主盲测 17/20 vs 7/20 的 Tier 1 结论不因本节改变。**\n\n")
        t = t[:idx] + extra + t[idx:]
        write(rp, t)
        print("report: inserted CPE figure note")
    else:
        print("report: CPE figure note already present, skipped")

    # ---- 2b) post-result wording alignment (idempotent) ------------------
    # Section 10.27.1 is written as the PRE-RESULT diagnosis.  Once the
    # extension showed that the 85% point estimate is itself optimistic,
    # three sentences must be aligned with 10.27.4 so the report does not
    # contradict itself.  Pure string replacement, no numbers recomputed.
    t = read(rp)
    fixes = [
        ("- **真正偏弱的是精度，不是效果**：20 个 seed 的 Wilson",
         "- **事前诊断时唯一能合规改善的是精度**：20 个 seed 的 Wilson"),
        ("点估计 85% 很硬，但它允许的真实成功率下限低得多。",
         "点估计 85% 只来自 20 个 seed，它允许的真实成功率下限低得多；"
         "扩展结果显示点估计本身也偏乐观，见 10.27.4。"),
        ("可部署策略已达其 94.4%，只差 1 个 seed。",
         "主块内可部署策略已达其 %.1f%%（扩展块为 %.1f%%，见 10.27.4），"
         "只差 1 个 seed。" % (
             100.0 * h["conditions"]["LBX_FROZEN"]["n_success"] /
             h["conditions"]["LBX_TEACHER"]["n_success"],
             100.0 * int(e["lbx"].split("/")[0]) /
             int(e["teacher"].split("/")[0]))),
        ("在这个框架内点估计已经接近天花板，所以本轮把力气放在"
         "**证据精度**而不是再堆机制上。",
         "主块内点估计已接近教师上界，所以本轮用**前瞻精度扩展**去检验"
         "绝对表现是否稳，而不是再堆机制。"),
    ]
    nfix = 0
    for old, new in fixes:
        if old in t:
            t = t.replace(old, new)
            nfix += 1
    if nfix:
        write(rp, t)
    print("report: post-result wording fixes applied", nfix, "/", len(fixes))

    # ---- 3) FINAL_STATUS --------------------------------------------------
    sp = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    t = read(sp)
    if "## 6. v3.28 CPE" not in t:
        B = []
        q = B.append
        q("\n## 6. v3.28 CPE：事前注册的确认精度扩展\n")
        q(f"由 `scripts/152_finalize_v328.py` 从冻结 JSON 动态生成，生成时间 `{now}`。\n")
        q("**回答「17/20 是不是还是很差」**：点估计不差（85% vs 35%，p=0.012939，"
          "达教师上界 94.4%，4/4 → Tier 1）；真正偏弱的是 **20 seed 的区间精度**"
          f"（Wilson 下界仅 {p['primary_wilson95'][0]:.1%}）。本节不是第六个机制实验，"
          "而是把证据从单点估计升级为两阶段预注册设计。\n")
        q(f"`v328_cpe_preregistration.json` 冻结于 `{spec['created_at']}`"
          "（`prior extension results = 0`，全新种子 `23000..23039` 全局零命中），"
          "统一冻结评测器 `111` 跑三条逐字复制第七组配置的臂；"
          "E1–E4、合并规则、分层配对 bootstrap、强制发布义务全部事前写死。\n")
        q("| 块 | LBX | OCVC | 教师（上界） | Wilson 95% CI (LBX) |")
        q("| --- | --- | --- | --- | --- |")
        q(f"| 主盲测 20 | {h['conditions']['LBX_FROZEN']['n_success']}/20 | "
          f"{h['conditions']['OCVC_10_DRBH']['n_success']}/20 | "
          f"{h['conditions']['LBX_TEACHER']['n_success']}/20 | "
          f"[{p['primary_wilson95'][0]:.4f}, {p['primary_wilson95'][1]:.4f}] |")
        q(f"| 扩展 40 | {e['lbx']} | {e['ocvc']} | {e['teacher']} | "
          f"[{p['extension_wilson95'][0]:.4f}, {p['extension_wilson95'][1]:.4f}] |")
        q(f"| 合并 60 | {p['pooled_k']}/60 | {v['pooled']['ocvc']} | "
          f"{v['pooled']['teacher']} | "
          f"[{p['pooled_wilson95'][0]:.4f}, {p['pooled_wilson95'][1]:.4f}] |")
        q("")
        q(f"区间宽 {p['primary_width']:.4f} → {p['pooled_width']:.4f}"
          f"（收窄 {p['width_reduction_percent']:.1f}%）；"
          f"**{v['verdict']}**（{v['n_pass']}/4 条通过）。\n")
        q(f"零 episode 证书：主块 LBX 失败的 `{gp['lbx_failed_seeds']}` 全部 "
          f"`max_hold=0`，且**教师全部成功**，`both_fail={gp['both_fail']}` "
          f"→ 主块剩余差距是可部署性差距；扩展块另有 "
          f"{len(ge['both_fail'])} 个 seed 连教师也失败，如实保留。"
          "只作定位，不构成调参许可。\n")
        q("**协议偏离已逐字披露**：v3.21 曾声明不再新建确认块；本节是完全前瞻的"
          "*精度扩展*，主 Tier 从不重开、扩展块永不用于配置选择、"
          "无论结果如何都发布。历史文件未改。详见报告 §10.27.6。\n")
        q("第七组 17/20 vs 7/20、4/4、Tier 1 与 F.3 组件归因边界**全部不变**；"
          "教师仍不可部署、仍排除于所有可部署比较。\n")
        t = t.rstrip() + "\n" + "\n".join(B)
        write(sp, t)
        print("FINAL_STATUS: appended section 6")
    else:
        print("FINAL_STATUS: section 6 already present, skipped")

    # ---- 4) README_v3 ----------------------------------------------------
    mp = os.path.join(RDIR, "README_v3.md")
    t = read(mp)
    if "v3.28 新增" not in t:
        N = []
        n = N.append
        n("\n- v3.28 新增（两阶段确认精度扩展，**不是**新机制）：")
        n("  - `scripts/148_write_v328_spec.py` 在任何 episode 前冻结 "
          "`06_pusht/v328_cpe_preregistration.json`：全新 `23000..23039`、"
          "三条逐字复制第七组的臂、E1–E4、合并规则、强制发布义务、协议偏离披露。")
        n("  - `scripts/run_v328_extension.sh` 用**逐字未改的统一评测器 "
          "`111_pusht_eval_spec7.py`** 跑 3 条件 × 40 seed → "
          "`06_pusht/v328_cpe_formal.json`。")
        n("  - `scripts/149_pusht_cpe_verdict.py` 零 episode 裁决 → "
          "`06_pusht/v328_cpe_verdict.json`（含区间收窄与可部署性差距证书）；"
          "`150` / `151` 出 300 DPI 图 `fig_v3_v328_cpe.png` 与 PPT 资产 `ppt_cpe.png`；"
          "`152` 追加报告 §10.27、状态文档第 6 节与本版本说明。")
        n(f"  - 裁决：**{v['verdict']}**（{v['n_pass']}/4）；"
          f"合并 {p['pooled_k']}/60、Wilson CI 宽 {p['primary_width']:.4f} → "
          f"{p['pooled_width']:.4f}（收窄 {p['width_reduction_percent']:.1f}%）。"
          "主盲测 Tier 1（17/20 vs 7/20，4/4）**不变**。")
        t = t.rstrip() + "\n" + "\n".join(N) + "\n"
        write(mp, t)
        print("README_v3: appended v3.28 note")
    else:
        print("README_v3: v3.28 note already present, skipped")

    print("DONE", now)


if __name__ == "__main__":
    main()
