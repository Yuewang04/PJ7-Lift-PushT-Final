#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""748 - v3.58 report + append-only authoritative documents. ZERO episodes.

The wording is generated from the FROZEN verdict, so a negative result is
published verbatim rather than narrated into a gain. Historical bytes of the
three authoritative documents are never modified (binary UTF-8 append).
"""
import os
import json
import hashlib
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
RDIR = os.path.join(ROOT, "results")
V358 = os.path.join(RDIR, "v358")
os.makedirs(V358, exist_ok=True)

DOC_REPORT = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
DOC_STATUS = os.path.join(RDIR, "FINAL_STATUS_v321.md")
DOC_README = os.path.join(RDIR, "README_v3.md")
DIAG_PATH = os.path.join(RDIR, "V358_LDP_POLICY_CLASS_REPORT.md")
ROUND_PATH = os.path.join(V358, "V358_轮次报告.md")
OUT_CERT = os.path.join(V358, "v358_docs_certificate.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


VD = J(os.path.join(PDIR, "v358_blind_verdict.json"))
PR = J(os.path.join(PDIR, "v358_preregistration.json"))
TR = J(os.path.join(PDIR, "v358_train_certificate.json"))
DV = J(os.path.join(PDIR, "v358_dev_screen.json"))
NV = J(os.path.join(PDIR, "v358_seed_novelty.json"))
FIG = J(os.path.join(V358, "v358_figure_certificate.json"))
SC = J(os.path.join(PDIR, "v358_scope_preregistration.json"))
ATT = J(os.path.join(PDIR, "v358_failure_attribution.json"))

assert FIG["n_figures"] == 7 and FIG["figure_data_rederived_and_verified"]
assert ATT["verdict_unchanged"] is True
assert ATT["policy_episodes_run_by_this_script"] == 0
assert VD["primary"]["N"] == 300
assert VD["criteria"]["n_pass"] == sum(
    bool(v) for v in VD["criteria"]["results"].values())
P = VD["primary"]
CR = VD["criteria"]
TIER = CR["tier"]
POS = TIER.startswith("TIER-1") or TIER.startswith("TIER-2")
POOLS = P["per_pool"]
RES = CR["results"]
CI = P["delta_ci_95"]

if CR["tier"] == "TIER-1":
    headline = (
        "本轮取得 **TIER-1**：在全新独立 300 seed 的唯一预注册配对盲测上，"
        "把候选动作块来源从 KNN 检索换成训练好的 conditional DDPM，"
        "相对冻结 v3.54 TIER-1 arm 产生统计显著的正向增量效应。")
    verdict_line = (
        "这是一次**可部署的增量正向效应**，但它确认的是 "
        "`POLICY_CLASS / TRAINING_OBJECTIVE` 的增量，"
        "不是 VABE 的重新确认，也不是新的绝对水平声明。")
elif CR["tier"].startswith("TIER-2"):
    headline = ("本轮为 **TIER-2**（4/5 且 C2 通过），按冻结 Tier 规则"
                "未达 TIER-1，正负如实发布。")
    verdict_line = "TIER-2 不是 TIER-1；不补 seed、不改判据、不重跑。"
else:
    headline = (
        "本轮 **没有提分**：唯一预注册盲测裁决 "
        "`%s`。第一次真换 POLICY_CLASS 也没有产生可部署的统计显著正向效应，"
        "结果按冻结规则如实发布，不补救、不叙事。" % TIER)
    verdict_line = (
        "没有新的可部署提分。训练损失下降、机制激活、审计全绿、"
        "归档 md5 一致、300 DPI 图和 PPT 补页，全部不能替代一个 "
        "C1–C5 5/5 的盲测结果。")

STRATA_ROWS = "\n".join(
    "| %s | %d | %+.4f | %d | %d |"
    % (s["stratum"], s["n"], s["delta"], s["gained"], s["lost"])
    for s in ATT["activation_strata"])

DIAG = f"""# v3.58 / LDP — 第一次真换承重面：训练生成式动作块策略

