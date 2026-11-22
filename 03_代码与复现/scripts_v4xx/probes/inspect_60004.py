import json

d = json.load(open("/personal/wy/13_PJ7_Lift_ACT/test_v18_all10.json"))
r4 = [r for r in d["rows"] if r["seed"] == 60004][0]
for k, v in r4.items():
    print(f"  {k}: {v}")
