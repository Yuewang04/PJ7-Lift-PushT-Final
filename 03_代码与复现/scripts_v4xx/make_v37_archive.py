"""生成 PJ7 v3.7 最终归档（在远端运行）。

在 v3.6 归档的基础上补入：
  - scripts/47..56（控制律探针、RHC/CEM 教师、视觉位姿纠错、
    终止悬崖审计、几何键/自我中心 VSE、诊断汇总与 300 DPI 图）
  - 06_pusht/ 下 v3.7 的诊断 JSON
  - 05_report/fig_v3_pusht_v37.png（第 16 张 300 DPI 图）
  - 24 页可编辑 PPT、22/22 自查清单
  - 归档脚本自身（make_v3*archive.py），便于复现打包过程
排除 .pt / .hdf5 / 备份 / 旧归档，避免把几十 MB 权重塞进交付包。

诚实边界：本轮没有重新评测测试初态 10000..10019，
归档中不含任何新的测试集成功率数字。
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
    "06_pusht/*.json", "06_pusht/*.csv",
    "06_pusht/pusht_frames/*.png",
]

files = sorted({f for pat in PATS for f in glob.glob(pat)
                if os.path.isfile(f) and not f.endswith("~")
                and "backup" not in f.lower()})
out = "pj7_v37_final.tgz"
with tarfile.open(out, "w:gz") as t:
    for f in files:
        t.add(f)
print("entries", len(files), "size", os.path.getsize(out))

KEYS = [
    # v3.5 及更早
    "scripts/34_hires_frames.py", "scripts/35_pusht_expert_baseline.py",
    "scripts/36_scgr_eval.py", "04_eval/hires_frames.json",
    "04_eval/eval_v3_scgr.json", "05_report/fig_v3_scgr.png",
    "05_report/fig_v3_pusht_expert.png", "05_report/fig_v3_sample_cards.png",
    # v3.6 推 T 正面结果链
    "scripts/37_pusht_pose_probe.py", "scripts/38_pusht_alignment_probe.py",
    "scripts/39_pusht_ocat_explore.py", "scripts/40_pusht_vnn_explore.py",
    "scripts/41_pusht_mpc_teacher.py", "scripts/42_pusht_replay_probe.py",
    "scripts/43_pusht_smd_act.py", "scripts/44_pusht_formal_summary.py",
    "scripts/45_pusht_hybrid.py", "scripts/46_pusht_mask_act.py",
    "06_pusht/pusht_formal_preregistration.json",
    "06_pusht/pusht_formal_summary.json", "06_pusht/eval_pusht_vnn.json",
    "06_pusht/eval_pusht_vse.json", "06_pusht/mpc_teacher_formal.json",
    "06_pusht/eval_pusht_mask.json", "06_pusht/alignment_probe.json",
    "06_pusht/replay_probe.json",
    "05_report/fig_v3_pusht_breakthrough.png",
    "05_report/fig_v3_pusht_trajectory.png",
    # v3.7 口径纠偏与可解性上限证伪链
    "scripts/47_pusht_control_probe.py", "scripts/48_pusht_rhc_teacher.py",
    "scripts/50_pusht_goal_geometry_audit.py",
    "scripts/51_pusht_cem_teacher.py", "scripts/52_pusht_visual_pose_cal.py",
    "scripts/53_pusht_geom_vse.py", "scripts/54_pusht_egocentric_vse.py",
    "scripts/55_pusht_v37_summary.py", "scripts/56_pusht_v37_figure.py",
    "06_pusht/visual_pose_cal.json",
    "06_pusht/termination_cliff_audit.json",
    "06_pusht/pusht_v37_diagnostics.json",
    "06_pusht/control_probe_follow.json",
    "06_pusht/rhc_tune_B.json", "06_pusht/cem_tune_A.json",
    "06_pusht/geom_tune_A.json", "06_pusht/ego_tune_A.json",
    "05_report/fig_v3_pusht_v37.png",
    # 最终交付
    "05_report/PJ7_FULL_REPORT_v3.md", "05_report/README_v3.md",
    "05_report/PRE_OUTLINE_v3.md", "05_report/CONTRIBUTION.md",
    "05_report/PJ7_v3_Pre_CAC.pptx", "05_report/SUBMISSION_CHECKLIST.md",
    "05_report/submission_audit.json",
    "06_pusht/pusht_frames/pusht_success_s10009_t000.png",
    "make_v36_archive.py", "make_v37_archive.py",
]
missing = [k for k in KEYS if k not in files]
for k in KEYS:
    print(" ", k, "OK" if k in files else "MISSING")
print("frames", len([f for f in files if f.startswith("06_pusht/pusht_frames/")]))
print("figs", len([f for f in files if f.startswith("05_report/fig_v3_")]))
print("scripts", len([f for f in files if f.startswith("scripts/")]))
print("pptx", [f for f in files if f.endswith(".pptx")])
print("MISSING_TOTAL", len(missing))