> **一句话结论**：{headline}
> 承重面 `POLICY_CLASS / TRAINING_OBJECTIVE`；这是 36 轮以来第一次不再复用
> 冻结 `110` 的 KNN 检索候选源，而是用官方 PushT 演示**真训练**一个
> conditional DDPM 动作块策略，推理只读 `96×96 RGB + agent_pos`。

`rule_sha256 (scope) = {SC['rule_sha256']}` ·
`rule_sha256 (unique prereg) = {PR['rule_sha256']}` ·
`policy episodes during training = 0` ·
`blind paired seeds = 300` ·
`total episodes = 760` ·
`裁决 = {TIER}`

---

## 1. 为什么这一轮换的是「承重面」，不是第 34 个补丁

`results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md` 用 12 轮已发布唯一
预注册盲测给出归因：**12 轮全部保持同一个冻结 `110` handcrafted planner**
（`TIER-1: 1`、`TIER-3: 11`；`C5 12/12` 说明机制全都生效，瓶颈不是没触发）。
外部 SOTA（Diffusion Policy / ACT / RTC / Tube-DP）改变的是
`POLICY_CLASS / TRAINING_OBJECTIVE / REPRESENTATION`，PJ7 从未触及。

`v3.56` §6 方向 C 明确标注「需单独授权」。用户于 2026-11-10 明确选择
「真换承重面冲新结果」，授权改变 `POLICY_CLASS / TRAINING_OBJECTIVE`。
`740` 在任何训练或统计量之前冻结范围与红线；授权文本逐字写入
`06_pusht/v358_scope_preregistration.json` 的 `authorisation` 字段。

v3.57 已经用零 episode 前提证伪并关闭了「ACID 逆动力学残差」方向：
冻结 planner 用的是同一个 pymunk 模拟器的 exact-SFC rollout，不存在
learned world model 幻觉。因此本轮不再叠 inference-time 补丁。

## 2. 承重面正交性（零 episode，源码级、如实披露）

`743` 扫描 `{NV['orthogonality']['frozen_lineage_runners_scanned']}` 个
含 `demo_candidates_plus` 的冻结血缘 runner：
**生成式动作块注入命中 = {NV['orthogonality']['hit_count']}**，
解析失败 {len(NV['orthogonality']['parse_failures'])}。
候选动作块历来只来自 `demo_candidates_plus`（官方演示 KNN 检索）
加确定性数值变换。

**但不夸大新颖性**：历史代码确实训练过网络。
`{len(NV['orthogonality']['historical_trained_net_files_ALL_DISCLOSED'])}`
个文件命中 `torch/ckpt` 字面串并全部披露：
早期 `12/13/23/43/46_pusht_*.py` 是独立 ACT 训练主线，
`266_pusht_pcd.py` 加载小 `PCDNet` 做**位姿预测（感知层）**而
`cands_a` 仍来自 KNN 检索，`242/283_pusht_*.py` 只是**注释**里引用
外部 LeRobot diffusion-policy checkpoint。
它们都没有让训练好的生成模型成为 planner 的**候选动作块来源**。

| | OFF510（冻结 v3.54 TIER-1 arm） | ON（v3.58） |
|---|---|---|
| 候选动作块来源 | KNN 检索官方演示 | KNN 检索 + 6 个训练 conditional-DDPM 采样的 32×2 块 |
| 状态估计 | 冻结 VABE-BR | **完全不变** |
| 动作值 / 专家权重 / 打分 W | 冻结 | **完全不变** |
| exact-SFC verifier | 冻结 `phi_of` + `W.dot(phi)` | **完全不变** |
| 承诺长度 / 重规划节奏 | 冻结 | **完全不变** |
| 推理可读输入 | pixels + agent_pos | pixels + agent_pos（不新增任何特权状态） |

`520_pusht_ldp.py` 由冻结 `510_pusht_vabe.py` 经 6 个精确锚点派生，
`--ldp` 关闭时字面 no-op、lazy import `torch`、独立确定性 RNG；
`06_pusht/v358_eq_off510.json` 与 `v358_eq_off520.json` 在
seed `3200000/3200001` 上 `cov_curve` 逐位一致。

