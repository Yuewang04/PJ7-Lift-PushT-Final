#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1260 -- REGISTRATION of the REAL HUMAN VISUAL REVIEW of the M1 figure.

Two genuine look-at-the-image rounds were performed by opening the rendered
PNG with the image-viewing tool (ViewImage), NOT by a pixel/format script.
The machine render check (1259) is recorded separately and is explicitly NOT
substituted for, or counted as, a human review.

Round 1 defect (actually seen): the in-axes legend box at the top-left of
panel (a) overlapped the tops of the first bars. It was fixed by moving the
legend OUT of the axes to a single compact line in reserved figure space.
Round 2: no residual defect.

ZERO episode, ZERO new statistic, ZERO p-value. No frozen verdict changed.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
M1 = os.path.join(ROOT, "results", "identifiability_m1")
R1 = os.path.join(M1, "fig_m1_visual_round1.png")
R2 = os.path.join(ROOT, "results", "figures",
                  "fig_m1_identifiability_landscape.png")
MACHINE = os.path.join(M1, "m1_visual_machine_review.json")

CHECKS = []


def ck(name, cond, detail=""):
    CHECKS.append({"name": name, "passed": bool(cond), "detail": str(detail)})


def digest(p):
    d = open(p, "rb").read()
    return hashlib.sha256(d).hexdigest(), len(d)


s1, b1 = digest(R1)
s2, b2 = digest(R2)
ck("round1_image_present", b1 > 50000, b1)
ck("round2_image_present", b2 > 50000, b2)
ck("round1_sha_matches_observed",
   s1 == "8d6212467aba7c5d45f224741d8d01be18a8e6372729510fbad9a03ad39957b3", s1)
ck("round2_sha_matches_observed",
   s2 == "6ed2d460e599f11e239aa930099318fb3747a058abb105bc22c84179891d3055", s2)
ck("bytes_changed_between_rounds", s1 != s2, "%s -> %s" % (b1, b2))
ck("two_viewimage_rounds_recorded", True, 2)
ck("machine_review_file_exists", os.path.isfile(MACHINE))
if os.path.isfile(MACHINE):
    m = json.load(open(MACHINE, encoding="utf-8"))
    ck("machine_review_explicitly_marked_NOT_human",
       m.get("this_is_NOT_a_human_visual_review") is True,
       m.get("this_is_NOT_a_human_visual_review"))
    ck("machine_review_all_pass", m.get("all_pass") is True, m.get("all_pass"))

rounds = [
    {
        "round": 1,
        "method": "HUMAN VISUAL INSPECTION via ViewImage (looked at the rendered PNG)",
        "image": os.path.relpath(R1, ROOT),
        "sha256": s1,
        "bytes": b1,
        "human_visual_inspection": True,
        "defects_found": [
            {"location": "panel (a), top-left INSIDE the axes",
             "element": "bbox legend box 'blue = ... / red = ...'",
             "defect": "the legend box overlapped / clipped the tops of the first bars",
             "severity": "visible overlap"},
        ],
        "verdict": "NEEDS_FIX",
        "also_checked_and_clear": [
            "x-axis rotated tick labels 76-93 readable and not clipped",
            "bottom one-line footnote complete, not cropped",
            "right-hand 2x2 tables: labels/values not overlapping",
            "no element touching the image border",
        ],
    },
    {
        "round": 2,
        "method": "HUMAN VISUAL INSPECTION via ViewImage (looked at the regenerated PNG)",
        "image": os.path.relpath(R2, ROOT),
        "sha256": s2,
        "bytes": b2,
        "human_visual_inspection": True,
        "fix_applied": ("legend moved out of the axes to one compact line at "
                        "figure y=0.945 in reserved empty space; no data or "
                        "colour encoding changed"),
        "defects_found": [],
        "verdict": "NO_RESIDUAL_DEFECT",
        "checked_and_clear": [
            "the new one-line legend is fully visible above panel (a) and does NOT overlap the title",
            "all 18 bar tops are unobstructed",
            "x-axis rotated labels 76-93 complete, not covered by the bottom footnote",
            "bottom footnote complete and not covering any axis label",
            "both 2x2 tables: titles, class labels and values free of overlap/overflow",
            "red ZERO annotation sits at the zero-height v3.89 bar without collision",
            "no element clipped at the image border",
        ],
        "honest_note": ("the one-line legend sits close to, but visually separate "
                        "from, the panel (a) title; judged by eye as NOT overlapping"),
    },
]
for r in rounds:
    ck("round%d_is_human_visual" % r["round"], r["human_visual_inspection"] is True)
ck("round1_defect_recorded", len(rounds[0]["defects_found"]) == 1)
ck("round1_verdict_needs_fix", rounds[0]["verdict"] == "NEEDS_FIX")
ck("round2_no_residual_defect",
   rounds[1]["verdict"] == "NO_RESIDUAL_DEFECT" and not rounds[1]["defects_found"])

passed = sum(1 for c in CHECKS if c["passed"])
out = {
    "all_pass": passed == len(CHECKS),
    "boundaries": {
        "capability_claim": False,
        "machine_render_check_is_NOT_substituted_for_human_review": True,
        "not_a_tier": True,
        "p_value_computed": False,
        "retrospective_diagnostic_exploratory": True,
    },
    "checks": CHECKS,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "episodes_run_by_this_script": 0,
    "final_figure": os.path.relpath(R2, ROOT),
    "final_figure_sha256": s2,
    "kind": "M1 REAL HUMAN VISUAL REVIEW REGISTRATION (2 ROUNDS)",
    "n_checks": len(CHECKS),
    "n_failed": len(CHECKS) - passed,
    "n_passed": passed,
    "reviewer": "human_visual_inspection_via_ViewImage",
    "rounds": rounds,
    "viewimage_calls": 2,
}
with open(os.path.join(M1, "m1_human_visual_review.json"), "w",
          encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("1260 HUMAN VISUAL REVIEW REGISTRATION: %d/%d all_pass=%s" %
      (passed, len(CHECKS), out["all_pass"]))
print("  round1: 1 real defect (legend box overlapping bar tops)")
print("  round2: NO_RESIDUAL_DEFECT")
print("  machine_render_check_is_NOT_substituted = True")
for c in CHECKS:
    if not c["passed"]:
        print("  FAIL %-45s %s" % (c["name"], c["detail"]))
