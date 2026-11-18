#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate page 49 (v3.39 CVR) and page 50 (FINAL VERDICT) from FROZEN JSON.

50.slide is derived from the CURRENT 49.slide (the v3.38 final-conclusion
page), NOT from the CVR page.  So write_final_page MUST run first.
Every number on the CVR page is read dynamically from frozen certificates.
"""
import json
import os
import sys

WORK = r"D:/机器学习/pj7_remote/results"
SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"


def J(n):
    with open(os.path.join(WORK, n), encoding="utf-8") as f:
        return json.load(f)


CVR_DSL = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 26, fontWeight: 'bold', color: '#FFFFFF' }}>v3.39 CVR · 反事实否决式晚段恢复（第十七类机制）</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>REGISTERED · ONE BLIND TEST</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：__VERDICT__ · C1–C5 __NPASS5__/5 · 合并 OFF __OFFK__/80 → CVR __CVRK__/80（__DELTA__ pp）· McNemar p=__MCP__ · 95% CI [__CILO__, __CIHI__]。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_cvr.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>假说来自报告 §10.36.9（本块存在之前已写下）。__NFILES__ 个文件 / __NHIST__ 个历史声明 seed 解析式扫描，__NNEW__ 个全新 seed 交集为空；预注册 prior=0、sha 未改。两张全新 40-seed DEV 块 + 唯一一次配对盲测，判据一字未改。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v339_cvr.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>第十七「类」，不是第十七个补丁</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>前 16 类改候选 / 打分 / 感知 / 重规划 / 相位 / 位姿，全部 TIER-3。v3.37 RPR 首次改控制相位，盲测真实触发 52 次、救回 10 个，却打散 13 个仍在上升的轨迹。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>承重变量只有一个：t_late 与决策证据</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>证据从「过去 55 步峰值没涨」换成规划器自己 exact-replica 反事实预测 pred_peak；动作逐字复用最不有害的 RPR_LOW（60°、budget 1）。三档只改 t_late = 200 / 160 / 120，高位 gate 0.85 结构性碰不到终止带。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>零额外开销 + CAL 警告如实披露</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>pred_peak 由冻结 phi_of() 现成给出：无额外仿真、无特权状态、无训练、无 reward 标签。__NSUB__ 处精确替换派生 runner（冻结 110 / 242 未改），off 位一致 __NMISS__ mismatch / __NFIELD__ 字段 × __NPAIR__ seed，三档 CAL 真实恢复 __CALREC__ 次。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>CAL seed 73000 上 high 档打散一条 off 能解开的轨迹：这是机制设计顾虑而非实现 bug，未做任何校准期修正、未拿它选臂。DEV net __DEVNETS__，选中 __ARM__（t_late=__TLATE__），Stage-2 __NGATE__/__NGATE__ 通过。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>盲测恢复提交 __NREC__ 次、反事实放行 __NVETO__ 次；gained __GAIN__ / lost __LOST__ / net __NET__，真实可达性增益 __NREAL__ 个、边界转换 __NCONV__ 个。__CAPLINE__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.38（第十七类机制 · 选做已达标后继续冲绝对成功率）· 50 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：第七组是唯一确认集；状态文档 §0 已回答「选做做完了吗」—— 4/4 → Tier 1 达标。本节既不提升也不削弱主结论；DEV 永不并入主效应；教师不参与可部署比较；历史数字未改。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>49 / 50</Text>
  </Box>
</Slide>
"""


