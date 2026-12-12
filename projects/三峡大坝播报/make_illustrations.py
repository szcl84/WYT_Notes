# -*- coding: utf-8 -*-
"""生成三峡大坝播报 PPT 所需的原创插画（全部由程序绘制，无第三方素材）。"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"

_cache = {}


def F(size, bold=True):
    key = (size, bold)
    if key not in _cache:
        try:
            _cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, int(size))
        except Exception:
            _cache[key] = ImageFont.load_default()
    return _cache[key]


def rgba(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def vgrad(size, top, bottom):
    w, h = size
    h = max(int(h), 2)
    strip = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(strip)
    for y in range(h):
        t = y / (h - 1)
        d.point((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    return strip.resize((int(w), h), Image.BILINEAR)


def mountains(img, w, base_y, height, color, seed, roughness=1.0, sharp=0.55):
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(seed)
    freqs = [(1, 0.45), (2.3, 0.26), (3.7, 0.14), (6.1, 0.08), (9.3, 0.04)]
    phases = [rnd.uniform(0, 2 * math.pi) for _ in freqs]
    pts = []
    for x in range(0, w + 6, 3):
        t = x / w
        acc = 0.0
        for (f, a), p in zip(freqs, phases):
            acc += a * math.sin(2 * math.pi * f * t * roughness + p)
        y = base_y - height * (sharp + (1 - sharp) * acc)
        pts.append((x, y))
    d.polygon(pts + [(w, base_y + 600), (-6, base_y + 600)], fill=color)


def water(img, w, h, y0, c1, c2, seed=1):
    y0 = int(y0)
    img.paste(vgrad((w, h - y0), c1, c2), (0, y0))
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rnd = random.Random(seed)
    for _ in range(220):
        y = rnd.randint(y0, h - 2)
        depth = (y - y0) / max(1, (h - y0))
        ln = rnd.randint(20, 160) * (0.4 + depth)
        x = rnd.randint(-100, w)
        a = int(rnd.randint(18, 60) * (1 - 0.5 * depth))
        d.rounded_rectangle([x, y, x + ln, y + max(2, int(1 + 3 * depth))],
                            radius=3, fill=(255, 255, 255, a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), (0, 0))


def glow(img, cx, cy, r, color, alpha=110):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    steps = 26
    for i in range(steps, 0, -1):
        rr = r * i / steps
        a = int(alpha * (1 - i / steps) ** 1.5 + 2)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (a,))
    ov = ov.filter(ImageFilter.GaussianBlur(r * 0.05 + 3))
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), (0, 0))


def clouds(img, items, color=(255, 255, 255), alpha=150):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for cx, cy, s in items:
        for dx, dy, rw, rh in [(0, 0, 1.0, 0.42), (-0.62, 0.12, 0.6, 0.3),
                               (0.66, 0.14, 0.66, 0.32), (0.2, -0.24, 0.55, 0.34),
                               (-0.28, -0.18, 0.5, 0.3)]:
            d.ellipse([cx + dx * s - rw * s, cy + dy * s - rh * s,
                       cx + dx * s + rw * s, cy + dy * s + rh * s],
                      fill=color + (alpha,))
    ov = ov.filter(ImageFilter.GaussianBlur(4))
    img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"), (0, 0))


def label(d, xy, text, size=34, fill=(255, 255, 255), anchor="mm", bold=True, shadow=True):
    if shadow:
        d.text((xy[0] + 2, xy[1] + 2), text, font=F(size, bold), fill=(0, 0, 0, 90), anchor=anchor)
    d.text(xy, text, font=F(size, bold), fill=fill, anchor=anchor)


def bird(d, x, y, s=1.0, color=(60, 70, 80, 200)):
    d.arc([x - 14 * s, y - 8 * s, x, y + 8 * s], 200, 340, fill=color, width=max(1, int(2 * s)))
    d.arc([x, y - 8 * s, x + 14 * s, y + 8 * s], 200, 340, fill=color, width=max(1, int(2 * s)))


def arrow(d, p0, p1, color, width=7, head=34):
    d.line([p0, p1], fill=color, width=width)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    px, py = -uy, ux
    bx, by = p1[0] - ux * head, p1[1] - uy * head
    d.polygon([p1, (bx + px * head * 0.58, by + py * head * 0.58),
               (bx - px * head * 0.58, by - py * head * 0.58)], fill=color)


def dam(img, cx, top_y, width, height, water_y, spill=True, tower_right=True):
    d = ImageDraw.Draw(img, "RGBA")
    x0, x1 = cx - width / 2, cx + width / 2
    body = rgba("#E8EDF1")
    shade = rgba("#C3CBD3")
    dark = rgba("#9AA6B1")
    inset = width * 0.035
    d.polygon([(x0 + inset, top_y), (x1 - inset, top_y),
               (x1, top_y + height), (x0, top_y + height)], fill=body)
    d.polygon([(x0 + width * 0.62, top_y), (x1 - inset, top_y),
               (x1, top_y + height), (x0 + width * 0.72, top_y + height)], fill=shade)
    d.rectangle([x0 + inset, top_y - height * 0.09, x1 - inset, top_y], fill=rgba("#F2F5F7"))
    d.rectangle([x0 + inset, top_y - height * 0.02, x1 - inset, top_y], fill=rgba("#8FA0AE"))
    for i in range(1, 26):
        x = x0 + inset + (x1 - x0 - 2 * inset) * i / 26
        d.line([(x, top_y), (x, top_y + height)], fill=rgba("#CDD5DB", 150), width=2)
    if spill:
        gate_top = top_y + height * 0.26
        gate_bot = top_y + height * 0.52
        gx0, gx1 = x0 + width * 0.16, x1 - width * 0.26
        n = 9
        d.rectangle([gx0, gate_top, gx1, gate_bot], fill=dark)
        gw = (gx1 - gx0) / n
        for i in range(n):
            gx = gx0 + i * gw
            d.rectangle([gx + 5, gate_top + 4, gx + gw - 5, gate_bot - 4], fill=rgba("#6E7C89"))
            d.rectangle([gx + gw * 0.42, gate_top + 4, gx + gw * 0.58, gate_bot - 4],
                        fill=rgba("#57636E"))
        foam = water_y + height * 0.02
        for i in range(n):
            gx = gx0 + i * gw + gw * 0.5
            d.polygon([(gx - gw * 0.24, gate_bot), (gx + gw * 0.24, gate_bot),
                       (gx + gw * 0.40, foam), (gx - gw * 0.40, foam)],
                      fill=(255, 255, 255, 214))
            d.polygon([(gx - gw * 0.10, gate_bot), (gx + gw * 0.06, gate_bot),
                       (gx + gw * 0.16, foam), (gx - gw * 0.22, foam)],
                      fill=(255, 255, 255, 120))
        for i in range(60):
            rnd = random.Random(i * 7 + 3)
            px = gx0 + (gx1 - gx0) * rnd.random()
            py = foam + height * 0.10 * rnd.random()
            r = rnd.randint(12, 40)
            d.ellipse([px - r, py - r * 0.62, px + r, py + r * 0.62],
                      fill=(255, 255, 255, rnd.randint(45, 105)))
    if tower_right:
        tw = width * 0.07
        tx = cx + width * 0.30
        d.rectangle([tx, top_y - height * 0.62, tx + tw, top_y + height * 0.55], fill=rgba("#D3DAE1"))
        d.rectangle([tx, top_y - height * 0.62, tx + tw * 0.34, top_y + height * 0.55], fill=rgba("#EDF1F4"))
        d.rectangle([tx - tw * 0.1, top_y - height * 0.70, tx + tw * 1.1, top_y - height * 0.60],
                    fill=rgba("#B7C1CA"))
        for i in range(6):
            wy = top_y - height * 0.52 + i * height * 0.16
            d.rectangle([tx + tw * 0.12, wy, tx + tw * 0.88, wy + height * 0.05],
                        fill=rgba("#8DA0B0"))
    d.line([(x0, top_y + height), (x1, top_y + height)], fill=rgba("#8F9BA6"), width=4)


def scene_hero(w=1920, h=1080, railing=False, path="hero_dam.png"):
    img = vgrad((w, h), (176, 216, 236), (232, 246, 250))
    glow(img, w * 0.80, h * 0.14, int(h * 0.30), (255, 245, 205), 90)
    clouds(img, [(w * 0.16, h * 0.13, h * 0.11), (w * 0.46, h * 0.07, h * 0.09),
                 (w * 0.88, h * 0.20, h * 0.08)], alpha=140)
    mountains(img, w, h * 0.46, h * 0.17, (150, 178, 200, 210), 11, 1.3, 0.62)
    mountains(img, w, h * 0.47, h * 0.12, (110, 143, 172, 225), 23, 1.9, 0.6)
    mountains(img, w, h * 0.47, h * 0.075, (72, 112, 118, 235), 31, 2.6, 0.66)
    water(img, w, h, int(h * 0.46), (86, 152, 184), (24, 74, 104), seed=5)
    dam(img, w * 0.49, h * 0.255, w * 0.74, h * 0.215, h * 0.47)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(0, h), (0, h * 0.93), (w * 0.24, h * 0.90), (w * 0.30, h)], fill=(38, 78, 74))
    d.polygon([(w, h), (w, h * 0.90), (w * 0.78, h * 0.885), (w * 0.70, h)], fill=(44, 86, 80))
    for i in range(5):
        bird(d, w * (0.08 + 0.05 * i), h * (0.16 - 0.02 * i), 1.0 - 0.12 * i)
    if railing:
        deck_y = h * 0.905
        d.rectangle([0, deck_y, w, h], fill=(46, 66, 82))
        d.rectangle([0, deck_y, w, deck_y + h * 0.012], fill=(102, 124, 138))
        for i in range(0, 41):
            x = i * w / 40
            d.line([(x, deck_y), (x - w * 0.018, h)], fill=(38, 56, 72), width=2)
        rail_y = deck_y - h * 0.115
        d.rectangle([0, rail_y, w, rail_y + h * 0.012], fill=(36, 56, 72))
        d.rectangle([0, rail_y + h * 0.058, w, rail_y + h * 0.070], fill=(36, 56, 72))
        for x in range(-20, w + 40, int(w * 0.036)):
            d.rectangle([x, rail_y, x + int(w * 0.007), deck_y], fill=(36, 56, 72))
        for bx, s in ((w * 0.02, 1.5), (w * 0.985, 1.2)):
            d.rectangle([bx - 7 * s, deck_y - 150 * s, bx + 7 * s, deck_y], fill=(28, 44, 58))
            for dx, dy, r in ((-34, -118, 66), (28, -140, 74), (0, -186, 58), (-6, -80, 48)):
                d.ellipse([bx + dx * s - r * 0.62 * s, deck_y + dy * s - r * 0.80 * s,
                           bx + dx * s + r * 0.62 * s, deck_y + dy * s + r * 0.24 * s],
                          fill=(32, 70, 64))
    img.save(os.path.join(OUT, path), quality=95)


def scene_reservoir(w=1600, h=1000, path="reservoir.png"):
    img = vgrad((w, h), (168, 210, 232), (226, 244, 248))
    glow(img, w * 0.24, h * 0.16, int(h * 0.26), (255, 250, 224), 80)
    clouds(img, [(w * 0.62, h * 0.12, h * 0.10)], alpha=130)
    mountains(img, w, h * 0.50, h * 0.34, (158, 184, 202, 190), 7, 1.4, 0.6)
    mountains(img, w, h * 0.52, h * 0.26, (112, 146, 168, 215), 17, 2.2, 0.6)
    mountains(img, w, h * 0.54, h * 0.18, (62, 104, 108, 235), 29, 3.0, 0.66)
    water(img, w, h, int(h * 0.54), (128, 178, 200), (30, 92, 122), seed=9)
    d = ImageDraw.Draw(img, "RGBA")
    for x in [w * 0.18, w * 0.34, w * 0.55, w * 0.74]:
        for k in range(16):
            d.line([(x, h * (0.55 + k * 0.012)), (x + 30 * math.sin(k), h * (0.55 + k * 0.012))],
                   fill=(255, 255, 255, 34), width=3)
    d.polygon([(w * 0.60, h * 0.70), (w * 0.665, h * 0.70), (w * 0.655, h * 0.715),
               (w * 0.61, h * 0.715)], fill=(60, 72, 82, 235))
    d.line([(w * 0.632, h * 0.70), (w * 0.638, h * 0.655)], fill=(60, 72, 82, 235), width=3)
    for k in range(3):
        d.arc([w * 0.60 - k * 8, h * 0.715, w * 0.665 + k * 8, h * 0.735 + k * 4], 10, 170,
              fill=(255, 255, 255, 70), width=2)
    img.save(os.path.join(OUT, path), quality=95)


def scene_flood(w=1600, h=900, path="flood.png"):
    img = vgrad((w, h), (150, 176, 194), (208, 226, 234))
    clouds(img, [(w * 0.10, h * 0.10, h * 0.12), (w * 0.26, h * 0.06, h * 0.10)],
           color=(120, 134, 148), alpha=210)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(2)
    for _ in range(120):
        x = rnd.uniform(0, w * 0.34)
        y = rnd.uniform(h * 0.16, h * 0.44)
        d.line([(x, y), (x - 10, y + 26)], fill=(220, 236, 246, 110), width=2)
    d.rectangle([0, h * 0.44, w * 0.42, h], fill=(70, 124, 150, 255))
    for _ in range(60):
        x = rnd.uniform(0, w * 0.42)
        y = rnd.uniform(h * 0.45, h * 0.98)
        d.line([(x, y), (x + 40, y)], fill=(255, 255, 255, 45), width=2)
    for i in range(9):
        cx = w * 0.05 + i * w * 0.04
        d.arc([cx - 40, h * 0.40, cx + 40, h * 0.50], 190, 350, fill=(235, 247, 252, 170), width=5)
    x0, x1 = w * 0.44, w * 0.58
    d.polygon([(x0, h * 0.34), (x1 - 20, h * 0.34), (x1, h), (x0 + 40, h)], fill=(222, 228, 234, 255))
    d.polygon([(x1 - 20, h * 0.34), (x1, h), (x0 + w * 0.10, h), (x0 + w * 0.085, h * 0.34)],
              fill=(190, 199, 208, 255))
    d.polygon([(x0, h * 0.34), (x1 - 20, h * 0.34), (x1 - 20, h * 0.36), (x0, h * 0.36)],
              fill=(250, 252, 253, 255))
    d.rectangle([x1, h * 0.78, w, h], fill=(96, 160, 186, 255))
    for _ in range(40):
        x = rnd.uniform(x1, w)
        y = rnd.uniform(h * 0.80, h * 0.99)
        d.line([(x, y), (x + 46, y)], fill=(255, 255, 255, 55), width=2)
    d.rectangle([w * 0.66, h * 0.63, w * 0.76, h * 0.79], fill=(248, 244, 232, 255))
    d.polygon([(w * 0.655, h * 0.63), (w * 0.71, h * 0.56), (w * 0.765, h * 0.63)],
              fill=(214, 96, 84, 255))
    d.rectangle([w * 0.80, h * 0.55, w * 0.93, h * 0.78], fill=(240, 238, 230, 255))
    d.polygon([(w * 0.792, h * 0.55), (w * 0.865, h * 0.46), (w * 0.938, h * 0.55)],
              fill=(198, 86, 78, 255))
    for r in range(3):
        for c in range(6):
            d.rectangle([w * 0.81 + c * w * 0.019, h * 0.58 + r * h * 0.06,
                         w * 0.818 + c * w * 0.019, h * 0.62 + r * h * 0.06],
                        fill=(250, 214, 132, 255))
    d.rectangle([w * 0.60, h * 0.79, w, h * 0.87], fill=(116, 158, 108, 255))
    arrow(d, (w * 0.26, h * 0.30), (w * 0.415, h * 0.30), (255, 214, 120, 255), width=8, head=30)
    label(d, (w * 0.17, h * 0.22), "上游洪水", 40)
    label(d, (w * 0.51, h * 0.25), "大坝", 40)
    label(d, (w * 0.85, h * 0.36), "下游家园 · 安全", 38)
    img.save(os.path.join(OUT, path), quality=95)


def scene_power(w=1600, h=900, path="power.png"):
    img = vgrad((w, h), (24, 44, 66), (12, 24, 40))
    glow(img, w * 0.78, h * 0.30, int(h * 0.42), (40, 120, 160), 90)
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(8)
    for _ in range(150):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.55)
        r = rnd.choice([1, 1, 1, 2])
        d.ellipse([x, y, x + r, y + r], fill=(255, 255, 255, rnd.randint(70, 200)))
    x0, x1 = w * 0.10, w * 0.46
    d.polygon([(x0, h * 0.30), (x1 - 40, h * 0.30), (x1, h * 0.86), (x0 + 30, h * 0.86)],
              fill=(196, 208, 219, 255))
    d.polygon([(x1 - 40, h * 0.30), (x1, h * 0.86), (x0 + w * 0.26, h * 0.86),
               (x0 + w * 0.24, h * 0.30)], fill=(158, 172, 185, 255))
    d.rectangle([0, h * 0.34, x0 + 10, h * 0.86], fill=(52, 116, 158, 255))
    for _ in range(30):
        x, y = rnd.uniform(0, x0), rnd.uniform(h * 0.36, h * 0.84)
        d.line([(x, y), (x + 34, y)], fill=(255, 255, 255, 60), width=2)
    py = h * 0.62
    d.line([(x0 + w * 0.06, h * 0.42), (x0 + w * 0.06, py)], fill=(120, 190, 220, 255), width=26)
    d.line([(x0 + w * 0.06, py), (x0 + w * 0.18, py)], fill=(120, 190, 220, 255), width=26)
    tx, ty, tr = x0 + w * 0.205, py, 62
    d.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], outline=(255, 214, 120, 255), width=6)
    for k in range(6):
        a = math.pi * 2 * k / 6
        d.line([(tx, ty), (tx + math.cos(a) * (tr - 8), ty + math.sin(a) * (tr - 8))],
               fill=(255, 214, 120, 230), width=5)
    d.ellipse([tx - 14, ty - 14, tx + 14, ty + 14], fill=(255, 236, 170, 255))
    gx, gy = tx, h * 0.40
    d.rounded_rectangle([gx - 46, gy - 46, gx + 46, gy + 46], radius=12, fill=(255, 200, 92, 255))
    label(d, (gx, gy), "G", 46, fill=(60, 40, 10, 255), shadow=False)
    d.line([(tx, ty - tr), (gx, gy + 46)], fill=(200, 210, 220, 220), width=6)
    px = w * 0.60
    ex0, ey0 = gx + 52, gy
    ex1 = px - 46
    d.line([(ex0, ey0), (ex1, ey0)], fill=(255, 226, 140, 180), width=4)
    for k in range(4):
        cx = ex0 + (ex1 - ex0) * (k + 0.5) / 4
        d.arc([cx - 16, ey0 - 2, cx + 16, ey0 + 16], 0, 180, fill=(255, 226, 140, 180), width=4)
    for k in range(6):
        cx = ex0 + (ex1 - ex0) * k / 5
        d.ellipse([cx - 5, ey0 - 5, cx + 5, ey0 + 5], fill=(255, 240, 180, 230))
    d.line([(px, h * 0.30), (px, h * 0.86)], fill=(120, 140, 160, 255), width=8)
    d.line([(px, h * 0.30), (px - 40, h * 0.24)], fill=(120, 140, 160, 255), width=6)
    d.line([(px, h * 0.30), (px + 40, h * 0.24)], fill=(120, 140, 160, 255), width=6)
    d.line([(px - 40, h * 0.24), (px + 40, h * 0.24)], fill=(120, 140, 160, 255), width=6)
    d.line([(px - 34, h * 0.40), (px + 34, h * 0.40)], fill=(120, 140, 160, 255), width=6)
    d.line([(px + 34, h * 0.40), (px + 120, h * 0.60)], fill=(255, 226, 140, 130), width=3)
    d.line([(px + 34, h * 0.40), (px + 300, h * 0.66)], fill=(255, 226, 140, 100), width=3)
    rnd2 = random.Random(3)
    bx = px + 30
    while bx < w - 30:
        bw = rnd2.randint(40, 80)
        bh = rnd2.randint(60, 230)
        d.rectangle([bx, h - bh, bx + bw, h], fill=(18, 34, 52, 255))
        for r in range(3, bh - 10, 26):
            for c in range(8, bw - 10, 22):
                if rnd2.random() > 0.35:
                    d.rectangle([bx + c, h - r, bx + c + 10, h - r + 12],
                                fill=(255, 214, 120, rnd2.randint(150, 255)))
        bx += bw + rnd2.randint(12, 26)
    img.save(os.path.join(OUT, path), quality=95)


def scene_lock(w=1600, h=900, path="lock.png"):
    img = vgrad((w, h), (198, 226, 238), (232, 244, 247))
    clouds(img, [(w * 0.14, h * 0.10, h * 0.10), (w * 0.72, h * 0.08, h * 0.09)], alpha=120)
    d = ImageDraw.Draw(img, "RGBA")
    base = h * 0.86
    steps = 5
    cw = w * 0.135
    x_left = w * 0.12
    top_y = h * 0.30
    for i in range(steps):
        x = x_left + i * cw
        lvl = top_y + i * h * 0.10
        d.rectangle([x, lvl, x + cw, base], fill=(64, 132, 168, 255))
        for k in range(6):
            d.line([(x + 8, lvl + 16 + k * 14), (x + cw - 8, lvl + 16 + k * 14)],
                   fill=(255, 255, 255, 45), width=2)
        d.rectangle([x, lvl, x + cw * 0.09, base], fill=(214, 221, 228, 255))
        d.rectangle([x + cw * 0.91, lvl, x + cw, base], fill=(198, 206, 215, 255))
        d.rectangle([x + cw * 0.94, lvl - h * 0.05, x + cw * 1.02, lvl + h * 0.09],
                    fill=(120, 132, 145, 255))
    d.polygon([(w * 0.02, h * 0.16), (w * 0.115, h * 0.16), (w * 0.135, base), (w * 0.01, base)],
              fill=(226, 232, 238, 255))
    label(d, (w * 0.068, h * 0.12), "上游", 34, fill=(60, 80, 96, 255), shadow=False)
    sx = x_left + cw * 0.30
    sy = top_y + h * 0.10 - 24
    d.polygon([(sx, sy), (sx + cw * 0.36, sy), (sx + cw * 0.31, sy + 26), (sx + cw * 0.03, sy + 26)],
              fill=(238, 96, 88, 255))
    d.rectangle([sx + cw * 0.09, sy - 22, sx + cw * 0.21, sy], fill=(250, 250, 252, 255))
    arrow(d, (x_left + cw * 4.62, base - 26), (x_left + cw * 0.46, h * 0.255),
          (255, 190, 70, 235), width=8, head=42)
    img.save(os.path.join(OUT, path), quality=95)


def scene_lift(w=1080, h=1240, path="elevator.png"):
    img = vgrad((w, h), (196, 224, 238), (233, 245, 248))
    clouds(img, [(w * 0.16, h * 0.06, h * 0.05), (w * 0.62, h * 0.03, h * 0.04)], alpha=110)
    d = ImageDraw.Draw(img, "RGBA")
    tx0, tx1 = w * 0.10, w * 0.80
    # 塔身
    d.rectangle([tx0, h * 0.07, tx1, h], fill=(206, 215, 224))
    d.rectangle([tx0 + 34, h * 0.11, tx1 - 34, h], fill=(239, 243, 246))
    # 楼层横线
    for i in range(11):
        y = h * (0.14 + i * 0.075)
        d.line([(tx0 + 44, y), (tx1 - 44, y)], fill=(216, 224, 230), width=3)
    # 竖向导轨
    for x in (tx0 + 58, tx1 - 58):
        d.rectangle([x - 9, h * 0.11, x + 9, h], fill=(176, 188, 199))
    # 承船厢
    cy = h * 0.40
    c0, c1 = tx0 + 78, tx1 - 78
    d.rectangle([c0, cy, c1, cy + h * 0.185], fill=(150, 163, 176))
    d.rectangle([c0 + 16, cy + 18, c1 - 16, cy + h * 0.185 - 12], fill=(64, 142, 180))
    for k in range(4):
        d.line([(c0 + 22, cy + 30 + k * 14), (c1 - 22, cy + 30 + k * 14)],
               fill=(255, 255, 255, 45), width=2)
    # 船（承船厢之上）
    sw = (c1 - c0) * 0.62
    sx = (c0 + c1) / 2 - sw / 2
    d.polygon([(sx, cy + h * 0.142), (sx + sw, cy + h * 0.142),
               (sx + sw * 0.92, cy + h * 0.176), (sx + sw * 0.06, cy + h * 0.176)],
              fill=(232, 92, 84))
    d.rectangle([sx + sw * 0.30, cy + h * 0.104, sx + sw * 0.56, cy + h * 0.142],
                fill=(250, 250, 252))
    d.rectangle([sx + sw * 0.36, cy + h * 0.086, sx + sw * 0.50, cy + h * 0.104],
                fill=(118, 198, 158))
    # 上行箭头
    ax = w * 0.90
    arrow(d, (ax, h * 0.86), (ax, h * 0.12), (255, 190, 70, 235), width=10, head=46)
    # 底部水面
    d.rectangle([0, h * 0.93, w, h], fill=(72, 148, 186))
    for k in range(4):
        d.line([(18, h * 0.945 + k * 13), (w - 18, h * 0.945 + k * 13)],
               fill=(255, 255, 255, 46), width=3)
    img.save(os.path.join(OUT, path), quality=95)


def scene_ship(w=1600, h=900, path="ship.png"):
    img = vgrad((w, h), (170, 208, 230), (226, 243, 247))
    glow(img, w * 0.18, h * 0.16, int(h * 0.26), (255, 246, 210), 80)
    clouds(img, [(w * 0.55, h * 0.09, h * 0.09), (w * 0.86, h * 0.14, h * 0.08)], alpha=130)
    mountains(img, w, h * 0.46, h * 0.22, (150, 178, 198, 200), 41, 1.5, 0.6)
    mountains(img, w, h * 0.48, h * 0.15, (96, 132, 150, 225), 43, 2.4, 0.62)
    water(img, w, h, int(h * 0.48), (110, 168, 194), (26, 80, 110), seed=13)
    d = ImageDraw.Draw(img, "RGBA")
    hx, hy, hw = w * 0.14, h * 0.74, w * 0.56
    d.polygon([(hx, hy), (hx + hw, hy - h * 0.03), (hx + hw - h * 0.02, hy + h * 0.08),
               (hx + h * 0.03, hy + h * 0.08)], fill=(52, 66, 82, 255))
    d.polygon([(hx, hy), (hx + hw, hy - h * 0.03), (hx + hw, hy + 3), (hx, hy + h * 0.045)],
              fill=(196, 68, 62, 255))
    cols = [(226, 140, 66), (66, 140, 190), (110, 176, 120), (206, 96, 96), (232, 200, 96)]
    for r in range(3):
        for c in range(8):
            cw = hw * 0.085
            cx = hx + hw * 0.06 + c * cw
            cyy = hy - h * 0.048 - r * h * 0.056
            d.rectangle([cx, cyy, cx + cw * 0.92, cyy + h * 0.05], fill=cols[(r * 3 + c) % 5] + (255,))
            d.rectangle([cx, cyy, cx + cw * 0.92, cyy + h * 0.008], fill=(255, 255, 255, 45))
    d.rectangle([hx + hw * 0.80, hy - h * 0.17, hx + hw * 0.97, hy - h * 0.02],
                fill=(240, 243, 246, 255))
    for r in range(3):
        for c in range(3):
            d.rectangle([hx + hw * 0.82 + c * hw * 0.045, hy - h * 0.155 + r * h * 0.042,
                         hx + hw * 0.82 + c * hw * 0.045 + hw * 0.03,
                         hy - h * 0.155 + r * h * 0.042 + h * 0.026], fill=(96, 140, 168, 255))
    for k in range(10):
        d.arc([hx - 70 + k * 8, hy + h * 0.06 + k * 4, hx + 120 + k * 8, hy + h * 0.14 + k * 4],
              200, 340, fill=(255, 255, 255, 90), width=3)
    rnd = random.Random(21)
    for _ in range(22):
        px = hx + rnd.uniform(0, hw)
        py = hy + h * 0.10 + rnd.uniform(0, h * 0.06)
        d.ellipse([px, py, px + rnd.randint(8, 26), py + 5], fill=(255, 255, 255, 60))
    img.save(os.path.join(OUT, path), quality=95)


def scene_builders(w=1600, h=900, path="builders.png"):
    img = vgrad((w, h), (250, 190, 120), (44, 38, 58))
    glow(img, w * 0.70, h * 0.66, int(h * 0.30), (255, 222, 160), 170)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([w * 0.63, h * 0.50, w * 0.79, h * 0.74], fill=(255, 238, 190, 255))
    mountains(img, w, h * 0.78, h * 0.10, (96, 66, 74, 235), 55, 1.8, 0.7)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(w * 0.10, h * 0.62), (w * 0.62, h * 0.62), (w * 0.66, h * 0.80), (w * 0.06, h * 0.80)],
              fill=(38, 32, 48, 255))
    cx = w * 0.74
    d.line([(cx, h * 0.80), (cx, h * 0.34)], fill=(42, 36, 52, 255), width=10)
    d.line([(cx - w * 0.16, h * 0.36), (cx + w * 0.14, h * 0.36)], fill=(42, 36, 52, 255), width=8)
    d.line([(cx, h * 0.30), (cx, h * 0.40)], fill=(42, 36, 52, 255), width=6)
    d.line([(cx + w * 0.10, h * 0.36), (cx + w * 0.10, h * 0.50)], fill=(42, 36, 52, 255), width=3)
    d.rectangle([cx + w * 0.085, h * 0.50, cx + w * 0.115, h * 0.545], fill=(42, 36, 52, 255))
    d.rectangle([0, h * 0.80, w, h], fill=(26, 26, 40, 255))

    def worker(x, y, s=1.0):
        ink = (22, 22, 34, 255)
        d.ellipse([x - 12 * s, y - 92 * s, x + 12 * s, y - 68 * s], fill=ink)
        d.arc([x - 15 * s, y - 98 * s, x + 15 * s, y - 74 * s], 180, 360, fill=ink,
              width=max(2, int(5 * s)))
        d.line([(x, y - 66 * s), (x, y - 26 * s)], fill=ink, width=max(3, int(11 * s)))
        d.line([(x, y - 26 * s), (x - 12 * s, y)], fill=ink, width=max(2, int(8 * s)))
        d.line([(x, y - 26 * s), (x + 12 * s, y)], fill=ink, width=max(2, int(8 * s)))
        d.line([(x, y - 58 * s), (x - 16 * s, y - 40 * s)], fill=ink, width=max(2, int(7 * s)))
        d.line([(x, y - 58 * s), (x + 16 * s, y - 44 * s)], fill=ink, width=max(2, int(7 * s)))

    worker(w * 0.18, h * 0.82, 1.3)
    worker(w * 0.30, h * 0.84, 1.1)
    worker(w * 0.40, h * 0.83, 1.25)
    worker(w * 0.50, h * 0.85, 1.0)
    for i in range(5):
        bird(d, w * (0.14 + 0.07 * i), h * (0.20 + 0.03 * i), 1.1, (60, 40, 40, 190))
    img.save(os.path.join(OUT, path), quality=95)


def scene_future(w=1600, h=900, path="future.png"):
    img = vgrad((w, h), (30, 40, 70), (240, 180, 120))
    d = ImageDraw.Draw(img, "RGBA")
    rnd = random.Random(77)
    for _ in range(160):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h * 0.42)
        r = rnd.choice([1, 1, 2])
        d.ellipse([x, y, x + r, y + r], fill=(255, 255, 255, rnd.randint(60, 200)))
    glow(img, w * 0.50, h * 0.70, int(h * 0.30), (255, 214, 150), 190)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([w * 0.38, h * 0.55, w * 0.62, h * 0.85], fill=(255, 236, 186, 255))
    mountains(img, w, h * 0.86, h * 0.16, (52, 50, 70, 255), 91, 1.6, 0.6)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(0, h), (0, h * 0.86), (w, h * 0.86), (w, h)], fill=(30, 32, 52, 255))
    d.polygon([(w * 0.49, h * 0.86), (w * 0.53, h * 0.86), (w * 0.74, h), (w * 0.36, h)],
              fill=(78, 112, 150, 255))
    d.polygon([(w * 0.503, h * 0.86), (w * 0.523, h * 0.86), (w * 0.60, h), (w * 0.50, h)],
              fill=(255, 230, 186, 55))
    # 河面反光：中轴的一道柔和光带
    for k in range(16):
        t = k / 15
        yy = h * (0.868 + 0.128 * t)
        half = w * (0.004 + 0.045 * t)
        d.ellipse([w * 0.51 - half, yy - h * 0.012, w * 0.51 + half, yy + h * 0.012],
                  fill=(255, 226, 180, int(16 + 26 * t)))
    bx, by, s = w * 0.30, h * 0.87, 1.5
    ink = (24, 22, 36, 255)
    d.ellipse([bx - 13 * s, by - 120 * s, bx + 13 * s, by - 94 * s], fill=ink)
    d.line([(bx, by - 92 * s), (bx, by - 40 * s)], fill=ink, width=max(3, int(13 * s)))
    d.line([(bx, by - 40 * s), (bx - 15 * s, by)], fill=ink, width=max(2, int(9 * s)))
    d.line([(bx, by - 40 * s), (bx + 15 * s, by)], fill=ink, width=max(2, int(9 * s)))
    d.rectangle([bx - 30 * s, by - 86 * s, bx - 8 * s, by - 46 * s], fill=ink)
    d.line([(bx, by - 82 * s), (bx + 22 * s, by - 62 * s)], fill=ink, width=max(2, int(8 * s)))
    for _ in range(26):
        x, y = rnd.uniform(w * 0.12, w * 0.9), rnd.uniform(h * 0.30, h * 0.85)
        r = rnd.randint(2, 5)
        d.ellipse([x, y, x + r, y + r], fill=(255, 226, 170, rnd.randint(90, 200)))
    img.save(os.path.join(OUT, path), quality=95)


def scene_map(w=1600, h=900, path="map.png"):
    img = vgrad((w, h), (242, 247, 250), (224, 237, 245))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, w, 80):
        d.line([(x, 0), (x, h)], fill=(150, 180, 200, 32), width=1)
    for y in range(0, h, 80):
        d.line([(0, y), (w, y)], fill=(150, 180, 200, 32), width=1)
    pts = []
    for i in range(120):
        t = i / 119
        x = w * (0.06 + 0.86 * t)
        y = h * (0.74 - 0.28 * t + 0.09 * math.sin(t * 7.5) + 0.035 * math.sin(t * 17))
        pts.append((x, y))
    d.line(pts, fill=(88, 154, 192, 255), width=26, joint="curve")
    d.line(pts, fill=(146, 198, 224, 255), width=9, joint="curve")
    d.rectangle([w * 0.92, 0, w, h], fill=(120, 176, 204, 70))
    px, py = pts[92]
    d.ellipse([px - 36, py - 36, px + 36, py + 36], fill=(255, 120, 100, 55))
    d.ellipse([px - 18, py - 18, px + 18, py + 18], fill=(230, 80, 70, 255))
    d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 255, 255, 255))
    d.line([(px - 6, py - 16), (px - 96, py - 128)], fill=(120, 130, 145, 190), width=4)
    d.ellipse([px - 104, py - 136, px - 88, py - 120], fill=(120, 130, 145, 210))
    label(d, (px - 100, py - 168), "湖北 · 宜昌", 40, fill=(38, 52, 66, 255), anchor="mb", shadow=False)
    label(d, (px - 100, py - 118), "三峡大坝", 30, fill=(160, 74, 66, 255), anchor="mt", shadow=False)
    lx, ly = pts[24]
    label(d, (lx - 6, ly - 62), "长　江", 42, fill=(48, 96, 128, 255), anchor="mb", shadow=False)
    label(d, (w * 0.945, h * 0.30), "东海", 28, fill=(64, 110, 138, 255), shadow=False)
    d.polygon([(w * 0.94, h * 0.075), (w * 0.962, h * 0.155), (w * 0.94, h * 0.138)],
              fill=(60, 80, 96, 210))
    label(d, (w * 0.94, h * 0.045), "北", 26, fill=(60, 80, 96, 255), shadow=False)
    img.save(os.path.join(OUT, path), quality=95)


def icon(kind, size=420, color=(255, 255, 255)):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 420.0
    c = color + (255,)
    if kind == "shield":
        d.polygon([(210 * s, 26 * s), (358 * s, 92 * s), (358 * s, 214 * s),
                   (210 * s, 394 * s), (62 * s, 214 * s), (62 * s, 92 * s)], fill=c)
        for y in (176, 232, 288):
            d.arc([104 * s, y * s, 316 * s, (y + 86) * s], 200, 340,
                  fill=(0, 0, 0, 0), width=int(22 * s))
    elif kind == "bolt":
        d.polygon([(238 * s, 22 * s), (118 * s, 238 * s), (196 * s, 238 * s),
                   (166 * s, 398 * s), (302 * s, 174 * s), (216 * s, 174 * s)], fill=c)
    elif kind == "ship":
        d.polygon([(56 * s, 246 * s), (364 * s, 246 * s), (306 * s, 344 * s), (114 * s, 344 * s)], fill=c)
        d.rectangle([150 * s, 166 * s, 270 * s, 246 * s], fill=c)
        d.rectangle([196 * s, 104 * s, 232 * s, 166 * s], fill=c)
        for y in (366, 400):
            d.arc([40 * s, y * s, 208 * s, (y + 44) * s], 190, 350, fill=c, width=int(15 * s))
            d.arc([192 * s, y * s, 360 * s, (y + 44) * s], 190, 350, fill=c, width=int(15 * s))
    elif kind == "flag":
        d.line([(112 * s, 36 * s), (112 * s, 392 * s)], fill=c, width=int(22 * s))
        d.polygon([(124 * s, 52 * s), (356 * s, 112 * s), (124 * s, 178 * s)], fill=c)
    elif kind == "book":
        d.rounded_rectangle([46 * s, 86 * s, 374 * s, 352 * s], radius=int(26 * s), fill=c)
        d.rectangle([200 * s, 90 * s, 220 * s, 348 * s], fill=(0, 0, 0, 55))
    elif kind == "mic":
        d.rounded_rectangle([166 * s, 36 * s, 254 * s, 246 * s], radius=int(44 * s), fill=c)
        d.arc([108 * s, 138 * s, 312 * s, 330 * s], 0, 180, fill=c, width=int(22 * s))
        d.line([(210 * s, 300 * s), (210 * s, 382 * s)], fill=c, width=int(22 * s))
        d.line([(138 * s, 382 * s), (282 * s, 382 * s)], fill=c, width=int(22 * s))
    return img


def main():
    scene_hero(railing=False, path="hero_dam.png")
    scene_hero(railing=True, path="taiziling.png")
    scene_reservoir()
    scene_flood()
    scene_power()
    scene_lock()
    scene_lift()
    scene_ship()
    scene_builders()
    scene_future()
    scene_map()
    for k in ("shield", "bolt", "ship", "flag", "book", "mic"):
        icon(k).save(os.path.join(OUT, "icon_%s.png" % k))
    print("assets done")


if __name__ == "__main__":
    main()
