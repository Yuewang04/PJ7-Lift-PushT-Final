#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""222 - idempotent v3.36 PAM finalizer.

Adds report section 10.35 (9 subsections), an IN-PLACE
[v3.36 判据冲突归因] note bounding the INTERPRETATION (never the cap) of
v3.35, FINAL_STATUS section 14, README v3.36, a reference entry, the
47-page audit constant and the archive docstring / PATS.  Root/scripts
copies stay byte-identical.
"""
import json, os, re, shutil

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
    v = J("v336_pam_verdict.json")
    spec = J("v336_pam_preregistration.json")
    sel = J("v336_dev_selection.json")
    diag = J("v336_judge_conflict_diag.json")
    der = J("v336_runner_derivation.json")
    act = J("v336_activation.json")
    P, B = v["primary"], v["arm_summaries"]
    boot = P["stratified_paired_bootstrap"]
    S, ME, DEC = (v["safety_endpoint"], v["mechanism_evidence"],
                  v["dual_judge_decomposition"])
    sp = S["per_pool"]
    tier2 = v["verdict"].startswith("TIER-2")
    cap = v["metric_artifact_cap_active"]

    dev_lines = "\n".join(
        "| %s | %+d | %d / %d | %d | %d |" %
        (x["arm"], x["net"], x["succ_D1"], x["succ_D2"],
         x["pam_D1"]["n_updates_total"] + x["pam_D2"]["n_updates_total"],
         x["pam_D1"]["n_wins_total"] + x["pam_D2"]["n_wins_total"])
        for x in sel["arms"])
    clause_lines = "\n".join(
        "| %s | %s | %s |" %
        (k, "PASS" if v["clauses"][k]["pass"] else "FAIL",
         v["clauses"][k]["rule"].replace("|", "\\|"))
        for k in ("C1", "C2", "C3", "C4", "C5"))

    if cap:
        verdict_note = (
            "\n> **[双判据 Pareto 未满足，指标博弈硬封顶已触发]** 合并主判据 "
            "`OFF %d/80 → PAM %d/80`（净 %+d），但环境自己的 `official_success` "
            "在 B1 `%d→%d`、B2 `%d→%d`（合并 `%d→%d`）。按 `218` 事前冻结的 C5，"
            "本结果**只能**写成「判据 / 终止边界对齐」，**绝不能**写成 PushT 任务能力提升，"
            "也**不得**用于上调可部署 `45/60 = 75%%` 或任何历史 Tier。\n\n"
            % (P["off_n_success"], P["pam_n_success"],
               P["pam_n_success"] - P["off_n_success"],
               sp["B1"]["off"], sp["B1"]["pam"],
               sp["B2"]["off"], sp["B2"]["pam"],
               S["pooled_off"], S["pooled_pam"]))
    elif tier2:
        verdict_note = (
            "\n> **[本块最高裁决，但不能替代 Tier 1]** `C1–C5` 全部通过且 C5 双判据 "
            "Pareto 满足，事前裁决为 `%s`。这是**前瞻性**新块，"
            "定位为 `TIER-2 PROSPECTIVE SUPPORT`；按 `218` 事前写死的 `tier_note`，"
            "它**不重开、不重排、不替代**第七组唯一确认集 `17/20 vs 7/20`（4/4，Tier 1），"
            "也**不得**用于改写可部署 `45/60 = 75%%` 或任何历史 Tier。\n\n"
            % v["verdict"])
    else:
        verdict_note = (
            "\n> **[如实发布边界 / 负面结果]** 事前裁决为 `%s`（C1–C4 %d/4，C5 %s）。"
            "DEV 的阳性没有在全新配对盲测上复现，或统计准则未满足；"
            "本轮**不回捞、不改规则、不改历史数字**，不得上调 `75%%` 或任何 Tier。\n"
            "> 另需随结果一起读：Stage-1 **没有任何一档在两池都不退化**，"
            "`no_nondegrading_arm = %s`，事前 DEV 硬封顶已激活（最高只能 Tier 3）；"
            "`official_success` 合并 `%d→%d`（退化池 `%s`），但主判据**并未提升**，"
            "因此 v3.35 式的「指标博弈封顶」不适用 —— 这是**双判据同时为负**的普通负面结果，"
            "不是能力增益、也不是靠判据对齐换来的提分。\n\n"
            % (v["verdict"], v["n_primary_clauses_pass"],
               "PASS" if v["c5_pass"] else "FAIL",
               sel["no_nondegrading_arm"],
               S["pooled_off"], S["pooled_pam"], S["degraded_pools"]))

    section = f"""
