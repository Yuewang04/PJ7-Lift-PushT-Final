#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""319 - v3.43 documentation finalizer.  ZERO episodes.

Inserts report 10.42 (the piBMA load-bearing-paradigm change and its ONE
pre-registered blind test), appends status 20, README bullet, append-only
version-consistency notes, bumps EXPECTED_SLIDES 53 -> 55 and the archive
docstring.  Every number is read from frozen v3.43 certificates.

Deliberately NOT idempotent (asserts sections absent).
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
REP = os.path.join(ROOT, "05_report/PJ7_FINAL_REPORT_v321.md")
STA = os.path.join(ROOT, "05_report/FINAL_STATUS_v321.md")
RDM = os.path.join(ROOT, "05_report/README_v3.md")
CON = os.path.join(ROOT, "05_report/CONTRIBUTION.md")
CHK = os.path.join(ROOT, "05_report/SUBMISSION_CHECKLIST.md")
AUD = os.path.join(ROOT, "scripts/118_final_audit.py")
ARCHS = [os.path.join(ROOT, "make_v321_archive.py"),
         os.path.join(ROOT, "scripts", "make_v321_archive.py")]
PDIR = os.path.join(ROOT, "06_pusht")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    open(p, "w", encoding="utf-8").write(t)


NOV = J("v343_pbma_novelty_certificate.json")
SPEC = J("v343_pbma_preregistration.json")
DESC = J("v343_dev_descriptive.json")
GATE = J("v343_stage2_gate.json")
BIT = J("v343_bit_identity_check.json")
DER = J("v343_runner_derivation.json")
ENV = J("v343_runtime_env_note.json")
V = J("v343_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
assert V["episodes_run_by_this_script"] == 0
assert SPEC["episodes_run"] == 0 and NOV["episodes_run"] == 0

sign = "提升" if P["delta"] > 0 else ("下降" if P["delta"] < 0 else "持平")
lo, hi = P["delta_ci_95"]

section = f"""

## 10.42 v3.43 πBMA：把「点估计朝向」换成「双峰后验边缘化」的承重范式改动 + 唯一一次预注册盲测

> **结论先行**：这一轮**确实跑了 episode**（CAL {SPEC['seeds']['n_cal']} +
> DEV {SPEC['seeds']['n_dev']} + 盲测 {SPEC['seeds']['n_blind']}，每阶段 OFF/ON 配对），
> 不再用零 episode 诊断收尾。唯一一次盲测结果为
> **OFF `{P['off_success']}/{P['N']}` → ON `{P['on_success']}/{P['N']}`，
> Δ `{P['delta']:+.4f}`，McNemar 精确双侧 `p={P['mcnemar_exact_two_sided_p']:.6f}`，
> 95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['tier']}`**。
> 效果{sign}，历史 `45/60 = 75%`、第七组 `17/20 vs 7/20`（Tier 1）、
> 教师 `90%` 与 v3.22–v3.42 全部数字/Tier **一字未改**。
> 无论结果正负，本节完整发布，不回捞、不改判据、不改 Tier、不追加 seed。

### 10.42.1 为什么改的是承重变量，而不是第 18 个可插拔补丁

`scripts/86_pusht_bcp.py` 的 `rollout(s, st, seq, unit=True)` 第一行是
`set_state(s, st)`：规划器把**视觉点估计状态 `st` 直接写进精确副本仿真器**当物理初态。
而 `scripts/97_pusht_ace.py` 的 `estimate()` 其实给出**两个 π 朝向假设**
`cands = [c0, wrap(c0+π)]`，`single_frame_flip()` 只保留其中一个；
`06_pusht/v311_visual_se2_cal.json` 明确记录
`skew_pi_disambiguation_accuracy = 0.5` —— 这个二选一**等于随机猜**。
也就是说，v3.22–v3.42 的 17 类机制无论改权重、触发条件、候选源还是已提交动作，
都共同隐含一个没有检验过的假设：**把一次 50% 正确率的硬决策当成确定真值**。

报告 §6.9 SCGR 已经给出关键约束：把首帧目标估计误差降到 0（真值）反而让成功率
从 `28.3%` 掉到 `18.3%`，因为策略是和它自己那个**有偏估计器联合标定**出来的。
因此「把感知做准」不是出路（v3.38 感知精度假设族已 `TIER-3` 关闭）；
本轮改的是**决策如何对待不确定性**：不再假装估计是确定的，而是在两个假设上做等权后验边缘化。

### 10.42.2 新颖性证书：AST 结构式扫描 + 逐条裁定

`311` 扫描 `{NOV['n_scripts_scanned']}` 个脚本，保留 `{NOV['n_raw_hits_kept']}` 条原始命中，
**打分阶段的 alt 假设使用 `{NOV['n_scoring_stage_alt_hits']}` 处、未裁定命中 `{NOV['n_unresolved']}` 处**，
`orthogonal = {NOV['orthogonal']}`，`episodes_run = 0`。
证书明确**不声称**以下新颖：两个 π 假设本身、`97` 的**事后 TD 回放消歧**
（执行完一个 chunk 后用真实 reward 反推 flip，是状态估计更新，不是动作选择准则）、
`single_frame_flip` 的**事前硬二选一**（是 SELECTION，不是 EXPECTATION）、
缩短 EXEC（早期 `91` 已写 SHORT exec=16）、v3.41/3.42 已证伪的两条路线。
新颖性严格收窄到：**在候选打分阶段，用同一 `W`、同一精确分支、同一动作序列，
对两个 π 假设取等权期望**这一承重变量。

### 10.42.3 机制定义与事前预注册（含一处设计改进）

`s_marg(c) = 0.5·(W·φ(st_main)) + 0.5·(W·φ(st_alt))`，
`st_alt = ace.alt_state(st, c_vis, cands, flip)`（该辅助函数在 `97` 中**早已存在**）。
`W`、精确分支 rollout、候选动作序列、`EXEC=16`、`L=32`、冻结判据
`0.90 × 连续 5 步 / 300 步` 一律不动；**零个新超参**。
`top_B = 6` 事前声明为**纯计算预算**，不是研究变量，且明确写死不得调整。

`312` 在**任何 v3.43 episode 存在之前**落盘，记录
`content_self_sha256 = {SPEC['content_self_sha256'][:24]}…`，
解析式扫描 `{SPEC['seed_scan']['n_files_scanned']}` 个文件、
`{SPEC['seed_scan']['n_historical_declared_seeds']}` 个历史声明 seed，
新增 `{SPEC['seed_scan']['n_new_seeds']}` 个全新 seed，重叠 `{len(SPEC['seed_scan']['overlap'])}` 个。

**本轮相对 v3.22–v3.42 的实验设计改进**：此前各块使用 DEV 早停
（DEV 不好就不开盲测），这虽然保守，却构成一层**选择性报告过滤器**
——只有看起来有希望的机制才进入无偏池。本块事前写死固定流程：
`CAL（永久排除）→ DEV（仅描述性，不是停止规则，不并入效应）→ 唯一一次盲测必跑`。
`316` 的 Stage-2 gate 是**纯完整性门**（`integrity_only=True`，
`outcome_direction_used_as_gate=False`），通过 `{GATE['n_pass']}/{GATE['n_checks']}` 项，
源码中不存在以成败数量作为通过条件的判据。盲测无论 DEV 好坏都执行。

事前判据 C1–C5 与 Tier 规则原样冻结：`{CR['detail']['C1']}` /
`{CR['detail']['C2']}` / `{CR['detail']['C3']}` / `{CR['detail']['C4']}` /
`{CR['detail']['C5']}`；
`5/5 → TIER-1`，`4/5 且 C2 → TIER-2`，其余 `TIER-3 NEGATIVE`。

### 10.42.4 runner 派生与 OFF 路径逐位等价

`313` 用 `{DER['n_substitutions']}` 处**断言式精确替换**从冻结 `110` 派生
`314_pusht_pbma.py`（每处锚点在冻结源中恰好出现一次；
`frozen_source_sha256 = {DER['frozen_source_sha256'][:24]}…`，
`derived_sha256 = {DER['derived_sha256'][:24]}…`）。
唯一的**行为**改动是打分阶段的边缘化重排；末尾显式 `bcp.set_state(s, st)`
把共享副本恢复为冻结状态，保证后续 `polish` / bookkeeping 与 `110` 一致。
`{BIT['n_probe_seeds']}` 个 CAL seed 上的全曲线核对
（`success / steps / max_coverage / final_coverage / max_hold / n_plans /
n_aborts / n_parks / n_escapes / n_polish_wins / final_flip / cov_curve` 逐项，
含 reward 曲线逐元素）给出 `identical = {BIT['identical']}`、
`n_differences = {BIT['n_differences']}`：**OFF 臂逐位等价于冻结 110**。

### 10.42.5 运行环境事故与修正（如实披露，不是结果口径修正）

首次启动 CAL/DEV 时未设置 BLAS 线程上限，7 个 runner 各开 128 线程，
共 `{ENV['incident']['observed_threads_total']}` 线程跑在
`{ENV['incident']['host_cores']}` 核主机上，load average
`{ENV['incident']['observed_load_average']}`，4 分钟内**没有任何 episode 完成**、日志全空。
`323` 在**修正后重跑之前**写入披露证书：精确终止 7 个 runner PID 与 2 个 shell PID，
确认 `{ENV['integrity']['no_result_files_at_kill']}`（无任何部分结果 JSON 残留），
给三个运行脚本加 `OMP/OPENBLAS/MKL/NUMEXPR/VECLIB = 1` 后**原样重跑**。
seed、机制参数、判据、Tier、预注册 sha **一律未改**；
当时盲测尚未开始，不存在「回捞盲测」；该修正只影响运行时线程配置，
不改变任何统计量的计算规则。

### 10.42.6 三阶段真实 episode（CAL / DEV 绝不并入主效应）

| 阶段 | seed | 用途 | OFF | ON | net |
|---|---|---|---|---|---|
| CAL | `{SPEC['seeds']['CAL_permanently_excluded'][0]}–{SPEC['seeds']['CAL_permanently_excluded'][1]}` | 永久排除，仅 sanity + 激活率 | `{DESC['cal']['off']}/{DESC['cal']['n']}` | `{DESC['cal']['on']}/{DESC['cal']['n']}` | `{DESC['cal']['net']:+d}` |
| DEV D1 | `{SPEC['seeds']['D1'][0]}–{SPEC['seeds']['D1'][1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D1']['off']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['on']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['net']:+d}` |
| DEV D2 | `{SPEC['seeds']['D2'][0]}–{SPEC['seeds']['D2'][1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D2']['off']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['on']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['net']:+d}` |
| **盲测 B1+B2** | `{SPEC['seeds']['B1'][0]}–{SPEC['seeds']['B2'][1]}` | **唯一效应估计** | `{P['off_success']}/{P['N']}` | `{P['on_success']}/{P['N']}` | `{P['net']:+d}` |

### 10.42.7 唯一一次预注册盲测裁决

- 主效应：`{P['off_success']}/{P['N']} = {P['off_rate']:.4f}` →
  `{P['on_success']}/{P['N']} = {P['on_rate']:.4f}`，**Δ `{P['delta']:+.4f}`**，
  gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`，
  不一致对 `{P['n_discordant']}`。
- 检验：配对 **McNemar 精确双侧 `p = {P['mcnemar_exact_two_sided_p']:.6f}`**
  （α = `{P['alpha']}`）；95% CI `[{lo:+.4f}, {hi:+.4f}]`，方法为
  *{P['delta_ci_method']}*。**该 CI 口径与 v3.39 等块使用的
  Wilson/Newcombe 口径不同，不可直接横向比较**，此处明确标注避免误读。
- 两池：B1 Δ `{V['pools']['B1']['delta']:+.4f}`
  （`{V['pools']['B1']['off']}→{V['pools']['B1']['on']}`），
  B2 Δ `{V['pools']['B2']['delta']:+.4f}`
  （`{V['pools']['B2']['off']}→{V['pools']['B2']['on']}`）；不做事后挑池。
- 机制激活：`{ACT['changed']}/{ACT['plans']}` 个规划步确实改变了被选中的动作序列
  = `{ACT['changed_rate']:.4f}`（事前阈值 `{ACT['threshold']}`），
  说明机制**真的在跑**，不是恒等变换。
- C1–C5：`{CR['results']}` → **`{CR['n_pass']}/5 → {CR['tier']}`**。

### 10.42.8 结果解释的边界

{'本轮盲测为正向结果，但只说明「在冻结 110 的打分阶段对 π 不确定性做边缘化」在全新 seed 上有净收益；它不推翻此前 17 类机制的负面结论，也不改变第七组确认集的结论。' if P['delta'] > 0 else '本轮盲测未显示净收益。这不等于「π 不确定性不重要」：只能说明在本冻结策略、本打分权重与本判据下，等权边缘化没有转化为成功率增益。可能的解释包括两假设得分高度相关、被 top-6 预算截断、或策略已通过与有偏估计器联合标定隐式吸收了部分不确定性（§6.9 SCGR）。这些是**事后解释，不是新的预注册检验**，不得据此再挑一个档位重跑。'}
无论正负，本节都不把「流程全绿 / 机制激活」包装成效果提升；
`45/60 = 75%`、第七组 `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%`
与 v3.22–v3.42 全部历史数字、Tier、预注册 sha **一字未改**。
5 位组员姓名 / 学号 / 贡献占比仍是可编辑占位，未由助手代填。

### 10.42.9 图表与交付

新增 4 张 300 DPI 图：`fig_v3_v343_pbma.png`（三阶段设计 / 正交性 /
完整性链 / 纪律）、`fig_v3_v343_blind.png`（配对盲测 / 两池一致性 /
C1–C5 / 效应量 CI）、`ppt_v343a.png` 与 `ppt_v343b.png`（Pre 大字图）。
所有数字由冻结证书动态读出，图经放大人工复核排版。
Pre 由 53 页扩到 **55 页**。
"""


def main():
    rep = T(REP)
    assert "## 10.42 v3.43" not in rep, "10.42 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 20. v3.43" not in sta, "status 20 already appended"
    sta += f"""

## 20. v3.43 πBMA：**真的跑了 episode 的承重范式改动 + 唯一一次预注册盲测**

- **换的不是第 18 个补丁，是承重变量**：规划器把 50% 正确率的 π 硬二选一
  写进精确副本当物理初态（`86: set_state(s, st)`）；
  本轮改为 `s_marg = 0.5·W·φ(st_main) + 0.5·W·φ(st_alt)`，
  同 W / 同分支 / 同动作 / 零新超参，OFF 逐位等价冻结 110。
- **新颖性**：`311` 扫 {NOV['n_scripts_scanned']} 脚本、
  {NOV['n_raw_hits_kept']} 条原始命中逐条裁定，打分阶段 alt 使用
  {NOV['n_scoring_stage_alt_hits']} 处；如实披露 `97` 的事后 TD 回放与
  事前硬二选一，以及早期 EXEC=24 / 91 SHORT 组件。
- **设计改进**：`312` 事前取消 DEV 早停，盲测**必跑一次**，
  `316` 是纯完整性门（{GATE['n_pass']}/{GATE['n_checks']}），
  消除选择性报告偏差；{SPEC['seed_scan']['n_new_seeds']} 个全新 seed，
  历史 {SPEC['seed_scan']['n_historical_declared_seeds']} 个 seed 零重叠。
- **环境事故如实披露**：首次启动 BLAS 线程超订阅
  （{ENV['incident']['observed_threads_total']} 线程 / {ENV['incident']['host_cores']} 核 /
  load {ENV['incident']['observed_load_average']}），无 episode 完成、无结果残留；
  `323` 在重跑前写入证书，加单线程上限原样重跑，seed/判据/Tier 全未改。
- **真实 episode**：CAL {SPEC['seeds']['n_cal']} + DEV {SPEC['seeds']['n_dev']}
  + 盲测 {SPEC['seeds']['n_blind']}（各 OFF/ON 配对）。
  **唯一盲测 `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['n_pass']}/5 → {CR['tier']}`**。
- **效果{sign}**；`45/60 = 75%`、第七组 Tier 1、教师 90%、
  v3.22–v3.42 全部数字与 Tier **一字未改**。CAL/DEV 不并入效应，
  确认集零接触，不回捞盲测、不追加 seed、不改判据或 Tier。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.43 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.43 新增（**真的跑了 episode 的第十八类承重范式改动 + 唯一一次预注册盲测**）：
  发现规划器把 π 消歧准确率仅 `0.50` 的硬二选一当成确定真值写进精确副本，
  改为 `s_marg = 0.5·W·φ(st_main) + 0.5·W·φ(st_alt)` 的双峰后验边缘化打分；
  `311` 新颖性证书扫 {NOV['n_scripts_scanned']} 脚本、逐条裁定
  {NOV['n_raw_hits_kept']} 条原始命中；`312` 事前冻结
  {SPEC['seed_scan']['n_new_seeds']} 个全新 seed 并**取消 DEV 早停**
  （盲测必跑一次，消除选择性报告偏差）；`313` 断言式 {DER['n_substitutions']} 处替换派生 runner，
  `{BIT['n_probe_seeds']}` seed 全曲线核对证明 OFF 逐位等价于冻结 110。
  CAL/DEV/盲测共 {SPEC['seeds']['n_cal'] + SPEC['seeds']['n_dev'] + SPEC['seeds']['n_blind']}
  个全新 seed 的真实配对 episode。唯一盲测
  `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  `{CR['tier']}`。**效果{sign}；可部署 45/60=75%、第七组 Tier 1、
  教师 90% 与全部历史数字一字未改。** 新增 4 张 300 DPI 图，Pre 扩到 55 页。
  运行环境线程超订阅事故与修正见 `v343_runtime_env_note.json`。
"""
    W(RDM, rdm)

    note = f"""

## 版本一致性说明（v3.43 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」属于各自版本当时口径，
按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **55 页**，
v3.43 新增 4 张 300 DPI PNG
（`fig_v3_v343_pbma.png`、`fig_v3_v343_blind.png`、
`ppt_v343a.png`、`ppt_v343b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.43 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 53") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 53",
                      "EXPECTED_SLIDES = 55", 1))

    for p in ARCHS:
        t = T(p)
        assert t.count("the 53-page deck") == 1, "archive deck docstring " + p
        assert t.count("ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP)") == 1, \
            "archive mechanism docstring " + p
        t = t.replace("the 53-page deck", "the 55-page deck", 1)
        t = t.replace("ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP)",
                      "ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP/PBMA)", 1)
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.42 | status 20 | README | consistency notes | "
          "118 -> 55 | archive docstring -> 55/PBMA")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
