import json

d = json.load(open("05_关键证据/ext_pusht_randinit_300.json"))
rows = d["rows"]
fails = [r for r in rows if not r["success"]]
print(f"Total fails: {len(fails)}")

c_high = [r for r in fails if r["max_cov"] >= 0.85]
c_med = [r for r in fails if 0.75 <= r["max_cov"] < 0.85]
c_low = [r for r in fails if r["max_cov"] < 0.75]

print(f"max_cov >= 0.85: {len(c_high)}")
print(f"0.75 <= max_cov < 0.85: {len(c_med)}")
print(f"max_cov < 0.75: {len(c_low)}")

for r in c_high[:10]:
    print(f"Seed {r['seed']}: max_cov={r['max_cov']}, final_cov={r['final_cov']}, dist={r['final_dist']}, ang={r['final_ang']}, hold={r['hold']}")
