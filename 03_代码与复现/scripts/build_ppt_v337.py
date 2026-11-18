#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the deck as 48 pages (47 = RPR, 48 = FINAL VERDICT)."""
import os
import re
import subprocess
import sys
import zipfile

PRE = r"D:/机器学习/pj7_remote/PJ7_v3_Pre"
PPT = r"D:/机器学习/pj7_remote/results/PJ7_v3_Pre_CAC.pptx"
N = 48


def run(args, timeout=180):
    r = subprocess.run(args, cwd=PRE, capture_output=True, text=True,
                       timeout=timeout, shell=(os.name == "nt"))
    tail = (r.stdout + r.stderr).strip().splitlines()
    ok = any('"ok":true' in x for x in tail) or r.returncode == 0
    return ok, (tail[-1] if tail else ""), (r.stdout + r.stderr)


def slide_count():
    with zipfile.ZipFile(PPT) as z:
        return len([n for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])


def main():
    n0 = slide_count()
    print("slides before", n0, flush=True)
    assert n0 in (47, 48), "unexpected deck size %d" % n0
    for i in range(1, N + 1):
        f = "%02d.slide" % i
        cmd = ["slidep", "upsert-dsl", PPT,
               "--dsl-file", os.path.join("slides", f)]
        if i <= n0:
            cmd += ["--page-index", str(i - 1)]
        ok, last, raw = run(cmd)
        print("upsert", f, "OK" if ok else "FAIL", last[:90], flush=True)
        if not ok:
            print(raw[-600:])
            return 1
    print("slides after", slide_count(), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
