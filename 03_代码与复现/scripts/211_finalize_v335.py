#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""211 - idempotent v3.35 ASR finalizer.

Adds report section 10.34, an IN-PLACE [v3.35 scope correction] bounding
the causal priority of v3.32-v3.34 (numbers/clauses/Tiers untouched),
status section 13, README v3.35, a reference entry, the 46-page audit
constant and the archive docstring.  Root/scripts copies stay identical.
"""
import json, os, shutil

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "05_report")
REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
README = os.path.join(RDIR, "README_v3.md")
AUDIT = os.path.join(ROOT, "scripts", "118_final_audit.py")
ARCH_R = os.path.join(ROOT, "make_v321_archive.py")
ARCH_S = os.path.join(ROOT, "scripts", "make_v321_archive.py")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, t):
    open(p, "w", encoding="utf-8").write(t)


def main():
    v = J("v335_asr_verdict.json")
    spec = J("v335_asr_preregistration.json")
    sel = J("v335_dev_selection.json")
    attr = J("v335_failure_attribution.json")
    act = J("v335_activation.json")
    der = J("v335_runner_derivation.json")
    bit = J("v335_bit_identity.json")
    P, B = v["primary"], v["arm_summaries"]
    boot = P["stratified_paired_bootstrap"]
    S, ME = v["safety_endpoint"], v["mechanism_evidence"]
    off = attr["frozen_OFF_110_pooled"]
    dev_lines = "\n".join(
        "| %s | %+d | %d / %d | %d | %d |" %
        (x["arm"], x["net"], x["succ_D1"], x["succ_D2"],
         x["asr_D1"]["n_extra_scored_total"]
         + x["asr_D2"]["n_extra_scored_total"],
         x["asr_D1"]["n_wins_total"] + x["asr_D2"]["n_wins_total"])
        for x in sel["arms"])
    clause_lines = "\n".join(
        "| %s | %s | %s |" %
        (k, "PASS" if v["clauses"][k]["pass"] else "FAIL",
         v["clauses"][k]["rule"])
        for k in ("C1", "C2", "C3", "C4"))
    fo = v["failure_composition_shift"]["off"]
    fa = v["failure_composition_shift"]["asr"]
    never_off = sum(fo[k]["never_reached_090"] for k in ("B1", "B2"))
    never_asr = sum(fa[k]["never_reached_090"] for k in ("B1", "B2"))
    sp = S["per_pool"]
    if v["metric_artifact_cap_active"]:
        cap_block = (
            "\n> **[指标博弈硬封顶已触发]** 合并主判据 `OFF %d/80 → ASR %d/80`（净 +%d），"
            "但环境自己的 `official_success` 在 B1 `%d→%d`、B2 `%d→%d` **两池同时退化**"
            "（合并 `%d→%d`）。按 v3.33 引入、v3.35 预注册事前冻结的强制安全终点规则，"
            "本结果**只能**写成「判据 / 终止边界对齐」，**绝不能**写成 PushT 任务能力提升，"
            "也**不得**用于上调可部署 `45/60 = 75%%` 或任何历史 Tier。\n"
            "> 同时 C3 未通过（McNemar 精确双侧 `p = %.6f > 0.05`），"
            "因此即使没有封顶，事前裁决也只会是 `TIER-3 BOUNDARY (%d/4)`，不会是 Tier 1。\n"
            "> 描述性机制终点显示「从未到达 0.90」的失败由 `%d` 降到 `%d`："
            "机制确实改变了行为，但这**不能** rescue 主终点，也不能改变封顶。\n\n"
            % (P["off_n_success"], P["asr_n_success"],
               P["asr_n_success"] - P["off_n_success"],
               sp["B1"]["off"], sp["B1"]["asr"],
               sp["B2"]["off"], sp["B2"]["asr"],
               S["pooled_off"], S["pooled_asr"],
               P["mcnemar_exact_p"], v["n_clauses_pass"],
               never_off, never_asr))
        cap_line_status = (
            "\n**必须随结果一起读的封顶**：主判据 +%d，但 `official_success` `%d→%d`、"
            "两池同时退化 → **`%s`**。这**只能**解释为判据 / 终止边界对齐，"
            "**绝不能**写成 PushT 任务能力提升，也不得用于上调可部署 `75%%` 或任何 Tier；"
            "C3 亦未通过（McNemar `p=%.6f`）。描述性失败构成从「从未到达 0.90」`%d→%d`，"
            "说明机制确实生效，但不能 rescue 主终点。\n"
            % (P["asr_n_success"] - P["off_n_success"],
               S["pooled_off"], S["pooled_asr"], v["verdict"],
               P["mcnemar_exact_p"], never_off, never_asr))
        cap_line_readme = (
            "**指标博弈硬封顶已触发**：合并 `+%d` 只代表项目判据的 5 步保持被满足得更多，"
            "环境 `official_success` 反而 `%d→%d`（两池同时退化），所以裁决是 `%s`，"
            "**只能**写成判据/终止边界对齐，**绝不能**写成任务能力提升、不得上调 `75%%` 或任何 Tier；"
            "C3 也未过（McNemar `p=%.6f`）。"
            % (P["asr_n_success"] - P["off_n_success"],
               S["pooled_off"], S["pooled_asr"], v["verdict"],
               P["mcnemar_exact_p"]))
    else:
        cap_block = ""
        cap_line_status = ""
        cap_line_readme = "指标博弈硬封顶未触发。"

    section = f"""## 10.34 v3.35 ASR：第十三类机制——改变候选动作库本身

