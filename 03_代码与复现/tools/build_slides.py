#!/usr/bin/env python3
"""LEGACY（已停用）: build the old 32-slide large-font projection PPTX (15 main + 17 appendix) and export PDF with 32 bookmarks.

当前最终答辩材料为 `02_Pre汇报/PJ7_期末答辩汇报.pptx`（16 页，含逐页讲稿备注）。
本脚本仅留档用于复现旧版 32 页草稿，输出文件名带 `_旧版32页` 后缀，不会覆盖最终版。"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

TOOLS_DIR = Path(__file__).resolve().parent
CODE_DIR = TOOLS_DIR.parent
REPO = CODE_DIR.parent
FIGS = REPO / "assets" / "pub_figs"
SCENES = REPO / "assets" / "clean_scenes"
VIDEOS = REPO / "02_Pre汇报" / "demo_videos"
POSTERS = REPO / "assets" / "rollouts" / "posters"
OUT_PPTX = REPO / "02_Pre汇报" / "PJ7_期末答辩汇报_旧版32页.pptx"
OUT_PDF = REPO / "02_Pre汇报" / "PJ7_期末答辩汇报_旧版32页.pdf"

# Swiss Gallery · Warm Alabaster Editorial Palette
NAVY = RGBColor(0x1A, 0x1B, 0x1E)       # Obsidian Editorial Ink
NAVY_MID = RGBColor(0x2C, 0x35, 0x3D)   # Graphite Slate
ALABASTER = RGBColor(0xF5, 0xF3, 0xEE)  # Warm Museum Alabaster (Cover / Closing)
STEEL = RGBColor(0x38, 0x56, 0x70)      # Muted Nordic Slate
SKY = RGBColor(0x2A, 0x6B, 0x5C)        # Deep Forest Accent
TEAL = RGBColor(0x2A, 0x6B, 0x5C)       # Deep Botanical Forest-Sage
BRICK = RGBColor(0xB4, 0x4E, 0x42)      # Matte Terracotta
INK = RGBColor(0x2D, 0x2E, 0x32)        # Body Charcoal
MUTED = RGBColor(0x70, 0x6C, 0x64)      # Warm Stone Gray
LINE = RGBColor(0xD8, 0xD2, 0xC7)       # Architectural Hairline
SUBTLE = RGBColor(0xF5, 0xF3, 0xEE)     # Warm Alabaster Tint
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_CN = "Microsoft YaHei"
FONT_EN = "Segoe UI"
TOTAL_SLIDES = 32


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_line(slide, x1, y1, x2, y2, color=LINE, width_pt=1.0):
    c = slide.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width_pt)
    c.shadow.inherit = False
    return c


def add_rect(slide, x, y, w, h, fill_color, border_color=None, border_pt=0.75):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if border_color is not None:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_text(slide, x, y, w, h, text, size=14.0, bold=False, color=INK, align=PP_ALIGN.LEFT,
             font=FONT_CN, valign=MSO_ANCHOR.TOP, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return tb


def add_rich_bullets(slide, x, y, w, h, items: list[tuple[str, str]], size=13.5, space_after=6, dot_color=TEAL):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
    for idx, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.line_spacing = 1.20
        p.space_after = Pt(space_after)
        r0 = p.add_run()
        r0.text = "▪ "
        r0.font.name = FONT_CN
        r0.font.size = Pt(max(11.5, size - 1.0))
        r0.font.bold = True
        r0.font.color.rgb = dot_color
        if head:
            r1 = p.add_run()
            r1.text = head
            r1.font.name = FONT_CN
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_CN
        r2.font.size = Pt(size)
        r2.font.color.rgb = INK
    return tb


def _ppt_embed_image(img_path: Path, max_side: int = 1800):
    """Return a crisp 2x-Retina in-memory PNG stream for PPTX embedding without touching 450 DPI source files."""
    with Image.open(img_path) as im:
        iw, ih = im.size
        scale = min(1.0, max_side / float(max(iw, ih)))
        if scale < 0.98:
            nw, nh = max(1, int(round(iw * scale))), max(1, int(round(ih * scale)))
            im_out = im.convert("RGB").resize((nw, nh), Image.Resampling.LANCZOS)
        else:
            im_out = im.convert("RGB")
        buf = io.BytesIO()
        im_out.save(buf, format="PNG", optimize=True, compress_level=9)
        buf.seek(0)
        return buf, iw, ih


def add_pic_fit(slide, img_path: Path, x, y, max_w, max_h, align_x="center", align_y="center"):
    buf, iw, ih = _ppt_embed_image(img_path, max_side=1800)
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio >= box_ratio:
        w = max_w
        h = w / ratio
    else:
        h = max_h
        w = h * ratio
    px = x + (max_w - w) / 2 if align_x == "center" else (x if align_x == "left" else x + max_w - w)
    py = y + (max_h - h) / 2 if align_y == "center" else (y if align_y == "top" else y + max_h - h)
    return slide.shapes.add_picture(buf, Inches(px), Inches(py), width=Inches(w), height=Inches(h))


def add_playable_video(slide, stem: str, x, y, max_w, max_h, caption: str = ""):
    mp4_path = VIDEOS / f"{stem}.mp4"
    poster_path = POSTERS / f"{stem}.png"
    with Image.open(poster_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio >= box_ratio:
        w, h = max_w, max_w / ratio
    else:
        h, w = max_h, max_h * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    mv = slide.shapes.add_movie(
        str(mp4_path), Inches(px), Inches(py), Inches(w), Inches(h),
        poster_frame_image=str(poster_path), mime_type="video/mp4",
    )
    if caption:
        add_text(slide, x, py + h + 0.04, max_w, 0.28, caption, size=11.8, bold=True, color=STEEL, align=PP_ALIGN.CENTER)
    return mv


def add_chrome(slide, page_num: int, section_tag: str, title: str, subtitle: str = ""):
    set_bg(slide, WHITE)
    add_rect(slide, 0.65, 0.30, 0.50, 0.055, STEEL)
    add_text(slide, 1.25, 0.20, 9.5, 0.28, section_tag, size=12.0, bold=True, color=STEEL, font=FONT_EN)
    add_text(slide, 0.65, 0.48, 12.03, 0.50, title, size=24.0, bold=True, color=NAVY)
    if subtitle:
        add_text(slide, 0.65, 0.99, 12.03, 0.32, subtitle, size=13.5, color=MUTED)
        add_line(slide, 0.65, 1.35, 12.68, 1.35, LINE, 0.9)
    else:
        add_line(slide, 0.65, 1.08, 12.68, 1.08, LINE, 0.9)

    add_line(slide, 0.65, 7.04, 12.68, 7.04, LINE, 0.7)
    add_text(slide, 0.65, 7.07, 9.6, 0.28, "复旦大学《机器学习》（ICE50015.02）· 第 15 组 · 选题 07（PJ7）机器人模仿学习",
             size=11.5, color=MUTED)
    add_text(slide, 11.2, 7.07, 1.48, 0.28, f"{page_num:02d} / {TOTAL_SLIDES:02d}",
             size=12.0, bold=True, color=NAVY, align=PP_ALIGN.RIGHT, font=FONT_EN)


def add_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.500)
    blank = prs.slide_layouts[6]

    # SLIDE 1: COVER (Swiss Gallery · Warm Alabaster Editorial)
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, ALABASTER)
    add_rect(s1, 0.72, 0.96, 0.85, 0.065, TEAL)
    add_text(s1, 0.72, 1.16, 7.8, 0.36, "FUDAN UNIVERSITY · MACHINE LEARNING (ICE50015.02) · GROUP 15 · PJ7",
             size=12.8, bold=True, color=STEEL, font=FONT_EN)
    add_text(s1, 0.72, 1.66, 7.8, 1.80, "机器人模仿学习：\nLift 与推 T 闭环控制",
             size=40, bold=True, color=NAVY, line_spacing=1.16)
    add_text(s1, 0.72, 3.58, 7.6, 0.98,
             "统一物理仿真栈下的策略演进、纯视觉四色泛化、\n七类网络横评、四项拓展与正交双流 RGB-D 创新",
             size=17.0, color=INK, line_spacing=1.32)

    add_line(s1, 0.72, 4.92, 7.95, 4.92, LINE, 1.3)
    cover_kpis = [
        ("20/20", "必做 Lift 100%"),
        ("19/20", "选做 PushT 95%"),
        ("96.3%", "E13 双向容错 #1"),
        ("58.3%", "E8d 双臂零特权"),
    ]
    for i, (num, lbl) in enumerate(cover_kpis):
        kx = 0.72 + i * 1.88
        add_text(s1, kx, 5.10, 1.80, 0.56, num, size=28, bold=True, color=TEAL if i % 2 == 0 else STEEL, font=FONT_EN)
        add_text(s1, kx, 5.70, 1.80, 0.36, lbl, size=13.0, bold=True, color=INK)

    add_text(s1, 0.72, 6.46, 8.05, 0.40,
             "选题 07（进阶 ★★★）｜ robosuite 1.5.2 + MuJoCo 3.3.7 ｜ E1–E16 零预训练/E17 声明 ｜ 2026年12月",
             size=11.8, color=MUTED)

    strip_x, strip_w = 8.92, 3.66
    frames = [
        (SCENES / "lift_s2.png", "必做：Lift 抓取抬升"),
        (SCENES / "pusht_s3.png", "选做：PushT 接触推 T"),
        (SCENES / "twoarm_s2.png", "拓展：双臂接力搬运"),
    ]
    for i, (fp, cap) in enumerate(frames):
        fy = 0.62 + i * 2.18
        mat_w = 2.38
        mat_x = strip_x + (strip_w - mat_w) / 2.0
        add_rect(s1, mat_x, fy - 0.05, mat_w, 1.88, WHITE, LINE, 0.85)
        add_pic_fit(s1, fp, strip_x, fy, strip_w, 1.78)
        add_text(s1, strip_x, fy + 1.84, strip_w, 0.30, cap, size=12.6, bold=True,
                 color=INK, align=PP_ALIGN.CENTER)
    add_notes(s1, "各位老师好，我们汇报的题目是机器人模仿学习：Lift 与推 T 闭环控制。全部实验在统一的 robosuite 与 MuJoCo 仿真栈、零外部预训练条件下完成。")

    # SLIDE 2: 01 EXPERIMENTAL SCOPE
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, 2, "01 · EXPERIMENTAL SCOPE", "项目总览：E1–E17 & E8d 实验体系与核心指标",
               "三栏汇总 E1–E8 主体闭环；E9–E17 & E8d 深度创新见备用页 A7–A17 · 全量附 Wilson 95% CI")
    top_kpis = [
        ("100%", "必做 Lift 固定集", "20/20 · 均 43.9 步", TEAL),
        ("95.0%", "选做 PushT 固定集", "19/20 · 零重置 89%", STEEL),
        ("96.3%", "E13 双专家双向容错", "337/350 · 5.76M 减参24%", TEAL),
        ("58.3%", "E8d 双臂 3D 零特权", "35/60 · 零训练权重", NAVY),
    ]
    for i, (big, t1, t2, col) in enumerate(top_kpis):
        x = 0.65 + i * 3.05
        if i > 0:
            add_line(s2, x - 0.16, 1.56, x - 0.16, 2.94, LINE, 0.9)
        add_text(s2, x, 1.48, 2.86, 0.64, big, size=36, bold=True, color=col, font=FONT_EN)
        add_text(s2, x, 2.18, 2.86, 0.34, t1, size=14.8, bold=True, color=NAVY)
        add_text(s2, x, 2.54, 2.86, 0.34, t2, size=12.8, color=MUTED)
    add_line(s2, 0.65, 3.06, 12.68, 3.06, LINE, 0.9)

    cols_map = [
        ("主任务与对照（E1–E3）", STEEL, [
            ("E1 必做 Lift：", "5%→100%；纯 RGB 88%"),
            ("E2 示范对照：", "20→50 纯视觉 +23.3 pp"),
            ("E3 选做 PushT：", "同栈 95%；零重置 89%"),
        ]),
        ("视觉泛化与机理（E4–E5）", TEAL, [
            ("E4 四色泛化：", "8ch + 朗伯换色均 92.0%"),
            ("E5a 七类架构：", "1,400 局 Ours 90.5% #1"),
            ("E5b 3D 探针：", "r = −0.74 (p = 0.036)"),
        ]),
        ("四项拓展与强创新（E6–E17）", NAVY, [
            ("E6/E7 形状与干扰：", "三形 99.3% · 同色 96.7%"),
            ("E8/E8d 双臂接力：", "控制栈 93% · 零特权 58.3%"),
            ("E9–E17 强创新：", "双专家 96% · 静默92% · WAM+21pp"),
        ]),
    ]
    for i, (ctitle, bar_col, bullets) in enumerate(cols_map):
        cx = 0.65 + i * 4.10
        add_rect(s2, cx, 3.24, 3.82, 0.06, bar_col)
        add_text(s2, cx, 3.38, 3.82, 0.42, ctitle, size=16.5, bold=True, color=NAVY)
        add_rich_bullets(s2, cx, 3.92, 3.82, 2.95, bullets, size=13.4, space_after=14, dot_color=bar_col)
    add_notes(s2, "第二页展示全项目 E1 到 E14 及 E8d 的实验体系，三栏涵盖必做/选做、七架构机理以及四大拓展与 E9–E14 强创新。")

    # SLIDE 3: 02 SYSTEM & PROTOCOL
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, 3, "02 · SYSTEM & PROTOCOL", "统一仿真栈、零特权防火墙与 CoordConv-ACT 架构",
               "撤回早期 gym-pusht 双环境成绩，在同栈、零外部预训练与物理隔离下完成评测")
    add_pic_fit(s3, FIGS / "fig0_system_architecture.png", 0.65, 1.42, 12.03, 3.92)
    add_line(s3, 0.65, 5.42, 12.68, 5.42, LINE, 0.8)
    s3_cols = [
        ("冻结判据与配对种子", "Lift Δz≥0.10m 距≤0.10m 持 10 步；PushT 覆≥0.85 持 10 步，同种子配对。"),
        ("DEV / TEST 硬隔离", "全部调参与选种仅在 DEV 带完成；新带不显著方案一律拒绝，零消耗测试集。"),
        ("统计检验与零预训练", "全模型随机初始化从头训练；比例报 Wilson 95% CI，配对做 McNemar 精确检验。"),
    ]
    for i, (h, b) in enumerate(s3_cols):
        x = 0.65 + i * 4.10
        add_text(s3, x, 5.50, 3.85, 0.32, h, size=14.2, bold=True, color=NAVY)
        add_text(s3, x, 5.86, 3.85, 1.12, b, size=13.2, color=INK, line_spacing=1.18)
    add_notes(s3, "第三页展示统一系统架构：左段 robosuite 与 MuJoCo 统一仿真栈，中段 ZeroOracleEnvProxy 防火墙，右段 8 通道 CoordConv-ACT 网络。")

    # SLIDE 4: 03 REQUIRED TASKS (E1 & E2) + PLAYABLE VIDEO
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, 4, "03 · REQUIRED TASKS (E1 & E2)", "必做 Lift 策略演进（5%→100%）与 20 vs 50 示范对照",
               "双视角 16K 步固定集 20/20；全新带 11 组对照证实纯视觉分支稳定受益于示范扩容")
    add_pic_fit(s4, FIGS / "fig1_lift_progression_and_democount.png", 0.65, 1.46, 7.65, 3.88)
    add_text(s4, 8.48, 1.42, 4.20, 0.32, "实拍：无腕部抓空 vs 双目 20/20", size=13.4, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s4, "rollout_lift_progression", 8.48, 1.78, 4.20, 3.15, "点击播放 MP4 · seed 9000 配对演进")
    add_line(s4, 0.65, 5.44, 12.68, 5.44, LINE, 0.8)
    s4_notes = [
        ("双视角消遮挡（20/20）", "抓取锁存 +55 pp；接入腕部近景延至 16K 步达 20/20（均 43.9 步，快于教师 57.5 步）。"),
        ("跨种子与纯 RGB 对照", "v456 3-seed 未见均值 80.0%±20.1%（DEV 胜者 99%）；零分割纯双目 RGB-ACT 达 88%。"),
        ("E2：示范数收益规律", "纯视觉 20→50 三种子均升 +23.3 pp（53.3%→76.7%）；特权 20 条即 97.5%。"),
    ]
    for i, (h, b) in enumerate(s4_notes):
        x = 0.65 + i * 4.10
        add_text(s4, x, 5.52, 3.85, 0.32, h, size=14.0, bold=True, color=TEAL if i == 0 else NAVY)
        add_text(s4, x, 5.88, 3.85, 1.10, b, size=13.0, color=INK, line_spacing=1.18)
    add_notes(s4, "第四页汇报必做 Lift 与示范数量对照：左侧为演化与 20vs50 散点图，右侧内置实时对比视频。")

    # SLIDE 5: 04 OPTIONAL TASK (E3) + PLAYABLE VIDEO
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, 5, "04 · OPTIONAL TASK (E3)", "选做 PushT：同栈演进（20%→95%）与严格零重置审计",
               "去停手帧 + H=2 时序栈达 19/20；严格区分单回合零重置（89%）与重试并集（98%）")
    add_pic_fit(s5, FIGS / "fig2_pusht_progression_and_zero_reset.png", 0.65, 1.46, 7.95, 3.86)
    add_text(s5, 8.78, 1.42, 3.90, 0.32, "过冲陷阱 vs 视觉刹车救援实拍", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s5, "rollout_pusht_overshoot_rescue", 8.78, 1.78, 3.90, 2.92, "点击播放 MP4 · seed 71325 配对救援")
    add_line(s5, 0.65, 5.44, 12.68, 5.44, LINE, 0.8)
    add_rich_bullets(s5, 0.65, 5.54, 12.03, 1.42, [
        ("主线提分与唯一失败局（seed 10005）：", "去除 60% 末尾静止帧（→90%）并引入 H=2 两帧时序栈达 19/20（均 60.7 步）；seed 10005 曾达 90.0% 覆盖后因未停手撞滑至 83.4%。"),
        ("严格零重置与视觉刹车：", "未见 200 局单回合基线 88.0%（13/24 失败局为到位过冲）；轻量 VisPushTNet (3.11 mm) 刹车提至 89.0%，绝不混用重试并集 98%。"),
    ], size=13.4, space_after=8, dot_color=STEEL)
    add_notes(s5, "第五页展示 PushT：右侧内置过冲与视觉刹车救援实拍视频，清晰呈现 VisPushTNet 如何及时刹停防止滑出。")

    # SLIDE 6: 05 VISUAL GENERALIZATION (E4) + PLAYABLE VIDEO
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, 6, "05 · VISUAL GENERALIZATION (E4)", "纯视觉四色泛化：8 通道 CoordConv-ACT（92.0%, 552/600）",
               "零颜色阈值分割，3 训练种子 × 4 色 × 50 未见初态均超 91%，跨种子标准差 ≤ 3.5%")
    add_pic_fit(s6, FIGS / "fig3_color_invariance_v3.png", 0.65, 1.46, 7.65, 3.88)
    add_text(s6, 8.48, 1.42, 4.20, 0.32, "四色零分割同步闭环实拍 (seed 9602)", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s6, "rollout_color4_coordconv", 8.48, 1.78, 4.20, 3.15, "点击播放 MP4 · 红/蓝/绿/黄 4/4 PASS")
    add_line(s6, 0.65, 5.44, 12.68, 5.44, LINE, 0.8)
    m_cols = [
        ("① 8ch CoordConv 显式坐标", "双目 RGB (6ch) 拼接归一化像素网格 (X, Y)，卷积层直接编码空间位置，摆脱颜色依赖。"),
        ("② 朗伯阴影对齐对象换色", "28% 原生红 + 56% 按 92 分位亮度比保留真实阴影的 HSV 换色 + 16% 灰度强化轮廓。"),
        ("③ 权值 EMA 稳住跨种子", "EMA (0.996, 12K) 根治次优种子塌缩（s2222 蓝块 53.3%→93.3%），四色均 91.3–94.0%。"),
    ]
    for i, (h, b) in enumerate(m_cols):
        x = 0.65 + i * 4.10
        add_text(s6, x, 5.52, 3.85, 0.32, h, size=14.0, bold=True, color=TEAL)
        add_text(s6, x, 5.88, 3.85, 1.10, b, size=13.0, color=INK, line_spacing=1.18)
    add_notes(s6, "第六页右侧内置四色同步闭环高清视频，同一套权重在红蓝绿黄未见色块上同步抓起达标。")

    # SLIDE 7: 06 ARCHITECTURE BENCHMARK (E5a)
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, 7, "06 · ARCHITECTURE BENCHMARK (E5a)", "七类主流模仿学习网络受控横评（1,400 局盲测）",
               "同 50 示范、同朗伯换色、零预训练；CoordConv-ACT 兼得 90.5% #1 与 125 Hz 带宽")
    add_pic_fit(s7, FIGS / "fig4_arch_benchmark_7models.png", 0.65, 1.42, 12.03, 3.92)
    add_line(s7, 0.65, 5.42, 12.68, 5.42, LINE, 0.8)
    s7_cols = [
        ("轻卷积优于深层 ResNet", "7.58M 保留 6×6 网格（90.5%），胜过 2.3× 参数但下采样至 3×3 的 ResNet18（86.5%）。"),
        ("Flow 领先 Diffusion +19 pp", "同 12.55M 1D-UNet 下 OT-CFM 达 84.5%；DDIM 黄块跌至 38%（均 65.5%）。"),
        ("无动作块 / 无卷积显著掉队", "单步 SpatialMLP 仅 49.5%；无卷积平移等变性的 ViT 仅 38.5%；LSTM-GMM 仅 27.5%。"),
    ]
    for i, (h, b) in enumerate(s7_cols):
        x = 0.65 + i * 4.10
        add_text(s7, x, 5.50, 3.85, 0.32, h, size=14.0, bold=True, color=NAVY)
        add_text(s7, x, 5.86, 3.85, 1.12, b, size=13.0, color=INK, line_spacing=1.18)
    add_notes(s7, "第七页展示七类主流网络 1,400 局受控横评与四色细分热力矩阵。")

    # SLIDE 8: 07 MECHANISTIC ANALYSIS (E5b)
    s8 = prs.slides.add_slide(blank)
    add_chrome(s8, 8, "07 · MECHANISTIC ANALYSIS (E5b)", "表征机理：3D 线性探针（r = −0.74）与失败三分类",
               "不相交 400 帧冻结视觉编码器做 3D 坐标回归，定量解释七架构 63 pp 性能鸿沟")
    add_pic_fit(s8, FIGS / "fig5_mechanistic_probe_and_failures.png", 0.65, 1.42, 12.03, 3.92)
    add_line(s8, 0.65, 5.42, 12.68, 5.42, LINE, 0.8)
    s8_cols = [
        ("3D 几何精度制约闭环上限", "OOD 3D 误差与闭环成功率显著负相关（r=−0.74, ρ=−0.79, p=0.036）。"),
        ("ViT 主因：接近偏离（62 局）", "小样本下缺少卷积局部平移等变性，62/200 局未能将夹爪准确引导至方块上方。"),
        ("单步主因：抓取滑脱（91–125 局）", "SpatialMLP 无动作块 91 局滑脱；LSTM-GMM 高抖动 0.216 致 125 局滑脱。"),
    ]
    for i, (h, b) in enumerate(s8_cols):
        x = 0.65 + i * 4.10
        add_text(s8, x, 5.50, 3.85, 0.32, h, size=14.0, bold=True, color=TEAL if i == 0 else NAVY)
        add_text(s8, x, 5.86, 3.85, 1.12, b, size=13.0, color=INK, line_spacing=1.18)
    add_notes(s8, "第八页通过冻结编码器 3D 探针与失败三分类定量解释七大架构之间的性能鸿沟。")

    # SLIDE 9: 08 CROSS-TASK VERIFICATION (E5c)
    s9 = prs.slides.add_slide(blank)
    add_chrome(s9, 9, "08 · CROSS-TASK VERIFICATION (E5c)", "PushT 跨任务验证：单回合零重置跨范式对照（n=100）",
               "接触推挤上复现 Flow 领先 Diffusion (+26 pp)；Temporal-ACT 兼得 91% 与 216 Hz")
    add_pic_fit(s9, FIGS / "fig6_pusht_cross_paradigm.png", 0.65, 1.44, 12.03, 3.92)
    add_line(s9, 0.65, 5.44, 12.68, 5.44, LINE, 0.8)
    add_rich_bullets(s9, 0.65, 5.54, 12.03, 1.40, [
        ("OT-CFM 在 Lift (+19 pp) 与 PushT (+26 pp) 均胜 DDIM：",
         "直线速度场 (x1 − x0) 给视觉编码器提供低方差梯度；DDPM 高噪区随机梯度在小样本下削弱几何特征。"),
        ("Temporal-ACT + 视觉刹车（91%, 4.62 ms/步）更均衡：",
         "单次前向无需多步 ODE/DDIM 采样，延迟比迭代式快 2.6–2.9×，并由轻量视觉刹车抑制过冲。"),
    ], size=13.6, space_after=8, dot_color=TEAL)
    add_notes(s9, "第九页在 PushT 未见 100 局零重置上复现与 Lift 一致的范式排序，并给出实测控制带宽。")

    # SLIDE 10: 09 EXTENSIONS I & II (E6) + PLAYABLE VIDEO
    s10 = prs.slides.add_slide(blank)
    add_chrome(s10, 10, "09 · EXTENSIONS I & II (E6)", "拓展一/二：随机初态（99%）与跨形状迁移（268/270）",
               "随机初态 198/200；定位圆柱面积 OOD 与长方体死锁，反证 Cube/Rect 表征竞争")
    add_pic_fit(s10, FIGS / "fig7a_shape_transfer.png", 0.65, 1.44, 6.75, 4.02)
    add_text(s10, 7.65, 1.42, 5.00, 0.32, "三几何形状同步迁移实拍 (Cube / Cyl / Rect)", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s10, "rollout_shape_transfer", 7.65, 1.78, 5.00, 3.30, "点击播放 MP4 · seed 72300 三形状同步达标")
    add_line(s10, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s10, 0.65, 5.60, 12.03, 1.38, [
        ("两类机理突破（268/270 = 99.3%）：", "圆柱体（69→90/90）投影面积小 24% 诱发提前抬升，混采 30 条修复；长方体（86→90/90）到位死锁，加 25 步防死锁保护零回归救回。"),
        ("Cube / Rect 竞争反证：", "增补 30 条 Cube 示范（v485，新带 n=30/形）致 Rect 29→21/30（总净亏 7 局），证实双向竞争。"),
    ], size=13.4, space_after=6, dot_color=TEAL)
    add_notes(s10, "第十页汇报随机初态与形状迁移，右侧内置三形状同步抓取高清视频。")

    # SLIDE 11: 10 EXTENSION III (E7) + PLAYABLE VIDEO
    s11 = prs.slides.add_slide(blank)
    add_chrome(s11, 11, "10 · EXTENSION III (E7)", "拓展三：多物体视觉干扰边界与同色消歧（0→58/60）",
               "五组单变量配对压测定量拆解距离与同色影响，新带证伪抹绿确认 48/60 真实边界")
    add_pic_fit(s11, FIGS / "fig7b_clutter_boundary.png", 0.65, 1.44, 7.15, 4.02)
    add_text(s11, 8.00, 1.42, 4.68, 0.32, "同色红诱饵：准星劫持 vs 连通域消歧", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s11, "rollout_clutter_disambig", 8.00, 1.78, 4.68, 3.30, "点击播放 MP4 · 红准星抓空 vs 青准星锁定")
    add_line(s11, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s11, 0.65, 5.60, 12.03, 1.38, [
        ("同色失效拆解与零特权消歧：", "同色红诱饵 0/60 拆分为视觉劫持 55% + 语义犹豫 45%；推理侧改用连通域居中筛选（不读位姿）恢复至 58/60 (96.7%, p=6.9e-18)。"),
        ("贴近 5 cm 边界诚实证伪：", "贴近干扰图像抹绿在旧带 +6 局，但新带仅 49→50/60 (p=1.0)，确认 48/60 (80.0%) 为真实物理/视觉边界。"),
    ], size=13.4, space_after=6, dot_color=BRICK)
    add_notes(s11, "第十一页右侧内置准星实拍消融视频，直观对比质心劫持与连通域锁定。")

    # SLIDE 12: 11 EXTENSION IV (E8) + PLAYABLE VIDEO
    s12 = prs.slides.add_slide(blank)
    add_chrome(s12, 12, "11 · EXTENSION IV (E8)", "拓展四：双臂 14-DoF 接力搬运（控制栈与零特权学习）",
               "特权控制栈新带 28/30 (93.3%)；ZeroOracle 零特权推进至 E8d 3D RGB-D 58.3% (p=0.017)")
    tw_frames = [
        (SCENES / "twoarm_s0.png", "1. 臂 0 握柄"),
        (SCENES / "twoarm_s1.png", "2. 空中递送"),
        (SCENES / "twoarm_s2.png", "3. 双臂交接"),
        (SCENES / "twoarm_s3.png", "4. 臂 1 举升"),
    ]
    for i, (fp, cap) in enumerate(tw_frames):
        tx = 0.65 + i * 3.06
        add_pic_fit(s12, fp, tx, 1.42, 2.86, 1.32)
        add_text(s12, tx, 2.75, 2.86, 0.28, cap, size=12.6, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_pic_fit(s12, FIGS / "fig8_twoarm_breakthrough.png", 0.65, 3.08, 7.55, 3.88)
    add_line(s12, 8.35, 3.12, 8.35, 6.92, LINE, 0.8)
    add_playable_video(s12, "rollout_twoarm_handover", 8.50, 3.08, 4.18, 2.38, "点击播放 MP4 · 双臂接力实拍 (新带 28/30)")
    add_rich_bullets(s12, 8.50, 5.88, 4.18, 1.12, [
        ("控制栈 93.3%：", "修复 4 缺陷 + 双策略，两批 58/60。"),
        ("零特权 58.3% (A14)：", "纯像素 0%→E8b 41.7%→E8d 3D RGB-D 35/60 (1-Att 51.7%)。"),
    ], size=12.6, space_after=4, dot_color=TEAL)
    add_notes(s12, "第十二页汇报双臂 14-DoF 接力搬运，右下角内置全景与双腕同步实拍视频。")

    # SLIDE 13: 12 INTEGRITY & NEGATIVE RESULTS
    s13 = prs.slides.add_slide(blank)
    add_chrome(s13, 13, "12 · INTEGRITY & NEGATIVE RESULTS", "科学诚信：阴性结果留档与早期旧口径主动撤回",
               "全部未涨分或新带证伪实验完整保留（共 19 项），4 项早期不严谨口径正式禁用")
    rows_data = [
        ["实验 / 旧口径", "实测结果（新带与检验）", "核心归因", "最终处理"],
        ["Lift 4K / PushT 12ch / 抹绿", "4K 0/32；12ch 7/20；抹绿 p=1.0", "欠拟合、过拟合与定位已饱和", "保留真实边界不硬凑"],
        ["E11 动态 INT8 / 剪枝 50%", "PushT −20 pp；剪枝跌至 0%", "MHA 降速与闭环陡峭相变", "选无损 Strip+FP16"],
        ["E12d/e BCE & E13a/b 共享", "BCE 跌 24%；共享断深 22%", "小样本干扰与死Geo 86.5%劫持", "解耦双专家 E13c 达 96.3%"],
        ["E14 Flow 12K & E16 强DR", "Flow 34%；65%强DR 跌 36.5%", "低步数欠收敛与无标定平移漂移", "确立精密平面 DR 红线"],
        ["E17 未锁 BN & DAv2 深度", "trainBN −27.3pp；DAv2 58<78%", "BN 统计漂移 & 主视无纹理 r=0.01", "实证物理深度不可替代"],
        ["主动撤回 4 项早期口径", "旧双环境 17/20、挑种 10/10 等", "环境不统一 / 挑种 / 事后改规", "正文与答辩严格禁用"],
    ]
    tbl_shape = s13.shapes.add_table(len(rows_data), 4, Inches(0.65), Inches(1.52), Inches(12.03), Inches(5.32))
    tbl = tbl_shape.table
    for j, w in enumerate([2.90, 3.25, 3.23, 2.65]):
        tbl.columns[j].width = Inches(w)
    for r_idx, row in enumerate(rows_data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.10)
            cell.margin_top = cell.margin_bottom = Inches(0.06)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx == len(rows_data) - 1:
                cell.fill.fore_color.rgb = RGBColor(0xF9, 0xF1, 0xEF)
            elif r_idx % 2 == 0:
                cell.fill.fore_color.rgb = SUBTLE
            else:
                cell.fill.fore_color.rgb = WHITE
            p = cell.text_frame.paragraphs[0]
            p.line_spacing = 1.16
            run = p.add_run()
            run.text = val
            run.font.name = FONT_CN
            run.font.size = Pt(13.5 if r_idx == 0 else 12.5)
            run.font.bold = (r_idx == 0 or c_idx == 0)
            if r_idx == 0:
                run.font.color.rgb = WHITE
            elif r_idx == len(rows_data) - 1 and c_idx == 0:
                run.font.color.rgb = BRICK
            else:
                run.font.color.rgb = NAVY if c_idx == 0 else INK
    add_notes(s13, "第十三页以大字清晰汇总核心阴性结果与 4 项撤回记录，坚持如实披露适用边界。")

    # SLIDE 14: 13 REPRODUCIBILITY
    s14 = prs.slides.add_slide(blank)
    add_chrome(s14, 14, "13 · REPRODUCIBILITY", "自包含复现工程、CI 绿灯与 eLearning 合规打包",
               "全仓零硬编码路径，随仓附 60 示范与 4 冻结权重，8 种模式实机跑通")
    add_rect(s14, 0.65, 1.54, 7.25, 5.26, RGBColor(0x1C, 0x1D, 0x20))
    add_rect(s14, 0.65, 1.54, 7.25, 0.38, RGBColor(0x28, 0x2A, 0x2F))
    add_text(s14, 0.85, 1.60, 6.8, 0.28, "Live Verified CLI  |  PJ7-Lift-PushT-Final",
             size=12.0, bold=True, color=RGBColor(0xA8, 0xA4, 0x9C), font="Consolas")
    term_txt = (
        "$ git clone https://github.com/Yuewang04/PJ7-Lift-PushT-Final.git\n"
        "$ pip install -r requirements.txt\n\n"
        "$ python reproduce.py --mode audit && pytest tests -q\n"
        "[PASS] 25/25 E1-E17 Audits · 4 Ckpts · 47/47 CI Tests\n\n"
        "$ python reproduce.py --mode smoke && --mode ext-smoke\n"
        "[PASS] Lift / PushT / E6 Shapes / E7 / E8 ZeroOracle OK\n\n"
        "$ python reproduce.py --mode eval-main --workers 1\n"
        "[LIVE] Lift v456: 20/20 (100%) | PushT v448: 19/20 (95%)\n\n"
        "$ python reproduce.py --mode e11-smoke && --mode pack-dry\n"
        "[PASS] FP16 13.03MB 154Hz | Visuals 50.6 / 500 MB OK"
    )
    add_text(s14, 0.85, 2.02, 6.90, 4.66, term_txt, size=11.8, color=RGBColor(0xEA, 0xE7, 0xE1),
             font="Consolas", line_spacing=1.22)
    rep_pillars = [
        ("零硬编码相对路径", "全部仿真、训练、评测与制图收敛至 03_代码与复现/pj7/ 与 tools/。"),
        ("随仓 60 示范 + 4 权重", "含 Lift 60 示范 HDF5 与 4 个冻结 .pt 权重（约 91 MB），一键可跑。"),
        ("GitHub Actions 全绿 CI", "每次 push 自动跑 25 项审计、47 项单测、E11 压缩与 SHA256 校验。"),
        ("eLearning 一键合规打包", "自动按 5 目录校验可视化 ≤ 500 MB，汇入 5 份个人报告即可终交。"),
    ]
    for i, (h, b) in enumerate(rep_pillars):
        ry = 1.56 + i * 1.34
        add_rect(s14, 8.20, ry + 0.06, 0.07, 1.00, TEAL if i % 2 == 0 else STEEL)
        add_text(s14, 8.42, ry, 4.26, 0.34, h, size=14.8, bold=True, color=NAVY)
        add_text(s14, 8.42, ry + 0.38, 4.26, 0.84, b, size=13.0, color=INK, line_spacing=1.20)
    add_notes(s14, "第十四页展示端到端可复现工程：全仓零硬编码、随仓示范与权重、CI 持续集成以及一键打包预检。")

    # SLIDE 15: 14 CONCLUSIONS & DISCUSSION (Swiss Gallery · Warm Alabaster Closing)
    s15 = prs.slides.add_slide(blank)
    set_bg(s15, ALABASTER)
    add_rect(s15, 0.72, 0.72, 0.85, 0.065, TEAL)
    add_text(s15, 0.72, 0.90, 8.0, 0.34, "14 · CONCLUSIONS & DISCUSSION",
             size=12.8, bold=True, color=STEEL, font=FONT_EN)
    add_text(s15, 0.72, 1.28, 11.8, 0.65, "实验总结：小样本视觉模仿学习的三点核心认识",
             size=29, bold=True, color=NAVY)
    laws = [
        ("01", "解耦路由与共形自认证胜过堆参数",
         "E13 解耦双专家减参 24% (5.76M) 达 96.3%；E15 零重训共形自认证将静默故障提至 92.0% (+23.3pp) 并实现双盲 100% 安全悬停。"),
        ("02", "自监督世界动力学与 3D 几何突破",
         "E16 仅 20 示范零预训练靠 JEPA+IDM 实现 9/9 全涨 (+20.5pp)；E8d 零权重 3D RGB-D 将双臂零特权推至 58.3% (1-Att 51.7%)。"),
        ("03", "严谨证伪与课堂理论闭环印证",
         "E17 复现 12-09 课堂 BN 漂移陷阱 (−27.3pp, p=2.1e-20) 并证伪 DAv2 替代物理深度；全流程保留 19 项阴性边界与 4 项主动撤回。"),
    ]
    for i, (num, ltitle, lbody) in enumerate(laws):
        lx = 0.72 + i * 4.05
        add_line(s15, lx, 2.16, lx + 3.78, 2.16, TEAL if i == 0 else LINE, 1.6)
        add_text(s15, lx, 2.28, 1.0, 0.54, num, size=30, bold=True, color=TEAL, font=FONT_EN)
        add_text(s15, lx, 2.86, 3.78, 0.44, ltitle, size=16.2, bold=True, color=NAVY)
        add_text(s15, lx, 3.38, 3.78, 1.92, lbody, size=13.5, color=INK, line_spacing=1.28)

    add_rect(s15, 0.72, 5.36, 11.88, 0.56, WHITE, LINE, 0.9)
    add_text(s15, 0.88, 5.46, 11.56, 0.36,
             "完整交付：离线交互控制台 · 19 支 4:3 高清动画 · 47 项 CI · E1–E17 & E8d 全量闭环 · 备用页 A1–A17",
             size=12.8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    add_line(s15, 0.72, 6.08, 12.60, 6.08, LINE, 1.0)
    add_text(s15, 0.72, 6.26, 7.2, 0.52, "感谢各位老师聆听 · 欢迎批评指正（Q&A）",
             size=22, bold=True, color=NAVY)
    add_text(s15, 7.8, 6.34, 4.8, 0.42, "github.com/Yuewang04/PJ7-Lift-PushT-Final",
             size=13.6, bold=True, color=TEAL, align=PP_ALIGN.RIGHT, font="Consolas")
    add_notes(s15, "以上是核心汇报内容，附录 A1 至 A17 为大字备用图谱与 E9–E17 及 E8d 强创新实证。谢谢各位老师！")

    # ==================== APPENDIX A1 (SLIDE 16): NEURAL XAI ====================
    s16 = prs.slides.add_slide(blank)
    add_chrome(s16, 16, "APPENDIX A1 · NEURAL EXPLAINABILITY (XAI)", "创新机理一：跨四色梯度显著性与解码器交叉注意力",
               "实时提取 CoordConv-ACT 与 VisPushTNet 输入梯度及 (32×38) 注意力权重")
    add_pic_fit(s16, FIGS / "fig13_neural_saliency_and_attention.png", 0.65, 1.44, 7.65, 3.98)
    add_text(s16, 8.48, 1.42, 4.20, 0.32, "四视角实时显著性与注意力矩阵", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s16, "rollout_neural_attention", 8.48, 1.78, 4.20, 3.25, "点击播放 MP4 · 四视角实时 XAI 归因")
    add_line(s16, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s16, 0.65, 5.60, 12.03, 1.38, [
        ("跨四色梯度显著性（定性诊断）：", "红/蓝/绿/黄未见方块的棱边与指尖附近均出现稳定高亮激活；局部桌面亦见次级激活，仅作定性佐证。"),
        ("解码器注意力实测分布：", "全程约 95% 权重集中于 6×6 双目融合视觉空间 Token，16D 本体状态占比约 2.3%–2.7%，体现强视觉伺服特性。"),
    ], size=13.4, space_after=6, dot_color=TEAL)
    add_notes(s16, "备用页 A1 展示神经网络梯度显著性与注意力归因。")

    # ==================== APPENDIX A2 (SLIDE 17): PERTURBATION RECOVERY ====================
    s17 = prs.slides.add_slide(blank)
    add_chrome(s17, 17, "APPENDIX A2 · PERTURBATION & CHUNK DYNAMICS", "创新机理二：突发 4.2 cm 推离闭环重追踪与动作块视野",
               "未见蓝块 seed 9602 压力测试：开环 R=32 抓空 vs 闭环 R=1+TE 重定位救援")
    add_pic_fit(s17, FIGS / "fig14_action_chunk_and_perturbation.png", 0.65, 1.44, 7.65, 3.98)
    add_text(s17, 8.48, 1.42, 4.20, 0.32, "突发推离实拍：开环抓空 vs 闭环重追", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s17, "rollout_perturbation_recovery", 8.48, 1.78, 4.20, 3.15, "点击播放 MP4 · t=8 突发 4.2 cm 推离")
    add_line(s17, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s17, 0.65, 5.60, 12.03, 1.38, [
        ("每步闭环重规划的必要性：", "第 8 步突发 4.2 cm 横向推离后，开环执行整块动作在原位抓空；闭环 R=1+TE 约 2.3 s 内重追踪并举升成功。"),
        ("时序集成（m=0.025）平滑机理：", "左图 K=16 未来视野扇与实测轨迹表明，指数衰减加权消除块切换跳变并保持在线纠偏能力。"),
    ], size=13.4, space_after=6, dot_color=STEEL)
    add_notes(s17, "备用页 A2 展示动作块视野扇与突发外部推离闭环救援对比。")

    # ==================== APPENDIX A3–A5 (SLIDES 18–20): FULL-WIDTH 1x2 HIGH-LEGIBILITY ====================
    appendix_wide = [
        (18, "APPENDIX A3 · CONVERGENCE & PARETO FRONTIER",
         "备用图谱一：3 种子收敛动态与七架构帕累托前沿",
         "对比 CVAE L1 / KL 收敛稳定性及成功率–控制带宽–动作抖动三者权衡",
         FIGS / "fig9_training_dynamics_and_pareto.png",
         [
             ("3 训练种子零塌缩收敛（左）：", "N=50 双目示范 + 0.996 EMA 下三批种子 12K 步平稳收敛，四色盲测均值 92.0% (std ≤ 3.5%)。"),
             ("帕累托最优平衡（右）：", "CoordConv-ACT 仅 7.58M 参数兼得 90.5% 成功率、124.5 Hz 带宽与高梯队最低抖动 (Jerk=0.121)。"),
         ]),
        (19, "APPENDIX A4 · VGE CALIBRATION & LAMBERTIAN RECOLOR",
         "备用图谱二：VGE-Cal3 残差标定与朗伯换色 8ch 拆解",
         "定量拆解 3,435 帧分轴误差降幅（−80.7%）及阴影保留换色机理",
         FIGS / "fig10_calibration_and_lambertian.png",
         [
             ("VGE-Cal3 误差直降 80.7%（左）：", "200 帧二次残差修正将 5 折 3D 误差从 3.41 cm 压至 0.66 cm，Z 轴深度相关系数 r 由 0.48 升至 0.76。"),
             ("朗伯光照对齐换色（右）：", "按 92 分位亮度比保留真实漫反射阴影，配合 16% 灰度图与 (X, Y) 坐标通道彻底解除红色依赖。"),
         ]),
        (20, "APPENDIX A5 · STEP DISTRIBUTIONS & PUSHT PHASE SPACE",
         "备用图谱三：完成步数分布与 PushT 相空间过冲诊断",
         "对比策略与教师执行效率，并在 (max_cov, final_cov) 相空间定位过冲簇",
         FIGS / "fig11_rollout_distributions_and_margins.png",
         [
             ("策略执行快于离线教师（左）：", "Lift 双目 v456 均 43.9 步完成，显著快于固定集教师 57.5 步，展现动作块轨迹平滑泛化优势。"),
             ("到位过冲陷阱可视化（右）：", "右下红区清晰标出 max_cov ≥ 0.85 却滑出跌落的失败样本（含 seed 10005），直接指导视觉刹车设计。"),
         ]),
    ]
    for pno, tag, ttl, sub, fpath, buls in appendix_wide:
        sa = prs.slides.add_slide(blank)
        add_chrome(sa, pno, tag, ttl, sub)
        add_pic_fit(sa, fpath, 0.65, 1.44, 12.03, 3.98)
        add_line(sa, 0.65, 5.50, 12.68, 5.50, LINE, 0.8)
        add_rich_bullets(sa, 0.65, 5.58, 12.03, 1.40, buls, size=13.5, space_after=6, dot_color=TEAL)
        add_notes(sa, f"备用页 {tag} 大字呈现 {fpath.name}。")

    # ==================== APPENDIX A6, A7, A9, A10 (SLIDES 21, 22, 24, 25): 2x1 TALL LEFT-FIG + RIGHT-CARDS ====================
    appendix_tall_cards = [
        (21, "APPENDIX A6 · PER-COLOR 3D PROBE & TWO-ARM FUNNEL",
         "备用图谱四：分色 3D 探针拆解与双臂 14-DoF 阶段漏斗",
         "定位 DDIM 黄块退化根因（15.1 mm）并剖析双臂零特权交接瓶颈",
         FIGS / "fig12_per_color_probe_and_twoarm_funnel.png",
         [
             ("DDIM 高亮黄块特征退化", STEEL,
              "Diffusion Policy 在未见黄块的冻结编码器 3D 探针误差劣化至 15.1 mm，对应闭环骤降至 38%；而本文 CoordConv-ACT 三色 OOD 均值仅 4.90 mm。"),
             ("双臂零特权阶段漏斗", TEAL,
              "VisPoseChunk 在臂 0 握柄已达 86.7% (26/30)；E8b CrossServo 进一步把 1-Att 新带从 5/30 翻倍至 10/30（两批 25/60 = 41.7%），72% 残余失败源于毫米级空中咬合。"),
         ]),
        (22, "APPENDIX A7 · ADAPTIVE-TE & SOFT-TE PERTURBATION (E9a/a+)",
         "创新延展 E9a/a+：Soft-Adaptive-TE 0–4.2 cm 抗扰动突破",
         "DEV 冻结软衰减阈值，盲测完成 n=50 消融与 n=30×5 幅度 McNemar 检验",
         FIGS / "fig16_adaptive_te_and_perturbation.png",
         [
             ("打破平稳度–抗扰动权衡", STEEL,
              "无平滑单步 R=1 在无扰动下骤降至 52.0% (p=1.2e-4)；Soft-Adaptive-TE 保留低抖动（Jerk=0.093）与高洁净成功率（82%–88%）。"),
             ("4.2 cm 强推离飙升 +46.7 pp", TEAL,
              "1.5 cm 微扰修复至 29/30 (96.7%)；4.2 cm 极限推离由 TE(12) 13.3% → 硬清零 53.3% → 软衰减 Soft-TE 18/30 (60.0%, p=1.2e-4)。"),
         ]),
        (24, "APPENDIX A9 · E5c+/E3+ PUSHT SCALING & E10 RGB-D",
         "深度缩放 E5c+/E3+ & E10：流匹配反超与 3D RGB-D 突围",
         "240 示范下 Flow 92% 反超 ACT；阻断 CVAE 捷径后 RGB-D 五套件达 73.2%",
         FIGS / "fig18_pusht_sota_and_e10_dr_rgbd.png",
         [
             ("PushT 缩放交叉反转（+32 pp）", STEEL,
              "示范扩至 240 条 / 48K 步后，OT-CFM Flow Matching 由 60% 飙升至 92/100（64.1 Hz，零远距失败），实现跨范式反超 ACT-v2 (86–89%) 与 DDIM (40%)。"),
             ("根治 CVAE 捷径 + 3D 深度 5× 突破", TEAL,
              "发现强 DR 下 KL=0.541 潜变量捷径并改 z=0 根治：DR-RGBD-10ch 升至 183/250 (73.2%, p<1e-6)，未见桌面反照率由 10% 跃至 50% (p=2e-6)。"),
         ]),
        (25, "APPENDIX A10 · EDGE CPU DEPLOYMENT & COMPRESSION (E11)",
         "工程部署 E11：纯 CPU 零重训压缩/量化/剪枝闭环压测",
         "3 任务 60 局 × 7 档实测：Strip+FP16 压缩 2.33× 达 154.4 Hz 零掉点",
         FIGS / "fig19_edge_deployment_compression.png",
         [
             ("死分支裁剪 + FP16 完全无损", TEAL,
              "移除推理期无用 CVAE 后验（−14.3% 参数，max_diff=0.0）叠加 FP16 压至 13.03 MB (2.33×)；纯 CPU 4 线程 154.4 Hz（单线程 71 Hz），60 局零掉点 55/60 (p=1.0)。"),
             ("诚实揭示 INT8 与剪枝闭环陷阱", BRICK,
              "动态 INT8 因 MHA fastpath 回退反降速至 139.9 Hz 且 PushT 跌 19→15/20 (−20 pp)；L1 剪枝呈陡峭相变：20%(86.7%) → 35%(71.7%, p=0.0018) → 50%(0%)。"),
         ]),
    ]

    # Insert S21, S22, S23, S24, S25, S26 in exact page order!
    def _build_tall_card_slide(entry):
        pno, tag, ttl, sub, fpath, cards = entry
        sa = prs.slides.add_slide(blank)
        add_chrome(sa, pno, tag, ttl, sub)
        add_pic_fit(sa, fpath, 0.65, 1.44, 6.78, 5.46)
        for ci, (ctitle, ccol, cbody) in enumerate(cards):
            cy = 1.54 + ci * 2.70
            add_rect(sa, 7.68, cy, 5.00, 2.48, SUBTLE, LINE, 0.9)
            add_rect(sa, 7.68, cy, 5.00, 0.08, ccol)
            add_text(sa, 7.88, cy + 0.18, 4.62, 0.42, ctitle, size=16.0, bold=True, color=ccol)
            add_text(sa, 7.88, cy + 0.66, 4.62, 1.68, cbody, size=13.8, color=INK, line_spacing=1.28)
        add_notes(sa, f"备用页 {tag} 采用左图右卡大字布局呈现 {fpath.name}。")

    _build_tall_card_slide(appendix_tall_cards[0])  # Slide 21 (A6)
    _build_tall_card_slide(appendix_tall_cards[1])  # Slide 22 (A7)

    # SLIDE 23 (A8): E9b/c++ + Sim-to-Real Video
    s23 = prs.slides.add_slide(blank)
    add_chrome(s23, 23, "APPENDIX A8 · SIM-TO-REAL & HYSTERESIS CONSENSUS (E9b/c++)",
               "创新延展 E9b/c++：8 类传感退化与滞回锁定共识（93.0%）",
               "零分割抗暗光/强噪 83–87%（红分割 0%）；滞回锁定盲测 186/200 (AUROC 0.709)")
    add_pic_fit(s23, FIGS / "fig17_sim2real_degradation_and_ensemble.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s23, 7.08, 1.42, 5.60, 0.32, "E9b 暗光 0.55× + 高斯噪 σ=15 退化实拍", size=13.4, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s23, "rollout_sim2real_degradation", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · v456 (0/30) vs CoordConv (86.7%)")
    add_line(s23, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s23, 0.65, 5.60, 12.03, 1.38, [
        ("抗暗光/强噪绝对优势（+83–87 pp）：", "红分割 v456 在暗光 0.55× 与噪声 σ=15/30 下崩盘至 0/30，CoordConv-ACT 仍稳守 83.3%–86.7%。"),
        ("滞回锁定突破（88.5% → 93.0%）：", "Mean 89.5%、帧 Medoid 88.5% 均低于单模；E9c++ 达 186/200 (93.0%)，Top80% 96.3%。"),
    ], size=13.4, space_after=6, dot_color=TEAL)
    add_notes(s23, "备用页 A8 展示 E9b Sim-to-Real 退化矩阵与 E9c++ 滞回锁定共识突破。")

    _build_tall_card_slide(appendix_tall_cards[2])  # Slide 24 (A9)
    _build_tall_card_slide(appendix_tall_cards[3])  # Slide 25 (A10)

    # SLIDE 26 (A11): E12 Strong Innovation CMD-RGBD-ACT + Video
    s26 = prs.slides.add_slide(blank)
    add_chrome(s26, 26, "APPENDIX A11 · CAUSAL DUAL-STREAM RGB-D ACT (E12 · 2,100 ROLLOUTS)",
               "强创新突破 E12：正交双流因果解耦 CMD-RGBD-ACT",
               "参数反减 8.7% (6.92M)：五套件 58%→91.6% (p<1e-16)，断 RGB 94% 夺总榜 #1")
    add_pic_fit(s26, FIGS / "fig20_causal_rgbd_decoupling.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s26, 7.08, 1.42, 5.60, 0.32, "E12 极寒复合 (10%→88%) & 全黑断 RGB (94%) 实拍", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s26, "rollout_e12_causal_rgbd", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · E10 早期融合 (FAIL) vs E12c 双流 (PASS)")
    add_line(s26, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s26, 0.65, 5.60, 12.03, 1.38, [
        ("正交双流破除跨模态捷径（p < 1e-16）：", "分离光度流与 3D 表面斜率几何流 [d, ∂x d, ∂y d, X, Y]，5 套件 229/250 (91.6% vs E10 58%)，s3 12→96%、s5 10→88%、断 RGB 94%，总榜 83.7% #1。"),
        ("完整消融与诚实阴性边界：", "纯几何 E12a 断深度 s7 全崩 0/50（E12c 34%）；外加 BCE 门控（E12d/e）受干扰跌至 23.4–24.6%。"),
    ], size=13.2, space_after=6, dot_color=TEAL)
    add_notes(s26, "备用页 A11 展示强创新 E12 CMD-RGBD-ACT 正交双流因果模态解耦的 2,100 局实测与真机双栏实拍。")

    # SLIDE 27 (A12): E13 Strong Innovation PR-CMD-RGBD-ACT Dual-Expert + Video
    s27 = prs.slides.add_slide(blank)
    add_chrome(s27, 27, "APPENDIX A12 · PHYSICS-ROUTED DUAL-EXPERT RGB-D (E13 · 1,050 ROLLOUTS)",
               "强创新突破 E13：物理路由双专家 PR-CMD-RGBD-ACT",
               "减参 24.1% (5.76M) 无 BCE 头：5 套件 97.6% · 断RGB 96% · 断深度 90% · 总榜 96.3% #1")
    add_pic_fit(s27, FIGS / "fig21_e13_sym_cmd_rgbd.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s27, 7.08, 1.42, 5.60, 0.32, "E13 断深度 (22%→90%) & 断 RGB (96%) 双幕实拍", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s27, "rollout_e13_sym_fault_tolerant", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · E13b 共享劫持 vs E13c 双向硬路由")
    add_line(s27, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s27, 0.65, 5.60, 12.03, 1.38, [
        ("剖析共享解码器劫持（E13a/b 阴性机理）：", "去掉 BCE 头仍见共享解码器在断深度 s7 将 86.5% 交叉注意力锁死于死 [MASK_GEO] 令牌，仅得 22%–30%。"),
        ("完全解耦双专家 + 零参物理硬路由（p = 1.1e-8）：", "总参反减至 5.76M，零参数 std(raw6)>1e-4 路由令 s6=96% / s7=90% (+56pp vs E12c)，7 套件 337/350 (96.3%) 全线 ≥90%。"),
    ], size=13.0, space_after=6, dot_color=TEAL)
    add_notes(s27, "备用页 A12 展示强创新 E13 物理路由双专家：揭示共享解码器注意力劫持机理，减参 24.1% 实现全 7 套件 ≥90%（总榜 96.3%）。")

    # SLIDE 28 (A13): E14 PushT Cross-Task & Cross-Paradigm + Video
    s28 = prs.slides.add_slide(blank)
    add_chrome(s28, 28, "APPENDIX A13 · PUSHT CROSS-TASK & CROSS-PARADIGM RGB-D (E14 · 800 ROLLOUTS)",
               "强创新突破 E14：PushT 跨任务与跨范式双专家泛化",
               "单局零重置 800 局：PR-Dual-ACT (4.38M, -16%) 36.5%→69.5% (+33.0 pp, p=7.4e-12)")
    add_pic_fit(s28, FIGS / "fig22_e14_pusht_dualstream.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s28, 7.08, 1.42, 5.60, 0.32, "E14 PushT 断深度零重置 (40%→88% · seed 71301)", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s28, "rollout_e14_pusht_dualstream", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · Early-ACT (FAIL) vs PR-Dual-ACT (PASS)")
    add_line(s28, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s28, 0.65, 5.60, 12.03, 1.38, [
        ("ACT 跨任务暴涨 +33.0 pp（减参 16.2%）：", "单局零重置 4 套件由 73/200 升至 139/200 (p=7.4e-12)：标准 p1 38→86%、断 RGB p3 38→76%、断深度 p4 40→88%。"),
        ("诚实揭示两条物理与缩放边界：", "p2 暗桌+2.8 cm 外参平移下覆盖率升 +7.8 pp (80.0%) 但 85% 达标持平；12K 步重度 DR 下 Flow 处低区 (33→34%) 呼应 E5c+。"),
    ], size=13.0, space_after=6, dot_color=STEEL)
    add_notes(s28, "备用页 A13 展示 E14 PushT 跨任务跨范式 800 局零重置验证：双专家 ACT 减参 16% 狂飙 +33 pp，同时诚实给出 Flow 缩放与外参边界。")

    # SLIDE 29 (A14): E8d TwoArm 3D RGB-D Zero-Oracle Handover + Video
    s29 = prs.slides.add_slide(blank)
    add_chrome(s29, 29, "APPENDIX A14 · TWO-ARM ZERO-ORACLE 3D RGB-D SERVO (E8d · 60 SEEDS)",
               "强创新突破 E8d：双臂 14-DoF 零特权 3D RGB-D 闭环接力",
               "零 .sim / 零神经权重 / 零训练数据：1-Att 51.7% · Dual 58.3% (p=0.017 vs E8, p=0.031 vs E8b)")
    add_pic_fit(s29, FIGS / "fig23_e8d_twoarm_depth_servo.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s29, 7.08, 1.42, 5.60, 0.32, "E8d 双视角 3D 点云 SVD 与空中木柄追踪实拍", size=13.2, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s29, "rollout_e8d_twoarm_depth_servo", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · seed 60100 零特权零权重一次交接")
    add_line(s29, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s29, 0.65, 5.60, 12.03, 1.38, [
        ("纯 3D 几何突破零特权天花板（+16.7～20.0 pp）：", "桌面圆柱射线内偏 SVD (0.2°–0.7°) + 空中木柄 R−B 3D 追踪，零重试 1-Att 达 31/60 (51.7%, 新带 50%)，Dual 达 35/60 (58.3%)。"),
        ("失败阶段大幅坍缩（done −91%, 脱手 −83%）：", "伪抓超时由 11→1、空中脱手由 6→1、空中 3D 追踪激活 50/60 (83%)、成功均微探 1.60→1.17，残余瓶颈聚焦臂 1 夹爪容差。"),
    ], size=13.0, space_after=6, dot_color=NAVY)
    add_notes(s29, "备用页 A14 展示 E8d 双臂零特权 3D RGB-D 空中木柄闭环接力：零训练权重实现 1-Att 51.7%、Dual 58.3% 统计显著突破。")

    # SLIDE 30 (A15): E15 Self-Certifying Silent-Fault Routing & Safe-Hold + Video
    s30 = prs.slides.add_slide(blank)
    add_chrome(s30, 30, "APPENDIX A15 · SELF-CERTIFYING CONFORMAL ROUTING (E15 · 1,450 ROLLOUTS)",
               "强创新突破 E15：静默故障自认证路由与共形安全悬停",
               "零故障标签 / 零重训冻结 E13c/E14b：Lift +23.3 pp (92.0%, p=1.6e-16) · 双盲 Safe-Hold 100%")
    add_pic_fit(s30, FIGS / "fig24_e15_silent_fault_conformal.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s30, 7.08, 1.42, 5.60, 0.32, "E15 静默深度冻帧 (4%→92%) & 双盲安全悬停实拍", size=13.0, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s30, "rollout_e15_silent_fault_conformal", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · 场景① 冻帧救援 & 场景② Safe-Hold 盲动 -95.5%")
    add_line(s30, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s30, 0.65, 5.60, 12.03, 1.38, [
        ("Bonferroni 共形证书 + 运动-视觉冻帧锁存（p = 1.57e-16）：", "n_cal=40 有限样本误报上界 4.88% (<5%)，干净 f1 零掉点 (98%)，深度强噪 f3 28→88%、冻帧 f4 4→92%，Lift 6 套件 68.7→92.0%。"),
        ("双盲 Safe-Hold 100% 与 PushT 零重训迁移：", "双传感器静默故障 f7 100% 触发安全悬停（盲动 52.7→2.4 cm, −95.5%）；冻结迁移 PushT 77.5→84.5% (pf2 +36pp, p=4.0e-5)。"),
    ], size=12.8, space_after=6, dot_color=TEAL)
    add_notes(s30, "备用页 A15 展示 E15 SC-PR-ACT 静默非零故障自认证路由与 Bonferroni 共形安全悬停 1,450 局实测。")

    # SLIDE 31 (A16): E16 World-Action Model WAM-ACT + Video
    s31 = prs.slides.add_slide(blank)
    add_chrome(s31, 31, "APPENDIX A16 · SELF-SUPERVISED WORLD-ACTION MODEL (E16 · 1,750 ROLLOUTS)",
               "强创新突破 E16：自监督潜空间世界动作模型 WAM-ACT",
               "100% 零外部预训练 · 仅 20 示范 9/9 套件全涨：四色 38%→58.5% (+20.5 pp, p=2.3e-9)")
    add_pic_fit(s31, FIGS / "fig25_e16_world_action_model.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s31, 7.08, 1.42, 5.60, 0.32, "E16 极小样本 20 示范：纯 BC (38%) vs WAM-ACT (58.5%)", size=13.0, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s31, "rollout_e16_world_action_model", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · 未见蓝块 #9604 纯 BC 抓空 vs WAM 精准抬升")
    add_line(s31, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s31, 0.65, 5.60, 12.03, 1.38, [
        ("JEPA-EMA 潜动态 + 16D 接触预测 + IDM + 测试期重排：", "20 示范 9/9 套件单调全涨：四色 38.0→58.5% (p=2.3e-9)，Sim2Real 32.8→44.0% (p=2.3e-4, 质量/摩擦 s4 +18 pp)，总均 35.1→50.4%。"),
        ("3D 探针反直觉机理与 Track B 强 DR 阴性边界：", "静态首帧 3D 探针 10.63→12.49 mm 证实增益源于接触动力学；Track B 65% 无标定 2D 平移 DR 使 PushT 由 69.5% 塌缩至 36.5%/31.5%。"),
    ], size=12.8, space_after=6, dot_color=STEEL)
    add_notes(s31, "备用页 A16 展示 E16 自监督潜空间世界动作模型 WAM-ACT 1,750 局极小样本突破、3D 探针机理与 Track B 诚实边界。")

    # SLIDE 32 (A17): E17 Classroom Transfer BN Drift Trap & Depth-Anything-V2 Audit + Video
    s32 = prs.slides.add_slide(blank)
    add_chrome(s32, 32, "APPENDIX A17 · TRANSFER BN-DRIFT TRAP & DEPTH-ANYTHING-V2 (E17 · 2,300 ROLLOUTS)",
               "课堂映射 E17：迁移 BN 漂移陷阱实证与 DAv2 零硬件深度审计",
               "显式声明预训练源 (IMAGENET1K_V1 / DAv2-Small)：冻结 .train() 暴跌 -27.3pp (p=2.1e-20) · 证伪单目替代物理深度")
    add_pic_fit(s32, FIGS / "fig26_e17_transfer_depth_anything.png", 0.65, 1.44, 6.20, 4.00)
    add_text(s32, 7.08, 1.42, 5.60, 0.32, "E17 双幕实拍：BN 漂移陷阱 & DAv2 伪深度 vs 物理 RGB-D", size=12.8, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_playable_video(s32, "rollout_e17_transfer_depth_anything", 7.08, 1.78, 5.60, 3.30, "点击播放 MP4 · ① trainBN vs evalBN & ② DAv2 vs 硬件深度")
    add_line(s32, 0.65, 5.52, 12.68, 5.52, LINE, 0.8)
    add_rich_bullets(s32, 0.65, 5.60, 12.03, 1.38, [
        ("Part A 复现 12-09 课堂 BN 漂移陷阱（1,500 局）：", "冻结 ResNet18 遗漏 .eval() 致 BN 统计漂移 (7.01, 26.73) 引发 55.3%→28.0% 暴跌 (p=2.1e-20)；FullFT 94.0% ≈ 零预训练 Scratch 93.3% (p=0.815)。"),
        ("Part B DAv2-Small 零硬件深度诚实证伪（800 局 · 74.5 Hz）：", "DAv2 腕部相关 r=0.68 但无纹理主视 r=0.01，零样本 22%→重训 34.7%→双流 58.0% < 纯 RGB 78% < 硬件 E13c 97.3%，证明物理深度相机不可替代。"),
    ], size=12.6, space_after=6, dot_color=BRICK)
    add_notes(s32, "备用页 A17 展示紧扣 12-09 课堂讲授的 E17 迁移学习五路审计、BN 漂移实证与 Depth-Anything-V2 零硬件深度诚实边界。")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print("[SUCCESS] Generated true large-font 32-slide PPTX (13-16pt body, 24pt headers) ->", OUT_PPTX)


def export_pdf_via_ppt_com_and_bookmarks():
    vbs = f"""
