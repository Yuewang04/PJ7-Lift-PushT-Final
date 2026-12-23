#!/usr/bin/env python3
"""Build eLearning-compliant submission archive: 第15组_期末pj.zip.

Enforces Fudan ICE50015.02 final project requirements:
  1. 01_代码与README/        (self-contained code, README, tests, compliance docs, demos)
  2. 02_模型权重/            (4 frozen flagship .pt checkpoints + SHA256 ledger)
  3. 03_成员报告/            (5 individual reports: 姓名_学号_期末报告.pdf/.docx)
  4. 04_实验结果与可视化/    (E1-E17 & E8d JSON evidence + 29 pub_figs + 19 MP4s <= 500 MB eLearning cap)
  5. 05_Pre材料/             (final locked PPTX + PDF + 8-min defense script)

Usage:
  python 03_代码与复现/tools/pack_submission.py --dry-run
  python 03_代码与复现/tools/pack_submission.py --reports-dir path/to/5_reports --out ../第15组_期末pj.zip
"""
from __future__ import annotations

import argparse
import hashlib
import re
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
VISUAL_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".webp", ".svg"}
VISUAL_LIMIT_BYTES = 500 * 1000 * 1000  # 500.00 MB decimal (verbatim eLearning cap)
REPORT_PAT = re.compile(r"^[^_\\/\s]+_\d{8,13}_期末报告\.(pdf|docx)$", re.IGNORECASE)
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "archive_rounds"}


def _iter_files(root: Path, skip_parts: set[str] = SKIP_DIRS):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in skip_parts for part in p.relative_to(root).parts):
            continue
        if p.suffix.lower() in {".pyc", ".pyo", ".tmp", ".vbs"}:
            continue
        yield p


def collect_plan(reports_dir: Path | None) -> tuple[list[tuple[Path, str]], dict]:
    items: list[tuple[Path, str]] = []

    # 1. Code & README
    for name in [
        "README.md", "EXPERIMENTS_OVERVIEW.md", "reproduce.py", "reproduce.sh",
        "reproduce.bat", "requirements.txt", "environment.yml", "MANIFEST.sha256",
    ]:
        f = REPO / name
        if f.is_file():
            items.append((f, f"01_代码与README/{name}"))
    for dname in ["04_合规说明", "tests"]:
        d = REPO / dname
        if d.is_dir():
            for f in _iter_files(d):
                items.append((f, f"01_代码与README/{dname}/{f.relative_to(d).as_posix()}"))
    code_root = REPO / "03_代码与复现"
    for f in _iter_files(code_root, skip_parts=SKIP_DIRS | {"checkpoints"}):
        items.append((f, f"01_代码与README/03_代码与复现/{f.relative_to(code_root).as_posix()}"))

    # 2. Frozen model weights
    ckpt_dir = code_root / "checkpoints"
    ckpts = sorted(ckpt_dir.glob("*.pt"))
    for f in ckpts:
        items.append((f, f"02_模型权重/{f.name}"))

    # 3. Individual member reports (outside shared git repo)
    report_files: list[Path] = []
    valid_named: list[str] = []
    if reports_dir and reports_dir.is_dir():
        for f in sorted(reports_dir.iterdir()):
            if f.is_file() and f.suffix.lower() in {".pdf", ".docx"}:
                report_files.append(f)
                items.append((f, f"03_成员报告/{f.name}"))
                if REPORT_PAT.match(f.name):
                    valid_named.append(f.name)

    # 4. Experimental evidence & compact HD visuals (<= 500 MB eLearning cap)
    ev_dir = REPO / "05_关键证据"
    for f in sorted(ev_dir.iterdir()):
        if f.is_file() and f.suffix.lower() in {".json", ".md"}:
            items.append((f, f"04_实验结果与可视化/关键证据_JSON/{f.name}"))
    for f in sorted((REPO / "assets" / "pub_figs").glob("*.png")):
        items.append((f, f"04_实验结果与可视化/出版级图表_450DPI/{f.name}"))
    for f in sorted((REPO / "02_Pre汇报" / "demo_videos").glob("*.mp4")):
        items.append((f, f"04_实验结果与可视化/闭环演示视频_1200x900/{f.name}"))
    console = REPO / "02_Pre汇报" / "PJ7_交互式实验与答辩控制台.html"
    if console.is_file():
        items.append((console, f"04_实验结果与可视化/{console.name}"))

    # 5. Pre materials (locked upon submission)
    for name in ["PJ7_期末答辩汇报.pptx", "PJ7_期末答辩汇报.pdf", "PJ7_答辩讲稿_8分钟.md"]:
        f = REPO / "02_Pre汇报" / name
        if f.is_file():
            items.append((f, f"05_Pre材料/{name}"))

    # Budget & hygiene checks
    vis_bytes = sum(
        src.stat().st_size for src, arc in items
        if arc.startswith("04_实验结果与可视化/") and src.suffix.lower() in VISUAL_EXTS
    )
    total_bytes = sum(src.stat().st_size for src, _ in items)
    stats = {
        "file_count": len(items),
        "ckpt_count": len(ckpts),
        "report_count": len(report_files),
        "valid_report_names": valid_named,
        "visual_bytes": vis_bytes,
        "visual_mb": vis_bytes / 1e6,
        "total_mb": total_bytes / 1e6,
    }
    return items, stats


