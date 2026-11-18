#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate page 48 (v3.38 PCD) and page 49 (FINAL VERDICT) from FROZEN JSON.

49.slide is derived from the CURRENT 48.slide (the v3.37 final-conclusion
page), NOT from the PCD page.  So write_final_page MUST run first.
Every number on the PCD page is read dynamically from frozen certificates.
"""
import json
import os
import sys

WORK = r"D:/机器学习/pj7_remote/results"
SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"


def J(n):
    with open(os.path.join(WORK, n), encoding="utf-8") as f:
        return json.load(f)


PCD_DSL = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 26, fontWeight: 'bold', color: '#FFFFFF' }}>v3.38 PCD · 学习式感知位姿校正（第十六类机制 · 先查 GitHub 再开工）</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>REGISTERED · HYPOTHESIS CLOSED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：__VERDICT__ · C1–C5 __NPASS5__/5 · 合并 OFF __OFFK__/80 → PCD __PCDK__/80（__DELTA__ pp）· McNemar p=__MCP__ · 95% CI [__CILO__, __CIHI__]。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_pcd.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.4, color: '#4A5568', lineHeight: 1.42 }}>外部复调研 __NSRC__ 个来源 + 本项目 __NSEC__ 个顶层机制章节；零 episode 自我纠错；7200 帧合成特权标签渲染训练 PCDNet；两张全新 40-seed 块上的唯一一次预注册配对盲测。推理时网络只读 96×96 RGB。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v338_pcd.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>别人的 GitHub：120 轮撞的是同一堵墙</Text>
        <Text style={{ fontSize: 12.2, color: '#1A2230', lineHeight: 1.28 }}>GuanyaShi/heuristic-control 把启发式 / CEM / replica MPC 迭代 120 次，最终 ~1.5% mean / 2.5% peak 平台期；GPI 用 ResNet18 回归位姿；arXiv:2608.18227 视觉 97.2% 靠 IoU 模板拟合 + 四相控制器；LeRobot DP/ACT 是学习式闭环。判据不同，不可直接比分。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>零 episode 自我纠错：差一点重复造轮子</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>报告 §10.31 v3.32 TIP 已把角度误差 4.25°→1.10°、π 判对 99%，DEV +16，但盲测 65→64、0/4 NEGATIVE。收紧到从未盲测过的 CoG 平移；__NNEW__ 个全新 seed 与 __NHIST__ 个历史 seed 交集为空，预注册 prior=0 且 sha 未改。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>模型级反证：位置精度本来就不是瓶颈</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>VAL CoG 误差中位：二阶矩 branch-0 __CG0__ px、ORACLE 分支 __CGOR__ px、PCDNet __CGLN__ px（更差 __DCOG__ px）；π 判对率 __PI0__ → __PILN__，角度未变好。假设在花掉一次盲测前已被反证，仍按冻结规则跑完全程，不中途改规则。</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>__NSUB__ 处精确替换派生 runner（冻结 110 未改）；off 位一致 __NMISS__ mismatch / __NFIELD__ 字段 × __NPAIR__ seed；三档真实校正 __CORR__ 帧。DEV __DEVNETS__，Stage-2 __NGATE__/__NGATE__ 通过，盲测只测一次。</Text>
        <Text style={{ fontSize: 12.0, color: '#1A2230', lineHeight: 1.26 }}>gained __GAIN__ / lost __LOST__：__NREAL__ 个真实可达性增益、__NCONV__ 个边界转换；__CAPLINE__</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.37（外部调研、自我纠错与感知假设族关闭）· 49 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：第七组是唯一确认集；本节是第十六类机制检验且为负面结果，不改头条效果数字；DEV 永不并入主效应；教师永不参与可部署比较；历史文件未改。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>48 / 49</Text>
  </Box>
</Slide>
"""


