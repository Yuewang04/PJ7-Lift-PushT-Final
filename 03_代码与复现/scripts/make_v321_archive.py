"""Generate the PJ7 v3.21 FINAL archive on the remote host.

Supersedes pj7_v313_final.tgz.  Adds v3.14-v3.29 (BCP/UAP/ACE/RHE/APB/
BPE/ISCR/LBX/MCL/PRUNE/irreducibility/GENPROBE/gain-attribution/UBS/CBE/
CPE/TSA/AGP/PPRS/TIP/JCAP/RFC/ASR/PAM/RPR/PCD/CVR/OBJ/CHUNK/RAP/PBMA/TDB/ORB/TBF/CEP),
the seventh pre-registered confirmation block,
the v3.28 registered precision extension with its immutable primary holdout,
the v3.29 registered perception-layer intervention and its three fresh
blocks, the v3.30 two-stage AGP noise-gating test and its four fresh blocks, the v3.31 execution-layer PPRS test and its four fresh blocks, the v3.32 template-IoU perception test, its public-literature review and its four fresh blocks, the v3.33 judge-compiled action-projection test, its termination-boundary diagnosis and its four fresh blocks, the interface-only protocol patch with its archived v1, the 300-DPI
figures, the 63-page deck, the final report and the final audit.

Honesty boundary: holdout-1..6 never re-run / re-scored / merged; the
seventh block measured exactly once after an immutable pre-registration;
teacher upper bounds excluded from all deployable comparisons; every
negative result (including v3.22 6/6 regressions) retained verbatim.
"""
import glob
import os
import json
import hashlib
import tarfile

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
os.chdir(ROOT)

PATS = [
    "README.md",
    "make_v3*archive.py", "make_v321_archive.py",
    "scripts/*.py", "scripts/*.sh",
    "01_env_check/*.json",
    "02_demos/*.json", "02_demos/*.txt",
    "03_act/*.json",
    "04_eval/*.json", "04_eval/*.csv", "04_eval/*.npy",
    "04_eval/samples/*.png", "04_eval/samples_raw/*.png",
    "05_report/*.md", "05_report/*.json", "05_report/*.csv",
    "05_report/*.png", "05_report/*.pptx", "05_report/*.gif",
    "06_pusht/*.json", "06_pusht/*.csv", "06_pusht/*.npz",
    # v3.44 TDB offline libraries: exact paths, NOT "*.hdf5" glob
    # (a glob would also pull the large official pusht_demos.hdf5)
    "06_pusht/v344_boot_demos.hdf5",
    "06_pusht/v344_teacher_demos.hdf5",
    "06_pusht/v338_pose_net.pt",  # PCD checkpoint (exact, not *.pt)
    "06_pusht/v330_selected_tau.txt",
    "06_pusht/v331_selected_arm.txt",
    "06_pusht/v332_selected_arm.txt",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v334_selected_arm.txt",
    "06_pusht/v335_selected_arm.txt",
    "06_pusht/v336_selected_arm.txt",
    "06_pusht/v337_selected_arm.txt",
    "06_pusht/v338_selected_arm.txt",
    "06_pusht/v339_selected_arm.txt",
    "logs/v330_*.log", "logs/v330_*.txt",
    "logs/v331_*.log", "logs/v331_*.txt",
    "logs/v332_*.log", "logs/v332_*.txt",
    "logs/v333_*.log", "logs/v333_*.txt",
    "logs/v334_*.log", "logs/v334_*.txt",
    "logs/v335_*.log", "logs/v335_*.txt",
    "logs/v336_*.log", "logs/v336_*.txt",
    "logs/v337_*.log", "logs/v337_*.txt",
    "logs/v338_*.log", "logs/v338_*.txt",
    "logs/v339_*.log", "logs/v339_*.txt",
    "logs/v340_*.log", "logs/v340_*.txt",
    "logs/v341_*.log", "logs/v341_*.txt",
    "logs/v342_*.log", "logs/v342_*.txt",
    "logs/v343_*.log", "logs/v343_*.txt",
    "logs/v344_*.log", "logs/v344_*.txt",
    "06_pusht/pusht_frames/*.png",
    "99_legacy/v321_holdout7_preregistration_v1_interface_only.json",
]

MPATH = os.path.join("06_pusht", "v321_archive_manifest.json")
# The manifest is an OUTPUT, never an input.  Excluding it also makes
# repeated archive runs idempotent: otherwise the previous manifest is
# hashed and then overwritten, leaving a stale self-hash in the new one.
files = sorted({f for pat in PATS for f in glob.glob(pat)
                if os.path.isfile(f) and not f.endswith("~")
                and "backup" not in f.lower()} - {MPATH})

# ---- hard-required deliverables -----------------------------------------
KEYS = [
    # course-facing documents
    "README.md", "05_report/PJ7_FULL_REPORT_v3.md",
    "05_report/README_v3.md", "05_report/PRE_OUTLINE_v3.md",
    "05_report/CONTRIBUTION.md", "05_report/RESULT_v3.md",
    "05_report/SUBMISSION_CHECKLIST.md",
    "05_report/submission_audit.json",
    "05_report/summary_v3.csv",
    # v3.21 final deliverables
    "05_report/PJ7_FINAL_REPORT_v321.md",
    "05_report/FINAL_STATUS_v321.md",
    "05_report/PJ7_v3_Pre_CAC.pptx",
    "05_report/fig_v3_v319_mechanism.png",
    "05_report/fig_v3_v321.png",
    "05_report/fig_v3_v322_mcl.png",
    "05_report/fig_v3_v324.png",
    "05_report/fig_v3_v326_ubs.png",
    "05_report/ppt_lbx_dev.png", "05_report/ppt_lbx_blind.png",
    "05_report/ppt_ubs.png",
    # frozen protocol chain
    "06_pusht/v313_holdout6_preregistration.json",
    "06_pusht/v313_holdout6_formal.json",
    "06_pusht/v321_dev_spec.json", "06_pusht/v321_dev_formal.json",
    "06_pusht/v321_holdout7_preregistration.json",
    "06_pusht/v321_holdout7_formal.json",
    "06_pusht/v321_lbx_verdict.json",
    "06_pusht/v321_final_audit.json",
    # continued-exploration evidence
    "06_pusht/v315_dev_formal.json",
    "06_pusht/v317_mechanism_verdict.json",
    "06_pusht/v320_iscr_loo.json",
    "06_pusht/v320_vision_error_diag.json",
    "06_pusht/v322_mcl_verdict.json",
    "06_pusht/v323_failure_modes.json",
    "06_pusht/v323_dev_spec.json",
    "06_pusht/v323_dev_formal.json",
    "06_pusht/v324_irreducibility.json",
    "06_pusht/v324_probe_spec.json",
    "06_pusht/v324_probe_formal.json",
    "06_pusht/v324_verdict.json",
    "06_pusht/v325_gain_attribution.json",
    "06_pusht/v326_cross_pool_diag.json",
    "06_pusht/v326_probe_spec.json",
    "06_pusht/v326_ubs_verdict.json",
    "06_pusht/v326_budget_trace.json",
    "scripts/run_v326_ablation.sh",
    "99_legacy/v321_holdout7_preregistration_v1_interface_only.json",
]
for p in ("CAL", "GEN"):
    for arm in ("OFF", "GATE", "GATE_STALL", "FIX_B3"):
        KEYS.append("06_pusht/v326_probe_%s_%s.json" % (p, arm))