### 10.34.1 先测量再动手：零 episode 失败主导模式归因

前十二类机制（v3.22–v3.34）连续落在边界 / 负面结果后，本轮没有再加第十三个推理时模块，
而是先用 `204_pusht_failure_attrib.py` 在**零 episode** 条件下读取四个已经冻结的 v3.34 盲测 JSON，
直接问「失败到底发生在哪一步」。证书 `06_pusht/v335_failure_attribution.json` 给出：

| 量（冻结 OFF_110 合并 80 seed，失败 {off['n_failure']} 个） | 数值 |
| --- | --- |
| 从未到达 `reward >= 0.90` 的失败 | **{off['failure_never_reached_090']}/{off['n_failure']}** |
| 到达 0.90 但仍失败的（停留 / 终止边界切片） | {off['failure_reached_090_but_failed']}/{off['n_failure']} |
| 落在「差一点」区间 `[0.85, 0.90)` 的失败 | **{off['failure_in_nearmiss_085_090']}/{off['n_failure']}** |
| 失败 episode 平均步数 / 跑满 300 步 | {off['failure_mean_steps']} / {off['failure_full_horizon']}/{off['n_failure']} |
| 最后 40 步的最高 reward（均值） | **{off['failure_mean_max_reward_last40']}** |
| 相对自身 episode 峰值的晚期回退 | {off['failure_mean_late_regression']} |
| 失败 episode 平均规划次数 / stall escape 次数 | {off['failure_mean_n_plans']} / {off['failure_mean_n_escapes']} |
| 随机 16 维 CEM polish 赢得规划的比例（全体 / 失败） | **{round(100 * off['polish_win_rate_all'], 1)}% / {round(100 * off['polish_win_rate_failures'], 1)}%** |

两个结构性事实：

1. **存在可达性缺口，不是精度缺口。** 失败分布是双峰的：要么进带并 park 成功，要么远远卡在 0.85 以下；
   `[0.85,0.90)` 区间**一个失败都没有**。因此「把物体推得更准一点」这类机制在结构上无事可做。
2. **晚期是停滞极限环，不是终止过冲。** 失败 episode 全部跑满 300 步，最后 40 步的最高 reward 只有
   `{off['failure_mean_max_reward_last40']}`，远低于其自身峰值；约 20 次规划、2–3 次 stall escape 反复无效。
