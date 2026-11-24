#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总示范数量对照（20 vs 50）的逐局评测结果，生成 ext_democount_20v50.json。

输入：
    新带 04_eval/eval_dc_{mode}_n{n}_s{seed}.json      （本次，03_eval_act.py 原生输出）
    旧带补做实验数据/eval/eval_{mode}_n{n}_s{seed}.json （9000-9019，可选，用于带间对照）
输出：
    05_关键证据/ext_democount_20v50.json

用法：
    python build_democount_evidence.py --eval-dir 04_eval \
        --legacy-dir 补做实验数据/eval \
        --prereg 05_关键证据/democount_prereg.json \
        --out 05_关键证据/ext_democount_20v50.json
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve()
CODE_ROOT = HERE.parents[1]          # 03_代码与复现
REPO_ROOT = HERE.parents[2]          # 仓库根

NEW_PAT = re.compile(r"eval_dc_(?P<mode>aug|call)_n(?P<n>\d+)_s(?P<seed>\d+)\.json$")
OLD_PAT = re.compile(r"eval_(?P<mode>aug|call)_n(?P<n>\d+)_s(?P<seed>\d+)\.json$")


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - h) / d, 4), round((c + h) / d, 4)]


def mcnemar_exact(b: int, c: int) -> tuple[float, int]:
    n = b + c
    if n == 0:
        return 1.0, 0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2 * tail), 6), n


def collect(directory: str, pattern: re.Pattern, tag: str) -> dict[tuple[str, int, int], dict]:
    out: dict[tuple[str, int, int], dict] = {}
    for p in sorted(pathlib.Path(directory).glob("eval_*.json")):
        m = pattern.search(p.name)
        if not m:
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        rows = d["rollouts"]
        mode, n, seed = m["mode"], int(m["n"]), int(m["seed"])
        k = sum(1 for r in rows if r["success"])
        steps = [r["steps"] for r in rows if r["success"]]
        ok = {str(r["seed"]): bool(r["success"]) for r in rows}
        out[(mode, n, seed)] = {
            "band": tag,
            "mode": mode, "n_demo": n, "train_seed": seed,
            "k": k, "n": len(rows), "rate": round(k / len(rows), 4),
            "wilson95": wilson(k, len(rows)),
            "steps_mean": round(sum(steps) / len(steps), 2) if steps else None,
            "steps_median": sorted(steps)[len(steps) // 2] if steps else None,
            "failures": {f: sum(1 for r in rows if r["failure"] == f)
                         for f in sorted({r["failure"] for r in rows} - {"success"})},
            "per_seed": ok,
            "source_file": p.name,
        }
    return out


def paired_tests(runs: dict, tag: str) -> list[dict]:
    out = []
    for (mode, n, seed) in sorted(runs):
        if n != 20:
            continue
        a, b = runs.get((mode, 20, seed)), runs.get((mode, 50, seed))
        if not a or not b:
            continue
        ks = sorted(set(a["per_seed"]) & set(b["per_seed"]), key=int)
        t: dict[tuple[bool, bool], int] = {}
        for s in ks:
            key = (a["per_seed"][s], b["per_seed"][s])
            t[key] = t.get(key, 0) + 1
        n11, n10 = t.get((True, True), 0), t.get((True, False), 0)
        n01, n00 = t.get((False, True), 0), t.get((False, False), 0)
        p, disc = mcnemar_exact(n10, n01)
        out.append({
            "band": tag, "mode": mode, "train_seed": seed, "n_pairs": len(ks),
            "table": {"both_ok": n11, "only_n20": n10, "only_n50": n01, "both_fail": n00},
            "discordant": disc, "p_exact_two_sided": p,
        })
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", default=str(CODE_ROOT / "04_eval"))
    ap.add_argument("--legacy-dir", default="")
    ap.add_argument("--prereg", default=str(REPO_ROOT / "05_关键证据/democount_prereg.json"))
    ap.add_argument("--out", default=str(REPO_ROOT / "05_关键证据/ext_democount_20v50.json"))
    args = ap.parse_args()

    fresh = collect(args.eval_dir, NEW_PAT, "9500-9519")
    legacy = collect(args.legacy_dir, OLD_PAT, "9000-9019") if args.legacy_dir else {}

    variance: dict[str, dict] = {}
    for (mode, n, seed), r in fresh.items():
        variance.setdefault(f"{mode}_n{n}", {})[str(seed)] = r["rate"]
    variance_out = {}
    for k, v in variance.items():
        variance_out[k] = {
            "rates": v,
            "range_pp": round((max(v.values()) - min(v.values())) * 100, 1) if len(v) > 1 else None,
        }

    legacy_cmp = []
    for key, r in sorted(fresh.items()):
        if key in legacy:
            legacy_cmp.append({
                "mode": r["mode"], "n_demo": r["n_demo"], "train_seed": r["train_seed"],
                "band_9000_9019": legacy[key]["k"], "band_9500_9519": r["k"], "n": r["n"],
                "delta": r["k"] - legacy[key]["k"],
            })

    prereg_path = pathlib.Path(args.prereg)
    prereg = json.loads(prereg_path.read_text(encoding="utf-8")) if prereg_path.exists() else None
    protocol = {}
    if prereg:
        design = prereg.get("design", {})
        protocol = {
            "task": design.get("task"),
            "training": design.get("training"),
            "evaluation": design.get("evaluation"),
            "statistics": prereg.get("statistics"),
            "decision_rule": prereg.get("decision_rule"),
        }

    out = {
        "experiment": "democount_20v50",
        "date": "2026-11-24",
        "generated_by": "build_democount_evidence.py",
        "eval_seeds": sorted({int(s) for r in fresh.values() for s in r["per_seed"]}),
        "n_groups": len(fresh),
        "runs": [fresh[k] for k in sorted(fresh, key=lambda x: (x[0], x[1], x[2]))],
        "paired_tests": paired_tests(fresh, "9500-9519"),
        "seed_variance": variance_out,
        "band_sensitivity": legacy_cmp,
        "protocol": protocol,
        "protocol_source": "democount_prereg.json",
        "prereg_timestamp": (prereg or {}).get("timestamp"),
        "note": "aug 分支含特权位置信号，仅作机制对照；call 分支为可部署分支。本表不计入 Lift/PushT 主成绩。",
    }
    if legacy:
        out["runs_legacy_band_9000"] = [legacy[k] for k in sorted(legacy, key=lambda x: (x[0], x[1], x[2]))]
        out["paired_tests_legacy_band_9000"] = paired_tests(legacy, "9000-9019")

    pathlib.Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ok] {len(fresh)} runs -> {args.out}")
    for r in out["runs"]:
        print(f"  {r['mode']:4s} n{r['n_demo']:<3d} s{r['train_seed']}: "
              f"{r['k']}/{r['n']} = {r['rate']:.2f}  steps={r['steps_mean']}")
    for t in out["paired_tests"]:
        print(f"  paired {t['mode']} s{t['train_seed']}: {t['table']} p={t['p_exact_two_sided']}")


if __name__ == "__main__":
    main()
