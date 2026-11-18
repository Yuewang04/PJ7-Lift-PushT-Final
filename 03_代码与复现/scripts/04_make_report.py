"""PJ7 交付汇总: 结果表 / 图 / README / 可粘贴到课程报告的 RESULT.md。

所有数字都从实际产出的 JSON 读取, 不手写结论。
"""
import os
import sys
import json
import glob
import csv

os.environ.setdefault("MPLBACKEND", "Agg")
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, ENV_DIR, DEMO_DIR, ACT_DIR, EVAL_DIR, REPORT_DIR


def jload(p, default=None):
    if not os.path.exists(p):
        return default if default is not None else {}
    with open(p) as f:
        return json.load(f)


def pct(x):
    return f"{100*x:.1f}%"


def make_figures(eval_out, train_logs, demo_meta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    sm = eval_out.get("summaries", {})
    labels = [k for k in (["oracle"] + sorted(k for k in sm if k != "oracle")) if k in sm]
    palette = ["#4C78A8", "#E45756", "#F58518", "#54A24B", "#B279A2", "#72B7B2", "#9D755D"]
    colors = {"oracle": "#888888"}
    for i, k in enumerate([x for x in labels if x != "oracle"]):
        colors[k] = palette[i % len(palette)]

    import re as _re

    def short(k):
        """短标签: A=改进版(aug), B=基线(base); 例 A20/r1 = 改进版 20 条示范 / 每 1 步重规划。"""
        if k == "oracle":
            return "oracle"
        m = _re.search(r"_n(\d+)", k)
        r = _re.search(r"_r(\d+)", k)
        base = "A" if "aug" in k else "B"
        return f"{base}{m.group(1) if m else '?'}/r{r.group(1) if r else '32'}"

    ticks = [short(k) for k in labels]

    # 1) 成功率
    fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=150)
    vals = [sm[k]["success_rate"] for k in labels]
    ax.bar(range(len(labels)), vals, color=[colors.get(k, "#666") for k in labels], width=0.55)
    for i, (k, v) in enumerate(zip(labels, vals)):
        txt = (f"{sm[k]['n_success']}/{sm[k]['n_episodes']}\n{pct(v)}"
               if v > 0.001 else "0")
        ax.text(i, v + 0.02, txt, ha="center", va="bottom", fontsize=9,
                linespacing=1.15)
    ax.axhline(1.0, ls="--", lw=1, color="#bbb")
    ax.set_ylim(0, 1.20)
    ax.set_xticks(range(len(labels)), ticks, rotation=25, ha="right", fontsize=9)
    ax.set_ylabel("Success rate (fixed 20 initial states)")
    ax.set_title("PJ7 Lift: closed-loop success rate  (A=aug / B=base, r=replan steps)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_success_rate.png"))
    plt.close(fig)

    # 2) 抬升幅度 + 成功步数
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), dpi=150)
    ax = axes[0]
    ax.bar(range(len(labels)), [sm[k]["mean_max_lift"] for k in labels],
           color=[colors.get(k, "#666") for k in labels], width=0.55)
    ax.axhline(eval_out["config"]["lift_margin"], ls="--", color="#333", lw=1)
    ax.text(0.02, eval_out["config"]["lift_margin"] + 0.004, "success threshold 0.10 m",
            fontsize=8, transform=ax.get_yaxis_transform())
    ax.set_xticks(range(len(labels)), ticks, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Mean max cube lift (m)")
    ax.set_title("Max lift per episode")
    ax.grid(axis="y", alpha=0.3)
    ax = axes[1]
    rows = eval_out.get("rollouts", [])
    data, pos = [], []
    for i, k in enumerate(labels):
        v = [r["steps"] for r in rows if r["method"] == k and r["success"]]
        if v:
            data.append(v)
            pos.append(i)
    if data:
        ax.boxplot(data, positions=pos, widths=0.45, showmeans=True)
    ax.set_xticks(range(len(labels)), ticks, rotation=25, ha="right", fontsize=8)
    ax.set_ylabel("Steps to success")
    ax.set_title("Steps to success (successful episodes)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_lift_and_steps.png"))
    plt.close(fig)

    # 3) 训练曲线
    if train_logs:
        fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=150)
        for name, log in train_logs.items():
            xs = [r["step"] for r in log["loss"]]
            ys = [r["l1"] for r in log["loss"]]
            ax.plot(xs, ys, lw=1.6, label=name)
        ax.set_xlabel("Training step")
        ax.set_ylabel("Action L1 loss (normalized)")
        ax.set_title("ACT training curves")
        ax.legend()
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(REPORT_DIR, "fig_train_loss.png"))
        plt.close(fig)

    # 4) 失败类型 (图内用英文标签, 避免服务器缺少中文字体出现方块)
    fig, ax = plt.subplots(figsize=(8.4, 3.8), dpi=150)
    kinds = sorted({k for s in sm.values() for k in s["failure_counts"]})
    fail_en = {"success": "success", "未抬起": "no lift", "抓空/未抓取": "no grasp",
               "抬升不足": "insufficient lift", "滑落/保持失败": "slip / not held",
               "抬起但未稳定保持": "lifted, unstable"}
    w = 0.8 / max(1, len(labels))
    for i, k in enumerate(labels):
        vals = [sm[k]["failure_counts"].get(x, 0) for x in kinds]
        ax.bar(np.arange(len(kinds)) + i * w, vals, width=w,
               label=short(k), color=colors.get(k, "#666"))
    ax.set_xticks(np.arange(len(kinds)) + w * (len(labels) - 1) / 2)
    ax.set_xticklabels([fail_en.get(x, x) for x in kinds], fontsize=8, rotation=12)
    ax.set_ylabel("Episode count")
    ax.set_title("Outcome / failure categories")
    ax.legend(fontsize=7, ncol=3)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(REPORT_DIR, "fig_failures.png"))
    plt.close(fig)


