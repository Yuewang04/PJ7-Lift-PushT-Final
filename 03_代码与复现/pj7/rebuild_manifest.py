#!/usr/bin/env python3
"""重建 MANIFEST.sha256（换行归一版）。

背景（第六十一轮 CI 修复）：
    仓库 .gitattributes 设了 `* text=auto eol=lf`，Windows 工作区里的 .md/.py
    等文本文件实际是 CRLF，而 git 提交与 Linux checkout 出来的是 LF。
    早先的 MANIFEST 直接对工作区字节算 sha256，于是 GitHub Actions 上
    78 个 .md + 6 个 .py + 1 个 .json + 1 个 .slide 全部 MISMATCH（共 86 条），
    CI 报"复现失败"。GitHub 的失败不是代码跑不起来，而是校验器自身被换行坑了。

本脚本做两件事：
    1. 文本扩展名 -> 先把 CRLF 归一成 LF 再算 sha256（与 git 对象字节一致）；
    2. 二进制扩展名 -> 原字节直接哈希（不做任何改写）。

用法:
    python 03_代码与复现/pj7/rebuild_manifest.py            # 重建
    python 03_代码与复现/pj7/rebuild_manifest.py --check     # 只校验，不写盘
"""
from __future__ import annotations

import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = os.path.join(ROOT, "MANIFEST.sha256")

# 文本类扩展名：按 LF 归一后哈希
TEXT_EXT = {
    ".md", ".markdown", ".py", ".json", ".yml", ".yaml", ".txt", ".sh", ".bat", ".xml",
    ".sha256", ".csv", ".slide", ".gitattributes", ".gitignore", ".toml",
    ".cfg", ".ini", "",
}
# 二进制类：原字节
BINARY_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".pt", ".pth", ".h5", ".hdf5",
    ".npz", ".npy", ".pkl", ".pdf", ".docx", ".pptx", ".xlsx", ".zip", ".gz",
    ".tgz", ".tar", ".mp4", ".gif",
}
SKIP_DIRS = {".git", "__pycache__", ".ipynb_checkpoints", "node_modules", ".pytest_cache"}
SKIP_FILES = {"MANIFEST.sha256"}


def norm(path: str, data: bytes) -> bytes:
    ext = os.path.splitext(path)[1].lower()
    if ext in BINARY_EXT:
        return data
    if ext in TEXT_EXT or ext not in BINARY_EXT:
        # 未登记的扩展名：若不含 NUL 字节则按文本处理
        if b"\x00" in data[:8000]:
            return data
        return data.replace(b"\r\n", b"\n")
    return data


def collect() -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for cur, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if name in SKIP_FILES:
                continue
            full = os.path.join(cur, name)
            rel = os.path.relpath(full, ROOT).replace(os.sep, "/")
            with open(full, "rb") as fp:
                data = fp.read()
            digest = hashlib.sha256(norm(rel, data)).hexdigest()
            rows.append((digest, rel))
    rows.sort(key=lambda x: x[1])
    return rows


def main() -> int:
    check = "--check" in sys.argv
    rows = collect()
    if check:
        failed = missing = checked = 0
        seen: dict[str, str] = {}
        with open(MANIFEST, "r", encoding="utf-8") as fp:
            for line in fp:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(None, 1)
                if len(parts) != 2:
                    continue
                rel = parts[1].lstrip("*").strip()
                if rel in SKIP_FILES:
                    # 清单里若残留对自身的哈希行，永远不可能自洽（改一行则全行失效），直接忽略。
                    continue
                checked += 1
                seen[rel] = parts[0].lower()
        actual = {rel: dg for dg, rel in rows}
        for rel, dg in seen.items():
            path = os.path.join(ROOT, rel.replace("/", os.sep))
            if not os.path.exists(path):
                missing += 1
                print(f"MISSING: {rel}")
            elif actual.get(rel) != dg:
                failed += 1
                print(f"MISMATCH: {rel}")
        extra = sorted(set(actual) - set(seen))
        print(f"MANIFEST Check: checked={checked}, missing={missing}, failed={failed}, untracked={len(extra)}")
        for rel in extra[:20]:
            print(f"NOT-IN-MANIFEST: {rel}")
        return 1 if (missing or failed) else 0

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as fp:
        for digest, rel in rows:
            fp.write(f"{digest}  {rel}\n")
    print(f"MANIFEST rebuilt: {len(rows)} entries -> {MANIFEST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
