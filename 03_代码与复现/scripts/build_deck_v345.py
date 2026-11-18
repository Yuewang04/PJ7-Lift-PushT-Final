#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the 59-page deck for v3.45 ORB (REAL paired episodes).

  57.slide  v3.45 ORB mechanism (new) -- overwrites the CURRENT final page
  58.slide  v3.45 one-and-only blind verdict (new)
  59.slide  FINAL VERDICT, derived from the CURRENT 57.slide BEFORE it is
            overwritten, so the v3.44 confirmed conclusion is never lost.

  57 / 57 -> 59 / 59, v3.22-v3.44 -> v3.22-v3.45,
  report 10.18-10.43 -> 10.18-10.44, appendix G 33-57 -> 33-59,
  57 页 Pre -> 59 页 Pre, plus one appended v3.45 ORB conclusion clause.
  All footers -> /59; the two 300-DPI image pages are (57, 58).

Every RESULT number in the two new pages is read dynamically from the
frozen v3.45 certificates staged into results/ (above all v345_verdict.json).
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
N = 59


def J(name):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return json.load(f)


DSL_57 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 23, fontWeight: 'bold', color: '#FFFFFF' }}>v3.45 ORB · 换承重面：episode 内覆盖增益验证片段的在线检索邻居注入</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>REAL EPISODES · PREREGISTERED</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#E8F3EC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.0, color: '#1A2230', fontWeight: 'bold' }}>本轮真的跑了 episode：CAL + DEV + 唯一盲测共 __NSEED__ 个全新 seed；盲测 __NOFF__/__NTOT__ → __NON__/__NTOT__，Δ __DELTA__，p __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v345a.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>不是可插拔补丁：改的是「第一层检索邻居来自哪里」。在冻结全局库之外，episode 内把实测覆盖增益为正的已执行片段存入在线 bank，后续规划步按冻结 AP 度量注入为额外候选；库每 episode 起始为空、不跨 episode、不重建冻结 cKDTree。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v345_orb.png · 300 DPI · 数字全部由冻结 JSON 动态读出</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 承重面与冻结量</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>W、φ、AP 度量、top_B=6、EXEC=16、L=32、KNN=6、判据、Tier 全不变；零新超参（__NHYPER__）。OFF 调冻结 110，ON 加 --orb 走 350_pusht_orb.py。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② PROBE 事故 → rev1 runner（如实）</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>rev0 激活计数跨 episode 累积；__NINC0__ 个效果 episode 前发现并修复（仅重置计数器），派生 rev__NREV__（__NSUB__ 处断言式替换），判据 / Tier / 统计 / 控制动作一字未改。属统计口径缺陷，非结果判定。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ 正交性与派生</Text>
        <Text style={{ fontSize: 11.5, color: '#4A5568', lineHeight: 1.22 }}>扫 __NSCRIPT__ 脚本、__NHITS__ 条原始命中、__NUNRES__ 处未裁定；__NPRIOR__ 类先验工作全部裁定 NOT_ORB（含 v3.44 离线库合并）。OFF 路径逐位等价冻结 110。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>④ 固定流程与 C5</Text>
        <Text style={{ fontSize: 11.3, color: '#4A5568', lineHeight: 1.20 }}>Stage-2 为纯完整性门，盲测必跑一次；CAL 永久排除、DEV 不入效应。C5 事前冻结为「至少 5% 规划步注入 ORB 候选」（plans_with_orb / plans ≥ 0.05），未事后改判据。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.44 · 59 页 Pre · 全量归档与 md5 同步</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>边界：这是一次范式级改动的诚实检验，不是提分承诺；流程全绿不等于效果提升、机制激活率高不等于有效。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>57 / 59</Text>
  </Box>