def write_final_page(p49):
    """Derive 50.slide from the CURRENT 49.slide final-conclusion page."""
    final = open(p49, encoding="utf-8").read()
    assert "最终结论" in final, "49.slide is no longer the final page"
    final = final.replace("49 / 49", "50 / 50")
    final = final.replace("v3.22–v3.38", "v3.22–v3.39")
    final = final.replace("§10.18–§10.37", "§10.18–§10.38")
    final = final.replace("49 页 Pre", "50 页 Pre")
    final = final.replace("附录 G 第 33–49 项", "附录 G 第 33–50 项")
    old = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM / v3.37 RPR / v3.38 PCD：均不改变 Tier 1。"
           "十一者都不改 Tier 1。")
    new = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM / v3.37 RPR / v3.38 PCD / v3.39 CVR："
           "均不改变 Tier 1。十二者都不改 Tier 1。")
    assert old in final, "final-page round-summary anchor changed"
    final = final.replace(old, new)
    assert "49 / 49" not in final and "50 / 50" in final
    assert "v3.22–v3.39" in final and "§10.18–§10.38" in final
    with open(os.path.join(SLIDES, "50.slide"), "w",
              encoding="utf-8") as f:
        f.write(final)
    print("wrote 50.slide", len(final), "chars")


def main():
    v = J("v339_cvr_verdict.json")
    sel = J("v339_dev_selection.json")
    spec = J("v339_cvr_preregistration.json")
    der = J("v339_runner_derivation.json")
    act = J("v339_activation.json")
    bit = J("v339_bit_identity.json")
    gate = J("v339_stage2_gate.json")
    b, me = v["blind"], v["mechanism_endpoint"]
    boot = b["stratified_paired_bootstrap"]

    p49 = os.path.join(SLIDES, "49.slide")
    p50 = os.path.join(SLIDES, "50.slide")
    already = (os.path.isfile(p50) and
               "最终结论" in open(p50, encoding="utf-8").read())
    if "--only-49" in sys.argv or already:
        print("skip 50.slide derivation (--only-49 or already derived)")
    else:
        write_final_page(p49)

    if b["metric_artifact_cap_active"]:
        capline = "主判据提升但 C5 失败：按事前规则封顶，不得上调 75% 或任何 Tier"
    elif not b["primary_improved"]:
        capline = "如实发布负面结果：不回捞、不改规则、不改历史数字"
    else:
        capline = "如实发布边界结果：DEV 硬封顶激活，本块永不替代第七组 Tier 1"

    vals = dict(
        VERDICT=v["verdict"], NPASS5=str(b["n_pass_5"]),
        OFFK=str(b["off"]), CVRK=str(b["cvr"]),
        DELTA="%+.2f" % (100 * b["delta"]),
        MCP="%.6f" % b["mcnemar_exact_two_sided"],
        CILO="%+.4f" % boot["ci95"][0], CIHI="%+.4f" % boot["ci95"][1],
        NFILES=str(spec["seed_novelty"]["files_scanned"]),
        NHIST=str(spec["seed_novelty"]["n_historical_declared_seeds"]),
        NNEW=str(spec["seed_novelty"]["n_new_seeds"]),
        NSUB=str(der["n_exact_substitutions"]),
        NMISS=str(bit["mismatch_count"]),
        NFIELD=str(bit["n_compared_fields"]), NPAIR=str(bit["n_pairs"]),
        CALREC=" / ".join(str(act["arms"][a]["n_recoveries"])
                          for a in ("low", "mid", "high")),
        DEVNETS=" / ".join("%+d" % x["net"] for x in sel["arms"]),
        ARM=v["selected_arm"], TLATE=str(v["selected_t_late"]),
        NGATE=str(gate["n_pass"]),
        NREC=str(me["n_blind_recoveries"]),
        NVETO=str(me["n_blind_veto_pass"]),
        GAIN=str(b["gained"]), LOST=str(b["lost"]),
        NET="%+d" % b["net"],
        NREAL=str(me["real_reachability_gain"]),
        NCONV=str(me["boundary_conversion"]),
        CAPLINE=capline)
    dsl = CVR_DSL
    for k, val in vals.items():
        tok = "__%s__" % k.upper()
        assert tok in dsl, "missing token " + tok
        dsl = dsl.replace(tok, str(val))
    assert "__" not in dsl, "unreplaced token in 49.slide"
    with open(p49, "w", encoding="utf-8") as f:
        f.write(dsl)
    print("wrote 49.slide", len(dsl), "chars")
    print("CVR verdict:", v["verdict"], "C1-C5", b["n_pass_5"],
          "boot CI", boot["ci95"])


if __name__ == "__main__":
    main()
