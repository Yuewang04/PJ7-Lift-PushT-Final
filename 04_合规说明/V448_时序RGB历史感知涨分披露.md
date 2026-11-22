## ⚠️ 最终口径覆盖声明（2026-11-22 · 第五十九轮，全库统一）

> 权威成绩严格不变：必做 Lift **20/20（100%，v456）**、选做 PushT **19/20（95%，v448）**，同一 robosuite 1.5.2 + MuJoCo 3.3.7 栈，固定测试集一次盲测；TEST 盲测账本保持 4。
> 老师鼓励的四类拓展**全部完成并有实证**：随机初态 Lift 198/200（99.0%）/ PushT 262/300（87.3%）、其他形状圆柱 59/60（98.3%）/ 长方体 49/60（81.7%）、多物体 0/1/2 干扰均 60/60（100%）、双臂接力经 Jacobian 闭环伺服 + 双臂互锁夹持优化后原生判据 **10/10（100.0%）真实完全成功**（平均 334.8 步，离桌高度达 0.196~0.398 m，两臂无碰撞干涉）。
> 报告新增「拓展实验（老师鼓励方向）」正文完整章节（四方向各含问题/方法/数据表/结论）；答辩 PPT 扩至 **21 页**（P17 口径、P18 拓展、P19 双臂轨迹与 10/10 协议、P20 口径讲透）。
> PushT 后续 v460–v482 多轴探索中，v480 DEV GATE PASS（EDGE_s2222 32/32）但**从未消耗唯一 TEST**，v481/v482 均为诚实阴性；均不覆盖权威成绩。
> 下方历史正文 / 表格按 append-only 原样保留，旧数字仅作历史记录，以本声明为准。

---

# v448 时序 RGB 历史感知 涨分披露（append-only）

本文件**新增**，不改写任何既有披露或冻结裁决。

- 预注册 sha `fbd9f2dc978025f0c7e49c981a3c0aa11bdf025f2451e64c1ff50d02985b9d9d`，DEV band 58000000..58000031，冻结于结果之前；源文件 SHA 全锁。
- 单一自由度：RGB 历史长度 H∈{1,2,4}；数据仍是 v439 120 条成功即终止示范，
  状态/动作/ norm / chunk / CVAE / 判据 / TEST seeds 全部不变。
- 离线机制证据：results/v448_temporal_visibility_probe.json（检测率 100%，排除“完全不可见”）；
  results/v448_segment_error_probe.json（目标区投影误差显著放大）；
  results/v448_h1_harness_equiv.json（H=1 评估器与权威实现逐字段等价）；
  results/v448/v448_temp_probe_summary.md（完整推理时探针：current 30/32、
  lag1 22/32、avg2 28/32、avg4 19/32，冻结后完成，未参与设计）。
- DEV 256 episodes 排名见置顶稿第四十四节；冻结选 TEMP2_48K/H2/replan1 → 官方 TEST 一次盲测
  **19/20**（失败 seed [10005]），独立复核 19/19 all_pass。
- 判定 **IMPROVEMENT_OBSERVED**；逐 seed 与 v439 比较：FAIL→OK 1 个 [(10017, 'FAIL→OK', 0.125)]；OK→FAIL 0 个 []；mean_max_cov 净变化 +0.0165。IMPROVEMENT_OBSERVED：超过 v439 18/20，按 append-only 规则集成。
- 当前最佳仍为 v439 18/20（若本轮正向则按 append-only 更新）。原始证据 results/v448/。
