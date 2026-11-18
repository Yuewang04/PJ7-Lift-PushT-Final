"""v451 标定拟合: 桌面平面单应变换 vs 二次多项式, 5 折交叉验证选模型。

物理依据: 方块始终静置于桌面, 中心高度 z 近似常数 (实测 std 0.6mm, 见下)。
因此像素中心 (u,v) -> 桌面坐标 (x,y) 是严格的单应 (projective) 映射,
而 "相机射线 + 常数等效焦距" 的近似正是残余 2cm 误差的来源。

所有拟合样本来自训练侧 seed 5000-5599, 与 DEV / 测试集不相交; 真值只用于拟合。
"""
import json
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "results", "v451", "v451_calib_samples.json")
DST = os.path.join(ROOT, "results", "v451", "v451_cal_fit.json")


def quad_feats(u, v, a, u0, v0, a0):
    un, vn, an = (u - u0) / 100.0, (v - v0) / 100.0, (a - a0) / 500.0
    return np.stack([np.ones_like(un), un, vn, an, un * vn, un ** 2, vn ** 2,
                     an ** 2, un * an, vn * an], 1)


def fit_homography(un, vn, xy, lam=1e-6):
    """标准 8 参数 DLT: H = [[h1,h2,h3],[h4,h5,h6],[h7,h8,1]]。"""
    n = len(un)
    A = np.zeros((2 * n, 8))
    b = np.zeros(2 * n)
    A[0::2, 0] = un
    A[0::2, 1] = vn
    A[0::2, 2] = 1.0
    A[0::2, 6] = -un * xy[:, 0]
    A[0::2, 7] = -vn * xy[:, 0]
    b[0::2] = xy[:, 0]
    A[1::2, 3] = un
    A[1::2, 4] = vn
    A[1::2, 5] = 1.0
    A[1::2, 6] = -un * xy[:, 1]
    A[1::2, 7] = -vn * xy[:, 1]
    b[1::2] = xy[:, 1]
    reg = lam * np.eye(8)
    reg[2, 2] = 0.0
    reg[5, 5] = 0.0
    return np.linalg.solve(A.T @ A + reg, A.T @ b)


def apply_homography(h, un, vn):
    den = h[6] * un + h[7] * vn + 1.0
    x = (h[0] * un + h[1] * vn + h[2]) / den
    y = (h[3] * un + h[4] * vn + h[5]) / den
    return np.stack([x, y], 1)


def fit_all(u, v, a, xy, z, u0, v0, a0, lam_h=1e-6, lam_q=1e-3):
    un, vn = (u - u0) / 100.0, (v - v0) / 100.0
    h = fit_homography(un, vn, xy, lam_h)
    res = xy - apply_homography(h, un, vn)
    Xq = quad_feats(u, v, a, u0, v0, a0)[:, [0, 1, 2, 5, 6, 7]]  # 1,u,v,u2,v2,a2
    Wq = np.linalg.solve(Xq.T @ Xq + lam_q * np.eye(Xq.shape[1]), Xq.T @ res)
    return dict(h=h, Wq=Wq, u0=u0, v0=v0, a0=a0, z_const=float(z.mean()))


def predict(p, u, v, a, mode):
    un, vn = (u - p["u0"]) / 100.0, (v - p["v0"]) / 100.0
    xy = apply_homography(p["h"], un, vn)
    if mode == "homog+quad":
        Xq = quad_feats(u, v, a, p["u0"], p["v0"], p["a0"])[:, [0, 1, 2, 5, 6, 7]]
        xy = xy + Xq @ p["Wq"]
    return xy


def main():
    d = json.load(open(SRC))
    R = np.asarray(d["rows"], dtype=np.float64)
    u, v, a = R[:, 1], R[:, 2], R[:, 3]
    xy, z = R[:, 4:6], R[:, 6]
    u0, v0, a0 = u.mean(), v.mean(), a.mean()
    print(f"samples={len(R)}  z mean={z.mean():.5f} std={z.std():.6f} "
          f"range={z.min():.5f}..{z.max():.5f}")

    rng = np.random.default_rng(0)
    folds = np.array_split(rng.permutation(len(R)), 5)
    names = ["quad", "homog", "homog+quad"]
    errs = {k: [] for k in names}
    zerr = []
    for f in range(5):
        te = folds[f]
        tr = np.concatenate([folds[i] for i in range(5) if i != f])
        Xtr, Xte = (quad_feats(u[tr], v[tr], a[tr], u0, v0, a0),
                    quad_feats(u[te], v[te], a[te], u0, v0, a0))
        Wq = np.linalg.solve(Xtr.T @ Xtr + 1e-3 * np.eye(Xtr.shape[1]), Xtr.T @ xy[tr])
        p = fit_all(u[tr], v[tr], a[tr], xy[tr], z[tr], u0, v0, a0)
        preds = {"quad": Xte @ Wq,
                 "homog": predict(p, u[te], v[te], a[te], "homog"),
                 "homog+quad": predict(p, u[te], v[te], a[te], "homog+quad")}
        for k in names:
            errs[k].append(np.linalg.norm(preds[k] - xy[te], axis=1))
        zerr.append(np.abs(z[te] - p["z_const"]))

    cv = {}
    for k in names:
        e = np.concatenate(errs[k])
        cv[k] = dict(mean=float(e.mean()), p90=float(np.percentile(e, 90)),
                     max=float(e.max()))
        print(f"  {k:11s} xy CV mean={e.mean()*100:.3f}cm "
              f"p90={np.percentile(e,90)*100:.3f}cm max={e.max()*100:.3f}cm")
    ze = np.concatenate(zerr)
    print(f"  z=const     CV mean={ze.mean()*1000:.3f}mm max={ze.max()*1000:.3f}mm")

    best = min(names, key=lambda k: cv[k]["mean"])
    p = fit_all(u, v, a, xy, z, u0, v0, a0)
    X_full = quad_feats(u, v, a, u0, v0, a0)
    W_quad = np.linalg.solve(X_full.T @ X_full + 1e-3 * np.eye(X_full.shape[1]),
                             X_full.T @ xy)
    out = dict(model=best, cv=cv,
               z=dict(mode="const", const=p["z_const"],
                      cv_mean_mm=float(ze.mean() * 1000),
                      cv_max_mm=float(ze.max() * 1000)),
               norm=dict(u0=float(u0), v0=float(v0), a0=float(a0)),
               h=p["h"].tolist(), Wq=p["Wq"].tolist(),
               W_quad=W_quad.tolist(),
               n=int(len(R)), seed_range=d["seed_range"])
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"[done] model={best} -> {DST}")


if __name__ == "__main__":
    main()
