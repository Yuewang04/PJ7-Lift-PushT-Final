#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""单一环境重做的只读诊断：在指定 seed 上跑一遍脚本 oracle，打印 coverage / 距离 / 朝向与是否成功。

用法：python 00_probe_pusht.py [seed]；默认 seed=10000。无写文件、无训练，只验证策略能否在同一 robosuite/MuJoCo 环境内推动 T 形物体。
"""
import os, sys, numpy as np
from common_single import make_pusht_env, set_seed, get_state
from pusht_policy import ScriptedPushT
env = make_pusht_env()
set_seed(env, int(sys.argv[1]) if len(sys.argv)>1 else 10000)
obs = env.reset()
pol = ScriptedPushT(verbose=True)
for t in range(240):
    a = pol.act(obs, env)
    obs, r, done, info = env.step(a)
cov, dist, ang = env.coverage()
print("PROBE_DONE cov=%.4f dist=%.4f ang=%.4f success=%s" % (cov, dist, ang, env._check_success()))
env.close()