## 3. 真训练（0 policy episode）

| 项目 | 值 |
|---|---|
| 数据 | 官方 LeRobot `lerobot/pusht v3` 演示，206 episodes / 25650 帧 |
| 输入 | `(25650,96,96,3)` uint8 RGB + `(25650,2)` agent_pos + actions |
| 划分 | **按 episode** 185 train / 21 val（防时间泄漏），split seed 3580001 |
| 模型 | conditional DDPM，32×2 动作块，T=1000，linear β 1e-4→0.02，DDIM 20 steps η=0 |
| 编码 | CNN 3→32→64→64 + AdaptiveAvgPool(4,4) → 128；条件 concat(img 128, pos/512 2, t_emb 32) = 162 |
| NoiseNet | 226 → 256 → 256 → 64，AdamW，lr 0.001，batch 256，40 epochs |
| 设备 | `{TR['device']}`，torch `{TR['torch_version']}` |
| 损失 | 首轮 val `{TR['first_epoch_val_loss']:.6f}` → 末轮 `{TR['last_epoch_val_loss']:.6f}`，best `{TR['best_val_loss']:.6f}` @ epoch `{TR['best_epoch']}` |
| ckpt sha256 | `{TR['checkpoint_sha256'][:24]}`… |
| policy episodes | **0** |

`741` 证书明确：**只用 TRAINING VALIDATION loss 选 checkpoint**，
架构 / epoch / lr / chunk 数都没有看过任何 episode outcome。
动作归一化 `a/256 - 1 ∈ [-1,1]`，推理逆变换并 clip 到 `[0,512]`。

## 4. 唯一前瞻预注册（跑任何盲测 episode 之前冻结）

`744` 用 hard temporal gate 断言任何 `v358_(H|DEV|B1|B2)_*` 分片、
`v358_blind_verdict.json`、`v358_dev_screen.json` 都不存在，然后
字节级锁死 17 项产物（110 / 510 / 520 / `v358_ldp.py` / ckpt /
官方 hdf5 / v353_vabe / bcp / 历史预注册与裁决 / 本轮证书），
`rule_sha256 = {PR['rule_sha256']}`。

- 主终点：**B1+B2 合并 N=300 的一次配对 McNemar exact 双尾检验**。
- `OFF510 = 510 --vabe --vabe-arm BR`（冻结 v3.54 TIER-1 arm）；
  `ON = 520 --vabe --vabe-arm BR --ldp`。
- C1–C5 与 Tier 规则**逐字沿用 v3.53**，未事后修改。
- seed 新颖性用**全历史 seed 集合**证明：`{NV['v358_seed_count']}`
  个新 seed 与 `{NV['historical_seed_count']}` 个历史 seed 值
  `overlap = {NV['overlap_count']}`（扫 {NV['historical_json_files_scanned']} 个 JSON）。
- `CAL` 永久排除；`DEV` 描述性、不是 stopping rule、不并入主效应。
- 76 个分片（H/DEV 各 4×2、B1/B2 各 15×2）**同一次批量提交、
  无中途查看、无条件分支**，因此 H/DEV 结果在物理上无法影响
  B1/B2 是否执行、怎么执行或用什么参数。

## 5. 唯一盲测结果（正负如实发布）

| 项目 | 值 |
|---|---|
| N（配对 seed） | {P['N']} |
| OFF510 成功 | {P['off_success']}/{P['N']} ({P['off_rate']:.4f}) |
| ON 成功 | {P['on_success']}/{P['N']} ({P['on_rate']:.4f}) |
| gained / lost | {P['gained']} / {P['lost']} |
| delta | {P['delta']:+.4f} |
| McNemar exact two-sided p | {P['mcnemar_exact_two_sided_p']:.8g} |
| 95% CI | [{CI[0]:.6f}, {CI[1]:.6f}] |
| policy_changed_pairs | {P['policy_changed_pairs']} |
| B1 delta / B2 delta | {POOLS['B1']['delta']:+.4f} / {POOLS['B2']['delta']:+.4f} |
| C1 / C2 / C3 / C4 / C5 | {' / '.join('PASS' if RES[k] else 'FAIL' for k in ('C1','C2','C3','C4','C5'))} |
| **Tier** | **{TIER}**（{CR['n_pass']}/5） |

