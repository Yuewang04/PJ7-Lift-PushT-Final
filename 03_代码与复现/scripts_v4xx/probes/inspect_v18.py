import json

d = json.load(open("/personal/wy/13_PJ7_Lift_ACT/test_v18_10.json"))
for r in d["rows"]:
    if r["seed"] in (60002, 60008):
        print(f"Seed {r['seed']}:")
        print(f"  stage: {r.get('stage')}, success: {r.get('success')}")
        print(f"  g0: {r.get('g0')}, g1: {r.get('g1')}")
        print(f"  grasp1_att: {r.get('grasp1_att')}")
        print(f"  stage_err: {r.get('stage_err')}, tail_staged: {r.get('tail_staged')}")
        print(f"  arm1_handle: {r.get('arm1_handle')}, arm0_grasp: {r.get('arm0_grasp')}")
        print(f"  h_rel: {r.get('h_rel')}")
