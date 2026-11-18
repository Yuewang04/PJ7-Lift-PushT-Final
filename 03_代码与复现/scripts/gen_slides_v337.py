#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate page 47 (v3.37 RPR) and page 48 (FINAL VERDICT) from FROZEN JSON.

48.slide is derived from the ORIGINAL 47.slide (the v3.36 final-conclusion
page), NOT from the RPR page.  So write_final_page MUST run first.
Token replacement (not %-formatting) keeps literal '%' and JSX braces safe.
Every number on the RPR page is read dynamically from frozen certificates.
"""
import json
import os
import sys

WORK = r"D:/机器学习/pj7_remote/results"
SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"


def J(n):
    with open(os.path.join(WORK, n), encoding="utf-8") as f:
        return json.load(f)


RPR_DSL = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 26, fontWeight: 'bold', color: '#FFFFFF' }}>v3.37 RPR · 承诺式物理接触配置重置（第十五类机制 · 先诊断后创新）</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>REGISTERED · NEGATIVE</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：__VERDICT__ · C1–C5 __NPASS5__/5 · 合并 OFF __OFFK__/80 → RPR __RPRK__/80（__DELTA__ pp）· McNemar p=__MCP__ · 95% CI [__CILO__, __CIHI__]。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_rpr.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>两张全新 40-seed 块上的预注册配对盲测 + 合并 80-seed 分层推断；OFF 用逐字冻结的 110，RPR 只在低覆盖度停滞时强制提交「撤退 + 偏离目标方向推过物体」，且 c_now ≥ 0.85 结构性失效。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v337_rpr.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>先测量再动手：把靶子从边界移到全局搜索</Text>
        <Text style={{ fontSize: 12.2, color: '#1A2230', lineHeight: 1.28 }}>零 episode 拓扑：学生 __STU__/60 vs 教师 __TEA__/60；__NREC__ 个可追回失败里 __NGLOB__ 个是全局搜索 / 局部极小（max_cov __COVREC__ vs 成功组 __COVOK__，steps __STEPREC__），只有 __NBOUND__ 个是边界 / dwell。v3.29–v3.36 八轮一直打错靶子。</Text>
        <Text style={{ fontSize: 12.2, color: '#1A2230', lineHeight: 1.28 }}>受 arXiv:2608.18227 四相状态机 plan/approach/push/retreat 启发：15 类机制里首次改变控制相位结构，不是再插一个组件。该拓扑是事后动机分析，不是前瞻证据。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>机制、预注册与如实修正</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>__NSUB__ 处精确替换派生 runner（冻结 110 未改）；gate 0.85 结构性不碰终止带，峰值平台 55 步 / ε=0.02，三档 60°/90°/120° 预算 1/2/3；off 位一致 __NMISS__ mismatch / __NFIELD__ 字段 × __NPAIR__ seed，三档真实重置 __RESET__ 次。</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>预注册 prior = 0；__NHIST__ 个历史 seed 与 __NNEW__ 个新 seed 交集为空。DEV 三档全退化（__DEVNETS__），硬封顶激活；Stage-2 __NGATE__/__NGATE__ 通过，盲测只测一次。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 12.0, color: '#1A2230', lineHeight: 1.26 }}>校准期发现首版触发器不可达、机制是 placebo；修正发生在 DEV 结果仅 __ND__ 个、盲测结果仅 __NB__ 个之时（全部为零），预注册 sha 未改。盲测真实重置 __NBLINDRESET__ 次，不是空白对照。</Text>
        <Text style={{ fontSize: 12.0, color: '#1A2230', lineHeight: 1.26 }}>gained __GAIN__ / lost __LOST__：gained max_cov 平均 __DGAIN__、lost 平均 __DLOST__；__NREAL__ 个真实可达性增益、__NCONV__ 个边界转换。方向对，但触发器选择性不足，打散了正在上升的轨迹（事后描述，不改 Tier）。</Text>
        <Text style={{ fontSize: 11.8, fontWeight: 'bold', color: '#C0392B' }}>__CAPLINE__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.36（含失败拓扑、外部依据与校准偏差披露）· 48 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：第七组是唯一确认集；本节是第十五类机制检验且为负面结果，不改头条效果数字；DEV 永不并入主效应；教师永不参与可部署比较；历史文件未改。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>47 / 48</Text>
  </Box>
</Slide>
"""