3. **最关键的证据**：随机高斯微扰在 **{round(100 * off['polish_win_rate_all'], 1)}%** 的规划里赢过整个
   精选候选库（`demo_candidates_plus` + `contact_primitives` + `rotation_primitives`）。
   说明固定、单尺度的原语库与任务严重不匹配，规划器实际是在靠随机搜索兜底。

### 10.34.2 换掉的承重变量：候选动作库，而不是打分方式

`scripts/110_pusht_lbx.py` 的候选只来自三族固定原语，且几何原语全是
`[p1]×6 + [p2]×10 + [p2]×...` 的**两段式定长行程**：靠近半径 `R ∈ (60,110)`、行程长度固定，
与当前剩余误差、当前 reward 完全解耦。v3.22–v3.34 依次改过加机制 / 剪枝 / 规划深度 /
预算调度 / 第二层覆盖度 / 感知精度 / 感知门控 / 感知表示 / 重规划触发 / 判据编译约束 /
内部世界模型保真度，**但每次打分的都是同一批候选**。任何重打分、重加权、重投影都无法选出库里不存在的动作。

因此 v3.35 的承重变量是**候选集合的生成（action library resolution）**，这是十三轮里第一次动它。

> **[v3.35 范围更正]** 就地界定 §10.31.8 / §10.32.8 / §10.33.8 与 `FINAL_STATUS` 第 10–12 节的**因果优先级**：
> v3.32（终局保持稳定性）、v3.33（终止边界冲突）、v3.34（rollout 保真度）测到的效应都是真实的，
> 但只覆盖失败总体里 `{off['failure_reached_090_but_failed']}/{off['n_failure']}` 那一小片；
> 主导的 `{off['failure_never_reached_090']}/{off['n_failure']}` 个失败从未到达 0.90，
> 上述机制在结构上无法触及。**这是范围 / 优先级更正，不是对任何历史测量的证伪**：
> v3.32–v3.34 的全部数字、四条准则、Tier、预注册、审计与归档文件**一字未改**，
> 与 v3.33 更正 v3.32、v3.34 更正 v3.33 的方式一致。

### 10.34.3 机制 ASR：有界两阶段、由粗到细的行程尺度阶梯

`205_make_asr_runner.py` 从逐字冻结的 `110`（sha `{der['frozen_sha256'][:8]}…`）做
**{der['n_substitutions']} 处精确字符串替换**派生 `205_pusht_asr.py`（sha `{der['derived_sha256'][:8]}…`）。
机制只加一个此前不存在的候选维度 —— **推进行程的尺度**：

- 变换是关于**首个路径点（approach point）**的位似：`p' = clip(p1 + λ (p - p1), 0, 512)`。
  接近点 `p1` 固定不动，所以推进器仍从 T 的同一侧接近、**不会被瞬移进方块内部**，只有 `p1→p2` 行程被缩短 / 拉长。
- 有界两阶段：阶段 1 **逐字照旧**给冻结库打分；阶段 2 只把阶段 1 得分最高的 `topk = 6` 个**几何**候选
  （`j is None`，绝不改 demo 检索族）按剂量阶梯生成尺度变体，再合并重排。每次规划最多增加 6 或 18 次 rollout。
- 三档剂量：`fine`（只加 `λ = 0.45` 轻推）、`ladder`（`λ ∈ {{0.45, 0.70, 1.30}}` 全阶梯）、
  `adapt`（**只用可观测标量 reward** `c_now` 选一个 λ：`>= 0.80 → 0.45`、`>= 0.55 → 0.70`、否则 `→ 1.30`，
  即随进度由粗到细）。`--asr-mode off` 完全跳过阶段 2，控制路径逐字不变。
- 零训练、无离线学习参数、不读特权状态、无新观测通道（只用冻结 `110` 本已消费的视觉位姿 `st` 与标量 reward）、
  不用 reward 作训练标签、评测判据与评测器不变。