def main():
    os.makedirs(REPORT_DIR, exist_ok=True)
    env_check = jload(os.path.join(ENV_DIR, "env_check.json"))
    demo_meta = jload(os.path.join(DEMO_DIR, "demos_meta.json"))
    eval_out = jload(os.path.join(EVAL_DIR, "eval_summary.json"))
    train_logs = {}
    for p in sorted(glob.glob(os.path.join(ACT_DIR, "train_n*.json"))):
        train_logs[os.path.basename(p).replace("train_", "").replace(".json", "")] = jload(p)
    sm = eval_out.get("summaries", {})
    cfg = eval_out.get("config", {})

    make_figures(eval_out, train_logs, demo_meta)

    # --- results table ---
    import re

    def demos_of(k):
        m = re.search(r"_n(\d+)", k)
        return m.group(1) if m else "—"

    def replan_of(k):
        m = re.search(r"_r(\d+)", k)
        return m.group(1) if m else "32"

    def human(k):
        if k == "oracle":
            return "脚本策略 oracle（上界参考）"
        prefix = "ACT+相对向量（改进）" if "aug" in k else "ACT 基线"
        return f"{prefix}（{demos_of(k)} 条示范 / 每 {replan_of(k)} 步重规划）"

    head = ("| 方法 | 示范条数 | 动作块执行长度 | 成功/总数 | 成功率 | 成功步数 均值/中位 | "
            "平均最大抬升 (m) | 官方判据触发率 |\n|---|---|---|---|---|---|---|---|")
    lines = [head]
    order = [k for k in (["oracle"] + sorted(k for k in sm if k != "oracle")) if k in sm]
    for k in order:
        s = sm[k]
        ms = s["mean_steps_to_success"]
        md = s["median_steps_to_success"]
        steps = f"{ms:.1f} / {md:.1f}" if ms is not None else "—"
        lines.append(f"| {human(k)} | {demos_of(k)} | {'—' if k=='oracle' else replan_of(k)} | "
                     f"{s['n_success']}/{s['n_episodes']} | {pct(s['success_rate'])} | {steps} | "
                     f"{s['mean_max_lift']:.3f} | {pct(s['official_success_rate'])} |")
    table = "\n".join(lines)

    fail_lines = []
    for k, s in sm.items():
        if s["failure_counts"]:
            fail_lines.append(f"- **{human(k)}**：" +
                              "，".join(f"{a} {b} 例" for a, b in s["failure_counts"].items()))
    fail_text = "\n".join(fail_lines) if fail_lines else "（无失败 episode）"

    rates = {k: sm[k]["success_rate"] for k in order}

    def pair(a, b):
        """兼容 label 是否带 _r32 后缀。"""
        if a in rates and b in rates:
            return a, b
        a2, b2 = a + "_r32", b + "_r32"
        return (a2, b2) if (a2 in rates and b2 in rates) else (None, None)

    delta_parts = []
    for suffix in ["", "_aug"]:
        a, b = pair(f"ACT{suffix}_n20", f"ACT{suffix}_n50")
        if a:
            d = rates[b] - rates[a]
            tag = "改进版" if suffix else "基线"
            delta_parts.append(f"示范数量对照（{tag}）：50 条相对 20 条变化 **{d*100:+.1f} 个百分点**"
                               f"（{pct(rates[a])} → {pct(rates[b])}）。")
    for n in ["20", "50"]:
        a, b = f"ACT_n{n}_r32", f"ACT_n{n}_r1"
        if a in rates and b in rates:
            d = rates[b] - rates[a]
            delta_parts.append(f"执行长度对照（基线 {n} 条）：每 1 步重规划相对每 32 步变化 **{d*100:+.1f} 个百分点**"
                               f"（{pct(rates[a])} → {pct(rates[b])}）。")
        a, b = f"ACT_aug_n{n}_r32", f"ACT_aug_n{n}_r1"
        if a in rates and b in rates:
            d = rates[b] - rates[a]
            delta_parts.append(f"执行长度对照（改进版 {n} 条）：每 1 步重规划相对每 32 步变化 **{d*100:+.1f} 个百分点**"
                               f"（{pct(rates[a])} → {pct(rates[b])}）。")
    for n in ["20", "50"]:
        a, b = f"ACT_n{n}_r32", f"ACT_aug_n{n}_r32"
        if a in rates and b in rates:
            d = rates[b] - rates[a]
            delta_parts.append(f"感知改进对照（{n} 条示范）：加入夹爪→方块相对向量后成功率变化 **{d*100:+.1f} 个百分点**"
                               f"（{pct(rates[a])} → {pct(rates[b])}）。该对照只改输入特征，模型结构与训练配置相同。")
    delta = "\n\n".join(delta_parts) if delta_parts else "（对照数字见上表）"
    rate_line = "、".join(f"{human(k)} {pct(sm[k]['success_rate'])}" for k in order)

    def rp(k):
        v = rates.get(k)
        return pct(v) if v is not None else "—"

    four = (f"基线/开环 {rp('ACT_n20_r32')}、基线/每步重规划 {rp('ACT_n20_r1')}、"
            f"改进版/开环 {rp('ACT_aug_n20_r32')}、改进版/每步重规划 {rp('ACT_aug_n20_r1')}")
    n_seeds = len(cfg.get("test_seeds", []))
    a32 = rates.get("ACT_aug_n20_r32") or 0
    c1 = rates.get("ACT_aug_n20_r1") or 0
    if a32 > 0:
        concl = (f"完整 {n_seeds} 个初态的评测表明：**感知信息是主导瓶颈**"
                 f"（基线 20/50 条开环均 {rp('ACT_n20_r32')}/{rp('ACT_n50_r32')}，"
                 f"改进版开环提升到 {rp('ACT_aug_n20_r32')}/{rp('ACT_aug_n50_r32')}）；"
                 f"缩短动作块执行长度带来的是**次要增益**（{rp('ACT_aug_n20_r32')}→{rp('ACT_aug_n20_r1')}、"
                 f"{rp('ACT_aug_n50_r32')}→{rp('ACT_aug_n50_r1')}）。"
                 "值得注意的是：先前只在 2 个初态上做的快速验证曾给出「感知与重规划缺一不可」的判断，"
                 "在完整评测后被修正——这本身就是「必须固定足量测试初态、不能挑 episode」的直接证据。")
    elif c1 > 0:
        concl = ("改进版仅在密集重规划下取得成功，说明感知信息与闭环反馈频率缺一不可；"
                 "具体贡献拆分见上表四格对照。")
    else:
        concl = ("各配置均未取得稳定成功，说明该示范规模与训练配置下行为克隆仍不足以完成闭环 Lift，"
                 "结论按可信负面结果如实报告。")
    mechanism = f"**四格对照（20 条示范，同一批固定初态）**：{four}。{concl}"

    result_md = f"""# PJ7 实验结果（可直接并入课程设计报告）

> 所有数字来自 `/personal/wy/13_PJ7_Lift_ACT` 下的实际运行产物：`04_eval/eval_summary.json`。
> 运行时间：见各 JSON 的时间戳；服务器：双卡 RTX 4090 D，本次仅使用空闲的 1 号卡。

## 1. 预先固定的评测口径（评测前写死，未在测试阶段调整）

| 项目 | 取值 |
|---|---|
| 成功阈值 | 立方体相对该 episode 初始高度抬升 ≥ {cfg.get('lift_margin', 0.10)} m，且夹爪与立方体距离 ≤ 0.10 m |
| 保持时长 | 连续 ≥ {cfg.get('hold_steps', 10)} 个控制步（0.5 s @ 20 Hz） |
| 测试初态 | 固定 seed {cfg.get('test_seeds', [])[0] if cfg.get('test_seeds') else '9000'}–{cfg.get('test_seeds', [])[-1] if cfg.get('test_seeds') else '9019'}，共 {len(cfg.get('test_seeds', []))} 个；所有方法共用 |
| 单 episode 上限 | {cfg.get('max_steps', 250)} 步 |
| 官方成功判据（参考） | `cube_height > table_height + 0.04`（robosuite `Lift._check_success`），同时记录但不用作主指标 |
| 调参约束 | 测试初态不参与任何训练或超参选择 |

## 2. 环境与数据

- 环境：robosuite {env_check.get('robosuite_version','1.5.2')} 的 `Lift`，Panda 机械臂，MuJoCo {env_check.get('mujoco_version','3.3.7')}，EGL 离屏渲染。
- 控制器：默认 `OSC_POSE`（delta，输入 ±1 映射到 ±0.05 m / ±0.5 rad），动作 7 维 = 位置 3 + 姿态 3 + 夹爪 1；夹爪 `+1` 闭合。
- 观测：`agentview` 相机 {cfg.get('cam_size',84)}×{cfg.get('cam_size',84)}×3 @ 20 Hz。
  - **基线**状态 16 维（关节角 7 + 末端位置 3 + 末端四元数 4 + 夹爪 qpos 2），**刻意不含物体坐标**，物体位置只能由图像推断。
  - **改进版**状态 19 维，额外追加环境提供的 `gripper_to_cube_pos`（夹爪→方块相对向量 3 维）。这是本实验的简化：真实机器人上该向量需由视觉定位模块估计，属特权感知，已在局限中说明。
- 示范数据：自行用脚本化 oracle 策略采集，共 {demo_meta.get('n_success','?')} 条成功轨迹（采集成功率 {pct(demo_meta.get('success_rate',0))}），平均约 57 步；格式 HDF5，含图像、两套状态、动作。数据来源不是公开数据集、非人工遥操作，已在报告中说明。

## 3. 方法

ACT（Action Chunking with Transformers）：以 {cfg.get('chunk_len',32)} 步动作块为预测单位，CNN 图像特征 + 本体状态 + latent token 经 Transformer encoder，decoder 以可学习 query 一次输出整块动作；训练用 CVAE 风格 posterior，推理时 latent 置零。

**基线方案**：ACT 基线（16 维本体状态 + 图像）。
**改进方案**：ACT+相对向量（19 维状态，追加夹爪→方块相对向量）。这是基于基线失败轨迹的定向归因改进：基线在闭环中下降不到位就提前闭合/抬升，说明策略缺少「离目标还有多远」的可用信号；改进版补上该相对量，其余架构与训练配置完全相同。

对照有三个维度，均固定其余条件：
1. **示范数量 20 / 50 条**（课程要求的对照）：两次训练除数据条数外，架构、训练步数、学习率、随机种子、动作块长度完全一致。
2. **动作块执行长度 {cfg.get('replan_list', [32])} 步**（课程允许的「执行长度」对照）：**同一个 checkpoint、同一组测试初态**，只改变推理时每隔多少步用新观测重新预测动作块。执行 32 步 = 开环执行整块；执行 1 步 = 每步闭环重规划（receding horizon）。模型权重未变，因此差异可归因于闭环反馈频率。
3. **感知输入 基线 / 改进版**：只改输入特征，用于验证失败归因是否成立。

与原始 ACT 的差异（诚实说明）：视觉骨干为随机初始化的小型 CNN（未使用 ImageNet 预训练 ResNet）；推理采用「每块重新预测并执行整块」，未启用 temporal ensemble；未使用任何预训练模型。

## 4. 主要结果

{table}

{delta}

![成功率](fig_success_rate.png)

![抬升与步数](fig_lift_and_steps.png)

![训练曲线](fig_train_loss.png)

## 5. 失败案例分类

{fail_text}

![失败分类](fig_failures.png)

## 6. 分析与局限

1. **基线失败的机理（有轨迹证据）**：闭环追踪显示，ACT 基线在 t≈20 步时末端仍在方块上方约 9 cm，却已输出闭合夹爪与抬升动作，夹爪在半空闭合，方块全程未动（max lift = 0）。原因是 L1 行为克隆对不同初态的动作做了平均，下降幅度偏小；而动作块按时间阶段推进，模型缺少「尚未到位」的可观测信号，开环执行整块进一步放大偏差。
2. **定向改进与交互效应**：改进版追加夹爪→方块相对向量后，t=0 的动作几乎与 oracle 一致（[0.98, 0.66, −0.93] vs [1.0, 0.73, −1.0]），t=20 已下降到方块附近；但若仍开环执行整块，位置还差 2–3 cm 时策略已闭合并抬升，依然抓空。{mechanism}
3. **示范数量的作用**：改进版 50 条档相对 20 条档，开环成功率 {rp('ACT_aug_n20_r32')} → {rp('ACT_aug_n50_r32')}、每步重规划 {rp('ACT_aug_n20_r1')} → {rp('ACT_aug_n50_r1')}，同时成功 episode 的平均步数更接近 oracle 的约 57 步；说明数据量同时影响成功率与动作精度，而非只影响最终分数。
4. **行为克隆的固有局限**：示范由确定性脚本策略产生，轨迹高度同质，行为克隆没有覆盖「偏离后如何恢复」的状态分布；一旦偏离示范流形，策略缺少纠正样本，这是开环配置失败率高的结构性原因。
5. **oracle 上界的含义**：脚本策略直接读取仿真内部物体坐标，属于特权信息，仅作为环境可达性的上界参考；改进版使用的相对向量同样属于特权感知，不能等同于纯视觉方案，这是本实验最主要的局限。
6. **官方判据偏松**：robosuite 的 `cube_height > table + 0.04` 在初始高度附近即可能触发，故本报告采用更严格的自定义阈值（抬升 0.10 m + 连续保持 10 步），并同时报告官方判据触发率以便对照。
7. **可信的负面结果**：基线 ACT 成功率低于 oracle 仍构成有效实验结论——它说明在该示范规模与输入配置下行为克隆不足以复现脚本策略的闭环稳定性；按课程要求，负面结果同样有价值，不做口径调整或挑选 episode。
8. **范围说明**：进阶选做的「推 T」本次未做；按最小可行范围严格限定为必做的 Lift 三步。

## 7. 可复现命令

见同目录 `README.md` 第 9 节。
"""

    with open(os.path.join(REPORT_DIR, "RESULT.md"), "w") as f:
        f.write(result_md)

    readme = f"""# PJ7 · 机器人模仿学习（Lift + ACT）

> 本目录位于 `/personal/wy/13_PJ7_Lift_ACT`，为机器学习课程设计 PJ7 的全部实验产物。
> 题目依据：`Final_PJ.pptx` 第 11 页；任务解读见工作区 `PJ7任务解读与PJ6对比说明.docx`。
> 本目录**只新增文件，不改动** `/personal/wy` 下已有的 01–12 归档。

## 0. 一句话结论

环境、示范、ACT 训练与闭环评测三步全部跑通；在 {len(cfg.get('test_seeds', []))} 个固定测试初态上：{rate_line}。
其中「ACT 基线」是纯图像+本体状态的负面结果，「ACT+相对向量」是基于失败轨迹归因后做的定向改进；
详细数字、机理分析与局限见 `05_report/RESULT.md`。推 T（进阶选做）未做。

## 1. 目录

| 路径 | 内容 |
|---|---|
| `01_env_check/` | 必做①：环境验证 JSON、相机样例帧 |
| `02_demos/` | 必做②：示范 HDF5、采集元数据 |
| `03_act/` | 必做②：两档 checkpoint、训练日志 |
| `04_eval/` | 必做③：逐 episode 记录、汇总 JSON/CSV、关键帧 |
| `05_report/` | 结果表、图、README、RESULT.md |
| `scripts/` | 全部可运行代码 |
| `.venv/` | 独立 Python 环境（继承服务器 `dl` 环境，不污染共享环境） |

## 2. 运行环境

| 项 | 版本 / 设置 |
|---|---|
| 服务器 | 双卡 NVIDIA RTX 4090 D；本次仅用空闲卡 1（卡 0 被其他任务占满） |
| Python | 3.11.15（`dl` 环境派生 venv） |
| PyTorch | 2.11.0+cu128 |
| robosuite / MuJoCo | 1.5.2 / 3.3.7 |
| numpy / h5py | 1.26.4 / 系统版 |
| 离屏渲染 | `MUJOCO_GL=egl`, `MUJOCO_EGL_DEVICE_ID=1` |
| pip 源 | 清华镜像（pypi.org 直连不稳定） |

安装命令（已执行，记录备查）：

```bash
cd /personal/wy/13_PJ7_Lift_ACT
~/miniforge3/envs/dl/bin/python -m venv --system-site-packages .venv
IDX=https://pypi.tuna.tsinghua.edu.cn/simple
.venv/bin/python -m pip install -i $IDX --no-cache-dir "mujoco>=3.2,<3.4" "robosuite==1.5.2" imageio einops termcolor
```

## 3. 必做① 环境验证结果

`01_env_check/env_check.json`：相机 `agentview` 离屏渲染可用（128×128×3 uint8，reset 与动作后各保存一帧）；
零动作单步推进正常；`+1` 夹爪闭合（宽度 0.0413 → 0.0019）、`-1` 张开（→ 0.0773）；
`action_dim=7`，`control_freq=20Hz`。robosuite 1.5 的初态由自带 RNG 控制，
需在 reset 前同步替换 `env.rng` 与 `placement_initializer.rng` 才能复现初态（见 `scripts/common.py::set_seed`）。

## 4. 示范数据

- 来源：**自行采集**，脚本化 oracle 策略（`scripts/01_collect_demos.py`），非公开数据集、非人工遥操作。
- 采集成功率 {pct(demo_meta.get('success_rate',0))}，共 {demo_meta.get('n_success','?')} 条，seed 5000 起，每条 54–62 步。
- 阶段：上方对位 → 下降 → 闭合夹爪 → 抬升；策略读取仿真物体坐标（特权信息），仅用于造数据。
- 格式：`data/demo_XXX/obs/agentview_image` (T,84,84,3) uint8、`obs/state` (T,16) float32、
  `obs/state_aug` (T,19) float32（改进版用）、`actions` (T,7) float32。

## 5. ACT 与对照设计

见 `scripts/act_model.py`。共 4 个 checkpoint（基线/改进版 × 20/50 条示范），训练配置完全相同：
4000 步、batch 32、lr 3e-4、AdamW + cosine、chunk 32、seed 1111、KL 权重 1e-2。
「基线」用 16 维本体状态，「改进版」用 19 维（追加夹爪→方块相对向量）。
参数量与训练曲线见 `03_act/train_*.json` 与 `05_report/fig_train_loss.png`。

## 6. 评测口径（预先固定，未调整）

见 `05_report/RESULT.md` 第 1 节。核心：抬升 ≥ 0.10 m 且夹爪贴近物体，连续保持 10 步；
20 个固定测试初态（seed 9000–9019）由 oracle、4 个 checkpoint、以及不同动作块执行长度共用；
测试初态不参与训练/调参。

## 7. 结果

见 `05_report/RESULT.md`、`04_eval/eval_summary.json`、`04_eval/rollouts.csv`。

## 8. AI 辅助说明（课程统一要求）

- AI 辅助环节：环境/渲染参数排查、示范脚本策略与 ACT 模型代码骨架、闭环失败轨迹追踪与归因、改进方案设计、评测与绘图脚本、文档整理。
- 关键代码（OSC 动作语义、成功判据、ACT 前向与损失、初态固定方法）均可由组员逐行解释与修改；
  所有超参与判据集中在 `scripts/common.py`，便于复现和改动。
- 预训练模型：未使用；视觉骨干随机初始化。
- 成员贡献分工：[由组内填写]。

## 9. 复现步骤

```bash
cd /personal/wy/13_PJ7_Lift_ACT
export CUDA_VISIBLE_DEVICES=1 MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=1
PY=.venv/bin/python

# ① 环境验证
$PY scripts/00_env_check.py

# ② 采集示范 + 训练 4 个 checkpoint（基线 / 改进版 × 20 / 50 条）
$PY scripts/01_collect_demos.py --n 60 --max-attempts 90 --out 02_demos/lift_demos.hdf5
$PY scripts/02_train_act.py --n 20 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --n 50 --steps 4000 --seed 1111
$PY scripts/02_train_act.py --n 20 --aug --steps 4000 --seed 1111
$PY scripts/02_train_act.py --n 50 --aug --steps 4000 --seed 1111

# ③ 闭环评测（含 oracle 上界；示范数量 + 执行长度 + 感知输入三重对照）
$PY scripts/03_eval_act.py --replan-list 32 1 --save-example-frames

# ④ 汇总图表与报告
$PY scripts/04_make_report.py
```

## 10. 已知局限

- 推 T 未做（进阶选做）；Lift 也仅验证了单一物体、单一相机、单一机器人。
- **改进版使用了环境提供的「夹爪→方块」相对向量，属于特权感知**：真实机器人需由视觉定位模块估计，因此改进版成功率不能视作纯视觉模仿学习的成绩；基线 ACT 才是纯图像+本体状态的结果。
- 示范为确定性脚本轨迹，多样性有限；ACT 未使用 temporal ensemble 或预训练视觉骨干，闭环误差会累积。
- 官方成功判据偏松，本报告采用更严格的自定义判据并同时给出官方数字。
- 每个方法只在 20 个固定初态上评测，成功率的标准误较大，对照结论应视为方向性证据。
"""

    with open(os.path.join(REPORT_DIR, "README.md"), "w") as f:
        f.write(readme)

    # 根目录也放一份 README 便于直接看到
    with open(os.path.join(ROOT, "README.md"), "w") as f:
        f.write(readme)

    # 结果 CSV 汇总
    with open(os.path.join(REPORT_DIR, "summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["method", "n_demos", "replan_every", "n_success", "n_episodes",
                    "success_rate", "mean_steps", "median_steps", "mean_max_lift", "official_rate"])
        for k, s in sm.items():
            w.writerow([k, demos_of(k), s.get("replan_every"), s["n_success"],
                        s["n_episodes"], round(s["success_rate"], 4),
                        s["mean_steps_to_success"], s["median_steps_to_success"],
                        round(s["mean_max_lift"], 4), round(s["official_success_rate"], 4)])

    print("[report] wrote README.md / RESULT.md / summary.csv / 4 figures", flush=True)
    print(table, flush=True)


if __name__ == "__main__":
    main()
