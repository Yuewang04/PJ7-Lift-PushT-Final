#!/usr/bin/env python
"""D2-2 / DEFENSE Q&A HANDBOOK.

ZERO EPISODE. READ-ONLY. NOT A MECHANISM ROUND.

The instructor's Final_PJ.pptx slide 13 requires "准备回答实现细节" (be ready to
answer implementation details) and slide 12 requires AI-assistance disclosure,
experimental evidence, fair evaluation and result analysis.

This script compiles 30 likely technical challenges into a single drillable
handbook. Every answer is grounded in a frozen JSON / script / report section
that is verified to exist on disk. No number is invented, no verdict is
re-scored, no episode is run.

Outputs (NEW files under results/delivery_defense/):
  D2-2_答辩Q&A深度手册.md
  D2_qa_handbook_certificate.json
"""
import os
import re
import json
import hashlib
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "delivery_defense")
os.makedirs(OUT, exist_ok=True)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def exists(rel):
    return os.path.isfile(os.path.join(ROOT, rel))


# Each Q: id, category, question, answer, evidence[], deck_page, trap, followup
QA = [
    # ---------------- A. 任务与口径 ----------------
    dict(id="Q01", cat="A 任务与口径",
         q="你们到底把必做三小项都做完了吗？逐条说，不要只讲结论。",
         a=("①环境验证：`scripts/00_env_check.py` 实跑 robosuite 1.5.2 / MuJoCo 3.3.7，"
            "验证 agentview 相机、OSC_POSE 控制与 reset，结果 `01_env_check/` 与 `results/env_check.json`。"
            "②用抓取抬起示范训练 ACT：自采 60 条，按 20 / 50 两档训练，`scripts/02_train_act.py` + `scripts/act_model.py`，权重在 `03_act/`。"
            "③闭环测 Lift 并比较示范数量或执行长度：`stats_v3.json::method_ci` 给出 20/50 × 块长 32/1 的完整对照，"
            "另有独立 holdout 30 初态。三小项都完成，且③是超额（数量与长度两维都做了）。"),
         ev=["scripts/00_env_check.py", "scripts/02_train_act.py", "scripts/act_model.py",
             "results/stats_v3.json", "results/env_check.json",
             "results/PJ7_课程要求逐条完成度核查.md"],
         page="P2 / P3 / P6",
         trap="不要把「达标」只挂在 ACT 上；ACT 线本身是可信负面，达标靠后面的可部署检索规划策略。",
         fu="追问「环境验证有没有截图/日志」→ `01_env_check/` 与 `results/env_check.json` 是实跑产物，P3 列了版本与输入维度。"),

    dict(id="Q02", cat="A 任务与口径",
         q="老师强调「预先固定成功阈值、保持时长与测试初态」，你们具体怎么固定的？",
         a=("口径自 v1 起写死在 `scripts/common.py` 与评测脚本里，v3 全程未改："
            "Lift 为 cube 抬升 ≥0.10 m 且夹爪距 cube ≤0.10 m、连续保持 10 步、250 步上限、TEST_SEEDS 9000..9019；"
            "推 T 为 coverage ≥0.90、连续 5 步、300 步上限。所有超参只在训练初态 5000..5009 上选，"
            "测试初态只评测一次且预注册文件 mtime 早于评测开始时间。"),
         ev=["scripts/common.py", "scripts/03_eval_act.py", "scripts/110_pusht_lbx.py",
             "06_pusht/v359_preregistration.json", "results/PJ7_FINAL_REPORT_v321.md"],
         page="P3 / P4 / P11",
         trap="不要说「后来调了一下阈值效果就好了」——阈值敏感性只作补充诊断，绝不事后放宽主判据。",
         fu="追问「怎么证明 mtime 更早」→ 预注册脚本硬校验 `spec_mtime < evaluation_started`，见 `v321_holdout7_formal.json` 两个时间字段。"),

    dict(id="Q03", cat="A 任务与口径",
         q="老师写「所选环境须支持 Lift 与推 T」，你们用了两套环境，是不是不符合要求？",
         a=("如实承认：Lift 用 robosuite 1.5.2 / MuJoCo 3.3.7 的 Panda Lift，推 T 用 gym-pusht 0.1.8 + "
            "LeRobot 官方 `lerobot/pusht`。两套是不同环境，**不能**算作「一个环境同时支持两个任务」。"
            "我们已写 `results/给老师的双环境口径说明.md` 主动提交老师确认，"
            "并在 15 页答辩版 P12 列为必须主动披露的口径边界第一条。"
            "两个任务都各自完整做了，但这条口径差异需要老师裁定，我们不掩饰。"),
         ev=["results/给老师的双环境口径说明.md", "results/PJ7_课程要求逐条完成度核查.md",
             "results/PJ7_v3_Pre_答辩版_15p.pptx"],
         page="P12 / P15",
         trap="绝不能含糊说「我们环境支持两个任务」；这是目前最可能被扣分的口径项，主动摊开比被问出来好。",
         fu="追问「若老师不认可怎么办」→ 备选 B：明确标注口径差异、分别报告两套结果，不合并、不伪装成单环境。"),

    dict(id="Q04", cat="A 任务与口径",
         q="推 T 用 coverage≥0.90 连续 5 步，可 gym-pusht 源码是 0.95 就终止，这不冲突吗？",
         a=("确实存在边界冲突，我们做了源码核对并如实写进报告 §10.32.1：环境 `success_threshold=0.95`、"
            "`terminated = coverage > 0.95`，主判据却要求停在 [0.855, 0.95) 的窄带，"
            "推得越准反而越容易触发终止而判失败（我们称之为「终止悬崖」）。"
            "发现后**没有**放宽预注册口径，也没有重跑旧盲测；只把它作为失败模式归因，"
            "后续轮次在同一冻结判据下继续比较。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md"],
         page="P9 / P12",
         trap="不要说「所以 0/20 其实是被判据坑了」——负面结论仍成立，阈值审计显示官方示范同判据下也只有 4.85% 通过。",
         fu="追问「那为什么不改判据」→ 主判据事前冻结，事后改判据等于 p-hacking；改了历史 12 轮就不可比。"),

    dict(id="Q05", cat="A 任务与口径",
         q="报告 §10.1 写「部分达成」，§10.21 又写「达标」，到底哪个算数？",
         a=("两处都是**原文保留**，因为报告是 append-only、不回填历史。§10.1 是 v3.13 时期的自评，"
            "当时推 T 只有 2/20，所以写「部分达成」；§10.21 是 v3.21 第七组确认集 17/20、四条硬准则 4/4 之后的判定，"
            "写「选做效果完成度：达标」。正确读法是**按时间线**：早期不达标，v3.21 起达标。"
            "我们已经在 `PJ7_课程要求逐条完成度核查.md` 与答辩版 P12 里把这个口径差异单独列出来。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/PJ7_课程要求逐条完成度核查.md"],
         page="P12",
         trap="不要试图把 §10.1 删掉或改写；「新旧自评并存」是主动披露项，删了反而失去可追溯性。",
         fu="追问「那提交时以哪句为准」→ 以 §10.21 及第七组冻结 JSON 为准，并附时间线说明。"),

    # ---------------- B. 环境与数据 ----------------
    dict(id="Q06", cat="B 环境与数据",
         q="环境验证具体验证了哪几件事？有没有真跑？",
         a=("`scripts/00_env_check.py` 在远端真实执行，设置 `MUJOCO_GL=egl`，"
            "检查 robosuite / MuJoCo 版本、创建 Panda Lift、读取 agentview 84×84×3 相机帧、"
            "执行 OSC_POSE delta 7 控制步、调用 reset 并核对 RNG 同步，输出 `01_env_check/` 与 `results/env_check.json`。"
            "不是文档声明，是实跑产物。"),
         ev=["scripts/00_env_check.py", "results/env_check.json"],
         page="P2 / P3",
         trap="不要说「我们确认了环境可用」就完事；要能报出版本号、图像尺寸、控制维度。",
         fu="追问「为什么用 EGL」→ 远端无显示器，离屏渲染；同样机制也用于 504×504 高分辨率真实帧重放。"),

    dict(id="Q07", cat="B 环境与数据",
         q="Lift 的 60 条示范是怎么来的？是人工遥操作吗？",
         a=("如实说明：是**脚本策略成功轨迹**自采的 60 条，不是人工遥操作；"
            "训练用 20 / 50 两档，固定其余超参。报告 §3 与 §13 都写了数据自采口径。"
            "这与推 T 用的 LeRobot 官方人类遥操作示范是两回事，不要混为一谈。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/README_v3.md"],
         page="P4",
         trap="不要把自采脚本轨迹包装成「人工示范」；老师第 12 页要求数据来源可解释。",
         fu="追问「脚本策略是不是泄漏了真值」→ 采集阶段用了脚本，评测阶段策略只读图像+本体；报告 §3 区分了采集与评测。"),

    dict(id="Q08", cat="B 环境与数据",
         q="推 T 的 206 条 / 25650 帧从哪来？用了预训练权重吗？",
         a=("来自 LeRobot `lerobot/pusht` v3 官方人类遥操作示范（hf-mirror.com，2026-11-05），"
            "含 `data/actions (25650,2)`、`data/images (25650,96,96,3)`、`data/states (25650,2)`、"
            "`data/episode_len (206,)`；数据集本身在远端 `06_pusht/pusht_demos.hdf5`，"
            "本地提交包保留的是**冻结 sha256 `75b7dd9e89a2bcaf22193c0fdfc3848ed88e99742cccf51b92891e2ca5bc7d4e`**"
            "与训练证书，可核对数据来源而不必假设文件在场。"
            "训练 20 / 50 / 206 三档，按 episode 划分。ACT 是自行实现的精简版，**未使用任何预训练权重**；"
            "v3.58 的 conditional DDPM 也是从零在这份数据上训练的。"),
         ev=["06_pusht/v358_train_certificate.json", "06_pusht/v358_scope_preregistration.json",
             "results/PJ7_FINAL_REPORT_v321.md"],
         page="P4 / P5",
         trap="不要把外部论文的高成功率搬来当本项目分数；口径不同，§10.31.2 有可比性警告。",
         fu="追问「数据会不会和测试初态重叠」→ 示范是固定的官方数据，测试初态是各组全新独立 seed 池，集合级新颖性有证书。"),

    dict(id="Q09", cat="B 环境与数据",
         q="固定测试初态到底怎么保证？换个 seed 就换个结论怎么防？",
         a=("评测器统一生成并同步全部 RNG：`env.rng`、`placement_initializer.rng` 以及各 sampler.rng 全部同步；"
            "Lift 用 9000..9019，推 T 各组均为**全新独立 seed 池**（如 v3.59 为 3300000..3301599）。"
            "`scripts/761_v359_seed_novelty.py` 做过集合级证明：1280 个新 seed 与 7676 个历史 seed 交集为 0。"),
         ev=["06_pusht/v359_seed_novelty.json", "scripts/761_v359_seed_novelty.py",
             "results/README_v3.md"],
         page="P4 / P11 / P15",
         trap="不要只说「我们换了随机种子」；要能给出集合级零交集证明，否则容易被追问成挑种子。",
         fu="追问「没跑过的 seed 会不会留着以后回捞」→ 预注册一次性冻结 B1/B2，跑完即封存，不追加、不回捞。"),

    # ---------------- C. ACT 与必做结果 ----------------
    dict(id="Q10", cat="C ACT 与必做",
         q="你们的 ACT 具体是什么结构？为什么输出 32 步动作块？",
         a=("自行实现的精简 ACT：图像 CNN + 本体状态 + Transformer + CVAE，输出 32 步 action chunk；"
            "训练 4000 步、lr 3e-4、batch 32，代码 `scripts/act_model.py`、`scripts/02_train_act.py`。"
            "32 步动作块来自 ACT / ALOHA 的 action chunking 设定，也是我们「执行长度」对照里的 r32 档；"
            "另一档 r1 是逐步执行，用来检验块长本身的影响。"),
         ev=["scripts/act_model.py", "scripts/02_train_act.py", "results/README_v3.md"],
         page="P4 / P6",
         trap="不要说「用了官方 ACT 仓库」；是精简自实现，§13 引用的是方法学出处 Zhao et al. 2023。",
         fu="追问「HWC→CHW 修过吗」→ 修过，推理 `predict()` 的维度顺序修正写在 §13 成员贡献②，可逐行解释。"),

    dict(id="Q11", cat="C ACT 与必做",
         q="比较示范数量（20 / 50 条）得出了什么结论？",
         a=("在固定初态 20 个 TEST_SEEDS 上：20 条示范 r32/r1 都是 0/20；50 条示范 r32 仍 0/20、r1 只有 1/20。"
            "也就是说单纯加示范数量**不能**解决闭环失败。"
            "这一格是老师要求的「比较示范数量」，我们如实报了原 RGB-ACT 的低基线，没有藏。"),
         ev=["results/stats_v3.json", "results/eval_summary.json"],
         page="P6",
         trap="不要把后面加图像增广的 15/20 说成「50 条示范的效果」；那是增广+逐步重规划的联合结果。",
         fu="追问「那不是说明数据没用吗」→ 根因诊断指向长时程富接触闭环控制，不是数据量；见 §9 与 §10.10。"),

    dict(id="Q12", cat="C ACT 与必做",
         q="执行长度 32 步块 vs 逐步 r1，结论是什么？",
         a=("对照显示：原始 ACT 下 r32 与 r1 都是 0/20；加上自适应逐步重规划后 `r1_call` 达 16/20（80%），"
            "而 `r32_call` 仍 0/20。说明**闭环重规划节奏**比单纯的块长更关键；"
            "这与后面 v3.55 CAC 专门检验「置信度驱动的承诺长度」是同一条问题线的延续。"),
         ev=["results/stats_v3.json", "results/eval_v3_adaptive_call.json"],
         page="P6 / P10",
         trap="不要说「块长越短越好」是普适结论；这是本项目该策略、该判据下的观察。",
         fu="追问「16/20 的 CI 是多少」→ Wilson 95% [0.584, 0.919]，见 `stats_v3.json::method_ci`。"),

    dict(id="Q13", cat="C ACT 与必做",
         q="ACT 0/20 会不会只是实现 bug？你们怎么排除的？",
         a=("没有把它只写成一个数字：做了开环误差、常量基线、渲染域对齐、动作重放、"
            "Mask-ACT 单变量消融、阈值审计与终止悬崖核对，逐项排查后把根因定位到"
            "接触动力学的长时程闭环控制，而不是数据、动作空间或输入表示。"
            "另外报告 §10.32 记了一次自我纠错：v3.6 曾把 π/2 坐标系偏置误报成「视觉角度误差 1.463 rad」，"
            "减去偏置后约 3°，旧归因就地撤回、不静默改。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/eval_pusht_mask.json",
             "results/alignment_probe.json", "results/replay_probe.json"],
         page="P5 / P9",
         trap="不要说「我们排除了所有 bug」；准确说法是「逐项排查后根因指向控制层面」，仍是负面结果。",
         fu="追问「可信负面结果有什么价值」→ 老师第 12 页明文「可信的负面结果同样具有价值」；我们给了可证伪的根因链。"),

    dict(id="Q14", cat="C ACT 与必做",
         q="必做 Lift 最后到底做到多少？哪个是可部署的？",
         a=("`stats_v3.json::method_ci` 的改进档：`ACT_aug_n50_r1` 15/20 = 75%（Wilson [0.531, 0.888]），"
            "`r1_call` 16/20 = 80%（[0.584, 0.919]），独立 holdout 30 初态 22/30 = 73.3%（[0.556, 0.858]）。"
            "这些都是**可部署**策略（只读图像+本体的闭环），不是教师上界。"
            "老师要的「20/50 或执行长度」两档对照也都做了。"),
         ev=["results/stats_v3.json", "results/eval_v3_holdout.json"],
         page="P6",
         trap="不要把 `oracle 20/20` 或教师上界拿来当 Lift 成绩；`oracle` 在表里明确是特权基线。",
         fu="追问「22/30 是不是另一个测试集刷出来的」→ holdout 是 9020..9049 留存初态，只作泛化诊断、不参与任何选择。"),

    # ---------------- D. 推 T 与达标 ----------------
    dict(id="Q15", cat="D 推 T 与达标",
         q="选做「用推 T 示范训练 ACT 再测试」，你们做出来了吗？85% 是 ACT 做到的吗？",
         a=("做了，但结论是**可信负面**：原 RGB-ACT 在冻结判据下 0/20，20/50/206 三档都试过。"
            "85% 不是 ACT 做到的，而是换成可部署的「官方示范检索 + exact-SFC 前瞻规划 + 单帧视觉角度估计」"
            "（LBX / VABE）后，在第七组全新独立确认集上得到的。"
            "答辩版 P5 专门把「ACT 是可信负面，达标策略不是 ACT」做成一页，避免含糊。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/stats_v3.json",
             "results/v321_holdout7_formal.json"],
         page="P5 / P7 / P13",
         trap="这是最容易被抓的点：绝不能把 85% 归给 ACT。老师第 11 页要的是「训练 ACT 并测试」，我们照做了并如实报负面。",
         fu="追问「那是不是没完成选做」→ 训练+测试都完成；达标判定来自后续同一任务内的可部署策略，报告 §10.21 写明。"),

    dict(id="Q16", cat="D 推 T 与达标",
         q="LBX / VABE 到底读什么？会不会偷看仿真内部状态？",
         a=("推理只读 `obs[\"pixels\"]`（96×96 RGB）与 `obs[\"agent_pos\"]`，"
            "不读 `block.angle`、`block.position`、`coverage`、`reward`、第二模拟器或任何特权状态。"
            "`v353_vabe.py` 的估计器是 12 维纯视觉特征 + `12→24→12→1` 的 numpy MLP 与连续角度残差 ridge；"
            "规划用 `bcp.rollout()` 在**同一个 pymunk 模拟器**里做精确分支前瞻（exact-SFC），不是读真值。"
            "教师臂 `LBX_TEACHER` 才读 live 特权状态，且被永久排除在所有比较之外。"),
         ev=["results/v353/v353_blind_verdict.json", "scripts/110_pusht_lbx.py",
             "scripts/86_pusht_bcp.py", "_work/v354/tpl/v353_vabe.py"],
         page="P5 / P7 / P11",
         trap="不要把 exact-SFC 前瞻说成「用了仿真真值」；它是可部署的动作条件 rollout，输入仍是观测。",
         fu="追问「π 分支怎么从单帧看出来」→ T 块二阶中心矩对 θ 与 θ+π 相同，真正携带分支信息的是主轴对齐三阶矩 principal_skew。"),

    dict(id="Q17", cat="D 推 T 与达标",
         q="「四条事前硬准则 4/4」具体是哪四条？数值多少？",
         a=("在 `06_pusht/v321_holdout7_preregistration.json` 里事前写死、四条全需满足："
            "① LBX_FROZEN 成功率 ≥13/20（实测 17/20 PASS）；"
            "② 同组严格高于 OCVC_10_DRBH（85% vs 35% PASS）；"
            "③ McNemar 精确双侧 p<0.05 vs OCVC（p=0.012939 PASS）；"
            "④ 配对 bootstrap 95% CI 下界 >0（delta=0.3162，CI [0.1389, 0.4957]，p_bootstrap=0.0004 PASS）。"
            "四条全过 → Tier 1。"),
         ev=["results/v321_holdout7_formal.json", "results/PJ7_FINAL_REPORT_v321.md"],
         page="P7",
         trap="不要只报 17/20 就说「显著」；Tier 1 来自四条事前准则，不是来自点估计更高。",
         fu="追问「为什么主比较器选 OCVC」→ 事前在预注册里指定，是同组上代方法；教师被明文排除。"),

    dict(id="Q18", cat="D 推 T 与达标",
         q="教师 90%（18/20）比你们 85% 还高，为什么不算成绩？",
         a=("`LBX_TEACHER` 读 live 特权状态，是**不可部署的上界**，"
            "在 `v321_holdout7_formal.json::statistics_declared` 里明文写「excluded from EVERY comparison」。"
            "报告 §10.7 起反复强调 teacher gain 永远不能报告成可部署提分；"
            "答辩版 P7、P11、P12 三处都主动写了这条。"
            "我们能报的可部署分数是 17/20 = 85%（Wilson [0.6396, 0.9476]）。"),
         ev=["results/v321_holdout7_formal.json", "results/PJ7_FINAL_REPORT_v321.md"],
         page="P7 / P11 / P12",
         trap="绝不能说「我们最高做到 90%」；teacher 是特权上界，不是本组策略成绩。",
         fu="追问「那 45/60=75% 又是什么」→ 跨块合并的绝对水平估计，描述性，不是主效应、不是提分。"),

    dict(id="Q19", cat="D 推 T 与达标",
         q="v3.54 的 110/160 → 128/160 是不是又一个新的提分机制？",
         a=("不是新机制，是**前瞻功效充足的独立确认性复制**：v3.53 VABE-BR 在 N=80 上 Δ+0.1375、"
            "p=0.052239 是欠功效近失（TIER-3 NEGATIVE 4/5）；v3.54 冻结**同一机制**，"
            "换全新独立 seed 池、事前把 N 设为 160，得到 OFF 110/160 → ON 128/160，"
            "Δ+0.1125、p=0.022241389472860112、95% CI [0.015320, 0.197323]、C1–C5 5/5 → TIER-1。"
            "它确认的是 v3.53 的机制，**不回溯修改** v3.53 已发布的 TIER-3 结论，也没有合并 p 值。"),
         ev=["results/v354/v354_blind_verdict.json", "results/v353/v353_blind_verdict.json",
             "results/PJ7_FINAL_REPORT_v321.md"],
         page="P8 / P10",
         trap="不要把 v3.54 说成「新机制带来提分」，也不要把两轮 p 值合并成一个更小的 p。",
         fu="追问「为什么 N 翻倍 p 就过线」→ 同机制、更小 Δ，只因事前功效提高；报告 §10.55 有功效对比。"),

    # ---------------- E. 统计与合规 ----------------
    dict(id="Q20", cat="E 统计与合规",
         q="McNemar 精确双侧怎么算的？为什么不用 t 检验 / 直接比成功率？",
         a=("因为 OFF/ON 在**同一批配对 seed** 上评测，结局是二值成功/失败，"
            "所以用配对四格表的精确二项检验：只看不一致对 (gained g, lost l)，"
            "`p = min(1, 2·Σ_{i=0..min(g,l)} C(n,i)/2^n)`，n=g+l。"
            "实现在 `scripts/v359_analyze.py::mcnemar_exact`（v3.52 起冻结、逐轮逐字复用）。"
            "直接比两个成功率会丢掉配对信息；t 检验不适用于二值配对结局。"),
         ev=["scripts/v359_analyze.py", "scripts/v358_analyze.py", "results/v354/v354_blind_verdict.json"],
         page="P7 / P8 / P11",
         trap="不要说「p<0.05 所以效果提升」；还要同时满足 C1（Δ>0）等 5 条，且 Δ<0 时的显著是**显著变差**。",
         fu="追问「能不能现场重算」→ D2-1 对账已从原始分片独立重算 4 轮，p 与 CI 全部逐位一致。"),

    dict(id="Q21", cat="E 统计与合规",
         q="95% CI 用什么方法？为什么 C2 不过就不算提分？",
         a=("配对 delta 的 CI 用整数参数 Beta 分位数构造（等价于二项尾概率），"
            "实现 `delta_ci(g,l,N)` 在 `scripts/v359_analyze.py`，逐轮冻结未改。"
            "C2 是「McNemar 精确双侧 p<0.05」，事前冻结在 C1–C5 里；"
            "Tier 规则是 `5/5 → TIER-1`、`4/5 且 C2 → TIER-2`、否则 `TIER-3 NEGATIVE (n/5)`。"
            "v3.53 Δ+0.1375 但 p=0.052239、CI 下沿跨 0，按规则就是 TIER-3，不是提分。"),
         ev=["scripts/v359_analyze.py", "results/v353/v353_blind_verdict.json",
             "results/v354/v354_blind_verdict.json"],
         page="P8 / P10 / P15",
         trap="不要事后把 C2 门槛放宽到 0.10 或改 Tier 规则；这是项目最核心的红线。",
         fu="追问「没 scipy 怎么算 Beta 分位数」→ D2-1 用恒等式 I_x(a,b)=P(Bin(a+b-1,x)≥a)，验证到 ≤2e-16。"),

    dict(id="Q22", cat="E 统计与合规",
         q="「唯一一次盲测」怎么保证？DEV、CAL 到底是什么角色？",
         a=("每轮事前冻结一份 `*_preregistration.json`（含 seed 池、N、C1–C5、Tier、失败规则、rule_sha256），"
            "B1+B2 一次性同批提交、中途不查看、跑完一次性裁决。"
            "`CAL` 永久排除；`DEV` / `H` 是**描述性 ONLY**，不是 stopping rule，不并入主效应、不用来调参。"
            "v3.59 的 H/DEV 各 40 个 episode 就只写在描述性小节，主终点是 B1+B2 的 N=1200。"),
         ev=["06_pusht/v359_preregistration.json", "06_pusht/v359_dev_screen.json",
             "06_pusht/v359_blind_verdict.json", "results/PJ7_FINAL_REPORT_v321.md"],
         page="P10 / P11",
         trap="不要把 DEV 的正向数字（如 v3.58 H +0.0250、DEV +0.0500）拿来讲成效果提升。",
         fu="追问「DEV 上选过参数吗」→ 只在训练/开发初态上选，确认集从不参与调参；seed 池集合级零交集。"),

    dict(id="Q23", cat="E 统计与合规",
         q="你们跑了 36 轮，是不是一直在换 seed / 回捞盲测直到跑出显著？",
         a=("没有。每轮都是**全新独立 seed 池 + 新预注册 + 一次盲测**，"
            "历史结果原样保留、不合并、不重新裁决、不追加 seed。"
            "v3.56 的 12 轮元分析里 11 轮是 TIER-3、3 轮统计显著**变差**、只有 1 轮 TIER-1；"
            "如果是在挑 seed，不会出现这么多如实发布的显著变差。"
            "D2-1 又从原始分片独立重算了 4 轮全部统计量，与裁决一致。"),
         ev=["results/v356/v356_meta_analysis.json", "results/delivery_defense/D2_numeric_reconciliation.json",
             "06_pusht/v359_seed_novelty.json"],
         page="P10 / P11 / P15",
         trap="不要说「36 轮都在冲更高分所以总有正的」；要把负面如实讲成达标后的系统性机制探索。",
         fu="追问「那为什么还继续跑」→ 达标发生在 v3.21，之后是在 80%+ 基线上探索承重面，边际空间不足 20%。"),

    dict(id="Q24", cat="E 统计与合规",
         q="Δ>0 是不是就算提升？p<0.05 但 Δ<0 又是什么？",
         a=("Δ>0 **只是数值方向**，绝不等于显著性、Tier-1/2 或效果提升；"
            "必须 C1–C5 全过且 C2 显著才是 TIER-1。"
            "p<0.05 且 Δ<0 是**统计显著变差**，同样是负面结果："
            "例如 v3.48 Δ-0.1500 / p=0.04277395、v3.50 Δ-0.2125 / p=0.00763208、"
            "v3.52 主终点 Δ-0.4125 / p=1.0258e-07。"
            "teacher gain、机制激活、headroom、审计全绿、归档 md5 一致、300 DPI 图、PPT 补页，也都不等于可部署提分。"),
         ev=["results/v356/v356_meta_analysis.json", "06_pusht/v359_blind_verdict.json",
             "results/PJ7_FINAL_REPORT_v321.md"],
         page="P10 / P15",
         trap="这是老师最容易设的陷阱题；答错等于把统计结论反着讲。",
         fu="追问「那 v3.59 的 k=1 子群 Δ+0.1088 呢」→ 见 Q27，post-hoc、描述性，不是预注册终点。"),

    # ---------------- F. 负面结果与创新 ----------------
    dict(id="Q25", cat="F 负面与创新",
         q="36 轮几乎全是负面，是不是说明方法路线整个错了？",
         a=("不掩盖：达标发生在 v3.21，之后 36 轮是在 80%+ 基线上继续追求更高绝对成功率，"
            "边际空间不足 20%，且冻结的 C1–C5 单次盲测门槛使小补丁极难通过——这是正确的科学行为，不是缺陷。"
            "v3.56 元分析给出关键证据：**C5 12/12**（每轮机制都真的生效），但只有 1 轮 TIER-1，"
            "说明瓶颈不是「机制没触发」。v3.59 的 OFF 基线 999/1200 = 83.25% 就是高基线的直接证据。"),
         ev=["results/v356/v356_meta_analysis.json", "06_pusht/v359_blind_verdict.json",
             "results/V356_EXTERNAL_LITERATURE_META_DIAGNOSIS.md"],
         page="P10",
         trap="不要把「机制都生效」包装成「所以方法有进展」；C5 生效 ≠ 提分。",
         fu="追问「那瓶颈到底在哪」→ 目前定位到 scoring / verification 接口与长时程富接触推控，仍是未解决局限。"),

    dict(id="Q26", cat="F 负面与创新",
         q="v3.58 真训练了 Diffusion Policy 却还是负面，是不是反驳了 Diffusion Policy？",
         a=("**没有反驳 Diffusion Policy**。v3.58 只换了「候选动作块的来源」："
            "把 KNN 检索官方示范换成真训练的 conditional DDPM 生成 32×2 动作块，"
            "然后**仍交给同一个冻结 exact-SFC verifier 与原候选一起打分**。"
            "唯一盲测 OFF 255/300 → ON 240/300，Δ-0.0500、p=0.067444612、TIER-3 NEGATIVE (1/5)。"
            "事后零 episode 归因显示采纳越多越差（≥4 次 Δ-0.4286，激活-结局 r=-0.3973），"
            "指向 verifier exploitation / open-loop drift。所以被反驳的是"
            "「只换候选来源、不换 verifier/控制器」这个注入点，不是 DP 方法本身。"),
         ev=["06_pusht/v358_blind_verdict.json", "06_pusht/v358_train_certificate.json",
             "results/V358_LDP_POLICY_CLASS_REPORT.md", "scripts/v358_ldp.py"],
         page="P10",
         trap="不要说「我们证明 DP 不行」；外部 DP 的成功率口径不同，项目里 DP 只作为候选生成器接入。",
         fu="追问「真训练了吗」→ 206 条 / 25650 帧、185/21 按 episode 划分、40 epochs，best val 0.066181 @ epoch 38，有训练证书。"),

    dict(id="Q27", cat="F 负面与创新",
         q="v3.59 事后分层里 k=1 那组 Δ+0.1088、CI 不跨 0，能不能当结论讲？",
         a=("**不能**。那是 post-treatment 的剂量-反应描述性分层，不是预注册终点，"
            "事前没有定义、没有单独功效、没有多重比较校正，且分层变量「LDP 采纳次数」本身受处理影响。"
            "报告里明确标注 `POST-HOC / DESCRIPTIVE ONLY`，不改 Tier、不用于反推参数、不升格为主结果。"
            "唯一预注册主终点是 N=1200 的 OFF 999/1200 → ON 983/1200，Δ-0.0133、p=0.35039725、TIER-3 NEGATIVE (1/5)。"),
         ev=["06_pusht/v359_blind_verdict.json", "results/V359_CAB_ADMISSION_BUDGET_REPORT.md"],
         page="P10",
         trap="这是典型的「挑子群讲好消息」，老师一问就会露馅；必须主动说明它只是描述性。",
         fu="追问「那 v3.59 到底测了什么」→ 它测的是 (LDP+CAB) 相对冻结 VABE-BR 的**净增量**，不隔离 CAB 纯效应，报告里已披露该局限。"),

    # ---------------- G. 复现与提交 ----------------
    dict(id="Q28", cat="G 复现与提交",
         q="代码怎么跑？README 里的命令真的都能执行吗？",
         a=("`results/README_v3.md` 给出环境、依赖与一键复现命令；"
            "`scripts/` 有 541 个编号脚本，核心模块 `act_model.py` / `common.py` / `figure_style.py`、"
            "评测 `03_eval_act.py` / `110_pusht_lbx.py`、统计 `v359_analyze.py`、"
            "训练 `02_train_act.py` / `741_v358_train.py` 都在。报告 §12 与附录 H 列了逐阶段命令。"
            "另外 `_work/v359/src/v359_final_selfcheck.py` 可实跑只读自查，"
            "输出 `AUDIT 959/959 | GATE 64/64 | PACKED 672/672` 与 `FINAL SELF-CHECK 17/17 ALL PASS`。"),
         ev=["results/README_v3.md", "_work/v359/src/v359_final_selfcheck.py",
             "results/PJ7_FINAL_REPORT_v321.md", "results/SUBMISSION_CHECKLIST.md"],
         page="P14",
         trap="不要说「所有脚本都能一键重跑」——评测 episode 依赖远端 GPU/仿真环境，能直接重跑的是只读自查与统计。",
         fu="追问「510/v353_vabe 在 scripts/ 里吗」→ 见 Q30，冻结副本在归档 tgz 与 `_work/v354/tpl/`，sha 一致，需要解出。"),

    dict(id="Q29", cat="G 复现与提交",
         q="你们说归档 md5 全一致、审计全绿，这能证明什么？",
         a=("能证明的是**可追溯性**：`archived_code_equals_executed_code = True`（v3.59 为 19/21 脚本）、"
            "evidence / closure tgz 的 md5 与 manifest 一致、原始数据分片可从归档重建裁决。"
            "v3.59 最终 `AUDIT 959/959`、`FINAL GATE 64/64`、`PACKED VERIFY 672/672`。"
            "**不能**证明的是：效果提升、统计显著、Tier、结论正确。"
            "审计绿和提分是两件事，报告与答辩版都明确写了这条边界。"),
         ev=["results/v359/v359_audit.json", "results/v359/v359_final_gate.json",
             "results/v359/v359_packed_verify.json", "results/delivery_defense/D2_numeric_reconciliation.json"],
         page="P11 / P14",
         trap="不要把「审计全绿」当成答辩的核心卖点；老师要的是结果与分析的证据。",
         fu="追问「D2-1 又额外证明了什么」→ 从原始分片独立重算 4 轮全部统计量与 Tier，239/239 一致，且发现 3 类交付层精度问题。"),

    dict(id="Q30", cat="G 复现与提交",
         q="AI 用了多少？你们自己能解释关键代码吗？还有哪些没交？",
         a=("按报告 §13 如实说明：实验方案设计、全部 `scripts/*.py`、标定/统计/报告与图表生成由 AI 辅助完成；"
            "关键代码（评测口径 `common.py`、`_CalLatchTracker`、训练/评测主循环、CAC 采样与加权损失、统计检验）"
            "组员能逐行说明与修改；所有实验在远端真实执行，数字来自 JSON 而非生成文本；"
            "**AI 不直接决定结论**——预注册判定、负面结果去留、口径变更由人工复核。"
            "**两项待补**：`CONTRIBUTION.md` 的 5 人姓名/学号/占比仍是占位；双环境口径待老师确认。"
            "另外交付层一个已知弱点：冻结的 `510_pusht_vabe.py` / `v353_vabe.py` 可运行副本在归档 tgz 与 "
            "`_work/v354/tpl/`，本地 `scripts/` 未平铺；两者 sha 与裁决冻结值一致，复现时需从归档解出。"),
         ev=["results/PJ7_FINAL_REPORT_v321.md", "results/CONTRIBUTION.md",
             "results/给老师的双环境口径说明.md", "results/SUBMISSION_CHECKLIST.md"],
         page="P11 / P14 / P15",
         trap="不要说「AI 只帮忙排版」；如实说 AI 深度参与代码，同时证明能解释与修改关键代码。",
         fu="追问「那两项待补会不会影响评分」→ 会，且不需要再跑实验：填 5 人信息 + 发双环境说明给老师即可。"),
]

