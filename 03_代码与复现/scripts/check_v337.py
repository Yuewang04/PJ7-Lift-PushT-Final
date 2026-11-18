#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chunked, retrying lint + screenshot + footer check for the 48-page deck.

Usage: python check_v337.py LO HI [--shots]
"""
import io
import os
import re
import subprocess
import sys
import zipfile

from PIL import Image

PRE = r"D:/机器学习/pj7_remote/PJ7_v3_Pre"
PPT = r"D:/机器学习/pj7_remote/results/PJ7_v3_Pre_CAC.pptx"
SHOTS = r"D:/机器学习/pj7_remote/results/_v337_shots"
N = 48
os.makedirs(SHOTS, exist_ok=True)


def call(args, timeout=75):
    try:
        r = subprocess.run(args, cwd=PRE, capture_output=True, text=True,
                           timeout=timeout, shell=(os.name == "nt"))
        return (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"


def lint_page(i):
    args = ["slidep", "lint", PPT,
            "--dsl-file", os.path.join("slides", "%02d.slide" % i),
            "--page-index", str(i - 1)]
    raw = call(args)
    if raw == "TIMEOUT":
        raw = call(args, timeout=110)
    good = ('"ok":true' in raw and '"diagnostics":[]' in raw)
    return good, (raw.strip().splitlines()[-1] if raw.strip() else "empty")


def main():
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    bad = []
    for i in range(lo, hi + 1):
        good, last = lint_page(i)
        if not good:
            bad.append((i, last[:110]))
        print("lint", "%02d" % i, "OK" if good else "BAD",
              last[:70] if not good else "", flush=True)
    print("LINT_BAD", len(bad), "/", hi - lo + 1, bad, flush=True)

    if "--shots" in sys.argv:
        for i in (46, 47, 48):
            out = os.path.join(SHOTS, "p%d.png" % i)
            raw = call(["slidep", "screenshot", PPT,
                        "--page-index", str(i - 1), "--out", out],
                       timeout=110)
            print("shot", i, "OK" if "TIMEOUT" not in raw else "TIMEOUT",
                  out, flush=True)
        with zipfile.ZipFile(PPT) as z:
            names = z.namelist()
            slides = [n for n in names
                      if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
            stale, allnum = [], []
            for n in slides:
                for raw in re.findall(r"<a:t>(.*?)</a:t>",
                                      z.read(n).decode("utf-8", "ignore"),
                                      re.S):
                    x = raw.strip()
                    if not re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                        continue
                    denom = int(x.split("/")[-1].strip())
                    allnum.append(x)
                    if denom >= 30 and denom != N:
                        stale.append((n, x))
            print("slides", len(slides), "footer texts", len(allnum),
                  "stale", stale[:8], "count", len(stale), flush=True)
            print("all /%d: %s" %
                  (N, all(x.endswith("/ %d" % N) for x in allnum)),
                  flush=True)
            # R23.16b: catch the .svg fallback that made v3.36 a false pass.
            svg = []
            for rn in names:
                if not re.fullmatch(
                        r"ppt/slides/_rels/slide\d+\.xml\.rels", rn):
                    continue
                for tgt in re.findall(
                        r'Target="([^"]+)"',
                        z.read(rn).decode("utf-8", "ignore")):
                    if "media/" in tgt and tgt.lower().endswith(".svg"):
                        svg.append((rn, tgt))
            print("SVG placeholders", svg[:4], "count", len(svg), flush=True)
            for pg in (46, 47):
                rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
                refs = []
                if rel in names:
                    refs = [x for x in re.findall(
                        r'Target="([^"]+)"',
                        z.read(rel).decode("utf-8", "ignore"))
                        if "media/" in x]
                print("slide%d image refs" % pg, refs, flush=True)
                if refs and refs[0].lower().endswith(".png"):
                    m = "ppt/slides/" + refs[0]
                    if m in names:
                        im = Image.open(io.BytesIO(z.read(m)))
                        print("slide%d png" % pg, im.size,
                              im.info.get("dpi"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
