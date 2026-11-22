import json

d = json.load(open("05_关键证据/ext_shape_rect_60.json"))
fails = [r for r in d["rollouts"] if not r["success"]]
print(f"Failed seeds count: {len(fails)}")
for r in fails:
    print(f"Seed {r['seed']}: lift={r['max_lift']}, hold={r['max_hold']}, dist={r['final_grasp_dist']}, fail={r['failure']}")
