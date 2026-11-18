#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.39 artefacts into the flat local mirror for the 50-page deck.

Downloads ONLY the v3.39 evidence family from the remote (zero policy
episodes), flattens it into results/, and makes ppt_cvr.png available in
BOTH asset directories that slidep resolves.  Nothing else is touched.
"""
import os
import shutil
import subprocess
import tarfile

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v339", "dl")
TGZ = os.path.join(DL, "v339.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v339_* "
    "05_report/ppt_cvr.png 05_report/fig_v3_v339_cvr.png "
    "logs/v339_* "
    "scripts/283_pusht_cvr.py "
    "scripts/28[0-9]*_v339*.py scripts/29[0-9]*_v339*.py "
    "scripts/run_v339_*.sh"
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.39 evidence ...", flush=True)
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
            if f == "v339.tgz":
                continue
            s = os.path.join(dp, f)
            shutil.copy2(s, os.path.join(RES, f))
            n += 1
            if os.path.relpath(s, DL).replace("\\", "/").startswith(
                    "scripts/"):
                shutil.copy2(s, os.path.join(ROOT, "scripts", f))
    print("flattened", n, "files into results/", flush=True)

    png = os.path.join(RES, "ppt_cvr.png")
    assert os.path.isfile(png), "ppt_cvr.png missing after flatten"
    for d in (os.path.join(RES, "assets"),
              os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
        os.makedirs(d, exist_ok=True)
        shutil.copy2(png, os.path.join(d, "ppt_cvr.png"))
        print("asset ->", d, flush=True)

    from PIL import Image
    im = Image.open(png)
    print("ppt_cvr.png", im.size, im.info.get("dpi"), flush=True)
    for f in ("v339_cvr_verdict.json", "v339_dev_selection.json",
              "v339_stage2_gate.json", "v339_activation.json",
              "v339_bit_identity.json", "v339_runner_derivation.json",
              "v339_cvr_preregistration.json",
              "fig_v3_v339_cvr.png"):
        assert os.path.isfile(os.path.join(RES, f)), "missing " + f
    print("PREP V339 LOCAL OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