# every numbered mechanism / audit script from 100 to 137 (historic, dense)
for i in range(100, 138):
    g = glob.glob("scripts/%d_*.py" % i)
    assert g, "missing scripts/%d_*.py" % i
    KEYS.append(sorted(g)[0])
# v3.27 / v3.28 / v3.29 additions: numbering is deliberately NOT dense, so
# require only the scripts that actually exist instead of placeholders.
for i in range(138, 160):
    g = glob.glob("scripts/%d_*.py" % i)
    if g:
        KEYS.append(sorted(g)[0])
V327_KEYS = [
    "06_pusht/v327_probe_spec.json",
    "06_pusht/v327_cbe_verdict.json",
    "06_pusht/v327_audit.json",
    "05_report/fig_v3_v327_cbe.png",
    "05_report/ppt_cbe.png",
    "05_report/fig_v3_final_verdict.png",
    "05_report/ppt_final_verdict.png",
    "scripts/run_v327_ablation.sh",
]
for _p in ("CAL", "GEN"):
    for _arm in ("OFF", "N2_24", "N2_36", "N2_ALL"):
        V327_KEYS.append("06_pusht/v327_probe_%s_%s.json" % (_p, _arm))
KEYS += V327_KEYS
V328_KEYS = [
    "06_pusht/v328_cpe_preregistration.json",
    "06_pusht/v328_cpe_formal.json",
    "06_pusht/v328_cpe_verdict.json",
    "06_pusht/v328_audit.json",
    "05_report/fig_v3_v328_cpe.png",
    "05_report/ppt_cpe.png",
    "scripts/run_v328_extension.sh",
]
KEYS += V328_KEYS
V329_KEYS = [
    "06_pusht/v329_tsa_preregistration.json",
    "06_pusht/v329_runner_derivation.json",
    "06_pusht/v329_tsa_verdict.json",
    "06_pusht/v329_audit.json",
    "05_report/fig_v3_v329_tsa.png",
    "05_report/ppt_tsa.png",
    "scripts/154_pusht_tsa.py",       # derived runner itself (not just its generator)
    "scripts/run_v329_blocks.sh",
]
for _tag in ("A_OFF", "A_TSA_K1", "A_TSA_K5",
             "B_OFF", "B_TSA_K5",
             "C_OFF", "C_TSA_K3", "C_TSA_K9"):
    V329_KEYS.append("06_pusht/v329_%s.json" % _tag)
KEYS += V329_KEYS
# v3.30 AGP: two-stage registered mechanism test (all evidence retained)
V330_KEYS = [
    "06_pusht/v330_agp_preregistration.json",
    "06_pusht/v330_runner_derivation.json",
    "06_pusht/v330_calibration.json",
    "06_pusht/v330_dev_selection.json",
    "06_pusht/v330_selected_tau.txt",
    "06_pusht/v331_selected_arm.txt",
    "06_pusht/v332_selected_arm.txt",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v330_agp_verdict.json",
    "06_pusht/v330_audit.json",
    "05_report/fig_v3_v330_agp.png",
    "05_report/ppt_agp.png",
    "scripts/160_pusht_agp.py",          # derived runner itself
    "scripts/run_v330_dev.sh",
    "scripts/run_v330_blind.sh",
    "logs/v330_dev_run.log",
    "logs/v330_blind_run.log",
]
for _i in range(160, 168):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V330_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_AGP_OFF", "D1_TAU_LO", "D1_TAU_MID",
             "D1_TAU_HI", "D2_OFF_110", "D2_TAU_LO", "D2_TAU_MID",
             "D2_TAU_HI", "B1_OFF", "B1_AGP", "B2_OFF", "B2_AGP"):
    V330_KEYS.append("06_pusht/v330_%s.json" % _tag)
KEYS += V330_KEYS
# v3.31 PPRS: ninth registered mechanism-test class (all evidence retained)
V331_KEYS = [
    "06_pusht/v331_pprs_preregistration.json",
    "06_pusht/v331_runner_derivation.json",
    "06_pusht/v331_calibration.json",
    "06_pusht/v331_calib_raw.json",
    "06_pusht/v331_dev_selection.json",
    "06_pusht/v331_selected_arm.txt",
    "06_pusht/v332_selected_arm.txt",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v331_pprs_verdict.json",
    "06_pusht/v331_audit.json",
    "05_report/fig_v3_v331_pprs.png",
    "05_report/ppt_pprs.png",
    "scripts/168_pusht_pprs.py",          # derived runner itself
    "scripts/run_v331_dev.sh",
    "scripts/run_v331_blind.sh",
    "logs/v331_dev_run.log",
    "logs/v331_blind_run.log",
]
for _i in range(168, 176):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V331_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_PPRS_OFF", "D1_PPRS_LO", "D1_PPRS_MID",
             "D1_PPRS_HI", "D2_OFF_110", "D2_PPRS_LO", "D2_PPRS_MID",
             "D2_PPRS_HI", "B1_OFF", "B1_PPRS", "B2_OFF", "B2_PPRS"):
    V331_KEYS.append("06_pusht/v331_%s.json" % _tag)
