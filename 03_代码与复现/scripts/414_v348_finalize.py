#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""414 - v3.48 delivery documents.  ZERO episodes.  NOT idempotent.

Inserts report §10.47, appends status §25, README "- v3.48 新增" and
append-only notes in CONTRIBUTION.md / SUBMISSION_CHECKLIST.md.  All numbers
are read dynamically from the frozen certificates.  Narrative is derived
from Tier / C2 / p / CI, NEVER from the sign of Delta.

Deliberately does NOT change EXPECTED_SLIDES (the deck remains the 63-page
v3.47 build) and does NOT claim a 65-page deck.  The two v3.48 PPT image
pages are honestly listed as pending for the next round.
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "CONTRIBUTION.md")
CHK = os.path.join(ROOT, "SUBMISSION_CHECKLIST.md")


def J(n):
    return json.load(open(os.path.join(PDIR, n), encoding="utf-8"))


def main():
    rep = open(REP, encoding="utf-8").read()
    sta = open(STA, encoding="utf-8").read()
    rdm = open(RDM, encoding="utf-8").read()
    # rev0 wrote the REPORT then aborted on a bare-'%' bug in the status
    # block (disclosed by 418).  Resume mode verifies the existing report is
    # complete and skips rewriting it; only status/README/notes are appended.
    resume = "## 10.47 v3.48" in rep
    if resume:
        for s in ("### 10.47.12", "显著变差", "预测错了",
                  "Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升"):
            assert s in rep, ("resume: report §10.47 incomplete", s)
        assert os.path.isfile(os.path.join(
            PDIR, "v348_finalize_incident.json")), (
            "resume requires the 418 incident disclosure")
    assert "## 25. v3.48" not in sta, "status section already exists"
    assert "- v3.48 新增" not in rdm, "readme entry already exists"
    anchor = rep.find("\n## 11.")
    assert anchor > 0, "report §11 anchor not found"

    V = J("v348_verdict.json")
    M = J("v348_meta_final.json")
    LIT = J("v348_literature_certificate.json")
    DIA = J("v348_bearing_diagnosis.json")
    NOV = J("v348_clc_novelty_certificate.json")
    SPEC = J("v348_clc_preregistration.json")
    DER = J("v348_runner_derivation.json")
    PROBE = J("v348_probe_verdict.json")
    BI = J("v348_bit_identity_check.json")
    GATE = J("v348_stage2_gate.json")
    CORR = J("v348_gate_correction.json")
    PRED = J("v348_prediction.json")
    DEV = J("v348_dev_descriptive.json")
    MH = J("v348_meta_history.json")
    pr = V["primary"]
    cr = V["criteria"]
    tier = cr["tier"]
    act = V["mechanism_activation"]
    pooled = M["pooled"]
    mc = SPEC["mechanism"]["frozen_constants"]

    # Narrative derived ONLY from Tier / C2 / p / CI (v3.46 incident).
    # v3.48 adds a NEW red line: C2 can PASS with a NEGATIVE Delta.  That is
    # statistically significant HARM, never a gain, never Tier-1/2.
    negative = tier.startswith("TIER-3")
    harm = bool(pr["delta"] < 0 and cr["results"]["C2"])
    verdict_word = ("负面裁决" if negative else "按事前 Tier 规则裁决")
    effect_sentence = (
        "**反而造成了统计显著的变差**" if harm else
        ("**没有转化为可证实的效果提升**" if negative else
         "**仍须以事前 Tier 规则为准，不写成已证实的提升**"))
    harm_note = (
        "p<0.05 但 Δ<0：**统计显著的变差（显著有害）**，"
        "C2 通过 ≠ 效果提升 ≠ Tier-1/2 ≠ 提分。"
        if harm else "数值方向不等于效果提升。")

    src_rows = []
    for s in LIT["sources"]:
        tag = "可移植（仅结构思想）" if s["transplantable"] else "不可移植"
        reason = (s["transplant_scope"] or s["rejected_because"] or "")
        src_rows.append(
            "| %s | %s | %s | %s | %s |"
            % (s["id"], s["venue"], s["url"], tag,
               reason.replace("|", "/").replace("\n", " ")[:150]))
    src_table = ("| 文献 | 出处 | 链接 | 裁定 | 理由 |\n"
                 "|---|---|---|---|---|\n" + "\n".join(src_rows))

    dev_rows = []
    for p in ("CAL", "D1", "D2"):
        d = DEV["pools"][p]
        dev_rows.append("| %s | %d/40 | %d/40 | %+d | %+.4f | %s |"
                        % (p, d["off_success"], d["on_success"],
                           d["net"], d["delta"],
                           "永久排除" if p == "CAL" else "描述性，非 gate"))
    dev_table = ("| 池 | OFF | ON | net | Δ | 用途 |\n|---|---|---|---|---|---|\n"
                 + "\n".join(dev_rows))

    sec = []
    A = sec.append
    A("## 10.47 v3.48 CLC：文献驱动的执行段承重面 + 块内观测反馈闭环 + 唯一一次预注册盲测\n")
    A("### 10.47.1 为什么这不是第 23 个增量补丁\n")
    A("用户持续反馈「创新性太差」。事实核查给出的根因不是机制不够巧，而是 "
      "**v3.22–v3.47 共 22 轮是同一个研究范式的 22 次重复**：每轮在冻结 "
      "`110_pusht_lbx.py` 的**规划 / 打分侧**新造一个缩写机制，跑同一套配对盲测，"
      "全部 `TIER-3`。`401` 以行级证据证明：%d 个从冻结 `110` 派生的 runner "
      "执行行 `act = queue.pop(0) if queue else st[:2]` **逐字相同**，"
      "pop→`env.step` 之间没有任何观测读取或队列改写，"
      "`intra_chunk_feedback_files = []`、`ORTHOGONAL = True`。\n"
      % len(DIA["derived_runner_files"]))
    A("更值得如实记录的是：`scripts/306_v342_finalize.py` **早已描述过**"
      "「`queue` 非空时 `act = queue.pop(0)` 直接丢掉观测」，"
      "但没有任何一轮把它当作承重变量去干预。v3.48 是第一次。\n")
    A("### 10.47.2 外部文献调研（2026-11-09，首次兑现「看别人怎么做」）\n")
    A("此前 22 轮的机制名、假设与新颖性证书均在组内自造，**没有做过外部文献调研**；"
      "这一点写入 `v348_literature_certificate.json` 的 `search_disclosure`，"
      "不回填、不改写任何历史证书。本次执行 %d 组检索，记录 %d 篇来源并逐条裁定：\n"
      % (LIT["search_disclosure"]["n_searches"],
         LIT["search_disclosure"]["n_sources_recorded"]))
    A(src_table + "\n")
    A("裁定结论：只移植「**冻结规划器 + 块内观测反馈校正**」这一结构思想"
      "（`DCDP`, ICRA 2026, arXiv:2603.01953）；其 ResNet18 动态编码器 / VAE / "
      "cross-attention 需要训练，不移植。RECAP、MoRE、OpTTA 均因需训练 / "
      "权重编辑 / 特权预测器而判为不可移植，仅作对照。经典 action chunking "
      "分析（Ross 2011 / ACT 2023 / DP 2023）给出关键诊断：冻结 `110` 已是 "
      "`N=16, K=32`（标准 `K/2` receding horizon），所以**缺的不是重规划频率，"
      "而是 chunk 内部 16 步的反馈**。\n")
    A("外部成功率数字属于各自的策略、checkpoint 与设置，**不导入、不比较、"
      "不计入本项目结果**。文献证书不是结果，也不是效果提升。\n")
    A("### 10.47.3 承重面诊断与可观测量（零 episode）\n")
    A("`401` 只读扫描 %d 个脚本，分类出 %d 个派生 runner、%d 个 v3.21 之前祖先、"
      "%d 个仅引用该行的诊断 / 证书；保留全部 %d 条原始关键词命中并逐条裁定。"
      "检测器经历 3 次 abort（pop 自匹配、粗分类、模糊锚点），"
      "均未写证书、零 episode、未到 `402`，全部如实披露，且每次修正都更严格。\n"
      % (NOV["scanned_python_files"], NOV["derived_runners"],
         NOV["pre_v321_ancestors"], NOV["text_only_references"],
         NOV["raw_keyword_hits"]))
    A("可用观测量：循环每帧**已经**计算 `vp = b75.visual_pose(im)` 与 "
      "`cv`（T 块质心，0–512），冻结 `110` 直接丢弃。`cv` 只取 `vp[0], vp[1]`，"
      "与 180° 角度 flip 无关；`np.clip(act, 0, 512)` 与 `SCALE = 512/96` "
      "坐标系一致。因此闭环残差**零额外视觉调用、零特权状态、零训练、"
      "不碰 `estimate()` / 候选生成 / `phi_of` / hedge / 判据**。\n")
    A("### 10.47.4 CLC 机制与事前冻结常数\n")
    A("```text\n规划时刻记录 cv0 = c_vis（当前帧已有视觉质心）\n"
      "执行 16 步时：act = clip(q + LAMBDA * clip(c_vis_t - cv0, ±D_CLIP), 0, 512)\n"
      "LAMBDA = %.1f（恒等跟踪，无调参）  D_CLIP = %.1f px（数值安全界，未扫描）\n"
      "cv 检测失败（vp is None）则该步不校正；park 段清空 cv0\n```\n"
      % (mc["LAMBDA"], mc["D_CLIP"]))
    A("`new_hyperparameters_from_data = 0`、`privileged_state_used = False`、"
      "`reward_or_outcome_used_as_correction_signal = False`。"
      "**事前声明的可证伪风险**：候选序列本就是在含 T 质心的估计状态上由 exact "
      "rollout 选出，再把实际质心位移加回 agent 目标可能 **DOUBLE-COUNT** "
      "已隐含的运动并过冲。该风险写在盲测之前的文献证书里，不是事后借口。\n")
    A("### 10.47.5 前瞻预注册与数据分离\n")
    A("`402` 在任何效果 episode 前冻结：%d 个全新 seed（effect %d、唯一盲测 "
      "%d 对、**TRAIN 0**，因机制解析式零拟合）；扫描 %d 个文件、历史显式声明 "
      "%d 个 seed，`authoritative_overlap = []`。`402` rev0 因把预注册脚本自身"
      "写的 `range(94000,...)` 当成历史声明而 abort 一次，未写证书、零 episode，"
      "如实披露后排除 %d 个 v3.48 自身文件，检测更严格。\n"
      % (SPEC["n_new_seeds"], SPEC["n_effect_seeds"], SPEC["n_blind_pairs"],
         SPEC["scanned_files"], SPEC["historical_declared_seeds"],
         SPEC["v348_self_files_excluded_from_history"]))
    A("`CAL 94100..94139` **永久排除**；`D1/D2` **描述性 ONLY，不是 stopping "
      "rule、不并入主效应**；`B1+B2` 是**唯一一次**盲测。C1–C5、Tier 规则、"
      "McNemar 精确双侧 + Clopper-Pearson（与 v3.43–v3.47 同口径）、seed 池、"
      "冻结常数、honesty 全部事前写入，sha `%s…`。\n"
      % SPEC["content_self_sha256"][:12])
    A("### 10.47.6 runner 派生与 OFF 逐位等价\n")
    A("`403` 从冻结 `110`（sha `d7db4a55…`）用 %d 处断言式替换派生 "
      "`scripts/404_pusht_clc.py`（sha `%s…`），compile OK。所有 CLC 逻辑在 "
      "`if CLC_ON:` 内；`--clc` 与 `--teacher` / `--random-weights` 互斥；"
      "`b75.visual_pose(im)` 仍只调用一次。`406` 在 5 个 PROBE seed 上比较 "
      "**%d 个字段 × 5 seed，差异 0**，`OFF clc` 字段全 inert。\n"
      % (DER["n_substitutions"], DER["derived_sha256"][:12],
         BI["n_compared_fields"]))
    A("PROBE 三配置 smoke：frozen `%d/5`、OFF `%d/5`、ON `%d/5`；"
      "ON 非零残差步 %d、改变执行动作 %d 步、`policy_changed = True`。"
      "**PROBE 是技术 smoke，不是效果 episode、不是结果、不作 gate。**\n"
      % (PROBE["probe_success_counts"]["frozen"],
         PROBE["probe_success_counts"]["off"],
         PROBE["probe_success_counts"]["on"],
         sum(PROBE["on_activation"]["nonzero_steps"]),
         sum(PROBE["on_activation"]["action_changed_steps"])))
    A("### 10.47.7 描述性池（CAL 永久排除，D1/D2 非 gate）\n")
    A(dev_table + "\n")
    A("以上数字**不用于调参、不作 stopping rule、不并入主效应**；"
      "唯一盲测照跑。\n")
    A("### 10.47.8 Stage-2 完整性门与事故披露\n")
    A("`407` rev0 报 `%s`，两项失败均为**审计脚本措辞匹配 bug**"
      "（搜 `never` 而证书写 `no … ever intervened`；搜 `bit-identical` 而"
      "证书写 `byte-identical` / `PROBE bit-identity`）。`412` 在修正前把 rev0 "
      "失败证书**逐字存档**为 `v348_stage2_gate_rev0.json` 并写事故披露，"
      "硬断言所有科学锚点 sha 不变、零 episode、盲测未跑；"
      "**已冻结的 400/401/402/403 证书一字未改**。修正后 "
      "`V348 STAGE-2 GATE %d/%d all_pass True`。\n"
      % (CORR["rev0"]["result"], GATE["n_pass"], GATE["n_checks"]))
    A("### 10.47.9 盲测前冻结的可证伪前瞻预测（零 episode）\n")
    A("`408` 在盲测前冻结 `v348_prediction.json`（sha `%s…`）：基于五轮合并 "
      "Δ `-0.025000` / CI 跨 0、`DOUBLE-COUNT` 风险、N=80 的检验功效与"
      "「DCDP 的 +19pp 来自扰动设置 + 训练模块」这四条**盲测前可得**证据，"
      "预测 `predicted_no_robust_gain = True`、`C2` 失败、`TIER-3 NEGATIVE`，"
      "并**刻意不预测 Δ 符号**（方向两难，预测符号将不可证伪）。\n"
      % PRED["prediction_self_sha256"][:12])
    A("**预测不是门、不是 stopping rule、不是判据**；不改 C1–C5 / Tier / "
      "统计 / seed 池 / 冻结常数；**唯一盲测照跑**；对错如实发布；"
      "**预测正确 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**，只能说明承重假设是可证伪的。\n")
    A("### 10.47.10 唯一一次预注册盲测裁决\n")
    A("```text\nOFF %d/80 = %.4f  |  ON %d/80 = %.4f  |  Δ %+.4f\n"
      "gained %d  lost %d  net %+d | McNemar exact two-sided p = %.8f\n"
      "95%% CI [%+.6f, %+.6f] | crosses zero = %s\n"
      "C1=%s C2=%s C3=%s C4=%s C5=%s  (%d/5)\n"
      "-> %s\n```\n"
      % (pr["off_success"], pr["off_rate"], pr["on_success"],
         pr["on_rate"], pr["delta"], pr["n_gained"], pr["n_lost"],
         pr["net"], pr["mcnemar_exact_two_sided_p"],
         pr["delta_ci_95"][0], pr["delta_ci_95"][1],
         pr["ci_crosses_zero"], cr["results"]["C1"], cr["results"]["C2"],
         cr["results"]["C3"], cr["results"]["C4"], cr["results"]["C5"],
         cr["n_pass"], tier))
    A("B1 `OFF %d → ON %d`（Δ `%+.4f`），B2 `OFF %d → ON %d`（Δ `%+.4f`）。"
      "第四套独立实现（`math.comb` 精确二项尾 + `brentq` 解 `betainc`）重算 "
      "`p` 与 CI，`MATCH = %s`。\n"
      % (V["pools"]["B1"]["off_success"], V["pools"]["B1"]["on_success"],
         V["pools"]["B1"]["delta"], V["pools"]["B2"]["off_success"],
         V["pools"]["B2"]["on_success"], V["pools"]["B2"]["delta"],
         V["independent_recompute"]["match"]))
    A("机制激活（数据驱动）：`applied_steps %d`、`nonzero_residual_steps %d`、"
      "`action_changed_steps %d`、`cv0_valid_chunks %d`、"
      "`policy_changed %d/%d` 对、`observation_only = %s`。"
      "**激活只证明机制真的执行了，不证明有效。**\n"
      % (act["applied_steps"], act["nonzero_residual_steps"],
         act["action_changed_steps"], act["cv0_valid_chunks"],
         act["policy_changed_paired_episodes"], act["episodes"],
         act["observation_only"]))
    A("**效应判定（%s）**：CLC 块内闭环残差在本冻结策略下%s。\n"
      % (verdict_word, effect_sentence))
    if harm:
        A("**本轮是 v3.22 以来第一次出现统计显著的配对效应，但方向为负**："
          "Δ `%+.4f`、McNemar `p=%.8f < 0.05`、95%% CI "
          "`[%+.4f, %+.4f]` **不跨 0** —— 这是**统计显著的变差（显著有害）**，"
          "不是提升、不是提分、不是 Tier-1/2。C2 通过只说明「效应可被检出」，"
          "**不说明「效应是好的」**；事前 Tier 规则为 5/5 → Tier-1、"
          "4/5 且 C2 → Tier-2，本轮 C1/C3/C4 全 False、`%d/5`，"
          "故裁决 `%s`。\n"
          % (pr["delta"], pr["mcnemar_exact_two_sided_p"],
             pr["delta_ci_95"][0], pr["delta_ci_95"][1],
             cr["n_pass"], tier))
        A("该结果**支持**本轮范式诊断：执行段确实是承重变量（改动它产生了"
          "可检出的显著效应），而此前 22 轮全在规划侧、效应均不可检出；"
          "同时**证实**了盲测前写明的 DOUBLE-COUNT 风险，"
          "并**证伪**了「把 DCDP 式闭环校正直接照搬到冻结 `110` 就能提分」"
          "的乐观预期。承重假设是可证伪的，且在本轮被证伪。\n")
    else:
        A("Δ `%+.4f` 只是**数值方向**，McNemar `p=%.8f` 与 α=`0.05` 相比"
          "%s、95%% CI `[%+.4f, %+.4f]` %s 0、C1–C5 `%d/5`、裁决 `%s`。\n"
          % (pr["delta"], pr["mcnemar_exact_two_sided_p"],
             ("不显著" if not cr["results"]["C2"] else "显著"),
             pr["delta_ci_95"][0], pr["delta_ci_95"][1],
             ("跨" if pr["ci_crosses_zero"] else "不跨"),
             cr["n_pass"], tier))
    A("盲测前预测 `predicted_c2_pass = False`、`TIER-3 NEGATIVE`，"
      "实际 C2 = `%s`、`prediction_hit = %s` —— **预测错了，如实发布**。"
      "预测从来不是门、不是 stopping rule、不是判据；"
      "**预测错误既不能改 Tier，也不能被读成方法有效**；"
      "唯一盲测已按预注册规则跑完，没有重跑、没有追加 seed。\n"
      % (cr["results"]["C2"], V["prediction_check"]["prediction_hit"]))
    A("**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**；"
      "**p<0.05 且 Δ<0 同样 ≠ 效果提升（是显著变差）**。\n")
    A("### 10.47.11 六轮同口径元分析（盲测前冻结规则）\n")
    A("`409 --history` 在盲测前冻结六轮合并规则（sha `%s…`）；`--final` "
      "在唯一盲测后加入 v3.48。合并 Δ `%+.6f`，95%% CI "
      "`[%+.6f, %+.6f]`，p `%.8f`，跨 0 = `%s`；"
      "Cochran Q `%.4f` / df %d / I² `%.4f`；所有单轮 CI 跨 0 = `%s`。\n"
      % (M["rule_sha256"][:12], pooled["delta_pooled"],
         pooled["delta_ci_95"][0], pooled["delta_ci_95"][1],
         pooled["mcnemar_exact_two_sided_p"], pooled["ci_crosses_zero"],
         pooled["heterogeneity"]["cochran_Q"],
         pooled["heterogeneity"]["df"], pooled["heterogeneity"]["I2"],
         pooled["all_single_round_cis_cross_zero"]))
    A("元分析**只是承重变量族的结构诊断**，DESCRIPTIVE ONLY，不是 stopping rule、"
      "不是判据、**不能改任何单轮 Tier**。六轮里新增的一轮改的是执行段，"
      "与前 22 轮的规划侧不在同一承重面，因此本轮结论**不能**被读成"
      "「所有可能的干预都无效」。\n")
    A("### 10.47.12 诚实边界、交付状态与合规声明\n")
    A("- **Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升**；"
      "**p<0.05 且 Δ<0 = 统计显著变差，同样 ≠ 效果提升**；"
      "机制激活、文献 grounding、**C2 通过**、审计全绿、门禁 all_pass、"
      "归档 md5 一致、元分析合并 **都不等于效果提升**。\n")
    A("- 历史 `45/60 = 75%`、`17/20 vs 7/20`（p=0.012939，Tier 1）、"
      "教师 `90%`、v3.22–v3.47 全部数字 / Tier / 预注册 sha **一字未改**；"
      "未碰确认集、未追加 seed、未回捞盲测、未事后改判据或 Tier。\n")
    A("- 外部文献只作方法学依据与可证伪假设来源，**其成功率不是本项目分数**；"
      "本次调研是零 episode 证书，不是结果。\n")
    A("- **`401` 的 3 次 abort、`402` 的 1 次 abort、`407` 的 88/90 均已"
      "逐字披露**，无回填、无静默修复、无放宽检测。\n")
    A("- 图表：`fig_v3_v348_clc.png`、`fig_v3_v348_meta.png`、"
      "`ppt_v348a.png`、`ppt_v348b.png`，全部 300 DPI，数字动态读取证书。\n")
    A("- **交付状态如实说明**：本轮证据链、图、报告、状态、README、审计、"
      "归档 md5 全部完成；**Pre 仍为 v3.47 的 63 页**，v3.48 的两页 PPT "
      "图页与 65 页 deck 构建**尚未补入**，列为下一轮待办，不冒充已完成。\n")
    A("- `CONTRIBUTION.md` 五人姓名 / 学号 / 占比仍是可编辑占位，未代填。\n")

    new_rep = rep[:anchor] + "\n" + "\n".join(sec) + "\n" + rep[anchor:]
    if not resume:
        open(REP, "w", encoding="utf-8").write(new_rep)

    # ---- status §25 ----------------------------------------------------
    sta += (
        "\n## 25. v3.48 CLC｜文献驱动的执行段承重面（%s）\n\n"
        "- **范式转向**：22 轮规划侧补丁全 `TIER-3` 的根因是同一范式重复；"
        "`401` 证明 %d 个派生 runner 执行行逐字相同、零块内反馈，"
        "`ORTHOGONAL = True`。首次做外部文献调研（%d 篇逐条裁定），"
        "锚定 DCDP / ICRA 2026 的「action chunk 开环执行」结构性缺陷，"
        "把承重面换到 **EXECUTION**。\n"
        "- **机制**：冻结规划器 + 16 步执行期内零训练 / 零特权 / "
        "零额外视觉调用的视觉质心残差校正；`LAMBDA=1.0`、`D_CLIP=40` "
        "事前冻结，零数据拟合。\n"
        "- **合规**：210 个全新 seed（TRAIN 0）、权威重叠 `[]`；"
        "CAL 永久排除、D1/D2 描述性、唯一盲测照跑；"
        "PROBE bit-identity `%d 字段 × 5 seed，差异 0`；"
        "Stage-2 `%d/%d`；盲测前可证伪预测（不是门 / 不是 stopping rule）。\n"
        "- **唯一盲测**：`OFF %d/80 → ON %d/80`，Δ `%+.4f`，"
        "McNemar `p=%.8f`，95%% CI `[%+.4f, %+.4f]`（跨 0 = %s），"
        "C1–C5 `%d/5` → **`%s`**。\n"
        "- **效应方向（不是提分）**：%s\n"
        "- **预测错了，如实发布**：`prediction_hit = %s`；预测不是门 / "
        "不是 stopping rule / 不是判据，**预测错误不能改 Tier，"
        "也不能被读成方法有效**。\n"
        "- **六轮元分析**：合并 Δ `%+.6f`、CI 跨 0 = `%s`；"
        "仅结构诊断，不能改 Tier。\n"
        "- **诚实边界**：CLC %s。**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ "
        "效果提升**；机制激活 `%d` 步、预测命中、文献 grounding、"
        "审计全绿 / 门禁 all_pass / 归档 md5 一致 **都不等于效果提升**；"
        "`45/60 = 75%%`、`17/20 vs 7/20`、p=0.012939、Tier 1、教师 `90%%` "
        "与全部历史数字 / Tier / 预注册 sha **一字未改**。\n"
        "- **交付状态**：证据链 / 4 张 300 DPI 图 / 报告 §10.47 / 本状态 / "
        "README / 审计 / 归档 md5 已完成；**Pre 仍为 63 页**，"
        "v3.48 两页 PPT 图页与 65 页 deck 待下一轮补入（如实列出，未冒充完成）。\n"
        % (verdict_word, len(DIA["derived_runner_files"]),
           LIT["search_disclosure"]["n_sources_recorded"],
           BI["n_compared_fields"], GATE["n_pass"], GATE["n_checks"],
           pr["off_success"], pr["on_success"], pr["delta"],
           pr["mcnemar_exact_two_sided_p"], pr["delta_ci_95"][0],
           pr["delta_ci_95"][1], pr["ci_crosses_zero"], cr["n_pass"],
           tier, harm_note, V["prediction_check"]["prediction_hit"],
           pooled["delta_pooled"], pooled["ci_crosses_zero"],
           ("没有提分" if negative else "未证实提分"),
           act["nonzero_residual_steps"]))
    open(STA, "w", encoding="utf-8").write(sta)

    # ---- README --------------------------------------------------------
    rdm += (
        "\n- v3.48 新增：**CLC / 文献驱动的执行段承重面**（范式级转向，"
        "不是第 23 个规划侧补丁）。首次外部文献调研（DCDP / ICRA 2026 "
        "arXiv:2603.01953 等 %d 篇逐条裁定）；`401` 证明 %d 个派生 runner "
        "执行行逐字相同、块内零反馈，`ORTHOGONAL = True`；把干预面换到 "
        "**EXECUTION**：冻结规划器 + 16 步执行期内零训练 / 零特权 / "
        "零额外视觉调用的视觉质心残差校正。210 个全新 seed（TRAIN 0），"
        "PROBE bit-identity `%d 字段 × 5 seed，差异 0`，Stage-2 `%d/%d`，"
        "盲测前冻结可证伪预测（**不是门 / 不是 stopping rule / 不是判据**）。"
        "**唯一盲测 `OFF %d/80 → ON %d/80`，Δ `%+.4f`，"
        "McNemar `p=%.8f`，95%% CI `[%+.4f, %+.4f]`，`%s`。** "
        "**%s**：CLC %s。%s "
        "**Δ 为正 ≠ 显著性 ≠ Tier-1/2 ≠ 效果提升；"
        "p<0.05 且 Δ<0 同样 ≠ 效果提升**。"
        "预测 `prediction_hit = %s`（预测错了如实发布，不能改 Tier、"
        "也不能读成方法有效）。机制激活 / 文献 "
        "grounding / 审计全绿 / 归档 md5 一致 **都不等于效果提升**。"
        "六轮同口径元分析合并 Δ `%+.6f`、CI 跨 0 = `%s`，仅结构诊断不能改 Tier。"
        "`45/60 = 75%%`、`17/20 vs 7/20`、p=0.012939、Tier 1、教师 `90%%` "
        "与全部历史数字 / Tier / 预注册 sha **一字未改**。"
        "`401` 三次、`402` 一次、`407` 88/90 的检测器 / 审计措辞事故均已逐字披露。"
        "新增 4 张 300 DPI 图（含六轮元分析森林图）。**Pre 仍为 63 页**，"
        "v3.48 两页 PPT 图页与 65 页 deck 待下一轮补入（如实列出）。\n"
        % (LIT["search_disclosure"]["n_sources_recorded"],
           len(DIA["derived_runner_files"]), BI["n_compared_fields"],
           GATE["n_pass"], GATE["n_checks"],
           pr["off_success"], pr["on_success"], pr["delta"],
           pr["mcnemar_exact_two_sided_p"], pr["delta_ci_95"][0],
           pr["delta_ci_95"][1], tier, verdict_word,
           ("没有提分" if negative else "未证实提分"),
           harm_note, V["prediction_check"]["prediction_hit"],
           pooled["delta_pooled"], pooled["ci_crosses_zero"]))
    open(RDM, "w", encoding="utf-8").write(rdm)

    # ---- append-only notes ---------------------------------------------
    note = ("\n<!-- v3.48 CLC (%s) -->\n"
            "- v3.48 新增证据链：文献证书、承重面诊断、新颖性、预注册、runner "
            "派生、PROBE bit-identity、Stage-2 门（含 rev0 事故披露）、"
            "盲测前可证伪预测、唯一盲测裁决、六轮元分析、4 张 300 DPI 图、"
            "报告 §10.47、状态 §25、README。**裁决 %s；没有提分/未证实提分 "
            "如实发布**。Pre 仍为 63 页，v3.48 两页 PPT 图页待下一轮补入。\n"
            % (datetime.datetime.utcnow().isoformat() + "Z", tier))
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = open(p, encoding="utf-8").read()
            if "v3.48 CLC" not in t:
                open(p, "a", encoding="utf-8").write(note)

    print("=== V348 FINALIZE ===")
    print("report §10.47 %s | resume %s"
          % ("preserved (not rewritten)" if resume else
             "inserted (+%d chars)" % (len(new_rep) - len(rep)),
             resume))
    print("status §25 appended | README entry appended")
    print("deck intentionally left at 63 pages (honestly disclosed)")
    print("verdict", tier, "|", verdict_word, "| negative", negative)
    print("episodes_run 0")


if __name__ == "__main__":
    main()
