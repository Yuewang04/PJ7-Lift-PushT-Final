#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""201 - idempotent v3.34 RFC finalizer.

Adds report section 10.33, an IN-PLACE [v3.34 correction] of v3.33's
causal interpretation (numbers/clauses/Tier untouched), status section 12,
README v3.34, a reference entry, the 45-page audit constant, the archive
docstring and the selected-arm key.  Root/scripts copies are kept identical.
"""
import json
import os
import shutil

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
    v = J("v334_rfc_verdict.json")
    spec = J("v334_rfc_preregistration.json")
    sel = J("v334_dev_selection.json")
    diag = J("v334_rfc_diagnosis.json")
    P, B = v["primary"], v["arm_summaries"]
    boot = P["stratified_paired_bootstrap"]
    S, ME, CO = (v["safety_endpoint"], v["mechanism_evidence"],
                 v["fidelity_correction"])
    ct = diag["v333_claim_test"]
    ncomp = diag["segment_totals"]["n_complete"]
    overpct = round(100.0 * float(ct["relative_over_prediction"]), 1)
    dev_lines = "\n".join(
        "| %s | %+d | %d / %d | %d | %.3f |" %
        (x["arm"], x["net"], x["succ_D1"], x["succ_D2"],
         x["rfc_D1"]["n_updates_total"] + x["rfc_D2"]["n_updates_total"],
         x["rfc_D1"]["mean_final_rho"])
        for x in sel["arms"])
    clause_lines = "\n".join(
        "| %s | %s | %s |" %
        (k, "PASS" if v["clauses"][k]["pass"] else "FAIL",
         v["clauses"][k]["rule"])
        for k in ("C1", "C2", "C3", "C4"))

    section = f"""## 10.33 v3.34 RFC：第十二类机制——校准内部世界模型的保真度

### 10.33.1 先测量，再动手：v3.33 的因果解释被直接证伪，且符号相反

v3.33 在 `JCAP` 盲测零增益后，把剩余瓶颈归因为「**终止边界处的模型保真度 —— 精确分支 rollout 低估覆盖度**」，
但该结论是从 `term_trigger = 0` 这个**机制计数**推断出来的，从未用「预测 reward 曲线 vs 真实 reward 曲线」逐片段核对过。
冻结 `110` 的 `flush()` 里其实每一段都算了 `(pred_gain, real_gain)` 配对，却只压成一个 `gain_prediction.pearson_r` 就丢弃了。

`195` 派生的只读诊断把配对原样记录下来，`196` 在**零 episode** 条件下从 {diag['inputs']['n_calibration_episodes']} 个定标 episode 中回收了
{diag['segment_totals']['n_segments']} 个片段，其中 **{ncomp} 个是完整提交块**（`len(cur_rs) >= exec_steps`），
只有完整片段才与 16 步预测可比；MP abort / park / stall-escape 会截断 `cur_rs`，必须排除。结果：

| 量 | 数值 |
| --- | --- |
| 完整片段数 / 截断片段数 | {ncomp} / {diag['segment_totals']['n_truncated']} |
| 平均预测增益 `pred_gain` | {ct['mean_pred_gain']} |
| 平均真实增益 `real_gain` | {ct['mean_real_gain']} |
| 偏差 `real - pred` | {ct['complete_mean_bias']}（截断片段 {ct['truncated_mean_bias']}，同为负） |
| 相对高估 | **{overpct}%** |
| 真实超过预测的片段占比 | {round(100 * float(ct['complete_bias_frac_positive']), 1)}% |
| 按起点 reward 分箱 | `[0,0.5)` 偏差 `-0.0393`；`[0.5,0.8)` `-0.0027`；`[0.8,0.9)` `-0.0251`；`[0.9,1.0)` **n = 0** |

**结论：v3.33 的「低估」被证伪且符号反转 —— 精确分支 rollout 是系统性乐观的（高估块级增益），不是保守的。**
截断片段偏差同样为负，因此「截断制造了假低估」这一备选解释也不成立。`v3.33` 的 `term_trigger = 0`
不能再用「模型太保守」解释；它反映的是**终止发生的位置**（park / hold 尾部逐步逼近，而不是被评分的 16 步提交块内部），
属于规划视野的结构性质。

