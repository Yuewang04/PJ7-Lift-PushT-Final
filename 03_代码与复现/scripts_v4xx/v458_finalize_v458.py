"""v458 ensemble finalize: independent verify + verdict + disclosure. No facade edits."""
import hashlib
import json
import os
import datetime

ROOT = "/personal/wy/13_PJ7_Lift_ACT"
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
    pre = json.load(open(os.path.join(ROOT, "results/v458/v458_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(ROOT, "results/v458/v458_dev_winner.json")))
    test = json.load(open(os.path.join(ROOT, "results/v458/v458_blind_test.json")))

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
        round="v458", kind="PushT cross-checkpoint action ensemble final verdict",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(ROOT, "results/v458/v458_frozen_preregistration.json")),
        dev_winner=dev["winner"], dev_results=dev["dev_results"],
        winner_alpha=dev["winner_alpha"], winner_replan=dev["winner_replan"],
        ckpt448=dev["ckpt448"], ckpt455=dev["ckpt455"],
        test_n_ok=n_ok, test_n_total=test["n_total"],
        test_success_rate=round(n_ok / test["n_total"], 4),
        mean_max_cov=test["mean_max_cov"], failed_seeds=failed,
        reference_failures=dict(v448=v448_failed, v455=v455_failed),
        fixed_vs_references=fixed, newly_broken_vs_v448=broken,
        independent_verify=dict(recount=recount, inconsistent_seeds=inconsistent,
                                all_pass=verify_pass),
        verdict=verdict, integrate=integrate,
        facade_action=("update PushT to 20/20 (100%, v458)" if integrate
                       else "keep PushT 19/20 (95%, v448)"),
        one_shot=True, test_untouched_before_selection=True,
        capability_claim=False,
        boundary=("n=20 fixed test set; Wilson CI wide; observed-on-this-set only; "
                  "no test-set tuning; no best-of-N; no retrain after TEST"),
        blind_test_sha=sha(os.path.join(ROOT, "results/v458/v458_blind_test.json")),
    )
    with open(os.path.join(ROOT, "results/v458/v458_final_verdict.json"), "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    lines = [
        "# v458 选做 PushT 跨 checkpoint 动作集成 —— %s" % (
            "涨分披露" if integrate else "诚实阴性披露"),
        "",
        "## 结论",
        "",
        ("冻结预注册（SHA %s…）下，不改权重、不加数据，只在推理动作层融合 v448（时序单目）与 "
         "v455（双相机）：alpha=%.2f 乘 v448 归一化动作 chunk，加 (1-alpha) 乘 v455 的 chunk。"
         "DEV 新带 59600096–59600127 从三个 ensemble 臂中冻结 %s；固定 TEST 10000–10019 "
         "一次盲测 **%d/20（%.0f%%）**，独立复核 %s。%s" % (
             final["prereg_sha"][:8], dev["winner_alpha"], dev["winner"],
             n_ok, 100.0 * n_ok / test["n_total"],
             "all_pass" if verify_pass else "FAIL",
             "按预注册集成，选做更新为 20/20。" if integrate
             else "按预注册判定 %s，选做保持 **19/20（95%%，v448）**。" % verdict)),
        "",
        "## 为什么不重训也算新轴",
        "",
        "- 历史阴性集中在单策略内的推理聚合 / 检查点平均 / EMA（v449p、v450p）；本轮是"
        "**两个不同感知模态的权威 checkpoint 之间**做动作层融合，两者失败 seed 互补。",
        "- v448 唯一失败 10005（目标区遮挡）；v455 修好 10005 但新增 10004/10011。",
        "- 两 checkpoint 的 state/action 归一化逐位相同（max diff 0），可以安全在归一化动作空间混合。",
        "",
        "## DEV 选臂",
        "",
        "| 组合 | alpha | replan | n_ok/32 | mean_max_cov |",
        "|---|---:|---:|---:|---:|",
    ]
    for k, v in dev["dev_results"].items():
        lines.append("| %s | %.2f | %d | %d | %.4f |" % (
            k, v["alpha"], v["replan"], v["n_ok"], v["mean_max_cov"]))
    lines += ["", "仅 ENS_* 臂可参选；冻结选中 **%s**（alpha=%.2f, replan=%d）。" % (
        dev["winner"], dev["winner_alpha"], dev["winner_replan"]), "",
              "## 盲测与失败案例", "",
              "- TEST n_ok = %d/20，mean_max_cov = %.4f，失败 seed：%s" % (
                  n_ok, test["mean_max_cov"], failed),
              "- v448 历史失败：%s；v455 历史失败：%s。" % (v448_failed, v455_failed),
              "- 相对两个参考修复的 seed：%s；相对 v448 新出现的失败：%s。" % (fixed, broken),
              "- 逐 seed 明细见 `v458_blind_test.json`；独立复核 hold/success 逐行重算 = %s。" % (
                  "一致" if verify_pass else "不一致"),
              "",
              "## 纪律", "",
              "- TEST 只在 DEV 选出唯一 winner 后运行一次；未参与任何选择或调参。",
              "- 无重训、无 best-of-N、无 TEST 后调 alpha、capability_claim=False。",
              "- n=20 固定测试集，Wilson 95% CI 宽；结论为该测试集观察值，非总体显著性声明。",
              "- %s" % ("阳性结果 append-only 集成。" if integrate
                        else "阴性结果如实发布，不改门面成绩。"),
              "", "",
              ]
    with open(os.path.join(ROOT, "results/v458/v458_披露.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(json.dumps({k: final[k] for k in
                      ["verdict", "test_n_ok", "independent_verify", "facade_action"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
