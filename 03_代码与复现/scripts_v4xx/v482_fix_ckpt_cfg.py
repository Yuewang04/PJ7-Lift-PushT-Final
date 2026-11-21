"""把 v449_train_hist.py 产出的 ckpt config 从 hist -> history，
使 single_env_rebuild/eval_pusht_temporal.py 能正确读出时序帧数。
只改 config 字段名，不动权重/归一化。可重复执行（幂等）。
"""
import sys
import torch

paths = sys.argv[1:]
for p in paths:
    ck = torch.load(p, map_location="cpu", weights_only=False)
    cfg = ck["config"]
    changed = False
    if "hist" in cfg and "history" not in cfg:
        cfg["history"] = int(cfg.pop("hist"))
        changed = True
    if "history" not in cfg:
        cfg["history"] = 1
        changed = True
    if changed:
        torch.save(ck, p)
    print("%s history=%s img_channels=%s changed=%s" % (
        p.split("/")[-1], cfg.get("history"), cfg.get("img_channels"), changed))