{verdict_line}

**机制激活不是提分**：ON arm 有
`{VD['mechanism_activation']['on_episodes_with_LDP_picks']}/300` 个
episode 至少选中过一次 LDP 候选，累计
`{VD['mechanism_activation']['total_LDP_picks']}` 次；
这只证明训练出的块确实进入了冻结 verifier 的候选集。

**开发池（DESCRIPTIVE ONLY，非 stopping rule）**：
H `OFF {DV['pools']['H']['off_success']}/40 → ON {DV['pools']['H']['on_success']}/40`（delta {DV['pools']['H']['delta']:+.4f}）、
DEV `OFF {DV['pools']['DEV']['off_success']}/40 → ON {DV['pools']['DEV']['on_success']}/40`（delta {DV['pools']['DEV']['delta']:+.4f}）。
它们是全部分片跑完之后才计算的，不并入主效应、不用于选参、不构成 stopping rule。

## 5.1 为什么连「真换承重面」也没提分（零 episode 事后归因）

`753` 只读已发布的 76 个分片与冻结裁决，**不新增 episode、不新增 seed、
不拟合参数、不改判据、不重跑、不改变裁决**。它是事后描述性归因，
不是新结论、不是新 Tier、不是提分。

**先看方向，不是功效不足**：本轮 `delta = {P['delta']:+.4f} < 0`，
C1 要求 `delta > 0`，增加 N 不可能改变效应量的符号。
`v3.53` 的 `delta +0.1375 / p = 0.0522` 是真正欠功效近失，
所以 `v3.54` 把 N 翻倍后过线；本轮恰恰相反，是**方向性负结果**。

**机制其实大规模生效了**：C5 PASS，`policy_changed_pairs =
{P['policy_changed_pairs']}`，
`{VD['mechanism_activation']['on_episodes_with_LDP_picks']}/300` 个 ON episode
至少选中过一次 LDP 候选、累计
`{VD['mechanism_activation']['total_LDP_picks']}` 次。
所以瓶颈不是「机制没触发」。

按 LDP 被选中次数对 300 个配对 seed 分层（`v358_failure_attribution.json`）：

| LDP 被选中次数 | seed 数 | 配对 delta | gained | lost |
|---|---|---|---|---|
{STRATA_ROWS}

激活强度与配对结局的 Pearson `r = {ATT['activation_outcome_pearson_r']:+.4f}`。
`0 次` 与 `1–3 次` 两组都是**正向**（+0.0194 / +0.0270），
而 `>= 4 次` 组 `delta = -0.4286`、49 个 seed 里 24 个从成功变失败。
整体 `delta = -0.0500` 是被「高强度采纳生成块」的少数 seed 拖下去的——
呈清晰的**剂量-反应式负相关**。

**机制级解释（待检验假设，不是已证实因果）**：冻结 verifier 的结构
（本轮完全没动）是
`cands_a -> bcp.rollout exact-SFC 32 步开环预测（从单帧 VABE 状态估计出发）
-> phi_of -> W.dot(phi)`。
它**没有任何一项衡量候选动作块是来自真实演示轨迹还是来自学习生成器**。
一个 DDPM 生成块可以在短开环预测里把覆盖率曲线顶得很高，
挤掉被检索到的示范块，然后在真实闭环里漂移。
这就是 verifier exploitation / open-loop drift：
**verifier 认为更好，实际更差**。

**和外部方法的区别（这是读文献得到的答案）**：Diffusion Policy / ACT
之所以有效，是因为**学习到的策略本身就是被部署的控制器**，
动作块直接执行、周期性重规划。PJ7 v3.58 做的是另一种东西：
把学习块当作**额外候选**喂进一个为「检索示范块」调过权重的
冻结 handcrafted verifier。因此本轮**没有反驳 Diffusion Policy**，
它反驳的是「只换候选来源、不换 verifier / 控制器」这个注入点。
要忠实复现外部方法，需要让学习策略**取代** planner，
这属于新的承重面变更，必须另起全新 seed 池、新预注册、唯一一次新盲测，
且**不能拿本轮已发布结果反推参数**。

