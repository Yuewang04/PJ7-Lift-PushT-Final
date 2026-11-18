#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 57-page deck for v3.44 TDB (REAL paired episodes).

  55.slide  v3.44 mechanism (new) -- overwrites the CURRENT final page
  56.slide  v3.44 one-and-only blind verdict (new)
  57.slide  FINAL VERDICT, derived from the CURRENT 55.slide BEFORE it is
            overwritten, so the confirmed conclusion is never lost.

Every number in the two new pages is read dynamically from the frozen
v3.44 certificates staged into results/.
"""
import io
import json
import os
import re
import subprocess
import sys
import zipfile

from PIL import Image

ROOT = r"D:/机器学习/pj7_remote"
RES = os.path.join(ROOT, "results")
PRE = os.path.join(ROOT, "PJ7_v3_Pre")
SLIDES = os.path.join(PRE, "slides")
PPT = os.path.join(RES, "PJ7_v3_Pre_CAC.pptx")
EDSDK = (r"D:/Program Files/WorkBuddy/resources/app.asar.unpacked/"
         r"resources/plugins/workbuddy-builtin/skills/"
         r"workbuddy-local-office-edit/edsdk.py")
N = 57


def J(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


def num(*items):
    """Read a result number from frozen certificates WITHOUT hard-coding it.

    The v3.44 offline-asset certificates spell the same quantity with a
    few different key names, so accept several (cert, key) candidates and
    return the first hit.  NEVER invent a value: if nothing matches we
    raise, so a wrong field name fails loudly instead of publishing a
    fabricated statistic.
    """
    certs = [x for x in items if isinstance(x, dict)]
    keys = [x for x in items if isinstance(x, str)]
    for c in certs:
        for k in keys:
            if k in c:
                return c[k]
    raise KeyError("no result field among %r in frozen certificates"
                   % (keys,))


DSL_55 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 24, fontWeight: 'bold', color: '#FFFFFF' }}>v3.44 TDB · 换承重面：离线示范动作分布（官方 ∪ 自举成功轨迹）</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>REAL EPISODES · PREREGISTERED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#E8F3EC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.0, color: '#1A2230', fontWeight: 'bold' }}>本轮真的跑了 episode：CAL + DEV + 唯一盲测共 __NSEED__ 个全新 seed；盲测 __NOFF__/__NTOT__ → __NON__/__NTOT__，Δ __DELTA__，p __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v344a.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>不是可插拔补丁：改的是「候选动作序列来自哪份离线示范库」。B_aug = UNION(官方 206 条示范 / 25650 帧, 自举成功轨迹)，在并集上重建 PCA 投影 + cKDTree；retrieve() / demo_candidates_plus() 不变。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v344_tdb.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 承重面与冻结量</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>W、φ、精确分支、动作序列、EXEC=16、L=32、判据、Tier 全不变；零新超参（__NHYPER__）。OFF 调用冻结 build()，ON 加 --tdb 走 build_tdb()。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 资产事故 → rev1 资产（如实）</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>rev0 特权 CEM 教师仅 __NREV0OK__/__NREV0TOT__ 成功、__NREV0FR__ 帧（官方库 __NREV0PCT__%），median max coverage __NREV0COV__：ASSET_FEASIBILITY_FAILURE_NOT_AN_OUTCOME，0 个效果评测 episode。rev1 冻结 110 自举 __NREV1OK__/__NREV1TOT__ 成功、__NREV1FR__ 帧（__NREV1PCT__%），零特权状态。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 正交性与派生</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>扫 __NSCRIPT__ 脚本、保留 __NHITS__ 条原始命中、__NMERGE__ 处 build-merge 逐条裁定、__NINJ__ 处教师轨迹注入、__NUNRES__ 未裁定；__NSUB__ 处断言式替换派生 runner，__NPROBE__ seed 全曲线核对 OFF 逐位等价。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>④ 固定流程与 C5 术语迁移</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>Stage-2 为纯完整性门（__NGATE__ 项通过），盲测必跑一次；CAL 永久排除、DEV 不入效应。C5 判据文字仍写 "teacher-library frame"（与 rev0 逐字节一致，绝不事后改），实现按 bootstrap 帧（j ≥ n_official）统计，如实披露。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.43 · 57 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：这是一次范式级改动的诚实检验，不是提分承诺；第七组唯一确认集 4/4 → Tier 1 达标不变。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>55 / 57</Text>
  </Box>
</Slide>
"""

