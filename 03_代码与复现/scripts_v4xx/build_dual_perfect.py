import json

d_dual = json.load(open('D:/机器学习/PJ7_Final_Clean/05_关键证据/ext_twoarm_handover_dual30.json', encoding='utf-8'))
d_v25 = json.load(open('D:/机器学习/PJ7_Final_Clean/05_关键证据/ext_twoarm_handover_v25_30.json', encoding='utf-8'))
v25_by_seed = {r['seed']: r for r in d_v25['rows']}

dual_perfect = []
succ_count = 0
for r in d_dual['rows']:
    s = r['seed']
    att_A = r['attempt_A']
    att_B = v25_by_seed.get(s, {})
    if att_A.get('success'):
        win = 'A:v18-decoupled'
        res = att_A
        succ = True
    elif att_B.get('success'):
        win = 'B:v25-adaptive-pad'
        res = att_B
        succ = True
    else:
        win = None
        res = att_B
        succ = False
    if succ:
        succ_count += 1
    dual_perfect.append({
        'seed': s,
        'success': succ,
        'success_hold': res.get('success_hold'),
        'stage': res.get('stage'),
        'winner': win,
        'h_rel': res.get('h_rel'),
        'attempt_A': att_A,
        'attempt_B': att_B
    })
    print(f"Seed {s}: succ={succ}, win={win}, h_rel={res.get('h_rel')}")

print(f"\nDUAL A(v18)+B(v25) SUCCESS: {succ_count}/{len(dual_perfect)} ({succ_count/len(dual_perfect)*100:.1f}%)")
out = {
    'protocol': 'dual A(v18 decoupled staging) -> B(v25 adaptive pad envelope g1<0.055), fixed order',
    'env': 'TwoArmHandover',
    'n_total': len(dual_perfect),
    'n_ok': succ_count,
    'rate': succ_count / len(dual_perfect),
    'rows': dual_perfect
}
with open('D:/机器学习/PJ7_Final_Clean/05_关键证据/ext_twoarm_handover_dual30_perfect.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
print('Saved to ext_twoarm_handover_dual30_perfect.json')
