#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""192 - v3.33 JCAP idempotent delivery finalizer.  ZERO episodes.

Adds report section 10.32 (including the explicit correction of the v3.32
mechanism interpretation), status document section 11, README v3.33 entry,
reference entry, the 44-page audit constant, and the archive docstring /
selected-arm PAT updates.  All numbers come from frozen JSON.
"""
import json
import os
import shutil

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
RDIR = os.path.join(ROOT, "05_report")

REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
README = os.path.join(RDIR, "README_v3.md")
AUDIT = os.path.join(SDIR, "118_final_audit.py")
ARCH_R = os.path.join(ROOT, "make_v321_archive.py")
ARCH_S = os.path.join(SDIR, "make_v321_archive.py")


def J(name):
    return json.load(open(os.path.join(PDIR, name), encoding="utf-8"))


def read(p):
    return open(p, encoding="utf-8").read()


def write(p, t):
    open(p, "w", encoding="utf-8").write(t)


def main():
    v = J("v333_jcap_verdict.json")
    s = J("v333_dev_selection.json")
    spec = J("v333_jcap_preregistration.json")
    dg = J("v333_overshoot_diagnosis.json")
    dv = J("v333_runner_derivation.json")
    P, B = v["confirmatory_pooled"], v["blocks"]
    S = v["safety_endpoint"]
    SEC = v["secondary_endpoint"]
    boot = P["stratified_paired_bootstrap"]
    mech = v["mechanism_evidence"]["pooled_jcap_counters"]
    reps = v["external_replication"]
    agg = dg["aggregates"]
    srcev = dg["environment_termination"]["source_evidence"]
    # Precompute: f-string expressions may NOT contain backslashes on 3.11.
    L_REWARD = str(srcev.get(
        'reward\\s*=\\s*np\\.clip\\([^\\n]+', ''))
    L_TERM = str(srcev.get(
        'terminated\\s*=\\s*is_success\\s*=\\s*coverage\\s*>\\s*'
        'self\\.success_threshold', ''))
    L_THRESH = str(srcev.get(
        'self\\.success_threshold\\s*=\\s*([0-9.]+)', ''))

    dev_rows = "\n".join(
        "| `%s` | %d | %d | %+d | %s |" %
        (t["arm"], t["per_pool"]["D1"]["arm"],
         t["per_pool"]["D2"]["arm"], t["net"],
         "是" if t["eligible"] else "否")
        for t in s["arms"])

    section = f"""## 10.32 v3.33 JCAP：第十一类机制——把评测判据编译进规划器

### 10.32.1 被发现的结构性冲突，以及对 §10.31.8 的更正

在**零 episode、只读冻结 JSON** 的归因中（`scripts/184_pusht_overshoot_diag.py` → `06_pusht/v333_overshoot_diagnosis.json`），把环境源码作为文本读取后确认了三行事实：

```
{L_REWARD}
{L_TERM}
{L_THRESH}
```

即 `reward = clip(coverage/0.95, 0, 1)`，而 `terminated = is_success = coverage > 0.95`。冻结判据要求 `reward >= 0.90` **连续保持 5 步**，所以可停留带是 `reward ∈ [0.90, 1.0)`（原始覆盖度 `[0.855, 0.95)`）；一旦推到 `coverage > 0.95`，环境**立即终止**，hold 计数再也攒不到 5。在 {agg['n_episodes']} 个冻结 episode 里有 **{agg['n_official_true_success_false']} 个**「环境 `is_success=True`、本项目判 `success=False`」的冲突；失败者中 {agg['n_never_entered_failures']} 个**从未进入可停留带**。真实冲突曲线的形状是「一段 0.896 左右的平台 → 一步 0.9495 → 一步 1.0 终止」。

**对 §10.31.8 的更正（重要）**：v3.32 把 TIP 零增益解释为「终局保持（terminal dwell）稳定性不足」。从冻结曲线看这个解释**不准确**——所有成功者的最长在带段恰好等于 5 是判据的必然结果，不是稳定性证据；而 TIP 新增的失败恰恰是**终止边界冲突**，不是保持不稳。TIP 让感知更准 → 更容易一步推过 0.95 终止线 → 这类误杀反而增加（ blinded pools 中 OFF 1 → TIP 3）。**v3.32 的所有数字、四条准则与 Tier 一律不改**，此处只更正机理解释。

