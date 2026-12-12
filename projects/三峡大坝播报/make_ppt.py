# -*- coding: utf-8 -*-
"""生成《三峡大坝·小学生旅行见闻播报》演示文稿。"""
import os

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

FONT = "微软雅黑"
INK = RGBColor(0x14, 0x2C, 0x3C)
INK_SOFT = RGBColor(0x4A, 0x61, 0x70)
DEEP = RGBColor(0x0E, 0x3F, 0x54)
RIVER = RGBColor(0x1C, 0x74, 0x96)
RIVER_L = RGBColor(0xE7, 0xF2, 0xF7)
GOLD = RGBColor(0xD9, 0x8B, 0x2B)
GOLD_L = RGBColor(0xF6, 0xE9, 0xD2)
WARM = RGBColor(0xC9, 0x50, 0x45)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xF7, 0xFA, 0xFB)

W, H = 13.333, 7.5


# ----------------------------------------------------------------- 基础工具
def set_font(run, name=FONT, size=None, bold=None, color=None, italic=None):
    run.font.name = name
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rPr = run.font._element
    latin = rPr.find(qn("a:latin"))
    if latin is None:
        return
    idx = list(rPr).index(latin)
    for i, tag in enumerate(("a:ea", "a:cs")):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.insert(idx + 1 + i, el)
        el.set("typeface", name)


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return box, tf


def para(tf, text, size=20, bold=False, color=INK, space_before=0, space_after=6,
         line=1.25, align=PP_ALIGN.LEFT, first=False, font=FONT):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line
    p.space_before = Pt(space_before)
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = text
    set_font(r, font, size, bold, color)
    return p


def rich(tf, chunks, size=20, line=1.3, align=PP_ALIGN.LEFT, space_after=8, first=False):
    """chunks: [(text, bold, color, size_or_None), ...]"""
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line
    p.space_after = Pt(space_after)
    for text, bold, color, sz in chunks:
        r = p.add_run()
        r.text = text
        set_font(r, FONT, sz or size, bold, color)
    return p


def rect(slide, x, y, w, h, fill=None, line=None, radius=None, shape=MSO_SHAPE.RECTANGLE,
         line_w=1.0, transparency=0):
    if radius is not None:
        shape = MSO_SHAPE.ROUNDED_RECTANGLE
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius is not None:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if transparency:
            clr = s.fill.fore_color._xFill.find(qn("a:srgbClr"))
            if clr is not None:
                clr.append(clr.makeelement(
                    qn("a:alpha"), {"val": str(int((1 - transparency) * 100000))}))
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if s.has_text_frame:
        s.text_frame.word_wrap = True
        s.text_frame.margin_left = 0
        s.text_frame.margin_right = 0
        s.text_frame.margin_top = 0
        s.text_frame.margin_bottom = 0
    return s


def pic_cover(slide, path, x, y, w, h):
    """按 cover 方式裁切填充，避免拉伸变形。"""
    with Image.open(path) as im:
        iw, ih = im.size
    target = w / h
    source = iw / ih
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    if source > target:
        crop = (1 - target / source) / 2
        pic.crop_left = crop
        pic.crop_right = crop
    elif source < target:
        crop = (1 - source / target) / 2
        pic.crop_top = crop
        pic.crop_bottom = crop
    return pic


def bg(slide, color=PAPER):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def chip(slide, x, y, text, color=RIVER, fill=RIVER_L):
    wid = 0.34 + sum(0.152 if ord(ch) > 127 else 0.078 for ch in text)
    s = rect(slide, x, y, wid, 0.36, fill=fill, radius=0.5)
    tf = s.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tf, text, 13, True, color, align=PP_ALIGN.CENTER, first=True, line=1.0)
    return s


def title_block(slide, sec, title, sub=None, tw=9.6, tsize=38):
    chip(slide, 0.85, 0.62, sec)
    _, tf = textbox(slide, 0.85, 1.12, tw, 0.9)
    para(tf, title, tsize, True, DEEP, first=True, line=1.05)
    rect(slide, 0.87, 1.97, 1.05, 0.055, fill=GOLD)
    if sub:
        _, tf2 = textbox(slide, 0.85, 2.14, tw, 0.5)
        para(tf2, sub, 17, False, INK_SOFT, first=True, line=1.2)


def page_no(slide, n, fx=0.85):
    _, tf = textbox(slide, 11.9, 6.92, 0.9, 0.35)
    para(tf, "%02d" % n, 12, True, RGBColor(0xA9, 0xBB, 0xC5), align=PP_ALIGN.RIGHT, first=True)
    if fx is not None:
        _, tf2 = textbox(slide, fx, 6.92, 6.0, 0.35)
        para(tf2, "三峡大坝 · 旅行见闻播报", 11, False, RGBColor(0xA9, 0xBB, 0xC5), first=True)


# ----------------------------------------------------------------- 封面底图
def build_cover(dst_name="cover_bg.png", flat=0):
    from PIL import ImageChops
    src = os.path.join(ASSETS, "hero_dam.png")
    dst = os.path.join(ASSETS, dst_name)
    with Image.open(src) as im:
        im = im.convert("RGB")
        w, h = im.size
        horiz = Image.new("L", (w, h), 0)
        dh = ImageDraw.Draw(horiz)
        for x in range(int(w * 0.86)):
            dh.line([(x, 0), (x, h)], fill=int(250 * (1 - x / (w * 0.86)) ** 0.5))
        vert = Image.new("L", (w, h), 0)
        dv = ImageDraw.Draw(vert)
        for y in range(h):
            dv.line([(0, y), (w, y)], fill=int(200 * (y / h) ** 2.2))
        mask = ImageChops.lighter(horiz, vert)
        if flat:
            mask = ImageChops.lighter(mask, Image.new("L", (w, h), flat))
        mask = mask.filter(ImageFilter.GaussianBlur(3))
        dark = Image.new("RGB", (w, h), (5, 24, 36))
        im = Image.composite(dark, im, mask)
        im.save(dst, quality=95)
    return dst