def write_final_page(p48):
    """Derive 49.slide from the CURRENT 48.slide final-conclusion page."""
    final = open(p48, encoding="utf-8").read()
    assert "最终结论" in final, "48.slide is no longer the final page"
    final = final.replace("48 / 48", "49 / 49")
    final = final.replace("v3.22–v3.37", "v3.22–v3.38")
    final = final.replace("§10.18–§10.36", "§10.18–§10.37")
    final = final.replace("48 页 Pre", "49 页 Pre")
    final = final.replace("附录 G 第 33–48 项", "附录 G 第 33–49 项")
    old = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM / v3.37 RPR：均不改变 Tier 1。十者都不改 Tier 1。")
    new = ("v3.28 CPE：PARTIAL (3/4)，45/60；v3.29 TSA：BOUNDARY (1/4)；"
           "v3.30 AGP / v3.31 PPRS / v3.32 TIP / v3.33 JCAP / v3.34 RFC / "
           "v3.35 ASR / v3.36 PAM / v3.37 RPR / v3.38 PCD：均不改变 Tier 1。"
           "十一者都不改 Tier 1。")
    assert old in final, "final-page round-summary anchor changed"
    final = final.replace(old, new)
    assert "48 / 48" not in final and "49 / 49" in final
    with open(os.path.join(SLIDES, "49.slide"), "w",
              encoding="utf-8") as f:
        f.write(final)
    print("wrote 49.slide", len(final), "chars")


def main():
    v = J("v338_pcd_verdict.json")
    sel = J("v338_dev_selection.json")
    spec = J("v338_pcd_preregistration.json")
    der = J("v338_runner_derivation.json")
    gap = J("v338_perception_gap.json")
    cert = J("v338_pose_net_cert.json")
    act = J("v338_activation.json")
    bit = J("v338_bit_identity.json")
    gate = J("v338_stage2_gate.json")
    b, m, me = v["blind"], v["model_endpoint"], v["mechanism_endpoint"]
    boot = b["stratified_paired_bootstrap"]

    p48 = os.path.join(SLIDES, "48.slide")
    if "--only-48" not in sys.argv:
        write_final_page(p48)
    else:
        print("skip 49.slide (--only-48)")

    if b["metric_artifact_cap_active"]:
        capline = "主判据提升但 C5 失败：按事前规则封顶，不得上调 75% 或任何 Tier"
    elif not b["primary_improved"]:
        capline = "如实发布负面结果：不回捞、不改规则、不改历史数字"
    else:
        capline = "如实发布边界结果：DEV 硬封顶激活，本块永不替代第七组 Tier 1"

    vals = dict(
        VERDICT=v["verdict"], NPASS5=str(b["n_pass_5"]),
        OFFK=str(b["off"]), PCDK=str(b["pcd"]),
        DELTA="%+.2f" % (100 * b["delta"]),
        MCP="%.6f" % b["mcnemar_exact_two_sided"],
        CILO="%+.4f" % boot["ci95"][0], CIHI="%+.4f" % boot["ci95"][1],
        NSRC=str(len(gap["external"])),
        NSEC=str(gap["our_mechanism_history"]["n_top_level_10x_sections"]),
        CG0="%.2f" % cert["classical_moments_branch0"][
            "center_err_median_px"],
        CGOR="%.2f" % cert["classical_moments_oracle_branch"][
            "center_err_median_px"],
        CGLN="%.2f" % cert["learned_pcdnet"]["center_err_median_px"],
        DCOG="%+.2f" % cert["improvement_vs_oracle_branch"][
            "center_err_median_px_delta"],
        PI0="%.3f" % cert["classical_moments_branch0"][
            "pi_branch_accuracy"],
        PILN="%.3f" % cert["learned_pcdnet"]["pi_branch_accuracy"],
        NSUB=str(der["n_exact_substitutions"]),
        NMISS=str(bit["mismatch_count"]),
        NFIELD=str(bit["n_compared_fields"]), NPAIR=str(bit["n_pairs"]),
        CORR=" / ".join(str(act["arms"][a]["n_corrected_frames"])
                        for a in ("low", "mid", "high")),
        NHIST=str(spec["seed_novelty"]["n_historical_declared_seeds"]),
        NNEW=str(spec["seed_novelty"]["n_new_seeds"]),
        DEVNETS=" / ".join("%+d" % x["net"] for x in sel["arms"]),
        NGATE=str(gate["n_pass"]),
        GAIN=str(b["gained"]), LOST=str(b["lost"]),
        NREAL=str(me["real_reachability_gain"]),
        NCONV=str(me["boundary_conversion"]),
        CAPLINE=capline)
    dsl = PCD_DSL
    for k, val in vals.items():
        tok = "__%s__" % k.upper()
        assert tok in dsl, "missing token " + tok
        dsl = dsl.replace(tok, str(val))
    assert "__" not in dsl, "unreplaced token in 48.slide"
    with open(p48, "w", encoding="utf-8") as f:
        f.write(dsl)
    print("wrote 48.slide", len(dsl), "chars")
    print("PCD verdict:", v["verdict"], "C1-C5", b["n_pass_5"],
          "boot CI", boot["ci95"])


if __name__ == "__main__":
    main()