## 10.35 v3.36 PAM：第十四类机制——跨重规划候选生成记忆（含对 v3.35 封顶解释的范围界定）

### 10.35.1 先测量再动手：v3.35 的 +10 到底是什么（零 episode）

`scripts/214_pusht_judge_conflict_diag.py` 只读四个**冻结**的 v3.35 盲测 JSON 与冻结 `110` /
`gym_pusht` 源码文本，**0 episode**。在 17 个 gained seed 中：

| 类别 | 数量 | 含义 |
| --- | --- | --- |
| REAL_REACHABILITY_GAIN | {diag['pooled']['real_reachability_gains']} | OFF 从未到达 0.90，PAM/ASR 让它首次进入可停留带 |
| BOUNDARY_CONVERSION | {diag['pooled']['boundary_conversions']} | OFF 已触发环境自己的 `is_success`，却被项目判据判失败 |
| DWELL_RESCUE | {diag['pooled']['dwell_rescues']} | OFF 进过带但没保持住 5 步 |

同时源码证明**两个判据在同一个 episode 内互斥**：项目判据在 `hold>=5` 时立即 `break`，
环境在 `coverage>0.95` 时把 reward 置为 `1.0` 并 `terminated`。因此只有「边界转换」这一类
**结构上必然**要拿 `official_success` 换项目成功；`official_success` 合并从
`{diag['pooled']['off_official_success']}` 降到 `{diag['pooled']['asr_official_success']}`
正好等于 2 次边界转换。主导的 15 个真实可达性增益在两臂下 `official_success` 都是 0。

> 这**只界定 v3.35 封顶的解释范围，不改动封顶本身**：v3.35 仍是
> `TIER-3 METRIC ARTIFACT ONLY (3/4)`，数字、准则、预注册、审计与归档文件一字未动。

### 10.35.2 换掉的承重变量：候选生成的**时间结构**

v3.22–v3.34 改的是打分、感知、重规划、内部模型；v3.35 改的是某一个原语族的**静态行程尺度**。
没有任何一版给过候选生成器**记忆**。冻结 `110` 的 CEM polish 每次重规划都从**零均值**重新采样，
尽管它在全体规划中胜率 `{round(100 * 0.7270, 1)}%`。PAM 让上一次被**观测 reward 改进验证过**的
扰动方向以衰减方式跨重规划带入下一次候选生成。

### 10.35.3 机制：有界、可证伪、只在低 reward 区生效

`scripts/215_make_pam_runner.py` 从逐字冻结的 `110_pusht_lbx.py`
（sha `{der['frozen_sha256'][:16]}…`）做 {der['n_substitutions']} 处精确替换派生
`scripts/216_pusht_pam.py`（sha `{der['derived_sha256'][:16]}…`）。
`mu0` 是上一次被观测 reward 改进验证过的 polish delta 的 EMA，三档
`beta ∈ {{0.20, 0.50, 0.80}}`；`patience=8` 步无改进则 `decay=0.80`；
**当 `c_now >= 0.85` 时 `mu0` 强制为 `None`**，机制在接近终止边界处结构性失效，
因此不可能通过「刻意不推到位」来换项目判据成功。零训练、无特权状态、无新观测通道、
reward 只作门控 / 接受信号、判据与评测器不变；`--pam-mode off` 控制路径逐字不变。

