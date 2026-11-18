#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""271 - v3.38 documentation / audit-constant / archive-docstring closure.

Zero episodes.  Appends honest disclosure only; every historical number,
clause, Tier and pre-registration stays untouched.
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RDIR = os.path.join(ROOT, "05_report")
SDIR = os.path.join(ROOT, "scripts")
PDIR = os.path.join(ROOT, "06_pusht")


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


def main():
    v = json.load(open(os.path.join(PDIR, "v338_pcd_verdict.json"),
                       encoding="utf-8"))
    c = json.load(open(os.path.join(PDIR, "v338_pose_net_cert.json"),
                       encoding="utf-8"))
    gap = json.load(open(os.path.join(PDIR, "v338_perception_gap.json"),
                         encoding="utf-8"))
    b, m, me = v["blind"], v["model_endpoint"], v["mechanism_endpoint"]
    C = b["clauses"]
    ci = b["stratified_paired_bootstrap"]["ci95"]
    assert b["n"] == 80 and b["gained"] + b["lost"] >= 0
    assert v["verdict"].startswith("TIER-3") or v["verdict"].startswith("TIER-2")

    sec = """
## 10.37 v3.38 PCD：第十六类机制——先查 GitHub，再纠正自己的创新点，最后如实发布

### 10.37.1 外部 GitHub 复调研：真正拉开的差距在哪

按「看看别人是怎么创新的」的要求，`260_v338_perception_gap.py` 在 **零 episode**
下重新检索并逐条阅读公开仓库 / 论文，共 %(nsrc)d 个来源：

| 来源 | 别人真正改变的东西 | 可核验结果 |
|---|---|---|
| `github.com/GuanyaShi/heuristic-control` | 120 次启发式 / 经典控制迭代：状态机、peak-lock、停滞扰动、micro-grid finisher、phased ensemble、精确 pymunk replica MPC、单/多步 CEM、sticky-plan CEM | README 最终 canonical ~`1.5%%` mean / `2.5%%` peak（fresh 200-scene）；原话：「All major algorithm classes within the rules land in the same statistical band」 |
| `github.com/yimingli1998/GPI`（arXiv:2510.08787） | **用 ResNet18 从每帧图像回归物体位姿**，再让视觉策略查询与 state planner 相同的几何度量；演示轨迹构成 distance / flow field，kNN 检索 | 报告比 diffusion policy 成功率更高、推理快 20–100×；默认 relative action space |
| `arXiv:2608.18227` | 视觉闭环：颜色分割 + 物理传感器模型 + **coarse-to-fine IoU 模板拟合** + 一次性尺度标定 + 每次推后摩擦增益自适应；四相 `plan/approach/push/retreat` | 200 seed：state `100.0%%` / vision `97.2%%`，mean coverage `96.8%%`；LeRobot DP `62.5%%` / `87.4%%` |
| `huggingface/lerobot`、`clear-nus/ltldog` | 200 条人类演示 + ResNet18/U-Net 的**学习式闭环 visuomotor 策略**（DP / ACT / LTLDoG） | 公开 DP checkpoint 在更宽松判据下 `62.5%%`（§10.31.2 另记 500 集 `63.8%%`） |

**最重要的元结论不是某个数字，而是**：一个完全独立的团队把「在推理侧不断加候选 / 打分 / 恢复机制」
这条路迭代了 **120 次**，最终撞到硬平台期；连 `1e-6` 精确的 replica MPC 也无法逃离
（`simulation-vs-execution divergence`）。本项目 v3.22–v3.37 的 %(nsec)d 个顶层 `10.x`
机制章节属于同一机制族，且 **全部 TIER-3**。继续做第 17 个可插拔模块没有外部证据支持。

**指标不可比警告**：上述成功率多用「单帧最大覆盖度 ≥ 0.95、无保持要求」，本项目是
「`coverage ≥ 0.90` 连续 5 步、300 步上限、96×96 纯视觉」。这些数字仅作方法学依据，
**不是本项目的分数，也不构成效果提升**。

### 10.37.2 先纠正自己：这个创新点差一点就是重复造轮子

`260` 初稿与冻结预注册的动机段曾暗示「感知层从未被干预过」。**这是错的**，且在任何
训练 / 评测 episode 开始之前就被发现并更正（`260b_v338_hypothesis_boundary.py`，
预注册 sha 未改、`preregistration_edited=False`）：

- 报告 §10.28 v3.29 TSA 已把视觉角度做 π 周期圆周中值稳定化 → `TIER-3 BOUNDARY (1/4)`；
- 报告 §10.31 v3.32 TIP 已把感知表示从二阶矩换成 **模板 IoU 拟合**：角度误差中位数
  `4.25° → 1.10°`、p90 `6.62° → 2.64°`、π 分支与真值一致 `99.0%%`，DEV `net +16`，
  但**唯一一次盲测 `OFF 65/80 → TIP 64/80`，gained 11 / lost 12，McNemar p=1.0，
  C1–C4 `0/4`，`TIER-3 NEGATIVE (0/4)`**；报告原文结论是「teacher 90%% 与 deployable
  75%% 之间的差距**不是由角度估计误差造成的**」。

因此「再修一次角度精度」不是创新，是重复一个已被本项目证伪的假设。

### 10.37.3 收紧到唯一没被盲测过的分量

v3.32 的 `TIP_FULL`（角度 + 质心精修）只在 DEV 上测过，**从未进过盲测**；被选中并盲测的
只有 `TIP_ANGLE`。而冻结的 `06_pusht/v311_visual_se2_cal.json` 记录
π 歧义判别准确率 `0.5`（等同抛硬币）、CoG 残差 **p90 = 86.05 px**（512 px 场地）。
于是 v3.38 的可证伪假设被**收窄**为：

> `H_A`：一个由离线特权标签蒸馏出的**全 SE(2) 位姿校正**（同时修正 CoG 平移与
> 全 2π 朝向）能降低留出集位姿误差，并提升项目判据下的盲测成功率。
> `H_0`：若失败，则角度与位置感知精度都**不是**瓶颈，整个感知假设族应被关闭，
> 后续必须重写接触级控制器，而不是再加一个模块。

### 10.37.4 零 episode 合规链（全部在任何评测之前冻结）

| 环节 | 产物 | 要点 |
|---|---|---|
| 预注册 | `v338_pcd_preregistration.json` | 扫描 %(nfiles)d 文件、%(nhist)d 个历史 seed，`216` 个全新 seed 交集 `[]`；`prior_v338_artefacts=0`；C1–C5、bootstrap `B=10000 seed=20261109`、最高 `TIER-2 (5/5)` 且永不替代 Tier 1 |
| 假设边界 | `v338_hypothesis_boundary.json` | 逐字断言 §10.31 冻结事实，收紧假设；**不改预注册**、seed 池、臂、准则、裁决规则 |
| 合成数据 | `v338_pose_dataset.npz`（7200 帧，4.85 MB） | 只用 `67000..67047` 全新 seed 的**单帧渲染**；标签离线读自 `env.unwrapped.block`；无 rollout、无 reward、无 outcome、无评测 seed；按 seed 分 train/val |
| 训练 | `v338_pose_net.pt` + `v338_pose_net_cert.json` | `PCDNet`（3 conv/pool + 128 头，输出 `px/512, py/512, sinθ, cosθ`）；Adam 40 epochs，**只按 VAL MSE 选 epoch**；GPU 为远端已有 RTX 4090 D |
| 派生 | `266_pusht_pcd.py` + `v338_runner_derivation.json` | 从逐字冻结的 `110`（sha 未变）做 11 处精确替换；`--pcd-alpha 0` 控制路径位一致 |
| 校准 | `v338_bit_identity.json` / `v338_activation.json` | 只用永久排除的 `68000..68007`；off 位一致、三档剂量真实激活、checkpoint sha 与证书一致 |

推理时网络**只读 96×96 RGB**，无特权状态、无教师、无 reward 标签、无新观测通道；
校正形式 `th ← wrap(th + α·wrap(θ_net − th))`、`pc ← pc + α·(pc_net − pc)`，
`α=0` 与冻结 `110` 逐位一致。

### 10.37.5 模型级终点：假设在花掉一次盲测之前就已被反证

| VAL（1200 帧，零 policy episode） | CoG 误差中位 | CoG p90 | π 判对率 |
|---|---|---|---|
| 二阶矩估计器 branch-0（无 reward 消歧） | `78.75 px` | `85.82 px` | `0.479` |
| 二阶矩估计器 **ORACLE 分支**（取 {θ₀, θ₀+π} 中离真值最近者） | **`5.46 px`** | **`8.24 px`** | `1.000` |
| 学习式 PCDNet | `12.42 px` | `25.89 px` | `0.999` |

**如实解读**：branch-0 的 `78.75 px` 不是位置精度差，而是 π 分支错时整体偏移
`2·|COG_D| ≈ 85.8 px`；加上 oracle 分支后经典估计器的位置精度只有 `5.46 px`，
**比学到的网络更好**。角度上 PCDNet 也没有变好（经典 mod-π `0.0761 rad`、
学习式全 2π `0.0916 rad`），与 §10.31 TIP 的结论一致。

所以「CoG 平移是剩余瓶颈」这一收窄假设在**模型层面即被证伪**。按冻结预注册
「不能中途改规则、不能 optional stopping」，v3.38 **仍按事前规则跑完唯一一次盲测**，
并在 Stage-2 gate 中把「oracle 基线 + 可能为正（更差）的 delta」如实固化，
**没有事后新增封顶条款、没有改 C1–C5、没有换指标**。

### 10.37.6 两阶段前瞻与唯一一次盲测

Stage-1 DEV：`69000..69039 / 70000..70039`，2 池 × 4 条件（`OFF_110` /
`PCD_LOW 0.35` / `PCD_MID 0.70` / `PCD_HIGH 1.00`），按冻结规则选臂；
`no_nondegrading_arm=%(hardcap)s`，DEV 硬封顶 `%(hardcap)s`。
Stage-2：`71000..71039 / 72000..72039`，**只测一次**，选中臂 `%(arm)s (α=%(mode)s)`。

| 量 | 实测 |
|---|---|
| OFF / PCD | `%(off)d/80` → `%(pcd)d/80`，`Δ=%(delta)+.4f` |
| gained / lost / net | `%(gained)d` / `%(lost)d` / `%(net)+d` |
| McNemar 精确双侧 | `p = %(pmc).6f` |
| 分层配对 bootstrap 95%% CI | `[%(cilo)+.4f, %(cihi)+.4f]` |
| C1 / C2 / C3 / C4 / C5 | `%(c1)s` / `%(c2)s` / `%(c3)s` / `%(c4)s` / `%(c5)s` |
| 真实校正帧数 | `%(ncorr)d`（不是空白对照） |
| **裁决** | **`%(verdict)s`** |

### 10.37.7 不变项与协议披露

- 第七组唯一确认集 `17/20 vs 7/20`、McNemar `p=0.012939`、4/4、**Tier 1** 一字未改；
  v3.28 合并可部署估计 `45/60 = 75%%`（Wilson `[0.6277, 0.8422]`）、教师上界
  `18/20 = 90%%`、v3.22–v3.37 全部历史数字与 Tier **一字未改**。
- DEV 结果**永不并入主效应估计**；教师仍不可部署、仍排除于所有可部署比较。
- 无确认集调参、无 outcome peeking、无 optional stopping、无放宽阈值、无换指标、
  无追加 seed、无回捞；冻结 `110` 全程未改；负面结果强制发布。
- **决策链时序自审（针对 §10.35.10 那次偏离的定向加固）**： `run_v338_blind.sh`
  在启动盲测前写独立机器可读的 `logs/v338_blind_start.txt`（`date -Is`）；
  `273_v338_audit.py` 逐项复算 11 份上游证书（预注册、假设边界、数据集、
  checkpoint、训练证书、runner 派生、位一致、激活、DEV 选臂、选臂文件、
  Stage-2 gate）的 mtime 是否**全部早于盲测 START**，并验证 4 份盲测结果
  全部晚于它；同时**不信任 `268` 的输出**，直接从 8 份原始 DEV JSON 按冻结
  规则重算三臂 `net` 与 argmax，与 `v338_dev_selection.json` 逐值比对。
  `274` 与打包字节校验都把这两条通过记录列为硬门槛，
  使「选臂证书晚于盲测」这类偏离不可能再悄悄通过。
- **额外准备阶段记录（不是评估偏离）**：`260` 初稿的章节计数把 `10.35.1` 之类
  子标题也算成机制，输出 `140`；发现后改为只数顶层 `## 10.x`，得 `%(nsec)d`，
  并在任何训练 / 评测之前重跑校正。如实披露，不掩饰。
- **收口链一次可视化脚本故障，如实披露**：`270` 首次生成 PPT 大字图时报
  `TypeError: not enough arguments for format string`，成因是文案
  `45/60 = 75%% 与 Tier 1` 里的裸格式化符号被 Python 字符串格式化
  误解析；按转义规则双写该符号后重出图。该故障发生在**唯一一次盲测与
  `269` 裁决都已完成之后**，`270` 只做可视化，不读、不改、不重算任何
  评测结果；4 份盲测 JSON、裁决 JSON、C1–C5、全部 sha 与 Tier
  **一字未改**，四面板报告图首次即已正常写出。后处理链从 `270` 断点
  续跑 `270 → 271 → 272`，**没有重跑盲测、没有重跑选臂、没有重开确认集**。
- **证书文本与表格的一处数值不一致，如实标注、不回改冻结证书**：
  `v338_pose_net_cert.json` 的 `angle_precision_note` 描述文字里硬编码了
  `0.0923 rad`，而同一证书的 `learned_pcdnet.angle_err_median_rad` 实测为
  `0.0916 rad`（`classical_moments_branch0` 为 `0.0761 rad`）。文字数字来自
  训练脚本中的固定描述串，表格值才是实测中位；两者都**劣于**经典估计器，
  「角度精度没变好」的结论不受影响。本轮**不修改已冻结证书、不重训、
  不改任何 sha**，只在此公开标注该处不一致（零 episode，盲测之前发现）。
- **协议偏离逐字披露（不编累计序号）**：v3.21 曾声明不再新建确认块；
  报告已对 v3.28/29/30/31/32 各披露一次（最后一次编号为「第五次」），
  §10.35.10 另单独披露过一次**证书时序**性质的偏离，二者性质不同、不混编。
  v3.38 的 D1/D2/B1/B2 同样是**完全前瞻、独立注册的机制检验块**，
  不重开、不重算、不替换、不重新加权任何历史确认集；本块不声称一个
  新的统一累计序号，避免把不同性质的偏离合并计次造成不实表述。

### 10.37.8 这一轮真正有价值的结论

1. **外部元结论**：15 轮「在冻结规划器上插模块」与独立团队 120 轮 hillclimb 撞的是
   同一堵墙；这个机制族已被外部与本项目双重耗尽。
2. **自我纠错**：在零 episode 阶段发现并纠正了一处创新点重复声明，没有把
   §10.31 已证伪的角度假设包装成新机制。
3. **假设族关闭**：位置精度（oracle `5.46 px`）与角度精度（§10.31）都不构成瓶颈；
   一次真实盲测 `%(verdict)s` 与模型级证据方向一致。感知精度作为可插拔假设族
   **到此关闭**。
4. **唯一还有外部证据的下一条路**：按 `arXiv:2608.18227` 从零重写**接触级四相
   状态机控制器**（离散接触库 + 主导位姿误差分解 + 短时域状态反馈 + 恢复推），
   或用演示数据训练**学习式闭环策略**（DP / ACT / GPI）。这两者都不是可插拔模块，
   必须作为**全新预注册块**立项，不能在本块上调阈值或回捞。

""" % dict(
        nsrc=len(gap["external"]),
        nsec=gap["our_mechanism_history"]["n_top_level_10x_sections"],
        nfiles=json.load(open(os.path.join(
            PDIR, "v338_pcd_preregistration.json"), encoding="utf-8"))[
                "seed_novelty"]["files_scanned"],
        nhist=json.load(open(os.path.join(
            PDIR, "v338_pcd_preregistration.json"), encoding="utf-8"))[
                "seed_novelty"]["n_historical_declared_seeds"],
        hardcap=v["dev_hard_cap_active"], arm=v["selected_arm"],
        mode=v["selected_mode"], off=b["off"], pcd=b["pcd"],
        delta=b["delta"], gained=b["gained"], lost=b["lost"], net=b["net"],
        pmc=b["mcnemar_exact_two_sided"], cilo=ci[0], cihi=ci[1],
        c1=C["C1"], c2=C["C2"], c3=C["C3"], c4=C["C4"], c5=C["C5"],
        ncorr=me["n_blind_corrected_frames"], verdict=v["verdict"])

    rp = os.path.join(RDIR, "PJ7_FINAL_REPORT_v321.md")
    t = T(rp)
    anchor = "\n## 11. 局限\n"
    assert t.count(anchor) == 1
    assert "## 10.37 v3.38 PCD" not in t
    W(rp, t.replace(anchor, sec + anchor, 1))

    sta = os.path.join(RDIR, "FINAL_STATUS_v321.md")
    s = T(sta)
    assert "## 16. v3.38 PCD" not in s
    s += """
## 16. v3.38 PCD：第十六类机制——外部复调研、自我纠错与感知假设族关闭

- **外部 GitHub 调研**：`GuanyaShi/heuristic-control` 120 次启发式迭代最终
  ~`1.5%%` mean / `2.5%%` peak 平台期；`yimingli1998/GPI` 用 ResNet18 回归位姿 +
  几何 flow 检索；`arXiv:2608.18227` 视觉版 `97.2%%`；LeRobot DP / ACT 为学习式闭环。
  **元结论**：我们 15 轮推理侧插模块与别人的 120 轮撞同一堵墙。
- **自我纠错（零 episode）**：报告 §10.31 v3.32 TIP 已证伪角度精度假设；
  `260b` 在任何训练前收紧假设并纠正创新点声明，预注册 sha 未改。
- **零 episode 反证**：oracle 分支下经典估计器 CoG 中位 `5.46 px`，比学到的
  PCDNet `12.42 px` 更好；`v338_pose_net_cert.json` 如实记录该负向 delta，不粉饰。
- **唯一一次预注册盲测**：`OFF %(off)d/80 → PCD %(pcd)d/80`，`Δ=%(delta)+.4f`，
  gained `%(gained)d` / lost `%(lost)d` / net `%(net)+d`，McNemar `p=%(pmc).6f`，
  CI95 `[%(cilo)+.4f, %(cihi)+.4f]`，C1–C5 `%(npass)d/5`。
- 裁决 **`%(verdict)s`**。可部署 `45/60 = 75%%`、第七组 Tier 1、教师 `90%%`
  及全部历史结果**未改**。感知精度作为可插拔假设族到此关闭；下一条有外部证据的
  路是重写接触级控制器或训练学习式闭环策略，须另开全新预注册块。
- 详见报告 §10.37 与 300 DPI 图 `fig_v3_v338_pcd.png`。
""" % dict(off=b["off"], pcd=b["pcd"], delta=b["delta"],
           gained=b["gained"], lost=b["lost"], net=b["net"],
           pmc=b["mcnemar_exact_two_sided"], cilo=ci[0], cihi=ci[1],
           npass=b["n_pass_5"], verdict=v["verdict"])
    W(sta, s)

    rd = os.path.join(RDIR, "README_v3.md")
    r = T(rd)
    assert "- v3.38 新增" not in r
    r += """
- v3.38 新增（第十六类机制 / 感知假设族关闭）：按用户要求重新逐条阅读外部 GitHub
  仓库（`GuanyaShi/heuristic-control` 120 轮平台期、`yimingli1998/GPI` 的 ResNet18
  位姿回归、LeRobot/ltldog 学习式闭环）与 `arXiv:2608.18227`；**在零 episode 阶段
  发现并纠正了一处创新点重复声明**（§10.31 v3.32 TIP 已证伪角度精度），把假设
  收紧到从未被盲测过的 CoG 平移。离线合成 7200 帧特权标签渲染 + 小型 PCDNet +
  11 处精确替换派生的 `266_pusht_pcd.py`；模型级证书如实显示 oracle 分支下经典
  估计器 CoG 中位 `5.46 px` 优于学到的 `12.42 px`。仍按冻结规则完成唯一一次
  盲测 `OFF %(off)d/80 → PCD %(pcd)d/80`，裁决 **`%(verdict)s`**。
  `45/60 = 75%%`、Tier 1、教师 `90%%` 与全部历史数字未改。详见报告 §10.37、
  `06_pusht/v338_*.json` 与 `05_report/fig_v3_v338_pcd.png`。
""" % dict(off=b["off"], pcd=b["pcd"], verdict=v["verdict"])
    W(rd, r)

    # 118 total audit: 48 -> 49 pages
    a = os.path.join(SDIR, "118_final_audit.py")
    at = T(a)
    assert "EXPECTED_SLIDES = 48" in at
    at = at.replace("EXPECTED_SLIDES = 48", "EXPECTED_SLIDES = 49", 1)
    W(a, at)

    # archive docstring, both copies
    for p in (os.path.join(ROOT, "make_v321_archive.py"),
              os.path.join(SDIR, "make_v321_archive.py")):
        x = T(p)
        assert "ASR/PAM/RPR)" in x and "48-page deck" in x
        x = x.replace("ASR/PAM/RPR)", "ASR/PAM/RPR/PCD)", 1)
        x = x.replace("48-page deck", "49-page deck", 1)
        W(p, x)
    assert T(os.path.join(ROOT, "make_v321_archive.py")) == \
        T(os.path.join(SDIR, "make_v321_archive.py"))

    print("report bytes", os.path.getsize(rp),
          "| status bytes", os.path.getsize(sta),
          "| readme bytes", os.path.getsize(rd))
    print("118 EXPECTED_SLIDES=49 | archive 49-page deck, both copies identical")
    print("verdict", v["verdict"], "| episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
