#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Update footers on pages 1-46 from '/47' to '/48' (idempotent).

Pages 47 and 48 are intentionally NOT touched here:
gen_slides_v337.py writes both with the correct '/48' denominators, but it
must first derive 48.slide from the ORIGINAL 47.slide final-conclusion page.
"""
import os
import re

SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"
PAT = re.compile(r"(>)(\d{1,2})( / )47(</Text>)")
DONE = re.compile(r"(>)(\d{1,2})( / )48(</Text>)")

changed, already, no_footer, page_text = [], [], [], []
for i in range(1, 47):
    p = os.path.join(SLIDES, "%02d.slide" % i)
    t = open(p, encoding="utf-8").read()
    n = len(PAT.findall(t))
    if n:
        t2 = PAT.sub(lambda m: m.group(1) + m.group(2) + m.group(3) +
                     "48" + m.group(4), t)
        changed.append(i)
    elif DONE.search(t):
        t2 = t
        already.append(i)
    else:
        t2 = t
        no_footer.append(i)
    if "47 页 Pre" in t2:
        t2 = t2.replace("47 页 Pre", "48 页 Pre")
        page_text.append(i)
    if t2 != t:
        open(p, "w", encoding="utf-8").write(t2)

print("footer updated on", len(changed), "slides")
print("already /48 on", len(already), "slides")
print("no footer (cover etc.)", no_footer)
print("page-count text updated on", len(page_text), "slides", page_text)
