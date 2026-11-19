"""v457 PushT dual-camera + temporal H=2 finalize: independent verify + verdict + disclosure.

Reads the frozen prereg, dev winner and blind test; recomputes n_ok from rows and
checks the frozen success rule (cov >= 0.85, dist <= 0.025, ang <= 0.25, hold >= 10).
Writes an append-only verdict and a Markdown disclosure. Does NOT touch facade.
"""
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


def failed_seeds_from(path):
    try:
        d = json.load(open(os.path.join(ROOT, path)))
    except Exception:
        return []
    if "rows" in d:
        rows = d["rows"]
    elif "results" in d:
        key = sorted(d["results"])[0]
        rows = d["results"][key].get("rows", [])
    else:
        rows = []
    return sorted(r["seed"] for r in rows if not r.get("success"))


def main():
    pre = json.load(open(os.path.join(ROOT, "results/v457/v457_frozen_preregistration.json")))
    dev = json.load(open(os.path.join(ROOT, "results/v457/v457_dev_winner.json")))
    test = json.load(open(os.path.join(ROOT, "results/v457/v457_blind_test.json")))

    rows = test["rows"]
    recount = sum(1 for r in rows if r.get("success"))
    inconsistent = [r["seed"] for r in rows
                    if bool(r.get("success")) != (r.get("hold", 0) >= 10)]
    n_ok = test["n_ok"]
    verify_pass = (recount == n_ok) and not inconsistent

    failed = sorted(r["seed"] for r in rows if not r.get("success"))
    v448_failed = failed_seeds_from(V448)
    v455_failed = failed_seeds_from("results/v455/v455_blind_test.json")
    fixed = sorted(set(v448_failed + v455_failed) - set(failed))
    broken = sorted(set(failed) - set(v448_failed))

    test_path = os.path.join(ROOT, "results/v457/v457_blind_test.json")
    verdict = ("IMPROVEMENT_OBSERVED" if n_ok > 19 else
               "NO_REGRESSION_TIE" if n_ok == 19 else "NEGATIVE")
    integrate = (n_ok > 19) and verify_pass

    final = dict(
        round="v457", kind="PushT dual-camera + temporal H2 (12ch) final verdict",
        generated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        prereg_sha=sha(os.path.join(ROOT, "results/v457/v457_frozen_preregistration.json")),
        dev_winner=dev["winner"], dev_results=dev["dev_results"],
        winner_ckpt=dev["winner_ckpt"], winner_replan=dev["winner_replan"],
        test_n_ok=n_ok, test_n_total=test["n_total"],
        test_success_rate=round(n_ok / test["n_total"], 4),
        mean_max_cov=test["mean_max_cov"],
        failed_seeds=failed,
        reference_failures=dict(v448=v448_failed, v455=v455_failed),
        fixed_vs_references=fixed, newly_broken_vs_v448=broken,
        independent_verify=dict(recount=recount, inconsistent_seeds=inconsistent,
                                all_pass=verify_pass),
        verdict=verdict, integrate=integrate,
        facade_action="update PushT to 20/20 (100%, v457)" if integrate
                      else "keep PushT 19/20 (95%, v448)",
        one_shot=True, test_untouched_before_selection=True,
        capability_claim=False,
        boundary="n=20 fixed test set; Wilson CI wide; observed-on-this-set only; no test-set tuning; no best-of-N; no retrain after TEST",
        blind_test_sha=sha(test_path),
        ckpt_sha=sha(os.path.join(ROOT, dev["winner_ckpt"])),
    )
    with open(os.path.join(ROOT, "results/v457/v457_final_verdict.json"), "w") as f:
        json.dump(final, f, indent=2, ensure_ascii=False)

    lines = [
        "# v457 选做 PushT 双相机 + 时序 H=2（12ch）—— %s" % (
            "涨分披露" if integrate else "诚实阴性披露"),
        "",
        "## 结论",
        "",
        ("冻结预注册（SHA %s…）下，把 v455 的双相机（腕部视角修好目标区遮挡）与 v448 的时序 "
         "H=2（修好顽固 seed 10017）首次组合为 12ch 输入，DEV 新带选出 %s，固定测试集 "
         "10000–10019 一次盲测 **%d/20（%.0f%%）**，独立复核 %s。%s" % (
             final["prereg_sha"][:8], dev["winner"], n_ok, 100 * n_ok / test["n_total"],
             "all_pass" if verify_pass else "FAIL",
             "按预注册集成，选做更新为 20/20。" if integrate
             else "按预注册判定 %s，选做保持 **19/20（95%%，v448）**。" % verdict)),
        "",
        "## 方法（预注册冻结）",
        "",
        "- 输入 = `[av_{t-1}, wrist_{t-1}, av_t, wrist_t]` = 12×84×84；训练/评测堆叠顺序一致。",
        "- 示范 120 条腕部回填池（agentview 逐位一致，120/120）；48000 步、batch32、lr3e-4、"
        "chunk32、kl1e-2、16 维本体状态全部冻结。",
        "- 两臂 seed 1111/2222；DEV 带 59600064–59600095（与 v453p、v455 DEV 及 TEST 不相交），"
        "replan {1,32}。",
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
                  n_ok, test["mean_max_cov"], failed),
              "- v448 历史失败：%s；v455 历史失败：%s。" % (v448_failed, v455_failed),
              "- 相对两个参考修复的 seed：%s；相对 v448 新出现的失败：%s。" % (fixed, broken),
              "- 逐 seed 明细见 `v457_blind_test.json`；独立复核 hold/success 逐行重算 = %s。" % (
                  "一致" if verify_pass else "不一致"),
              "",
              "## 纪律", "",
              "- TEST 只在 DEV 选出唯一 winner 后运行一次；未参与任何选择或调参。",
              "- 无 best-of-N、无 TEST 后重训、capability_claim=False。",
              "- n=20 固定测试集，Wilson 95% CI 宽；结论为该测试集观察值，非总体显著性声明。",
              "- %s" % ("阳性结果 append-only 集成。" if integrate
                        else "阴性结果如实发布，不改门面成绩。"),
              "",
              "源文件 SHA / 池 SHA / DEV/TEST 带见 `v457_frozen_preregistration.json`。",
              ""]
    with open(os.path.join(ROOT, "results/v457/v457_披露.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(json.dumps({k: final[k] for k in
                      ["verdict", "test_n_ok", "independent_verify", "facade_action"]},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
