#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.41 / v3.42 zero-episode evidence into the flat local mirror.

Downloads ONLY the two refutation families, flattens into results/, and
makes ppt_v341.png / ppt_v342.png available in BOTH asset directories that
slidep resolves.  Nothing else is touched.
"""
import os
import shutil
import subprocess
import tarfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v342", "dl")
TGZ = os.path.join(DL, "v342.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v341_* 06_pusht/v342_* "
    "05_report/ppt_v341.png 05_report/ppt_v342.png "
    "05_report/fig_v3_v341_chunk.png 05_report/fig_v3_v342_reanchor.png "
    "scripts/30[0-2]*_v341*.py scripts/30[3-9]*_v342*.py"
)


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.41 / v3.42 evidence ...", flush=True)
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
            if f == "v342.tgz":
                continue
            s = os.path.join(dp, f)
            shutil.copy2(s, os.path.join(RES, f))
            n += 1
            if os.path.relpath(s, DL).replace("\\", "/").startswith(
                    "scripts/"):
                shutil.copy2(s, os.path.join(ROOT, "scripts", f))
    print("flattened", n, "files into results/", flush=True)

    for png in ("ppt_v341.png", "ppt_v342.png"):
        p = os.path.join(RES, png)
        assert os.path.isfile(p), png + " missing after flatten"
        for d in (os.path.join(RES, "assets"),
                  os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
            os.makedirs(d, exist_ok=True)
            shutil.copy2(p, os.path.join(d, png))
        im = Image.open(p)
        print(png, im.size, im.info.get("dpi"), flush=True)
        assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300.0) < 0.5

    for f in ("v341_orthogonality_certificate.json",
              "v341_chunk_gap_diagnosis.json",
              "v341_scale_mismatch.json",
              "v342_horizon_novelty_certificate.json",
              "v342_pre_frozen_rule.json",
              "v342_reanchor_gate.json",
              "fig_v3_v341_chunk.png",
              "fig_v3_v342_reanchor.png"):
        assert os.path.isfile(os.path.join(RES, f)), "missing " + f
    print("PREP V342 LOCAL OK", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