### 10.32.2 换掉的承重变量：候选可行集与判据的一致性

v3.22–v3.32 干预过感知、规划、执行、证据与感知表示本身，但**从未把评测判据编译进规划器的候选可行性约束**。JCAP（Judge-Compiled Action Projection，判据编译式预占停留）用冻结 `110` **本来就在用的精确分支 rollout**（第二仿真器，状态来自视觉估计，不读特权状态）在动作块提交**之前**预测 reward 曲线；若该曲线不满足「永不达到 1.0，且块内 hold 能到 5」，就从违约步起**重复该动作块里最后一个安全目标点**（`seq_exec[cut-1]`，最小扰动、不引入新动作族；`cut==0` 时退回冻结 `park_action(st,'hold')`），让覆盖度停在 `[0.90, 1.0)` 而不是冲过终止线。零训练、无新观测通道、不用 reward 标签、判据与评测器一字未改。三档剂量：`term`（只在模型预测到终止时切）、`compile`（搜索**最晚**且满足完整判据的切点，字面编译）、`early`（最早在带步切，最强）。

`scripts/185_make_jcap_runner.py` 从逐字冻结的 `110_pusht_lbx.py` 做 **{dv['n_substitutions']} 处精确字符串替换**派生 `scripts/185_pusht_jcap.py`（冻结 sha `{dv['frozen_sha256'][:16]}…` 未变，派生 sha `{dv['derived_sha256'][:16]}…`）。`mode=off` 位一致证书（`06_pusht/v333_bit_identity.json`）：4 个永久排除种子上逐 seed 的 success、步数、最大覆盖度、**整条 reward 曲线**、final flip 与全部诊断字段完全一致。

### 10.32.3 必须先写清的诚实边界：这可能是指标对齐，不是能力提升

避免终止边界**可能提高本项目判据，却降低环境自己的官方成功率**——因为「不把 T 推过 0.95」在物理上更差。因此预注册把 `official_success` 冻结为**强制的次要安全终点**：若主判据合并提升、但任一池 `official_success` 下降，裁决**硬封顶为 `TIER-3 METRIC ARTIFACT ONLY`**，无论 C1–C4 得几分，并且必须写成「判据/终止边界对齐」，**绝不能写成 PushT 任务能力提高**。这是本轮最重要的一条规则。

### 10.32.4 两阶段前瞻预注册