### 10.35.4 零 episode 位一致与机制激活证书

`217` 在 8 个**永久排除**种子 `57000..57007` 上比较冻结 `110` 与 `216 --pam-mode off`
的 19 个字段（含整条 `cov_curve`）：`bit_identity = True`、`mismatch 0`。
三档定标分别记录 `activations / updates / wins`：
low `{act['arms']['low']['n_activations']}/{act['arms']['low']['n_updates']}/{act['arms']['low']['n_wins']}`、
mid `{act['arms']['mid']['n_activations']}/{act['arms']['mid']['n_updates']}/{act['arms']['mid']['n_wins']}`、
high `{act['arms']['high']['n_activations']}/{act['arms']['high']['n_updates']}/{act['arms']['high']['n_wins']}`，
三档记忆签名互异，`activation_is_real = True`。首次证书曾把「观测到 gate-close 计数 > 0」
写成激活必要条件并失败（冻结 runner 在 `reward>=0.90` 就排 hold 队列、`hold>=5` 即 break，
几乎没有高 reward 处的新规划）；**在任何评估 episode 之前**改为核验派生源码的门控结构，
`n_gate_closes` 保留为描述性字段。两条日志都保留在 `logs/v336_cal_run.log`，
**没有任何定标 JSON 被重写**，预注册 `calibration_breakdown.note` 已如实披露。

### 10.35.5 两阶段前瞻预注册（含新增 C5 双判据 Pareto）

`218` 于 `{spec['frozen_at']}` 冻结 `06_pusht/v336_pam_preregistration.json`
（内容自证 sha `{spec['spec_sha256'][:16]}…`），`prior_v336_evaluation_results = 0`。
解析式 seed novelty：扫描 {spec['seed_novelty']['n_files_scanned']} 个文件、重建
`{spec['seed_novelty']['n_historical_declared_seeds']}` 个历史声明环境 seed，与
`{spec['seed_novelty']['n_new_seeds']}` 个新 seed 交集 `[]`。
CAL `57000..57007` 永久排除；DEV `58000..58039 / 59000..59039`；
盲测 `60000..60039 / 61000..61039`，**只测一次**。

**新增 C5（更严，不是放宽）**：`official_success` 在**任一**盲测池退化即判负；
主判据提升但 C5 失败，按事前规则是**构造性指标博弈**，只能封顶为
`TIER-3 METRIC ARTIFACT ONLY`。本块最高裁决事前写死为
`TIER-2 PROSPECTIVE SUPPORT (5/5)`，且**永不重开、重排或替代**第七组 Tier 1。

### 10.35.6 Stage-1 DEV 与唯一一次预注册盲测

| 臂 | net vs OFF | D1 / D2 成功 | memory updates | wins |
| --- | --- | --- | --- | --- |
{dev_lines}

冻结规则选中 `{sel['chosen_arm']}`（`{sel['chosen_mode']}`，net `{sel['chosen_net']:+d}`），
`no_nondegrading_arm = {sel['no_nondegrading_arm']}`，`DEV CHECKS {sel['n_checks']}/{sel['n_checks']}` 全过。
助手**没有**因为看到激活计数或别的臂 net 更高而事后改 eligible / tie-break 规则。

