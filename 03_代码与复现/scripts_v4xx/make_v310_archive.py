"""生成 PJ7 v3.10 最终归档（在远端运行）。

在 v3.9 归档基础上补入：
  - scripts/64_pusht_demo_ceiling.py（零 rollout 专家示范天花板审计）
  - scripts/65_pusht_gsbc.py（GSBC 闭环回归，可信负面）
  - scripts/66_write_holdout4_prereg.py（初态干净性硬断言 + 候选池冻结）
  - scripts/67_pusht_holdout4_eval.py（第四组预注册盲测 + 第 19 张图）
  - scripts/68_pusht_ocvc.py（OCVC-SR 原创方法）
  - scripts/69_pusht_eldr.py（ELDR，可信负面）
  - 06_pusht/v310_*.json / v310_geom_dataset.npz
  - 05_report/fig_v3_v310.png（第 19 张 300 DPI 图）
  - 30 页可编辑 PPT、25/25 自查清单、25 项创新索引
排除 .pt / .hdf5 / 备份 / 旧归档，避免把权重塞进交付包。

诚实边界：原测试初态 10000..10019、holdout-2 11000..11019、
holdout-3 12000..12019 都未重新评测；holdout-4 13000..13019 只正式评测一次，
预注册 mtime 早于评测开始时间；专家示范天花板是背景证据，不替换主口径。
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
out = "pj7_v310_final.tgz"
with tarfile.open(out, "w:gz") as t:
    for f in files:
        t.add(f)
print("entries", len(files), "size", os.path.getsize(out))

KEYS = [
    # v3.7 及更早的核心交付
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
    # v3.8 视觉系统 + SR-H + 独立确认集
    "scripts/figure_style.py", "scripts/58_pusht_srh.py",
    "scripts/59_pusht_holdout2_eval.py",
    "06_pusht/srh_holdout2_preregistration.json",
    "06_pusht/srh_holdout2_formal.json",
    "06_pusht/srh_train_tune.json",
    "05_report/fig_v3_srh.png",
    # v3.9 三假设证伪 + DR/BH + holdout-3
    "scripts/60_pusht_dar_cg.py", "scripts/62_pusht_bh_sr.py",
    "scripts/63_write_holdout3_prereg.py",
    "scripts/61_pusht_holdout3_eval.py",
    "06_pusht/dar_cg_dev.json", "06_pusht/bh_sr_dev.json",
    "06_pusht/v39_holdout3_preregistration.json",
    "06_pusht/v39_holdout3_formal.json",
    "05_report/fig_v3_v39.png",
    # v3.10 天花板 + 三路线 + OCVC-SR + holdout-4
    "scripts/64_pusht_demo_ceiling.py",
    "scripts/65_pusht_gsbc.py",
    "scripts/66_write_holdout4_prereg.py",
    "scripts/67_pusht_holdout4_eval.py",
    "scripts/68_pusht_ocvc.py",
    "scripts/69_pusht_eldr.py",
    "06_pusht/v310_demo_ceiling.json",
    "06_pusht/v310_geom_dataset.npz",
    "06_pusht/v310_gsbc_dev.json",
    "06_pusht/v310_ocvc_dev.json",
    "06_pusht/v310_eldr_dev.json",
    "06_pusht/v310_holdout4_preregistration.json",
    "06_pusht/v310_holdout4_formal.json",
    "05_report/fig_v3_v310.png",
    # 最终交付
    "05_report/PJ7_FULL_REPORT_v3.md", "05_report/README_v3.md",
    "05_report/PRE_OUTLINE_v3.md", "05_report/CONTRIBUTION.md",
    "05_report/RESULT_v3.md", "05_report/summary_v3.csv",
    "05_report/PJ7_v3_Pre_CAC.pptx", "05_report/SUBMISSION_CHECKLIST.md",
    "05_report/submission_audit.json",
    "make_v36_archive.py", "make_v37_archive.py",
    "make_v38_archive.py", "make_v39_archive.py",
    "make_v310_archive.py",
]
missing = [k for k in KEYS if k not in files]
for k in missing:
    print("  MISSING", k)
print("key_missing_total", len(missing))
print("frames", len([f for f in files if f.startswith("06_pusht/pusht_frames/")]))
print("figs", len([f for f in files if f.startswith("05_report/fig_v3_")
                   and f.endswith(".png")]))
print("scripts", len([f for f in files if f.startswith("scripts/")]))
print("pptx", [f for f in files if f.endswith(".pptx")])
