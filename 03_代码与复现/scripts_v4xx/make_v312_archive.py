"""生成 PJ7 v3.12 最终归档（在远端运行）。

在 v3.10 归档基础上补入 v3.11 / v3.12：
  - scripts/70–77：SFC 根因探针、SFC-BACS、ACG、DCF、DCF-V、离线 SE(2)
    标定、第五组预注册与盲测
  - scripts/78–80：策略池/路由 DEV、kNN 冻结、零 episode 停止决策
  - 06_pusht/v311_*.json / v312_*.json、05_report/fig_v3_v311.png
  - 28 项创新索引、20 张 300 DPI 图、32 页可编辑 PPT、27/27 自查清单
排除 .pt / .hdf5 / 备份 / 旧归档，避免把几十 MB 权重塞进交付包。

诚实边界：原测试初态 10000..10019、holdout-2/3/4 都未重新评测；
holdout-5 14000..14019 只正式评测一次，预注册 mtime 早于评测开始；
第五组新机制失败照写；路由假设在 DEV 被证伪，第六组独立初态未消耗
（由 06_pusht/v312_router_stop_decision.json 显式记录）。
"""
import glob
import os
import tarfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
os.chdir(ROOT)

PATS = [
    "README.md",
    "make_v3*archive.py",
    "scripts/*.py",
    "01_env_check/*.json",
    "02_demos/*.json", "02_demos/*.txt",
    "03_act/*.json",
    "04_eval/*.json", "04_eval/*.csv", "04_eval/*.npy",
    "04_eval/samples/*.png", "04_eval/samples_raw/*.png",
    "05_report/*.md", "05_report/*.json", "05_report/*.csv",
    "05_report/*.png", "05_report/*.pptx", "05_report/*.gif",
    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",
    "06_pusht/pusht_frames/*.png",
]

files = sorted({f for pat in PATS for f in glob.glob(pat)
                if os.path.isfile(f) and not f.endswith("~")
                and "backup" not in f.lower()})
out = "pj7_v312_final.tgz"
with tarfile.open(out, "w:gz") as t:
    for f in files:
        t.add(f)
print("entries", len(files), "size", os.path.getsize(out))

KEYS = [
    # v3.7 及更早核心交付
    "scripts/34_hires_frames.py", "scripts/35_pusht_expert_baseline.py",
    "scripts/36_scgr_eval.py", "scripts/44_pusht_formal_summary.py",
    "scripts/56_pusht_v37_figure.py",
    "04_eval/hires_frames.json", "04_eval/eval_v3_scgr.json",
    "05_report/fig_v3_scgr.png", "05_report/fig_v3_sample_cards.png",
    "05_report/fig_v3_pixel_attribution.png",
    "05_report/fig_v3_pusht_breakthrough.png",
    "05_report/fig_v3_pusht_trajectory.png",
    "05_report/fig_v3_pusht_v37.png",
    "06_pusht/pusht_formal_preregistration.json",
    "06_pusht/pusht_formal_summary.json",
    "06_pusht/visual_pose_cal.json",
    "06_pusht/termination_cliff_audit.json",
    "06_pusht/pusht_v37_diagnostics.json",
    # v3.8 / v3.9 / v3.10
    "scripts/figure_style.py", "scripts/58_pusht_srh.py",
    "scripts/59_pusht_holdout2_eval.py",
    "06_pusht/srh_holdout2_preregistration.json",
    "06_pusht/srh_holdout2_formal.json",
    "scripts/60_pusht_dar_cg.py", "scripts/62_pusht_bh_sr.py",
    "scripts/63_write_holdout3_prereg.py",
    "scripts/61_pusht_holdout3_eval.py",
    "06_pusht/v39_holdout3_preregistration.json",
    "06_pusht/v39_holdout3_formal.json",
    "05_report/fig_v3_v39.png",
    "scripts/64_pusht_demo_ceiling.py",
    "scripts/65_pusht_gsbc.py",
    "scripts/66_write_holdout4_prereg.py",
    "scripts/67_pusht_holdout4_eval.py",
    "scripts/68_pusht_ocvc.py", "scripts/69_pusht_eldr.py",
    "06_pusht/v310_demo_ceiling.json",
    "06_pusht/v310_holdout4_preregistration.json",
    "06_pusht/v310_holdout4_formal.json",
    "05_report/fig_v3_v310.png",
    # v3.11 SFC 根因 / DCF / 视觉 SE(2) / 第五组盲测
    "scripts/70_pusht_bacs_probe.py", "scripts/71_pusht_sfc_bacs.py",
    "scripts/72_pusht_acg.py", "scripts/73_pusht_dcf.py",
    "scripts/74_pusht_dcf_vision.py",
    "scripts/75_pusht_visual_se2_cal.py",
    "scripts/76_write_holdout5_prereg.py",
    "scripts/77_pusht_holdout5_eval.py",
    "06_pusht/v311_bacs_probe.json",
    "06_pusht/v311_visual_se2_cal.json",
    "06_pusht/v311_holdout5_preregistration.json",
    "06_pusht/v311_holdout5_formal.json",
    "06_pusht/v311_dev_DCF_FULL.json",
    "06_pusht/v311_dev_DCF_NO_CEM.json",
    "06_pusht/v311_dev_DCF_NO_SFC.json",
    "06_pusht/v311_dev_DCF_NO_BAND.json",
    "06_pusht/v311_dev_DCF_NO_PARK.json",
    "06_pusht/v311_dev_ACG_NO_DEMO.json",
    "06_pusht/v311_dev_DCF_V.json",
    "06_pusht/v311_dev_DCF_VV.json",
    "05_report/fig_v3_v311.png",
    # v3.12 路由 DEV 证伪与停止决策
    "scripts/78_pusht_router_dev.py",
    "scripts/79_pusht_router_freeze.py",
    "scripts/80_write_router_stop_decision.py",
    "06_pusht/v312_router_dev.json",
    "06_pusht/v312_router_frozen.json",
    "06_pusht/v312_router_stop_decision.json",
    # 最终交付
    "05_report/PJ7_FULL_REPORT_v3.md", "05_report/README_v3.md",
    "05_report/PRE_OUTLINE_v3.md", "05_report/CONTRIBUTION.md",
    "05_report/RESULT_v3.md", "05_report/summary_v3.csv",
    "05_report/PJ7_v3_Pre_CAC.pptx", "05_report/SUBMISSION_CHECKLIST.md",
    "05_report/submission_audit.json",
    "make_v310_archive.py", "make_v312_archive.py",
]
missing = [k for k in KEYS if k not in files]
for k in missing:
    print("  MISSING", k)
print("key_missing_total", len(missing))
print("frames", len([f for f in files if f.startswith("06_pusht/pusht_frames/")]))
print("figs", len([f for f in files if f.startswith("05_report/fig_v3_")
                   and f.endswith(".png")]))
print("scripts", len([f for f in files if f.startswith("scripts/")]))
print("v311_v312_json", len([f for f in files
                             if f.startswith("06_pusht/v31")
                             and f.endswith(".json")]))
print("pptx", [f for f in files if f.endswith(".pptx")])
assert not missing, "archive incomplete"
