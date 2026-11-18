"""v3.10 · Official-demonstration solvability ceiling (zero rollout).

Question the v3.9 result forces: is the poor PushT score a *method* failure,
or is the course main criterion itself nearly unreachable even for the
human/teleop demonstrations that define success?

This script is READ-ONLY w.r.t. the simulator: it never creates an env and
never runs an episode.  It audits the recorded reward trajectories of all
206 official demonstration episodes in pusht_demos.hdf5.

Main criterion used throughout PJ7 (13_pusht_eval.py):
    reward >= 0.90 for 5 consecutive steps, within 300 steps.
Official environment criterion (gym_pusht source):
    is_success = coverage > 0.95, which terminates the episode immediately.

It also audits whether the T-block is colour-separable from the background
in the 96x96 RGB frames, which decides if dense visual servoing is feasible.
"""
import json
import os
import numpy as np
import h5py

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.path.join(ROOT, "06_pusht")
H5 = os.path.join(PDIR, "pusht_demos.hdf5")
OUT = os.path.join(PDIR, "v310_demo_ceiling.json")

COV_TH, HOLD_STEPS, MAX_STEPS = 0.90, 5, 300


def has_hold(x, th=COV_TH, k=HOLD_STEPS):
    c = 0
    for v in x:
        c = c + 1 if float(v) >= th else 0
        if c >= k:
            return True
    return False


def main():
    f = h5py.File(H5, "r")
    r = f["data/rewards"][:].astype(np.float64)
    st = f["data/episode_start"][:].astype(int)
    ln = f["data/episode_len"][:].astype(int)
    imgs = f["data/images"]

    eps = []
    for i, (s, l) in enumerate(zip(st, ln)):
        x = r[s:s + l]
        eps.append(dict(
            episode=int(i), start=int(s), length=int(l),
            max_reward=float(x.max()),
            mean_reward=float(x.mean()),
            n_ge_090=int((x >= 0.90).sum()),
            n_ge_095=int((x >= 0.95).sum()),
            main_hold_5=has_hold(x),
            official_success=bool((x >= 0.95).any()),
            reached_090=bool((x >= 0.90).any()),
            tail=np.round(x[-6:], 4).tolist(),
        ))
    f.close()

    n = len(eps)
    n_hold = sum(e["main_hold_5"] for e in eps)
    n_off = sum(e["official_success"] for e in eps)
    n_090 = sum(e["reached_090"] for e in eps)

    # Colour separability audit: sample frames, look at channel statistics.
    # PushT renders a light-grey background, a blue T block, a green goal
    # silhouette and a dark circular agent.  We test a simple "blue-dominant"
    # mask and report its pixel count stability.
    f = h5py.File(H5, "r")
    imgs = f["data/images"]
    picks = np.linspace(0, imgs.shape[0] - 1, 40).astype(int)
    pix_counts = []
    blue_ratio = []
    for j in picks:
        a = imgs[j].astype(np.int16)
        # blue-dominant foreground: B clearly above R, and reasonably saturated
        mask = (a[:, :, 2] - a[:, :, 0] > 25) & (a[:, :, 2] > 80)
        pix_counts.append(int(mask.sum()))
        blue_ratio.append(float(mask.mean()))
    f.close()

    out = dict(
        version="v3.10",
        script="scripts/64_pusht_demo_ceiling.py",
        provenance="pusht_demos.hdf5 :: data/rewards, episode_start, episode_len",
        zero_rollout=True,
        main_criterion=dict(reward_threshold=COV_TH,
                            consecutive_steps=HOLD_STEPS,
                            max_steps=MAX_STEPS),
        official_criterion="is_success = coverage > 0.95 (terminates immediately)",
        n_episodes=n,
        episodes_with_5_consecutive_ge_090=n_hold,
        episodes_reaching_090_once=n_090,
        episodes_official_success=n_off,
        main_criterion_pass_rate=n_hold / n,
        official_success_rate=n_off / n,
        mean_episode_max_reward=float(np.mean([e["max_reward"] for e in eps])),
        median_episode_length=int(np.median([e["length"] for e in eps])),
        colour_separability=dict(
            n_sampled_frames=len(picks),
            blue_mask_pixels_min=int(np.min(pix_counts)),
            blue_mask_pixels_median=int(np.median(pix_counts)),
            blue_mask_pixels_max=int(np.max(pix_counts)),
            blue_mask_ratio_median=float(np.median(blue_ratio)),
        ),
        interpretation=(
            "If even the recorded demonstration reward trajectories rarely "
            "contain 5 consecutive steps with reward>=0.90, then the course "
            "main criterion is in tension with the environment termination "
            "rule (coverage>0.95 terminates at once). This is an upper-bound "
            "argument on achievable scores for ANY imitation method, and is "
            "NOT a claim that a better controller cannot exist."),
        episodes=eps,
    )
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    print("[ceiling] episodes:", n)
    print("[ceiling] 5-consecutive r>=0.90 :", n_hold, "/", n,
          "=", round(n_hold / n, 4))
    print("[ceiling] reached r>=0.90 once :", n_090, "/", n)
    print("[ceiling] official success r>=0.95 :", n_off, "/", n,
          "=", round(n_off / n, 4))
    print("[ceiling] mean max reward:", round(out["mean_episode_max_reward"], 4),
          "median len:", out["median_episode_length"])
    print("[ceiling] blue-mask pixels median:",
          out["colour_separability"]["blue_mask_pixels_median"],
          "ratio:", round(out["colour_separability"]["blue_mask_ratio_median"], 4))
    print("[ceiling] wrote", OUT)


if __name__ == "__main__":
    main()
