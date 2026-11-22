import json

d = json.load(open("/personal/wy/13_PJ7_Lift_ACT/results_v18_30.json"))
print(f"Total: {d['n_total']}, n_ok: {d['n_ok']}, rate: {d['n_ok']/d['n_total']*100:.1f}%")
print("Per-seed results:")
for r in d["rows"]:
    print(f"  Seed {r['seed']}: succ={r.get('success')}, stage={r.get('stage')}, h_rel={r.get('h_rel')}")