KEYS += V331_KEYS
# v3.32 TIP: tenth registered mechanism-test class (all evidence retained)
V332_KEYS = [
    "06_pusht/v332_tip_preregistration.json",
    "06_pusht/v332_runner_derivation.json",
    "06_pusht/v332_perception_diagnostic.json",
    "06_pusht/v332_smoke_off110.json",
    "06_pusht/v332_smoke_tipoff.json",
    "06_pusht/v332_dev_selection.json",
    "06_pusht/v332_selected_arm.txt",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v332_tip_verdict.json",
    "06_pusht/v332_audit.json",
    "05_report/fig_v3_v332_tip.png",
    "05_report/ppt_tip.png",
    "scripts/176_pusht_tip.py",           # derived runner itself
    "scripts/diag_v332_perception.py",
    "scripts/run_v332_dev.sh",
    "scripts/run_v332_blind.sh",
    "logs/v332_dev_run.log",
    "logs/v332_blind_run.log",
    "logs/v332_dev_done.txt",
    "logs/v332_blind_done.txt",
]
for _i in range(176, 184):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V332_KEYS.append(_g[0])
for _tag in ("D1_OFF_110", "D1_TIP_OFF", "D1_TIP_FLIP", "D1_TIP_ANGLE",
             "D1_TIP_FULL", "D2_OFF_110", "D2_TIP_FLIP", "D2_TIP_ANGLE",
             "D2_TIP_FULL", "B1_OFF_110", "B1_TIP", "B2_OFF_110", "B2_TIP"):
    V332_KEYS.append("06_pusht/v332_%s.json" % _tag)
