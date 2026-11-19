"""v457 PushT dual-camera + temporal H=2 FROZEN preregistration."""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"

FILES = {
    "train_pusht_wrist_temp.py": "scripts_v454/train_pusht_wrist_temp.py",
    "eval_pusht_wrist_temp.py": "scripts_v454/eval_pusht_wrist_temp.py",
    "act_model.py": "scripts/act_model.py",
    "common.py": "scripts/common.py",
    "common_single.py": "single_env_rebuild/common_single.py",
    "backfill_script": "_backfill_pusht_wrist_nc.py",
    "demo_pool": "results/v439/pusht_demos_term120_wrist_nc.hdf5",
    "ref_ckpt_v448": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt",
    "ref_ckpt_v455": "results/v455/pusht_cam_s2222.pt",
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

    dev_band = list(range(59600064, 59600096))   # 32 fresh; disjoint from v453p(..31), v455(32..63), TEST
    test_band = list(range(10000, 10020))

    prereg = {
        "round": "v457",
        "kind": "PUSHT DUAL-CAMERA + TEMPORAL H=2 (12ch) FROZEN PREREGISTRATION",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "single_dof": ("input = [av_{t-1},wrist_{t-1},av_t,wrist_t] = 12ch (dual-camera x temporal H=2); "
                       "all other constants frozen to v448 single-frame regimen"),
        "composition_rationale": ("Two complementary POSITIVE mechanisms combined for the first time: "
                                  "v455 wrist camera fixed occluded seed 10005; v448 temporal H=2 fixed "
                                  "stubborn seed 10017. Goal: fix both simultaneously -> 20/20."),
        "feasibility": {
            "backfill": "wrist via deterministic replay; agentview bit-identical (max diff 0), 120/120",
            "no_object_state_at_infer": "inference reads 16-dim proprio only; wrist+agentview are RGB; target is coverage task constant",
            "harness": "12ch堆叠顺序 oldest->newest，训练/评测一致；与 v448 时序语义对齐",
        },
        "fixed": {
            "n_demos": 120, "steps": 48000, "batch": 32, "lr": 3e-4,
            "kl_weight": 1e-2, "chunk_len": 32, "state": "16-dim proprio",
            "cam_size": 84, "img_channels": 12, "history": 2,
            "success_rule": {"cov": 0.85, "dist": 0.025, "ang": 0.25, "hold": 10},
            "max_steps": 250,
        },
        "arms": {
            "CAMH2_s1111": {"seed": 1111, "steps": 48000, "ckpt": "results/v457/pusht_camh2_s1111.pt", "role": "dual-camera+H2 primary"},
            "CAMH2_s2222": {"seed": 2222, "steps": 48000, "ckpt": "results/v457/pusht_camh2_s2222.pt", "role": "dual-camera+H2 seed replicate"},
            "ANCHOR_v448": {"ckpt": "final_submission/03_代码与复现/single_env_rebuild/act_pusht_v448_temp2_48k_h2.pt", "role": "published 19/20, different harness, reference only"},
        },
        "dev": {
            "band": dev_band, "n_episodes": len(dev_band),
            "replan_modes": [1, 32],
            "selection_rule": "max n_ok; tie -> max mean_max_cov; tie -> lower arm order; only CAMH2 arms eligible",
            "use": "descriptive screen only",
            "note": "fresh band, disjoint from v453p(59600000..31), v455(59600032..63) and TEST",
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

    out = os.path.join(ROOT, "results/v457/v457_frozen_preregistration.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(prereg, f, indent=2, ensure_ascii=False)
    with open(out + ".sha", "w") as f:
        f.write(sha(out))
    print("FROZEN", out)
    print("PREREG_SHA", sha(out))


if __name__ == "__main__":
    main()
