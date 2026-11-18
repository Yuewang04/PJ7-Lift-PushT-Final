#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Update footers on pages 1-49 from '/50' to '/51' (idempotent).

Pages 50 and 51 are intentionally NOT touched here: gen_slides_v340.py
writes both with the correct '/51' denominators, but it must first derive
51.slide from the CURRENT 50.slide final-conclusion page.
"""
import os
import re

SLIDES = r"D:/机器学习/pj7_remote/PJ7_v3_Pre/slides"
PAT = re.compile(r"(>)(\d{1,2})( / )50(</Text>)")
DONE = re.compile(r"(>)(\d{1,2})( / )51(</Text>)")

changed, already, no_footer, page_text = [], [], [], []
for i in range(1, 50):
    p = os.path.join(SLIDES, "%02d.slide" % i)
    t = open(p, encoding="utf-8").read()
    n = len(PAT.findall(t))
    if n:
        t2 = PAT.sub(lambda m: m.group(1) + m.group(2) + m.group(3) +
                     "51" + m.group(4), t)
        changed.append(i)
    elif DONE.search(t):
        t2 = t
        already.append(i)
    else:
        t2 = t
        no_footer.append(i)
    if "50 页 Pre" in t2:
        t2 = t2.replace("50 页 Pre", "51 页 Pre")
        page_text.append(i)
    if t2 != t:
        open(p, "w", encoding="utf-8").write(t2)

print("footer updated on", len(changed), "slides")
print("already /51 on", len(already), "slides")
print("no footer (cover etc.)", no_footer)
print("page-count text updated on", len(page_text), "slides", page_text)
