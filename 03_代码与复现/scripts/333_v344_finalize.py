#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""333 - v3.44 documentation finalizer.  ZERO episodes.

Inserts report 10.43 (the TDB load-bearing-surface change and its ONE
pre-registered blind test), appends status 21, README bullet, append-only
version-consistency notes, bumps EXPECTED_SLIDES 55 -> 57 and the archive
docstring.  Every number is read from frozen v3.44 certificates; no result
value is typed by hand.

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


NOV = J("v344_tdb_novelty_certificate.json")
SPEC = J("v344_tdb_preregistration.json")
DESC = J("v344_dev_descriptive.json")
GATE = J("v344_stage2_gate.json")
BIT = J("v344_bit_identity_check.json")
DER = J("v344_runner_derivation.json")
INC = J("v344_asset_generation_incident.json")
BOOT = J("v344_boot_library_certificate.json")
TEACHER = J("v344_teacher_library_certificate.json")
V = J("v344_verdict.json")
P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

assert V["episodes_run_by_this_script"] == 0
assert SPEC["episodes_run"] == 0 and NOV["episodes_run"] == 0
assert INC["effect_estimation_episodes_run_before_revision"] == 0
assert INC["outcome_data_used_to_choose_new_generator"] is False

sign = "提升" if P["delta"] > 0 else ("下降" if P["delta"] < 0 else "持平")
lo, hi = P["delta_ci_95"]

# The two asset generations each used a fresh GEN pool; the rev1 pool is
# declared in the frozen preregistration.  Its span is read, never typed.
GEN = SPEC["seeds"]["GEN_bootstrap_library"]
g0, g1 = GEN["first"], GEN["last"]
gcount = int(GEN["n"])
assert gcount == g1 - g0 + 1, "GEN pool span/count mismatch"