def _weights_readme(ckpts: list[Path]) -> str:
    lines = ["# 第15组 PJ7 核心冻结权重清单", "", "| 文件名 | 大小 (MB) | SHA256 (前16位) |", "| :--- | :---: | :--- |"]
    for p in ckpts:
        h = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        lines.append(f"| `{p.name}` | {p.stat().st_size / 1e6:.2f} | `{h}` |")
    return "\n".join(lines) + "\n"


def rewrite_console_for_bundle(html: str) -> str:
    """Remap offline HTML console paths for the unzipped eLearning 5-folder layout (MP4-only, well under 500 MB)."""
    html = html.replace("../assets/pub_figs/", "出版级图表_450DPI/")
    html = html.replace("demo_videos/", "闭环演示视频_1200x900/")
    html = html.replace('href="PJ7_期末答辩汇报.pdf"', 'href="../05_Pre材料/PJ7_期末答辩汇报.pdf"')
    html = html.replace('const GIF_PREFIX = "../assets/rollouts/";', 'const GIF_PREFIX = "";')
    # Strip excluded GIF tags (omitted intentionally to keep visual bundle compact and well below 500 MB) and default to MP4
    html = re.sub(r'\s*<img class="m-gif"[^>]*/>\s*', "\n          ", html)
    html = html.replace(
        '<video class="m-mp4" src="闭环演示视频_1200x900/',
        '<video class="m-mp4" style="display:inline-block;max-width:100%;border-radius:6px;" src="闭环演示视频_1200x900/',
    )
    html = html.replace('style="display:none;max-width:100%;border-radius:6px;" ', "")
    html = re.sub(r'\s*<button class="pill-btn active" id="btn-gif"[^>]*>.*?</button>', "", html)
    html = html.replace('<button class="pill-btn" id="btn-mp4"', '<button class="pill-btn active" id="btn-mp4"')
    html = html.replace("1. 实时闭环仿真剧场 (19 支统一 4:3 GIF / MP4)", "1. 实时闭环仿真剧场 (19 支统一 4:3 H.264 MP4)")
    return html


