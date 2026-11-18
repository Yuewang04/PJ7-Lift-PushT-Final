"""v452 闭合：单应标定 cal4 主带判定 + 锚点跨条件测量修正披露。

背景: v452_primary.json 中锚点臂被灌 cal4 特征 (tracker=cal4), 属跨条件
测量, 其锚点成绩不作数。已用原生管线重测: cal3 用 v450_eval.py
(tracker=cal3), v3c 用 v449_eval_parallel.py (tracker=call)。本脚本汇总
原生配对统计并按冻结预注册 decision_rule 出判定。
"""
import json
import os
import sys
from math import comb

BASE = "/personal/wy/13_PJ7_Lift_ACT"
EVAL = os.path.join(BASE, "04_eval")
RES = os.path.join(BASE, "results", "v452")

PRIM_BAND = list(range(9300, 9340))
SEC_BAND = list(range(9000, 9020))


def load(fn):
    with open(os.path.join(EVAL, fn)) as f:
        return json.load(f)


def by_seed(d, name=None, n=None):
    """按 name 过滤 (method 字段) 或按前 n 条分块取 seed->success 映射。"""
    rows = d["rollouts"]
    if name is not None:
        rows = [r for r in rows if r.get("method") == name]
    elif n is not None:
        rows = rows[:n]
    return {r["seed"]: 1 if r["success"] else 0 for r in rows}


def exact_binom_two_sided(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = max(w, l)
    return min(1.0, sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n * 2)


def paired(a, b, seeds):
    w = sum(1 for s in seeds if s in a and s in b and a[s] == 1 and b[s] == 0)
    l = sum(1 for s in seeds if s in a and s in b and a[s] == 0 and b[s] == 1)
    return w, l, exact_binom_two_sided(w, l)


def main():
    prim = load("v452_primary.json")
    a3p = load("v452_anchor_cal3_prim.json")
    a3s = load("v452_anchor_cal3_sec.json")
    sec = load("v452_secondary.json")
    a3c = load("v452_anchor_v3c_native.json")

    # 原生臂成绩
    cal4_p = by_seed(prim, name="cal4_s4444")
    cal4_s = by_seed(sec, name="cal4_s4444")
    cal3_p = by_seed(a3p, name="cal3_native")
    cal3_s = by_seed(a3s, name="cal3_native")
    v3c_p = by_seed(a3c, name="v3c_native_prim")
    v3c_s = by_seed(a3c, name="v3c_native_sec")

    # 被污染的跨条件测量 (仅留档, 不作数)
    contam = {
        "note": "v452_primary/secondary 中锚点臂运行时被灌 cal4 特征 "
                "(tracker=cal4), 属跨条件测量, 以下数字不作判定依据",
        "ANCHOR_cal3_s1111_prim_tracker_cal4": 36,
        "ANCHOR_v3c_s1111_prim_tracker_cal4": 27,
        "ANCHOR_cal3_s1111_sec_tracker_cal4": 19,
        "ANCHOR_v3c_s1111_sec_tracker_cal4": 9,
    }

    out = {"round": "v452", "frozen_preregistration_sha256":
           open(os.path.join(RES, "v452_frozen_preregistration_SHA256.txt")).read().strip(),
           "bands": {"primary": PRIM_BAND, "secondary": SEC_BAND},
           "native_arm_results": {
               "cal4_s4444": {"prim": sum(cal4_p[s] for s in PRIM_BAND), "sec": sum(cal4_s[s] for s in SEC_BAND)},
               "cal3_native": {"prim": sum(cal3_p[s] for s in PRIM_BAND), "sec": sum(cal3_s[s] for s in SEC_BAND)},
               "v3c_native": {"prim": sum(v3c_p[s] for s in PRIM_BAND), "sec": sum(v3c_s[s] for s in SEC_BAND)},
           },
           "primary_failures": {
               "cal4_s4444": [s for s in PRIM_BAND if not cal4_p[s]],
               "cal3_native": [s for s in PRIM_BAND if not cal3_p[s]],
               "v3c_native": [s for s in PRIM_BAND if not v3c_p[s]],
           },
           "secondary_failures": {
               "cal4_s4444": [s for s in SEC_BAND if not cal4_s[s]],
               "cal3_native": [s for s in SEC_BAND if not cal3_s[s]],
               "v3c_native": [s for s in SEC_BAND if not v3c_s[s]],
           },
           "contaminated_measurements_discarded": contam,
           "native_pipeline_checks": {
               "cal3_native_sec_reproduces_v450_blind": sum(cal3_s[s] for s in SEC_BAND) == 18
               and [s for s in SEC_BAND if not cal3_s[s]] == [9003, 9010],
               "v3c_native_sec_matches_authoritative_16_of_20": sum(v3c_s[s] for s in SEC_BAND) == 16,
           }}

    # 主判定: cal4 vs cal3 原生, 主带配对
    w, l, p = paired(cal4_p, cal3_p, PRIM_BAND)
    out["primary_paired_cal4_vs_cal3_native"] = {
        "win": w, "lose": l, "exact_binomial_two_sided_p": round(p, 4)}
    # 官方带机制核对配对
    w2, l2, p2 = paired(cal4_s, cal3_s, SEC_BAND)
    out["secondary_paired_cal4_vs_cal3_native"] = {
        "win": w2, "lose": l2, "exact_binomial_two_sided_p": round(p2, 4),
        "note": "官方测试集第三次使用, 仅作可比性与机制核对, 不参与判定"}

    sr = sum(cal4_p[s] for s in PRIM_BAND) / len(PRIM_BAND)
    strong = sr >= 0.95 and p < 0.05
    improvement = sr > sum(cal3_p[s] for s in PRIM_BAND) / len(PRIM_BAND) and p < 0.05
    verdict = "STRONG" if strong else ("IMPROVEMENT" if improvement else "NEGATIVE")
    out["decision_rule"] = {"threshold": "primary>=0.95 且配对 p<0.05 -> STRONG; "
                            "严格优于 cal3 且 p<0.05 -> IMPROVEMENT; 否则 NEGATIVE",
                            "primary_success_rate": round(sr, 4),
                            "paired_p": round(p, 4),
                            "verdict": verdict}
    out["facade_decision"] = ("按预注册 NEGATIVE: cal4 未达配对显著性 (4-0 方向一致但 "
                              "n=40 功效不足, p=0.125), 对外 Lift 成绩保持 v450 18/20; "
                              "cal4 39/40、官方带 20/20 仅作机制证据留档")
    out["capability_claim"] = False

    os.makedirs(RES, exist_ok=True)
    path = os.path.join(RES, "v452_final_verdict.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    print("[saved]", path)


if __name__ == "__main__":
    sys.exit(main())
