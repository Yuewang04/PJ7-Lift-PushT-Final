import json, math
base = 'D:/机器学习/PJ7_Final_Clean/05_关键证据/'
for f in ['shape_gripfb_oldband_rect.json','shape_gripfb_freshband_rect.json','shape_baseline_freshband_rect.json']:
    d = json.load(open(base+f,encoding='utf-8'))
    rows = d['rollouts']
    par = [r for r in rows if abs(math.cos(r['locked_pose'][3]))>0.9]
    ok = [r for r in par if r['success']]; bad=[r for r in par if not r['success']]
    print('===',f,'parallel',len(ok),'/',len(par))
    for r in sorted(par,key=lambda r:-r['max_lift']):
        yaw=r['locked_pose'][3]
        fmt=lambda v: ('NA' if v is None else str(v))
        print(' %s yaw=%+.3f cos=%+.3f %s lift=%.3f hold=%d gf=%.3f gd=%.3f steps=%d trig=%s forced=%s fail=%s'%(
          r['seed'],yaw,math.cos(yaw),'OK' if r['success'] else 'XX',
          r['max_lift'],r['max_hold'],r['final_gripper_width'],r['final_grasp_dist'],r['steps'],
          fmt(r.get('grip_fb_trigger_step')),fmt(r.get('grip_fb_forced_steps')),r.get('failure')))
    print()
