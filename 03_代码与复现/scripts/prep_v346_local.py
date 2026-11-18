#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.46 TBF evidence into the flat local mirror.

REMOTE_GLOB covers 06_pusht/v346_* (all certificates + 10 paired result
files + 3 PROBE files), the 4 new 300 DPI figures, the 36*_v346*.py scripts
(360-369), scripts/370_pusht_tbf.py, run_v346_*.sh and the three local
builders.  Audit / final_gate certificates are produced LATER in the finish
chain and are intentionally absent here.
"""
import os
import shutil
import subprocess
import tarfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v346", "dl")
TGZ = os.path.join(DL, "v346.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v346_* "
    "05_report/fig_v3_v346_tbf.png 05_report/fig_v3_v346_blind.png "
    "05_report/ppt_v346a.png 05_report/ppt_v346b.png "
    "scripts/36*_v346*.py scripts/370_pusht_tbf.py "
    "scripts/run_v346_*.sh "
    "scripts/prep_v346_local.py scripts/build_deck_v346.py "
    "scripts/finish_v346_all.py"
)

# REAL v3.46 certificates present on the remote at prep time.  The audit /
# final_gate certificates (371/372) are produced LATER in the finish chain
# and are intentionally absent here.
CERTS = (
    "v346_bearing_diagnosis.json",
    "v346_tbf_novelty_certificate.json",
    "v346_tbf_preregistration.json",
    "v346_runner_derivation.json",
    "v346_probe_verdict.json",
    "v346_bit_identity_check.json",
    "v346_dev_descriptive.json",
    "v346_stage2_gate.json",
    "v346_verdict.json",
)

# 10 paired result files (5 pools x OFF/ON), each 40 rows.
PAIRED = tuple(
    "v346_%s_%s.json" % (pool, arm)
    for pool in ("cal", "D1", "D2", "B1", "B2")
    for arm in ("OFF", "ON")
)

# PROBE technical-smoke inputs (NOT effect seeds).
PROBE_FILES = (
    "v346_probe_frozen.json",
    "v346_probe_off.json",
    "v346_probe_on.json",
)

FIGURES = (
    "fig_v3_v346_tbf.png",
    "fig_v3_v346_blind.png",
    "ppt_v346a.png",
    "ppt_v346b.png",
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.46 evidence ...", flush=True)
    with open(TGZ, "wb") as fo:
        r = subprocess.run(cmd, shell=True, stdout=fo,
                           stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise SystemExit("remote tar failed: " +
                         r.stderr.decode("utf-8", "ignore")[-800:])
    print("downloaded", os.path.getsize(TGZ), "bytes", flush=True)

    with tarfile.open(TGZ, "r:gz") as t:
        t.extractall(DL)

    n = 0
    for dp, _dn, fn in os.walk(DL):
        for f in sorted(fn):
            if f == "v346.tgz":
                continue
            s = os.path.join(dp, f)
            shutil.copy2(s, os.path.join(RES, f))
            n += 1
            rel = os.path.relpath(s, DL).replace("\\", "/")
            if rel.startswith("scripts/"):
                os.makedirs(os.path.join(ROOT, "scripts"), exist_ok=True)
                shutil.copy2(s, os.path.join(ROOT, "scripts", f))
    print("flattened", n, "files into results/", flush=True)

    # all four 300-DPI figures must be present at 300 DPI
    for png in FIGURES:
        p = os.path.join(RES, png)
        assert os.path.isfile(p), png + " missing after flatten"
        im = Image.open(p)
        print(png, im.size, im.info.get("dpi"), flush=True)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5

    # the two slide images are also mirrored into the deck assets dirs
    for png in ("ppt_v346a.png", "ppt_v346b.png"):
        p = os.path.join(RES, png)
        for d in (os.path.join(RES, "assets"),
                  os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
            os.makedirs(d, exist_ok=True)
            shutil.copy2(p, os.path.join(d, png))

    for f in CERTS + PAIRED + PROBE_FILES:
        assert os.path.isfile(os.path.join(RES, f)), f + " missing"
    print("PREP V346 OK (certs %d, paired %d, probe %d, figures 4)"
          % (len(CERTS), len(PAIRED), len(PROBE_FILES)))


if __name__ == "__main__":
    main()