Set ppt = CreateObject("KWPP.Application")
Set pres = ppt.Presentations.Open("{str(OUT_PPTX)}", True, False, False)
pres.SaveAs "{str(OUT_PDF)}", 32
pres.Close
ppt.Quit
"""
    vbs_path = OUT_PPTX.with_suffix(".export.vbs")
    vbs_path.write_text(vbs, encoding="gbk")
    try:
        subprocess.run(["cscript", "//Nologo", str(vbs_path)], check=True)
    finally:
        vbs_path.unlink(missing_ok=True)

    import pymupdf as fitz

    titles = [
        "01 · 封面：机器人模仿学习 Lift 与推 T",
        "02 · 项目总览：E1–E17 & E8d 实验体系与核心指标",
        "03 · 统一物理仿真栈与 CoordConv-ACT 架构",
        "04 · 必做 Lift 策略演进与示范对照 (E1 & E2)",
        "05 · 选做 PushT 同栈演进与零重置审计 (E3)",
        "06 · 纯视觉四色泛化 CoordConv-ACT (E4)",
        "07 · 七类主流模仿学习网络受控横评 (E5a)",
        "08 · 表征机理分析：3D 线性探针与失败分类 (E5b)",
        "09 · PushT 跨任务生成范式对照 (E5c)",
        "10 · 拓展一/二：随机初态与跨几何形状迁移 (E6)",
        "11 · 拓展三：多物体视觉干扰边界与同色消歧 (E7)",
        "12 · 拓展四：双臂接力控制栈与零特权视觉学习 (E8)",
        "13 · 科学诚信：阴性结果留档与主动撤回清单",
        "14 · 端到端实机复现工程与 eLearning 打包",
        "15 · 实验总结与 Q&A",
        "A1 · 创新一：跨四色梯度显著性与交叉注意力归因 (XAI)",
        "A2 · 创新二：突发 4.2 cm 外部推离重追踪与动作块视野",
        "A3 · 备用图谱一：3 种子收敛动态与七架构帕累托前沿",
        "A4 · 备用图谱二：VGE-Cal3 残差标定与朗伯换色拆解",
        "A5 · 备用图谱三：完成步数分布与 PushT 相空间过冲诊断",
        "A6 · 备用图谱四：分颜色 3D 探针拆解与双臂阶段留存漏斗",
        "A7 · E9a/a+：Hard vs Soft Adaptive-TE 与 0–4.2 cm 抗扰动",
        "A8 · E9b/c++：Sim-to-Real 退化与滞回锁定 3-Seed 共识 (93.0%)",
        "A9 · E5c+/E3+ PushT 缩放 (92%) 与 E10 全谱 DR + 3D RGB-D (73.2%)",
        "A10 · E11 边缘纯 CPU 零重训压缩/量化/剪枝闭环部署 (13.03 MB, 154.4 Hz)",
        "A11 · E12 正交双流因果模态解耦 CMD-RGBD-ACT (2,100 局 · 5套件 91.6%, 总榜 83.7%)",
        "A12 · E13 物理路由双专家 PR-CMD-RGBD-ACT (1,050 局 · 5.76M 减参24%, 总榜 96.3% #1)",
        "A13 · E14 PushT 跨任务跨范式双专家 RGB-D (800 局零重置 · ACT 69.5% +33.0 pp)",
        "A14 · E8d 双臂 14-DoF 零特权 3D RGB-D 空中木柄接力 (60 局 · 零权重 1-Att 51.7% / Dual 58.3%)",
        "A15 · E15 静默故障自认证路由 SC-PR-ACT 与双盲安全悬停 (1,450 局 · Lift 92.0% / Safe-Hold 100%)",
        "A16 · E16 自监督潜空间世界动作模型 WAM-ACT (1,750 局 · 20示范 9/9 全涨 +20.5 pp)",
        "A17 · E17 课堂 BN 漂移陷阱实证 (p=2.1e-20) 与 Depth-Anything-V2 零硬件深度边界 (2,300 局)",
    ]
    doc = fitz.open(str(OUT_PDF))
    doc.set_toc([[1, t, idx + 1] for idx, t in enumerate(titles)])
    tmp_pdf = OUT_PDF.with_suffix(".tmp.pdf")
    doc.save(str(tmp_pdf), garbage=4, deflate=True)
    doc.close()
    tmp_pdf.replace(OUT_PDF)
    print(f"[SUCCESS] Added {len(titles)} PDF outline bookmarks -> {OUT_PDF}")


if __name__ == "__main__":
    build_deck()
    if "--pdf" in sys.argv:
        export_pdf_via_ppt_com_and_bookmarks()