**与两轮零 episode 诊断接上**：
`v3.56` 发现 12 轮 `C5 = 12/12`（机制全都生效）却 11/12 为 TIER-3；
`v3.57` 关闭 ACID 方向，因为 planner 用 exact-physics rollout 而非
learned world model。本轮补上另一半：保持 exact rollout、
只把候选来源换成学习生成器，会引入「预测打分质量 vs 真实闭环质量」
的**新错配**。三者共同把瓶颈定位到
**scoring / verification 接口**，而不是感知、世界模型幻觉或机制激活。

## 6. 诚实边界与红线

- `delta > 0` **只代表数值方向**，绝不等于显著性、Tier-1/2 或效果提升；
  `p < 0.05` 且 `delta < 0` 是**统计显著变差**。
- teacher gain 是特权上界，永远不是可部署提分；本轮主终点**没有 teacher arm**。
- 训练损失下降、ckpt 质量、机制激活、H/DEV 描述性正向、审计全绿、
  归档 md5 一致、300 DPI 图、PPT 补页，全部**不等于**可部署提分。
- 唯一一次盲测：不补 seed、不合并 p 值、不重跑、不事后改
  N / 判据 / Tier / 架构、不拿已发布盲测结果反推参数。
- 正负面结果都逐字发布；本轮裁决 `{TIER}` 不做任何叙事补救。

## 7. 历史一字未改

`17/20 vs 7/20, p=0.012939, Tier 1, 45/60 = 75%` 冻结主线不变；
`v3.53 TIER-3 NEGATIVE (4/5)`、`v3.54 TIER-1`（110/160 → 128/160，
`Δ +0.1125`，`p = 0.022241389472860112`）、
`v3.55 TIER-3 NEGATIVE (4/5)` 全部不变、不重算、不合并。
`v3.53 N=80` / `v3.54 N=160` / `v3.55 N=200` / `v3.58 N=300`
是四项独立研究，无合并 p 值、无合并 delta、无 seed 追加。

{"若本轮为 TIER-1，它是在冻结 v3.54 TIER-1 arm 之上的**增量**效应；" if POS else "本轮没有产生新的可部署正向效应；"}
`v3.54` 仍是本项目已发布的可部署统计显著正向效应之一，
本轮不回溯改变任何历史 Tier。

## 8. 引用（外部方法）

- **Diffusion Policy**: Chi et al., `real-stanford/diffusion_policy`
  （conditional DDPM over action chunks）；本轮实现为纯 numpy/torch 自写、
  推理只读 pixels + agent_pos。
- **ACT / action chunking**: `tonyzhaozh/act`（动作块与重规划节奏）。
- **LeRobot `lerobot/pusht v3`** 官方人类演示数据（训练数据来源）。
- `results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md`（8 类来源、
  39 条逐字引句、28 份真实 GitHub raw source）与
  `results/V357_ACID_TRANSFER_NEGATIVE_DIAGNOSIS.md`（方向 A 关闭）。
- 项目内部只读：`110_pusht_lbx.py`、`510_pusht_vabe.py`、
  `86_pusht_bcp.py`、`v353_vabe.py`、各轮已发布裁决。

## 9. 交付清单

`740` 范围冻结 / `741` 真训练 + ckpt / `742` runner 派生 + OFF 位一致 /
`743` seed 新颖性 + 承重面正交性 / `744` 唯一预注册 / `745` H/DEV 描述性 /
`746` 零 episode 裁决 / `753` 零 episode 失败归因 /
`747` 7 张 300 DPI 图 + 图证书 /
`748` 本报告 + append-only 文档 / `749` deck 79→81 页 /
`750` 独立审计 / `751` final gate / `752` evidence+closure 归档与 md5 /
本地全量同步、工作日志。
"""

with open(DIAG_PATH, "w", encoding="utf-8") as f:
    f.write(DIAG)

rep_append = f"""

