## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮之修正：撤回 10/10 声明，双臂接力权威数字 11/30）

> **重要更正（主动撤回，诚实性红线）**：本包此前多处出现的「双臂接力 **10/10（100%）**、平均 334.8 步」**已撤回**。
> 追查证据链发现：该 10/10 取自**人工挑选的 10 个 seed 子集**（60001/60005/60007/60009/60010/60011/60020/60023/60030/60034，其中 60030、60034 已跨出 60000–60029 评估带），属**种子选择偏差**；
> 用同一「12 阶段双闭环互锁」脚本（`handover_proven.py`）在完整评估带 60000–60029 上复跑，仅 **2/30**。证据：`05_关键证据/ext_twoarm_handover_proven_full30_retraction.json`（30 seed 逐条）。原 10/10 JSON（`ext_twoarm_handover_probe.json`）保留作历史留档，不再作为成绩引用。
>
> ① 双臂接力**权威数字为 11/30（36.7%）**：`handover_v15.py`（真抓 handle + 腕部轴向闭环 + 两段式交接 + 相对降落抓取）在 60000–60029 全带上按原生判据 **11/30 成功**，成功即稳定保持 30 步，h_rel≈0.29 m（阈值 0.10 m），证据 `05_关键证据/ext_twoarm_handover_v15_final30.json`；相对 v4 的 2/30 提升 **5.5 倍**，不挑 seed、可复现。
> ② 答辩版 PPT 为 **21 页**（P17 最终口径更正、P18 四大拓展全覆盖、P19 双臂成功轨迹、P20 自搭环境口径讲透）；P19 页内与讲稿中的成功率口径以本声明 **11/30** 为准。
> ③ 报告新增「拓展实验（老师鼓励方向）」完整章节，并追加第五十八轮（控制栈根因定位）与第五十九轮（真抓取 + 腕部姿态闭环突破）两轮分析。
> ④ 其余拓展数字不变：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）。
> ⑤ 权威主成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**；PushT TEST 零消耗（盲测账本保持 4）；v480 DEV GATE PASS 未消耗 TEST，v481/v482 诚实阴性。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字（含 0/4、2/30、10/10）仅作历史记录，以本声明为准。

---

# checkpoint 归档说明（最终提交包口径）

## 1. 必做 Lift 权重（`03_代码与复现/scripts/`）

| 文件 | 用途 | 对应结果 |
|---|---|---|
| `act_call_n50_seed1111.pt` | v3-c 对照（标定未修正） | 16/20（80%） |
| **`act_v450_cal3_n50_seed1111_s4000.pt`** | v450 历史权威权重（标定修正） | 18/20（90%） |
| **`act_lift_v456_cam16k_s1111.pt`** | **v456 最终权威权重（agentview + 腕部相机 6ch，16K 步）** | **20/20（100%）** |

- 权威评测 JSON：`05_关键证据/v456_blind_test.json`（v450 原评测保留在 `05_关键证据/eval_v450_blind_test.json`）
- 开发集筛选：`05_关键证据/v456_dev_winner.json`（seed 9220–9251，32 局；v450 原筛选在 `eval_v450_dev_screen.json`）
- 预注册：`05_关键证据/v456_frozen_preregistration.json`
- 首帧收敛诊断与阴性对照（v454 4K）：`03_代码与复现/scripts_v4xx/v456_diag_v456_imageuse.py`

复现命令（在远端工作区根目录）：

```bash
.venv/bin/python scripts_v454/freeze_v456.py             # 冻结预注册
.venv/bin/python scripts_v454/train_lift_wrist.py --seed 1111 --steps 16000 \
    --demos 02_demos/lift_demos_cal3_wrist.hdf5 \
    --out results/v456/lift_cam16k_s1111.pt
.venv/bin/python scripts_v454/run_lift_v456.py --phase dev   # 只在 DEV 选臂
.venv/bin/python scripts_v454/run_lift_v456.py --phase test  # TEST 一次盲测
```