# ---------------------------------------------------------------------------
# Validate evidence paths. Section references like "file.md §10.21" are
# resolved to the file part. Every unresolved path is reported, not ignored.
# ---------------------------------------------------------------------------
PATH_RE = re.compile(r"^((?:scripts|results|06_pusht|_work|01_env_check|03_act)/[^\s§,，、]+)")
missing = []
checked = 0
for q in QA:
    for e in q["ev"]:
        m = PATH_RE.match(e)
        if not m:
            continue
        checked += 1
        p = m.group(1).rstrip(".,;:`\"'）)")
        if not exists(p):
            missing.append({"q": q["id"], "path": p})

CERT = {
    "certificate": "D2-2 DEFENSE Q&A HANDBOOK (ZERO EPISODE, READ-ONLY)",
    "codename": "D2-2 / IMPLEMENTATION-DETAIL DRILL",
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "kind": "DELIVERY-LAYER DOCUMENT, NOT A MECHANISM ROUND",
    "episodes_run_by_this_script": 0,
    "policy_episodes": 0,
    "new_tier_claims": [],
    "new_success_rate_claims": [],
    "historical_files_modified": [],
    "n_questions": len(QA),
    "categories": sorted({q["cat"] for q in QA}),
    "evidence_paths_checked": checked,
    "evidence_paths_missing": missing,
    "all_evidence_paths_resolve": len(missing) == 0,
    "deck_pages_referenced": sorted({p.strip() for q in QA
                                    for p in q["page"].split("/")},
                                   key=lambda x: (len(x), x)),
    "open_items": [
        "CONTRIBUTION.md: 5 names / student IDs / contribution percentages",
        "Instructor confirmation of the two-environment interpretation",
        "510_pusht_vabe.py / v353_vabe.py live copies are archive-only (sha verified)",
        "06_pusht/pusht_demos.hdf5 is remote-only in the local submission package; "
        "its frozen sha256 is preserved in v358_train_certificate.json / v358_scope_preregistration.json",
        "scripts/v359_final_selfcheck.py lives at _work/v359/src/, not scripts/",
    ],
    "honest_boundary": ("This handbook changes no number, no verdict, no Tier and no seed. "
                        "It is preparation for answering implementation questions, not evidence "
                        "of an effect improvement."),
    "build_script": "scripts/782_d2_qa_handbook.py",
}