---

## 10.57 v3.58 / LDP — 第一次真换承重面：POLICY_CLASS / TRAINING_OBJECTIVE

用户明确授权「真换承重面冲新结果」后，`740` 在任何训练或统计量之前冻结
范围（`rule_sha256 = {SC['rule_sha256']}`）。本轮不再复用冻结 `110` 的
KNN 检索候选源，而用官方 LeRobot `lerobot/pusht v3` 的 206 episodes /
25650 帧**真训练**一个 conditional DDPM 32×2 动作块策略
（185/21 按 episode 划分、40 epochs、best val
`{TR['best_val_loss']:.6f}` @ epoch {TR['best_epoch']}、0 policy episode）。
推理只读 `96×96 RGB + agent_pos`，生成的 6 个块注入冻结 exact-SFC
verifier 的候选集，状态估计 / 动作值 / 权重 / 承诺节奏全部不变。

`743` 证明 `{NV['v358_seed_count']}` 个新 seed 与
`{NV['historical_seed_count']}` 个历史 seed 值 `overlap = 0`；
`{NV['orthogonality']['frozen_lineage_runners_scanned']}` 个冻结血缘 runner
中生成式动作块注入命中 0（历史训练过的 ACT / PCD 网络已全部如实披露，
用于独立主线或感知层，从未作为 planner 候选源）。
`744` 在跑任何盲测 episode 之前字节级锁死 17 项产物并冻结唯一预注册
（`rule_sha256 = {PR['rule_sha256']}`）：B1+B2 合并 N=300 的一次
McNemar exact 双尾检验，C1–C5 / Tier 逐字沿用 v3.53。

76 个分片同一次批量提交、无中途查看。**唯一盲测**：
OFF510 `{P['off_success']}/{P['N']}` → ON `{P['on_success']}/{P['N']}`，
`delta {P['delta']:+.4f}`，`p = {P['mcnemar_exact_two_sided_p']:.8g}`，
95% CI `[{CI[0]:.6f}, {CI[1]:.6f}]`，
C1–C5 `{CR['n_pass']}/5` → **`{TIER}`**。
{verdict_line}

H/DEV 为 DESCRIPTIVE ONLY（全部分片完成后才计算，非 stopping rule、
不并入主效应）；机制激活
`{VD['mechanism_activation']['on_episodes_with_LDP_picks']}/300`
episodes 不是提分。完整论证见
`results/V358_LDP_POLICY_CLASS_REPORT.md`。

历史 `v3.53` / `v3.54` / `v3.55` 的 Tier、delta、p、CI、seed 一字未改；
四项研究不合并、不追加种子、不重跑。
"""

status_append = f"""

---

## 35. v3.58 状态 — 首次 POLICY_CLASS 真换层，唯一预注册盲测 {TIER}

- 类型：`PROSPECTIVE POLICY_CLASS EXPERIMENT WITH REAL EPISODES`（盲测轮）。
- 承重面 `POLICY_CLASS / TRAINING_OBJECTIVE`；用户明确授权。
- 训练：206 官方演示 / 25650 帧 / 185:21 按 episode 划分 / 40 epochs /
  best val `{TR['best_val_loss']:.6f}` / **0 policy episode** /
  ckpt `{TR['checkpoint_sha256'][:16]}`。
- 规则：scope `{SC['rule_sha256'][:16]}`、唯一预注册
  `{PR['rule_sha256'][:16]}`；seed overlap 0；C1–C5 / Tier 沿用 v3.53。
- 唯一盲测：`OFF {P['off_success']}/300 → ON {P['on_success']}/300`，
  `delta {P['delta']:+.4f}`，`p {P['mcnemar_exact_two_sided_p']:.8g}`，
  CI `[{CI[0]:.6f}, {CI[1]:.6f}]`，
  `{CR['n_pass']}/5 -> {TIER}`。
