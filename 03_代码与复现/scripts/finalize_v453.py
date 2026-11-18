"""v453 闭合: 100 局扩带最终裁决 (cal4 线终结与否)。

按冻结预注册 decision_rule: 扩带 p<0.05 才集成 cal4; 否则 negative_final,
cal4 线终结, 对外永久保持 v450 18/20。合并两轮的事后探索性分析只作披露,
不触发任何集成 (防 p-hacking 终结条款)。
"""
import json
import os
from math import comb

BASE = "/personal/wy/13_PJ7_Lift_ACT"
EVAL = os.path.join(BASE, "04_eval")
RES = os.path.join(BASE, "results", "v453")


def by_seed(fn):
    d = json.load(open(os.path.join(EVAL, fn)))
    return {r["seed"]: 1 if r["success"] else 0 for r in d["rollouts"]}


def exact_p(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = max(w, l)
    return min(1.0, sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n * 2)


def paired(a, b, seeds):
    w = sum(1 for s in seeds if a[s] == 1 and b[s] == 0)
    l = sum(1 for s in seeds if a[s] == 0 and b[s] == 1)
    return w, l, exact_p(w, l)


c4 = by_seed("v453_cal4_band100.json")
c3 = by_seed("v453_cal3_band100.json")
band = sorted(c4)
w, l, p = paired(c4, c3, band)

out = {
    "round": "v453",
    "frozen_preregistration_sha256": open(os.path.join(
        RES, "v453_frozen_preregistration_SHA256.txt")).read().strip(),
    "primary_band": band,
    "results": {"cal4_s4444": sum(c4.values()), "cal3_native": sum(c3.values()),
                "n": len(band)},
    "failures": {"cal4_s4444": sorted(s for s in band if not c4[s]),
                 "cal3_native": sorted(s for s in band if not c3[s])},
    "paired": {"win": w, "lose": l,
               "exact_binomial_two_sided_p": round(p, 4)},
    "exploratory_posthoc": {
        "note": "合并 v452 (40 局, 4-0) 与 v453 (100 局) 的事后分析: 8-1, "
                "p=%.4f —— 仅供披露, 按预注册终结条款不触发任何集成" % round(
                    exact_p(8, 1), 4),
        "merged_discordant": "8 win / 1 lose",
        "merged_p": round(exact_p(8, 1), 4)},
    "decision_rule": "authority 需扩带严格更优且 win>lose 且 p<0.05; 否则 negative_final",
    "verdict": "AUTHORITY_CAL4" if (sum(c4.values()) > sum(c3.values())
                                    and w > l and p < 0.05) else "NEGATIVE_FINAL",
    "facade_decision": None,
    "capability_claim": False,
}
if out["verdict"] == "NEGATIVE_FINAL":
    out["facade_decision"] = ("按预注册终结条款: cal4 线终结 (140 局全新种子累计 discordant "
                              "8-1 仍不足以在单一预注册带内过显著), 对外 Lift 成绩永久保持 "
                              "v450 的 18/20 (90%), 不再扩大样本量重试")

os.makedirs(RES, exist_ok=True)
path = os.path.join(RES, "v453_final_verdict.json")
with open(path, "w") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(json.dumps(out, indent=2, ensure_ascii=False))
print("[saved]", path)