**必须随结论一起读的范围限制**：定标池里 `start >= 0.90` 的完整片段数为 0、`real_peak >= 1.0` 的真实终止数为 0，
因此**终止边界处的保真度在本诊断中不可判定**。本节只推翻「低估」这个方向性断言，不宣称已经测清终止边界。

> **[v3.34 更正]** 就地更正 §10.32.7 / §10.32.8 与 `FINAL_STATUS` 第 11 节中「真正的因果结论是终止边界处的模型保真度、
> rollout 低估覆盖度」这一**解释**。v3.33 的全部数字、四条准则、`TIER-3 BOUNDARY (1/4)`、预注册、审计与归档文件**一字未改**，
> 与 v3.33 对 §10.31.8 的更正方式完全一致。

### 10.33.2 换掉的承重变量：内部世界模型的预测保真度

v3.22–v3.33 依次干预过加机制 / 单变量删除 / 规划深度 / 第一层预算调度 / 第二层覆盖度 / 证据精度 /
感知平滑 / 感知门控 / 感知表示 / 重规划触发条件 / 判据编译约束，**从未干预规划器打分所依据的内部 rollout 本身**。
冻结 `110` 的 `phi_of()` 用 `bcp.rollout()` 生成 9 维特征里的第 0、1、5、7、8 维（增益、末端增益、带内步数、终止标志、悬崖惩罚），
所有候选排序都建立在这条**预测**曲线上；`real_phi()` 只在片段执行完后用真实 reward 曲线修正专家权重，**从不修正规划时的预测输入**。

### 10.33.3 机制 RFC：在线增益比校准，三档剂量

`195_make_rfc_runner.py` 从逐字冻结的 `110`（sha `d7db4a55…`）做 **9 处精确字符串替换**派生
`195_pusht_rfc.py`（sha `58484ca7…`）。机制只做一件事：在 `flush()` 里用冻结 `110` **本来就在消费**的标量 reward 曲线，
对**完整**提交块估计 `ratio = clip(real_gain / pred_gain, 0.60, 1.80)`，以 `beta = 0.30` 的 EMA 维护 `rho`；
在 `phi_of()` 打分之前，把预测 reward 曲线按 `c_now + rho * (arr - c_now)` 收缩，再重建由该曲线导出的特征维度。
三档剂量：`gain`（只校第 0、1 维）、`cliff`（只校第 5、7、8 维，直接针对 v3.33 的终止维度）、`full`（两者全部）。
位姿相关第 2、3、4 维**一律不动**（其真值需要特权状态，不可观测）。`--rfc-mode off` 的控制路径逐字不变。

零训练、无离线学习参数、不读特权状态、无新观测通道、不用 reward 作训练标签、评测判据与评测器不变。
`{diag['inputs']['n_calibration_episodes']}` 个定标 episode 全部在永久排除种子 `47000..47007` 上完成，
诊断脚本 `196` 自身 **0 episode**。

### 10.33.4 零 episode 位一致与机制激活证书

`v334_bit_identity.json`：冻结 `110` 与 `195 --rfc-mode off` 在 8 个种子上逐 episode 全字段一致
（含整条 `cov_curve`），`BIT_IDENTITY True`、`n_mismatch 0`、`max_coverage_diff 0`。
三档定标自检确认机制**真的激活**：`rho` 从 `1.0` 收敛到 `0.6676`、`n_updates = 6`，
三档结果彼此不同（`gain` max reward `0.9314` vs `cliff/full` `0.9948`）。
这避免了 v3.33 选中臂 0 投影那种实现级空白对照。

### 10.33.5 两阶段前瞻预注册