KEYS += V332_KEYS
# v3.33 JCAP: eleventh registered mechanism-test class (all evidence retained)
V333_KEYS = [
    "06_pusht/v333_overshoot_diagnosis.json",
    "06_pusht/v333_runner_derivation.json",
    "06_pusht/v333_bit_identity.json",
    "06_pusht/v333_smoke_off110.json",
    "06_pusht/v333_smoke_jcapoff.json",
    "06_pusht/v333_sanity_term.json",
    "06_pusht/v333_sanity_compile.json",
    "06_pusht/v333_sanity_early.json",
    "06_pusht/v333_sanity_compile4.json",
    "06_pusht/v333_jcap_preregistration.json",
    "06_pusht/v333_dev_selection.json",
    "06_pusht/v333_selected_arm.txt",
    "06_pusht/v333_jcap_verdict.json",
    "06_pusht/v333_audit.json",
    "05_report/fig_v3_v333_jcap.png",
    "05_report/ppt_jcap.png",
    "scripts/185_pusht_jcap.py",          # derived runner itself
    "scripts/186_pusht_jcap_smoke.py",
    "scripts/run_v333_dev.sh",
    "scripts/run_v333_blind.sh",
    "logs/v333_dev_run.log",
    "logs/v333_blind_run.log",
    "logs/v333_dev_done.txt",
    "logs/v333_blind_done.txt",
    "logs/v333_sanity_term.log",
    "logs/v333_sanity_compile.log",
    "logs/v333_sanity_early.log",
    "logs/v333_sanity_compile4.log",
]
for _i in range(184, 195):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        V333_KEYS.append(_g[0])
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "JCAP_TERM", "JCAP_COMPILE", "JCAP_EARLY"):
        V333_KEYS.append("06_pusht/v333_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "JCAP"):
        V333_KEYS.append("06_pusht/v333_%s_%s.json" % (_pool, _arm))
KEYS += V333_KEYS
# v3.34 RFC: twelfth registered mechanism-test class (all evidence retained)
V334_KEYS = [
    "06_pusht/v334_rfc_diagnosis.json",
    "06_pusht/v334_runner_derivation.json",
    "06_pusht/v334_bit_identity.json",
    "06_pusht/v334_cal_off110.json",
    "06_pusht/v334_cal_rfcoff.json",
    "06_pusht/v334_sanity_gain.json",
    "06_pusht/v334_sanity_cliff.json",
    "06_pusht/v334_sanity_full.json",
    "06_pusht/v334_rfc_preregistration.json",
    "06_pusht/v334_dev_selection.json",
    "06_pusht/v334_selected_arm.txt",
    "06_pusht/v334_rfc_verdict.json",
    "06_pusht/v334_audit.json",
    "05_report/fig_v3_v334_rfc.png",
    "05_report/ppt_rfc.png",
    "scripts/195_pusht_rfc.py",           # derived runner itself
    "scripts/196_pusht_rfc_diag.py",
    "scripts/run_v334_dev.sh",
    "scripts/run_v334_blind.sh",
    "logs/v334_dev_run.log",
    "logs/v334_blind_run.log",
    "logs/v334_dev_done.txt",
    "logs/v334_blind_done.txt",
]
for _i in range(195, 204):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V334_KEYS:
                V334_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "RFC_GAIN", "RFC_CLIFF", "RFC_FULL"):
        V334_KEYS.append("06_pusht/v334_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "RFC"):
        V334_KEYS.append("06_pusht/v334_%s_%s.json" % (_pool, _arm))
KEYS += V334_KEYS
# v3.35 ASR: thirteenth registered mechanism-test class (all evidence retained)
V335_KEYS = [
    "06_pusht/v335_failure_attribution.json",
    "06_pusht/v335_runner_derivation.json",
    "06_pusht/v335_bit_identity.json",
    "06_pusht/v335_activation.json",
    "06_pusht/v335_cal_off110.json",
    "06_pusht/v335_cal_asroff.json",
    "06_pusht/v335_sanity_fine.json",
    "06_pusht/v335_sanity_ladder.json",
    "06_pusht/v335_sanity_adapt.json",
    "06_pusht/v335_asr_preregistration.json",
    "06_pusht/v335_dev_selection.json",
    "06_pusht/v335_selected_arm.txt",
    "06_pusht/v335_asr_verdict.json",
    "06_pusht/v335_audit.json",
    "05_report/fig_v3_v335_asr.png",
    "05_report/ppt_asr.png",
    "scripts/205_pusht_asr.py",           # derived runner itself
    "scripts/206_pusht_asr_activation.py",
    "scripts/run_v335_cal.sh",
    "scripts/run_v335_dev.sh",
    "scripts/run_v335_blind.sh",
    "logs/v335_cal_done.txt",
    "logs/v335_dev_run.log",
    "logs/v335_blind_run.log",
    "logs/v335_dev_done.txt",
    "logs/v335_blind_done.txt",
]
for _i in range(204, 214):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V335_KEYS:
                V335_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "ASR_FINE", "ASR_LADDER", "ASR_ADAPT"):
        V335_KEYS.append("06_pusht/v335_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "ASR"):
        V335_KEYS.append("06_pusht/v335_%s_%s.json" % (_pool, _arm))
KEYS += V335_KEYS
# v3.36 PAM: fourteenth registered mechanism-test class (all evidence retained)
V336_KEYS = [
    "06_pusht/v336_judge_conflict_diag.json",
    "06_pusht/v336_runner_derivation.json",
    "06_pusht/v336_bit_identity.json",
    "06_pusht/v336_activation.json",
    "06_pusht/v336_cal_off110.json",
    "06_pusht/v336_cal_pamoff.json",
    "06_pusht/v336_sanity_low.json",
    "06_pusht/v336_sanity_mid.json",
    "06_pusht/v336_sanity_high.json",
    "06_pusht/v336_pam_preregistration.json",
    "06_pusht/v336_dev_selection.json",
    "06_pusht/v336_selected_arm.txt",
    "06_pusht/v336_pam_verdict.json",
    "06_pusht/v336_audit.json",
    "05_report/fig_v3_v336_pam.png",
    "05_report/ppt_pam.png",
    "scripts/216_pusht_pam.py",           # derived runner itself
    "scripts/217_pusht_pam_cal_certs.py",
    "scripts/219b_v336_stage2_gate.py",
    "scripts/run_v336_cal.sh",
    "scripts/run_v336_dev.sh",
    "scripts/run_v336_blind.sh",
    "logs/v336_cal_done.txt",
    "logs/v336_dev_run.log",
    "logs/v336_dev_done.txt",
    "logs/v336_blind_run.log",
    "logs/v336_blind_done.txt",
    "logs/v336_blind_guard_reject_nohup.log",
    "logs/v336_blind_duplicate_launch.log",
]
for _i in range(214, 225):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i))
    if _g:
        for _f in _g:
            if _f not in V336_KEYS:
                V336_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "PAM_LOW", "PAM_MID", "PAM_HIGH"):
        V336_KEYS.append("06_pusht/v336_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "PAM"):
        V336_KEYS.append("06_pusht/v336_%s_%s.json" % (_pool, _arm))
# v3.36 decision-path self-audit and its disclosure (added by 226)
V336_EXTRA_KEYS = [
    "06_pusht/v336_timeline_integrity.json",
    "06_pusht/v336_deviation_disclosure.json",
    "scripts/219c_v336_analysis_dryrun_freeze.py",
    "scripts/225_v336_decision_path_integrity.py",
    "scripts/226_publish_v336_deviation.py",
]
for _f in V336_EXTRA_KEYS:
    if _f not in V336_KEYS:
        V336_KEYS.append(_f)
# v3.36 project-wide prospective-timing meta-audit (added by 229)
V336_META_KEYS = [
    "06_pusht/v336_meta_timeline_audit.json",
    "scripts/228_v336_meta_timeline_audit.py",
    "scripts/229_publish_v336_meta_audit.py",
]
for _f in V336_META_KEYS:
    if _f not in V336_KEYS:
        V336_KEYS.append(_f)
KEYS += V336_KEYS
# v3.37 RPR: fifteenth registered mechanism-test class (all evidence retained)
V337_KEYS = [
    "06_pusht/v337_failure_topology.json",
    "06_pusht/v337_runner_derivation.json",
    "06_pusht/v337_bit_identity.json",
    "06_pusht/v337_activation.json",
    "06_pusht/v337_cal_off110.json",
    "06_pusht/v337_cal_rproff.json",
    "06_pusht/v337_cal_low.json",
    "06_pusht/v337_cal_mid.json",
    "06_pusht/v337_cal_high.json",
    "06_pusht/v337_calibration_deviation.json",
    "06_pusht/v337_rpr_preregistration.json",
    "06_pusht/v337_dev_selection.json",
    "06_pusht/v337_selected_arm.txt",
    "06_pusht/v337_stage2_gate.json",
    "06_pusht/v337_rpr_verdict.json",
    "06_pusht/v337_audit.json",
    "05_report/fig_v3_v337_rpr.png",
    "05_report/ppt_rpr.png",
    "scripts/242_pusht_rpr.py",
    "scripts/243_v337_cal_certs.py",
    "scripts/245_publish_calibration_deviation.py",
    "scripts/246b_v337_stage2_gate.py",
    "scripts/run_v337_cal.sh",
    "scripts/run_v337_dev.sh",
    "scripts/run_v337_blind.sh",
    "logs/v337_cal_done.txt",
    "logs/v337_dev_done.txt",
    "logs/v337_blind_run.log",
    "logs/v337_blind_done.txt",
]
for _i in range(240, 253):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V337_KEYS:
            V337_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "RPR_LOW", "RPR_MID", "RPR_HIGH"):
        V337_KEYS.append("06_pusht/v337_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "RPR"):
        V337_KEYS.append("06_pusht/v337_%s_%s.json" % (_pool, _arm))
KEYS += V337_KEYS
# v3.38 PCD: sixteenth registered mechanism-test class (all evidence retained)
V338_KEYS = [
    "06_pusht/v338_perception_gap.json",
    "06_pusht/v338_hypothesis_boundary.json",
    "06_pusht/v338_pcd_preregistration.json",
    "06_pusht/v338_dataset_manifest.json",
    "06_pusht/v338_pose_dataset.npz",
    "06_pusht/v338_pose_net.pt",
    "06_pusht/v338_pose_net_cert.json",
    "06_pusht/v338_runner_derivation.json",
    "06_pusht/v338_cal_off110.json",
    "06_pusht/v338_cal_pcdoff.json",
    "06_pusht/v338_cal_low.json",
    "06_pusht/v338_cal_mid.json",
    "06_pusht/v338_cal_high.json",
    "06_pusht/v338_bit_identity.json",
    "06_pusht/v338_activation.json",
    "06_pusht/v338_dev_selection.json",
    "06_pusht/v338_selected_arm.txt",
    "06_pusht/v338_stage2_gate.json",
    "06_pusht/v338_pcd_verdict.json",
    "06_pusht/v338_audit.json",
    "05_report/fig_v3_v338_pcd.png",
    "05_report/ppt_pcd.png",
    "scripts/262_pusht_pcd_net.py",
    "scripts/266_pusht_pcd.py",
    "scripts/268b_v338_stage2_gate.py",
    "scripts/run_v338_cal.sh",
    "scripts/run_v338_dev.sh",
    "scripts/run_v338_blind.sh",
    "scripts/run_v338_finish.sh",
    "logs/v338_finish_done.txt",
    "logs/v338_cal_done.txt",
    "logs/v338_dev_done.txt",
    "logs/v338_blind_start.txt",
    "logs/v338_blind_run.log",
    "logs/v338_blind_done.txt",
]
for _i in range(260, 280):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V338_KEYS:
            V338_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "PCD_LOW", "PCD_MID", "PCD_HIGH"):
        V338_KEYS.append("06_pusht/v338_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "PCD"):
        V338_KEYS.append("06_pusht/v338_%s_%s.json" % (_pool, _arm))
KEYS += V338_KEYS
# v3.39 CVR: seventeenth registered mechanism-test class (all evidence retained)
V339_KEYS = [
    "06_pusht/v339_cvr_preregistration.json",
    "06_pusht/v339_runner_derivation.json",
    "06_pusht/v339_cal_off110.json",
    "06_pusht/v339_cal_cvroff.json",
    "06_pusht/v339_cal_low.json",
    "06_pusht/v339_cal_mid.json",
    "06_pusht/v339_cal_high.json",
    "06_pusht/v339_bit_identity.json",
    "06_pusht/v339_activation.json",
    "06_pusht/v339_dev_selection.json",
    "06_pusht/v339_selected_arm.txt",
    "06_pusht/v339_stage2_gate.json",
    "06_pusht/v339_cvr_verdict.json",
    "06_pusht/v339_audit.json",
    # NOTE: v339_final_gate.json is deliberately NOT a hard key.  It is
    # written by 291, which itself needs the archive manifest + tgz to
    # exist.  Making it a key would create a circular dependency and make
    # archive #1 impossible.  It is still packed by the 06_pusht/*.json
    # glob on the archive #2 rebuild, exactly as in v3.38 (274).
    "05_report/fig_v3_v339_cvr.png",
    "05_report/ppt_cvr.png",
    "scripts/283_pusht_cvr.py",
    "scripts/285b_v339_stage2_gate.py",
    "scripts/run_v339_cal.sh",
    "scripts/run_v339_dev.sh",
    "scripts/run_v339_blind.sh",
    "scripts/run_v339_finish.sh",
    "logs/v339_finish_done.txt",
    "logs/v339_cal_done.txt",
    "logs/v339_dev_done.txt",
    "logs/v339_blind_start.txt",
    "logs/v339_blind_run.log",
    "logs/v339_blind_done.txt",
]
for _i in range(280, 293):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V339_KEYS:
            V339_KEYS.append(_f)
for _pool in ("D1", "D2"):
    for _arm in ("OFF_110", "CVR_LOW", "CVR_MID", "CVR_HIGH"):
        V339_KEYS.append("06_pusht/v339_%s_%s.json" % (_pool, _arm))
for _pool in ("B1", "B2"):
    for _arm in ("OFF_110", "CVR"):
        V339_KEYS.append("06_pusht/v339_%s_%s.json" % (_pool, _arm))
KEYS += V339_KEYS
# v3.40 OBJ: ZERO-episode external-evidence refutation (no CAL/DEV/blind)
V340_KEYS = [
    "06_pusht/v340_objective_gap_diagnosis.json",
    "06_pusht/v340_failure_topology.json",
    "06_pusht/v340_audit.json",
    "05_report/fig_v3_v340_objective.png",
    "05_report/ppt_v340.png",
]
for _i in range(293, 300):
    _g = sorted(glob.glob("scripts/%d_*.py" % _i) +
                glob.glob("scripts/%db_*.py" % _i))
    for _f in _g:
        if _f not in V340_KEYS:
            V340_KEYS.append(_f)
KEYS += V340_KEYS
# v3.41 CHUNK + v3.42 RAP: ZERO-episode refutations (no CAL/DEV/blind)
V341_KEYS = [
    "06_pusht/v341_orthogonality_certificate.json",
    "06_pusht/v341_chunk_gap_diagnosis.json",
    "06_pusht/v341_scale_mismatch.json",
    "05_report/fig_v3_v341_chunk.png",
    "05_report/ppt_v341.png",
]
for _i in range(300, 303):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V341_KEYS:
            V341_KEYS.append(_f)
KEYS += V341_KEYS

V342_KEYS = [
    "06_pusht/v342_horizon_novelty_certificate.json",
    "06_pusht/v342_pre_frozen_rule.json",
    "06_pusht/v342_reanchor_gate.json",
    "06_pusht/v342_audit.json",
    "05_report/fig_v3_v342_reanchor.png",
    "05_report/ppt_v342.png",
]
for _i in range(303, 311):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V342_KEYS:
            V342_KEYS.append(_f)
KEYS += V342_KEYS
# v3.43 piBMA: REAL paired CAL/DEV/blind episodes + one pre-registered test
V343_KEYS = [
    "05_report/fig_v3_v343_pbma.png",
    "05_report/fig_v3_v343_blind.png",
    "05_report/ppt_v343a.png",
    "05_report/ppt_v343b.png",
]
for _f in sorted(glob.glob("06_pusht/v343_*.json")):
    if _f not in V343_KEYS:
        V343_KEYS.append(_f)
for _i in range(311, 324):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V343_KEYS:
            V343_KEYS.append(_f)
for _f in sorted(glob.glob("scripts/*v343*")):
    if _f not in V343_KEYS:
        V343_KEYS.append(_f)
KEYS += V343_KEYS

# v3.44 TDB: REAL paired CAL/DEV/blind episodes + one pre-registered test
V344_KEYS = [
    "05_report/fig_v3_v344_tdb.png",
    "05_report/fig_v3_v344_blind.png",
    "05_report/ppt_v344a.png",
    "05_report/ppt_v344b.png",
    "06_pusht/v344_boot_demos.hdf5",
    "06_pusht/v344_boot_geom.npz",
    "06_pusht/v344_teacher_demos.hdf5",
    "06_pusht/v344_teacher_geom.npz",
]
for _f in sorted(glob.glob("06_pusht/v344_*.json")):
    if _f not in V344_KEYS:
        V344_KEYS.append(_f)
for _i in range(324, 337):
    for _f in sorted(glob.glob("scripts/%d_*.py" % _i)):
        if _f not in V344_KEYS:
            V344_KEYS.append(_f)
# 325b / 326b / 337 / 338 are v3.44 scripts NOT matched by %d_*.py above;
# the scripts/*v344* glob covers them (incl. 337_v344_gate_correction.py).
for _f in sorted(glob.glob("scripts/*v344*")):
    if _f not in V344_KEYS:
        V344_KEYS.append(_f)
KEYS += V344_KEYS

# v3.45 ORB: ONE online retrieval-neighbour change + ONE pre-registered test
# PATS is deliberately NOT edited here: the 339 hdf5 exact-path fix already
# present on this file is left byte-for-byte intact (no re-patch, no glob).
# v3.45 logs are packed by appending to `files`, NOT as hard-required keys.
# The 353 gate-check correction + rev0 gate are explicit keys below; they are
# ALSO covered by the 06_pusht/v345_*.json glob, and 353_v345_gate_correction
# .py by the scripts/35*_v345*.py glob (the `if _f not in V345_KEYS` guard
# keeps it de-duplicated).  v345_final_gate.json is NEVER a hard key.
V345_KEYS = [
    "05_report/fig_v3_v345_orb.png",
    "05_report/fig_v3_v345_blind.png",
    "05_report/ppt_v345a.png",
    "05_report/ppt_v345b.png",
    "scripts/350_pusht_orb.py",
    "scripts/353_v345_gate_correction.py",
    "06_pusht/v345_gate_check_correction.json",
    "06_pusht/v345_stage2_gate_rev0_superseded.json",
]
for _pat in ("06_pusht/v345_*.json",
             "05_report/*v345*",
             "scripts/34*_v345*.py",
             "scripts/35*_v345*.py",
             "scripts/run_v345_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 352 writes v345_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v345_final_gate.json"):
            continue
        if _f not in V345_KEYS:
            V345_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v345_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V345_KEYS

# v3.46 TBF: ONE bearing-variable change (point state -> cross-frame belief)
#           + ONE pre-registered blind test.  PATS is deliberately NOT edited
#           here: the 339 hdf5 exact-path fix already present is left intact
#           (no re-patch, no "*.hdf5" glob).  v3.46 logs are packed by the
#           existing `files.append(glob(...))` idiom, NOT as hard keys.
# 371/372 (audit / final gate) and their certificates are covered by the
# scripts/37*_v346*.py and 06_pusht/v346_*.json globs.  v346_final_gate.json
# is NEVER a hard key (372 writes it after archive #1; circular dependency).
V346_KEYS = [
    # 4 new 300 DPI figures (367, run before this script in the chain)
    "05_report/fig_v3_v346_tbf.png",
    "05_report/fig_v3_v346_blind.png",
    "05_report/ppt_v346a.png",
    "05_report/ppt_v346b.png",
    # derived runner (ON --tbf, OFF bit-identical to frozen 110)
    "scripts/370_pusht_tbf.py",
    # 360-369 v3.46 scripts (363/364/365/366 explicitly required)
    "scripts/360_v346_diagnosis.py",
    "scripts/361_v346_spec.py",
    "scripts/362_v346_make_runner.py",
    "scripts/363_v346_probe.py",
    "scripts/364_v346_dev_descriptive.py",
    "scripts/365_v346_stage2_gate.py",
    "scripts/366_v346_verdict.py",
    "scripts/367_v346_figure.py",
    "scripts/368_v346_finalize.py",
    "scripts/369_v346_archive.py",
    # v3.46 certificates present before archive #1 (audit/final_gate are
    # produced later and are covered by the glob, never hard-listed)
    "06_pusht/v346_bearing_diagnosis.json",
    "06_pusht/v346_tbf_novelty_certificate.json",
    "06_pusht/v346_tbf_preregistration.json",
    "06_pusht/v346_runner_derivation.json",
    "06_pusht/v346_probe_verdict.json",
    "06_pusht/v346_bit_identity_check.json",
    "06_pusht/v346_dev_descriptive.json",
    "06_pusht/v346_stage2_gate.json",
    "06_pusht/v346_verdict.json",
]
for _pat in ("06_pusht/v346_*.json",
             "05_report/*v346*",
             "scripts/36*_v346*.py",
             "scripts/37*_v346*.py",
             "scripts/370_pusht_tbf.py",
             "scripts/run_v346_*.sh",
             "scripts/prep_v346_local.py",
             "scripts/build_deck_v346.py",
             "scripts/finish_v346_all.py"):
    for _f in sorted(glob.glob(_pat)):
        # 372 writes v346_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v346_final_gate.json"):
            continue
        if _f not in V346_KEYS:
            V346_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v346_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V346_KEYS

# v3.47 CEP: ONE training-side cross-episode prior change (uniform restart
#           -> fixed TRAIN-derived a0) + ONE pre-registered blind test + a
#           five-round same-protocol meta-analysis.  PATS is deliberately
#           NOT edited here: the 339 hdf5 exact-path fix already present is
#           left intact (no re-patch, no "*.hdf5" glob).  v3.47 logs are
#           packed by the existing `files.append(glob(...))` idiom, NOT as
#           hard keys.  392/393 (audit / final gate) and their certificates
#           are covered by the scripts/39*_v347*.py and 06_pusht/v347_*.json
#           globs.  v347_final_gate.json is NEVER a hard key (393 writes it
#           after archive #1; circular dependency).
V347_KEYS = [
    # 4 new 300 DPI figures (386, run before this script in the chain)
    "05_report/fig_v3_v347_cep.png",
    "05_report/fig_v3_v347_meta.png",
    "05_report/ppt_v347a.png",
    "05_report/ppt_v347b.png",
    # derived runner (ON --cep, OFF bit-identical to frozen 110)
    "scripts/380_pusht_cep.py",
    # 375-385 v3.47 producer scripts (379 = pre-blind forecast) + 386/387/388
    "scripts/375_v347_diagnosis.py",
    "scripts/376_v347_spec.py",
    "scripts/377_v347_make_runner.py",
    "scripts/378_v347_meta.py",
    "scripts/379_v347_train_prediction.py",  # PRE-BLIND forecast, explicit key
    "scripts/381_v347_fit_prior.py",
    "scripts/382_v347_probe.py",
    "scripts/383_v347_dev_descriptive.py",
    "scripts/384_v347_stage2_gate.py",
    "scripts/385_v347_verdict.py",
    "scripts/386_v347_figure.py",
    "scripts/387_v347_finalize.py",
    "scripts/388_v347_archive.py",
    "scripts/build_deck_v347.py",
    "scripts/prep_v347_local.py",
    "scripts/finish_v347_all.py",
    # v3.47 certificates present before archive #1 (audit/final_gate are
    # produced later and are covered by the glob, never hard-listed)
    "06_pusht/v347_bearing_diagnosis.json",
    "06_pusht/v347_cep_novelty_certificate.json",
    "06_pusht/v347_cep_preregistration.json",
    "06_pusht/v347_runner_derivation.json",
    "06_pusht/v347_meta_history.json",
    "06_pusht/v347_meta_final.json",
    "06_pusht/v347_train_prediction.json",  # 379 pre-blind forecast, explicit
    "06_pusht/v347_cep_prior.json",
    "06_pusht/v347_probe_verdict.json",
    "06_pusht/v347_bit_identity_check.json",
    "06_pusht/v347_dev_descriptive.json",
    "06_pusht/v347_stage2_gate.json",
    "06_pusht/v347_verdict.json",
]
for _pat in ("06_pusht/v347_*.json",
             "05_report/*v347*",
             "scripts/*_v347*.py",
             "scripts/380_pusht_cep.py",
             "scripts/build_deck_v347.py",
             "scripts/prep_v347_local.py",
             "scripts/finish_v347_all.py",
             "scripts/run_v347_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 393 writes v347_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v347_final_gate.json"):
            continue
        if _f not in V347_KEYS:
            V347_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v347_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V347_KEYS

# v3.48 CLC: literature-driven EXECUTION-segment bearing shift (open-loop
#           action queue -> observation-feedback residual) + ONE
#           pre-registered blind test + a six-round same-protocol
#           meta-analysis.  The 63-page deck is unchanged; no 65-page claim.
#           PATS is deliberately NOT edited: the 339 hdf5 exact-path fix is
#           asserted present and is NOT re-applied as a glob.  416 (final
#           gate) writes its certificate AFTER archive #1, so
#           v348_final_gate.json is NEVER a hard key (circular dependency).
V348_KEYS = [
    # 4 new 300 DPI figures (413, run before this script in the chain)
    "05_report/fig_v3_v348_clc.png",
    "05_report/fig_v3_v348_meta.png",
    "05_report/ppt_v348a.png",
    "05_report/ppt_v348b.png",
    # derived runner (ON --clc, OFF bit-identical to frozen 110)
    "scripts/404_pusht_clc.py",
    # 400-417 v3.48 producer scripts (408 = pre-blind prediction, explicit)
    "scripts/400_v348_literature_certificate.py",
    "scripts/401_v348_bearing_diagnosis.py",
    "scripts/402_v348_spec.py",
    "scripts/403_v348_make_runner.py",
    "scripts/406_v348_probe.py",
    "scripts/407_v348_stage2_gate.py",
    "scripts/408_v348_prediction.py",  # PRE-BLIND forecast, explicit key
    "scripts/409_v348_meta.py",
    "scripts/410_v348_dev_descriptive.py",
    "scripts/411_v348_verdict.py",
    "scripts/412_v348_gate_correction.py",
    "scripts/413_v348_figure.py",
    "scripts/414_v348_finalize.py",
    "scripts/415_v348_audit.py",
    "scripts/416_v348_final_gate.py",
    "scripts/417_v348_archive.py",
    "scripts/418_v348_finalize_correction.py",
    "scripts/prep_v348_local.py",
    # v3.48 certificates present before archive #1
    "06_pusht/v348_literature_certificate.json",
    "06_pusht/v348_bearing_diagnosis.json",
    "06_pusht/v348_clc_novelty_certificate.json",
    "06_pusht/v348_clc_preregistration.json",
    "06_pusht/v348_runner_derivation.json",
    "06_pusht/v348_probe_verdict.json",
    "06_pusht/v348_bit_identity_check.json",
    "06_pusht/v348_stage2_gate.json",
    "06_pusht/v348_stage2_gate_rev0.json",
    "06_pusht/v348_gate_correction.json",
    "06_pusht/v348_prediction.json",  # 408 pre-blind forecast, explicit
    "06_pusht/v348_meta_history.json",
    "06_pusht/v348_dev_descriptive.json",
    "06_pusht/v348_verdict.json",
    "06_pusht/v348_meta_final.json",
    "06_pusht/v348_audit.json",
    "06_pusht/v348_finalize_incident.json",
]
for _pat in ("06_pusht/v348_*.json",
             "05_report/*v348*",
             "scripts/*_v348*.py",
             "scripts/404_pusht_clc.py",
             "scripts/prep_v348_local.py",
             "scripts/run_v348_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 416 writes v348_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v348_final_gate.json"):
            continue
        if _f not in V348_KEYS:
            V348_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v348_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V348_KEYS

# v3.49 IBC: FIRST pre-registered mechanism-ATTRIBUTION experiment.
#           Second external literature survey (15 sources), third bearing
#           surface INTERVENTION_SELECTIVITY, ONE all-new-seed blind test
#           and a SEVEN-round same-protocol meta-analysis.  The 63-page
#           deck is unchanged; no 65-page or 67-page claim.
#           PATS is deliberately NOT edited: the 339 hdf5 exact-path fix
#           is asserted present and is NOT re-applied as a glob.
#           443 (final gate) writes its certificate AFTER archive #1, so
#           v349_final_gate.json is NEVER a hard key (circular dependency).
V349_KEYS = [
    # 4 new 300 DPI figures (440)
    "05_report/fig_v3_v349_ibc.png",
    "05_report/fig_v3_v349_meta.png",
    "05_report/ppt_v349a.png",
    "05_report/ppt_v349b.png",
    # derived runner (ON --ibc, OFF bit-identical to frozen 110)
    "scripts/434_pusht_ibc.py",
    # 430-444 v3.49 producer scripts
    "scripts/430_v349_literature_certificate.py",
    "scripts/431_v349_bearing_diagnosis.py",
    "scripts/432_v349_spec.py",
    "scripts/433_v349_make_runner.py",
    "scripts/435_v349_probe.py",
    "scripts/436_v349_pre_blind.py",  # PRE-BLIND gate/prediction/meta/marker
    "scripts/437_v349_meta.py",
    "scripts/438_v349_verdict.py",
    "scripts/439_v349_dev_descriptive.py",
    "scripts/440_v349_figure.py",
    "scripts/441_v349_finalize.py",
    "scripts/442_v349_audit.py",
    "scripts/443_v349_final_gate.py",
    "scripts/444_v349_archive.py",
    "scripts/prep_v349_local.py",
    "scripts/finish_v349_all.py",
    # v3.49 certificates present before archive #1
    "06_pusht/v349_literature_certificate.json",
    "06_pusht/v349_bearing_diagnosis.json",
    "06_pusht/v349_orthogonality_certificate.json",
    "06_pusht/v349_ibc_preregistration.json",
    "06_pusht/v349_runner_derivation.json",
    "06_pusht/v349_probe_verdict.json",
    "06_pusht/v349_bit_identity_check.json",
    "06_pusht/v349_stage2_gate.json",
    "06_pusht/v349_prediction.json",
    "06_pusht/v349_meta_history.json",
    "06_pusht/v349_blind_started.json",
    "06_pusht/v349_dev_descriptive.json",
    "06_pusht/v349_verdict.json",
    "06_pusht/v349_meta_final.json",
    "06_pusht/v349_finalize.json",
    "06_pusht/v349_audit.json",
]
for _pat in ("06_pusht/v349_*.json",
             "05_report/*v349*",
             "scripts/*_v349*.py",
             "scripts/434_pusht_ibc.py",
             "scripts/prep_v349_local.py",
             "scripts/finish_v349_all.py",
             "scripts/run_v349_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 443 writes v349_final_gate.json AFTER archive #1.  The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2.  Never a hard key.
        if _f.endswith("v349_final_gate.json"):
            continue
        if _f not in V349_KEYS:
            V349_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v349_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V349_KEYS

# v3.50 TCA: FIRST round grounded in REAL downloaded GitHub source code.
#           Fourth bearing surface TEMPORAL_COMPOSITION, ONE all-new-seed
#           blind test, EIGHT-round same-protocol meta-analysis. The 63-page
#           deck is unchanged; no 65-page or 67-page claim. 463 (final gate)
#           writes its certificate AFTER archive #1, so v350_final_gate.json
#           is NEVER a hard key (circular dependency).
V350_KEYS = [
    # 4 new 300 DPI figures (460)
    "05_report/fig_v3_v350_tca.png",
    "05_report/fig_v3_v350_meta.png",
    "05_report/ppt_v350a.png",
    "05_report/ppt_v350b.png",
    # derived runner (ON --tca, OFF bit-identical to frozen 110)
    "scripts/454_pusht_tca.py",
    # 450-464 v3.50 producer scripts + shells
    "scripts/450_v350_external_sources.py",
    "scripts/452_v350_spec.py",
    "scripts/453_v350_make_runner.py",
    "scripts/455_v350_probe.py",
    "scripts/456_v350_pre_blind.py",
    "scripts/457_v350_meta.py",
    "scripts/458_v350_verdict.py",
    "scripts/459_v350_dev_descriptive.py",
    "scripts/460_v350_figure.py",
    "scripts/461_v350_finalize.py",
    "scripts/462_v350_audit.py",
    "scripts/463_v350_final_gate.py",
    "scripts/464_v350_archive.py",
    "scripts/465_v350_preverdict_fix.py",
    "scripts/466_v350_postverdict_figure_fix.py",
    "scripts/467_v350_closure_structural_fix.py",
    "scripts/prep_v350_local.py",
    "scripts/finish_v350_all.py",
    # v3.50 certificates present before archive #1
    "06_pusht/v350_external_sources_manifest.json",
    "06_pusht/v350_external_sources_certificate.json",
    "06_pusht/v350_bearing_diagnosis.json",
    "06_pusht/v350_orthogonality_certificate.json",
    "06_pusht/v350_tca_preregistration.json",
    "06_pusht/v350_runner_derivation.json",
    "06_pusht/v350_preverdict_fix_incident.json",
    "06_pusht/v350_probe_verdict.json",
    "06_pusht/v350_bit_identity_check.json",
    "06_pusht/v350_stage2_gate.json",
    "06_pusht/v350_prediction.json",
    "06_pusht/v350_meta_history.json",
    "06_pusht/v350_blind_started.json",
    "06_pusht/v350_dev_descriptive.json",
    "06_pusht/v350_verdict.json",
    "06_pusht/v350_meta_final.json",
    "06_pusht/v350_finalize.json",
    "06_pusht/v350_audit.json",
    "06_pusht/v350_postverdict_figure_fix.json",
    "06_pusht/v350_closure_structural_fix.json",
]
for _pat in ("06_pusht/v350_*.json",
             "05_report/*v350*",
             "scripts/*_v350*.py",
             "scripts/454_pusht_tca.py",
             "scripts/prep_v350_local.py",
             "scripts/finish_v350_all.py",
             "scripts/run_v350_*.sh"):
    for _f in sorted(glob.glob(_pat)):
        # 463 writes v350_final_gate.json AFTER archive #1. The PATS
        # "06_pusht/*.json" glob packs it on rebuild #2. Never a hard key.
        if _f.endswith("v350_final_gate.json"):
            continue
        if _f not in V350_KEYS:
            V350_KEYS.append(_f)
for _f in sorted(glob.glob("logs/v350_*")):
    if os.path.isfile(_f) and _f not in files:
        files.append(_f)
KEYS += V350_KEYS

# every v3.22 probe / smoke JSON (all six negative arms retained)
for n in ["OFF", "SOFT", "GOAL", "SOFT_GOAL", "SOFT_B3",
          "GOAL_B3", "MACRO_SOFT"]:
    KEYS.append("06_pusht/v322_probe_%s.json" % n)
for n in ["OFF", "MACRO", "ALL"]:
    KEYS.append("06_pusht/v322_smoke_%s.json" % n)

missing = [k for k in KEYS if k not in files]
for k in missing:
    print("  MISSING", k)
assert not missing, "archive incomplete: %d missing" % len(missing)

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# The manifest is written BEFORE the tarball and packed into it, so the
# local side can verify every archived byte against remote-side hashes.
out = "pj7_v321_final.tgz"
manifest = {f: md5(f) for f in files}
mpath = MPATH
with open(mpath, "w", encoding="utf-8") as fh:
    json.dump(dict(archive=out, n_tracked_files=len(files),
                   files_md5=manifest), fh, ensure_ascii=False, indent=1)
packed = sorted(set(files + [mpath]))
with tarfile.open(out, "w:gz") as t:
    for f in packed:
        t.add(f)
print("entries", len(packed), "size", os.path.getsize(out))
print("key_missing_total", len(missing))
print("scripts", len([f for f in packed if f.startswith("scripts/")]))
print("figs", len([f for f in packed if f.startswith("05_report/fig_v3_")
                   and f.endswith(".png")]))
print("v321_json", len([f for f in packed
                        if f.startswith("06_pusht/v321_")
                        and f.endswith(".json")]))
print("v322_json", len([f for f in packed
                        if f.startswith("06_pusht/v322_")
                        and f.endswith(".json")]))
print("pptx", [f for f in packed if f.endswith(".pptx")])
print("manifest", mpath, len(manifest), "tracked files")
print("archive", out)