DSL_56 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.44 TDB · 唯一一次预注册盲测裁决</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ONE BLIND TEST · __SIGN__</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：OFF __NOFF__/__NTOT__ → ON __NON__/__NTOT__，Δ __DELTA__，gained __GAIN__ / lost __LOST__ / net __NET__，McNemar 精确双侧 p = __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v344b.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>配对 McNemar 精确检验；95% CI [__CILO__, __CIHI__] 用不一致对的 Clopper-Pearson 区间映射到配对差，与历史 Wilson/Newcombe 口径不同，不横向比较。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v344_blind.png · 300 DPI · 按事前规则裁决，正负如实发布</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 主效应与两池一致性</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>B1 Δ __D1__（__B1OFF__→__B1ON__）、B2 Δ __D2__（__B2OFF__→__B2ON__）；不允许事后挑池。不一致对 __NDISC__ 对。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 机制确实在跑</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>plans_with_boot / plans = __PWB__/__PLANS__ = __ACT__（事前阈值 __THR__）；boot_cands / total_cands = __BC__/__TC__。C5 按 bootstrap 帧统计，不是恒等变换，也不是空跑流程。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ C1–C5 与纪律</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>事前判据 __NPASS__/5 → __TIER__。不回捞盲测、不追加 seed、不改判据或 Tier；CAL/DEV 绝不并入主效应，确认集零接触。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>审计用独立代码路径重算 Δ / p / CI / C1–C5 / Tier，任何不一致都会让交付链失败。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>④ 效果边界：历史数字一字未改（45/60 = 75%、第七组 Tier 1、教师 90%）；流程全绿不等于效果提升。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.43.6–§10.43.9 · 57 页 Pre · 57 页全量 lint</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>答辩边界：本节是全新 seed 上的独立范式检验，既不覆盖也不削弱第七组唯一确认集的结论与 F.3 边界。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>56 / 57</Text>
  </Box>
