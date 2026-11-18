#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.40 artefacts into the flat local mirror for the 51-page deck.

Downloads ONLY the v3.40 zero-episode evidence family (zero policy
episodes), flattens it into results/, and makes ppt_v340.png available in
BOTH asset directories that slidep resolves.  Nothing else is touched.
"""
import os
import shutil
import subprocess
import tarfile

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v340", "dl")
TGZ = os.path.join(DL, "v340.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v340_* "
    "05_report/ppt_v340.png 05_report/fig_v3_v340_objective.png "
    "scripts/29[3-9]*_v340*.py scripts/29[3-9]b_v340*.py"
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.40 evidence ...", flush=True)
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
            if f == "v340.tgz":
                continue
            s = os.path.join(dp, f)
            shutil.copy2(s, os.path.join(RES, f))
            n += 1
            if os.path.relpath(s, DL).replace("\\", "/").startswith(
                    "scripts/"):
                shutil.copy2(s, os.path.join(ROOT, "scripts", f))
    print("flattened", n, "files into results/", flush=True)

    png = os.path.join(RES, "ppt_v340.png")
    assert os.path.isfile(png), "ppt_v340.png missing after flatten"
    for d in (os.path.join(RES, "assets"),
              os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
        os.makedirs(d, exist_ok=True)
        shutil.copy2(png, os.path.join(d, "ppt_v340.png"))
        print("asset ->", d, flush=True)

    from PIL import Image
    im = Image.open(png)
    print("ppt_v340.png", im.size, im.info.get("dpi"), flush=True)
    for f in ("v340_objective_gap_diagnosis.json",
              "v340_failure_topology.json",
              "fig_v3_v340_objective.png"):
        assert os.path.isfile(os.path.join(RES, f)), "missing " + f
    print("PREP V340 LOCAL OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
