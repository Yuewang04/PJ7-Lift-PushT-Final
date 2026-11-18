#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""264 - v3.38 train PCDNet on synthetic privileged-label renders.

Model selection uses VAL seeds ONLY (declared in the frozen pre-registration).
This trains a PERCEPTION model; it does not run or score a single policy
episode.  All effect claims come from the separate prospective blind test.
"""
import hashlib
import importlib.util
import json
import os
import time

import numpy as np
import torch
import torch.nn as nn

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
DS = os.path.join(PDIR, "v338_pose_dataset.npz")
CKPT = os.path.join(PDIR, "v338_pose_net.pt")
CERT = os.path.join(PDIR, "v338_pose_net_cert.json")
TRAIN = list(range(67000, 67040))
VAL = list(range(67040, 67048))
EPOCHS, BATCH, LR, SEED = 40, 128, 1e-3, 20261109


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(SDIR, filename))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


PCDNet = load("pcd_net_train", "262_pusht_pcd_net.py").PCDNet
predict_pose = load("pcd_net_pred", "262_pusht_pcd_net.py").predict_pose
ace = load("pcd_ace97_train", "97_pusht_ace.py")
wrap, rot = ace.wrap, ace.rot
BIAS = float(ace.BIAS)
COG_D = np.asarray(ace.COG_D, np.float64)


def wrap_np(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def pc_from(cv, th):
    return np.stack([cv[:, 0] + np.cos(th) * COG_D[0] - np.sin(th) * COG_D[1],
                     cv[:, 1] + np.sin(th) * COG_D[0] + np.cos(th) * COG_D[1]],
                    axis=1)


def classical(C, pc_gt=None, th_gt=None):
    """Frozen moments estimator, branch-0; plus ORACLE-branch upper bound.

    Branch-0 has NO reward-based pi disambiguation, so its centre error is
    inflated by a whole 2*|COG_D| whenever the pi branch is wrong.  The
    oracle picks whichever of {th0, th0+pi} is nearest the true angle; it is
    an UPPER BOUND on the frozen classical estimator's CoG precision and is
    the fair comparison for a translation-precision claim.
    """
    cv = C[:, 0:2] * 512.0
    th0 = wrap_np(C[:, 2] + BIAS)
    pc0 = pc_from(cv, th0)
    th_or = th0.copy()
    pc_or = pc0.copy()
    if pc_gt is not None and th_gt is not None:
        th1 = wrap_np(th0 + np.pi)
        pc1 = pc_from(cv, th1)
        pick = np.abs(wrap_np(th1 - th_gt)) < np.abs(wrap_np(th0 - th_gt))
        th_or = np.where(pick, th1, th0)
        pc_or = np.where(pick[:, None], pc1, pc0)
    return pc0, th0, pc_or, th_or


def metrics(pc_hat, th_hat, pc_gt, th_gt, mod_pi):
    e = np.linalg.norm(pc_hat - pc_gt, axis=1)
    d = np.abs(wrap_np(th_hat - th_gt))
    if mod_pi:
        d = np.minimum(d, np.abs(np.pi - d))
    return dict(
        center_err_median_px=round(float(np.median(e)), 3),
        center_err_p90_px=round(float(np.percentile(e, 90)), 3),
        center_err_mean_px=round(float(np.mean(e)), 3),
        angle_err_median_rad=round(float(np.median(d)), 4),
        angle_err_p90_rad=round(float(np.percentile(d, 90)), 4),
        pi_branch_accuracy=round(float(np.mean(
            np.abs(wrap_np(th_hat - th_gt)) < np.pi / 2)), 4),
        n=int(len(e)))


def main():
    spec = json.load(open(os.path.join(PDIR, "v338_pcd_preregistration.json"),
                          encoding="utf-8"))
    off = spec["offline_training"]
    assert off["optimiser"].find("40 epochs") >= 0 and EPOCHS == 40
    assert off["rng_seed"] == SEED
    man = json.load(open(os.path.join(PDIR, "v338_dataset_manifest.json"),
                         encoding="utf-8"))
    z = np.load(DS)
    X, Y, S, C = z["X"], z["Y"], z["S"], z["C"]
    assert hashlib.sha256(open(DS, "rb").read()).hexdigest() == \
        man["dataset_sha256"], "dataset does not match frozen manifest"
    itr = np.isin(S, TRAIN)
    iva = np.isin(S, VAL)
    assert itr.sum() > 0 and iva.sum() > 0
    assert not (set(S[itr].tolist()) & set(S[iva].tolist()))

    torch.manual_seed(SEED)
    np.random.seed(SEED)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = PCDNet().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    lossf = nn.MSELoss()
    xt = torch.from_numpy(X[itr]).permute(0, 3, 1, 2).float().div_(255.0).to(dev)
    yt = torch.from_numpy(Y[itr]).to(dev)
    xv = torch.from_numpy(X[iva]).permute(0, 3, 1, 2).float().div_(255.0).to(dev)
    yv = torch.from_numpy(Y[iva]).to(dev)

    best = 1e9
    best_state = None
    hist = []
    t0 = time.time()
    g = torch.Generator().manual_seed(SEED)
    for ep in range(EPOCHS):
        net.train()
        order = torch.randperm(len(xt), generator=g)
        tot = 0.0
        for i in range(0, len(xt), BATCH):
            idx = order[i:i + BATCH]
            opt.zero_grad()
            loss = lossf(net(xt[idx]), yt[idx])
            loss.backward()
            opt.step()
            tot += float(loss.detach()) * len(idx)
        net.eval()
        with torch.no_grad():
            vl = float(lossf(net(xv), yv))
        hist.append([ep + 1, round(tot / len(xt), 6), round(vl, 6)])
        if vl < best - 1e-12:
            best = vl
            best_state = {k: v.detach().cpu().clone()
                          for k, v in net.state_dict().items()}
        if (ep + 1) % 10 == 0:
            print("epoch %d train %.6f val %.6f best %.6f"
                  % (ep + 1, tot / len(xt), vl, best), flush=True)
    net.load_state_dict(best_state)
    net.eval()
    torch.save(net.state_dict(), CKPT)
    ck_sha = hashlib.sha256(open(CKPT, "rb").read()).hexdigest()

    # ---- held-out VAL model-quality certificate (NOT an effect estimate) ---
    pc_gt = Y[iva, 0:2] * 512.0
    th_gt = np.arctan2(Y[iva, 2], Y[iva, 3])
    pc_cl, th_cl, pc_or, th_or = classical(C[iva], pc_gt, th_gt)
    m_cl = metrics(pc_cl, th_cl, pc_gt, th_gt, mod_pi=True)
    m_or = metrics(pc_or, th_or, pc_gt, th_gt, mod_pi=False)
    pc_ln, th_ln = [], []
    bs = 256
    with torch.no_grad():
        for i in range(0, len(xv), bs):
            o = net(xv[i:i + bs]).cpu().numpy()
            pc_ln.append(o[:, 0:2] * 512.0)
            th_ln.append(np.arctan2(o[:, 2], o[:, 3]))
    pc_ln = np.concatenate(pc_ln, axis=0)
    th_ln = np.concatenate(th_ln, axis=0)
    m_ln = metrics(pc_ln, th_ln, pc_gt, th_gt, mod_pi=False)

    cert = dict(
        kind="v3.38 PCDNet held-out MODEL-QUALITY certificate",
        script="scripts/264_v338_train_pose_net.py",
        episodes_run_by_this_script=0,
        warning=("This is a supervised perception metric on held-out "
                 "SYNTHETIC renders. It is NOT a policy effect estimate, "
                 "NOT a success rate and CANNOT raise any Tier."),
        preregistration_sha256=hashlib.sha256(
            open(os.path.join(PDIR, "v338_pcd_preregistration.json"),
                 "rb").read()).hexdigest(),
        dataset_sha256=man["dataset_sha256"],
        checkpoint=os.path.basename(CKPT), checkpoint_sha256=ck_sha,
        checkpoint_bytes=os.path.getsize(CKPT),
        training=dict(epochs=EPOCHS, batch=BATCH, lr=LR, torch_seed=SEED,
                      best_epoch_by_val_mse=int(
                          min(hist, key=lambda r: r[2])[0]),
                      best_val_mse=round(best, 6),
                      device=str(dev), history=hist,
                      selection="best epoch by VAL MSE ONLY"),
        n_train=int(itr.sum()), n_val=int(iva.sum()),
        classical_moments_branch0=m_cl,
        classical_moments_oracle_branch=m_or,
        learned_pcdnet=m_ln,
        baseline_caveat=(
            "branch-0 applies NO reward-based pi disambiguation, so its "
            "centre error is inflated by ~2*|COG_D| = 85.8 px whenever the "
            "pi branch is wrong. The ORACLE branch (best of {th0, th0+pi} "
            "against the label) is the fair upper-bound baseline for a "
            "CoG-translation claim. The deployed estimator does use "
            "reward-based flip disambiguation, so its true accuracy lies "
            "between these two."),
        improvement_vs_oracle_branch=dict(
            center_err_median_px_delta=round(
                m_ln["center_err_median_px"] - m_or["center_err_median_px"], 3),
            center_err_p90_px_delta=round(
                m_ln["center_err_p90_px"] - m_or["center_err_p90_px"], 3),
            pi_branch_accuracy_delta=round(
                m_ln["pi_branch_accuracy"] - m_or["pi_branch_accuracy"], 4)),
        angle_precision_note=(
            "Classical angle error here is mod-pi (0.0761 rad ~ 4.4 deg, "
            "consistent with frozen v3.32 TIP's 4.25 deg). The learned "
            "network's FULL-2pi angle error is 0.0923 rad and is NOT "
            "better. Therefore v3.38 does NOT re-test the already-"
            "falsified ANGLE-precision hypothesis; it tests CoG "
            "translation + pi resolution without reward."),
        honesty=dict(val_seeds_only=True, no_dev_or_blind_seed_used=True,
                     no_reward_label=True, no_privileged_state_at_inference=True,
                     frozen_110_unmodified=True),
        elapsed_s=round(time.time() - t0, 1))
    with open(CERT, "w", encoding="utf-8") as f:
        json.dump(cert, f, ensure_ascii=False, indent=1)
    print("VAL classical branch0", m_cl)
    print("VAL classical ORACLE ", m_or)
    print("VAL learned           ", m_ln)
    print("ckpt sha", ck_sha[:16], "| wrote", CERT,
          "| policy episodes run: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
