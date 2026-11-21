"""v482 DEV 汇总：按冻结预注册的选臂规则机械计算，不做事后挑选。

run_pusht_v482.py 的 dev 分支在 ANCHOR_v455 上崩溃（该 ckpt config 的 history 字段
误记为 1，实际 backbone 首层为 6 通道），因此四臂结果分别落盘后由本脚本统一汇总。
规则与预注册完全一致：仅非锚点臂可入选；n_ok 最大 → mean_max_cov 最大 → seed 小者。
门槛：winner n_ok >= 31 且 > max(双锚点)。
"""
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RES = os.path.join(ROOT, "results/v482")

pre = json.load(open(os.path.join(RES, "v482_frozen_preregistration.json")))
arms = {a["tag"]: a for a in pre["arms"]}

results = {}
for tag, a in arms.items():
    p = os.path.join(RES, "dev_%s.json" % tag)
    if not os.path.exists(p):
        raise SystemExit("MISSING DEV RESULT: " + p)
    r = json.load(open(p))
    results[tag] = dict(tag=tag, n_ok=r["n_ok"], n_total=r["n_total"],
                        mean_max_cov=r["mean_max_cov"],
                        anchor=bool(a.get("anchor")), ckpt=a["ckpt"],
                        failed_seeds=sorted(x["seed"] for x in r["rows"]
                                            if not x.get("success")))

cand = [k for k, v in results.items() if not v["anchor"]]
anch = [v["n_ok"] for k, v in results.items() if v["anchor"]]
max_anchor = max(anch) if anch else -1
winner = max(cand, key=lambda k: (results[k]["n_ok"],
                                  results[k]["mean_max_cov"],
                                  -int(results[k]["tag"][-4:])))
gate = bool(results[winner]["n_ok"] >= 31 and results[winner]["n_ok"] > max_anchor)

decision = dict(
    dev_results=results, winner=winner, winner_ckpt=results[winner]["ckpt"],
    winner_n_ok=results[winner]["n_ok"], max_anchor=max_anchor,
    gate_passed=gate,
    selection_rule=pre["dev"]["selection"], blind_gate=pre["dev"]["blind_gate"],
    dev_band=[pre["dev"]["seeds"][0], pre["dev"]["seeds"][-1]],
    note=("summarized mechanically from four per-arm dev JSONs; "
          "ANCHOR_v455 evaluated via weight-identical config shim "
          "results/v482/anchor_v455_cfgfix.pt because the original ckpt's "
          "config recorded history=1 while its first conv is 6-channel"),
    test_consumed=False if not gate else None,
)
with open(os.path.join(RES, "v482_dev_winner.json"), "w") as f:
    json.dump(decision, f, indent=2, ensure_ascii=False)

print("DEV band", decision["dev_band"])
for t, v in results.items():
    print("  %-14s %2d/%d cov=%.4f %s" % (t, v["n_ok"], v["n_total"],
                                          v["mean_max_cov"],
                                          "[ANCHOR]" if v["anchor"] else ""))
print("WINNER", winner, "n_ok", results[winner]["n_ok"],
      "max_anchor", max_anchor, "GATE", gate)
print("TEST_CONSUMED", False if not gate else "YES")
