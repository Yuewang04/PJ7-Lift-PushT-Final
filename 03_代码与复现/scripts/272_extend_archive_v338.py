#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""272 - Add v3.38 PCD evidence to the FINAL archive's hard-required keys.

Zero episodes.  Patches BOTH copies of make_v321_archive.py byte-identically.
Only ADDS keys / globs; removes nothing and relaxes nothing.
"""
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def T(p):
    return open(p, encoding="utf-8").read()


def W(p, t):
    with open(p, "w", encoding="utf-8") as f:
        f.write(t)


PATCH_ANCHOR = '    "06_pusht/v337_selected_arm.txt",\n'
PATCH_LOGS = '    "logs/v337_*.log", "logs/v337_*.txt",\n'
INSERT_BEFORE = "# every v3.22 probe / smoke JSON (all six negative arms retained)\n"

BLOCK = '''# v3.38 PCD: sixteenth registered mechanism-test class (all evidence retained)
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
'''


def main():
    paths = [os.path.join(ROOT, "make_v321_archive.py"),
             os.path.join(ROOT, "scripts", "make_v321_archive.py")]
    for p in paths:
        t = T(p)
        assert "V338_KEYS" not in t, "already patched: " + p
        assert t.count(PATCH_ANCHOR) == 2, p
        assert t.count(PATCH_LOGS) == 1, p
        assert t.count(INSERT_BEFORE) == 1, p
        t = t.replace(PATCH_ANCHOR,
                      PATCH_ANCHOR
                      + '    "06_pusht/v338_selected_arm.txt",\n', 1)
        t = t.replace(PATCH_LOGS,
                      PATCH_LOGS
                      + '    "logs/v338_*.log", "logs/v338_*.txt",\n', 1)
        t = t.replace(INSERT_BEFORE, BLOCK + INSERT_BEFORE, 1)
        W(p, t)
        print("patched", p, len(t.encode("utf-8")), "bytes")
    assert T(paths[0]) == T(paths[1]), "root/scripts copies diverged"
    print("root and scripts archive copies byte-identical")
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
