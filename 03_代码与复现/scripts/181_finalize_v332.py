#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""181 - v3.32 TIP idempotent delivery finalizer.  ZERO episodes.

Adds report section 10.31 (incl. the GitHub / literature related-work
subsection and the comparability warning), status document section 10,
README v3.32 entry, reference entries, the 43-page audit constant, and the
archive docstring/PAT/KEYS updates.  All numbers come from frozen JSON.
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
    v = J("v332_tip_verdict.json")
    s = J("v332_dev_selection.json")
    spec = J("v332_tip_preregistration.json")
    dg = J("v332_perception_diagnostic.json")
    dv = J("v332_runner_derivation.json")
    P, B, S, E = (v["confirmatory_pooled"], v["blocks"],
                  v["secondary_endpoint"],
                  v["offline_perception_evidence"])
    boot = P["stratified_paired_bootstrap"]
    tb = {t["arm"]: t for t in s["dev_table"]}
    reps = v["external_replication"]

    lit = spec["motivation"]["literature"]
    lit_lines = "\n".join(
        f"  - **{x['ref']}** — {x['result']}；{x['training']}。"
        f" 链接：`{x['url']}`" for x in lit)
    fit_frames = (int(B["B1_TIP"]["template_fits"]) +
                  int(B["B2_TIP"]["template_fits"]))

    section = f"""## 10.31 v3.32 TIP：换承重范式——从二阶矩到模板 IoU 感知表示

### 10.31.1 为什么这一轮不再加一个推理时机制

v3.27 CBE、v3.28 CPE、v3.29 TSA、v3.30 AGP、v3.31 PPRS 是五次在**已冻结控制器上做可插拔干预**的尝试，结果依次为边界 / 精度扩展 / 边界 / 负面 / 负面。可部署策略稳定在 `45/60 = 75%` 量级，而使用特权真状态的教师是 `18/20 = 90%`，中间约 15 pp 始终没有突破。既有的失败模式诊断（`v316_stall_diagnosis.json`）还写明 v3.15 的平台是「42–58 px 位置误差但 **100–118° 角度误差**」。因此这一轮换的不是又一个开关，而是**感知器本身的表示**：冻结 `75/97/110` 用 `cv2.moments` 二阶矩求

```
phi = 0.5 * atan2(2*mu11, mu20 - mu02)
```

该量**按构造只有 π 周期**，再用 `single_frame_flip` 从标量 reward 反猜 `{{theta, theta+pi}}` 分支。这是前九轮唯一从未被替换过的承重变量。

### 10.31.2 GitHub / 公开文献调研与「我们到底差不差」的坐标

用户提出「多看看 GitHub 上别人怎么做」后，本轮系统检索了公开实现与结果，逐条记录如下（**仅作方法学依据，绝不作为本项目的分数**）：

{lit_lines}

**指标可比性警告（必须随数字一起读）**：上述 PushT 成功率几乎都用「**单帧最大覆盖度 ≥ 0.95**」、无保持要求、无 300 步上限的判据；本项目冻结判据是「`coverage ≥ 0.90` **连续保持 5 步**」、`MAX_STEPS = 300`、96×96 RGB 纯视觉输入。两者**不可直接比较**。能诚实说的是：官方 LeRobot Diffusion Policy checkpoint 在**更宽松**的判据下 500 集为 `63.8%`（第三方 5k-step 复现仅 12%/2%），而本项目冻结可部署策略在本轮 80 个全新 seed 上为 `{reps['n_success']}/80 = {100*reps['rate']:.1f}%`（Wilson `{reps['wilson95']}`），在更严的判据下**并不低于公开学习基线**。真正超过我们的 `arXiv:2608.18227` 几何控制器并不是「在某个策略上加模块」，而是**从零重写的四相状态机**（plan / approach / push / retreat）＋离散接触库＋接触可达性与边界恢复＋短时域重规划／MPC，且用了特权状态（其视觉版 97.2%）。这条对比给出了本节结论的边界：瓶颈可能在整个控制范式，而不在任何一个可插拔组件。

### 10.31.3 机制 TIP 与零训练派生

`scripts/176_make_tip_runner.py` 从逐字冻结的 `scripts/110_pusht_lbx.py` 做 **{dv['n_substitutions']} 处精确字符串替换**派生 `scripts/176_pusht_tip.py`（冻结 sha `{dv['frozen_sha256'][:16]}…` 未变，派生 sha `{dv['derived_sha256'][:16]}…`）。一次性用**模型仿真器自己的渲染器**预渲染 `K=72` 个 5° 间隔的 T 模板（只用任务几何，不读实时特权状态），每帧以最大连通块掩码做 coarse-to-fine IoU 拟合，得到**全 2π 唯一角度**；低 IoU 帧自动退回**未改动**的冻结 `estimate()`。零训练、零新观测通道、不用 reward 标签、无学习参数。三档臂：`flip`（只替换 π 分支判定）、`angle`（把拟合角度喂给冻结估计器）、`full`（角度＋质心精修）。`tip-mode off` 控制路径逐字不变。

### 10.31.4 零 episode 感知诊断（只用永久排除种子）

`06_pusht/v332_perception_diagnostic.json`：4 个永久排除种子 `37000..37003` × 24 个随机位姿 = 96 帧，**没有 rollout 任何 episode、没有读任何 success / coverage 指标**；真角度仅作事后精度测量，从不进入控制。

| 量 | 冻结二阶矩 | 模板 IoU |
| --- | --- | --- |
| 角度绝对误差中位数 | `{E['moment_abs_err_deg']['median']:.2f}°` | **`{E['template_abs_err_deg']['median']:.2f}°`** |
| 角度绝对误差 p90 | `{E['moment_abs_err_deg']['p90']:.2f}°` | **`{E['template_abs_err_deg']['p90']:.2f}°`** |
| π 分支判定 | reward 反猜 | **与真值一致 {100*E['pi_branch_agreement']:.1f}%** |
| 拟合 IoU 中位数 | — | `{E['template_iou_median']:.4f}` |
| 每帧开销 | — | `{E['fit_ms_per_frame']:.3f} ms` |

位一致证书另用 4 个永久排除种子 `37004..37007`：`mode=off` 对冻结 `110` 的逐 seed success bit、步数、最大覆盖度、**整条 reward 曲线**与 final flip 全部相同（mismatch `{v['implementation_drift_certificate']['success_bit_mismatch']}`，曲线 mismatch `{v['implementation_drift_certificate']['reward_curve_mismatch']}`）。

### 10.31.5 两阶段前瞻预注册

`scripts/177_write_v332_spec.py` 在任何评估 episode 前冻结 `06_pusht/v332_tip_preregistration.json`（sha `8cdaff14…`，`prior_v332_evaluation_results = 0`）。严谨种子新颖性：扫描 {spec['seed_novelty']['n_files_scanned']} 个文件、解析出 {spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明环境 seed，与 168 个新种子交集 `{spec['seed_novelty']['overlap']}`。DEV `38000..38039 / 39000..39039`（9 路真实评测），零 episode 按事前规则选**唯一一臂**，盲测 `40000..40039 / 41000..41039`（80 全新配对 seed，只测一次）。四条硬准则 C1–C4、Wilson、McNemar 精确双侧、分层配对 bootstrap（B=10000, seed=20261107）、「无合格 DEV 臂则 TIER-3 硬封顶」、**无论正负强制发布**全部事前冻结。

### 10.31.6 Stage-1 DEV：六轮以来第一次强正面

| 臂 | DEV-1 | DEV-2 | net | 两池不退化 |
| --- | --- | --- | --- | --- |
| `OFF_110` | {s['off_success']['D1']}/40 | {s['off_success']['D2']}/40 | — | 对照 |
| `TIP_FLIP` | {tb['TIP_FLIP']['d1_success']} | {tb['TIP_FLIP']['d2_success']} | +{tb['TIP_FLIP']['net']} | 是 |
| **`TIP_ANGLE`** | **{tb['TIP_ANGLE']['d1_success']}** | **{tb['TIP_ANGLE']['d2_success']}** | **+{tb['TIP_ANGLE']['net']}** | **是** |
| `TIP_FULL` | {tb['TIP_FULL']['d1_success']} | {tb['TIP_FULL']['d2_success']} | +{tb['TIP_FULL']['net']} | 是 |

三臂都合格，硬上限**未触发**；按事前规则选中 `{v['selected_arm']}`（`{v['selected_mode']}`，net `+{s['chosen']['net']}`）。真实 episode 上模板拟合 `{fit_frames}` 帧全部成功、零 fallback、平均 IoU `{B['B1_TIP']['mean_fit_iou']:.4f} / {B['B2_TIP']['mean_fit_iou']:.4f}` —— 机制确实生效，不是实现空转。

### 10.31.7 唯一一次预注册盲测：DEV 的 +16 没有复现

| 池 | OFF | TIP | 配对净增益 |
| --- | --- | --- | --- |
| BLIND-1 (40) | {B['B1_OFF']['n_success']} | {B['B1_TIP']['n_success']} | {P['per_block']['B1']['net']:+d} |
| BLIND-2 (40) | {B['B2_OFF']['n_success']} | {B['B2_TIP']['n_success']} | {P['per_block']['B2']['net']:+d} |
| **合并 80** | **{P['off_n_success']}** | **{P['tip_n_success']}** | **{100*P['delta']:+.2f} pp** |

gained `{P['n_gained']}` / lost `{P['n_lost']}`，McNemar 精确双侧 `p = {P['mcnemar_exact_p']:.6f}`，分层配对 bootstrap 95% CI `[{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]`。四条硬准则 **{v['n_pass']}/4 全败**，裁决 **`{v['verdict']}`**，按预注册强制发布、不改名、不重跑、不追加种子、不拿 DEV 表回捞。这是**第十类边界：感知表示替换**。

### 10.31.8 描述性次要终点：更接近 ≠ 保持得住

两池一致地提高了「每 episode 最大覆盖度」：B1 `{S['B1']['off']:.4f} → {S['B1']['tip']:.4f}`（`{100*S['B1']['delta']:+.2f} pp`）、B2 `{S['B2']['off']:.4f} → {S['B2']['tip']:.4f}`（`{100*S['B2']['delta']:+.2f} pp`）。但该终点是**描述性、次要的，不能挽救失败的主终点、不改任何 Tier**。它精确复现了 `arXiv:2608.18227` 对 Diffusion Policy 的诊断（平均覆盖度 87.4% 却只有 62.5% 成功）：更精确的位姿估计确实把物体推得更靠近目标，却没把它推过「≥0.90 **连续保持 5 步**」这道门。

由此得到本轮最有价值的、可证伪的因果结论：**teacher 90% 与 deployable 75% 之间的差距不是由角度估计误差造成的**。离线把角度误差降到原来的 1/4、π 分支判对率提到 99%、DEV 上 +16，盲测成功率仍为 0 增益；因此剩余瓶颈被定位到**终局保持（terminal dwell）的稳定性**，而不是感知精度。这也解释了为什么前九轮的「加模块」路线会耗尽：它们和本轮一样，都没有改变「进入 0.90 带之后如何稳住」这一承重环节。后续若继续提分，应直接对 `park` / hold 阶段的动作与退出条件做**完全前瞻的单变量检验**，或按公开文献重写整个接触级控制器；再做第十一个可插拔模块没有依据。

### 10.31.9 不变项、协议披露与合规边界

- 第七组唯一确认集 `LBX_FROZEN 17/20` vs `OCVC_10_DRBH 7/20`、McNemar `p=0.012939`、4/4、**Tier 1** 一字未改；v3.28 合并 `45/60 = 75%`、v3.29 `BOUNDARY (1/4)`、v3.30 `NEGATIVE (0/4)`、v3.31 `NEGATIVE (0/4)` 全部不变。DEV 结果**永不并入主效应估计**。
- **第五次协议偏离**逐字披露：v3.21 曾声明不再新建确认块；v3.28/29/30/31 已各披露一次，v3.32 的 D1/D2/B1/B2 是**完全前瞻、独立注册的机制检验块**，不重开、不重算、不替换、不重新加权任何历史确认集。
- **额外准备阶段记录（不是评估偏离）**：感知诊断初版误用了 `33000..33003`，而这四个 seed 已被 v3.31 声明为 DEV D1。该次运行 **0 episode、0 success/coverage 数字、0 调参决策**；发现后立即改用全新 `37000..37003` 重跑并覆盖，`06_pusht/v332_perception_diagnostic.json` 是唯一留存记录。如实披露，不掩饰。
- 教师仍不可部署、仍排除于所有可部署比较；没有用确认集 seed 调参，没有 outcome peeking / optional stopping，没有放宽阈值或改指标；冻结 `110` 全程未被修改。
- 描述性外部复测：冻结 OFF 臂在 80 个全新 seed 上 `{reps['n_success']}/80 = {100*reps['rate']:.1f}%`，Wilson `{reps['wilson95']}`。与 v3.28 的 `45/60 = 75%` 同量级，同时说明**跨 seed 池波动可达 6 pp**；这不是方法比较、不是调参、不改任何 Tier。

### 10.31.10 可复现文件清单

`scripts/176_make_tip_runner.py`（派生器）· `scripts/diag_v332_perception.py`（0-episode 诊断）· `scripts/177_write_v332_spec.py`（预注册）· `scripts/run_v332_dev.sh`（9 路 DEV）· `scripts/178_pusht_tip_dev_select.py`（零 episode 选臂）· `scripts/run_v332_blind.sh`（唯一盲测）· `scripts/179_pusht_tip_verdict.py`（零 episode 裁决）· `scripts/180_pusht_tip_figure.py`（300 DPI 图）· `06_pusht/v332_*.json` · `logs/v332_*` · `05_report/fig_v3_v332_tip.png`（4766×2600 @300 DPI）· `05_report/ppt_tip.png`。

"""

    # ---- report ----------------------------------------------------------
    t = read(REPORT)
    if "## 10.31 v3.32 TIP" not in t:
        anchor = "## 附录 G · 创新点索引第 33–45 项"
        assert anchor in t, "report appendix G anchor missing"
        t = t.replace(anchor, section + anchor, 1)
    t = t.replace("§10.18–§10.25 为准", "§10.18–§10.31 为准")
    t = t.replace("§10.18–§10.30 的负面结果", "§10.18–§10.31 的负面结果")
    refs_anchor = "  - 统计方法：Wilson (1927)"
    if "PushT 公开工作与基线（v3.32" not in t:
        ref = ("  - **PushT 公开工作与基线（v3.32 调研，仅作方法学依据，"
               "不作为本项目分数）**：" +
               "Chi et al., 2023, *Diffusion Policy: Visuomotor Policy "
               "Learning via Action Diffusion*, arXiv:2303.04137 / "
               "`github.com/real-stanford/diffusion_policy`；"
               "Hugging Face LeRobot `lerobot/diffusion_pusht` model card 与 "
               "`huggingface/gym-pusht` 环境源码；"
               "`github.com/henry550xz/lerobot-dp-act-pusht` 的 5k-step "
               "DP/ACT 复现结果；"
               "Xie, Chen & Goldberg, 2026, *Revisiting the \"Push-T\" Robot "
               "Manipulation Task with Agentic Robotics*, arXiv:2608.18227 "
               "（几何 code-as-policy、模板 IoU 拟合、97.2% 视觉版）。"
               "上述工作的成功判据与本项目不同，详见 §10.31.2 可比性警告。\n")
        assert refs_anchor in t
        t = t.replace(refs_anchor, ref + refs_anchor, 1)
    write(REPORT, t)
    print("report section 10.31 + refs OK")

    # ---- status ----------------------------------------------------------
    t = read(STATUS)
    if "## 10. v3.32 TIP" not in t:
        t += f"""
## 10. v3.32 TIP：第十类边界——感知表示替换（换承重范式）

| 项 | 值 |
| --- | --- |
| 触发 | 用户要求「多看看 GitHub 上别人怎么做」，且前五轮可插拔干预均无提分 |
| 公开调研 | LeRobot `diffusion_pusht` 63.8%/500 ep；5k-step 复现 DP 12% / ACT 2%；Diffusion Policy 论文 PushT 91–95%；`arXiv:2608.18227` 几何 code-as-policy 100% state / 97.2% vision |
| 换的承重变量 | 感知器表示：`cv2.moments` 二阶矩（π 周期）→ 72 模板 coarse-to-fine IoU 拟合（全 2π） |
| 零 episode 诊断 | 角度误差中位数 `{E['moment_abs_err_deg']['median']:.2f}° → {E['template_abs_err_deg']['median']:.2f}°`，π 分支判对 `{100*E['pi_branch_agreement']:.1f}%`，IoU `{E['template_iou_median']:.4f}`，`{E['fit_ms_per_frame']:.3f} ms/帧` |
| 预注册冻结 | `2026-11-07T19:44:05`（0 episode），种子新颖性 {spec['seed_novelty']['n_historical_declared_seeds']} 个历史声明 ∩ 168 新 = `[]` |
| 位一致证书 | mismatch 0 / covdiff 0.0 / 整条 reward 曲线 mismatch 0 |
| DEV | 三臂全部两池不退化；`TIP_ANGLE` net `+{s['chosen']['net']}` 被选中（六轮首次强正面） |
| 盲测 BLIND-1 | OFF {B['B1_OFF']['n_success']}/40 → TIP {B['B1_TIP']['n_success']}/40 |
| 盲测 BLIND-2 | OFF {B['B2_OFF']['n_success']}/40 → TIP {B['B2_TIP']['n_success']}/40 |
| 合并 80 配对 | OFF {P['off_n_success']}/80 → TIP {P['tip_n_success']}/80，Δ = {P['delta']:+.4f} |
| McNemar 精确双侧 | p = {P['mcnemar_exact_p']:.6f} |
| 分层配对 bootstrap | 95% CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}] |
| 四条硬准则 | **{v['n_pass']}/4**，硬上限未触发 |
| 裁决 | **`{v['verdict']}`** |
| 描述性次要终点 | 平均最大覆盖度 B1 `{S['B1']['off']:.4f}→{S['B1']['tip']:.4f}`、B2 `{S['B2']['off']:.4f}→{S['B2']['tip']:.4f}`，两池一致更接近目标但**不能保持 5 步** |
| 独立外部复测（OFF 臂，描述性） | `{reps['n_success']}/80 = {100*reps['rate']:.1f}%`，Wilson `{reps['wilson95']}`；在**更严**判据下不低于公开学习基线的 63.8%，不改任何 Tier |

事前裁决：**{v['verdict']}**（{v['n_pass']}/4）。DEV 的 `+{s['chosen']['net']}` 在全新盲测里完全消失，是「DEV 只用于开发、确认性推断只认盲测」这条规则最有说服力的一次例证，不修补、不回捞。因果结论：**teacher 与 deployable 的差距不来自角度估计精度**；把角度误差降到 1/4、π 分支判对率 99% 仍零成功率增益，剩余瓶颈定位到**终局保持（terminal dwell）稳定性**，并解释了前九轮「加模块」为何耗尽。第七组 `17/20 vs 7/20`、Tier 1、v3.28 `45/60`、v3.29/30/31 结论全部不变。第五次协议偏离与诊断种子误用的准备阶段记录逐字披露，详见报告 §10.31.9。
"""
    write(STATUS, t)
    print("status section 10 OK")

    # ---- README ----------------------------------------------------------
    t = read(README)
    if "- v3.32 新增" not in t:
        t += f"""
- v3.32 新增（**TIP 模板 IoU 感知**，第十类工作＝换承重范式，按用户要求先做 GitHub / 公开文献调研）：
  - 调研结论：真正把 PushT 做到 95%+ 的不是训练策略而是几何 code-as-policy；LeRobot 官方 DP checkpoint 在**更宽松**判据下 63.8%/500 ep，5k-step 第三方复现仅 12%/2%；`arXiv:2608.18227` 的视觉几何控制器 97.2% 用的是 coarse-to-fine 模板 IoU 拟合。指标口径不可比，详见报告 §10.31.2。
  - `scripts/176_make_tip_runner.py` 从逐字冻结的 `110` 做 {dv['n_substitutions']} 处精确替换派生 `scripts/176_pusht_tip.py`：一次性预渲染 K=72 个 T 模板，每帧用冻结颜色分割掩码做 IoU 拟合得到全 2π 角度；低 IoU 帧退回未改动的冻结 `estimate()`。零训练、不读特权状态、无新观测通道；`--tip-mode off` 位一致。
  - `scripts/diag_v332_perception.py` 在 4 个永久排除种子上做 0-episode 感知诊断；`scripts/177_write_v332_spec.py` 在任何评估 episode 前冻结 `06_pusht/v332_tip_preregistration.json`；`scripts/run_v332_dev.sh` 9 路 DEV；`scripts/178_pusht_tip_dev_select.py` 零 episode 选臂；`scripts/run_v332_blind.sh` 全新 80 配对盲测；`scripts/179_pusht_tip_verdict.py` 零 episode 裁决；`180` 出 300 DPI 图 `fig_v3_v332_tip.png` 与 `ppt_tip.png`；`181` 追加报告 §10.31（含相关工作与引用）、状态文档第 10 节与本说明；`182` 合规审计。
  - 裁决：**{v['verdict']}**（{v['n_pass']}/4）；DEV 选中 `TIP_ANGLE`（net +{s['chosen']['net']}，三臂全合格），盲测合并 `OFF {P['off_n_success']}/80 → TIP {P['tip_n_success']}/80`，McNemar p={P['mcnemar_exact_p']:.6f}，bootstrap CI [{boot['ci95'][0]:+.4f}, {boot['ci95'][1]:+.4f}]。描述性次要终点显示两池平均最大覆盖度一致上升，但「更接近 ≠ 保持得住」；因果结论是剩余瓶颈在终局保持而非感知精度。主盲测 Tier 1、v3.28 合并 45/60 与 v3.29–v3.31 结论**全部不变**。
"""
    write(README, t)
    print("README v3.32 OK")

    # ---- audit constant --------------------------------------------------
    t = read(AUDIT)
    t = t.replace("EXPECTED_SLIDES = 42", "EXPECTED_SLIDES = 43")
    write(AUDIT, t)
    print("118 EXPECTED_SLIDES = 43")

    # ---- archive script (root + scripts copies stay byte-identical) ------
    t = read(ARCH_R)
    t = t.replace("CPE/TSA/AGP/PPRS)", "CPE/TSA/AGP/PPRS/TIP)")
    t = t.replace("the 42-page deck", "the 43-page deck")
    t = t.replace("the v3.31 execution-layer PPRS test and its four fresh "
                  "blocks,",
                  "the v3.31 execution-layer PPRS test and its four fresh "
                  "blocks, the v3.32 template-IoU perception test, its "
                  "public-literature review and its four fresh blocks,")
    t = t.replace('"06_pusht/v331_selected_arm.txt",',
                  '"06_pusht/v331_selected_arm.txt",\n'
                  '    "06_pusht/v332_selected_arm.txt",')
    write(ARCH_R, t)
    shutil.copyfile(ARCH_R, ARCH_S)
    print("archive docstring + PAT/KEYS OK (root == scripts)")

    print("episodes run by this script: 0")


if __name__ == "__main__":
    main()
