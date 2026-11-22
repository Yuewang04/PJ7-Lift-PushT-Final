import json

d = json.load(open("/personal/wy/13_PJ7_Lift_ACT/test_v18_all10.json"))
for r in d["rows"]:
    print(f"Seed {r['seed']}: success={r.get('success')}, stage={r.get('stage')}, g1={r.get('g1')}, h_rel={r.get('h_rel')}")
