"""v455 PushT dual-camera FROZEN preregistration. Single DOF = dual-camera input."""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

FILES = {
    "train_pusht_wrist.py": "scripts_v454/train_pusht_wrist.py",
    "eval_pusht_wrist.py": "scripts_v454/eval_pusht_wrist.py",
    "act_model.py": "scripts/act_model.py",
    "common.py": "scripts/common.py",
    "common_single.py": "single_env_rebuild/common_single.py",
    "backfill_script": "_backfill_pusht_wrist.py",
    "demo_pool": "results/v439/pusht_demos_term120_wrist_nc.hdf5",
    "ref_ckpt_v448": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    hashes = {}
    for k, rel in FILES.items():
        p = os.path.join(ROOT, rel)
        assert os.path.exists(p), "missing " + p
        hashes[rel] = sha(p)

    dev_band = list(range(59600032, 59600064))   # 32 fresh seeds; disjoint from v453p DEV (59600000..31) and TEST
    test_band = list(range(10000, 10020))

    prereg = {
        "round": "v455",
        "kind": "PUSHT DUAL-CAMERA (agentview + robot0_eye_in_hand) FROZEN PREREGISTRATION",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": "image input = agentview(3ch)+wrist(3ch)=6ch; all other constants frozen to v448 single-frame regimen (H=1, NOT combined with temporal)",
        "hypothesis": ("The sole residual failure seed 10005 enters the goal region (max_cov 0.9001) "
                       "but cannot hold (final_cov 0.8335). Root cause (v446/v448): 84x84 agentview "
                       "cannot localize the cube in the goal region due to occlusion. Wrist camera "
                       "tracks the cube at close range from the moving end-effector, supplying a "
                       "stable target-relative signal where agentview fails."),
        "feasibility": {
            "wrist_visible_all_test": "20/20 TEST initial states have wrist-view target pixels (orange frac min 0.0326, ~2x agentview)",
            "backfill": "wrist frames via deterministic replay; agentview bit-identical (max diff 0) for all 120 demos",
            "no_object_state_at_infer": "inference reads 16-dim proprio only; wrist is RGB only; target(0.12,0,0.81) is coverage task constant not privileged state",
        },
        "fixed": {
            "n_demos": 120, "steps": 48000, "batch": 32, "lr": 3e-4,
            "kl_weight": 1e-2, "chunk_len": 32, "state": "16-dim proprio",
            "cam_size": 84, "img_channels": 6, "history": 1,
            "success_rule": {"cov": 0.85, "dist": 0.025, "ang": 0.25, "hold": 10},
            "max_steps": 250,
        },
        "arms": {
            "CAM_s1111": {"seed": 1111, "steps": 48000, "ckpt": "results/v455/pusht_cam_s1111.pt", "role": "dual-camera primary"},
            "CAM_s2222": {"seed": 2222, "steps": 48000, "ckpt": "results/v455/pusht_cam_s2222.pt", "role": "dual-camera seed replicate"},
            "ANCHOR_v448": {"ckpt": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt", "role": "published 19/20 checkpoint; different harness (3ch temporal), reference only"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "replan_modes": [1, 32],
            "selection_rule": "max n_ok; tie -> max mean_max_cov; tie -> lower arm order; only dual-camera arms eligible to win",
            "use": "descriptive screen only",
            "note": "fresh band, disjoint from v453p DEV 59600000..31 and TEST",
        },
        "test": {
            "band": test_band, "one_shot": True,
            "run_condition": "only after a single winner is frozen from DEV",
            "threshold": {"improvement": "n_ok > 19", "tie": "n_ok == 19 (no regression, keep published)",
                          "negative": "n_ok < 19"},
        },
        "decision": {
            "integrate": "only if TEST n_ok > 19 and independent verify all_pass; append-only",
            "else": "honest negative; published facade stays PushT 19/20 (v448)",
            "boundary": "n=20 fixed test set; Wilson CI wide; observed-on-this-set only; capability_claim=False; no test-set tuning; no best-of-N; no retrain after TEST",
        },
        "source_sha256": hashes,
    }

    out = os.path.join(ROOT, "results/v455/v455_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))


if __name__ == "__main__":
    main()