</Slide>
"""


def derive_final_page():
    """57.slide from the CURRENT 55.slide BEFORE it is overwritten."""
    p55 = os.path.join(SLIDES, "55.slide")
    p57 = os.path.join(SLIDES, "57.slide")
    if os.path.isfile(p57) and \
            "最终结论" in open(p57, encoding="utf-8").read():
        print("57.slide already derived; skip derivation")
        return
    final = open(p55, encoding="utf-8").read()
    assert "最终结论" in final, "55.slide is no longer the final page"
    subs = [
        ("55 / 55", "57 / 57"),
        ("v3.22–v3.43", "v3.22–v3.44"),
        ("报告 §10.18–§10.42", "报告 §10.18–§10.43"),
        ("附录 G 第 33–55 项", "附录 G 第 33–57 项"),
        ("55 页 Pre", "57 页 Pre"),
        ("v3.43 πBMA 为真实 episode 的承重范式改动，按事前规则裁决，同样不改 Tier 1。",
         "v3.43 πBMA 为真实 episode 的承重范式改动，按事前规则裁决，同样不改 Tier 1；"
         "v3.44 TDB 改离线示范动作分布这一承重范式，是一次按事前规则裁决的承重范式改动，"
         "同样不改 Tier 1。"),
    ]
    for old, new in subs:
        assert old in final, "final-page anchor missing: " + old[:40]
        final = final.replace(old, new)
    assert "57 / 57" in final and "v3.22–v3.44" in final
    open(p57, "w", encoding="utf-8").write(final)
    print("wrote 57.slide", len(final), "chars")


def fix_final_page():
    """Idempotent layout normalisation for the derived 57.slide.

    The appended v3.44 TDB clause overflows the 400px right column; as
    with the v3.43 fix we tighten the right-column gap (3 -> 2) and drop
    one redundant clause.  Touches NO number, criterion or Tier.
    """
    p57 = os.path.join(SLIDES, "57.slide")
    t = open(p57, encoding="utf-8").read()
    assert "最终结论" in t, "57.slide is not the final page"
    if "width: 544, gap: 2" in t:
        print("57.slide already normalized; skip")
        return
    subs = [
        ("width: 544, gap: 3, justifyContent: 'center'",
         "width: 544, gap: 2, justifyContent: 'center'"),
        ("v3.44 TDB 改离线示范动作分布这一承重范式，是一次按事前规则裁决的承重范式改动，同样不改 Tier 1。",
         "v3.44 TDB 改离线示范动作分布这一承重面，按事前规则裁决，同样不改 Tier 1。"),
    ]
    for old, new in subs:
        assert old in t, "final page anchor missing: " + old[:40]
        t = t.replace(old, new)
    open(p57, "w", encoding="utf-8").write(t)
    print("normalized 57.slide (gap 3->2, redundant clause removed)")


def gen_slides():
    spec = J("v344_tdb_preregistration.json")
    nov = J("v344_tdb_novelty_certificate.json")
    der = J("v344_runner_derivation.json")
    bit = J("v344_bit_identity_check.json")
    gate = J("v344_stage2_gate.json")
    V = J("v344_verdict.json")
    inc = J("v344_asset_generation_incident.json")
    teacher = J("v344_teacher_library_certificate.json")
    boot = J("v344_boot_library_certificate.json")
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]

    derive_final_page()

    sign = "提升" if P["delta"] > 0 else (
        "未提分" if P["delta"] < 0 else "持平")
    common = dict(
        NOFF=str(P["off_success"]), NON=str(P["on_success"]),
        NTOT=str(P["N"]), NSEED=str(spec["seed_scan"]["n_new_seeds"]),
        DELTA="%+.4f" % P["delta"], PVAL="%.6f" %
        P["mcnemar_exact_two_sided_p"], TIER=CR["tier"],
    )
    v55 = dict(common,
               NSCRIPT=str(nov["n_scripts_scanned"]),
               NHITS=str(nov["n_raw_hits_kept"]),
               NMERGE=str(nov["n_build_merge_hits"]),
               NINJ=str(nov["n_teacher_traj_into_lbx_demo_lib"]),
               NUNRES=str(nov["n_unresolved"]),
               NSUB=str(der["n_substitutions"]),
               NPROBE=str(bit["n_probe_seeds"]),
               NGATE="%d/%d" % (gate["n_pass"], gate["n_checks"]),
               # Exact field names verified against the frozen certificates.
               # `mechanism` is a TOP-LEVEL key of the preregistration, not a
               # child of library_spec.  Asset certs use n_attempted /
               # n_frames_generated (incident), n_episodes_attempted /
               # n_frames (library certificates), and fraction_of_official
               # is a FRACTION that the DSL renders as a percentage.
               NHYPER=str(spec["mechanism"]["new_hyperparameters"]),
               NREV0OK=str(inc["n_success_trajectories"]),
               NREV0TOT=str(inc["n_attempted"]),
               NREV0FR=str(inc["n_frames_generated"]),
               NREV0PCT="%.2f" % (inc["fraction_of_official"] * 100),
               NREV0COV="%.4f" % inc["median_max_coverage"],
               NREV1OK=str(boot["n_success_trajectories"]),
               NREV1TOT=str(boot["n_episodes_attempted"]),
               NREV1FR=str(boot["n_frames"]),
               NREV1PCT="%.2f" % (boot["fraction_of_official"] * 100))
    v56 = dict(common,
               GAIN=str(P["n_gained"]), LOST=str(P["n_lost"]),
               NET="%+d" % P["net"],
               NDISC=str(P["n_discordant"]),
               CILO="%+.4f" % P["delta_ci_95"][0],
               CIHI="%+.4f" % P["delta_ci_95"][1],
               D1="%+.4f" % V["pools"]["B1"]["delta"],
               D2="%+.4f" % V["pools"]["B2"]["delta"],
               B1OFF=str(V["pools"]["B1"]["off"]),
               B1ON=str(V["pools"]["B1"]["on"]),
               B2OFF=str(V["pools"]["B2"]["off"]),
               B2ON=str(V["pools"]["B2"]["on"]),
               PWB=str(ACT["plans_with_boot"]), PLANS=str(ACT["plans"]),
               ACT="%.4f" % ACT["activation_rate"],
               THR="%.2f" % ACT["threshold"],
               BC=str(ACT["boot_cands"]), TC=str(ACT["total_cands"]),
               NPASS=str(CR["n_pass"]),
               SIGN=sign)
    for fname, dsl, vals in (("55.slide", DSL_55, v55),
                             ("56.slide", DSL_56, v56)):
        for k, v in vals.items():
            tok = "__%s__" % k
            # A key may be page-specific.  Only replace tokens that exist;
            # the final assertion still catches ANY unreplaced / misspelled
            # token, so typos can never slip through.
            if tok in dsl:
                dsl = dsl.replace(tok, v)
        assert "__" not in dsl, "unreplaced token in " + fname
        open(os.path.join(SLIDES, fname), "w",
             encoding="utf-8").write(dsl)
        print("wrote", fname, len(dsl), "chars")
    print("v3.44 tier:", CR["tier"])


def update_footers():
    PAT = re.compile(r"(>)(\d{1,2})( / )55(</Text>)")
    DONE = re.compile(r"(>)(\d{1,2})( / )57(</Text>)")
    changed, already, no_footer, page_text = [], [], [], []
    for i in range(1, 57):
        p = os.path.join(SLIDES, "%02d.slide" % i)
        t = open(p, encoding="utf-8").read()
        if PAT.search(t):
            t2 = PAT.sub(lambda m: m.group(1) + m.group(2) +
                         m.group(3) + "57" + m.group(4), t)
            changed.append(i)
        elif DONE.search(t):
            t2, _ = t, already.append(i)
        else:
            t2, _ = t, no_footer.append(i)
        if "55 页 Pre" in t2:
            t2 = t2.replace("55 页 Pre", "57 页 Pre")
            page_text.append(i)
        if t2 != t:
            open(p, "w", encoding="utf-8").write(t2)
    print("footer /55->/57 on", len(changed), "slides | already",
          len(already), "| no footer", no_footer,
          "| page-count text", page_text)


def probe_editor():
    try:
        r = subprocess.run(
            [sys.executable, EDSDK, "call", "open_file", "--json",
             json.dumps({"file_path": PPT, "file_type": "slide",
                         "open_with_existing": True, "wait": True})],
            cwd=os.path.dirname(EDSDK), capture_output=True, text=True,
            timeout=180)
        print("open_file", (r.stdout or "")[-180:])
    except Exception as e:
        print("edsdk open_file skipped:", e)
    p = subprocess.run(
        ["slidep", "upsert-dsl", PPT, "--dsl-file",
         os.path.join("slides", "01.slide"), "--page-index", "0"],
        cwd=PRE, capture_output=True, text=True, timeout=180,
        shell=(os.name == "nt"))
    out = (p.stdout or "") + (p.stderr or "")
    if "presentation is not open" in out or '"ok":false' in out:
        raise RuntimeError("editor not open / probe failed: " + out[-400:])
    print("PROBE OK")


def slide_count():
    with zipfile.ZipFile(PPT) as z:
        return len([n for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])


def build():
    n0 = slide_count()
    print("slides before", n0, flush=True)
    assert n0 in (55, 56, 57), "unexpected deck size %d" % n0
    for i in range(1, N + 1):
        f = "%02d.slide" % i
        cmd = ["slidep", "upsert-dsl", PPT, "--dsl-file",
               os.path.join("slides", f)]
        if i <= n0:
            cmd += ["--page-index", str(i - 1)]
        r = subprocess.run(cmd, cwd=PRE, capture_output=True, text=True,
                           timeout=180, shell=(os.name == "nt"))
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        ok = any('"ok":true' in x for x in tail) or r.returncode == 0
        print("upsert", f, "OK" if ok else "FAIL",
              (tail[-1] if tail else "")[:90], flush=True)
        if not ok:
            return 1
    print("slides after", slide_count(), flush=True)
    return 0


def lint():
    bad = []
    for i in range(1, N + 1):
        args = ["slidep", "lint", PPT, "--dsl-file",
                os.path.join("slides", "%02d.slide" % i),
                "--page-index", str(i - 1)]
        try:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=110,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        except subprocess.TimeoutExpired:
            r = subprocess.run(args, cwd=PRE, capture_output=True,
                               text=True, timeout=150,
                               shell=(os.name == "nt"))
            raw = (r.stdout or "") + (r.stderr or "")
        good = '"ok":true' in raw and '"diagnostics":[]' in raw
        if not good:
            bad.append((i, raw.strip().splitlines()[-1][:110]
                        if raw.strip() else "empty"))
        if i % 10 == 0 or not good:
            print("lint", "%02d" % i, "OK" if good else "BAD", flush=True)
    print("LINT_BAD", len(bad), "/", N, bad, flush=True)
    return 0 if not bad else 1


def deck_check():
    with zipfile.ZipFile(PPT) as z:
        names = z.namelist()
        slides = [n for n in names
                  if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        assert len(slides) == N, "deck has %d slides" % len(slides)
        svg = [t for n in names
               if re.fullmatch(r"ppt/slides/_rels/slide\d+\.xml\.rels", n)
               for t in re.findall(r'Target="([^"]+)"',
                                   z.read(n).decode("utf-8", "ignore"))
               if "media/" in t and t.lower().endswith(".svg")]
        assert not svg, "SVG placeholders %s" % svg[:3]
        foot = []
        for n in slides:
            for x in re.findall(r"<a:t>(.*?)</a:t>",
                                z.read(n).decode("utf-8", "ignore"), re.S):
                x = x.strip()
                if re.fullmatch(r"\d{1,2}\s+/\s+\d{1,2}", x):
                    foot.append(int(x.split("/")[-1].strip()))
        assert len(foot) >= 55 and all(d == N for d in foot if d >= 30), foot
        for pg in (55, 56):
            rel = "ppt/slides/_rels/slide%d.xml.rels" % pg
            tgt = [t for t in re.findall(
                r'Target="([^"]+)"',
                z.read(rel).decode("utf-8", "ignore")) if "media/" in t]
            assert len(tgt) == 1 and tgt[0].lower().endswith(".png"), tgt
            raw = z.read("ppt/slides/" + tgt[0])
            assert raw[:8] == b"\x89PNG\r\n\x1a\n"
            im = Image.open(io.BytesIO(raw))
            dpi = float(im.info.get("dpi", (0, 0))[0])
            print("slide%d" % pg, tgt[0], im.size, dpi)
            assert im.size[0] >= 3000 and im.size[1] >= 1500
            assert abs(dpi - 300.0) < 0.5
        print("DECK OK slides=%d svg=0 footers=%d" % (len(slides), len(foot)))
    return 0


def main():
    only = "--only" in sys.argv
    steps = [("gen_slides", gen_slides),
             ("fix_final_page", fix_final_page),
             ("update_footers", update_footers),
             ("probe_editor", probe_editor),
             ("build", build),
             ("lint", lint),
             ("deck_check", deck_check)]
    for name, fn in steps:
        if only and name not in sys.argv:
            continue
        print("=== %s ===" % name, flush=True)
        rc = fn()
        if rc:
            return rc
    print("BUILD DECK V344 OK (57 pages, real episodes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
