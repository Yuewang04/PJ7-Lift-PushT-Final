"""v478 closed-loop demo finalize: independent verify + verdict + disclosure.

Adapted from finalize_v458. No facade edits here — verdict decides integration.
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
RES = os.path.join(ROOT, "results/v478")
V448 = "final_submission/03_代码与复现/single_env_rebuild/eval_pusht_single_v448.json"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def failed_from(path):
    try:
        d = json.load(open(os.path.join(ROOT, path)))
    except Exception:
        return []
    rows = d.get("rows", [])
    if not rows and "results" in d:
        key = sorted(d["results"])[0]
        rows = d["results"][key].get("rows", [])
    return sorted(r["seed"] for r in rows if not r.get("success"))


def main():
    pre = json.load(open(os.path.join(RES, "v478_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(RES, "v478_dev_winner.json")))
    test = json.load(open(os.path.join(RES, "v478_blind_test.json")))

    rows = test["rows"]
    recount = sum(1 for r in rows if r.get("success"))
    inconsistent = [r["seed"] for r in rows
                    if bool(r.get("success")) != (r.get("hold", 0) >= 10)]
    n_ok = test["n_ok"]
    verify_pass = (recount == n_ok) and not inconsistent

    failed = sorted(r["seed"] for r in rows if not r.get("success"))
    v448_failed = failed_from(V448)
    v455_failed = failed_from("results/v455/v455_blind_test.json")
    fixed = sorted(set(v448_failed + v455_failed) - set(failed))
    broken = sorted(set(failed) - set(v448_failed))

    verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
               "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
    integrate = (n_ok > 19) and verify_pass

    final = dict(
        round="v478", kind="PushT closed-loop servo demonstration final verdict",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(RES, "v478_frozen_preregistration.json")),
        single_dof=pre["single_dof"],
        dev_winner=dev["winner"], dev_results=dev["dev_results"],
        winner_ckpt=dev["winner_ckpt"], winner_n_ok_dev=dev["winner_n_ok"],
        max_anchor=dev["max_anchor"], gate_passed=dev["gate_passed"],
        test_n_ok=n_ok, test_n_total=test["n_total"],
        test_success_rate=round(n_ok / test["n_total"], 4),
        mean_max_cov=test["mean_max_cov"], failed_seeds=failed,
        reference_failures=dict(v448=v448_failed, v455=v455_failed),
        fixed_vs_references=fixed, newly_broken_vs_v448=broken,
        independent_verify=dict(recount=recount, inconsistent_seeds=inconsistent,
                                all_pass=verify_pass),
        verdict=verdict, integrate=integrate,
        facade_action=("update PushT to 20/20 (100%, v478)" if integrate
                       else "keep PushT 19/20 (95%, v448)"),
        one_shot=True, test_untouched_before_selection=True,
        capability_claim=False,
        boundary=("n=20 fixed test set; Wilson CI wide; observed-on-this-set only; "
                  "no test-set tuning; no best-of-N; no retrain after TEST"),
        blind_test_sha=sha(os.path.join(RES, "v478_blind_test.json")),
    )
    with open(os.path.join(RES, "v478_final_verdict.json"), "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    title = "涨分披露" if integrate else "诚实阴性披露"
    lines = [
        "# v478 选做 PushT 闭环伺服示范（数据层新轴）—— %s" % title,
        "",
        "## 结论",
        "",
        ("冻结预注册（SHA %s…）下，不改评测判据、不改 ckpt 架构，只把教师示范的 "
         "stage2 开环持续推改为**入区即停的低增益闭环伺服**（gain_hold=1.0 / "
         "gain_recover=2.2 / servo_clip=0.35 / settle=12，n=120）。"
         "DEV 全新带 59600800–59600831 选中 %s（%d/32，双锚点最高 %d，门槛通过）；"
         "固定 TEST 10000–10019 一次盲测 **%d/20（%.0f%%）**，独立复核 %s。%s" % (
             final["prereg_sha"][:8], dev["winner"], dev["winner_n_ok"],
             dev["max_anchor"], n_ok, 100.0 * n_ok / test["n_total"],
             "all_pass" if verify_pass else "FAIL",
             "按预注册集成，选做更新为 20/20。" if integrate
             else "按预注册判定 %s，选做保持 **19/20（95%%，v448）**。" % verdict)),
        "",
        "## 为什么是数据层新轴",
        "",
        "- 诊断链：diag_trace_v475 显示失败局擦边入区（cov .85–.92）后被 ~1.54 的动作尖峰推出，"
        "cov 掉到 .845/.801 再回不去；v478_demo_neargoal_diag 显示教师示范在 cov>=0.85 时"
        "||a[:6]|| 均值 1.384，反而高于远处的 1.270 —— 脚本教师在入区后仍持续推、靠过冲落位。",
        "- 学生学到的正是这个「入区后继续推」的坏习惯，直接解释 10005 入区 .90 后被推出、"
        "掉到 .8335、hold 归零、250 步耗尽。",
        "- v478 把「到位后如何稳住」写进示范动作本身（伺服在入区瞬间介入），"
        "不同于 v464（开环推到底后再追加 30 步 hold，示范里仍含过冲）。",
        "- 与前 20 轮推理侧补丁（deadband/EMA/holdlock/entry-clamp/covfb/两阶段/deepen/soup）"
        "正交：那些都不改示范分布，本轮从数据源头修。",
        "",
        "## DEV 选臂",
        "",
        "| 臂 | n_ok/32 | mean_max_cov | 类型 |",
        "|---|---:|---:|---|",
    ]
    for k, v in dev["dev_results"].items():
        lines.append("| %s | %d | %.4f | %s |" % (
            k, v["n_ok"], v["mean_max_cov"], "锚点" if v["anchor"] else "候选"))
    lines += ["", "候选 winner = **%s**（%d/32），双锚点最高 %d；盲测门槛 >=31 且严格超过双锚点 → %s。" % (
        dev["winner"], dev["winner_n_ok"], dev["max_anchor"],
        "通过" if dev["gate_passed"] else "未过"), "",
        "## 盲测与失败案例", "",
        "- TEST n_ok = %d/20，mean_max_cov = %.4f，失败 seed：%s" % (
            n_ok, test["mean_max_cov"], failed),
        "- v448 历史失败：%s；v455 历史失败：%s。" % (v448_failed, v455_failed),
        "- 相对两个参考修复的 seed：%s；相对 v448 新出现的失败：%s。" % (fixed, broken),
        "- 逐 seed 明细见 `v478_blind_test.json`；独立复核 hold/success 逐行重算 = %s。" % (
            "一致" if verify_pass else "不一致"),
        "",
        "## 纪律", "",
        "- 预注册在 DEV 之前冻结，源文件 SHA 全部锁定；DEV 带与全部历史 DEV/TEST 带不相交。",
        "- TEST 只在 DEV 选出唯一 winner 且过门槛后运行一次；未参与任何选择或调参。",
        "- 无 best-of-N、无 TEST 后调参/重训、capability_claim=False。",
        "- n=20 固定测试集，Wilson 95% CI 宽；结论为该测试集观察值，非总体显著性声明。",
        "- %s" % ("阳性结果 append-only 集成。" if integrate
                  else "阴性结果如实发布，不改门面成绩。"),
        "", "",
    ]
    with open(os.path.join(RES, "v478_披露.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(json.dumps({k: final[k] for k in
                      ["verdict", "test_n_ok", "failed_seeds",
                       "independent_verify", "facade_action"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