section = f"""

## 10.43 v3.44 TDB：把「候选动作序列来自哪份离线示范库」换为承重面 + 唯一一次预注册盲测

> **结论先行**：这一轮**确实跑了 episode**（CAL `{SPEC['seeds']['n_cal']}` +
> DEV `{SPEC['seeds']['n_dev']}` + 盲测 `{SPEC['seeds']['n_blind']}`，每阶段 OFF/ON 配对），
> 不再用零 episode 诊断收尾。承重面从「怎么给候选打分」换到
> 「候选动作序列来自哪份离线示范库」：`B_aug = UNION(官方示范库, 自举成功轨迹)`。
> 唯一一次盲测结果为 **OFF `{P['off_success']}/{P['N']}` → ON
> `{P['on_success']}/{P['N']}`，Δ `{P['delta']:+.4f}`，McNemar 精确双侧
> `p={P['mcnemar_exact_two_sided_p']:.6f}`，95% CI `[{lo:+.4f}, {hi:+.4f}]`，
> `{CR['tier']}`**。效果{sign}；历史 `45/60 = 75%`、第七组
> `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%` 与 v3.22–v3.43
> 全部数字 / Tier **一字未改**。无论结果正负，本节完整发布，不回捞盲测、
> 不追加 seed、不改判据、不改 Tier。

### 10.43.1 为什么换的是承重面，而不是第 19 个可插拔补丁

v3.22–v3.43 的 18 类机制全落在同一个平面：**怎么给候选打分 / 何时触发 /
怎么重排**。v3.43（πBMA，把 π 双假设做等权后验边缘化）改的正是「打分」，
结果为 `62/80 → 51/80`、Δ `−0.1375`、p `0.07075555`、TIER-3 NEGATIVE (1/5)；
它与更早的 17 类机制一样全部 `TIER-3`。这些改动共享一个从未被检验的隐含假设：
**候选分布 `B['acts']` 本身是给定的、不可动的**。而报告 §6.9 SCGR 已经给出
关键约束——策略是与它自己那个**有偏估计器联合标定**出来的，把真值估计灌进
感知反而让成功率下降（v3.38 感知精度假设族已 `TIER-3` 关闭），因此「把感知
做准」不是出路。本轮换承重面：**不动打分、不动触发、不动重排**，只改
`B['acts']` 的**离线来源**——在官方示范库与自举成功轨迹的并集上重建候选池。

### 10.43.2 新颖性证书：结构式扫描 + build-merge 命中逐条裁定

`324` 扫描 `{NOV['n_scripts_scanned']}` 个脚本，保留 `{NOV['n_raw_hits_kept']}` 条
原始命中，**`{NOV['n_build_merge_hits']}` 处 build-merge 命中全部逐条裁定**，
**「教师轨迹注入 LBX 示范库」`{NOV['n_teacher_traj_into_lbx_demo_lib']}` 处**、
未裁定 `{NOV['n_unresolved']}` 处，`orthogonal = {NOV['orthogonal']}`，
`episodes_run = {NOV['episodes_run']}`（零 episode）。
证书明确**不声称**以下为 TDB，逐条裁定 NOT_TDB 的历史相邻工作：
`43_smd_act`（写 `smd_teacher_data.hdf5` 后训 ACT 学生，不碰
`pusht_demos.hdf5` / `58_srh.build` / `B['acts']`）、`41/48/51` 特权教师、
`58_srh`（冻结官方库）、`64_demo_ceiling`（只读上界）、`65_gsbc`（只写几何标注）、
`11_build`（公开数据格式转换）、`314_pbma`（v3.43 改打分、库未动）、`300_v341`。
新颖性严格收窄到：**把自举成功轨迹并入离线示范库、在并集上重建 PCA 投影 +
cKDTree** 这一承重面；`novelty_scope` 仅覆盖离线示范库来源，与打分 / 触发 /
重排平面正交，不含任何打分阶段计数（本证书字段口径与上一版不同，如实说明）。

### 10.43.3 机制定义与事前预注册（rev0 → rev1，最重要的合规点）

机制：`B_aug = UNION(官方 206 条示范 / 25650 帧, 自举成功轨迹)`；在**并集**上
重建 PCA 投影与 cKDTree；`retrieve()` 与 `demo_candidates_plus()` **完全不变**；
`W`、`phi`、精确分支 rollout、动作序列、`EXEC=16`、`L=32`、KNN、判据、Tier
**一律不动**；**零个新超参**。OFF 臂调用冻结 `build()`（与
`110_pusht_lbx.py` 逐位等价），ON 臂加 `--tdb` 调用 `build_tdb()`。
runner `scripts/328_pusht_tdb.py` 由冻结 `110` 经 5 处断言式精确替换派生。

预注册：`325` rev0 → `325b` rev1，**在任何效果评测 episode 之前**完成；rev0 原文
完整保留为 `06_pusht/v344_prereg_rev0_superseded.json`。rev1 **只换离线资产
生成器**；**C1–C5、Tier 规则、统计口径、效应 seed 池、pipeline 与 rev0
逐字段一致**（这是本轮最关键的合规点，由 `330` Stage-2 完整性门逐字段核对）。
`content_self_sha256 = {SPEC['content_self_sha256'][:24]}…`；解析式扫描
`{SPEC['seed_scan']['n_files_scanned']}` 个文件、
`{SPEC['seed_scan']['n_historical_declared_seeds']}` 个历史声明 seed，新增
`{SPEC['seed_scan']['n_new_seeds']}` 个全新 seed，重叠
`{len(SPEC['seed_scan']['overlap'])}` 个、`clean = {SPEC['seed_scan']['clean']}`。

事前判据 C1–C5 逐字节冻结：`{CR['detail']['C1']}` / `{CR['detail']['C2']}` /
`{CR['detail']['C3']}` / `{CR['detail']['C4']}` / `{CR['detail']['C5']}`；
`5/5 → TIER-1`，`4/5 且 C2 → TIER-2`，其余 `TIER-3 NEGATIVE`。
固定流程事前写死：`CAL（永久排除）→ DEV（仅描述性，不是停止规则，绝不并入
效应）→ Stage-2 纯完整性门（integrity_only = {GATE['integrity_only']}，
{GATE['n_pass']}/{GATE['n_checks']} 项）→ 唯一一次盲测必跑（无论 DEV 好坏）`。
统计口径与 rev0 一致：配对 McNemar 精确双侧、α = `{P['alpha']}`；95% CI 用
不一致对上的 Clopper-Pearson 区间映射到配对差（详见 10.43.7 的口径警示）。

### 10.43.4 资产生成事故与 rev1 修订（如实披露，不是结果判定）

**rev0（废弃）**：用特权 CEM 教师 `51_pusht_cem_teacher.run` 生成，仅得到
`{INC['n_success_trajectories']}/{gcount}` 条成功轨迹、
`{INC['n_frames_generated']}` 帧 = 官方库 `{INC['fraction_of_official']:.2%}`，
median max coverage `{INC['median_max_coverage']:.4f}`。
rev0 教师库证书 `v344_teacher_library_certificate.json` 记录
`{TEACHER.get('n_success_trajectories', INC['n_success_trajectories'])}` 条成功 /
`{TEACHER.get('n_frames', INC['n_frames_generated'])}` 帧，与事故证书一致。
证书 `v344_asset_generation_incident.json` 的
`kind = {INC['kind']}`；`effect_estimation_episodes_run_before_revision =
{INC['effect_estimation_episodes_run_before_revision']}`；
`outcome_data_used_to_choose_new_generator =
{INC['outcome_data_used_to_choose_new_generator']}`。
`why_asset_unusable`：{INC['why_asset_unusable']}
**这是资产可行性失败，不是结果判定**：2% 占比会让事前 C5 几乎必然失败，
盲测无法区分「假设为假」与「机制根本没跑」，因此不具科学性；废弃发生在
任何效果评测 episode 之前，且未用任何结果数据挑选新生成器。

**rev1（现行）**：改用冻结 `110_pusht_lbx.py` 的**可部署视觉策略自举成功轨迹**
（GEN `{g0}–{g1}`，`{gcount}` 个全新 seed），得到
`{BOOT['n_success_trajectories']}/{gcount}` 条成功、`{BOOT['n_frames']}` 帧
= 官方库 `{BOOT['fraction_of_official']:.2%}`；只持久化 images / actions /
agent_pos / rewards / episode 边界，**零特权状态**
（`generator_privileged_state_used =
{BOOT['generator_privileged_state_used']}`、
`privileged_state_persisted = {BOOT['privileged_state_persisted']}`）；产物
`v344_boot_demos.hdf5`、`v344_boot_geom.npz`。
**再次强调**：从 rev0 到 rev1 只换离线资产生成器，**C1–C5 / Tier / 统计口径 /
效应 seed 池 / pipeline 一字未改**，判据文字未作任何事后修改。

### 10.43.5 runner 派生与 OFF 路径逐位等价

`DER` 用 `{DER['n_substitutions']}` 处**断言式精确替换**从冻结 `110` 派生
`328_pusht_tdb.py`（每处锚点在冻结源中恰好出现一次；
`frozen_source_sha256 = {DER['frozen_source_sha256'][:24]}…`，
`derived_sha256 = {DER['derived_sha256'][:24]}…`）。唯一的**行为**改动是
ON 臂的示范库来源（`build_tdb()`），OFF 臂仍调用冻结 `build()`。
`{BIT['n_probe_seeds']}` 个 CAL seed 上的全曲线逐项核对
（`success / steps / max_coverage / final_coverage / max_hold / n_plans /
n_aborts / n_parks / n_escapes / n_polish_wins / final_flip / cov_curve` 含 reward
曲线逐元素）给出 `identical = {BIT['identical']}`、
`n_differences = {BIT['n_differences']}`、
`derived_tdb_enabled = {BIT['derived_tdb_enabled']}`：**OFF 臂逐位等价于冻结 110**。

### 10.43.6 三阶段真实 episode（CAL / DEV 绝不并入主效应）

| 阶段 | seed | 用途 | OFF | ON | net |
|---|---|---|---|---|---|
| CAL | `{SPEC['seeds']['CAL_permanently_excluded'][0]}–{SPEC['seeds']['CAL_permanently_excluded'][1]}` | 永久排除，仅 sanity + 激活率 | `{DESC['cal']['off']}/{DESC['cal']['n']}` | `{DESC['cal']['on']}/{DESC['cal']['n']}` | `{DESC['cal']['net']:+d}` |
| DEV D1 | `{SPEC['seeds']['D1'][0]}–{SPEC['seeds']['D1'][1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D1']['off']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['on']}/{DESC['dev_pools']['D1']['n']}` | `{DESC['dev_pools']['D1']['net']:+d}` |
| DEV D2 | `{SPEC['seeds']['D2'][0]}–{SPEC['seeds']['D2'][1]}` | 描述性，非停止规则 | `{DESC['dev_pools']['D2']['off']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['on']}/{DESC['dev_pools']['D2']['n']}` | `{DESC['dev_pools']['D2']['net']:+d}` |
| **盲测 B1+B2** | `{SPEC['seeds']['B1'][0]}–{SPEC['seeds']['B2'][1]}` | **唯一效应估计** | `{P['off_success']}/{P['N']}` | `{P['on_success']}/{P['N']}` | `{P['net']:+d}` |

`cal_permanently_excluded = {DESC['cal_permanently_excluded']}`、
`DEV pooled_into_primary_effect = {DESC['pooled_into_primary_effect']}`、
`DEV can_stop_blind_test = {DESC['can_stop_blind_test']}`。
seed 全部全新：CAL `{SPEC['seeds']['CAL_permanently_excluded'][0]}–{SPEC['seeds']['CAL_permanently_excluded'][1]}`（永久排除）、
D1 `{SPEC['seeds']['D1'][0]}–{SPEC['seeds']['D1'][1]}`、
D2 `{SPEC['seeds']['D2'][0]}–{SPEC['seeds']['D2'][1]}`、
B1 `{SPEC['seeds']['B1'][0]}–{SPEC['seeds']['B1'][1]}`、
B2 `{SPEC['seeds']['B2'][0]}–{SPEC['seeds']['B2'][1]}`、
GEN `{g0}–{g1}`；共 `{SPEC['seed_scan']['n_new_seeds']}` 个新 seed，
与 `{SPEC['seed_scan']['n_historical_declared_seeds']}` 个历史声明 seed 重叠
`{SPEC['seed_scan']['overlap']}`。

### 10.43.7 唯一一次预注册盲测裁决

- 主效应：`{P['off_success']}/{P['N']} = {P['off_rate']:.4f}` →
  `{P['on_success']}/{P['N']} = {P['on_rate']:.4f}`，**Δ `{P['delta']:+.4f}`**，
  gained `{P['n_gained']}` / lost `{P['n_lost']}` / net `{P['net']:+d}`，
  不一致对 `{P['n_discordant']}`。
- 检验：配对 **McNemar 精确双侧 `p = {P['mcnemar_exact_two_sided_p']:.6f}`**
  （α = `{P['alpha']}`）；95% CI `[{lo:+.4f}, {hi:+.4f}]`，方法为
  *{P['delta_ci_method']}*。**该 CI 口径与 v3.39 等旧块使用的
  Wilson/Newcombe 口径不同，不可直接横向比较**（与 v3.43 口径相同），此处
  明确标注避免误读。
- 两池：B1 Δ `{V['pools']['B1']['delta']:+.4f}`
  （`{V['pools']['B1']['off']}→{V['pools']['B1']['on']}`），
  B2 Δ `{V['pools']['B2']['delta']:+.4f}`
  （`{V['pools']['B2']['off']}→{V['pools']['B2']['on']}`）；不做事后挑池。
- 机制激活：`plans_with_boot / plans =
  {ACT['plans_with_boot']}/{ACT['plans']} = {ACT['activation_rate']:.4f}`
  （事前阈值 `{ACT['threshold']}`）；另有 `boot_cands / total_cands =
  {ACT['boot_cands']}/{ACT['total_cands']}`。C5 为
  `plans_with_boot / plans >= 0.05`。说明自举帧**真的进入了候选池并被检索到**，
  机制不是恒等变换。
- C1–C5 判定：`{CR['results']}` → **`{CR['n_pass']}/5 → {CR['tier']}`**。
- **C5 术语迁移（如实说明，未事后改判据）**：为保持判据与 rev0 **逐字节一致**，
  C5 文字仍写 "teacher-library frame"；rev1 起实现按 **bootstrap / self-rollout
  帧**（`j >= n_official`）统计。文档与审计在此明确解释这一术语迁移，
  **绝对没有事后修改判据文字**，也没有因此放宽阈值或 Tier。

### 10.43.8 结果解释的边界

{'本轮盲测为正向结果，但只说明「把自举成功轨迹并入离线示范库、在并集上重建检索」在全新 seed 上有净收益；它不推翻此前 18 类机制的负面结论，也不改变第七组确认集的结论。' if P['delta'] > 0 else '本轮盲测未显示净收益。这不等于「离线示范库的来源不重要」：只能说明在本冻结策略、本自举轨迹、本判据下，把候选池扩到官方 + 自举并集没有转化为成功率增益。可能的解释包括自举轨迹与官方示范高度同质、并集后近邻被官方帧主导、或策略已通过与有偏估计器联合标定隐式吸收了这批候选（§6.9 SCGR）。这些是**事后解释，不是新的预注册检验**，不得据此换一个资产生成器或档位重跑。'}
无论正负，本节都坚持三条底线：**「流程全绿 / 机制激活」≠ 效果提升**；
**不把资产事故（rev0 资产可行性失败）当成结果判定**；
**不回捞盲测 / 不追加 seed / 不改判据或 Tier**。
`45/60 = 75%`、第七组 `17/20 vs 7/20`（p=0.012939，Tier 1）、教师 `90%`
与 v3.22–v3.43 全部历史数字、Tier、预注册 sha **一字未改**。
5 位组员姓名 / 学号 / 贡献占比仍是可编辑占位，未由助手代填。

### 10.43.9 图表与交付

新增 4 张 300 DPI 图：`fig_v3_v344_tdb.png`（三阶段设计 / 新颖性正交性 /
资产事故与 rev1 修订 / 完整性链与 C5 术语迁移）、
`fig_v3_v344_blind.png`（配对盲测 / 两池一致性 / C1–C5 与机制激活 /
效应量 CI）、`ppt_v344a.png` 与 `ppt_v344b.png`（Pre 大字图）。
所有结果数字由冻结证书动态读出，图经放大人工复核排版。
Pre 由 55 页扩到 **57 页**。

"""


