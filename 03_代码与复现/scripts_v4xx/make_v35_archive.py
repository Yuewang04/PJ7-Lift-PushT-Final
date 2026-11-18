"""生成 PJ7 v3.5 最终归档（在远端运行）。排除 .pt / .hdf5 / 备份 / 旧归档。"""
import os
import glob
import tarfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
os.chdir(ROOT)
PATS = [
    "README.md", "scripts/*.py",
    "01_env_check/*.json",
    "02_demos/*.json", "02_demos/*.txt",
    "03_act/*.json",
    "04_eval/*.json", "04_eval/*.csv", "04_eval/*.npy",
    "04_eval/samples/*.png", "04_eval/samples_raw/*.png",
    "05_report/*.md", "05_report/*.json", "05_report/*.csv",
    "05_report/*.png", "05_report/*.pptx", "05_report/*.gif",
    "06_pusht/*.json", "06_pusht/*.csv",
]
files = sorted({f for pat in PATS for f in glob.glob(pat) if os.path.isfile(f)})
out = "pj7_v35_final.tgz"
with tarfile.open(out, "w:gz") as t:
    for f in files:
        t.add(f)
print("entries", len(files), "size", os.path.getsize(out))
for key in ["scripts/34_hires_frames.py", "scripts/35_pusht_expert_baseline.py",
            "scripts/36_scgr_eval.py", "04_eval/hires_frames.json",
            "04_eval/eval_v3_scgr.json", "04_eval/scgr_preregistration.json",
            "05_report/fig_v3_scgr.png", "05_report/fig_v3_pusht_expert.png",
            "05_report/fig_v3_sample_cards.png", "05_report/PJ7_v3_Pre_CAC.pptx",
            "05_report/SUBMISSION_CHECKLIST.md", "06_pusht/expert_baseline.json"]:
    print(" ", key, "OK" if key in files else "MISSING")
