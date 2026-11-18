#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.45 ORB evidence into the flat local mirror."""
import os
import shutil
import subprocess
import tarfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v345", "dl")
TGZ = os.path.join(DL, "v345.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v345_* "
    "05_report/fig_v3_v345_orb.png 05_report/fig_v3_v345_blind.png "
    "05_report/ppt_v345a.png 05_report/ppt_v345b.png "
    "scripts/34*_v345*.py scripts/35*_v345*.py "
    "scripts/350_pusht_orb.py scripts/run_v345_*.sh "
    "scripts/prep_v345_local.py scripts/build_deck_v345.py "
    "scripts/finish_v345_all.py"
)

# REAL v3.45 certificates present on the remote at prep time.  v3.44's
# boot/teacher offline assets, asset_generation_incident and
# gate_check_correction certificates do NOT exist in v3.45.  audit /
# final_gate are produced LATER in the finish chain and are intentionally
# absent here.
CERTS = (
    "v345_orb_preregistration.json",
    "v345_orb_novelty_certificate.json",
    "v345_runner_derivation.json",
    "v345_runner_derivation_rev0_superseded.json",
    "v345_probe_stat_incident.json",
    "v345_bit_identity_check.json",
    "v345_dev_descriptive.json",
    "v345_stage2_gate.json",
    "v345_verdict.json",
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.45 evidence ...", flush=True)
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
            if f == "v345.tgz":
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
    for png in ("fig_v3_v345_orb.png", "fig_v3_v345_blind.png",
                "ppt_v345a.png", "ppt_v345b.png"):
        p = os.path.join(RES, png)
        assert os.path.isfile(p), png + " missing after flatten"
        im = Image.open(p)
        print(png, im.size, im.info.get("dpi"), flush=True)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5

    # the two slide images are also mirrored into the deck assets dirs
    for png in ("ppt_v345a.png", "ppt_v345b.png"):
        p = os.path.join(RES, png)
        for d in (os.path.join(RES, "assets"),
                  os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
            os.makedirs(d, exist_ok=True)
            shutil.copy2(p, os.path.join(d, png))

    for f in CERTS:
        assert os.path.isfile(os.path.join(RES, f)), f + " missing"
    print("PREP V345 OK")


if __name__ == "__main__":
    main()