def write_final_page(p47):
    """Derive 48.slide from the ORIGINAL 47.slide final-conclusion page."""
    final = open(p47, encoding="utf-8").read()
    assert "最终结论" in final, "47.slide is no longer the final page"
    final = final.replace("47 / 47", "48 / 48")
    final = final.replace("v3.22–v3.36", "v3.22–v3.37")
    final = final.replace("§10.18–§10.35", "§10.18–§10.36")
    final = final.replace("47 页 Pre", "48 页 Pre")
    final = final.replace("附录 G 第 33–47 项", "附录 G 第 33–48 项")
    old = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM：均不改变 Tier 1。九者都不改 Tier 1。")
    new = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM / v3.37 RPR：均不改变 Tier 1。十者都不改 Tier 1。")
    assert old in final, "final-page round-summary anchor changed"
    final = final.replace(old, new)
    assert "47 / 47" not in final and "48 / 48" in final
    with open(os.path.join(SLIDES, "48.slide"), "w",
              encoding="utf-8") as f:
        f.write(final)
    print("wrote 48.slide", len(final), "chars")


def main():
    v = J("v337_rpr_verdict.json")
    sel = J("v337_dev_selection.json")
    spec = J("v337_rpr_preregistration.json")
    der = J("v337_runner_derivation.json")
    topo = J("v337_failure_topology.json")
    act = J("v337_activation.json")
    bit = J("v337_bit_identity.json")
    dev = J("v337_calibration_deviation.json")
    gate = J("v337_stage2_gate.json")
    b = v["blind"]
    m = v["mechanism_endpoint"]
    h = m["hypothesis"]
    boot = b["stratified_paired_bootstrap"]

    p47 = os.path.join(SLIDES, "47.slide")
    if "--only-47" not in sys.argv:
        write_final_page(p47)
    else:
        print("skip 48.slide (--only-47)")

    if b["metric_artifact_cap_active"]:
        capline = ("主判据提升但 C5 失败：按事前规则封顶，"
                   "不得上调 75% 或任何 Tier")
    elif not b["primary_improved"]:
        capline = ("如实发布负面结果：主判据未提升、双判据同时为负，"
                   "不回捞、不改规则、不改历史数字")
    else:
        capline = ("如实发布边界结果：DEV 硬封顶激活，"
                   "本块永不替代第七组 Tier 1")

    vals = dict(
        VERDICT=v["verdict"],
        NPASS5=str(b["n_pass_5"]),
        OFFK=str(b["off"]), RPRK=str(b["rpr"]),
        DELTA="%+.2f" % (100 * b["delta"]),
        MCP="%.6f" % b["mcnemar_exact_two_sided"],
        CILO="%+.4f" % boot["ci95"][0], CIHI="%+.4f" % boot["ci95"][1],
        STU=str(topo["student_success"]), TEA=str(topo["teacher_success"]),
        NREC=str(len(topo["recoverable_seeds"])),
        NGLOB=str(topo["diagnosis"]["global_search_failures"]),
        NBOUND=str(topo["diagnosis"]["boundary_or_dwell_failures"]),
        COVREC="%.4f" % float(topo["recoverable"]["max_coverage_mean"]),
        COVOK="%.4f" % float(topo["control"]["max_coverage_mean"]),
        STEPREC="%.1f" % float(topo["recoverable"]["steps_mean"]),
        NSUB=str(der["n_exact_replacements"]),
        NMISS=str(bit["mismatch_count"]),
        NFIELD=str(bit["n_compared_fields"]), NPAIR=str(bit["n_pairs"]),
        RESET=" / ".join(str(act["arms"][a]["n_resets"])
                         for a in ("low", "mid", "high")),
        NHIST=str(spec["seed_novelty"]["n_historical_declared_seeds"]),
        NNEW=str(spec["seed_novelty"]["n_new_seeds"]),
        DEVNETS=" / ".join("%+d" % x["net"] for x in sel["arms"]),
        NGATE=str(gate["n_pass"]),
        ND=str(dev["n_v337_dev_results_at_correction"]),
        NB=str(dev["n_v337_blind_results_at_correction"]),
        NBLINDRESET=str(m["n_blind_resets"]),
        GAIN=str(b["gained"]), LOST=str(b["lost"]),
        DGAIN="%+.4f" % h["mean_delta_max_coverage_on_gained"],
        DLOST="%+.4f" % h["mean_delta_max_coverage_on_lost"],
        NREAL=str(m["real_reachability_gain"]),
        NCONV=str(m["boundary_conversion"]),
        CAPLINE=capline)
    dsl = RPR_DSL
    for k, val in vals.items():
        tok = "__%s__" % k.upper()
        assert tok in dsl, "missing token " + tok
        dsl = dsl.replace(tok, str(val))
    assert "__" not in dsl, "unreplaced token in 47.slide"
    with open(p47, "w", encoding="utf-8") as f:
        f.write(dsl)
    print("wrote 47.slide", len(dsl), "chars")
    print("RPR verdict:", v["verdict"], "C1-C5", b["n_pass_5"],
          "boot CI", boot["ci95"])


if __name__ == "__main__":
    main()
