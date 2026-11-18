"""生成 PJ7 v3.6 最终归档（在远端运行）。

在 v3.5 归档的基础上补入：
  - scripts/37..46（推 T 根因排查、VNN/VSE/MPC/Mask-ACT、正式汇总）
  - 06_pusht/ 下的预注册、正式汇总、消融、探针 JSON
  - 06_pusht/pusht_frames/*.png（9 张 512x512 环境原生渲染帧）
  - 22 页可编辑 PPT、21/21 自查清单
排除 .pt / .hdf5 / 备份 / 旧归档，避免把几十 MB 权重塞进交付包。
"""
import glob
import os
import tarfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
os.chdir(ROOT)

PATS = [
    "README.md",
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
                if os.path.isfile(f) and not f.endswith("~")})
out = "pj7_v36_final.tgz"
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
    # v3.6 新增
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
    "05_report/PJ7_FULL_REPORT_v3.md", "05_report/README_v3.md",
    "05_report/PRE_OUTLINE_v3.md", "05_report/CONTRIBUTION.md",
    "05_report/PJ7_v3_Pre_CAC.pptx", "05_report/SUBMISSION_CHECKLIST.md",
    "05_report/submission_audit.json",
    "06_pusht/pusht_frames/pusht_success_s10009_t000.png",
]
missing = [k for k in KEYS if k not in files]
for k in KEYS:
    print(" ", k, "OK" if k in files else "MISSING")
print("frames", len([f for f in files if f.startswith("06_pusht/pusht_frames/")]))
print("figs", len([f for f in files if f.startswith("05_report/fig_v3_")]))
print("scripts", len([f for f in files if f.startswith("scripts/")]))
print("MISSING_TOTAL", len(missing))