# ---------------------------------------------------------------------------
# Render handbook
# ---------------------------------------------------------------------------
L = []
L.append("# D2-2　答辩 Q&A 深度手册（30 条技术追问）")
L.append("")
L.append("> 依据老师 `Final_PJ.pptx` 第 13 页「准备回答实现细节」与第 12 页统一作业要求编写。")
L.append("> **零 episode**：本手册不改任何 Δ / p / CI / Tier / seed，不重跑任何评测，不新增结论。")
L.append("> 所有数字来自冻结 JSON；每条都附**证据文件路径**与**答辩翻页位置**。")
L.append("")
L.append("生成时间：%s" % CERT["created_utc"])
L.append("")
L.append("## 使用说明")
L.append("")
L.append("- **翻页位置**指 15 页答辩版 `results/PJ7_v3_Pre_答辩版_15p.pptx`；"
         "83 页研究档案 `PJ7_v3_Pre_CAC_v359_83p.pptx` 留作备查附录。")
L.append("- **红线提示**是这一问最容易答错的地方，务必按提示措辞，不要临场发挥。")
L.append("- **追问预案**是老师顺着再问一句时的标准接法。")
L.append("- 答辩只讲 15 页（约 15 分钟量级），不要把 83 页研究档案从头翻一遍。")
L.append("")
L.append("## 题目索引")
L.append("")
L.append("| 分类 | 题号 | 主题 |")
L.append("|---|---|---|")
cur = None
for q in QA:
    topic = q["q"].replace("你们", "").replace("？", "")[:34]
    if q["cat"] != cur:
        L.append("| **%s** | %s | %s |" % (q["cat"], q["id"], topic))
        cur = q["cat"]
    else:
        L.append("| | %s | %s |" % (q["id"], topic))