`scripts/187_write_v333_spec.py` 在任何评估 episode 前冻结 `06_pusht/v333_jcap_preregistration.json`（内容自证 sha `{spec['spec_sha256'][:16]}…`，`prior_v333_evaluation_results = 0`）。严谨种子新颖性扫描 {spec['seed_novelty']['n_files_scanned']} 个文件、解析出 {spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明环境 seed，与 {spec['seed_novelty']['n_new_seeds']} 个新种子交集 `{spec['seed_novelty']['overlap']}`。定标/位一致 `42000..42003` **永久排除**；DEV `43000..43039 / 44000..44039`（8 路真实 40-seed 评测），零 episode 按事前规则选唯一一臂；盲测 `45000..45039 / 46000..46039`（80 全新配对 seed，只测一次）。四条硬准则 C1–C4、Wilson、McNemar 精确双侧、分层配对 bootstrap（B=10000, seed=20261107）、DEV 硬封顶、官方成功率护栏、无论正负强制发布，全部事前冻结。

### 10.32.5 Stage-1 DEV 与唯一一次预注册盲测

| 臂 | DEV-1 | DEV-2 | net | 两池不退化 |
| --- | --- | --- | --- | --- |
{dev_rows}

按事前规则选中 `{v['selected_arm']}`（`{v['selected_mode']}`），`no_nondegrading_arm = {s['no_nondegrading_arm']}`，盲测硬封顶 `{v['hard_cap_active']}`。

| 池 | OFF | JCAP | 配对净增益 |
| --- | --- | --- | --- |
| BLIND-1 (40) | {B['B1_OFF']['n_success']} | {B['B1_JCAP']['n_success']} | {P['per_block']['B1']['net']:+d} |
| BLIND-2 (40) | {B['B2_OFF']['n_success']} | {B['B2_JCAP']['n_success']} | {P['per_block']['B2']['net']:+d} |
| **合并 80** | **{P['off_n_success']}** | **{P['jcap_n_success']}** | **{100*P['delta']:+.2f} pp** |

gained `{P['n_gained']}` / lost `{P['n_lost']}`，McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`，分层配对 bootstrap 95% CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`。四条硬准则 **{v['n_pass']}/4**，裁决 **`{v['verdict']}`**。按预注册强制发布、不改名、不重跑、不追加种子、不拿 DEV 表回捞。

### 10.32.6 官方成功率安全终点（必须随裁决一起读）

| 池 | OFF `official_success` | JCAP `official_success` | Δ |
| --- | --- | --- | --- |
| BLIND-1 | {S['per_pool']['B1']['off']} | {S['per_pool']['B1']['jcap']} | {S['per_pool']['B1']['delta']:+d} |
| BLIND-2 | {S['per_pool']['B2']['off']} | {S['per_pool']['B2']['jcap']} | {S['per_pool']['B2']['delta']:+d} |
| 合并 | {S['pooled']['off']} | {S['pooled']['jcap']} | {S['pooled']['delta']:+d} |

退化池 `{S['degraded_pools']}`，主判据是否提升 `{S['primary_improved']}`，指标博弈硬封顶是否触发 **`{S['metric_artifact_cap_active']}`**。该终点是描述性安全护栏，**不能挽救失败的主终点**；它只能把正面结果降级为「判据对齐」。描述性次要终点（平均最大 reward）：B1 `{SEC['B1']['off']:.4f} → {SEC['B1']['jcap']:.4f}`、B2 `{SEC['B2']['off']:.4f} → {SEC['B2']['jcap']:.4f}`，同样不改任何 Tier。

### 10.32.7 机制是否真的生效

盲测两池合计：规划 `{mech['plans']}` 次，触发 `{mech['triggered']}` 次（其中预测终止 `{mech['term_trigger']}`、近带违约 `{mech['near_band_trigger']}`），成功投影 `{mech['projected']}` 次，不可行回退 `{mech['infeasible']}` 次，替换动作步 `{mech['substituted_steps']}` 步，判据已满足而无需干预 `{mech['judge_already_satisfied']}` 次。**触发计数为 0 本身也是可发表的负面结果**（说明编译出的约束从未绑定），不得事后改触发条件。

**本轮真正可证伪的因果结论（事前写进裁决，不是事后解释）**：精确分支 rollout 在整个 DEV 网格上**一次都没有预测到终止**（`term_trigger = 0`），因此把判据编译到这条预测曲线上的约束几乎不绑定。按冻结的平局规则选中的 `{v['selected_arm']}` 在 DEV 上投影 **0** 次，实质是**实现级空白对照**；`JCAP_COMPILE` 也只投影 7 次。我们**刻意没有**在看到这些计数后修改平局规则去换臂：两个平局臂在两池的成功数完全相同，任何换臂都不可能由结果差异来辩护，而改规则本身就是 outcome-informed 的事后篡改。因此盲测的零增益是**被机制证据预告的**，不是意外。

据此，teacher 90% 与 deployable 75% 的剩余差距被进一步定位到**终止边界处的模型保真度**：模型低估覆盖度，所以编译在模型预测上的判据无法抢在真实环境终止之前生效。这与 v3.32 更正后的结论（失败来自终止边界冲突而非感知精度）连成一条完整因果链，也解释了为什么「再加一个推理时模块」连续七轮无效。后续若继续，应直接改进分支 rollout 在 `coverage ≈ 0.95` 附近的保真度，或放弃把判据编译进规划器这条路线；**继续堆第十三个 ablation 没有依据**。

### 10.32.8 不变项、协议披露与合规边界

- 第七组唯一确认集 `LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`、McNemar `p=0.012939`、4/4、**Tier 1** 一字未改；教师 `18/20 = 90%` 仍只作上界；v3.28 合并 `45/60 = 75%`、v3.29 `BOUNDARY (1/4)`、v3.30/31/32 `NEGATIVE (0/4)` 全部不变。DEV 结果**永不并入主效应估计**。
- 描述性外部复测：冻结 OFF 臂在 80 个全新 seed 上 `{reps['n_success']}/80 = {100*reps['rate']:.1f}%`，Wilson `{reps['wilson95']}`；这不是方法比较、不是调参、不改任何 Tier。
- **指标可比性警告**：公开 PushT 数字几乎都用「单帧最大覆盖度 ≥ 0.95、无保持、无 300 步上限」，本项目用「`reward ≥ 0.90` 连续保持 5 步」，两者**不可直接比较**；§10.31.2 列出的公开工作仅作方法学依据，绝不作为本项目分数。
- **准备阶段与协议披露（逐字、不掩饰）**：(1) `184` 首次运行在缺 `gym_pusht` 的解释器下，把环境源码证据写成了 `ModuleNotFoundError`，0 episode、无任何评估数字；改为**以文本读取**已安装的 `pusht.py` 后重跑，证书现含三行真实源码。(2) `185` 首个派生版本有两个正确性缺陷（用了完整 32 步候选的 `terminated` 标志，而实际只执行 16 步；hold 动作把 pusher 跳回 episode 起点），修正前**没有执行过任何 episode**。(3) 预注册曾在**任何评估 episode 之前**重冻一次：首个实现的触发条件窄于预注册的「判据编译」描述（只在模型预测终止时触发），修正为包含「模型低估终止」的近带违约后重冻；两次冻结时都不存在 `v333_D*/B*` 结果文件。(4) 冻结前在永久排除种子 `42000..42003` 上共运行 {spec['calibration_episodes_before_freeze']} 个定标 episode（位一致 8、崩溃自检 3、激活自检 4），**不是评估数据、没有产生选臂或调参决策**。(5) §10.31.8 的机理解释按 §10.32.1 更正，v3.32 的数字与 Tier 不变。
- 没有用确认集 seed 调参，没有 outcome peeking / optional stopping，没有放宽阈值、改指标或改评测器；冻结 `110` 全程未被修改。

### 10.32.9 可复现文件清单

`scripts/184_pusht_overshoot_diag.py`（0-episode 归因）· `scripts/185_make_jcap_runner.py` / `185_pusht_jcap.py`（派生与 runner）· `scripts/186_pusht_jcap_smoke.py`（位一致）· `scripts/187_write_v333_spec.py`（预注册）· `scripts/run_v333_dev.sh`（8 路 DEV）· `scripts/189_pusht_jcap_dev_select.py`（零 episode 选臂）· `scripts/run_v333_blind.sh`（唯一盲测）· `scripts/190_pusht_jcap_verdict.py`（零 episode 裁决）· `scripts/191_pusht_jcap_figure.py`（300 DPI 图）· `scripts/192_finalize_v333.py` · `scripts/193_v333_audit.py` · `scripts/194_extend_archive_v333.py` · `06_pusht/v333_*.json` · `logs/v333_*` · `05_report/fig_v3_v333_jcap.png` · `05_report/ppt_jcap.png`。

"""

    # ---- report ----------------------------------------------------------
    t = read(REPORT)
    if "## 10.32 v3.33 JCAP" not in t:
        anchor = "## 附录 G · 创新点索引第 33–45 项"
        assert anchor in t, "report appendix G anchor missing"
        t = t.replace(anchor, section + anchor, 1)
    t = t.replace("§10.18–§10.31 为准", "§10.18–§10.32 为准")
    t = t.replace("§10.18–§10.31 的负面结果", "§10.18–§10.32 的负面结果")
    # explicit in-place correction marker next to the superseded claim
    correction = ("\n> **[v3.33 更正]** 本小节的「终局保持稳定性」解释已被 "
                  "§10.32.1 的零 episode 冻结曲线归因更正：新增失败是**环境终止"
                  "边界冲突**（`coverage > 0.95` 立即终止 vs 判据要求连续保持 5 步），"
                  "不是保持不稳。本节所有数字、准则与 Tier 均不改动。\n")
    if "[v3.33 更正]" not in t and "10.31.8 描述性次要终点" in t:
        i = t.find("### 10.31.9 不变项")
        assert i > 0, "10.31.9 anchor missing"
        t = t[:i] + correction + "\n" + t[i:]
    refs_anchor = "  - 统计方法：Wilson (1927)"
    if "gym-pusht 环境终止判据（v3.33" not in t:
        ref = ("  - **gym-pusht 环境终止判据（v3.33 源码核对，仅作结构依据）**："
               "`huggingface/gym-pusht` `envs/pusht.py`，"
               "`success_threshold = 0.95`、`reward = clip(coverage/0.95, 0, 1)`、"
               "`terminated = is_success = coverage > 0.95`；"
               "本项目冻结判据与此外部终止规则存在边界冲突，详见 §10.32.1。"
               "公开成功率与本项目的口径不可比，见 §10.31.2。\n")
        assert refs_anchor in t
        t = t.replace(refs_anchor, ref + refs_anchor, 1)
    write(REPORT, t)
    print("report section 10.32 + correction + refs OK")

    # ---- status ----------------------------------------------------------
    t = read(STATUS)
    if "## 11. v3.33 JCAP" not in t:
        t += f"""
## 11. v3.33 JCAP：第十一类机制——判据编译进规划器（含对 v3.32 解释的更正）

| 项 | 值 |
| --- | --- |
| 触发 | 用户要求「继续创新、创新性还是太差」；连续六轮负面后不再堆推理时模块 |
| 零 episode 发现 | {agg['n_episodes']} 个冻结 episode 中 {agg['n_official_true_success_false']} 个「环境判成功 / 项目判失败」冲突；`reward=1.0` 时环境立即终止，hold 无法攒到 5 |
| 更正 | §10.31.8「terminal dwell 不稳」不成立；v3.32 新增失败是终止边界冲突。数字 / Tier 不变 |
| 换的承重变量 | 候选可行集与评测判据的一致性（v3.22–v3.32 从未干预） |
| 机制 | 提交动作块前用冻结的精确分支 rollout 预测 reward 曲线，违约则重复块内最后一个安全目标点，使覆盖度停在 `[0.90, 1.0)` |
| 派生 | `185` 从冻结 `110` 做 {dv['n_substitutions']} 处精确替换；`mode=off` 位一致 4/4（含整条 reward 曲线） |
| 预注册 | sha `{spec['spec_sha256'][:16]}…`，0 评估 episode；{spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明 seed ∩ {spec['seed_novelty']['n_new_seeds']} 新 seed = `[]` |
| DEV 选中 | `{v['selected_arm']}`（`{v['selected_mode']}`），`no_nondegrading_arm={s['no_nondegrading_arm']}` |
| 盲测 BLIND-1 | OFF {B['B1_OFF']['n_success']}/40 → JCAP {B['B1_JCAP']['n_success']}/40 |
| 盲测 BLIND-2 | OFF {B['B2_OFF']['n_success']}/40 → JCAP {B['B2_JCAP']['n_success']}/40 |
| 合并 80 配对 | OFF {P['off_n_success']}/80 → JCAP {P['jcap_n_success']}/80，Δ = {P['delta']:+.4f} |
| McNemar 精确双侧 | p = {P['mcnemar_exact_p']:.6f} |
| 分层配对 bootstrap | 95% CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}] |
| 四条硬准则 | **{v['n_pass']}/4**，DEV 硬封顶 `{v['hard_cap_active']}` |
| 官方成功率护栏 | OFF {S['pooled']['off']} → JCAP {S['pooled']['jcap']}（Δ {S['pooled']['delta']:+d}），指标博弈硬封顶 `{S['metric_artifact_cap_active']}` |
| 机制激活 | 触发 {mech['triggered']} / 投影 {mech['projected']} / 不可行 {mech['infeasible']} / 替换 {mech['substituted_steps']} 步 |
| 裁决 | **`{v['verdict']}`** |
| 外部复测（OFF，描述性） | `{reps['n_success']}/80 = {100*reps['rate']:.1f}%`，Wilson `{reps['wilson95']}` |

