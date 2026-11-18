#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.43 piBMA evidence into the flat local mirror."""
import os
import shutil
import subprocess
import tarfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v343", "dl")
TGZ = os.path.join(DL, "v343.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v343_* "
    "05_report/fig_v3_v343_pbma.png 05_report/fig_v3_v343_blind.png "
    "05_report/ppt_v343a.png 05_report/ppt_v343b.png "
    "scripts/31*_v343*.py scripts/32*_v343*.py "
    "scripts/314_pusht_pbma.py scripts/run_v343_*.sh "
    "scripts/prep_v343_local.py scripts/build_deck_v343.py "
    "scripts/finish_v343_all.py"
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.43 evidence ...", flush=True)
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
            if f == "v343.tgz":
                continue
            s = os.path.join(dp, f)
            shutil.copy2(s, os.path.join(RES, f))
            n += 1
            rel = os.path.relpath(s, DL).replace("\\", "/")
            if rel.startswith("scripts/"):
                os.makedirs(os.path.join(ROOT, "scripts"), exist_ok=True)
                shutil.copy2(s, os.path.join(ROOT, "scripts", f))
    print("flattened", n, "files into results/", flush=True)

    for png in ("ppt_v343a.png", "ppt_v343b.png"):
        p = os.path.join(RES, png)
        assert os.path.isfile(p), png + " missing after flatten"
        for d in (os.path.join(RES, "assets"),
                  os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
            os.makedirs(d, exist_ok=True)
            shutil.copy2(p, os.path.join(d, png))
        im = Image.open(p)
        print(png, im.size, im.info.get("dpi"), flush=True)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5

    for f in ("v343_pbma_preregistration.json",
              "v343_pbma_novelty_certificate.json",
              "v343_runner_derivation.json",
              "v343_bit_identity_check.json",
              "v343_dev_descriptive.json",
              "v343_stage2_gate.json",
              "v343_runtime_env_note.json",
              "v343_verdict.json"):
        assert os.path.isfile(os.path.join(RES, f)), f + " missing"
    print("PREP V343 OK")


if __name__ == "__main__":
    main()