L.append("")
L.append("---")
L.append("")

cur = None
for q in QA:
    if q["cat"] != cur:
        L.append("## %s" % q["cat"])
        L.append("")
        cur = q["cat"]
    L.append("### %s　%s" % (q["id"], q["q"]))
    L.append("")
    L.append("**标准回答**")
    L.append("")
    L.append(q["a"])
    L.append("")
    L.append("**证据文件**")
    L.append("")
    for e in q["ev"]:
        L.append("- `%s`" % e)
    L.append("")
    L.append("**答辩翻页**：%s" % q["page"])
    L.append("")
    L.append("> ⚠️ **红线提示**：%s" % q["trap"])
    L.append("")
    L.append("**追问预案**：%s" % q["fu"])
    L.append("")

L.append("---")
L.append("")
L.append("## 附：答辩前最后 3 件事（不需要再跑实验）")
L.append("")
L.append("1. 填 `results/CONTRIBUTION.md` 的 5 人姓名 / 学号 / 贡献占比（目前是占位，唯一确定未交项）。")
L.append("2. 把 `results/给老师的双环境口径说明.md` 发给老师确认；若老师不认可，用备选 B 明确标注口径差异。")
L.append("3. 把 `results/PJ7_课程要求逐条完成度核查.md` 的完成度对照表放在提交包最前面，"
         "并附 §10.1（早期「部分达成」）↔ §10.21（v3.21 后「达标」）的时间线口径说明。")
