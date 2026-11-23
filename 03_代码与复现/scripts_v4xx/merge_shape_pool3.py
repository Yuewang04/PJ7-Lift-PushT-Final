"""三形状混合池: cube50 + cylinder30 + rect30 = 110, 交错排序。"""
import os
import h5py

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SRC = {
    "cube": os.path.join(ROOT, "02_demos/lift_demos_cal3_wrist.hdf5"),
    "cyl": os.path.join(ROOT, "02_demos/lift_demos_cylinder.hdf5"),
    "rect": os.path.join(ROOT, "02_demos/lift_demos_rect.hdf5"),
}
DST = os.path.join(ROOT, "02_demos/lift_demos_mix3shape.hdf5")
FIELDS = ["obs/agentview_image", "obs/wrist_image", "obs/state", "obs/state_cal3", "actions"]

def collect(path, limit=None):
    out = []
    with h5py.File(path, "r") as f:
        names = sorted(f["data"].keys(), key=lambda x: int(x.split("_")[-1]))
        for name in names:
            g = f["data"][name]
            out.append(dict(fields={k: g[k][:] for k in FIELDS}, attrs=dict(g.attrs)))
            if limit and len(out) >= limit:
                break
    return out

pools = {tag: collect(path, 50 if tag == "cube" else None) for tag, path in SRC.items()}
print({k: len(v) for k, v in pools.items()})

merged = []
for i in range(max(len(v) for v in pools.values())):
    for tag in ("cube", "cyl", "rect"):
        if i < len(pools[tag]):
            merged.append((tag, pools[tag][i]))

with h5py.File(DST, "w") as f:
    gd = f.create_group("data")
    f.attrs["note"] = "3-shape mix cube50+cyl30+rect30; cal3 estimator shared train/infer"
    for k, v in pools.items():
        f.attrs["n_" + k] = len(v)
    for idx, (tag, rec) in enumerate(merged):
        g = gd.create_group("demo_%03d" % idx)
        for k, v in rec["fields"].items():
            g.create_dataset(k, data=v)
        for k, v in rec["attrs"].items():
            g.attrs[k] = v
        g.attrs["shape"] = tag
print("MERGED n=%d -> %s" % (len(merged), DST), flush=True)
