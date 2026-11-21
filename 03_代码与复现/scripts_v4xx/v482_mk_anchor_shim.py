import torch, hashlib, json, os
ROOT="/personal/wy/13_PJ7_Lift_ACT"
src=os.path.join(ROOT,"results/v455/pusht_cam_s2222.pt")
dst=os.path.join(ROOT,"results/v482/anchor_v455_cfgfix.pt")
ck=torch.load(src,map_location="cpu",weights_only=False)
cfg=dict(ck.get("config",{}))
print("orig_cfg_keys",sorted(cfg.keys()))
print("orig history=",cfg.get("history"),"hist=",cfg.get("hist"),"img_channels=",cfg.get("img_channels"))
sd=ck.get("model_state") or ck.get("state_dict") or ck.get("model")
first=[k for k,v in sd.items() if hasattr(v,'shape') and v.dim()==4][0]
print("first_conv",first,tuple(sd[first].shape))
cfg["history"]=2
cfg.setdefault("img_channels",6)
cfg["img_channels"]=6
ck["config"]=cfg
torch.save(ck,dst)
a=torch.load(src,map_location="cpu",weights_only=False)
b=torch.load(dst,map_location="cpu",weights_only=False)
sda=a.get("model_state") or a.get("state_dict") or a.get("model")
sdb=b.get("model_state") or b.get("state_dict") or b.get("model")
same=all(torch.equal(sda[k],sdb[k]) for k in sda) and set(sda)==set(sdb)
print("weights_identical",same,"n_tensors",len(sda))
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''):h.update(c)
    return h.hexdigest()
print("orig_sha",sha(src))
print("shim_sha",sha(dst))
