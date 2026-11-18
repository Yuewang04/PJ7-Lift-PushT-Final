#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v453p closure: hold-segment demos did not beat the ANCHOR on DEV.

Per frozen decision_rule: the best HOLD arm must be strictly above the
ANCHOR on the same DEV band to earn a blind TEST; otherwise negative and
the hold-segment axis terminates.  No TEST run in the negative branch."""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RES = os.path.join(ROOT, "results", "v453p")

d = json.load(open(os.path.join(RES, "v453p_dev_screen.json")))
summ = d["summaries"]
anchor_n = summ["ANCHOR/r1"]["n_ok"]
cands = {k: v for k, v in summ.items()
         if k.startswith("HOLD2") and k.endswith("/r1")}
best_k = max(cands, key=lambda k: cands[k]["n_ok"])
best = cands[best_k]

verdict = "IMPROVEMENT" if best["n_ok"] > anchor_n else "NEGATIVE"
out = {
    "round": "v453p",
    "frozen_preregistration_sha256": open(os.path.join(
        RES, "v453p_frozen_preregistration_SHA256.txt")).read().strip(),
    "dev_band": [59600000, 59600031],
    "dev_summaries": summ,
    "selection": {"best_hold_arm": best_k, "best_n_ok": best["n_ok"],
                  "anchor_n_ok": anchor_n,
                  "rule": "best HOLD must be strictly > ANCHOR to earn blind TEST"},
    "test_run": False,
    "verdict": verdict,
    "facade_decision": ("保持段示范未在 DEV 严格超过 ANCHOR (%s %d/32 vs ANCHOR %d/32, "
                        "mean_cov 0.9062 vs 0.8946), 按预注册不进盲测, 诚实阴性; "
                        "对外 PushT 成绩保持 v448 的 19/20 (95%%); 保持段数据轴在"
                        "本配置内终结" % (best_k, best["n_ok"], anchor_n)),
    "mechanism_note": ("HOLD2_48K mean_max_cov 更高 (0.9062>0.8946) 但 n_ok 少 1; "
                       "失败集 seesaw (ANCHOR-only {59600015}, HOLD-only "
                       "{59600001,59600018}), 与 v443/v449p 同型: 数据/推理侧修正"
                       "只移动失败点, 不减少失败数 —— 与 v446 感知天花板诊断一致"),
    "capability_claim": False,
}
path = os.path.join(RES, "v453p_final_verdict.json")
with open(path, "w") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(json.dumps({k: out[k] for k in ("selection", "verdict", "facade_decision")},
                 indent=2, ensure_ascii=False))
print("[saved]", path)
