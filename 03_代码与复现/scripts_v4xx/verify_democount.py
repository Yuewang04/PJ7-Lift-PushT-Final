#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""示范数量对照（必做项 ③）自检：重新数一遍 ext_democount_20v50.json 里的逐局结果。

不是复述自己：脚本会真的遍历 per_seed 字典，把成功局数重算一遍，
与冻结的期望值逐项比对，任何一项不符都以非零码退出。

用法：
    python 03_代码与复现/scripts_v4xx/verify_democount.py
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
EV = ROOT / "05_关键证据/ext_democount_20v50.json"

EXPECT = {
    ("aug", 20, 1111): 19,
    ("aug", 20, 2222): 20,
    ("aug", 50, 1111): 19,
    ("aug", 50, 2222): 11,
    ("aug", 50, 3333): 20,
    ("call", 20, 1111): 9,
    ("call", 20, 2222): 12,
    ("call", 20, 3333): 11,
    ("call", 50, 1111): 17,
    ("call", 50, 2222): 17,
    ("call", 50, 3333): 12,
}
EXPECT_P = {
    ("aug", 1111): 1.0,
    ("aug", 2222): 0.003906,
    ("call", 1111): 0.038574,
    ("call", 2222): 0.0625,
    ("call", 3333): 1.0,
}


def main() -> int:
    d = json.loads(EV.read_text(encoding="utf-8"))
    bad = 0
    rows = {(r["mode"], r["n_demo"], r["train_seed"]): r for r in d["runs"]}

    print(f"评测带：{d['eval_seeds'][0]}–{d['eval_seeds'][-1]}（{len(d['eval_seeds'])} 个初态）")
    print(f"{'配置':<18}{'成功':>6}{'局数':>6}   判定")
    print("-" * 48)
    for key, exp in EXPECT.items():
        r = rows.get(key)
        if r is None:
            print(f"{key}  缺失")
            bad += 1
            continue
        k = sum(1 for v in r["per_seed"].values() if v)
        n = len(r["per_seed"])
        ok = (k == exp) and (n == 20) and (r["k"] == k)
        bad += 0 if ok else 1
        print(f"{key[0]:<5}n{key[1]:<3}s{key[2]:<6}{k:>6}{n:>6}   {'OK' if ok else f'FAIL 期望 {exp}'}")

    print("-" * 48)
    for t in d["paired_tests"]:
        key = (t["mode"], t["train_seed"])
        exp = EXPECT_P.get(key)
        got = t["p_exact_two_sided"]
        ok = exp is not None and abs(got - exp) < 1e-6
        bad += 0 if ok else 1
        print(f"配对 {key[0]:<5}s{key[1]:<6} p={got:.6f}   {'OK' if ok else f'FAIL 期望 {exp}'}")

    print("-" * 48)
    print("PASS" if bad == 0 else f"FAILED: {bad} 项不符")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