`197` 于 `{spec['frozen_at']}` 冻结 `v334_rfc_preregistration.json`（内容自证 sha `{spec['spec_sha256'][:16]}…`），
`prior_v334_evaluation_results = 0`。**解析式**种子新颖性：扫描 {spec['seed_novelty']['n_files_scanned']} 个文件、
重建 {spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明环境 seed，与 {spec['seed_novelty']['n_new_seeds']} 个新 seed 交集为空 `[]`（排除本轮 declarer）。
定标 / 自检 `47000..47007` 永久排除；Stage-1 DEV `48000..48039 / 49000..49039`；Stage-2 盲测 `50000..50039 / 51000..51039`，**只测一次**。
四条事前硬准则 C1–C4、DEV 无合格臂时的 TIER-3 硬封顶、强制发布负面结果、禁止 optional stopping / 拿确认集调参 /
看到激活计数后改选臂规则，全部事前写死。沿用 v3.33 的 `official_success` 强制安全终点与 `TIER-3 METRIC ARTIFACT ONLY` 指标博弈封顶。

### 10.33.6 Stage-1 DEV 与唯一一次预注册盲测

DEV 8 路 × 40 seed 真实运行，按冻结 `net = ΔD1 + ΔD2` 规则选**一个**臂：

| 臂 | net | D1 / D2 成功 | `rho` 在线更新次数 | 平均末态 `rho` |
| --- | --- | --- | --- | --- |
{dev_lines}

选中 **`{sel['chosen_arm']}`**（`{sel['chosen_mode']}`），`no_nondegrading_arm = {sel['no_nondegrading_arm']}`。

盲测 80 个全新配对 seed 只测一次：BLIND-1 `OFF {B['B1_OFF']['n_success']}/40 → RFC {B['B1_RFC']['n_success']}/40`，
BLIND-2 `OFF {B['B2_OFF']['n_success']}/40 → RFC {B['B2_RFC']['n_success']}/40`，
合并 **`OFF {P['off_n_success']}/80 → RFC {P['rfc_n_success']}/80`**（Δ = `{P['delta']:+.4f}`）。
gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`；McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`；
分层配对 bootstrap（B=10000, seed=20261107）95% CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`；
Wilson：OFF `{P['off_wilson95']}`、RFC `{P['rfc_wilson95']}`。

| 准则 | 判定 | 事前规则 |
| --- | --- | --- |
{clause_lines}

**事前裁决：`{v['verdict']}`（{v['n_clauses_pass']}/4）。** 结果与事前判据一致，逐字发布，不回捞、不追加种子、不改规则。

### 10.33.7 强制安全终点与机制是否真的生效

官方成功率（环境自己的 `is_success`）：OFF `{S['pooled_off']}` → RFC `{S['pooled_rfc']}`，
退化池 `{S['degraded_pools']}`；指标博弈硬封顶 `{v['metric_artifact_cap_active']}`。
该终点是描述性的，**永远不能rescue一个失败的主终点，只能给正面结果封顶**。

盲测机制激活：`B1 {ME['blind']['B1']['n_updates_total']}` 次、`B2 {ME['blind']['B2']['n_updates_total']}` 次在线 `rho` 更新，
平均末态 `rho` 分别 `{ME['blind']['B1']['mean_final_rho']}` / `{ME['blind']['B2']['mean_final_rho']}`。
`activation_is_real = {ME['activation_is_real']}` —— 因此本轮的零增益/边界结果**不能**再被解释为实现级空白对照，
而是对「rollout 乐观性是否影响候选排序」这一假设本身的证据。

描述性次要终点（平均最大 reward）：B1 OFF `{v['secondary_endpoint']['off_B1']}` → RFC `{v['secondary_endpoint']['rfc_B1']}`，
B2 OFF `{v['secondary_endpoint']['off_B2']}` → RFC `{v['secondary_endpoint']['rfc_B2']}`。
该终点 `CANNOT rescue a failed primary endpoint`，因为主判据要求 `reward >= 0.90` **连续保持 5 步**且不触发 `1.0` 终止，
「推得更近」不等于「保持得住」。外部复测：OFF 在 80 个全新 seed 上 `{P['off_rate']:.4f}`，Wilson `{P['off_wilson95']}`，
与 v3.28 合并 `45/60 = 75%` 互证；明确**不是方法比较、不是调参、不改任何 Tier**。

### 10.33.8 不变项、协议披露与合规边界

- 第七组唯一确认集 `LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`、McNemar `p=0.012939`、4/4、**Tier 1** 一字未改；
  教师 `18/20 = 90%` 仍只作上界；v3.28 合并 `45/60 = 75%`、v3.29 `BOUNDARY (1/4)`、v3.30/31/32 `NEGATIVE (0/4)`、
  v3.33 `BOUNDARY (1/4)` 全部不变。DEV 结果**永不并入主效应估计**。
- **第 6 次前瞻新块协议扩展**（v3.28 CPE / v3.29 TSA / v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP 之后）：
  v3.21 曾声明不再新建确认块，每次扩展均在预注册与报告逐字披露；唯一第七组确认结果**从未重开**。
- **解释更正而非数字改动**：§10.32.7 的「rollout 低估覆盖度」按 §10.33.1 就地更正，v3.33 文件一字未动。
- **定标范围限制**：定标池未观测到 `start >= 0.90` 的完整片段、也未观测到真实终止；终止边界保真度**不可判定**，不 extrapolate。
- 冻结前共 {spec['calibration_episodes_before_freeze']} 个定标 episode（位一致 8 + 8、三档自检 3），全部在永久排除种子上，
  **不是评估数据、没有产生选臂或调参决策**；诊断脚本自身 0 episode。
- **指标可比性警告**：公开 PushT 数字（LeRobot DP `63.8%`、arXiv:2608.18227 视觉版 `97.2%`）用
  「单帧最大覆盖度 ≥ 0.95、无 5 步保持」判据，与本项目不可直接比较；§10.31.2 列出的公开工作只作方法学依据。
- 没有用确认集 seed 调参，没有 outcome peeking / optional stopping，没有放宽阈值、改指标或改评测器；冻结 `110` 全程未被修改。

### 10.33.9 可复现文件清单

`scripts/195_make_rfc_runner.py` / `195_pusht_rfc.py`（派生与 runner）· `scripts/196_pusht_rfc_diag.py`（零 episode 保真度诊断 + 位一致）·
`scripts/197_write_v334_spec.py`（预注册）· `scripts/run_v334_dev.sh`（8 路 DEV）· `scripts/198_pusht_rfc_dev_select.py`（零 episode 选臂）·
`scripts/run_v334_blind.sh`（唯一盲测）· `scripts/199_pusht_rfc_verdict.py`（零 episode 裁决）· `scripts/200_pusht_rfc_figure.py`（300 DPI 图）·
`scripts/201_finalize_v334.py` · `scripts/202_v334_audit.py` · `scripts/203_extend_archive_v334.py` ·
`06_pusht/v334_*.json` · `logs/v334_*` · `05_report/fig_v3_v334_rfc.png` · `05_report/ppt_rfc.png`。

"""

    # ---- report ----------------------------------------------------------
    t = read(REPORT)
    if "## 10.33 v3.34 RFC" not in t:
        anchor = "## 11. 局限"
        assert anchor in t
        t = t.replace(anchor, section + anchor, 1)
    t = t.replace("§10.18–§10.32 为准", "§10.18–§10.33 为准")
    t = t.replace("§10.18–§10.32 的负面结果", "§10.18–§10.33 的负面结果")
    corr = (
        "> **[v3.34 更正]** §10.32.7 把 JCAP 零增益归因为「精确分支 rollout 低估覆盖度」。\n"
        "> v3.34 用 %d 个可比完整片段做了首次直接测量：平均预测增益 %.4f、实际 %.4f，\n"
        "> 即 **%.1f%% 系统性高估**，方向与 v3.33 的断言相反；终止边界在定标池内不可判定。\n"
        "> 详见 §10.33.1。本节的 v3.33 数字、四条准则、`TIER-3 BOUNDARY (1/4)` 与全部冻结文件**一字未改**。\n\n"
        % (ncomp, ct["mean_pred_gain"], ct["mean_real_gain"], overpct))
    if "[v3.34 更正]" not in t:
        a2 = "### 10.32.8 不变项、协议披露与合规边界"
        assert a2 in t
        t = t.replace(a2, corr + a2, 1)
    refs_anchor = "  - 统计方法：Wilson (1927)"
    if "gym-pusht 内部 rollout 保真度（v3.34" not in t:
        ref = (
            "  - **gym-pusht 内部 rollout 保真度（v3.34 零 episode 逐片段核对）**："
            "冻结 `scripts/110_pusht_lbx.py` 的 `phi_of()` / `flush()` 与 "
            "`scripts/97_pusht_ace.py` 的 `bcp.rollout()`；"
            "`06_pusht/v334_rfc_diagnosis.json` 记录 %d 个可比完整片段的 "
            "`(pred_gain, real_gain)` 配对。详见 §10.33.1。\n" % ncomp)
        assert refs_anchor in t
        t = t.replace(refs_anchor, ref + refs_anchor, 1)
    write(REPORT, t)
    print("report section 10.33 + in-place correction + refs OK",
          len(t.encode("utf-8")), "B")

    # ---- status ----------------------------------------------------------
    t = read(STATUS)
    if "## 12. v3.34 RFC" not in t:
        t += f"""
## 12. v3.34 RFC：第十二类机制——内部世界模型保真度（含对 v3.33 因果解释的更正）

| 项 | 值 |
| --- | --- |
| 承重变量 | 内部精确分支 rollout 的 reward **预测保真度**（v3.22–v3.33 从未干预） |
| 零 episode 归因 | {ncomp} 个可比完整片段：预测增益 `{ct['mean_pred_gain']}` vs 真实 `{ct['mean_real_gain']}`，**{overpct}% 系统性高估**；v3.33「低估」断言被证伪且符号反转 |
| 范围限制 | 定标池 `start >= 0.90` 完整片段 0 个、真实终止 0 个 → 终止边界保真度**不可判定** |
| 机制 | 用冻结 `110` 本已消费的标量 reward 曲线在线估计增益比 `rho`（EMA `beta=0.30`，clip `[0.60,1.80]`），打分前收缩预测曲线；三档 `gain / cliff / full` |
| 派生 | `195` 从冻结 `110` 做 9 处精确替换；`mode=off` 位一致 8/8（含整条 `cov_curve`），`mismatch 0` |
| 校准 / 自检 | {spec['calibration_episodes_before_freeze']} 个定标 episode，全在永久排除种子 `47000..47007`；三档均真实激活（`rho` 1.0→0.6676） |
| 预注册 | 内容自证 sha `{spec['spec_sha256'][:16]}…`，`prior_v334_evaluation_results = 0`；{spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明 seed ∩ {spec['seed_novelty']['n_new_seeds']} 个新 seed = `[]` |
| DEV 选中 | `{sel['chosen_arm']}`（`{sel['chosen_mode']}`），`no_nondegrading_arm = {sel['no_nondegrading_arm']}` |
| 盲测 BLIND-1 | OFF {B['B1_OFF']['n_success']}/40 → RFC {B['B1_RFC']['n_success']}/40 |
| 盲测 BLIND-2 | OFF {B['B2_OFF']['n_success']}/40 → RFC {B['B2_RFC']['n_success']}/40 |
| 合并 80 配对 | OFF {P['off_n_success']}/80 → RFC {P['rfc_n_success']}/80，Δ = `{P['delta']:+.4f}` |
| McNemar 精确双侧 | p = {P['mcnemar_exact_p']:.6f} |
| 分层配对 bootstrap | 95% CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}] |
| 四条硬准则 | **{v['n_clauses_pass']}/4**，DEV 硬封顶 `{v['dev_hard_cap']}` |
| 官方成功率护栏 | OFF {S['pooled_off']} → RFC {S['pooled_rfc']}，退化池 `{S['degraded_pools']}`，指标博弈封顶 `{v['metric_artifact_cap_active']}` |
| 机制激活 | 盲测 `rho` 在线更新 B1 {ME['blind']['B1']['n_updates_total']} / B2 {ME['blind']['B2']['n_updates_total']} 次，**不是空白对照** |
| 裁决 | **`{v['verdict']}`** |
| 外部复测（OFF，描述性） | `{P['off_rate']:.4f}`，Wilson `{P['off_wilson95']}` |

事前裁决：**{v['verdict']}**（{v['n_clauses_pass']}/4）。本轮最大的贡献不是提分，而是**第一次直接测量**规划器的内部
预测保真度，并据此把 v3.33「模型低估覆盖度」的因果解释更正为「模型系统性高估块级增益、且终止发生在被评分的
16 步提交块之外」。v3.33 的数字、准则、Tier 与全部归档文件一字未动。`official_success` 强制安全终点与
DEV 硬封顶沿用；盲测机制确实激活，因此零增益/边界结果是对假设本身的证据而非实现空白。第七组 `17/20 vs 7/20`、
Tier 1、v3.28 `45/60`、v3.29–v3.33 结论全部不变。第 6 次前瞻新块协议偏离、定标范围限制与逐字披露见报告 §10.33.8。

"""
        write(STATUS, t)
        print("FINAL_STATUS section 12 OK")

    # ---- README ----------------------------------------------------------
    t = read(README)
    if "- v3.34 新增" not in t:
        t += f"""- v3.34 新增：**RFC 在线 rollout 保真度校准（第十二类机制）**。先做零 episode 逐片段归因，
  用 {ncomp} 个可比完整片段直接测到精确分支 rollout **{overpct}% 系统性高估**块级增益，
  **证伪并反转** v3.33「模型低估覆盖度」的因果解释（v3.33 数字/准则/Tier 一字未改，报告里就地加 `[v3.34 更正]`）；
  定标池无 `start >= 0.90` 片段、无真实终止，终止边界保真度明确标为**不可判定**。
  `195` 从冻结 `110` 派生三档 `gain/cliff/full`（用冻结 110 本已消费的标量 reward 在线估计增益比 `rho`，
  打分前收缩预测曲线，零训练/无特权状态/无新观测通道）；`196` 零 episode 诊断 + `mode=off` 位一致 8/8；
  `197` 两阶段前瞻预注册（`prior_v334_evaluation_results = 0`、解析式 seed novelty 交集 `[]`、
  沿用 `official_success` 强制安全终点）；`scripts/run_v334_dev.sh` 8 路 DEV · `198` 零 episode 选臂 ·
  `scripts/run_v334_blind.sh` 80 全新配对盲测 · `199` 零 episode 裁决 · `200` 300 DPI 图
  `fig_v3_v334_rfc.png` / `ppt_rfc.png` · `201` 报告 §10.33 与状态第 12 节 · `202` 合规审计 · `203` 归档扩展。
  裁决 **`{v['verdict']}`**（{v['n_clauses_pass']}/4）；盲测 OFF {P['off_n_success']}/80 → RFC {P['rfc_n_success']}/80，
  机制确实激活（B1/B2 `rho` 更新 {ME['blind']['B1']['n_updates_total']}/{ME['blind']['B2']['n_updates_total']} 次），
  不是空白对照。主盲测 `17/20 vs 7/20`、4/4、Tier 1、v3.28 `45/60 = 75%` 与全部历史 Tier **一个数都没改**。
"""
        write(README, t)
        print("README v3.34 OK")

    # ---- audit constant --------------------------------------------------
    t = read(AUDIT)
    t = t.replace("EXPECTED_SLIDES = 44", "EXPECTED_SLIDES = 45")
    write(AUDIT, t)
    print("118 EXPECTED_SLIDES = 45")

    # ---- archive docstring / PAT / key ----------------------------------
    t = read(ARCH_R)
    t = t.replace("CPE/TSA/AGP/PPRS/TIP/JCAP)",
                  "CPE/TSA/AGP/PPRS/TIP/JCAP/RFC)")
    t = t.replace("the 44-page deck", "the 45-page deck")
    # v334_selected_arm.txt is declared ONLY inside V334_KEYS by 203;
    # do not insert here (the v333 anchor appears in 5 historical blocks).
    if '"logs/v334_' not in t:
        pa = '"logs/v333_*.log", "logs/v333_*.txt",'
        assert pa in t, "v333 log PATS anchor missing"
        t = t.replace(pa, pa + '\n    "logs/v334_*.log", '
                      '"logs/v334_*.txt",', 1)
    write(ARCH_R, t)
    shutil.copyfile(ARCH_R, ARCH_S)
    print("archive docstring + PAT OK (root == scripts)")


if __name__ == "__main__":
    main()
