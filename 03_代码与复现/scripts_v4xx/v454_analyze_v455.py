import json
import os
ROOT = "/personal/wy/13_PJ7_Lift_ACT"
d = json.load(open(os.path.join(ROOT, "results/v455/v455_blind_test.json")))
print("n_ok", d["n_ok"], "mean_max_cov", d["mean_max_cov"])
print("failed:", [r["seed"] for r in d["rows"] if not r["success"]])
for r in d["rows"]:
    if r["seed"] == 10005:
        print("10005 detail:", r)
v448 = json.load(open(os.path.join(
    ROOT, "final_submission/03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json")))
rows448 = {r["seed"]: r for r in v448["results"]["act_pusht_v448_temp2_48k_h2"]["rows"]}
print("--- per-seed delta (v455 vs v448) ---")
fixed, broke = [], []
for r in d["rows"]:
    b = rows448[r["seed"]]
    dc = r["max_cov"] - b["max_cov"]
    flag = ""
    if r["success"] and not b["success"]:
        flag = "  FIXED"
        fixed.append(r["seed"])
    elif not r["success"] and b["success"]:
        flag = "  BROKE"
        broke.append(r["seed"])
    print(r["seed"], "v455", int(r["success"]), round(r["max_cov"], 3),
          "v448", int(b["success"]), round(b["max_cov"], 3), "dc%+.3f" % dc, flag)
print("FIXED", fixed, "BROKE", broke)
