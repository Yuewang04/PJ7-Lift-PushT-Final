"""v455 PushT dual-camera finalize: independent verify + verdict + disclosure.

Reads the frozen prereg, dev winner, and blind test; recomputes n_ok from rows;
writes an append-only verdict and a Markdown disclosure. Does NOT touch facade.
"""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    pre = json.load(open(os.path.join(ROOT, "results/v455/v455_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(ROOT, "results/v455/v455_dev_winner.json")))
    test = json.load(open(os.path.join(ROOT, "results/v455/v455_blind_test.json")))

    rows = test["rows"]
    recount = sum(1 for r in rows if r.get("success"))
    inconsistent = [r["seed"] for r in rows
                    if bool(r.get("success")) != (r.get("hold", 0) >= 10)]
    n_ok = test["n_ok"]
    verify_pass = (recount == n_ok) and not inconsistent

    test_path = os.path.join(ROOT, "results/v455/v455_blind_test.json")
    verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
               "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
    integrate = (n_ok > 19) and verify_pass

    final = dict(
        round="v455", kind="PushT dual-camera dual-view final verdict",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(ROOT, "results/v455/v455_frozen_preregistration.json")),
        dev_winner=dev["winner"], dev_results=dev["dev_results"],
        winner_ckpt=dev["winner_ckpt"], winner_replan=dev["winner_replan"],
        test_n_ok=n_ok, test_n_total=test["n_total"],
        test_success_rate=round(n_ok / test["n_total"], 4),
        mean_max_cov=test["mean_max_cov"],
        failed_seeds=[r["seed"] for r in rows if not r["success"]],
        independent_verify=dict(recount=recount, inconsistent_seeds=inconsistent,
                                all_pass=verify_pass),
        verdict=verdict, integrate=integrate,
        facade_action="update to 20/20" if integrate else "keep v448 19/20",
        one_shot=True, test_untouched_before_selection=True,
        capability_claim=False,
        boundary="n=20 fixed test set; Wilson CI wide; observed-on-this-set only; no test-set tuning; no best-of-N; no retrain after TEST",
        blind_test_sha=sha(test_path),
    )
    with open(os.path.join(ROOT, "results/v455/v455_final_verdict.json"), "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    # disclosure markdown
    lines = [
        "# v455 选做 PushT 腕部相机（双相机）探索 —— %s" % (
            "涨分披露" if integrate else "诚实阴性披露"),
        "",
        "## 结论",
        "",
        ("冻结预注册（SHA %s…）下，腕部相机 + agentview 通道拼接 6ch 重训 ACT，"
         "DEV 选出 %s，固定测试集 10000–10019 一次性盲测 **%d/20（%.0f%%）**，"
         "独立复核 %s。%s" % (
             final["prereg_sha"][:8], dev["winner"], n_ok, 100 * n_ok / test["n_total"],
             "all_pass" if verify_pass else "FAIL",
             ("**判定 IMPROVEMENT_OBSERVED**，>19 达标，append-only 集成，对外选做更新为 20/20。" if integrate
              else "按预注册 decision 规则判定 NEGATIVE / NO_REGRESSION，对外选做保持 **19/20（95%，v448）**。"))),
        "",
        "## 方向与方法",
        "",
        "- 根因：v446/v448 定位 84×84 agentview 在目标区被遮挡，10005 进区但保持不住；腕部相机随末端近距离跟踪方块，是历史上未接入的感知轴。",
        "- 可行性：20/20 TEST 初态腕部视图稳定可见方块（orange frac min 0.0326，约 agentview 2×）。",
        "- 数据：`pusht_demos_term120_wrist_nc.hdf5`，确定性回放回填腕部帧，120/120 条 agentview 逐位一致（max diff 0）。",
        "- 单自由度：agentview(3ch)+wrist(3ch)=6ch；其余 120 示范 / 48000 步 / batch32 / lr3e-4 / chunk32 / kl1e-2 冻结到 v448 单帧配方（不与时序叠加）。",
        "- 两臂 seed 1111/2222；DEV 带 59600032–59600063（32 局，与 v453p/TEST 不相交）；replan {1,32}。",
        "",
        "## DEV 选臂",
        "",
        "| 组合 | n_ok/32 | mean_max_cov |",
        "|---|---|---|",
    ]
    for k, v in dev["dev_results"].items():
        lines.append("| %s | %d | %.4f |" % (k, v["n_ok"], v["mean_max_cov"]))
    lines += ["", "冻结选中 **%s**（replan=%d）。" % (dev["winner"], dev["winner_replan"]), "",
              "## 盲测与失败案例", "",
              "- TEST n_ok = %d/20，mean_max_cov = %.4f，失败 seed：%s" % (
                  n_ok, test["mean_max_cov"], final["failed_seeds"]),
              "- 逐 seed 明细见 `v455_blind_test.json`；独立复核对 hold/success 逐行重算 = %s。" % (
                  "一致" if verify_pass else "不一致"), "",
              "## 纪律", "",
              "- TEST 只在 DEV 选出唯一 winner 后运行一次；未参与任何选择或调参。",
              "- 无 best-of-N、无 TEST 后重训、capability_claim=False。",
              "- n=20 固定测试集，Wilson 95% CI 宽；结论为该测试集观察值，非总体显著性声明。",
              "- %s" % ("阳性结果 append-only 集成，权威权重/评测 JSON 入包。" if integrate
                        else "阴性结果如实发布，对外选做保持 v448 19/20。"),
              "",
              "源文件 SHA / 池 SHA / DEV/TEST 带见 `v455_frozen_preregistration.json`。",
              ""]
    with open(os.path.join(ROOT, "results/v455/v455_披露.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(json.dumps({k: final[k] for k in
                      ["verdict", "test_n_ok", "independent_verify", "facade_action"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