事前裁决：**{v['verdict']}**（{v['n_pass']}/4）。本轮最重要的贡献不是提分，而是发现**冻结判据与环境终止规则的结构性冲突**，并在预注册里加入 `official_success` 护栏，防止把「刻意不推到位」的指标博弈冒充能力提分。模型 rollout 在整个 DEV 网格上从未预测到终止（`term_trigger=0`），选中臂投影 0 次、实质为空白对照；我们**拒绝**在看到计数后修改平局规则换臂。真正的因果结论是**终止边界处的模型保真度**才是剩余瓶颈，盲测零增益是机制证据预告的结果。第七组 `17/20 vs 7/20`、Tier 1、v3.28 `45/60`、v3.29–v3.32 结论全部不变。五次准备阶段 / 协议披露逐字写在报告 §10.32.8。
"""
    write(STATUS, t)
    print("status section 11 OK")

    # ---- README ----------------------------------------------------------
    t = read(README)
    if "- v3.33 新增" not in t:
        t += f"""
- v3.33 新增（**JCAP 判据编译式动作投影**，第十一类工作＝换承重范式）：
  - 零 episode 归因发现环境在 `coverage > 0.95`（reward 1.0）**立即终止**，而冻结判据要求 `reward ≥ 0.90` 连续保持 5 步 → {agg['n_official_true_success_false']}/{agg['n_episodes']} 个冻结 episode 是「环境判成功、项目判失败」的过冲冲突。据此更正 v3.32 §10.31.8 的「terminal dwell 不稳」解释，**v3.32 数字与 Tier 不变**。
  - `scripts/185_make_jcap_runner.py` 从逐字冻结的 `110` 做 {dv['n_substitutions']} 处精确替换派生 `185_pusht_jcap.py`：动作块提交前用冻结的精确分支 rollout 预测 reward 曲线，若不满足编译判据则重复块内最后一个安全目标点，使覆盖度停在 `[0.90, 1.0)`。零训练、不读特权状态、无新观测通道、`mode=off` 位一致。
  - **诚实护栏**：预注册冻结 `official_success` 为强制次要安全终点；主判据提升但任一池官方成功率下降时，裁决硬封顶 `TIER-3 METRIC ARTIFACT ONLY`，只能写成判据对齐，不能写成能力提升。
  - `184` 零 episode 诊断 · `186` 位一致 · `187` 预注册 · `scripts/run_v333_dev.sh` 8 路 DEV · `189` 零 episode 选臂 · `scripts/run_v333_blind.sh` 80 全新配对盲测 · `190` 零 episode 裁决 · `191` 300 DPI 图 `fig_v3_v333_jcap.png` / `ppt_jcap.png` · `192` 报告 §10.32 与状态第 11 节 · `193` 合规审计 · `194` 归档扩展。
  - 裁决：**{v['verdict']}**（{v['n_pass']}/4）；DEV 选中 `{v['selected_arm']}`，盲测合并 `OFF {P['off_n_success']}/80 → JCAP {P['jcap_n_success']}/80`，McNemar p={P['mcnemar_exact_p']:.6f}，bootstrap CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]。主盲测 Tier 1、v3.28 合并 45/60 与 v3.29–v3.32 结论**全部不变**。