### 10.34.4 零 episode 位一致与机制激活证书

`v335_bit_identity.json`：冻结 `110` 与 `205 --asr-mode off` 在 8 个永久排除种子上逐 episode 全字段一致
（含整条 `cov_curve`），`BIT_IDENTITY {bit['BIT_IDENTITY']}`、`n_mismatch {bit['n_mismatch']}`、
`max_coverage_diff {bit['max_coverage_diff']}`。
`v335_activation.json`：三档在定标种子上分别额外打分
`{act['modes']['fine']['total_extra_scored']}` / `{act['modes']['ladder']['total_extra_scored']}` /
`{act['modes']['adapt']['total_extra_scored']}` 个新候选，三档平均最大 reward 互不相同
（`{act['mean_max_reward_by_mode']['fine']}` / `{act['mean_max_reward_by_mode']['ladder']}` /
`{act['mean_max_reward_by_mode']['adapt']}`）。这专门规避了 v3.33「选中臂 0 次投影」那种实现级空白对照。

### 10.34.5 两阶段前瞻预注册

`207` 于 `{spec['frozen_at']}` 冻结 `v335_asr_preregistration.json`
（内容自证 sha `{spec['spec_sha256'][:16]}…`），`prior_v335_evaluation_results = 0`。
**解析式**种子新颖性：扫描 {spec['seed_novelty']['n_files_scanned']} 个文件、重建
{spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明环境 seed，
与 {spec['seed_novelty']['n_new_seeds']} 个新 seed 交集为空 `[]`（排除本轮 declarer）。
定标 / 自检 `52000..52007` 永久排除；Stage-1 DEV `53000..53039 / 54000..54039`；
Stage-2 盲测 `55000..55039 / 56000..56039`，**只测一次**。
C1–C4、DEV 无合格臂时的 TIER-3 硬封顶、`official_success` 强制安全终点与
`TIER-3 METRIC ARTIFACT ONLY` 指标博弈封顶、强制发布负面结果、禁止 outcome peeking /
optional stopping / 看到激活计数后改选臂规则，全部事前写死。

### 10.34.6 Stage-1 DEV 与唯一一次预注册盲测

DEV 8 路 × 40 seed 真实运行，按冻结 `net = ΔD1 + ΔD2` 规则选**一个**臂：

| 臂 | net | D1 / D2 成功 | 额外打分候选数 | 被选中次数 |
| --- | --- | --- | --- | --- |
{dev_lines}

选中 **`{sel['chosen_arm']}`**（`{sel['chosen_mode']}`），`no_nondegrading_arm = {sel['no_nondegrading_arm']}`。

盲测 80 个全新配对 seed 只测一次：BLIND-1 `OFF {B['B1_OFF']['n_success']}/40 → ASR {B['B1_ASR']['n_success']}/40`，
BLIND-2 `OFF {B['B2_OFF']['n_success']}/40 → ASR {B['B2_ASR']['n_success']}/40`，
合并 **`OFF {P['off_n_success']}/80 → ASR {P['asr_n_success']}/80`**（Δ = `{P['delta']:+.4f}`）。
gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`；
McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`；
分层配对 bootstrap（B=10000, seed=20261107）95% CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`；
Wilson：OFF `{P['off_wilson95']}`、ASR `{P['asr_wilson95']}`。

| 准则 | 判定 | 事前规则 |
| --- | --- | --- |
{clause_lines}

**事前裁决：`{v['verdict']}`（{v['n_clauses_pass']}/4）。** 逐字发布，不回捞、不追加种子、不改规则。
DEV 结果**永不并入主效应估计**。
{cap_block}
### 10.34.7 强制安全终点、描述性终点与机制是否真的生效

官方成功率（环境自己的 `is_success`）：OFF `{S['pooled_off']}` → ASR `{S['pooled_asr']}`，
退化池 `{S['degraded_pools']}`，指标博弈硬封顶 `{v['metric_artifact_cap_active']}`。
该终点描述性，**永远不能 rescue 一个失败的主终点，只能给正面结果封顶**。

盲测机制激活：B1 额外打分 `{ME['blind']['B1']['n_extra_scored_total']}` 次、选中
`{ME['blind']['B1']['n_wins_total']}` 次；B2 `{ME['blind']['B2']['n_extra_scored_total']}` /
`{ME['blind']['B2']['n_wins_total']}` 次，`activation_is_real = {ME['activation_is_real']}`。
因此本轮结果**不能**被解释为实现级空白对照，而是对「候选库尺度是否是承重变量」这一假设本身的证据。

描述性次要终点（平均最大 reward）：B1 OFF `{v['secondary_endpoint']['off_B1']}` → ASR `{v['secondary_endpoint']['asr_B1']}`，
B2 OFF `{v['secondary_endpoint']['off_B2']}` → ASR `{v['secondary_endpoint']['asr_B2']}`。
描述性机制终点（失败构成）见 `v335_asr_verdict.json` 的 `failure_composition_shift`：
检验拓宽候选库尺度是否真的把失败从「从未到达 0.90」这一主导类别里挪走。
两者都 `CANNOT rescue a failed primary endpoint`、不改任何 Tier 或准则。

外部复测：OFF 在 80 个全新 seed 上 `{P['off_rate']:.4f}`，Wilson `{P['off_wilson95']}`，
与 v3.28 合并 `45/60 = 75%` 互证；明确**不是方法比较、不是调参、不改任何 Tier**。

### 10.34.8 不变项、协议披露与合规边界

- 第七组唯一确认集 `LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`、McNemar `p=0.012939`、4/4、**Tier 1** 一字未改；
  教师 `18/20 = 90%` 仍只作上界；v3.28 合并 `45/60 = 75%`、v3.29 `BOUNDARY (1/4)`、
  v3.30/31/32 `NEGATIVE (0/4)`、v3.33 `BOUNDARY (1/4)`、v3.34 `NEGATIVE (0/4)` 全部不变。
- **又一次前瞻新块协议扩展**（v3.28 CPE / v3.29 TSA / v3.30 AGP / v3.31 PPRS / v3.32 TIP /
  v3.33 JCAP / v3.34 RFC 之后）：v3.21 曾声明不再新建确认块，每次扩展均在预注册与报告逐字披露；
  唯一第七组确认结果**从未重开**。
- **范围更正而非数字改动**：§10.34.2 就地界定 v3.32–v3.34 的因果优先级，历史文件一字未动。
- 冻结前共 {spec['calibration_episodes_before_freeze']} 个定标 episode（位一致 8 + 8、三档自检 6），
  全部在永久排除种子 `52000..52007` 上，**不是评估数据、没有产生选臂或调参决策**；
  归因、位一致、激活三个脚本自身 0 episode。
- **指标可比性警告**：公开 PushT 数字（LeRobot DP `63.8%`、arXiv:2608.18227 视觉版 `97.2%`）用
  「单帧最大覆盖度 ≥ 0.95、无 5 步保持」判据，与本项目不可直接比较；§10.31.2 列出的公开工作只作方法学依据。
- 没有用确认集 seed 调参，没有 outcome peeking / optional stopping，没有放宽阈值、改指标或改评测器；
  冻结 `110` 全程未被修改。

### 10.34.9 可复现文件清单

`scripts/204_pusht_failure_attrib.py`（零 episode 归因）· `scripts/205_make_asr_runner.py` /
`205_pusht_asr.py`（派生与 runner）· `scripts/206_pusht_asr_activation.py`（位一致 + 激活）·
`scripts/207_write_v335_spec.py`（预注册）· `scripts/run_v335_dev.sh`（8 路 DEV）·
`scripts/208_pusht_asr_dev_select.py`（零 episode 选臂）· `scripts/run_v335_blind.sh`（唯一盲测）·
`scripts/209_pusht_asr_verdict.py`（零 episode 裁决）· `scripts/210_pusht_asr_figure.py`（300 DPI 图）·
`scripts/211_finalize_v335.py` · `scripts/212_v335_audit.py` · `scripts/213_extend_archive_v335.py` ·
`06_pusht/v335_*.json` · `logs/v335_*` · `05_report/fig_v3_v335_asr.png` · `05_report/ppt_asr.png`。

"""

    # ---- report ----------------------------------------------------------
    t = read(REPORT)
    if "## 10.34 v3.35 ASR" not in t:
        anchor = "## 11. 局限"
        assert anchor in t
        t = t.replace(anchor, section + anchor, 1)
    t = t.replace("§10.18–§10.33 为准", "§10.18–§10.34 为准")
    t = t.replace("§10.18–§10.33 的负面结果", "§10.18–§10.34 的负面结果")
    corr = (
        "> **[v3.35 范围更正]** 本节及 §10.31.8 / §10.32.8 的因果结论覆盖的是失败总体中\n"
        "> 到达 `reward >= 0.90` 的那一小片（冻结 v3.34 OFF 盲测为 %d/%d）。\n"
        "> v3.35 零 episode 归因显示主导的 %d/%d 个失败**从未到达 0.90**，且 `[0.85,0.90)` 区间为 0，\n"
        "> 随机 CEM polish 赢得 %.1f%% 的规划 —— 瓶颈在候选动作库的尺度，而非打分或终局边界。\n"
        "> 这是**范围 / 优先级更正，不是证伪**：v3.32–v3.34 的数字、准则、Tier 与全部冻结文件**一字未改**。\n"
        "> 详见 §10.34.1 / §10.34.2。\n\n"
        % (off["failure_reached_090_but_failed"], off["n_failure"],
           off["failure_never_reached_090"], off["n_failure"],
           100.0 * off["polish_win_rate_all"]))
    if "[v3.35 范围更正]" not in t:
        a2 = "### 10.33.8 不变项、协议披露与合规边界"
        assert a2 in t
        t = t.replace(a2, corr + a2, 1)
    refs_anchor = "  - 统计方法：Wilson (1927)"
    if "候选动作库尺度（v3.35" not in t:
        ref = (
            "  - **候选动作库尺度（v3.35 零 episode 归因）**：冻结 "
            "`scripts/110_pusht_lbx.py` 的 `contact_primitives` / "
            "`rotation_primitives` / `demo_candidates_plus` 三族与 "
            "`scripts/86_pusht_bcp.py`、`scripts/91_pusht_bcp_plus.py` 的定长行程原语；"
            "`06_pusht/v335_failure_attribution.json` 记录冻结盲测的失败主导模式。"
            "详见 §10.34.1。\n")
        assert refs_anchor in t
        t = t.replace(refs_anchor, ref + refs_anchor, 1)
    write(REPORT, t)
    print("report section 10.34 + in-place scope correction + refs OK",
          len(t.encode("utf-8")), "B")

    # ---- status ----------------------------------------------------------
    t = read(STATUS)
    if "## 13. v3.35 ASR" not in t:
        t += f"""
## 13. v3.35 ASR：第十三类机制——候选动作库尺度（含对 v3.32–v3.34 因果优先级的范围更正）

| 项 | 值 |
| --- | --- |
| 承重变量 | **候选动作集合本身**（生成 / 行程尺度分辨率），v3.22–v3.34 从未干预 |
| 零 episode 归因 | 冻结 OFF 盲测 {off['n_failure']} 个失败：{off['failure_never_reached_090']} 个从未到达 0.90、近失区间 `{off['failure_in_nearmiss_085_090']}` 个、晚 40 步最高 reward `{off['failure_mean_max_reward_last40']}`、随机 polish 胜率 `{round(100 * off['polish_win_rate_all'], 1)}%` |
| 范围更正 | v3.32–v3.34 只覆盖 `{off['failure_reached_090_but_failed']}/{off['n_failure']}` 那片；**数字/准则/Tier/文件一字未改** |
| 机制 | 关于首路径点的位似 `p1 + λ(p-p1)`，`topk=6` 两阶段由粗到细；三档 `fine / ladder / adapt`，λ ∈ {{0.45, 0.70, 1.30}} |
| 派生 | `205` 从冻结 `110` 做 {der['n_substitutions']} 处精确替换；`mode=off` 位一致 8/8（含整条 `cov_curve`），`mismatch 0` |
| 激活 | 三档定标分别额外打分 {act['modes']['fine']['total_extra_scored']} / {act['modes']['ladder']['total_extra_scored']} / {act['modes']['adapt']['total_extra_scored']} 个候选，结果互异，**不是空白对照** |
| 预注册 | 内容自证 sha `{spec['spec_sha256'][:16]}…`，`prior_v335_evaluation_results = 0`；{spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明 seed ∩ {spec['seed_novelty']['n_new_seeds']} 个新 seed = `[]` |
| DEV 选中 | `{sel['chosen_arm']}`（`{sel['chosen_mode']}`），`no_nondegrading_arm = {sel['no_nondegrading_arm']}` |
| 盲测 BLIND-1 | OFF {B['B1_OFF']['n_success']}/40 → ASR {B['B1_ASR']['n_success']}/40 |
| 盲测 BLIND-2 | OFF {B['B2_OFF']['n_success']}/40 → ASR {B['B2_ASR']['n_success']}/40 |
| 合并 80 配对 | OFF {P['off_n_success']}/80 → ASR {P['asr_n_success']}/80，Δ = `{P['delta']:+.4f}` |
| McNemar 精确双侧 | p = {P['mcnemar_exact_p']:.6f} |
| 分层配对 bootstrap | 95% CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}] |
| 四条硬准则 | **{v['n_clauses_pass']}/4**，DEV 硬封顶 `{v['dev_hard_cap']}` |
| 官方成功率护栏 | OFF {S['pooled_off']} → ASR {S['pooled_asr']}，退化池 `{S['degraded_pools']}`，指标博弈封顶 `{v['metric_artifact_cap_active']}` |
| **不可越过的解释边界** | **`{v['verdict']}`：+{P['asr_n_success'] - P['off_n_success']} 只是判据 / 终止边界对齐，不是 PushT 能力增益；不得上调 `75%` 或任何 Tier** |
| 盲测机制激活 | 额外打分 B1 {ME['blind']['B1']['n_extra_scored_total']} / B2 {ME['blind']['B2']['n_extra_scored_total']} 次，选中 {ME['blind']['B1']['n_wins_total']} / {ME['blind']['B2']['n_wins_total']} 次 |
| 裁决 | **`{v['verdict']}`** |
| 外部复测（OFF，描述性） | `{P['off_rate']:.4f}`，Wilson `{P['off_wilson95']}` |

{cap_line_status}
事前裁决：**{v['verdict']}**（{v['n_clauses_pass']}/4）。本轮最大的贡献不是一个可报告的能力提分，
而是**第一次用零 episode 归因把研究目标从「打分 / 感知 / 终局边界」纠正到「候选动作库」**，
并首次真正改了这个承重变量；事前冻结的安全终点则在主判据大幅上升时，及时把它挡在了「能力增益」之外。
v3.32–v3.34 的数字、准则、Tier 与全部归档文件一字未动，报告里就地加 `[v3.35 范围更正]`。
`official_success` 强制安全终点与 DEV 硬封顶沿用；盲测机制确实激活，因此结果是对假设本身的证据而非实现空白。
第七组 `17/20 vs 7/20`、Tier 1、v3.28 `45/60`、v3.29–v3.34 结论全部不变。
前瞻新块协议偏离、定标范围与逐字披露见报告 §10.34.8。

"""
        write(STATUS, t)
        print("FINAL_STATUS section 13 OK")

    # ---- README ----------------------------------------------------------
    t = read(README)
    if "- v3.35 新增" not in t:
        t += f"""- v3.35 新增：**ASR 候选动作库尺度阶梯（第十三类机制）**。先用 `204` 做零 episode 失败主导模式归因，
  从四个冻结 v3.34 盲测 JSON 测到 {off['failure_never_reached_090']}/{off['n_failure']} 个失败**从未到达 0.90**、
  `[0.85,0.90)` 近失区间 **0 个**、晚 40 步最高 reward `{off['failure_mean_max_reward_last40']}`、
  随机 CEM polish 赢得 **{round(100 * off['polish_win_rate_all'], 1)}%** 的规划 —— 据此把 v3.32–v3.34 的因果结论
  **就地界定范围/优先级**（数字、准则、Tier、文件一字未改，报告加 `[v3.35 范围更正]`），
  并把研究目标第一次转向**候选动作库本身**。`205` 从冻结 `110` 做 {der['n_substitutions']} 处精确替换派生三档
  `fine/ladder/adapt`：关于首路径点的位似缩放推进行程，`topk=6` 有界两阶段由粗到细，
  零训练 / 无特权状态 / 无新观测通道；`206` 零 episode 位一致 8/8 + 三档真实激活证书；
  `207` 两阶段前瞻预注册（`prior_v335_evaluation_results = 0`、解析式 seed novelty 交集 `[]`、
  沿用 `official_success` 强制安全终点）；`scripts/run_v335_dev.sh` 8 路 DEV · `208` 零 episode 选臂 ·
  `scripts/run_v335_blind.sh` 80 全新配对盲测 · `209` 零 episode 裁决 · `210` 300 DPI 图
  `fig_v3_v335_asr.png` / `ppt_asr.png` · `211` 报告 §10.34 与状态第 13 节 · `212` 合规审计 · `213` 归档扩展。
  裁决 **`{v['verdict']}`**（{v['n_clauses_pass']}/4）；盲测 OFF {P['off_n_success']}/80 → ASR {P['asr_n_success']}/80，
  机制确实激活（额外打分 B1/B2 {ME['blind']['B1']['n_extra_scored_total']}/{ME['blind']['B2']['n_extra_scored_total']} 次），
  不是空白对照。{cap_line_readme}
  主盲测 `17/20 vs 7/20`、4/4、Tier 1、v3.28 `45/60 = 75%` 与全部历史 Tier **一个数都没改**，
  本轮也**不**把封顶结果并入可部署效果估计。
"""
        write(README, t)
        print("README v3.35 OK")

    # ---- audit constant --------------------------------------------------
    t = read(AUDIT)
    t = t.replace("EXPECTED_SLIDES = 45", "EXPECTED_SLIDES = 46")
    write(AUDIT, t)
    print("118 EXPECTED_SLIDES = 46")

    # ---- archive docstring / PAT ----------------------------------------
    t = read(ARCH_R)
    t = t.replace("CPE/TSA/AGP/PPRS/TIP/JCAP/RFC)",
                  "CPE/TSA/AGP/PPRS/TIP/JCAP/RFC/ASR)")
    t = t.replace("the 45-page deck", "the 46-page deck")
    if '"logs/v335_' not in t:
        pa = '"logs/v334_*.log", "logs/v334_*.txt",'
        assert pa in t, "v334 log PATS anchor missing"
        t = t.replace(pa, pa + '\n    "logs/v335_*.log", '
                      '"logs/v335_*.txt",', 1)
    write(ARCH_R, t)
    shutil.copyfile(ARCH_R, ARCH_S)
    print("archive docstring + PAT OK (root == scripts)")


if __name__ == "__main__":
    main()