def main():
    rep = T(REP)
    assert "## 10.43 v3.44" not in rep, "10.43 already inserted"
    anchor = "## 11. 局限"
    assert rep.count(anchor) == 1, "report anchor count"
    W(REP, rep.replace(anchor, section.lstrip("\n") + anchor, 1))

    sta = T(STA)
    assert "## 21. v3.44" not in sta, "status 21 already appended"
    sta += f"""

## 21. v3.44 TDB：**换承重面（候选动作序列的离线来源）+ 唯一一次预注册盲测**

- **承重面换了**：v3.22–v3.43 的 18 类机制全在「打分 / 触发 / 重排」上且全部
  TIER-3；本轮不动打分，只把 `B['acts']` 的离线来源换成
  `B_aug = UNION(官方示范库, 自举成功轨迹)`，在并集上重建 PCA+cKDTree，
  `retrieve()` / `demo_candidates_plus()` 不变，**零个新超参**，OFF 逐位等价冻结 110。
- **新颖性**：`324` 扫 {NOV['n_scripts_scanned']} 脚本、保留
  {NOV['n_raw_hits_kept']} 条原始命中、{NOV['n_build_merge_hits']} 处 build-merge
  逐条裁定，教师轨迹注入 LBX 库 {NOV['n_teacher_traj_into_lbx_demo_lib']} 处、
  未裁定 {NOV['n_unresolved']} 处、orthogonal={NOV['orthogonal']}、零 episode。
- **资产事故如实披露**：rev0 特权 CEM 教师仅 {INC['n_success_trajectories']}/{gcount}
  成功、{INC['n_frames_generated']} 帧（官方库 {INC['fraction_of_official']:.2%}），
  `kind = {INC['kind']}`，修订前效果 episode
  {INC['effect_estimation_episodes_run_before_revision']}、未用结果数据挑生成器。
  **这是资产可行性失败，不是结果判定**。rev1 改用可部署视觉策略自举成功轨迹，
  {BOOT['n_success_trajectories']}/{gcount} 成功、{BOOT['n_frames']} 帧
  （官方库 {BOOT['fraction_of_official']:.2%}），零特权状态；
  **C1–C5 / Tier / 统计 / seed 池 / pipeline 一字未改**。
- **设计**：`325` rev0 → `325b` rev1 在任何效果 episode 之前完成；
  {SPEC['seed_scan']['n_new_seeds']} 个全新 seed 与历史
  {SPEC['seed_scan']['n_historical_declared_seeds']} 个零重叠；
  固定流程 CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门
  （{GATE['n_pass']}/{GATE['n_checks']}）→ 唯一盲测必跑。
- **真实 episode**：CAL {SPEC['seeds']['n_cal']} + DEV {SPEC['seeds']['n_dev']}
  + 盲测 {SPEC['seeds']['n_blind']}（各 OFF/ON 配对）。
  **唯一盲测 `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  95% CI `[{lo:+.4f}, {hi:+.4f}]`，`{CR['n_pass']}/5 → {CR['tier']}`**。
- **C5 术语迁移**：判据文字保留 "teacher-library frame"（逐字节不变），
  实现按 bootstrap / self-rollout 帧（j >= n_official）统计，如实说明、未事后改判据。
- **效果{sign}**；`45/60 = 75%`、第七组 Tier 1、教师 90%、
  v3.22–v3.43 全部数字与 Tier **一字未改**。流程全绿 ≠ 效果提升；
  CAL/DEV 不并入效应，确认集零接触，不回捞盲测、不追加 seed、不改判据或 Tier。
"""
    W(STA, sta)

    rdm = T(RDM)
    assert "- v3.44 新增" not in rdm, "README bullet already appended"
    rdm += f"""
- v3.44 新增（**换承重面：候选动作序列来自哪份离线示范库 + 唯一一次预注册盲测**）：
  不改打分 / 触发 / 重排，只把 `B['acts']` 的离线来源换成
  `B_aug = UNION(官方示范库, 自举成功轨迹)`，在并集上重建 PCA+cKDTree，
  `retrieve()` / `demo_candidates_plus()` 不变，零新超参，OFF 逐位等价冻结 110。
  `324` 新颖性证书扫 {NOV['n_scripts_scanned']} 脚本、
  {NOV['n_build_merge_hits']} 处 build-merge 命中逐条裁定、注入 LBX 库
  {NOV['n_teacher_traj_into_lbx_demo_lib']} 处、orthogonal={NOV['orthogonal']}。
  **资产生成事故如实披露**：rev0 特权 CEM 教师仅 {INC['n_success_trajectories']}/{gcount}
  成功 / {INC['n_frames_generated']} 帧（官方库 {INC['fraction_of_official']:.2%}），
  `kind = {INC['kind']}`，属资产可行性失败、非结果判定，修订前效果 episode
  {INC['effect_estimation_episodes_run_before_revision']}；rev1 改用可部署视觉策略
  自举成功轨迹，{BOOT['n_success_trajectories']}/{gcount} 成功 /
  {BOOT['n_frames']} 帧（官方库 {BOOT['fraction_of_official']:.2%}），零特权状态，
  且 C1–C5 / Tier / 统计 / seed 池 / pipeline 与 rev0 逐字段一致。
  `325` rev0 → `325b` rev1 在任何效果 episode 之前完成；
  {SPEC['seed_scan']['n_new_seeds']} 个全新 seed 零重叠；流程
  CAL（排除）→ DEV（描述性）→ Stage-2 纯完整性门 → 唯一盲测必跑。
  CAL/DEV/盲测共 {SPEC['seeds']['n_cal'] + SPEC['seeds']['n_dev'] + SPEC['seeds']['n_blind']}
  个全新 seed 的真实配对 episode。唯一盲测
  `{P['off_success']}/{P['N']} → {P['on_success']}/{P['N']}`，
  Δ `{P['delta']:+.4f}`，McNemar `p={P['mcnemar_exact_two_sided_p']:.6f}`，
  `{CR['tier']}`。**效果{sign}；流程全绿 ≠ 效果提升，资产事故不是结果；
  可部署 45/60=75%、第七组 Tier 1、教师 90% 与全部历史数字一字未改。**
  C5 判据文字保留 "teacher-library frame"、实现按 bootstrap 帧统计（术语迁移如实说明、
  未事后改判据）。新增 4 张 300 DPI 图，Pre 扩到 57 页。
"""
    W(RDM, rdm)

    note = f"""

## 版本一致性说明（v3.44 追加，append-only）

历史交付文档中出现的「34 页 PPT / 21 张图」「51 页」「53 页」「55 页」
属于各自版本当时口径，按「不回填历史数字」原则**保留原文不改**。当前版本以
`v321_archive_manifest.json` 的实际清单为准：Pre/PPT 为 **57 页**，
v3.44 新增 4 张 300 DPI PNG
（`fig_v3_v344_tdb.png`、`fig_v3_v344_blind.png`、
`ppt_v344a.png`、`ppt_v344b.png`）。
本节只做追加说明，不修改任何既有表格、数字或结论。
"""
    for p in (CON, CHK):
        if os.path.isfile(p):
            t = T(p)
            if "## 版本一致性说明（v3.44 追加" not in t:
                W(p, t + note)

    at = T(AUD)
    assert at.count("EXPECTED_SLIDES = 55") == 1, "118 slide constant"
    W(AUD, at.replace("EXPECTED_SLIDES = 55",
                      "EXPECTED_SLIDES = 57", 1))

    # The mechanism list in the archive docstring must end in /TDB.  The
    # exact closing text differs across the two frozen copies, so insert
    # /TDB idempotently at the list's closing paren: both files get the
    # SAME deterministic operation, keeping them byte-identical.
    mech = "ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP"
    for p in ARCHS:
        t = T(p)
        assert t.count("the 55-page deck") == 1, "archive deck docstring " + p
        assert t.count(mech) == 1, "archive mechanism docstring " + p
        t = t.replace("the 55-page deck", "the 57-page deck", 1)
        start = t.find(mech)
        close = t.find(")", start + len(mech))
        assert close != -1, "archive mechanism closing paren " + p
        if "TDB" not in t[start:close]:
            t = t[:close] + "/TDB" + t[close:]
        W(p, t)
    assert T(ARCHS[0]) == T(ARCHS[1]), "archive copies must stay identical"

    print("report 10.43 | status 21 | README | consistency notes | "
          "118 -> 57 | archive docstring -> 57/TDB")
    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
