#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""741 - v3.58 REAL TRAINING of the conditional DDPM action-chunk policy.

Trains on the 206 OFFICIAL LeRobot PushT demonstrations (25650 frames).
ZERO policy episodes. Architecture, optimiser, split and epochs were all
frozen by 740 BEFORE this script ran; only TRAINING VALIDATION loss may be
used to pick the best checkpoint.
"""
import os
import sys
import json
import time
import hashlib
import datetime

import numpy as np
import h5py
import torch

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
SDIR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SDIR)
import v358_ldp as ldp   # noqa: E402

SCOPE_P = os.path.join(PDIR, "v358_scope_preregistration.json")
DATA_P = os.path.join(PDIR, "pusht_demos.hdf5")
CKPT = os.path.join(PDIR, "v358_ldp_ckpt.pt")
OUT = os.path.join(PDIR, "v358_train_certificate.json")


def J(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


S = J(SCOPE_P)
M, D = S["model"], S["training_data"]
assert S["status"] == "FROZEN BEFORE ANY v3.58 TRAINING, STATISTIC OR EPISODE"
assert sha(DATA_P) == D["sha256"] == S["frozen_code"]["pusht_demos.hdf5"]
assert M["diffusion_T"] == ldp.T
assert M["chunk_shape"] == [ldp.CHUNK, ldp.ADIM]
assert sha(os.path.join(SDIR, "v358_ldp.py"))  # model file present

torch.manual_seed(int(M["torch_seed_FROZEN"]))
np.random.seed(int(M["torch_seed_FROZEN"]))
device = "cuda" if torch.cuda.is_available() else "cpu"
print("V358 TRAIN device", device, "torch", torch.__version__, flush=True)

# ---- build chunk samples, split BY EPISODE --------------------------------
with h5py.File(DATA_P, "r") as f:
    A = np.asarray(f["data/actions"][:], np.float32)
    ST = np.asarray(f["data/states"][:], np.float32)
    IM = np.asarray(f["data/images"][:], np.uint8)
    EL = np.asarray(f["data/episode_len"][:], np.int64)
    ES = np.asarray(f["data/episode_start"][:], np.int64)
    src = f["data"].attrs["source"]
assert A.shape == (25650, 2) and IM.shape == (25650, 96, 96, 3)
assert len(EL) == 206 and len(ES) == 206

X0 = np.zeros((len(A), ldp.CHUNK, 2), np.float32)
for e in range(len(EL)):
    s, n = int(ES[e]), int(EL[e])
    for k in range(n):
        hi = min(k + ldp.CHUNK, n)
        block = A[s + k:s + hi]
        if hi - k < ldp.CHUNK:
            block = np.concatenate(
                [block, np.repeat(A[s + n - 1:s + n],
                                  ldp.CHUNK - (hi - k), axis=0)], axis=0)
        X0[s + k] = block / 256.0 - 1.0
X0 = X0.reshape(len(A), ldp.XDIM)

rng = np.random.default_rng(int(D["split_seed_FROZEN"]))
order = rng.permutation(len(EL))
n_tr_ep = int(round(float(D["split_fraction_train"]) * len(EL)))
tr_ep, va_ep = sorted(order[:n_tr_ep].tolist()), sorted(order[n_tr_ep:].tolist())
tr_idx = np.concatenate(
    [np.arange(int(ES[e]), int(ES[e] + EL[e])) for e in tr_ep]).astype(np.int64)
va_idx = np.concatenate(
    [np.arange(int(ES[e]), int(ES[e] + EL[e])) for e in va_ep]).astype(np.int64)
assert len(set(tr_idx.tolist()) & set(va_idx.tolist())) == 0
print("V358 TRAIN episodes %d/%d, samples %d/%d" %
      (len(tr_ep), len(va_ep), len(tr_idx), len(va_idx)), flush=True)

model = ldp.LDP().to(device)
opt = torch.optim.AdamW(model.parameters(),
                        lr=float(M["learning_rate_FROZEN"]))
EPOCHS = int(M["epochs_FROZEN"])
BS = int(M["batch_size_FROZEN"])


def batch_tensors(idx):
    x = torch.from_numpy(X0[idx]).to(device)
    im = torch.from_numpy(IM[idx].copy()).permute(
        0, 3, 1, 2).float().div_(255.0).to(device)
    pos = torch.from_numpy(ST[idx] / 512.0).to(device)
    return x, im, pos


history, best_loss, best_epoch = [], float("inf"), -1
t0 = time.time()
for ep in range(EPOCHS):
    model.train()
    perm = torch.randperm(len(tr_idx))
    tot, nb = 0.0, 0
    for i in range(0, len(tr_idx), BS):
        idx = tr_idx[perm[i:i + BS].numpy()]
        x, im, pos = batch_tensors(idx)
        loss = model.loss_on(x, im, pos)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        tot += float(loss.detach()) * len(idx)
        nb += len(idx)
    tr_loss = tot / max(1, nb)

    model.eval()
    torch.manual_seed(int(M["torch_seed_FROZEN"]) + 100000 + ep)
    vtot, vnb = 0.0, 0
    with torch.no_grad():
        for i in range(0, len(va_idx), BS):
            idx = va_idx[i:i + BS]
            x, im, pos = batch_tensors(idx)
            vtot += float(model.loss_on(x, im, pos)) * len(idx)
            vnb += len(idx)
    va_loss = vtot / max(1, vnb)
    history.append({"epoch": ep + 1, "train_loss": tr_loss,
                    "val_loss": va_loss})
    if va_loss < best_loss:
        best_loss, best_epoch = va_loss, ep + 1
        torch.save({
            "state_dict": {k: v.detach().cpu()
                           for k, v in model.state_dict().items()},
            "epoch": best_epoch, "val_loss": best_loss,
            "model_file_sha256": sha(os.path.join(SDIR, "v358_ldp.py")),
            "scope_rule_sha256": S["rule_sha256"],
            "action_normalisation": M["action_normalisation"],
            "chunk_shape": M["chunk_shape"],
        }, CKPT)
    print("V358 TRAIN ep %2d/%d train %.6f val %.6f best %.6f@%d  %.1fs"
          % (ep + 1, EPOCHS, tr_loss, va_loss,
             best_loss, best_epoch, time.time() - t0), flush=True)

# ---- independently reload the frozen checkpoint and sanity-sample --------
reloaded, obj = ldp.load_model(CKPT, device="cpu")
reloaded.eval()
probe = ldp.propose(reloaded, IM[0], ST[0], base_seed=12345,
                    replan_idx=0, m=6, steps=20, device="cpu")
assert len(probe) == 6
assert all(c.shape == (ldp.CHUNK, 2) for c in probe)
assert all(0.0 <= float(c.min()) and float(c.max()) <= 512.0 for c in probe)
finite = all(bool(np.isfinite(c).all()) for c in probe)
assert finite

cert = {
    "certificate": "V358 REAL TRAINING CERTIFICATE (0 POLICY EPISODES)",
    "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "scope_rule_sha256": S["rule_sha256"],
    "data_sha256": sha(DATA_P),
    "data_source": str(src),
    "model_definition_sha256": sha(os.path.join(SDIR, "v358_ldp.py")),
    "checkpoint": "06_pusht/v358_ldp_ckpt.pt",
    "checkpoint_sha256": sha(CKPT),
    "device": device,
    "torch_version": torch.__version__,
    "n_episodes": int(len(EL)),
    "n_frames": int(len(A)),
    "n_train_episodes": len(tr_ep),
    "n_val_episodes": len(va_ep),
    "n_train_samples": int(len(tr_idx)),
    "n_val_samples": int(len(va_idx)),
    "train_episode_ids_sha256": hashlib.sha256(
        json.dumps(tr_ep).encode()).hexdigest(),
    "val_episode_ids_sha256": hashlib.sha256(
        json.dumps(va_ep).encode()).hexdigest(),
    "epochs": EPOCHS,
    "batch_size": BS,
    "learning_rate": float(M["learning_rate_FROZEN"]),
    "diffusion_T": ldp.T,
    "ddim_steps": 20,
    "best_epoch": best_epoch,
    "best_val_loss": best_loss,
    "first_epoch_val_loss": history[0]["val_loss"],
    "last_epoch_val_loss": history[-1]["val_loss"],
    "history": history,
    "checkpoint_reload_ok": True,
    "sample_probe": {
        "n_chunks": len(probe),
        "shape": list(probe[0].shape),
        "all_finite": finite,
        "range_ok": True,
        "note": ("deterministic DDIM sampling with an independent RNG "
                 "keyed by (episode seed, replan index)")},
    "architecture_selection_rule": (
        "Only TRAINING VALIDATION loss was used to select the checkpoint. "
        "No episode outcome, no DEV/H pool result and no blind result was "
        "used to change architecture, epochs, lr or chunk count."),
    "policy_episodes_run": 0,
    "episodes_run_by_this_script": 0,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(cert, f, indent=2, sort_keys=True, ensure_ascii=False)

print("V358 TRAIN DONE best_val %.6f @ ep %d, ckpt %s" %
      (best_loss, best_epoch, sha(CKPT)[:16]))
print("policy episodes 0 | elapsed %.1fs" % (time.time() - t0))