# ----------------------------------------------------------------- 各页
def slide_cover(prs, cover):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    pic_cover(s, cover, 0, 0, W, H)
    _, tf = textbox(s, 0.95, 1.42, 7.6, 0.5)
    para(tf, "小学生旅行见闻播报", 20, True, RGBColor(0xF2, 0xD2, 0x9A), first=True, line=1.1)
    _, tf = textbox(s, 0.92, 1.95, 7.4, 1.2)
    para(tf, "三峡大坝", 68, True, WHITE, first=True, line=1.02)
    _, tf = textbox(s, 0.95, 3.24, 7.0, 0.6)
    para(tf, "大国重器 · 高峡出平湖", 25, False, RGBColor(0xDC, 0xE9, 0xEE), first=True, line=1.1)
    rect(s, 0.98, 3.96, 1.4, 0.06, fill=GOLD)
    _, tf = textbox(s, 0.95, 4.24, 6.6, 1.5)
    para(tf, "一次旅行，看见一条江的力量；", 17, False, RGBColor(0xE8, 0xF1, 0xF4),
         first=True, line=1.5)
    para(tf, "一座大坝，读懂“大国重器”四个字。", 17, False, RGBColor(0xE8, 0xF1, 0xF4), line=1.5)
    _, tf = textbox(s, 0.95, 6.12, 6.0, 0.6)
    para(tf, "播报人：____________　　班级：__________", 14, False,
         RGBColor(0xB9, 0xCD, 0xD6), first=True)
    notes(s, "【开场】尊敬的老师，亲爱的同学们：大家好！今天，我想跟大家分享我的旅行见闻——"
             "举世闻名的三峡大坝。\n"
             "【提示】上台后先站定、微笑、环视全场 2 秒，再开口。“三峡大坝”四字读得慢而稳。")
    return s