- {headline}
- 零 episode 事后归因（`753`，不改裁决）：LDP 选中 0 / 1-3 / >=4 次
  三组 delta `+0.0194` / `+0.0270` / `-0.4286`，
  激活-结局 Pearson `r = -0.3973`。机制大规模生效（197/300）却更差，
  瓶颈在冻结 verifier 无法区分「真实演示块」与「生成块」
  （verifier exploitation / 开环漂移），不是欠功效、不是没触发。
- 交付：7 张 300 DPI 图、诊断报告、失败归因证书、轮次报告、本报告 §10.57、
  README v3.58、deck 79→81 页、独立审计 / final gate / packed verify、
  evidence / closure 归档与 md5、本地同步、工作日志。
- 红线：`Δ>0` ≠ 显著性 ≠ 提分；训练损失 / 机制激活 / H/DEV 描述性 /
  审计全绿 / 归档一致 / 300 DPI 图 / 补页均不等于可部署提分；
  不补 seed、不合并 p、不重跑、不事后改判据；历史数字一字未改。
- 仍未完成：`CONTRIBUTION.md` 五人姓名 / 学号 / 占比占位。
"""

readme_append = f"""

---

## v3.58 使用说明（LDP / Learned Diffusion chunk Policy）

本轮**新增一个真实训练出来的可部署策略**，并做了唯一一次预注册盲测。
裁决为 `{TIER}`。{verdict_line}

复现顺序（远端 `/personal/wy/13_PJ7_Lift_ACT`，`.venv_pusht/bin/python`）：

```bash
.venv_pusht/bin/python scripts/740_v358_freeze_scope.py   # 须先于一切产物
.venv_pusht/bin/python scripts/741_v358_train.py          # 真 GPU 训练，0 episode
.venv_pusht/bin/python scripts/742_v358_make_runner.py
.venv_pusht/bin/python scripts/743_v358_seed_novelty.py
.venv_pusht/bin/python scripts/744_v358_prereg.py          # 须先于任何分片
bash scripts/run_v358_all.sh                                # 76 分片一次性提交
.venv_pusht/bin/python scripts/745_v358_dev_screen.py
.venv_pusht/bin/python scripts/746_v358_verdict.py
.venv_pusht/bin/python scripts/753_v358_attribution.py   # 零 episode 归因
.venv_pusht/bin/python scripts/747_v358_figure.py
.venv_pusht/bin/python scripts/748_v358_docs.py
.venv_pusht/bin/python scripts/750_v358_audit.py
.venv_pusht/bin/python scripts/751_v358_final_gate.py
.venv_pusht/bin/python scripts/752_v358_pack.py
```
（`749_v358_deck.py` 在本地用 bundled python-pptx 运行，79 → 81 页。）

单分片手动命令：`bash scripts/run_v358_shard.sh ARM POOL BASE I`，其中
`ARM ∈ {{OFF510, ON}}`、`POOL ∈ {{H, DEV, B1, B2}}`、
`BASE ∈ {{3200000, 3200100, 3200200, 3200400}}`。

关键文件：

| 文件 | 含义 |
|---|---|
| `06_pusht/v358_scope_preregistration.json` | 事前冻结承重面、模型、seed 池、红线 |
| `06_pusht/v358_train_certificate.json` + `v358_ldp_ckpt.pt` | 真训练证书与冻结 ckpt |
| `scripts/v358_ldp.py` | 训练与推理共用的 conditional DDPM 定义 |
| `scripts/520_pusht_ldp.py` | 由冻结 510 派生的 runner，`--ldp` off 为字面 no-op |
| `06_pusht/v358_preregistration.json` | 唯一预注册（N=300，C1–C5 / Tier 逐字沿用） |
| `06_pusht/v358_blind_verdict.json` | 零 episode 唯一裁决 |
| `06_pusht/v358_dev_screen.json` | H/DEV 描述性（非 stopping rule） |
| `06_pusht/v358_failure_attribution.json` | 零 episode 事后失败归因（不改裁决） |
| `results/fig_v3_v358_*.png` / `ppt_v358_*.png` | 7 张 300 DPI 图 |

