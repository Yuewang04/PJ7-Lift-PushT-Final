#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1259 -- MACHINE RENDER CHECK of the M1 300 DPI figure.

IMPORTANT: this is a pixel/format check ONLY.
  this_is_NOT_a_human_visual_review = True
It CANNOT detect semantic overlap, mislabelled text, or aesthetic defects.
Those are recorded separately in m1_human_visual_review.json (1260), which
comes from actually LOOKING at the PNG.

ZERO episode, ZERO new statistic, ZERO p-value.
"""
import hashlib
import json
import os
import struct
from datetime import datetime, timezone

import numpy as np
from PIL import Image

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
FIG = os.path.join(ROOT, "results", "figures",
                   "fig_m1_identifiability_landscape.png")
M1 = os.path.join(ROOT, "results", "identifiability_m1")
CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "passed": bool(cond), "detail": str(detail)})


def png_phys(path):
    d = open(path, "rb").read()
    off = 8
    while off + 12 <= len(d):
        ln = struct.unpack(">I", d[off:off + 4])[0]
        typ = d[off + 4:off + 8]
        if typ == b"pHYs":
            px, py, unit = struct.unpack(">IIB", d[off + 8:off + 17])
            return px * 0.0254, py * 0.0254, unit
        off += 12 + ln
    return None


raw = open(FIG, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
im = Image.open(FIG).convert("RGB")
a = np.asarray(im)
h, w = a.shape[:2]
nonwhite = np.any(a < 245, axis=2)
ink = np.any(a < 200, axis=2)
dark = np.all(a < 120, axis=2)

dpi = png_phys(FIG)
ck("file_exists", len(raw) > 50000, len(raw))
ck("png_signature", raw[:8] == b"\x89PNG\r\n\x1a\n")
ck("pHYs_present", dpi is not None, dpi)
if dpi:
    ck("dpi_x_300", abs(dpi[0] - 300) < 0.1, dpi[0])
    ck("dpi_y_300", abs(dpi[1] - 300) < 0.1, dpi[1])
    ck("pHYs_unit_meter", dpi[2] == 1, dpi[2])
ck("width_px_300dpi_13p2in", w >= 3900, w)
ck("height_px_300dpi_4p9in", h >= 1400, h)
ck("nonwhite_fraction_plausible",
   0.02 < float(nonwhite.mean()) < 0.60, round(float(nonwhite.mean()), 5))
ck("ink_fraction_plausible",
   0.01 < float(ink.mean()) < 0.45, round(float(ink.mean()), 5))
ck("dark_text_pixels_present", int(dark.sum()) > 5000, int(dark.sum()))

# Content must NOT touch the outermost pixel row/column (no clipping).
ck("no_clip_top_row", int(nonwhite[0].sum()) == 0, int(nonwhite[0].sum()))
ck("no_clip_bottom_row", int(nonwhite[-1].sum()) == 0, int(nonwhite[-1].sum()))
ck("no_clip_left_col", int(nonwhite[:, 0].sum()) == 0, int(nonwhite[:, 0].sum()))
ck("no_clip_right_col", int(nonwhite[:, -1].sum()) == 0, int(nonwhite[:, -1].sum()))

left = ink[:, :w // 2]
right = ink[:, w // 2:]
bottom = ink[int(h * 0.93):, :]
top = ink[:int(h * 0.10), :]
ck("left_panel_has_rendered_content", float(left.mean()) > 0.01,
   round(float(left.mean()), 5))
ck("right_panel_has_rendered_content", float(right.mean()) > 0.005,
   round(float(right.mean()), 5))
ck("bottom_footnote_region_has_text", int(bottom.sum()) > 200, int(bottom.sum()))
ck("top_region_has_legend_or_title", int(top.sum()) > 200, int(top.sum()))

passed = sum(1 for c in CHECKS if c["passed"])
out = {
    "all_pass": passed == len(CHECKS),
    "checks": CHECKS,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "figure": os.path.relpath(FIG, ROOT),
    "figure_sha256": sha,
    "figure_bytes": len(raw),
    "height_px": h,
    "this_is_NOT_a_human_visual_review": True,
    "kind": "M1 FIGURE MACHINE RENDER CHECK (NOT HUMAN VISUAL REVIEW)",
    "n_checks": len(CHECKS),
    "n_failed": len(CHECKS) - passed,
    "n_passed": passed,
    "width_px": w,
}
with open(os.path.join(M1, "m1_visual_machine_review.json"), "w",
          encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("1259 MACHINE RENDER CHECK: %d/%d all_pass=%s" %
      (passed, len(CHECKS), out["all_pass"]))
print("  this_is_NOT_a_human_visual_review = True")
for c in CHECKS:
    if not c["passed"]:
        print("  FAIL %-40s %s" % (c["name"], c["detail"]))