def slide_agenda(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    rect(s, 0, 0, 0.28, H, fill=DEEP)
    title_block(s, "目录 CONTENTS", "这次播报，讲四件事")
    items = [
        ("01", "它在哪儿", "湖北宜昌 · 长江干流\n世界最大的水利枢纽"),
        ("02", "三大本领", "防洪 · 发电 · 通航\n一座大坝，三份担当"),
        ("03", "我看见了什么", "坛子岭远眺 · 巨轮过坝\n“高峡出平湖”"),
        ("04", "我明白了什么", "智慧与汗水\n少年强，则国强"),
    ]
    x0, y0, cw, ch, gap = 0.85, 2.55, 2.86, 3.2, 0.22
    for i, (num, title, desc) in enumerate(items):
        x = x0 + i * (cw + gap)
        card = rect(s, x, y0, cw, ch, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.06)
        rect(s, x, y0, cw, 0.07, fill=GOLD if i % 2 else RIVER)
        _, tf = textbox(s, x + 0.36, y0 + 0.42, cw - 0.7, 0.7)
        para(tf, num, 34, True, RGBColor(0xD5, 0xE3, 0xEA), first=True, line=1.0)
        _, tf = textbox(s, x + 0.36, y0 + 1.18, cw - 0.7, 0.55)
        para(tf, title, 23, True, DEEP, first=True, line=1.15)
        _, tf = textbox(s, x + 0.36, y0 + 1.92, cw - 0.7, 1.0)
        for k, line_t in enumerate(desc.split("\n")):
            para(tf, line_t, 14, False, INK_SOFT, first=(k == 0), line=1.45)
    notes(s, "【提示】这一页可以一句话带过：“我从四个方面来分享。”不要逐条念，抬手示意即可。")
    page_no(s, n)


def slide_map(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    title_block(s, "第一部分 · 它在哪儿", "长江之上，湖北宜昌", tw=5.5)
    _, tf = textbox(s, 0.85, 2.42, 5.5, 3.9)
    rich(tf, [("三峡大坝", True, DEEP, 21), ("坐落在", False, INK, 20),
              ("湖北宜昌", True, WARM, 21), ("的长江干流上，", False, INK, 20),
              ("横跨两岸，把奔腾的长江拦腰抱住。", False, INK, 20)], first=True, line=1.55)

    facts = [("1994 年", "开工建设"), ("2006 年", "大坝全线建成"), ("世界之最", "规模最大的水利枢纽")]
    y = 3.62
    for i, (k, v) in enumerate(facts):
        xx = 0.85 + i * 1.92
        rect(s, xx, y, 1.78, 1.24, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.08)
        _, t = textbox(s, xx + 0.14, y + 0.17, 1.5, 0.45)
        para(t, k, 17, True, RIVER, first=True, line=1.1)
        _, t = textbox(s, xx + 0.14, y + 0.66, 1.5, 0.5)
        para(t, v, 12, False, INK_SOFT, first=True, line=1.25)
    _, tf = textbox(s, 0.85, 5.18, 5.6, 1.3)
    para(tf, "它不只是一座坝，而是一整套“治水系统”：拦洪、发电、行船，都由它调度。",
         15, False, INK_SOFT, first=True, line=1.5)
    pic_cover(s, os.path.join(ASSETS, "map.png"), 6.62, 1.35, 6.02, 4.62)
    rect(s, 6.62, 5.97, 6.02, 0.04, fill=RGBColor(0xD5, 0xE3, 0xEA))
    _, tf = textbox(s, 6.62, 6.06, 6.02, 0.4)
    para(tf, "示意图：长江自西向东，宜昌位于上中游交界处", 12, False, RGBColor(0x8B, 0xA1, 0xAF),
         first=True)
    notes(s, "【讲稿】三峡大坝坐落在湖北宜昌的长江上，是世界上最大的水利枢纽工程，也是咱们国家"
             "了不起的大国重器。\n"
             "【重音】湖北宜昌 / 世界上最大 / 大国重器\n【停顿】说完“长江上”稍停半秒，再讲“是世界上最大的”。")
    page_no(s, n)


def slide_hero(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    pic_cover(s, os.path.join(ASSETS, "taiziling.png"), 0, 0, W, 4.42)
    rect(s, 0, 4.36, W, 0.06, fill=GOLD)
    _, tf = textbox(s, 0.85, 4.78, 8.0, 1.0)
    para(tf, "站在坛子岭，第一次看见“一条巨龙”", 30, True, DEEP, first=True, line=1.15)
    _, tf = textbox(s, 0.85, 5.72, 8.1, 1.2)
    rich(tf, [("站在", False, INK, 17), ("坛子岭观景台", True, WARM, 18),
              ("远远望去，大坝就像一条巨大的混凝土巨龙，横卧在奔腾的长江之上。"
               "上游江面宽阔平静——那便是诗里写的", False, INK, 17),
              ("“高峡出平湖”", True, RIVER, 18), ("。", False, INK, 17)], first=True, line=1.5)
    stats = [("185 米", "坝高"), ("2335 米", "坝长"), ("2250 万千瓦", "总装机容量")]
    rect(s, 9.02, 4.94, 0.03, 1.62, fill=RGBColor(0xE1, 0xEB, 0xF0))
    for i, (num, label) in enumerate(stats):
        y = 4.98 + i * 0.56
        _, tf = textbox(s, 9.22, y, 3.7, 0.36)
        rich(tf, [(num, True, DEEP, 19), ("    " + label, False, INK_SOFT, 11)],
             first=True, line=1.1)
    _, tf = textbox(s, 9.22, 6.62, 3.7, 0.3)
    para(tf, "三峡工程主要指标", 10, False, RGBColor(0xA9, 0xBB, 0xC5), first=True)
    notes(s, "【讲稿】站在坛子岭观景台远远望去，大坝就像一条巨大的混凝土巨龙，横卧在奔腾的"
             "长江之上，特别雄伟壮观！上游江面宽阔平静，就是诗里写的“高峡出平湖”。\n"
             "【动作】说到“巨龙”时，手臂由左向右缓缓划出，与坝体同向。\n"
             "【数据】坝高 185 米、坝长约 2335 米、总装机容量 2250 万千瓦。")
    page_no(s, n)


def slide_reservoir(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    pic_cover(s, os.path.join(ASSETS, "reservoir.png"), 6.55, 0, 6.78, H)
    rect(s, 6.55, 0, 0.05, H, fill=GOLD)
    title_block(s, "第一部分 · 高峡出平湖", "江面为什么会变宽？", tw=5.4, tsize=34)
    _, tf = textbox(s, 0.85, 2.42, 5.3, 2.1)
    rich(tf, [("大坝拦住了江水，水位抬高，", False, INK, 15.5),
              ("峡谷里便蓄起了一座“高山上的大湖”", True, DEEP, 16.5), ("。", False, INK, 15.5)],
         first=True, line=1.42, space_after=10)
    rich(tf, [("从前", True, WARM, 15.5), ("：江水在峡谷里急急忙忙地奔流，滩多、水急、浪高。",
                                          False, INK, 15.5)], line=1.42, space_after=6)
    rich(tf, [("如今", True, RIVER, 15.5), ("：江面宽了、静了，浩浩荡荡，像一面会呼吸的镜子。",
                                           False, INK, 15.5)], line=1.42, space_after=6)
    rect(s, 0.85, 4.98, 5.15, 0.95, fill=RIVER_L, radius=0.05)
    _, tf = textbox(s, 1.08, 5.1, 4.85, 0.4)
    para(tf, "更立西江石壁，截断巫山云雨，高峡出平湖。", 13.5, True, DEEP, first=True, line=1.3)
    _, tf = textbox(s, 1.08, 5.52, 4.8, 0.3)
    para(tf, "—— 毛泽东《水调歌头·游泳》", 10.5, False, INK_SOFT, first=True)
    _, tf = textbox(s, 0.85, 6.12, 5.2, 0.8)
    para(tf, "几十年前的想象，今天成了眼前的风景。", 13.5, False, INK_SOFT, first=True, line=1.4)
    notes(s, "【讲稿】上游江面宽阔平静，就是诗里写的“高峡出平湖”。\n"
             "【提示】引诗时音量稍降、速度放慢，读出“宽”和“静”的感觉；" 
             "念完诗句停顿约 1.5 秒，让听众回味。")
    page_no(s, n)


def slide_three(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(0xF2, 0xF7, 0xF9))
    chip(s, 0.85, 0.62, "第二部分 · 三大本领")
    _, tf = textbox(s, 0.85, 1.12, 10.0, 0.9)
    para(tf, "一座大坝，三份担当", 38, True, DEEP, first=True, line=1.05)
    rect(s, 0.87, 1.97, 1.05, 0.055, fill=GOLD)
    _, tf = textbox(s, 0.85, 2.14, 10.5, 0.5)
    para(tf, "导游叔叔告诉我：三峡大坝有三大本领。", 17, False, INK_SOFT, first=True)

    cards = [
        ("icon_shield.png", "防洪", "拦住洪峰，护住两岸家园", RIVER),
        ("icon_bolt.png", "发电", "把水流的力气，变成万家灯火", GOLD),
        ("icon_ship.png", "通航", "让大船翻坝、小船坐电梯", RGBColor(0x3F, 0x8A, 0x6E)),
    ]
    for i, (icon, title, desc, color) in enumerate(cards):
        x = 0.85 + i * 3.98
        rect(s, x, 3.0, 3.72, 3.28, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.05)
        rect(s, x, 3.0, 3.72, 0.09, fill=color)
        rect(s, x + 0.36, 3.38, 1.0, 1.0, fill=color, shape=MSO_SHAPE.OVAL)
        s.shapes.add_picture(os.path.join(ASSETS, icon), Inches(x + 0.55), Inches(3.57),
                             Inches(0.62), Inches(0.62))
        _, tf = textbox(s, x + 1.56, 3.63, 1.95, 0.6)
        para(tf, title, 26, True, DEEP, first=True, line=1.1)
        _, tf = textbox(s, x + 0.36, 4.72, 3.0, 1.3)
        para(tf, desc, 15, False, INK_SOFT, first=True, line=1.55)
        _, tf = textbox(s, x + 0.36, 5.72, 3.0, 0.4)
        para(tf, "本领 · 0%d" % (i + 1), 12, True, RGBColor(0xB9, 0xCB, 0xD5), first=True)
    notes(s, "【讲稿】导游叔叔告诉我们，三峡大坝有三大本领。第一个本领是防洪……"
             "第二个本领是发电……第三个本领是帮助大船通航。\n"
             "【提示】说“三大本领”时伸出三根手指，每讲一项收起一根。")
    page_no(s, n)


def slide_flood(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    title_block(s, "本领一 · 防洪", "把洪水，稳稳拦住", tw=5.5)
    _, tf = textbox(s, 0.85, 2.4, 5.5, 3.0)
    rich(tf, [("很久以前", True, WARM, 17), ("，长江一发洪水，两岸的房屋、田地就容易被淹没。",
                                            False, INK, 17)], first=True, line=1.5, space_after=12)
    rich(tf, [("有了三峡大坝", True, RIVER, 17), ("，洪水被稳稳拦住、慢慢放下，",
                                                False, INK, 17),
              ("千千万万老百姓的安全", True, DEEP, 18), ("有了依靠。", False, INK, 17)],
         line=1.5, space_after=10)
    rect(s, 0.85, 5.55, 5.35, 0.95, fill=GOLD_L, radius=0.06)
    _, tf = textbox(s, 1.06, 5.71, 5.0, 0.66)
    rich(tf, [("记住一句：", True, GOLD, 13), ("洪水猛兽，也可以被科学管住。", True, INK, 15)],
         first=True, line=1.3)
    _, tf = textbox(s, 0.85, 6.6, 5.35, 0.3)
    para(tf, "“拦”是第一步，“放”才是本事。", 12, False, INK_SOFT, first=True)
    pic_cover(s, os.path.join(ASSETS, "flood.png"), 6.55, 1.45, 6.05, 3.40)
    _, tf = textbox(s, 6.55, 4.94, 6.05, 0.4)
    para(tf, "示意图：上游洪水被拦在坝内，下游家园安然无恙", 12, False,
         RGBColor(0x8B, 0xA1, 0xAF), first=True)
    rect(s, 6.55, 5.42, 6.05, 1.28, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.06)
    _, tf = textbox(s, 6.8, 5.58, 5.6, 0.35)
    para(tf, "小知识", 11, True, GOLD, first=True)
    _, tf = textbox(s, 6.8, 5.92, 5.6, 0.7)
    para(tf, "三峡水库的防洪库容约 221.5 亿立方米——相当于把好几个大湖，"
             "提前空出来等洪水。", 13, False, INK, first=True, line=1.45)
    notes(s, "【讲稿】第一个本领是防洪。以前长江洪水容易淹没两岸的家园，有了三峡大坝，洪水被"
             "稳稳拦住，保护了千千万万老百姓的安全。\n"
             "【重音】稳稳拦住 / 千千万万\n【停顿】“以前……”后停 1 秒，与“有了大坝……”形成对比。")
    page_no(s, n)


def slide_power(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(0x0A, 0x1B, 0x2B))
    chip(s, 0.85, 0.62, "本领二 · 发电", color=RGBColor(0xF2, 0xC3, 0x7A),
         fill=RGBColor(0x1B, 0x35, 0x48))
    _, tf = textbox(s, 0.85, 1.12, 5.4, 1.5)
    para(tf, "让江水的力气\n变成万家灯火", 32, True, WHITE, first=True, line=1.28)
    rect(s, 0.87, 2.68, 1.05, 0.055, fill=GOLD)
    _, tf = textbox(s, 0.85, 2.94, 5.35, 0.45)
    para(tf, "水流冲下来 → 推动水轮机 → 带动发电机 → 变成电", 13, True,
         RGBColor(0xF2, 0xC3, 0x7A), first=True, line=1.3)
    _, tf = textbox(s, 0.85, 3.46, 5.3, 1.0)
    para(tf, "滚滚长江水流过大坝，就能转化成清洁的电能，点亮全国各地千家万户的灯光。",
         15, False, RGBColor(0xD6, 0xE4, 0xEC), first=True, line=1.55)
    _, tf = textbox(s, 0.85, 4.7, 5.3, 0.55)
    rich(tf, [("2250", True, WHITE, 30), (" 万千瓦", False, RGBColor(0x9F, 0xB8, 0xC6), 13)],
         first=True, line=1.1)
    _, tf = textbox(s, 0.85, 5.14, 5.3, 0.4)
    para(tf, "总装机容量 · 一年可发电 1000 亿千瓦时以上", 11, False,
         RGBColor(0x9F, 0xB8, 0xC6), first=True, line=1.3)
    rect(s, 0.85, 5.72, 5.3, 1.0, fill=RGBColor(0x14, 0x2E, 0x42), radius=0.06)
    _, tf = textbox(s, 1.06, 5.9, 4.9, 0.66)
    para(tf, "水不烧煤、不冒烟 —— 这就是“清洁能源”。", 14, True,
         RGBColor(0xE8, 0xDA, 0xB8), first=True, line=1.35)
    pic_cover(s, os.path.join(ASSETS, "power.png"), 6.55, 1.45, 6.05, 3.40)
    _, tf = textbox(s, 6.55, 4.94, 6.05, 0.4)
    para(tf, "示意图：水流冲动水轮机，带动发电机发电，再送进城市", 12, False,
         RGBColor(0x8F, 0xA9, 0xB8), first=True)
    rect(s, 6.55, 5.42, 6.05, 1.28, fill=RGBColor(0x14, 0x2E, 0x42), radius=0.06)
    _, tf = textbox(s, 6.8, 5.58, 5.6, 0.35)
    para(tf, "一组数字", 11, True, RGBColor(0xF2, 0xC3, 0x7A), first=True)
    _, tf = textbox(s, 6.8, 5.92, 5.6, 0.7)
    para(tf, "34 台水轮发电机组，年发电量约相当于少烧几千万吨煤。", 13, False,
         RGBColor(0xD6, 0xE4, 0xEC), first=True, line=1.45)
    notes(s, "【讲稿】第二个本领是发电。滚滚长江水流过大坝，就能转化成清洁的电能，点亮全国各地"
             "千家万户的灯光。\n"
             "【提示】说到“点亮”时，抬手做一个由低到高的手势，配合灯光意象。")
    page_no(s, n)


def slide_lock(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    title_block(s, "本领三 · 通航（上）", "大船怎样翻过大坝？", tw=5.5, tsize=34)
    _, tf = textbox(s, 0.85, 2.4, 5.4, 3.0)
    rich(tf, [("大坝高 185 米", True, DEEP, 17), ("，船怎么过去？", False, INK, 17)],
         first=True, line=1.5, space_after=10)
    rich(tf, [("答案是", False, INK, 17), ("双线五级船闸", True, RIVER, 18),
              ("：两条“楼梯通道”，每条五级台阶。", False, INK, 17)], line=1.5, space_after=10)
    rich(tf, [("船开进闸室，闸门关好，水位一涨一落；", False, INK_SOFT, 15),
              ("一级一级，就像爬楼梯。", True, DEEP, 15)], line=1.5)
    steps = ["驶入闸室", "关闭闸门", "水位升降", "驶向下一级", "翻过大坝"]
    for i, t in enumerate(steps):
        x = 0.85 + i * 1.12
        rect(s, x, 5.05, 1.02, 0.9, fill=WHITE, line=RGBColor(0xD8, 0xE5, 0xEC), radius=0.1)
        _, tf2 = textbox(s, x + 0.06, 5.17, 0.9, 0.66)
        para(tf2, t, 11, True, INK_SOFT, align=PP_ALIGN.CENTER, first=True, line=1.25)
        if i < 4:
            _, af = textbox(s, x + 1.02, 5.35, 0.12, 0.3)
            para(af, "›", 14, True, RGBColor(0xB9, 0xCB, 0xD5), first=True)
    _, tf = textbox(s, 0.85, 6.14, 5.6, 0.5)
    para(tf, "过闸大约需要三四个小时：慢，但能过万吨级的船队。", 12, False, INK_SOFT,
         first=True, line=1.3)
    pic_cover(s, os.path.join(ASSETS, "lock.png"), 6.55, 1.45, 6.05, 3.40)
    _, tf = textbox(s, 6.55, 4.94, 6.05, 0.4)
    para(tf, "示意图：双线五级船闸，水位逐级抬升（箭头为上行方向）", 12, False,
         RGBColor(0x8B, 0xA1, 0xAF), first=True)
    rect(s, 6.55, 5.42, 6.05, 1.05, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.06)
    _, tf = textbox(s, 6.8, 5.56, 5.6, 0.35)
    para(tf, "小知识", 11, True, RIVER, first=True)
    _, tf = textbox(s, 6.8, 5.9, 5.6, 0.5)
    para(tf, "船闸主体全长约 1.6 公里，是世界上规模最大的内河船闸。", 13, False, INK,
         first=True, line=1.4)
    notes(s, "【讲稿】第三个本领是帮助大船通航。这里有双线五级船闸，大船就像爬楼梯一样，一级一级"
             "翻过巨大的坝体。\n"
             "【提示】用手掌一级一级向上抬，配合“爬楼梯”的节奏，节奏要慢。")
    page_no(s, n)


def slide_lift(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    pic_cover(s, os.path.join(ASSETS, "elevator.png"), 0, 0, 6.45, H)
    rect(s, 6.39, 0, 0.06, H, fill=GOLD)
    chip(s, 7.05, 0.62, "本领三 · 通航（下）")
    _, tf = textbox(s, 7.05, 1.12, 5.5, 1.6)
    para(tf, "小船不爬楼，\n它坐“电梯”", 34, True, DEEP, first=True, line=1.28)
    rect(s, 7.07, 2.5, 1.05, 0.055, fill=GOLD)
    _, tf = textbox(s, 7.05, 2.76, 5.4, 2.6)
    rich(tf, [("这就是", False, INK, 17), ("升船机", True, RIVER, 19),
              ("——一座巨大的“船用电梯”。", False, INK, 17)], first=True, line=1.55, space_after=10)
    rich(tf, [("小船开进承船厢，厢体连着大坝一起上升或下降，", False, INK, 17),
              ("几十分钟就能通过大坝", True, DEEP, 18), ("。", False, INK, 17)],
         line=1.55, space_after=10)
    rich(tf, [("它能托起约 ", False, INK_SOFT, 15), ("1.55 万吨", True, GOLD, 17),
              (" 的重量，是世界上最大的升船机。", False, INK_SOFT, 15)], line=1.55)
    rect(s, 7.05, 5.5, 5.4, 0.95, fill=RIVER_L, radius=0.06)
    _, tf = textbox(s, 7.25, 5.66, 5.0, 0.7)
    para(tf, "大船爬楼梯，小船坐电梯 —— 各有各的办法。", 15, True, DEEP, first=True, line=1.35)
    notes(s, "【讲稿】小船还可以坐“大船电梯”升船机，快速通过大坝，特别神奇！\n"
             "【提示】“电梯”二字读得轻快、带一点惊喜的语气，脸上要有笑意。")
    page_no(s, n, fx=7.05)


def slide_ship(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    pic_cover(s, os.path.join(ASSETS, "ship.png"), 0, 0, W, 4.5)
    rect(s, 0, 4.44, W, 0.06, fill=GOLD)
    chip(s, 0.85, 4.72, "第三部分 · 我看见了什么")
    _, tf = textbox(s, 0.85, 5.16, 7.6, 0.7)
    para(tf, "巨大的货轮，从我眼前平稳驶过", 26, True, DEEP, first=True, line=1.15)
    _, tf = textbox(s, 0.85, 5.92, 7.7, 0.9)
    para(tf, "站在观景台上，我亲眼看见巨大的货轮平稳驶过江面。那么大的船，"
             "在长江上像一片叶子一样轻。", 15, False, INK_SOFT, first=True, line=1.5)
    stats = [("万吨级", "船队可过闸"), ("五级", "双线船闸"), ("40 分钟", "升船机过坝")]
    for i, (k, v) in enumerate(stats):
        x = 9.35 + i * 1.28
        rect(s, x, 5.16, 0.03, 1.5, fill=RGBColor(0xE1, 0xEB, 0xF0))
        _, tf = textbox(s, x + 0.14, 5.22, 1.15, 0.5)
        para(tf, k, 16, True, DEEP, first=True, line=1.1)
        _, tf = textbox(s, x + 0.14, 5.72, 1.12, 0.8)
        para(tf, v, 10.5, False, INK_SOFT, first=True, line=1.3)
    notes(s, "【讲稿】站在观景台上，我亲眼看见巨大的货轮平稳驶过江面。\n"
             "【提示】“亲眼看见”要读重，稍作停顿，抬头看向远处，制造画面感。")
    page_no(s, n)


def slide_builders(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(0x1A, 0x16, 0x22))
    pic_cover(s, os.path.join(ASSETS, "builders.png"), 0, 0, W, H)
    rect(s, 0, 0, 6.4, H, fill=RGBColor(0x14, 0x12, 0x1C), transparency=0.15)
    chip(s, 0.85, 0.66, "心里的震撼", color=RGBColor(0xF2, 0xC3, 0x7A), fill=RGBColor(0x2A, 0x24, 0x1C))
    _, tf = textbox(s, 0.85, 1.18, 5.7, 1.6)
    para(tf, "这么宏大的工程，\n是一点点建成的", 32, True, WHITE, first=True, line=1.3)
    rect(s, 0.87, 2.64, 1.05, 0.055, fill=GOLD)
    _, tf = textbox(s, 0.85, 2.9, 5.4, 2.5)
    para(tf, "很难想象，这么宏大的工程，是许许多多建设者一点点建成的。", 16, False,
         RGBColor(0xE4, 0xE0, 0xD6), first=True, line=1.6)
    para(tf, "十几年、成千上万的工人和工程师，在江边风吹日晒。"
             "每一方混凝土背后，都是智慧与汗水。", 15, False, RGBColor(0xBD, 0xBD, 0xBC),
         line=1.6, space_before=10)
    _, tf = textbox(s, 0.85, 5.62, 5.4, 1.0)
    para(tf, "看着眼前壮阔的景色，我心里特别震撼，也特别骄傲。", 15, True,
         RGBColor(0xF2, 0xC3, 0x7A), first=True, line=1.5)
    notes(s, "【讲稿】很难想象，这么宏大的工程，是许许多多建设者一点点建成的。看着眼前壮阔的"
             "景色，我心里特别震撼，也特别骄傲，这是中国人用智慧和汗水创造出来的奇迹。\n"
             "【提示】这一页语速放慢，“一点点”“智慧与汗水”读得认真、诚恳。")
    page_no(s, n)


def slide_future(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    pic_cover(s, os.path.join(ASSETS, "future.png"), 6.3, 0, 7.03, H)
    rect(s, 6.28, 0, 0.06, H, fill=GOLD)
    chip(s, 0.85, 0.66, "第四部分 · 少年强则国强")
    _, tf = textbox(s, 0.85, 1.12, 5.2, 1.5)
    para(tf, "少年强，\n则国强", 36, True, DEEP, first=True, line=1.24)
    rect(s, 0.87, 2.72, 1.05, 0.055, fill=GOLD)
    _, tf = textbox(s, 0.85, 2.98, 5.1, 1.5)
    para(tf, "这次参观三峡大坝，我不仅看见了长江的大好风光，更读懂了“大国重器”这四个字的含义。",
         14.5, False, INK, first=True, line=1.5)
    para(tf, "它守护着长江，造福着全国人民。我深深感受到祖国工程科技的强大。",
         14.5, False, INK, line=1.5, space_before=6)
    rect(s, 0.85, 4.66, 5.1, 1.2, fill=RIVER_L, radius=0.07)
    _, tf = textbox(s, 1.08, 4.82, 4.7, 0.9)
    para(tf, "作为一名小学生，我们要好好学习知识，长大以后，也努力建设我们伟大的祖国！",
         14, True, DEEP, first=True, line=1.5)
    notes(s, "【讲稿】这次参观三峡大坝，我不仅看见了长江的大好风光，更读懂了“大国重器”这四个"
             "字的含义。它守护着长江，造福着全国人民。少年强则国强。作为一名小学生，我们要好好"
             "学习知识，长大以后，也努力建设我们伟大的祖国！\n"
             "【提示】最后一句是全篇的高潮，抬头、提气、放慢，一字一顿。")
    page_no(s, n)


def slide_end(prs, cover):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    pic_cover(s, cover, 0, 0, W, H)
    _, tf = textbox(s, 0.9, 2.5, 8.0, 0.6)
    para(tf, "我的旅行见闻播报完毕", 22, False, RGBColor(0xF2, 0xD2, 0x9A), first=True)
    _, tf = textbox(s, 0.88, 3.0, 8.0, 1.2)
    para(tf, "谢 谢 大 家 ！", 56, True, WHITE, first=True, line=1.1)
    rect(s, 0.92, 4.34, 1.4, 0.06, fill=GOLD)
    _, tf = textbox(s, 0.9, 4.62, 7.0, 0.6)
    para(tf, "愿汝亦能亲眼看看这条大江。", 16, False, RGBColor(0xD9, 0xE6, 0xEB), first=True)
    notes(s, "【结尾】我的旅行见闻播报完毕，谢谢大家！\n"
             "【提示】说完“谢谢大家”后鞠躬 1 秒，再抬头微笑；不要马上转身跑下台。")
    return s


def slide_reading(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s, RGBColor(0xF2, 0xF7, 0xF9))
    chip(s, 0.85, 0.58, "附页 · 给家长")
    _, tf = textbox(s, 0.85, 1.04, 10.5, 0.8)
    para(tf, "朗读提示：停顿与重音", 34, True, DEEP, first=True, line=1.05)
    rect(s, 0.87, 1.82, 1.05, 0.05, fill=GOLD)

    cols = [
        ("语速", ["正常朗读约 220 字/分钟", "全文约 650 字 ≈ 2 分 50 秒", "上台可放慢到 200 字/分钟"]),
        ("停顿", ["段与段之间：停 1.5 秒", "句中并列处：停半秒", "念完诗句：停 1.5 秒"]),
        ("重音", ["世界上最大 / 大国重器", "稳稳拦住 / 千千万万", "亲眼看见 / 智慧与汗水"]),
    ]
    for i, (h, lines) in enumerate(cols):
        x = 0.85 + i * 3.98
        rect(s, x, 2.18, 3.72, 2.12, fill=WHITE, line=RGBColor(0xE1, 0xEB, 0xF0), radius=0.06)
        rect(s, x, 2.18, 0.08, 2.12, fill=[RIVER, GOLD, RGBColor(0x3F, 0x8A, 0x6E)][i])
        _, tf = textbox(s, x + 0.3, 2.34, 3.2, 0.45)
        para(tf, h, 19, True, DEEP, first=True)
        _, tf = textbox(s, x + 0.3, 2.84, 3.2, 1.3)
        for k, t in enumerate(lines):
            para(tf, "· " + t, 12, False, INK_SOFT, first=(k == 0), line=1.5)

    _, tf = textbox(s, 0.85, 4.5, 11.6, 0.4)
    para(tf, "段落节奏表（共 5 段，约 2 分 55 秒）", 13, True, DEEP, first=True)
    rows = [
        ("段落", "内容", "字数", "用时", "语气"),
        ("开场", "问好 + 点题", "约 50", "15 秒", "清亮、有精神"),
        ("位置", "宜昌 · 长江 · 大国重器", "约 110", "30 秒", "平稳、介绍感"),
        ("三大本领", "防洪 / 发电 / 通航", "约 250", "65 秒", "条理清楚，逐项加重"),
        ("感受", "震撼 · 骄傲 · 少年强", "约 200", "50 秒", "放慢、真诚、上扬"),
        ("结尾", "致谢", "约 40", "15 秒", "响亮、鞠躬"),
    ]
    tbl_shape = s.shapes.add_table(len(rows), 5, Inches(0.85), Inches(4.88),
                                   Inches(11.6), Inches(1.75))
    tbl = tbl_shape.table
    widths = [1.35, 3.6, 1.5, 1.35, 3.8]
    for i, wd in enumerate(widths):
        tbl.columns[i].width = Inches(wd)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(0.29)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.text = ""
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.01)
            cell.margin_bottom = Inches(0.01)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = DEEP if r == 0 else (WHITE if r % 2 else RGBColor(0xF4, 0xF9, 0xFA))
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = val
            set_font(run, FONT, 10.5, r == 0, WHITE if r == 0 else INK)
    notes(s, "给家长：\n1. 先让孩子按正常语速完整读一遍，掐表；若超过 3 分 15 秒，删减“感受”段的修饰句。\n"
             "2. 标记法：在稿件上用“/”标半秒停顿，“//”标 1.5 秒停顿；重音字下加着重号。\n"
             "3. 练习顺序：读顺 → 加重音 → 加停顿 → 加动作与眼神 → 完整彩排两遍。")
    page_no(s, n)


def slide_script(prs, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg(s)
    chip(s, 0.85, 0.58, "附页 · 逐字稿")
    _, tf = textbox(s, 0.85, 1.04, 8.0, 0.8)
    para(tf, "讲稿全文（标注停顿与重音）", 30, True, DEEP, first=True, line=1.05)
    rect(s, 0.87, 1.76, 1.05, 0.05, fill=GOLD)

    left = [
        ("尊敬的老师，亲爱的同学们：//", False),
        ("大家好！今天，我想跟大家分享我的旅行见闻——举世闻名的【三峡大坝】。//", False),
        ("三峡大坝坐落在【湖北宜昌】的长江上，是【世界上最大】的水利枢纽工程，"
         "也是咱们国家了不起的【大国重器】。/ 站在坛子岭观景台远远望去，大坝就像一条巨大的"
         "混凝土巨龙，横卧在奔腾的长江之上，特别雄伟壮观！上游江面宽阔平静，就是诗里写的"
         "【“高峡出平湖”】。//", False),
        ("导游叔叔告诉我们，三峡大坝有三大本领。//", False),
        ("第一个本领是【防洪】。以前长江洪水容易淹没两岸的家园，有了三峡大坝，洪水被"
         "【稳稳拦住】，保护了【千千万万】老百姓的安全。/", False),
        ("第二个本领是【发电】。滚滚长江水流过大坝，就能转化成清洁的电能，点亮全国各地"
         "千家万户的灯光。/", False),
        ("第三个本领是帮助大船【通航】。这里有双线五级船闸，大船就像爬楼梯一样，一级一级"
         "翻过巨大的坝体；小船还可以坐“大船电梯”升船机，快速通过大坝，特别神奇！//", False),
    ]
    right = [
        ("站在观景台上，我【亲眼看见】巨大的货轮平稳驶过江面。/ 很难想象，这么宏大的工程，"
         "是许许多多建设者【一点点】建成的。看着眼前壮阔的景色，我心里特别震撼，也特别骄傲，"
         "这是中国人用【智慧和汗水】创造出来的奇迹。//", False),
        ("这次参观三峡大坝，我不仅看见了长江的大好风光，更读懂了【“大国重器”】这四个字的含义。"
         "它守护着长江，造福着全国人民。我深深感受到祖国工程科技的强大。//", False),
        ("【少年强则国强】。作为一名小学生，我们要好好学习知识，长大以后，也努力建设我们"
         "伟大的祖国！//", False),
        ("我的旅行见闻播报完毕，谢谢大家！", False),
    ]

    def render(lines, x, y, w, h):
        _, tf = textbox(s, x, y, w, h)
        tf.word_wrap = True
        first = True
        for text, _ in lines:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.line_spacing = 1.42
            p.space_after = Pt(5)
            # 用【】标记处加粗
            parts = text.replace("【", "\x01").replace("】", "\x02").split("\x01")
            for i, seg in enumerate(parts):
                if i == 0:
                    if seg:
                        r = p.add_run()
                        r.text = seg
                        set_font(r, FONT, 11, False, INK)
                    continue
                bold_part, _, rest = seg.partition("\x02")
                r = p.add_run()
                r.text = bold_part
                set_font(r, FONT, 11, True, WARM)
                if rest:
                    r = p.add_run()
                    r.text = rest
                    set_font(r, FONT, 11, False, INK)

    render(left, 0.85, 2.28, 5.7, 4.2)
    render(right, 6.85, 2.28, 5.7, 4.2)
    rect(s, 6.72, 2.28, 0.02, 4.1, fill=RGBColor(0xE1, 0xEB, 0xF0))
    _, tf = textbox(s, 0.85, 1.88, 11.6, 0.4)
    para(tf, "符号说明：/  短暂停顿（约 0.5 秒）　　//  较长停顿（约 1.5 秒）　　【】 重音或放慢",
         10.5, False, RGBColor(0x8B, 0xA1, 0xAF), first=True)
    notes(s, "此页供打印使用。建议打印 A4 横版，字号已控制在可读范围；如孩子视力较弱，"
             "可只打印左半部分，分两张。")
    page_no(s, n)


# ----------------------------------------------------------------- 主流程
def main():
    cover = build_cover("cover_bg.png", flat=0)
    cover_dark = build_cover("cover_dark.png", flat=175)
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)

    slide_cover(prs, cover)
    slide_agenda(prs, 2)
    slide_map(prs, 3)
    slide_hero(prs, 4)
    slide_reservoir(prs, 5)
    slide_three(prs, 6)
    slide_flood(prs, 7)
    slide_power(prs, 8)
    slide_lock(prs, 9)
    slide_lift(prs, 10)
    slide_ship(prs, 11)
    slide_builders(prs, 12)
    slide_future(prs, 13)
    slide_end(prs, cover_dark)
    slide_reading(prs, 15)
    slide_script(prs, 16)

    out = os.path.join(HERE, "三峡大坝·旅行见闻播报.pptx")
    prs.save(out)
    print("saved:", out)


if __name__ == "__main__":
    main()