**不要做的事**：不要拿已发布盲测结果反推 ckpt / 架构 / 阈值；
不要在 `v3.53 N=80` / `v3.54 N=160` / `v3.55 N=200` / `v3.58 N=300`
上追加种子或重跑；不要合并 p 值；不要把训练损失、机制激活、
H/DEV 描述性、审计全绿、归档 md5 或补页当成提分。
"""


def append_only(p, text):
    """Binary append: text mode would normalise CRLF and break the
    independent byte-level prefix audit (v3.57 lesson)."""
    before_b = open(p, "rb").read()
    h = hashlib.sha256(before_b).hexdigest()
    payload = text.encode("utf-8")
    with open(p, "ab") as f:
        f.write(payload)
    after_b = open(p, "rb").read()
    assert after_b.startswith(before_b), "append-only byte prefix violated: " + p
    assert hashlib.sha256(before_b).hexdigest() == h
    return {"file": os.path.basename(p), "prefix_sha256_before": h,
            "bytes_before": len(before_b), "bytes_appended": len(payload),
            "prefix_unchanged": True,
            "mode": "binary UTF-8 append; NO newline normalisation"}


cert = [append_only(DOC_REPORT, rep_append),
        append_only(DOC_STATUS, status_append),
        append_only(DOC_README, readme_append)]

round_md = f"""# v3.58 轮次报告 · LDP / Learned Diffusion chunk Policy

- 代号：`v3.58 / LDP`
- 类型：`PROSPECTIVE POLICY_CLASS EXPERIMENT WITH REAL EPISODES`
- 承重面：`POLICY_CLASS / TRAINING_OBJECTIVE`（36 轮首次）
- scope `rule_sha256 = {SC['rule_sha256']}`
- 唯一预注册 `rule_sha256 = {PR['rule_sha256']}`
- 裁决：**{TIER}**（C1–C5 {CR['n_pass']}/5）

## 唯一盲测

| 项目 | 值 |
|---|---|
| OFF510 | {P['off_success']}/300 |
| ON | {P['on_success']}/300 |
| delta | {P['delta']:+.4f} |
| McNemar exact p | {P['mcnemar_exact_two_sided_p']:.8g} |
| 95% CI | [{CI[0]:.6f}, {CI[1]:.6f}] |
| gained / lost | {P['gained']} / {P['lost']} |
| Tier | {TIER} |

{headline}

{verdict_line}

## 训练与合规

206 官方演示 / 25650 帧 / 185:21 按 episode 划分 / 40 epochs /
best val {TR['best_val_loss']:.6f} @ epoch {TR['best_epoch']} /
0 policy episode；seed overlap 0；76 分片一次性提交、无中途查看；
H/DEV 描述性 ONLY；CAL 永久排除。

## 边界

机制激活 {VD['mechanism_activation']['on_episodes_with_LDP_picks']}/300、
训练损失、审计全绿、归档 md5、300 DPI 图、deck 补页均不等于可部署提分。
历史 v3.53 / v3.54 / v3.55 的 Tier、delta、p、CI、seed 一字未改。

完整论证：`results/V358_LDP_POLICY_CLASS_REPORT.md`。
"""
with open(ROUND_PATH, "w", encoding="utf-8") as f:
    f.write(round_md)

out = {
    "certificate": "V358 DOCS / APPEND-ONLY CERTIFICATE",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "report_bytes": len(DIAG.encode("utf-8")),
    "report_sha256": sha(DIAG_PATH),
    "round_report_sha256": sha(ROUND_PATH),
    "append_only": cert,
    "all_prefix_checks_passed": all(c["prefix_unchanged"] for c in cert),
    "verdict_tier": TIER,
    "verdict_published_verbatim": True,
    "wording_generated_from_frozen_verdict": True,
    "chain_fix_disclosure": "NONE. Binary append from the first run "
                            "(v3.57 CRLF lesson applied pre-emptively).",
    "scientific_changes": "NONE",
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT_CERT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
print("V358 DOCS report", out["report_bytes"], "bytes | tier", TIER)
for c in cert:
    print("  append", c["file"], "+%d bytes" % c["bytes_appended"],
          "prefix_ok", c["prefix_unchanged"])
