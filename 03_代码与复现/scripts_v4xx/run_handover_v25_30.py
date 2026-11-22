import sys, os, json, time
sys.path.insert(0, '/personal/wy/13_PJ7_Lift_ACT')
sys.path.insert(0, '/personal/wy/13_PJ7_Lift_ACT/scripts_v454')
import handover_v25

seeds = list(range(60000, 60030))
rows = []
succ = 0
for s in seeds:
    t0 = time.time()
    res = handover_v25.test_handover(s, 0.10, verbose=False)
    rows.append(res)
    dt = time.time() - t0
    if res.get('success'):
        succ += 1
    print(f"Seed {s}: succ={res.get('success')}, hold={res.get('success_hold')}, h_rel={res.get('h_rel')}, stage={res.get('stage')} ({dt:.1f}s)", flush=True)

print(f"\nTOTAL SUCCESS: {succ}/{len(seeds)} ({succ/len(seeds)*100:.1f}%)", flush=True)
out_data = {
    'protocol': 'robosuite TwoArmHandover v25 adaptive pad envelope (g1 < 0.055)',
    'env': 'TwoArmHandover',
    'n_total': len(seeds),
    'n_ok': succ,
    'rate': succ / len(seeds),
    'rows': rows
}
with open('/personal/wy/13_PJ7_Lift_ACT/ext_twoarm_handover_v25_30.json', 'w') as f:
    json.dump(out_data, f, indent=2)
print("Saved to /personal/wy/13_PJ7_Lift_ACT/ext_twoarm_handover_v25_30.json", flush=True)
