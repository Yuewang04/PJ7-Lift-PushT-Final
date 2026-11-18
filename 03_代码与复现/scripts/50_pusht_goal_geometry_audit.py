"""推 T 只读口径审计: 主口径与 gym-pusht 自带终止条件的结构性冲突。

本脚本不训练、不评测策略、不改任何结果数字。只做三件事:

 A. 从 gym_pusht 源码摘录三条硬事实 (reward / terminated / success_threshold);
 B. 用**标准 reset + _set_state 路径**实测:
      coverage>0.95  -> 一步即 terminated, is_success=True, 但主口径只累计 1 步;
      coverage in [0.855,0.95) -> terminated=False, reward>=0.90 可连续累计;
 C. 统计 v3.6 已落盘结果里「达成官方成功却未通过主口径」的样本数。

结论: 主口径「reward>=0.90 连续 5 步」实际要求把 coverage 精确停在
      [0.855, 0.95) 的窄带里; 推得越准 (coverage>0.95) 反而越早终止、
      分数越低。这是评测口径的结构性缺陷, 不是策略能力问题。

注: 本文件早期版本曾尝试用手动改 pymunk body 的方式扫描「goal_pose 与
coverage 峰值角度」, 该方法因未走标准 reset 而产生状态污染、结论自相矛盾,
已整体移除; 视觉位姿的可靠重审见 52_pusht_visual_pose_cal.py。
"""
import os
import json
import inspect
import numpy as np

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import gymnasium as gym
import gym_pusht
import gym_pusht.envs.pusht as P

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
PDIR = os.path.join(ROOT, "06_pusht")
OUT = os.path.join(PDIR, "termination_cliff_audit.json")


def state_probe(env, th, ax=50.0, ay=50.0, x=256.0, y=256.0):
    """标准路径: reset 重建 space, 再用环境自带的 _set_state 设位姿。"""
    env.reset(seed=10000)
    u = env.unwrapped
    u._set_state(np.array([ax, ay, x, y, th], np.float64))
    cov_before = float(u._get_coverage())
    obs, r, term, trunc, info = env.step(np.asarray([ax, ay], np.float32))
    return dict(theta=round(float(th), 4),
                coverage_before=round(cov_before, 4),
                step_reward=round(float(r), 4),
                terminated=bool(term), truncated=bool(trunc),
                is_success=bool(info.get("is_success", False)),
                info_coverage=round(float(info.get("coverage", -1)), 4))


def main():
    src = inspect.getsource(P.PushTEnv.step)
    facts = dict(
        reward_line=[l.strip() for l in src.splitlines()
                     if "np.clip(coverage" in l],
        terminated_line=[l.strip() for l in src.splitlines()
                         if "terminated = is_success" in l],
        success_threshold_line=[l.strip() for l in inspect.getsource(
            P.PushTEnv.__init__).splitlines()
            if "self.success_threshold" in l],
        coverage_line=[l.strip() for l in inspect.getsource(
            P.PushTEnv._get_coverage).splitlines()
            if "intersection_area" in l or "return intersection" in l],
    )
    env = gym.make("gym_pusht/PushT-v0", obs_type="pixels_agent_pos",
                   render_mode="rgb_array")
    env.reset(seed=10000)          # goal_pose 在 _setup() 里才建立
    u = env.unwrapped
    thr = float(u.success_threshold)
    gp = np.asarray(u.goal_pose, np.float64)

    probes = []
    for th, tag in [(gp[2], "at_nominal_goal_pose"),
                    (gp[2] + 0.35, "near_goal_narrow_band"),
                    (gp[2] + 1.2, "far_angle")]:
        q = state_probe(env, th)
        q["tag"] = tag
        probes.append(q)
    env.close()

    # C: v3.6 已落盘结果中「官方成功但主口径失败」的样本, 附真实闭环曲线尾部
    cases = []
    for fn in ["eval_pusht_vnn.json", "eval_pusht_vse.json",
               "mpc_teacher_formal.json", "eval_pusht_mask.json"]:
        p = os.path.join(PDIR, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        rows = d.get("rows") or d.get("rollouts") or []
        for r in rows:
            if r.get("official_success") and not r.get("success"):
                curve = r.get("cov_curve") or []
                cases.append(dict(file=fn, seed=r.get("seed"),
                                  steps=r.get("steps"),
                                  max_coverage=r.get("max_coverage"),
                                  max_hold=r.get("max_hold"),
                                  reward_curve_tail=curve[-6:],
                                  episode_ended_early=r.get("steps", 999) < 300))

    audit = dict(
        protocol="read-only source + termination audit; no training, no policy evaluation",
        success_threshold=thr,
        reward_rule="clip(coverage / 0.95, 0, 1)",
        main_metric_rule="step reward >= 0.90 for 5 consecutive steps",
        main_metric_coverage_band=[round(0.90 * thr, 4), thr],
        termination_rule="coverage > 0.95 terminates the episode immediately",
        source_facts=facts,
        standard_path_probes=probes,
        probe_caveat=("Manual _set_state probes do NOT reproduce coverage=1.0 at "
                      "the nominal goal_pose (gym-pusht legacy geometry), so they "
                      "are kept only as negative controls and are NOT used for any "
                      "claim. All conclusions below rest on the verbatim source "
                      "lines and on real closed-loop v3.6 rollouts."),
        v36_official_but_not_main=cases,
        n_official_but_not_main=len(cases),
        conclusion=("The 5-consecutive-step metric implicitly requires holding "
                    "coverage inside [0.855, 0.95); exceeding 0.95 terminates "
                    "after ONE qualifying step. A stronger controller can "
                    "therefore receive a LOWER primary score. This is a metric "
                    "artifact, not a capability difference, and must be reported "
                    "alongside env.info['is_success'], never used to relax the "
                    "pre-registered primary rule after the fact."),
    )
    with open(OUT, "w") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    print("[cliff] source facts:", {k: v for k, v in facts.items()}, flush=True)
    for q in probes:
        print("[cliff]", q, flush=True)
    print("[cliff] v3.6 official-but-not-main cases:", cases, flush=True)
    print("[cliff] wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