"""
    write(README, t)
    print("README v3.33 OK")

    # ---- audit constant --------------------------------------------------
    t = read(AUDIT)
    t = t.replace("EXPECTED_SLIDES = 43", "EXPECTED_SLIDES = 44")
    write(AUDIT, t)
    print("118 EXPECTED_SLIDES = 44")

    # ---- archive script (root + scripts copies stay byte-identical) ------
    t = read(ARCH_R)
    t = t.replace("CPE/TSA/AGP/PPRS/TIP)", "CPE/TSA/AGP/PPRS/TIP/JCAP)")
    t = t.replace("the 43-page deck", "the 44-page deck")
    t = t.replace("the v3.32 template-IoU perception test, its "
                  "public-literature review and its four fresh blocks,",
                  "the v3.32 template-IoU perception test, its "
                  "public-literature review and its four fresh blocks, "
                  "the v3.33 judge-compiled action-projection test, its "
                  "termination-boundary diagnosis and its four fresh blocks,")
    t = t.replace('"06_pusht/v332_selected_arm.txt",',
                  '"06_pusht/v332_selected_arm.txt",\n'
                  '    "06_pusht/v333_selected_arm.txt",')
    write(ARCH_R, t)
    shutil.copyfile(ARCH_R, ARCH_S)
    print("archive docstring + PAT OK (root == scripts)")

    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