</Slide>
"""

DSL_58 = """<Slide style={{ width: '1280px', height: '720px', background: '#FFFFFF', fontFamily: 'Microsoft YaHei', padding: 0 }}>
  <Box style={{ height: 72, background: '#1E4FA8', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', padding: '0 60px' }}>
    <Text style={{ fontSize: 25, fontWeight: 'bold', color: '#FFFFFF' }}>v3.45 ORB · 唯一一次预注册盲测裁决</Text>
    <Text style={{ fontSize: 16, color: '#C9D9F0' }}>ONE BLIND TEST · __SIGN__</Text>
  </Box>
  <Box style={{ height: 550, padding: '16px 60px 0 60px', gap: 12 }}>
    <Box style={{ height: 48, background: '#FCEDEC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230', fontWeight: 'bold' }}>裁决：OFF __NOFF__/__NTOT__ → ON __NON__/__NTOT__，Δ __DELTA__，gained __GAIN__ / lost __LOST__ / net __NET__，McNemar 精确双侧 p = __PVAL__，__TIER__。</Text>
    </Box>
    <Box style={{ height: 400, flexDirection: 'row', gap: 24 }}>
      <Box style={{ width: 590, gap: 10, justifyContent: 'center' }}>
        <Image src="assets/ppt_v345b.png" style={{ width: 570, height: 280, objectFit: 'contain' }} />
        <Text style={{ fontSize: 13.2, color: '#4A5568', lineHeight: 1.40 }}>配对 McNemar 精确检验；95% CI [__CILO__, __CIHI__] 用不一致对的 Clopper-Pearson 区间映射到配对差，与历史 Wilson/Newcombe 口径不同，不横向比较。</Text>
        <Text style={{ fontSize: 12.4, color: '#8B97A8' }}>fig_v3_v345_blind.png · 300 DPI · 按事前规则裁决，正负如实发布</Text>
      </Box>
      <Box style={{ width: 544, gap: 3, justifyContent: 'center' }}>
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#1E4FA8' }}>① 主效应与两池一致性</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>B1 Δ __D1__（__B1OFF__→__B1ON__）、B2 Δ __D2__（__B2OFF__→__B2ON__）；不允许事后挑池。不一致对 __NDISC__ 对。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#B45F06' }}>② 机制确实在跑</Text>
        <Text style={{ fontSize: 12.0, color: '#4A5568', lineHeight: 1.26 }}>plans_with_orb / plans = __PWB__/__PLANS__ = __ACT__（事前阈值 __THR__）；orb_cands / total_cands = __OC__/__TC__。每行按 episode 独立计数，裁决对行求和一次。不是恒等变换，但激活率高 ≠ 有效。</Text>
        <Box style={{ width: 540, height: 1, background: '#D6DCE5' }} />
        <Text style={{ fontSize: 17.0, fontWeight: 'bold', color: '#C0392B' }}>③ C1–C5 与纪律</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>事前判据 __NPASS__/5 → __TIER__。不回捞盲测、不追加 seed、不改判据或 Tier；CAL/DEV 绝不并入主效应，确认集零接触。</Text>
        <Text style={{ fontSize: 11.7, color: '#4A5568', lineHeight: 1.24 }}>审计用独立代码路径重算 Δ / p / CI / C1–C5 / Tier，任何不一致都会让交付链失败。</Text>
        <Text style={{ fontSize: 11.7, color: '#1A2230', lineHeight: 1.24 }}>④ 效果边界：历史数字一字未改（45/60 = 75%、17/20 vs 7/20、p=0.012939、Tier 1、教师 90%）；未提分（负向）如实发布，流程全绿不等于效果提升。</Text>
        <Text style={{ fontSize: 12.0, color: '#8B97A8' }}>报告 §10.44.6–§10.44.9 · 59 页 Pre · 59 页全量 lint</Text>
      </Box>
    </Box>
    <Box style={{ height: 50, background: '#F7F9FC', justifyContent: 'center', padding: '0 24px' }}>
      <Text style={{ fontSize: 14.2, color: '#1A2230' }}>答辩边界：本节是全新 seed 上的独立范式检验，既不覆盖也不削弱第七组唯一确认集的结论与 F.3 边界。</Text>
    </Box>
  </Box>
  <Box style={{ height: 98, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', padding: '48px 60px 0 60px' }}>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>PJ7 v3 · 课程 Pre 汇报</Text>
    <Text style={{ fontSize: 14, color: '#8B97A8' }}>58 / 59</Text>
  </Box>
</Slide>
"""

# One appended v3.45 ORB conclusion clause on the derived final page.
ORB_CLAUSE = (
    "v3.45 ORB 改在线检索邻居这一承重面，负向如实发布，同样不改 Tier 1。")
# The v3.44 conclusion clause exists in two spellings (before/after
# v344 fix_final_page); accept either so the append never depends on which
# one the remote 57.slide happens to carry.
TAIL_ANCHORS = [
    "v3.44 TDB 改离线示范动作分布这一承重面，按事前规则裁决，同样不改 Tier 1。",
    "v3.44 TDB 改离线示范动作分布这一承重范式，是一次按事前规则裁决的承重范式改动，同样不改 Tier 1。",
]


def derive_final_page():
    """59.slide from the CURRENT 57.slide BEFORE it is overwritten."""
    p57 = os.path.join(SLIDES, "57.slide")
    p59 = os.path.join(SLIDES, "59.slide")
    if os.path.isfile(p59) and \
            "最终结论" in open(p59, encoding="utf-8").read():
        print("59.slide already derived; skip derivation")
        return
    final = open(p57, encoding="utf-8").read()
    assert "最终结论" in final, "57.slide is no longer the final page"
    subs = [
        ("57 / 57", "59 / 59"),
        ("v3.22–v3.44", "v3.22–v3.45"),
        ("报告 §10.18–§10.43", "报告 §10.18–§10.44"),
        ("附录 G 第 33–57 项", "附录 G 第 33–59 项"),
        ("57 页 Pre", "59 页 Pre"),
    ]
    for old, new in subs:
        assert old in final, "final-page anchor missing: " + old[:40]
        final = final.replace(old, new)
    for a in TAIL_ANCHORS:
        if a in final:
            final = final.replace(a, a + ORB_CLAUSE, 1)
            break
    else:
        anchor = "同样不改 Tier 1。"
        idx = final.rfind(anchor)
        assert idx >= 0, "cannot locate v3.44 conclusion to append ORB"
        j = idx + len(anchor)
        final = final[:j] + ORB_CLAUSE + final[j:]
    assert "59 / 59" in final and "v3.22–v3.45" in final
    open(p59, "w", encoding="utf-8").write(final)
    print("wrote 59.slide", len(final), "chars")


def fix_final_page():
    """Idempotent layout normalisation for the derived 59.slide.

    v3.44's fix_final_page already normalised 57.slide to gap:2.  The v3.45
    appended ORB conclusion clause makes the right column 25px taller, so
    the derived 59.slide needs gap:1 and slightly tighter leading on the
    long chronology paragraph to stay inside the 400px row
    (child-containment bottom+25px).  Touches NO number, criterion or Tier.
    """
    p59 = os.path.join(SLIDES, "59.slide")
    t = open(p59, encoding="utf-8").read()
    assert "最终结论" in t, "59.slide is not the final page"
    orig = t
    for old in ("width: 544, gap: 3, justifyContent: 'center'",
                "width: 544, gap: 2, justifyContent: 'center'"):
        t = t.replace(old, "width: 544, gap: 1, justifyContent: 'center'")
    t = t.replace("fontSize: 12.6, color: '#1A2230', lineHeight: 1.30",
                  "fontSize: 12.6, color: '#1A2230', lineHeight: 1.26")
    assert "width: 544, gap: 1, justifyContent: 'center'" in t, \
        "final page gap anchor missing"
    assert "lineHeight: 1.26" in t, "chronology leading anchor missing"
    if t == orig:
        print("59.slide already normalized; skip")
        return
    open(p59, "w", encoding="utf-8").write(t)
    print("normalized 59.slide (gap -> 1, leading -> 1.26)")


def gen_slides():
    # Only REAL v3.45 certificates (no v3.44 boot/teacher/incident assets).
    spec = J("v345_orb_preregistration.json")
    nov = J("v345_orb_novelty_certificate.json")
    der = J("v345_runner_derivation.json")
    inc = J("v345_probe_stat_incident.json")
    V = J("v345_verdict.json")
    P, CR, ACT = V["primary"], V["criteria"], V["mechanism_activation"]
    ss = nov["source_scan"]

    derive_final_page()

    sign = "提升" if P["delta"] > 0 else (
        "未提分" if P["delta"] < 0 else "持平")
    common = dict(
        NOFF=str(P["off_success"]), NON=str(P["on_success"]),
        NTOT=str(P["N"]),
        NSEED=str(spec["seeds"]["n_effect_seeds"]),
        DELTA="%+.4f" % P["delta"],
        PVAL="%.6f" % P["mcnemar_exact_two_sided_p"], TIER=CR["tier"])
    v57 = dict(common,
               NSCRIPT=str(ss["files_scanned"]),
               NHITS=str(ss["raw_hits"]),
               NUNRES=str(ss["unresolved"]),
               NPRIOR=str(len(nov["prior_art"])),
               NSUB=str(der["n_substitutions"]),
               NREV=str(der["revision"]),
               NINC0=str(inc["effect_estimation_episodes_run_before_fix"]),
               NHYPER=str(spec["mechanism"]["new_hyperparameters"]))
    v58 = dict(common,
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
               PWB=str(ACT["plans_with_orb"]), PLANS=str(ACT["plans"]),
               ACT="%.4f" % ACT["activation_rate"],
               THR="%.2f" % ACT["threshold"],
               OC=str(ACT["orb_cands"]), TC=str(ACT["total_cands"]),
               NPASS=str(CR["n_pass"]),
               SIGN=sign)
    for fname, dsl, vals in (("57.slide", DSL_57, v57),
                             ("58.slide", DSL_58, v58)):
        for k, v in vals.items():
            tok = "__%s__" % k
            if tok in dsl:
                dsl = dsl.replace(tok, v)
        assert "__" not in dsl, "unreplaced token in " + fname
        open(os.path.join(SLIDES, fname), "w",
             encoding="utf-8").write(dsl)
        print("wrote", fname, len(dsl), "chars")
    print("v3.45 tier:", CR["tier"])


def update_footers():
    PAT = re.compile(r"(>)(\d{1,2})( / )57(</Text>)")
    DONE = re.compile(r"(>)(\d{1,2})( / )59(</Text>)")
    changed, already, no_footer, page_text = [], [], [], []
    for i in range(1, 59):
        p = os.path.join(SLIDES, "%02d.slide" % i)
        t = open(p, encoding="utf-8").read()
        if PAT.search(t):
            t2 = PAT.sub(lambda m: m.group(1) + m.group(2) +
                         m.group(3) + "59" + m.group(4), t)
            changed.append(i)
        elif DONE.search(t):
            t2, _ = t, already.append(i)
        else:
            t2, _ = t, no_footer.append(i)
        if "57 页 Pre" in t2:
            t2 = t2.replace("57 页 Pre", "59 页 Pre")
            page_text.append(i)
        if t2 != t:
            open(p, "w", encoding="utf-8").write(t2)
    print("footer /57->/59 on", len(changed), "slides | already",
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
    assert n0 in (57, 58, 59), "unexpected deck size %d" % n0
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
        assert len(foot) >= 57 and all(d == N for d in foot if d >= 30), foot
        for pg in (57, 58):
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
    print("BUILD DECK V345 OK (59 pages, real episodes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