L.append("")
L.append("## 附：一致性兜底")
L.append("")
L.append("- 数字口径统一表与 4 轮独立重算：`results/delivery_defense/D2-1_数字一致性全量对账.md`。")
L.append("- 原始机器证书：`results/delivery_defense/D2_numeric_reconciliation.json`（239/239 PASS）。")
L.append("- 本手册证书：`results/delivery_defense/D2_qa_handbook_certificate.json`。")
L.append("")
L.append("> **诚实边界**：Q&A 手册全绿不等于提分、显著性或 Tier。"
         "老师第 12 页明文「结果可以不涨分，结论需要实验支持」「可信的负面结果同样具有价值」——"
         "如实回答比包装更好。")
L.append("")

with open(os.path.join(OUT, "D2-2_答辩Q&A深度手册.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L))

CERT["build_script_sha256"] = sha(os.path.abspath(__file__))
CERT["output_md_sha256"] = sha(os.path.join(OUT, "D2-2_答辩Q&A深度手册.md"))
with open(os.path.join(OUT, "D2_qa_handbook_certificate.json"), "w",
          encoding="utf-8") as f:
    json.dump(CERT, f, ensure_ascii=False, indent=1, sort_keys=True)

print("D2-2 QA HANDBOOK: %d questions, %d categories" %
      (len(QA), len(CERT["categories"])))
print("evidence paths checked=%d missing=%d all_resolve=%s" %
      (checked, len(missing), CERT["all_evidence_paths_resolve"]))
for m in missing[:20]:
    print("  MISSING %s %s" % (m["q"], m["path"]))
print("output: results/delivery_defense/D2-2_答辩Q&A深度手册.md")
print("output: results/delivery_defense/D2_qa_handbook_certificate.json")