def _submission_root_readme(st: dict) -> str:
    return (
        "# 复旦大学《机器学习》期末大作业提交包（第 15 组 · PJ7）\n\n"
        "## 目录结构\n"
        "- `01_代码与README/`：完整自包含代码包、复现脚本、47 项离线单元测试与合规说明。\n"
        "- `02_模型权重/`：4 个核心冻结 `.pt` 权重与 `WEIGHTS_README.md` 校验台账。\n"
        "- `03_成员报告/`：5 位成员独立期末报告（`姓名_学号_期末报告.pdf/.docx`）。\n"
        f"- `04_实验结果与可视化/`：E1–E17 & E8d 权威 JSON、29 幅 450 DPI 大字版图表、19 支 `1440×880` Retina MP4 与可直接双击打开的离线控制台（可视化合计 **{st['visual_mb']:.2f} MB / 500.00 MB**）。\n"
        "- `05_Pre材料/`：最终锁定版 32 页答辩 PPTX、带 32 条书签 PDF 与 8 分钟讲稿（eLearning 规定提交后不接受修改）。\n\n"
        "## 离线复现说明\n"
        "若需在解压目录内运行 `01_代码与README/reproduce.py`，请将 `02_模型权重/*.pt` 复制到 `01_代码与README/03_代码与复现/checkpoints/`，并将 `04_实验结果与可视化/关键证据_JSON/` 复制为 `01_代码与README/05_关键证据/`；或直接克隆随附 GitHub 仓库一键运行 `python reproduce.py --mode audit`。\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Package eLearning-compliant 第15组_期末pj.zip (visuals <= 500 MB).")
    ap.add_argument("--reports-dir", type=Path, default=None, help="Directory holding 5 individual 姓名_学号_期末报告.pdf/.docx files")
    ap.add_argument("--out", type=Path, default=REPO.parent / "第15组_期末pj.zip", help="Output zip path (outside git repo)")
    ap.add_argument("--dry-run", action="store_true", help="Audit file list, report count, and 500 MB visual budget without writing zip")
    ap.add_argument("--allow-incomplete-reports", action="store_true", help="Allow writing zip with fewer than 5 individual reports")
    args = ap.parse_args()

    items, st = collect_plan(args.reports_dir)
    assert st["ckpt_count"] == 4, f"Expected 4 frozen checkpoints, got {st['ckpt_count']}"
    assert st["visual_bytes"] <= VISUAL_LIMIT_BYTES, (
        f"Visual materials {st['visual_mb']:.2f} MB exceed eLearning 500.00 MB limit!"
    )

    print("=== eLearning 第15组_期末pj.zip 合规预检 ===")
    print(f"  总文件数      : {st['file_count']} files ({st['total_mb']:.2f} MB uncompressed)")
    print(f"  冻结权重      : {st['ckpt_count']}/4 OK")
    print(f"  可视化体积    : {st['visual_mb']:.2f} MB / 500.00 MB [PASS, 余量 {500.0 - st['visual_mb']:.2f} MB]")
    print(f"  成员独立报告  : {st['report_count']} 份 (规范命名 {len(st['valid_report_names'])} 份)")
    if st["report_count"] < 5:
        print("  [NOTE] 提交前请将 5 位成员各自的 `姓名_学号_期末报告.pdf` 放入 --reports-dir 目录。")

    if args.dry_run:
        return 0
    if st["report_count"] < 5 and not args.allow_incomplete_reports:
        raise SystemExit("[BLOCKED] 少于 5 份成员报告；请传入含 5 份规范报告的 --reports-dir，或加 --allow-incomplete-reports 仅测试打包。")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    ckpts = [src for src, arc in items if arc.startswith("02_模型权重/")]
    with zipfile.ZipFile(args.out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("00_提交包说明_README.md", _submission_root_readme(st))
        for src, arc in items:
            if arc == "04_实验结果与可视化/PJ7_交互式实验与答辩控制台.html":
                html = rewrite_console_for_bundle(src.read_text(encoding="utf-8"))
                zf.writestr(arc, html.encode("utf-8"))
            else:
                zf.write(src, arc)
        zf.writestr("02_模型权重/WEIGHTS_README.md", _weights_readme(ckpts))
    print(f"[SUCCESS] Packaged -> {args.out} ({args.out.stat().st_size / 1e6:.2f} MB compressed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
