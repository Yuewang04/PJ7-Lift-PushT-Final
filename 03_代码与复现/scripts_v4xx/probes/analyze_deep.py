import json, math
base='D:/机器学习/PJ7_Final_Clean/05_关键证据/'
# 1) cube/cylinder 成功局 gf 分布
for f in ['shape_gripfb_freshband_cube.json','shape_baseline_freshband_rect.json','shape_gripfb_oldband_rect.json','shape_gripfb_freshband_rect.json']:
    d=json.load(open(base+f,encoding='utf-8')); rows=d['rollouts']
    oks=[r for r in rows if r['success']]; bad=[r for r in rows if not r['success']]
    print('===',f,'ok',len(oks),'bad',len(bad))
    if oks: print('  OK gf mean %.4f range %.4f-%.4f gd %.4f'%(sum(r['final_gripper_width'] for r in oks)/len(oks),min(r['final_gripper_width'] for r in oks),max(r['final_gripper_width'] for r in oks),sum(r['final_grasp_dist'] for r in oks)/len(oks)))
    if bad: print('  XX gf mean %.4f range %.4f-%.4f gd %.4f'%(sum(r['final_gripper_width'] for r in bad)/len(bad),min(r['final_gripper_width'] for r in bad),max(r['final_gripper_width'] for r in bad),sum(r['final_grasp_dist'] for r in bad)/len(bad)))
# 2) rect 所有局按 x/y/yawmod 分层
print('\n=== rect old+fresh 全量 x/y/yaw 分析 ===')
for f in ['shape_gripfb_oldband_rect.json','shape_gripfb_freshband_rect.json']:
    d=json.load(open(base+f,encoding='utf-8'))
    print('--',f)
    for r in sorted(d['rollouts'],key=lambda r:r['seed']):
        x,y,z,yaw=r['locked_pose']; ym=(yaw+math.pi/2)%math.pi-math.pi/2
        print(' %s x=%+.3f y=%+.3f yawmod=%+.3f %s lift=%.3f steps=%d'%(r['seed'],x,y,ym,'OK' if r['success'] else 'XX',r['max_lift'],r['steps']))