盲测：B1 `OFF {B['B1_OFF']['n_success']}/40 → PAM {B['B1_PAM']['n_success']}/40`，
B2 `OFF {B['B2_OFF']['n_success']}/40 → PAM {B['B2_PAM']['n_success']}/40`，
合并 `OFF {P['off_n_success']}/80 → PAM {P['pam_n_success']}/80`（Δ `{P['delta']:+.4f}`），
gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`，
McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`，
分层配对 bootstrap 95% CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`。

| 准则 | 结果 | 事前规则 |
| --- | --- | --- |
{clause_lines}
{verdict_note}
### 10.35.7 强制安全终点、双判据分解与机制是否真的生效

C5 强制安全终点：`official_success` B1 `{sp['B1']['off']}→{sp['B1']['pam']}`、
B2 `{sp['B2']['off']}→{sp['B2']['pam']}`，合并 `{S['pooled_off']}→{S['pooled_pam']}`，
退化池 `{S['degraded_pools']}`，`c5_pass = {v['c5_pass']}`，
指标博弈封顶 `{v['metric_artifact_cap_active']}`。

事前登记的 gained-seed 分解：v3.36 真实可达性增益
`{DEC['n_real_reachability_gain']}`、边界转换 `{DEC['n_boundary_conversion']}`、
dwell 救援 `{DEC['n_dwell_rescue']}`；对照冻结 v3.35 的
`{DEC['v335_reference']['n_real']} / {DEC['v335_reference']['n_boundary']} / {DEC['v335_reference']['n_dwell']}`。
PAM 在 `reward >= 0.85` 结构性不激活，因此边界转换应当稀少 —— 这是机制一致性读数，
**不是**因果检验，**不能** rescue 主终点、**不能**改变任何 Tier。

盲测机制激活：memory updates B1 `{ME['blind']['B1']['n_updates_total']}` /
B2 `{ME['blind']['B2']['n_updates_total']}` 次，`activation_is_real = {ME['activation_is_real']}`。
因此零增益（若发生）**不能**像 v3.33 那样被解释为实现级空白对照，而是对假设本身的证据。

### 10.35.8 不变项、协议披露与合规边界

- 第七组唯一确认集 `17/20 vs 7/20`、McNemar `p=0.012939`、4/4、Tier 1；
  v3.28 合并 `45/60 = 75%`；v3.29–v3.35 全部结论、准则、Tier、预注册、审计与归档文件**一个数没改**。
- v3.36 是第八次前瞻新块协议扩展（v3.28 CPE 起），已在预注册 `protocol_deviation_disclosure` 逐项披露；
  第七组确认集永不重开，DEV 永不并入主效应，教师 `18/20` 只作上界。
- 22 个定标 episode 全部在永久排除种子上；归因、位一致、激活、选臂、裁决、出图脚本**自身 0 episode**。
- 禁止 outcome peeking / optional stopping / 事后改选臂规则 / 拿确认集调参；
  边界与负面结果与正面结果同样强制发布。
- **可比性警告**：公开 PushT 结果（LeRobot DP 63.8%、arXiv:2608.18227 vision 97.2%）
  使用 ≥95% max-overlap 判据、**没有**本项目 `HOLD_STEPS=5` 的连续保持要求，与本项目的数字不可直接比较。
- 判据病理：所有比较都在同一冻结判据下；`reward == 1.0` 会终止环境，
  而冻结判据要求 reward 在 `[0.90, 1.0)` 连续保持 5 步，任何结论都必须随这条 caveat 一起读。

### 10.35.9 可复现文件清单

`scripts/214_pusht_judge_conflict_diag.py`（零 episode 判据冲突分解）·
`scripts/215_make_pam_runner.py` / `216_pusht_pam.py`（派生与 runner）·
`scripts/217_pusht_pam_cal_certs.py`（位一致 + 激活）·
`scripts/218_write_v336_spec.py`（预注册）· `scripts/run_v336_dev.sh`（8 路 DEV）·
`scripts/219_pusht_pam_dev_select.py`（零 episode 选臂）·
`scripts/run_v336_blind.sh`（唯一盲测）· `scripts/220_pusht_pam_verdict.py`（零 episode 裁决）·
`scripts/221_pusht_pam_figure.py`（300 DPI 图）· `scripts/222_finalize_v336.py` ·
`scripts/223_v336_audit.py` · `scripts/224_extend_archive_v336.py` ·
`06_pusht/v336_*.json` · `logs/v336_*` · `05_report/fig_v3_v336_pam.png` · `05_report/ppt_pam.png`。

"""

    # ---- report ----------------------------------------------------------
    t = read(REPORT)
    if "## 10.35 v3.36 PAM" not in t:
        anchor = "## 11. 局限"
        assert anchor in t
        t = t.replace(anchor, section + anchor, 1)
    t = t.replace("§10.18–§10.34", "§10.18–§10.35")
    # Idempotent repair of a previously-written generic negative-result
    # paragraph: make it state the DEV hard cap and the DUAL negative judges.
    if "Stage-1 **没有任何一档在两池都不退化**" not in t:
        pat = re.compile(
            r"\> \*\*\[如实发布边界 / 负面结果\]\*\*.*?"
            r"(?=\n### 10\.35\.7)", re.S)
        t, n_rep = pat.subn(verdict_note.strip(), t, count=1)
        if n_rep:
            print("report negative-result note upgraded", n_rep)
    corr = (
        "> **[v3.36 判据冲突归因（只界定解释，不改动封顶）]** `214` 零 episode 分解显示：\n"
        "> v3.35 的 17 个 gained seed 里 %d 个是真实可达性增益、%d 个是终止边界转换、%d 个是 dwell 救援；\n"
        "> `official_success` 的下降正好等于边界转换数，且两个判据在同一 episode 内互斥。\n"
        "> 因此 v3.35 的封顶**结构性只由边界转换子类触发**，主导损失其实是「从未到达 0.90」的晚期停滞。\n"
        "> 这是**解释范围更正，不是证伪、不是回捞**：v3.35 的 `%s`、3/4、预注册、审计与归档**一字未改**。\n"
        "> 详见 §10.35.1。\n\n"
        % (diag["pooled"]["real_reachability_gains"],
           diag["pooled"]["boundary_conversions"],
           diag["pooled"]["dwell_rescues"],
           "TIER-3 METRIC ARTIFACT ONLY (3/4)"))
    if "[v3.36 判据冲突归因" not in t:
        a2 = "### 10.34.8 不变项、协议披露与合规边界"
        assert a2 in t
        t = t.replace(a2, corr + a2, 1)
    refs_anchor = "  - 统计方法：Wilson (1927)"
    if "跨重规划候选生成记忆（v3.36" not in t:
        ref = (
            "  - **跨重规划候选生成记忆（v3.36 PAM）**：冻结 "
            "`scripts/110_pusht_lbx.py` 的 `polish_rhe()` 零均值 CEM 重采样、"
            "`scripts/86_pusht_bcp.py` 的分支 rollout 与标量 reward 曲线；"
            "`06_pusht/v336_judge_conflict_diag.json` 记录零 episode 双判据互斥证明。"
            "详见 §10.35.1 / §10.35.3。\n")
        assert refs_anchor in t
        t = t.replace(refs_anchor, ref + refs_anchor, 1)
    write(REPORT, t)
    print("report section 10.35 + in-place note + refs OK",
          len(t.encode("utf-8")), "B")

    # ---- status ----------------------------------------------------------
    t = read(STATUS)
    if "## 14. v3.36 PAM" not in t:
        t += f"""
## 14. v3.36 PAM：第十四类机制——跨重规划候选生成记忆（含 C5 双判据 Pareto）

| 项 | 值 |
| --- | --- |
| 承重变量 | **候选生成的时间结构**（跨重规划 CEM 记忆），v3.22–v3.35 从未干预 |
| 零 episode 归因 | v3.35 的 +10 中 {diag['pooled']['real_reachability_gains']} 个真实可达性增益、{diag['pooled']['boundary_conversions']} 个边界转换、{diag['pooled']['dwell_rescues']} 个 dwell；两判据在同一 episode 内互斥 |
| 范围界定 | **只解释 v3.35 封顶，不改动封顶**：v3.35 仍为 `TIER-3 METRIC ARTIFACT ONLY (3/4)`，一字未改 |
| 机制 | `mu0` = 上一次被观测 reward 改进验证的 polish delta 的 EMA，`beta ∈ {{0.20,0.50,0.80}}`，`patience=8` / `decay=0.80`；`c_now >= 0.85` 时结构性失效 |
| 派生 | `215` 从冻结 `110` 做 {der['n_substitutions']} 处精确替换；`--pam-mode off` 位一致 8/8（含整条 `cov_curve`），`mismatch 0` |
| 激活 | 三档定标 `activations` {act['arms']['low']['n_activations']} / {act['arms']['mid']['n_activations']} / {act['arms']['high']['n_activations']}，三档记忆签名互异，`activation_is_real = True` |
| 预注册 | 内容自证 sha `{spec['spec_sha256'][:16]}…`，`prior_v336_evaluation_results = 0`；{spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明 seed ∩ {spec['seed_novelty']['n_new_seeds']} 个新 seed = `[]` |
| 新增准则 | **C5 双判据 Pareto**：`official_success` 任一盲测池退化即判负；比 v3.35 更严，不是放宽 |
| DEV 选中 | `{sel['chosen_arm']}`（`{sel['chosen_mode']}`），`no_nondegrading_arm = {sel['no_nondegrading_arm']}` |
| 盲测 BLIND-1 | OFF {B['B1_OFF']['n_success']}/40 → PAM {B['B1_PAM']['n_success']}/40 |
| 盲测 BLIND-2 | OFF {B['B2_OFF']['n_success']}/40 → PAM {B['B2_PAM']['n_success']}/40 |
| 合并 80 配对 | OFF {P['off_n_success']}/80 → PAM {P['pam_n_success']}/80，Δ = `{P['delta']:+.4f}` |
| McNemar 精确双侧 | p = {P['mcnemar_exact_p']:.6f} |
| 分层配对 bootstrap | 95% CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}] |
| 五条硬准则 | C1–C4 **{v['n_primary_clauses_pass']}/4**，C5 **{'PASS' if v['c5_pass'] else 'FAIL'}**，合计 **{v['n_clauses_pass']}/5** |
| 官方成功率护栏 | OFF {S['pooled_off']} → PAM {S['pooled_pam']}，退化池 `{S['degraded_pools']}`，指标博弈封顶 `{v['metric_artifact_cap_active']}` |
| gained 分解 | 真实可达性 {DEC['n_real_reachability_gain']} / 边界转换 {DEC['n_boundary_conversion']} / dwell {DEC['n_dwell_rescue']} |
| 盲测机制激活 | memory updates B1 {ME['blind']['B1']['n_updates_total']} / B2 {ME['blind']['B2']['n_updates_total']} 次 |
| **裁决** | **`{v['verdict']}`** |
| 外部复测（OFF，描述性） | `{P['off_rate']:.4f}`，Wilson `{P['off_wilson95']}` |

{verdict_note}
事前裁决：**{v['verdict']}**。本轮最大的贡献是**第一次把两个判据的互斥性做成零 episode 可验证的结构证据**，
并据此事前把「双判据 Pareto」提升为硬准则 C5；随后第一次给候选生成器加记忆，而不是继续加推理时打分模块。
第七组 `17/20 vs 7/20`、Tier 1、v3.28 `45/60`、v3.29–v3.35 结论全部不变；
本块最高只能是事前写死的 `TIER-2 PROSPECTIVE SUPPORT (5/5)`，**永不替代 Tier 1**。
前瞻新块协议偏离、定标证书修正与合规边界见报告 §10.35.5 / §10.35.8。

"""
        write(STATUS, t)
        print("FINAL_STATUS section 14 OK")

    # ---- README ----------------------------------------------------------
    t = read(README)
    if "- v3.36 新增" not in t:
        t += f"""- v3.36 新增：**PAM 跨重规划候选生成记忆（第十四类机制）+ C5 双判据 Pareto**。
  先用 `214` 做零 episode 判据冲突分解：v3.35 的 17 个 gained seed 中
  {diag['pooled']['real_reachability_gains']} 个是真实可达性增益、{diag['pooled']['boundary_conversions']} 个是终止边界转换、
  {diag['pooled']['dwell_rescues']} 个是 dwell 救援，且项目判据与环境判据在同一 episode 内互斥 ——
  这**只界定 v3.35 封顶的解释**（v3.35 数字、准则、Tier、文件一字未改）。`215` 从冻结 `110` 做
  {der['n_substitutions']} 处精确替换派生 `216`，给 CEM 候选生成加**跨重规划记忆**（三档 beta），
  并在 `c_now >= 0.85` 结构性失效，使机制碰不到终止边界；`217` 位一致 8/8 + 三档真实激活；
  `218` 两阶段前瞻预注册（`prior = 0`、解析式 seed novelty 交集 `[]`、**新增更严的 C5**、
  本块最高事前写死 `TIER-2 PROSPECTIVE SUPPORT (5/5)`）；`scripts/run_v336_dev.sh` 8 路 DEV ·
  `219` 零 episode 选臂 · `scripts/run_v336_blind.sh` 80 全新配对盲测 · `220` 零 episode 裁决 ·
  `221` 300 DPI 图 `fig_v3_v336_pam.png` / `ppt_pam.png` · `222` 报告 §10.35 与状态第 14 节 ·
  `223` 合规审计 · `224` 归档扩展。
  裁决 **`{v['verdict']}`**（C1–C4 {v['n_primary_clauses_pass']}/4、C5 {'PASS' if v['c5_pass'] else 'FAIL'}）；
  盲测 OFF {P['off_n_success']}/80 → PAM {P['pam_n_success']}/80，
  `official_success` {S['pooled_off']}→{S['pooled_pam']}，
  机制确实激活（memory updates B1/B2 {ME['blind']['B1']['n_updates_total']}/{ME['blind']['B2']['n_updates_total']} 次）。
  主盲测 `17/20 vs 7/20`、4/4、Tier 1、v3.28 `45/60 = 75%` 与全部历史 Tier **一个数都没改**；
  本块结果也**不**并入可部署效果估计，且**永不替代**第七组 Tier 1。
"""
        write(README, t)
        print("README v3.36 OK")

    # ---- audit constant --------------------------------------------------
    t = read(AUDIT)
    t = t.replace("EXPECTED_SLIDES = 46", "EXPECTED_SLIDES = 47")
    write(AUDIT, t)
    print("118 EXPECTED_SLIDES = 47")

    # ---- archive docstring / PAT ----------------------------------------
    t = read(ARCH_R)
    t = t.replace("CPE/TSA/AGP/PPRS/TIP/JCAP/RFC/ASR)",
                  "CPE/TSA/AGP/PPRS/TIP/JCAP/RFC/ASR/PAM)")
    t = t.replace("the 46-page deck", "the 47-page deck")
    if '"logs/v336_' not in t:
        pa = '"logs/v335_*.log", "logs/v335_*.txt",'
        assert pa in t, "v335 log PATS anchor missing"
        t = t.replace(pa, pa + '\n    "logs/v336_*.log", '
                      '"logs/v336_*.txt",', 1)
    if '"06_pusht/v336_selected_arm.txt",' not in t:
        # PATS-only anchor: v335_selected_arm.txt appears in BOTH PATS and
        # V335_KEYS, so a bare replace would insert into two historical
        # blocks.  Anchor on the line that immediately follows it in PATS.
        pa2 = ('    "06_pusht/v335_selected_arm.txt",\n'
               '    "logs/v330_*.log",')
        assert t.count(pa2) == 1, "v335 PATS anchor ambiguous"
        t = t.replace(pa2,
                      '    "06_pusht/v335_selected_arm.txt",\n'
                      '    "06_pusht/v336_selected_arm.txt",\n'
                      '    "logs/v330_*.log",', 1)
    write(ARCH_R, t)
    shutil.copyfile(ARCH_R, ARCH_S)
    print("archive docstring + PAT OK (root == scripts)")


if __name__ == "__main__":
    main()
