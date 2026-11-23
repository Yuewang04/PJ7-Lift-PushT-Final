#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把任务完成度总览排成 A4 打印版导读 PDF（表格列宽固定，中文不逐字拆行）。

用法（Windows，需已安装 Microsoft Edge）：
    python 03_代码与复现/scripts_v4xx/md_to_pdf_handout.py \
        00_任务完成度总览.md 00_任务完成度导读_老师先看这个.pdf assets/banner_main.png
"""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import tempfile

import markdown

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

CSS = r"""
@page { size: A4; margin: 14mm 12mm 14mm 12mm; }
* { box-sizing: border-box; }
body {
  font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
  font-size: 9.6pt; line-height: 1.6; color: #1F2328; margin: 0;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1 { font-size: 18pt; margin: 10pt 0 5pt; color: #0D1117;
     border-bottom: 2pt solid #1F6FEB; padding-bottom: 5pt; }
h2 { font-size: 12.5pt; margin: 14pt 0 5pt; color: #0D1117;
     border-left: 3.5pt solid #1F6FEB; padding-left: 7pt; break-after: avoid; }
h3 { font-size: 10.8pt; margin: 10pt 0 3pt; }
p, li { orphans: 2; widows: 2; margin: 4pt 0; }
blockquote { margin: 6pt 0; padding: 6pt 10pt; background: #F6F8FA;
             border-left: 3pt solid #9198A1; color: #424A53; font-size: 9pt; }
blockquote p { margin: 2pt 0; }
img.hero { width: 100%; border-radius: 3pt; margin-bottom: 8pt; }
table {
  border-collapse: collapse; width: 100%; max-width: 100%;
  margin: 5pt 0 9pt; font-size: 8.0pt; table-layout: fixed;
  line-height: 1.42;
}
th, td {
  border: 0.6pt solid #D0D7DE; padding: 3.2pt 4pt; vertical-align: top;
  overflow-wrap: break-word; word-break: normal; line-break: strict;
}
th { background: #EEF2F6; font-weight: 600; text-align: left; }
td:first-child, th:first-child { white-space: nowrap; }
tr, thead { break-inside: avoid; page-break-inside: avoid; }
tr:nth-child(even) td { background: #FBFCFD; }
code { font-family: Consolas, monospace; font-size: 7.5pt; background: #EFF1F3;
       padding: 0.5pt 1.5pt; border-radius: 2pt; color: #953800;
       overflow-wrap: break-word; word-break: break-all; }
a { color: #0969DA; text-decoration: none; overflow-wrap: anywhere; }
hr { border: 0; border-top: 0.7pt solid #D8DEE4; margin: 10pt 0; }
ul, ol { padding-left: 16pt; margin: 4pt 0; }
strong { color: #0D1117; }
sub { color: #6E7781; font-size: 7.5pt; }

/* 正文插图（交付看板）：宽度撑满、避免跨页断裂 */
img { width: 100%; border-radius: 3pt; margin: 6pt 0 8pt; }
img.hero { width: 100%; border-radius: 3pt; margin-bottom: 8pt; }

/* 总览的表格按出现顺序固定列宽，避免窄列把中文逐字拆行。
   顺序：1 计分板 / 2 成色分层 / 3 第11页 / 4 第12页 / 5 第13页 / 6 拓展 / 7 黄灯 */
table:nth-of-type(1) th:nth-child(1), table:nth-of-type(1) td:nth-child(1) { width: 23%; }
table:nth-of-type(1) th:nth-child(n+2), table:nth-of-type(1) td:nth-child(n+2) { width: 9%; }
table:nth-of-type(1) th:last-child, table:nth-of-type(1) td:last-child { width: 50%; }

table:nth-of-type(2) th:nth-child(1), table:nth-of-type(2) td:nth-child(1) { width: 15%; }
table:nth-of-type(2) th:nth-child(2), table:nth-of-type(2) td:nth-child(2) { width: 20%; }
table:nth-of-type(2) th:last-child, table:nth-of-type(2) td:last-child { width: 65%; }

table:nth-of-type(3) th:nth-child(1), table:nth-of-type(3) td:nth-child(1) { width: 7%; }
table:nth-of-type(3) th:nth-child(2), table:nth-of-type(3) td:nth-child(2) { width: 22%; }
table:nth-of-type(3) th:nth-child(3), table:nth-of-type(3) td:nth-child(3) { width: 34%; }
table:nth-of-type(3) th:nth-child(4), table:nth-of-type(3) td:nth-child(4) { width: 14%; }
table:nth-of-type(3) th:last-child, table:nth-of-type(3) td:last-child { width: 23%; }

table:nth-of-type(4) th:nth-child(1), table:nth-of-type(4) td:nth-child(1) { width: 8%; }
table:nth-of-type(4) th:nth-child(2), table:nth-of-type(4) td:nth-child(2) { width: 28%; }
table:nth-of-type(4) th:nth-child(3), table:nth-of-type(4) td:nth-child(3) { width: 58%; }
table:nth-of-type(4) th:last-child, table:nth-of-type(4) td:last-child { width: 6%; }

table:nth-of-type(5) th:nth-child(1), table:nth-of-type(5) td:nth-child(1) { width: 8%; }
table:nth-of-type(5) th:nth-child(2), table:nth-of-type(5) td:nth-child(2) { width: 27%; }
table:nth-of-type(5) th:nth-child(3), table:nth-of-type(5) td:nth-child(3) { width: 10%; }
table:nth-of-type(5) th:last-child, table:nth-of-type(5) td:last-child { width: 55%; }

table:nth-of-type(6) th:nth-child(1), table:nth-of-type(6) td:nth-child(1) { width: 6%; }
table:nth-of-type(6) th:nth-child(2), table:nth-of-type(6) td:nth-child(2) { width: 14%; }
table:nth-of-type(6) th:nth-child(3), table:nth-of-type(6) td:nth-child(3) { width: 28%; }
table:nth-of-type(6) th:nth-child(4), table:nth-of-type(6) td:nth-child(4) { width: 29%; }
table:nth-of-type(6) th:last-child, table:nth-of-type(6) td:last-child { width: 23%; }

table:nth-of-type(7) th:nth-child(1), table:nth-of-type(7) td:nth-child(1) { width: 22%; }
table:nth-of-type(7) th:last-child, table:nth-of-type(7) td:last-child { width: 78%; }
"""


def convert(md_path: str, pdf_path: str, banner: str | None = None) -> str:
    src = pathlib.Path(md_path).read_text(encoding="utf-8")
    body = markdown.markdown(src, extensions=["tables", "fenced_code", "sane_lists", "nl2br"])
    # 正文里的相对路径图片（如交付看板）改成绝对 file URI，否则临时 HTML 里加载不到
    md_dir = pathlib.Path(md_path).resolve().parent

    def _abs_img(m):
        p = (md_dir / m.group(1)).resolve()
        return 'src="' + p.as_uri() + '"' if p.exists() else m.group(0)

    body = re.sub(r'src="([^"]+\.(?:png|jpg|jpeg|gif))"', _abs_img, body, flags=re.I)
    hero = ""
    if banner and os.path.exists(banner):
        hero = ('<img class="hero" src="'
                + pathlib.Path(banner).resolve().as_uri() + '">')
    html = ("<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            f"<title>{os.path.basename(md_path)}</title><style>{CSS}</style></head>"
            f"<body>{hero}{body}</body></html>")
    tmp_html = pathlib.Path(tempfile.gettempdir()) / (pathlib.Path(pdf_path).stem + "_handout.html")
    tmp_html.write_text(html, encoding="utf-8")
    out = str(pathlib.Path(pdf_path).resolve())
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--virtual-time-budget=8000", f"--print-to-pdf={out}", tmp_html.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not os.path.exists(out):
        raise RuntimeError(f"Edge 打印失败: {r.stderr[-800:]}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: md_to_pdf_handout.py <input.md> <output.pdf> [banner.png]")
    b = sys.argv[3] if len(sys.argv) > 3 else None
    dest = convert(sys.argv[1], sys.argv[2], b)
    print("PDF ->", dest, os.path.getsize(dest), "bytes")
