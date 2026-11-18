#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage v3.47 CEP evidence into the flat local mirror. ZERO episodes.

REMOTE_GLOB covers 06_pusht/v347_* (all certificates + 10 paired result
files + 3 PROBE files + 4 TRAIN shards), the 4 new 300 DPI figures, and the
v347-named scripts.  Audit / final-gate certificates (392/393) are produced
LATER in the finish chain and are intentionally absent here.

Assertions (all defensive, no effect claim):
  * >= 10 v347_*.json certificates, including the 10 named core certificates
  * 10 paired result files (CAL/D1/D2/B1/B2 x OFF/ON), each with 40 rows
  * 3 PROBE smoke files
  * 4 figures at 300 DPI
The two PPT images are mirrored into results/assets and PJ7_v3_Pre/assets.
"""
import glob
import json
import os
import shutil
import subprocess
import tarfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
DL = os.path.join(ROOT, "_work", "v347", "dl")
TGZ = os.path.join(DL, "v347.tgz")
KEY = r"C:/Users/22245/.ssh/id_ed25519_ubuntu"
REM = "hjadmin@100.103.100.58"
RR = "/personal/wy/13_PJ7_Lift_ACT"

REMOTE_GLOB = (
    "06_pusht/v347_* "
    "05_report/fig_v3_v347_cep.png 05_report/fig_v3_v347_meta.png "
    "05_report/ppt_v347a.png 05_report/ppt_v347b.png "
    "scripts/*v347*.py"
)

# REAL v3.47 core certificates present on the remote at prep time (produced
# by 375-385).  Audit / final_gate (392/393) are produced LATER and absent.
CERTS = (
    "v347_verdict.json",
    "v347_cep_prior.json",
    "v347_meta_final.json",
    "v347_probe_verdict.json",
    "v347_bearing_diagnosis.json",
    "v347_cep_novelty_certificate.json",
    "v347_cep_preregistration.json",
    "v347_runner_derivation.json",
    "v347_stage2_gate.json",
    "v347_train_prediction.json",   # 379 pre-blind falsifiable forecast
)

# 10 paired result files (5 pools x OFF/ON), each 40 rows.  NOTE: v3.47 uses
# an UPPERCASE "CAL" pool label (unlike v3.46's lowercase "cal").
PAIRED = tuple(
    "v347_%s_%s.json" % (pool, arm)
    for pool in ("CAL", "D1", "D2", "B1", "B2")
    for arm in ("OFF", "ON")
)

# PROBE technical-smoke inputs (NOT effect seeds).
PROBE_FILES = (
    "v347_probe_frozen.json",
    "v347_probe_off.json",
    "v347_probe_on.json",
)

FIGURES = (
    "fig_v3_v347_cep.png",
    "fig_v3_v347_meta.png",
    "ppt_v347a.png",
    "ppt_v347b.png",
)

ZERO_KEYS = ("episodes_run", "episodes_run_by_this_script",
             "effect_episodes_run")


def main():
    os.makedirs(DL, exist_ok=True)
    cmd = ('ssh -i "%s" -o StrictHostKeyChecking=no %s '
           '"cd %s && tar czf - %s"' % (KEY, REM, RR, REMOTE_GLOB))
    print("fetching v3.47 evidence ...", flush=True)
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
            if f == "v347.tgz":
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
    for png in ("ppt_v347a.png", "ppt_v347b.png"):
        p = os.path.join(RES, png)
        for d in (os.path.join(RES, "assets"),
                  os.path.join(ROOT, "PJ7_v3_Pre", "assets")):
            os.makedirs(d, exist_ok=True)
            shutil.copy2(p, os.path.join(d, png))

    # >= 10 v347_*.json certificates, including the 10 named core certs
    cert_json = [f for f in os.listdir(RES)
                 if f.startswith("v347_") and f.endswith(".json")]
    assert len(cert_json) >= 10, "v347 certificate count %d" % len(cert_json)
    for f in CERTS + PAIRED + PROBE_FILES:
        assert os.path.isfile(os.path.join(RES, f)), f + " missing"

    # 10 paired result files, EACH with exactly 40 rows
    for f in PAIRED:
        d = json.load(open(os.path.join(RES, f), encoding="utf-8"))
        rows = (d["rows"] if isinstance(d, dict) and "rows" in d
                else d if isinstance(d, list) else [])
        assert len(rows) == 40, (f, len(rows))
    print("paired result files %d x 40 rows OK" % len(PAIRED), flush=True)

    # every v3.47 JSON that declares a zero-episode field must declare 0
    for f in cert_json:
        d = json.load(open(os.path.join(RES, f), encoding="utf-8"))
        zk = [x for x in ZERO_KEYS if x in d]
        if zk:
            assert all(d[x] == 0 for x in zk), (f, "non-zero episode field")

    print("PREP V347 OK (cores %d, certs>=%d, paired %d x40, probe %d, "
          "figures 4)" % (len(CERTS), len(cert_json), len(PAIRED),
                          len(PROBE_FILES)))
    print("episodes_run_by_this_script: 0")


if __name__ == "__main__":
    main()
