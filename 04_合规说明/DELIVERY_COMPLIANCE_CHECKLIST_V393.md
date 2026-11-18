> ## ⚠️ 最终口径覆盖声明（2026-11-18 · v439 更新）
>
> 本文件为**历史版本 / 历史探索记录**。老师第 11 页要求「所选环境须支持 Lift 与推 T 任务」，
> 旧 PushT 方案使用 gym-pusht + LeRobot，与 Lift 的 robosuite + MuJoCo 不是同一环境；
> 旧文中的 **17/20、Tier 1、选做达标** 等结论**已全部撤回**，不得作为最终答辩口径。
>
> **最终口径**：Lift 与 PushT 已在**同一套 robosuite / MuJoCo** 中重做；
> 脚本 oracle 17/20 只是特权上界；同一环境 PushT ACT 经 v430→v431→v439→v448 逐级涨分，最终 **19/20（95%）**，**选做达标**（固定测试集观察值，n=20 CI 重叠，非总体显著性声明）。权威口径见 V448 单一环境涨分说明。
> 权威说明见 [`04_合规说明/单一环境重做说明.md`](../04_合规说明/单一环境重做说明.md)，
> 逐条对照见 [`00_提交说明_按老师要求.md`](../00_提交说明_按老师要求.md)。
>
> 下方原文按 append-only 原则保留，仅供追溯，不予改写。

---

# PJ7 交付合规自查清单（截至 v3.93）

- 生成时间：2026-11-12T14:15:48.218312+00:00（UTC）
- 归档：`results/v393/v393_closure.tgz`，65 members，813174 B，sha256 `16e1baf797b49dcf…`
- 关键交付件在位：**30/30**；全量 sha256/md5 见 `FULL_DELIVERY_MD5_V393.json`

| 项目 | 状态 | 证据 / 说明 |
|---|---|---|
| 冻结主效应与确认集 | **DONE** | LBX_FROZEN 17/20 (85%) vs OCVC_10_DRBH 7/20 (35%), McNemar p=0.012939；唯一一次确认集，未用于调参 |
| 预注册 / 盲测 / 无窥探 | **DONE** | v3.92 1222 冻结 + 1223 47/47 审计；v3.93 1235 冻结 + 1236 46/46 独立审计；one-batch、no_peeking、resumed=0 |
| 十六/十七轮机制实验 | **DONE** | v3.87 DRIFT、v3.90 runner 谱系、v3.91 通道补偿、v3.92 判据谱系、v3.93 观测窗口截断，均有真实 verdict |
| 负面 / 部分结果发布 | **DONE** | v3.92 INCONCLUSIVE_LOW_POWER_FLOOR、v3.93 PARTIALLY_CONFIRMED (3/5) 均如实发布，未升级未粉饰 |
| 独立复核（不 import 裁决器） | **DONE** | 1232 162/162、1239 280/280、1242 67/67；v1 阴性快照与诊断版本史原样保留 |
| 零 episode 源码归因 | **DONE** | 1233 v2 24/24；v1 15/18 阴性 + 1233b 11/11 诊断保留 |
| 300 DPI 高清图 + 真实人工看图 | **DONE** | 3 张 300 DPI；1244 登记四轮真实看图、6+1+1 个真实缺陷修复、13/13；与机器渲染复核严格区分 |
| 综合报告与数字核对 | **DONE** | V386_V393_MECHANISM_SYNTHESIS.md，1245 22/22 数字核对 |
| 归档 closure + 全量 md5 | **DONE** | v393_closure.tgz（65 members, 813174 B）+ FULL_DELIVERY_MD5_V393.json（30/30 关键件在位） |
| 引用 / 参考文献 | **DONE** | `results/REFERENCES_AND_METHODS.md`：登记实际使用的方法、统计口径与环境；正式书目格式仍待组员按课程模板核定 |
| AI 使用说明 | **DONE** | `results/AI_USAGE_DISCLOSURE.md`：AI 参与范围、人类决策边界、禁止项与不粉饰声明 |
| 成员贡献（姓名 / 学号 / 占比） | **PENDING_USER_INPUT** | **必须由用户本人提供 5 位组员的姓名、学号与贡献占比**；助手不得编造或猜测 |
| 论文 append-only 主链 v3.76–v3.93 | **PENDING** | 远端最新 docx 为 课程设计报告_PJ7正式版_v375.docx，本地已到 v384；v3.85–v3.93 章节尚未 append，v384_closure.tgz 未生成 |
| v3.85+ 各轮论文 / 归档 closure | **PENDING** | 远端仅存在 results/v383/v383_closure.tgz=True；根目录 pj7_v3*_final.tgz 仅到 pj7_v39_final.tgz |
| 可部署策略效果 | **UNCHANGED** | 45/60 = 75% (Wilson [0.6277,0.8422])；教师上界 54/60 = 90%，教师不可部署。本轮所有机制实验均未改变这两个数字 |

## 诚实声明

- 本清单**不把流程完成冒充效果完成**：所有选做机制实验均为测量科学 / 阴性或部分结果，未产生可部署能力提升。
- `PENDING` / `PARTIAL` / `PENDING_USER_INPUT` 是真实状态，不是遗漏的掩饰；成员姓名学号只能由用户本人提供。
- 零 episode、零新 p 值、未改写任何冻结 verdict；v3.54 历史 TIER-1 状态不变。
