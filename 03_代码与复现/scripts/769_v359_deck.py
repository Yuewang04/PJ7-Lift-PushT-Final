#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""769 - ZERO episodes. Append two v3.59 300 DPI figure pages (81 -> 83).

Runs LOCALLY with the bundled python-pptx under _work/v352/pydeps.
The sealed 81-page deck is read without modification; every historical
slide XML must remain byte-identical. No historical number, Tier, footer
or version label is back-filled. Adding pages is a DELIVERY action only.
"""
import datetime
import hashlib
import io
import json
import os
import posixpath
import re
import sys
import zipfile

sys.path.insert(0, r"D:/机器学习/pj7_remote/_work/v352/pydeps")
from pptx import Presentation          # noqa: E402
from pptx.util import Emu              # noqa: E402
from PIL import Image                  # noqa: E402

RES = r"D:/机器学习/pj7_remote/results"
V = os.path.join(RES, "v359")
SRC = os.path.join(RES, "PJ7_v3_Pre_CAC_v358_81p.pptx")
DST = os.path.join(RES, "PJ7_v3_Pre_CAC_v359_83p.pptx")
CERT = os.path.join(V, "v359_deck_certificate.json")
STAGE = os.path.join(r"D:/机器学习/pj7_remote/_work/v359/tmp",
                     "deck83_stage.pptx")

PAGES = [
    ("v3.59 CAB 唯一预注册盲测结果", "ppt_v359_a.png"),
    ("v3.59 合规红线、承重面与交付链", "ppt_v359_b.png"),
]


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def slide_xmls(path):
    with zipfile.ZipFile(path) as z:
        return {n: sha_b(z.read(n)) for n in z.namelist()
                if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)}


def main():
    assert os.path.isfile(SRC), "sealed 81-page deck missing: " + SRC
    for _, fn in PAGES:
        assert os.path.isfile(os.path.join(RES, fn)), "missing figure " + fn
    before = slide_xmls(SRC)
    assert len(before) == 81, "source deck has %d slides" % len(before)
    prs = Presentation(SRC)
    assert len(prs.slides) == 81
    base_layout = prs.slide_layouts[0]
    records = []
    for i, (title, fn) in enumerate(PAGES):
        path = os.path.join(RES, fn)
        with Image.open(path) as im:
            iw, ih = im.size
            dpi = tuple(round(x, 4) for x in im.info.get("dpi", (0, 0)))
        assert abs(dpi[0] - 300) < 0.01, "%s is not 300 DPI" % fn
        assert iw >= 3000 and ih >= 1500, "%s too small" % fn
        s = prs.slides.add_slide(base_layout)
        for shp in list(s.shapes):
            el = shp._element
            el.getparent().remove(el)
        scale = min(prs.slide_width / iw, prs.slide_height / ih)
        w, h = int(iw * scale), int(ih * scale)
        left, top = (prs.slide_width - w) // 2, (prs.slide_height - h) // 2
        s.shapes.add_picture(path, Emu(left), Emu(top),
                             width=Emu(w), height=Emu(h))
        records.append(dict(page=82 + i, title=title, image=fn,
                            px=[iw, ih], dpi=list(dpi), placed_px=[w, h],
                            sha256=hashlib.sha256(
                                open(path, "rb").read()).hexdigest()))
    os.makedirs(os.path.dirname(STAGE), exist_ok=True)
    prs.save(STAGE)
    REPLACED = {"[Content_Types].xml", "ppt/presentation.xml",
                "ppt/_rels/presentation.xml.rels"}
    with zipfile.ZipFile(SRC) as zo, zipfile.ZipFile(STAGE) as zt:
        orig_names = set(zo.namelist())
        extra = sorted(set(zt.namelist()) - orig_names)
        for n in REPLACED:
            assert n in zt.namelist(), n
        with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zw:
            for n in zo.namelist():
                data = zt.read(n) if n in REPLACED else zo.read(n)
                zw.writestr(zo.getinfo(n), data)
            for n in extra:
                zw.writestr(zt.getinfo(n), zt.read(n))
    print("merged: %d original parts + %d new parts"
          % (len(orig_names), len(extra)))
    after = slide_xmls(DST)
    assert len(after) == 83, "output deck has %d slides" % len(after)
    unchanged = all(after.get(n) == h for n, h in before.items())
    assert unchanged, "historical slide XML changed"
    with zipfile.ZipFile(DST) as z:
        names = z.namelist()
        svg = [t for n in names
               if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(r'Target="([^"]+)"',
                                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        assert not svg, "SVG placeholders"
        new_imgs = []
        for pg in range(82, 84):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            assert rel in names, rel
            tgts = [t for t in re.findall(
                r'Target="([^"]+)"', z.read(rel).decode("utf-8", "ignore"))
                if "media/" in t and t.lower().endswith(".png")]
            assert len(tgts) == 1, (pg, tgts)
            media_path = posixpath.normpath("ppt/slides/" + tgts[0])
            assert media_path in names, (pg, media_path)
            assert media_path in extra, "new page reuses an OLD image"
            raw = z.read(media_path)
            assert raw[:8] == b"\x89PNG\r\n\x1a\n"
            im = Image.open(io.BytesIO(raw))
            assert abs(float(im.info.get("dpi", (0, 0))[0]) - 300) < 0.5
            assert im.size[0] >= 3000 and im.size[1] >= 1500
            new_imgs.append(dict(page=pg, target=media_path,
                                 px=list(im.size), sha256=sha_b(raw)))
    cert = dict(
        certificate="V359 DECK APPEND CERTIFICATE (ZERO EPISODES)",
        created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        episodes_run=0, episodes_run_by_this_script=0,
        policy_episodes_run=0,
        source_deck="results/PJ7_v3_Pre_CAC_v358_81p.pptx",
        source_slides=81,
        output_deck="results/PJ7_v3_Pre_CAC_v359_83p.pptx",
        output_slides=83,
        historical_slide_xml_byte_identical=unchanged,
        historical_footers_backfilled=False,
        historical_numbers_tiers_untouched=True,
        appended_pages=records, embedded_images=new_imgs,
        svg_placeholders=0,
        sealed_81_page_deck_sha256=hashlib.sha256(
            open(SRC, "rb").read()).hexdigest(),
        output_deck_sha256=hashlib.sha256(open(DST, "rb").read()).hexdigest(),
        honest_boundary=(
            "Adding two figure pages is a DELIVERY action, NOT an effect "
            "improvement. Delta, p value, CI and Tier come ONLY from the "
            "unique pre-registered blind verdict. Historical v3.53/v3.54/"
            "v3.55/v3.58 Tiers are unchanged."),
        note="New pages are pure full-page 300 DPI figure images. The sealed "
             "81-page deck is NOT modified; historical footers are "
             "deliberately NOT back-filled.",
    )
    os.makedirs(V, exist_ok=True)
    with open(CERT, "w", encoding="utf-8") as f:
        json.dump(cert, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print("V359 DECK 81 -> 83, historical_xml_identical=%s, svg=0" % unchanged)
    for r in records:
        print("  page %d %s | %s %s @ %s DPI"
              % (r["page"], r["title"], r["image"], r["px"], r["dpi"][0]))


if __name__ == "__main__":
    main()
