#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""327 - derive scripts/328_pusht_tdb.py from the FROZEN 110_pusht_lbx.py.

Every edit is an ASSERTED exact substitution (each anchor must occur exactly
once).  The ONLY behavioural change is the offline demonstration library
passed to run(); OFF (no --tdb) calls the untouched frozen build() and is
therefore byte-identical to 110.  ZERO episodes are run by this script.
"""
import hashlib
import json
import os

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
SRC = os.path.join(ROOT, "scripts", "110_pusht_lbx.py")
DST = os.path.join(ROOT, "scripts", "328_pusht_tdb.py")
OUT = os.path.join(ROOT, "06_pusht", "v344_runner_derivation.json")

TDB_BLOCK = '''
# ---- v3.44 TDB: OFFLINE demonstration library is the ONLY changed surface --
TDB_ON = False
TDB_N_OFFICIAL = [0]
TDB_STAT = dict(plans=0, plans_with_boot=0,
                boot_cands=0, total_cands=0)
TDB_OFFICIAL_H5 = os.path.join(PDIR, "pusht_demos.hdf5")
TDB_BOOT_H5 = os.path.join(PDIR, "v344_boot_demos.hdf5")
TDB_BOOT_GEOM = os.path.join(PDIR, "v344_boot_geom.npz")
TDB_OFFICIAL_GEOM = os.path.join(PDIR, "v310_geom_dataset.npz")
tdb58 = load("tdb_srh58", "58_pusht_srh.py")


def build_tdb():
    """Official 206 demos UNION frozen-LBX self-bootstrap success trajectories.

    Re-runs 58_srh's EXACT algorithm on the union:
      feat(image) -> PCA on the first 6000 frames -> cKDTree over
      [Z, agent_pos/512*0.35]; ep_end per episode; DEMO_C from the SAME
      visual geometry estimator for both parts.
    No scoring, no action post-processing, no criterion, no hyperparameter
    is touched.  This is a different OFFLINE DATA ASSET, not a new patch.
    """
    import h5py
    from scipy.spatial import cKDTree
    with h5py.File(TDB_OFFICIAL_H5, "r") as f:
        d = f["data"]
        im_o = d["images"][:]
        ac_o = d["actions"][:].astype(np.float64)
        ag_o = d["states"][:].astype(np.float64)
        st_o = d["episode_start"][:]
        le_o = d["episode_len"][:]
    with h5py.File(TDB_BOOT_H5, "r") as f:
        d = f["data"]
        im_t = d["images"][:]
        ac_t = d["actions"][:].astype(np.float64)
        ag_t = d["states"][:].astype(np.float64)
        st_t = d["episode_start"][:]
        le_t = d["episode_len"][:]
    imgs = np.concatenate([im_o, im_t], 0)
    acts = np.concatenate([ac_o, ac_t], 0)
    agents = np.concatenate([ag_o, ag_t], 0)
    X = np.stack([tdb58.feat(im) for im in imgs])
    mu = X.mean(0)
    Xc = X - mu
    U, S, Vt = np.linalg.svd(Xc[:6000], full_matrices=False)
    proj = Vt[:tdb58.DIM].T
    Z = Xc @ proj
    AP = np.concatenate([Z, agents / 512.0 * 0.35], axis=1)
    off = len(ac_o)
    ep_end = np.full(len(acts), len(acts), dtype=np.int64)
    for a, LL in zip(st_o, le_o):
        a, LL = int(a), int(LL)
        ep_end[a:a + LL] = a + LL
    for a, LL in zip(st_t, le_t):
        a, LL = int(a), int(LL)
        ep_end[off + a:off + a + LL] = off + a + LL
    C_o = np.load(TDB_OFFICIAL_GEOM)["S"][:, :2] * 512.0
    C_t = np.load(TDB_BOOT_GEOM)["C"]
    DEMO_C = np.concatenate([C_o, C_t], 0)
    assert len(DEMO_C) == len(acts), "DEMO_C / acts length mismatch"
    TDB_N_OFFICIAL[0] = off
    return (dict(tree=cKDTree(AP), AP=AP, acts=acts, ep_end=ep_end,
                 mu=mu, proj=proj, n_frames=len(imgs)), DEMO_C)
'''


def one(src, old, new, label, steps):
    n = src.count(old)
    assert n == 1, "anchor %r occurs %d times (expected 1)" % (label, n)
    steps.append(label)
    return src.replace(old, new, 1)


def main():
    s = open(SRC, encoding="utf-8").read()
    sha0 = hashlib.sha256(s.encode("utf-8")).hexdigest()
    steps = []

    # 1) module-level TDB globals + build_tdb(), inserted AFTER build is bound
    s = one(s, "build = uap.build\n",
            "build = uap.build\n" + TDB_BLOCK, "globals_and_build_tdb", steps)

    # 2) one single CLI switch
    s = one(s, '    ap.add_argument("--teacher", action="store_true")\n',
            '    ap.add_argument("--teacher", action="store_true")\n'
            '    ap.add_argument("--tdb", action="store_true")\n',
            "cli_switch", steps)

    # 3) choose library; set the global BEFORE any run() call
    s = one(s, "    B_demo, DEMO_C = build()\n",
            "    globals()[\"TDB_ON\"] = bool(getattr(args, \"tdb\", False))\n"
            "    B_demo, DEMO_C = build_tdb() if TDB_ON else build()\n",
            "library_selection", steps)

    # 4) mechanism-activation counter (planning steps whose candidate set
    #    actually contains >=1 bootstrap-library frame)
    s = one(s, "            cands_a += dc\n            if cp:\n",
            "            cands_a += dc\n"
            "            if TDB_ON:\n"
            "                TDB_STAT[\"plans\"] += 1\n"
            "                _nt = sum(1 for _tg, _sq, _j in dc\n"
            "                          if _j is not None and\n"
            "                          int(_j) >= TDB_N_OFFICIAL[0])\n"
            "                if _nt:\n"
            "                    TDB_STAT[\"plans_with_boot\"] += 1\n"
            "                TDB_STAT[\"boot_cands\"] += _nt\n"
            "                TDB_STAT[\"total_cands\"] += len(dc)\n"
            "            if cp:\n",
            "activation_counter", steps)

    # 5) expose the counter in the result JSON (OFF stays behaviourally 110)
    s = one(s,
            "               rows=rows, elapsed_s=round(time.time() - t0, 1))\n",
            "               rows=rows, elapsed_s=round(time.time() - t0, 1),\n"
            "               tdb=dict(enabled=bool(TDB_ON),\n"
            "                        n_official_frames=int(TDB_N_OFFICIAL[0]),\n"
            "                        plans=int(TDB_STAT[\"plans\"]),\n"
            "                        plans_with_boot=int(\n"
            "                            TDB_STAT[\"plans_with_boot\"]),\n"
            "                        boot_cands=int(\n"
            "                            TDB_STAT[\"boot_cands\"]),\n"
            "                        total_cands=int(\n"
            "                            TDB_STAT[\"total_cands\"])))\n",
            "result_field", steps)

    assert "TDB_ON" in s and "build_tdb()" in s and "--tdb" in s
    assert s.count("build_tdb() if TDB_ON else build()") == 1
    open(DST, "w", encoding="utf-8").write(s)
    sha1 = hashlib.sha256(s.encode("utf-8")).hexdigest()

    out = dict(
        version="V344 TDB RUNNER DERIVATION",
        frozen_source="scripts/110_pusht_lbx.py",
        frozen_source_sha256=sha0,
        derived="scripts/328_pusht_tdb.py",
        derived_sha256=sha1,
        n_substitutions=len(steps),
        substitutions=steps,
        single_changed_surface=("build_tdb() is used only when --tdb is "
                                "passed; it changes ONLY the offline B/DEMO_C "
                                "asset. W, phi, exact branch, action "
                                "sequence, EXEC, L, KNN, criteria, Tier "
                                "are untouched."),
        off_path_equivalence=("no --tdb => build() is the frozen 86/91/92 "
                              "chain, byte-identical to 110"),
        zero_new_hyperparameters=True,
        episodes_run=0,
        episodes_run_by_this_script=0,
    )
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("frozen sha256", sha0)
    print("derived sha256", sha1)
    print("substitutions", len(steps), steps)
    print("episodes run by this script: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