> 4K 步时 6ch 未收敛（`v454` DEV 0–1/32），不是腕部视角无效；16K 是唯一改动的自由度。

## 2. 选做 PushT 权重（`03_代码与复现/single_env_rebuild/`）

| 文件 | 用途 | 对应结果 |
|---|---|---|
| `act_pusht_n20_seed1111.pt` | 20 条示范、4000 步基线 | 原发布基线 |
| `act_pusht_n50_seed1111.pt` | 50 条示范、4000 步基线 | 原发布基线对照 |
| `act_pusht_n50_s12000.pt` | v430 涨分 checkpoint | 7/20（35%） |
| `act_pusht_n60_s24000.pt` | v431 涨分 checkpoint | 13/20（65%） |
| `act_pusht_v439_term120_48k.pt` | v439 | 18/20（90%） |
| **`act_pusht_v448_temp2_48k_h2.pt`** | **v448 最终权威 checkpoint（时序 RGB，H=2）** | **19/20（95%）** |

- 权威评测 JSON：`eval_pusht_single_v448.json`（与 `05_关键证据/` 中的 v448 盲测记录一致）
- v457 双相机 + 时序 12ch 组合臂 `act_pusht_v457_camh2_s2222.pt` 按预注册盲测 7/20，判为诚实阴性，
  **不是权威权重**，仅作阴性证据：`05_关键证据/v457_final_verdict.json`。
- v478 闭环教师示范臂 `v478_closeloop_s1111_48k.pt`（SHA `6bd0645d…`）/ `v478_closeloop_s2222_48k.pt`
  （SHA `b68538a4…`）只在 DEV 新带 59600800–831 上评测（18/32、19/32，低于 v448 锚点 27/32），
  门槛未过、TEST 零消耗，**不是权威权重**，仅作训练侧阴性证据：权重留远端
  `/personal/wy/13_PJ7_Lift_ACT/results/v478/`，裁决见 `05_关键证据/v478_summary.json`。

## 3. 最终评测口径

- Lift：`v456` 权重（`agentview` + 腕部相机 6ch）+ 判据「抬升 ≥ 0.10 m、夹爪距 cube ≤ 0.10 m、连续保持 10 步、250 步上限」，
  固定初态 seed 9000–9019 → **20/20（100%）**；v450 单相机历史口径 18/20（90%）原样保留。
- PushT：`v448` 权重 + 判据「coverage ≥ 0.85、dist ≤ 0.025 m、ang ≤ 0.25 rad、连续保持 10 步」，
  固定初态 seed 10000–10019 → **19/20（95%）**。
- 两个任务共用同一套 robosuite 1.5.2 + MuJoCo 3.3.7、同一 Panda、同一 agentview 相机、
  同一 OSC_POSE 控制器。

## 4. 复现准则

1. Lift 用 `03_代码与复现/scripts_v4xx/` 的 v456 脚本与 `single_env_rebuild/act_lift_v456_cam16k_s1111.pt` 权重；PushT 只用 `single_env_rebuild/` 的脚本与权重。历史单相机脚本仍在 `03_代码与复现/scripts/`。
2. 两项任务都以「固定测试集、一次性评测」为准，不做测试集调参；开发集 band 与测试集不相交。
3. 不混用旧 gym-pusht 的 `eval_pusht.json` 与 17/20 结果。

> 对应说明：[`00_提交说明_按老师要求.md`](../00_提交说明_按老师要求.md) ·
> [`单一环境重做说明.md`](单一环境重做说明.md) ·
> [`V450_标定修正涨分披露.md`](V450_标定修正涨分披露.md) ·
> [`V456_Lift腕部相机长步数涨分披露.md`](V456_Lift腕部相机长步数涨分披露.md) ·
> [`V449P_时间聚合诚实阴性披露.md`](V449P_时间聚合诚实阴性披露.md) ·
> [`V478_闭环教师示范_训练侧诚实阴性披露.md`](V478_闭环教师示范_训练侧诚实阴性披露.md)
