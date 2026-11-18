#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate page 50 (v3.40 OBJ) and page 51 (FINAL VERDICT) from FROZEN JSON.

51.slide is derived from the CURRENT 50.slide (the v3.39 final-conclusion
page), NOT from the OBJ page.  So write_final_page MUST run first.
Every number on the OBJ page is read dynamically from the two zero-episode
diagnosis certificates.  NO policy episode is involved.
"""
import json
import os
import sys

WORK = r"D:/机器学习/pj7_remote/results"
SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"


def J(n):
    with open(os.path.join(WORK, n), encoding="utf-8") as f:
        return json.load(f)


OBJ_DSL = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.40 OBJ · 规划器目标函数假设族反证</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ZERO EPISODES · REFUTED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：HYPOTHESIS REFUTED · __NEP__ 条冻结轨迹 · 全长 gap __GAP__（要求 ≥ +0.05）· 成功 __SUCC__ / 失败 __FAIL__ · episodes_run = 0。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v340.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>本轮不是第十八个可插拔模块：先查外部新方法，提出可证伪假说，用 __NFILES__ 个已发布冻结基线 JSON（每个记 sha256、按 seed 去重）做零 episode 检验，得到干净反证后按事前规则停手。没有 CAL / DEV / 盲测 / 选臂 / 裁决。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v340_objective.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 外部新方法（Pan 2026）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>只把 CEM 目标从预测覆盖度换成终态位姿代价 ||p−p_goal||+20|Δθ|，冻结确认集 11/50 → 33/50，McNemar p=1.049e-5；机理是「有用的中间动作会暂时降低 overlap」。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 冻结 110 的结构性缺陷（静态可证）</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>B[6]=__B6__ 是全向量最大系数，专门惩罚回撤；lb_B=__LBB__ 让 depth-2 只看 top-2。回撤 0.20 的惩罚是位姿改善最大收益的 __RATIO__ 倍 —— 「先退后进」进不了第二层。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 事前判据 → 干净反证</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>读任何曲线之前写死：全长 gap ≥+0.05、成功回撤率 ≥0.30、前缀不反向。实测成功 __SUCC__ / 失败 __FAIL__，gap __GAP__；失败中位最大回撤 __MEDF__ vs 成功 __MEDS__。回撤是失败信号而非必经步，外部机理在本项目不迁移。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>探索性分层：失败组晚段深回撤 __FLATE__ vs 成功 __SLATE__；而「晚段事后恢复」已被 v3.37 RPR / v3.39 CVR 两轮盲测排除。该分层不推翻反证、不用于调阈值。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>④ 纪律：正式关闭「规划器-目标函数」假设族；episodes_run=0，不开盲测、不改规则/Tier/历史数字。下一步只有 DCDP chunk 内修正 / 未来可行性反馈 / 离散接触库，须全新预注册。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.39（零 episode 反证 · 非机制实验）· 51 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：外部用 contact-model / 5 步执行 / 95% 判据，与本项目 exact-replica / 16 步 / 0.90×5 不可直接比较；第七组唯一确认集 4/4 → Tier 1 达标不变，本节既不提升也不削弱主结论。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>50 / 51</Text>
  </Box>
</Slide>
"""


def write_final_page(p50):
    """Derive 51.slide from the CURRENT 50.slide final-conclusion page."""
    final = open(p50, encoding="utf-8").read()
    assert "最终结论" in final, "50.slide is no longer the final page"
    final = final.replace("50 / 50", "51 / 51")
    final = final.replace("v3.22–v3.39", "v3.22–v3.40")
    final = final.replace("§10.18–§10.38", "§10.18–§10.39")
    final = final.replace("50 页 Pre", "51 页 Pre")
    final = final.replace("附录 G 第 33–50 项", "附录 G 第 33–51 项")
    old = "v3.39 CVR：均不改变 Tier 1。十二者都不改 Tier 1。"
    new = "v3.39 CVR / v3.40 OBJ：均不改变 Tier 1。十三者都不改 Tier 1。"
    assert old in final, "final-page round-summary anchor changed"
    final = final.replace(old, new)
    assert "50 / 50" not in final and "51 / 51" in final
    assert "v3.22–v3.40" in final and "§10.18–§10.39" in final
    with open(os.path.join(SLIDES, "51.slide"), "w",
              encoding="utf-8") as f:
        f.write(final)
    print("wrote 51.slide", len(final), "chars")


def main():
    d = J("v340_objective_gap_diagnosis.json")
    t = J("v340_failure_topology.json")
    s = d["static_structure"]
    ex = s["worked_example"]

    p50 = os.path.join(SLIDES, "50.slide")
    p51 = os.path.join(SLIDES, "51.slide")
    already = (os.path.isfile(p51) and
               "最终结论" in open(p51, encoding="utf-8").read())
    if "--only-50" in sys.argv or already:
        print("skip 51.slide derivation (--only-50 or already derived)")
    else:
        write_final_page(p50)

    vals = dict(
        NEP=str(d["n_unique_episodes"]),
        NFILES=str(d["n_files"]),
        GAP="%+.4f" % d["drawdown_rate_gap"],
        SUCC="%.4f" % d["succ_drawdown_rate"],
        FAIL="%.4f" % d["fail_drawdown_rate"],
        MEDS="%.4f" % d["median_max_drawdown_success"],
        MEDF="%.4f" % d["median_max_drawdown_failure"],
        B6="%.2f" % s["phi6_drawdown_penalty_coefficient"],
        LBB=str(s["lb_B_first_layer_candidates_for_depth2"]),
        RATIO="%.2f" % ex["penalty_over_max_pose_gain"],
        FLATE="%.4f" % t["failure"]["rate_deep_in_late"],
        SLATE="%.4f" % t["success"]["rate_deep_in_late"],
    )
    dsl = OBJ_DSL
    for k, v in vals.items():
        tok = "__%s__" % k
        assert tok in dsl, "missing token " + tok
        dsl = dsl.replace(tok, str(v))
    assert "__" not in dsl, "unreplaced token in 50.slide"
    with open(p50, "w", encoding="utf-8") as f:
        f.write(dsl)
    print("wrote 50.slide", len(dsl), "chars")
    print("decision:", d["decision"], "| episodes_run", d["episodes_run"])


if __name__ == "__main__":
    main()
