"""背景图管理。

规则：
1. 先找 assets/backgrounds/<key>.png|.jpg|.jpeg|.webp|.bmp；
2. 找不到就现场生成一张"程序画的"暗色景致（渐变天空 + 雾光 + 远山剪影），
   保证没图也不难看；
3. 按 key 缓存缩放后的结果，避免每帧重算。

key 由服务端给出（state.bg）：
    title                    标题 / 连接界面
    floor_1 … floor_5        楼层默认背景
    boss_malenia …           遭遇某个敌人或 Boss
    event_merchant …         某个道中事件
    final_phase_1 / 2        最终 Boss 的两个阶段
    victory / defeat         结局

想换成自己的图：把文件放到 assets/backgrounds/ 下，文件名与 key 一致即可，
例如 boss_malenia.jpg。建议不小于 1280×720。
（注意：官方美术作品的版权不属于你，请使用自己拍摄/绘制或获授权可用的素材。）
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from typing import Any

import pygame

EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def _lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def _scale(c: tuple[int, int, int], k: float) -> tuple[int, int, int]:
    return (max(0, min(255, int(c[0] * k))),
            max(0, min(255, int(c[1] * k))),
            max(0, min(255, int(c[2] * k))))


def _vgrad(w: int, h: int, top: tuple[int, int, int],
           bottom: tuple[int, int, int]) -> pygame.Surface:
    """竖直渐变：先画 1×h 的细条，再横向拉伸，省时且平滑。"""
    strip = pygame.Surface((1, max(2, h)))
    for y in range(strip.get_height()):
        strip.set_at((0, y), _lerp(top, bottom, y / max(1, strip.get_height() - 1)))
    return pygame.transform.smoothscale(strip, (max(1, w), strip.get_height()))


def _radial(radius: int, color: tuple[int, int, int], peak: int,
            power: float = 2.0, steps: int = 40) -> pygame.Surface:
    """圆形径向光晕：低分辨率逐点算 alpha，再放大，边缘自然柔和。"""
    radius = max(3, int(radius))
    s = pygame.Surface((steps * 2, steps * 2), pygame.SRCALPHA)
    for y in range(steps * 2):
        for x in range(steps * 2):
            d = math.hypot((x - steps) / steps, (y - steps) / steps)
            if d >= 1.0:
                continue
            a = int(peak * (1.0 - d) ** power)
            if a > 0:
                s.set_at((x, y), (color[0], color[1], color[2], min(255, a)))
    return pygame.transform.smoothscale(s, (radius * 2, radius * 2))


def _fog(w: int, h: int, color: tuple[int, int, int], peak: int) -> pygame.Surface:
    """横向雾带：竖向正弦分布 alpha，两端淡出。"""
    strip = pygame.Surface((1, max(2, h)), pygame.SRCALPHA)
    hh = strip.get_height()
    for y in range(hh):
        # 浮点下 sin(pi*52/52) 会略大于 π 而取到负值，负数开小数次方成复数，须夹住
        base = max(0.0, math.sin(math.pi * y / (hh - 1)))
        a = int(peak * base ** 1.7)
        strip.set_at((0, y), (color[0], color[1], color[2], max(0, min(255, a))))
    return pygame.transform.smoothscale(strip, (max(1, w), hh))


# 每个场景家族一套调色：sky=(天顶, 地平), glow=主光色, star=星密度
_FAMILIES: dict[str, dict[str, Any]] = {
    "title":   {"sky": ((24, 28, 48), (54, 46, 40)), "glow": (216, 178, 98), "star": 0.55},
    "floor":   {"sky": ((14, 18, 30), (40, 44, 58)), "glow": (140, 162, 204), "star": 0.50},
    "boss":    {"sky": ((32, 12, 20), (58, 26, 28)), "glow": (198, 74, 62), "star": 0.20},
    "event":   {"sky": ((26, 24, 30), (50, 44, 36)), "glow": (208, 158, 86), "star": 0.35},
    "final":   {"sky": ((7, 7, 15), (36, 24, 42)), "glow": (232, 198, 112), "star": 0.60},
    "victory": {"sky": ((44, 34, 18), (152, 118, 64)), "glow": (255, 226, 154), "star": 0.0},
    "defeat":  {"sky": ((26, 8, 12), (80, 20, 22)), "glow": (184, 52, 46), "star": 0.0},
}


class Backgrounds:
    """背景图仓库：加载 / 生成 / 缩放 / 缓存。"""

    def __init__(self, folder: str, size: tuple[int, int], max_cache: int = 10) -> None:
        self.folder = folder
        self.size = size
        self.max_cache = max_cache
        self._cache: dict[str, pygame.Surface] = {}
        self._order: list[str] = []
        self._blur_cache: dict[str, pygame.Surface] = {}
        self._blur_order: list[str] = []
        self._map: dict[str, str] = {}
        self._map_mtime: float | None = None
        self._vignette = self._make_vignette(size)

    # ------------------------------------------------------------ 对外
    def has_file(self, key: str) -> bool:
        return self._find_file(key) is not None

    def get(self, key: str) -> pygame.Surface:
        key = key or "title"
        if key in self._cache:
            return self._cache[key]
        surf = self._load(key)
        if surf is None:
            surf = self._procedural(key)
        self._cache[key] = surf
        self._order.append(key)
        while len(self._order) > self.max_cache:
            old = self._order.pop(0)
            self._cache.pop(old, None)
        return surf

    def draw(self, target: pygame.Surface, key: str, dim: int = 96) -> None:
        """把背景铺满窗口，压暗一层，保证前景文字可读，再叠渐晕。"""
        target.blit(self.get(key), (0, 0))
        if dim > 0:
            veil = pygame.Surface(self.size, pygame.SRCALPHA)
            veil.fill((8, 7, 11, dim))
            target.blit(veil, (0, 0))
        target.blit(self._vignette, (0, 0))

    def get_blurred(self, key: str) -> pygame.Surface:
        """轻度虚化并按亮度自适应压暗的整幅背景，供面板做磨砂玻璃底。

        亮场景（结局「胜利」）压得重，暗场景压得轻，这样任何场景下
        面板都能透出景致，而面板上的文字始终读得清。
        """
        key = key or "title"
        hit = self._blur_cache.get(key)
        if hit is not None:
            return hit
        src = self.get(key)
        w, h = self.size
        small = pygame.transform.smoothscale(src, (max(2, w // 14), max(2, h // 14)))
        r, g, b, _a = pygame.transform.average_color(small)
        lum = (r * 299 + g * 587 + b * 114) // 1000
        shade_alpha = max(70, min(200, 44 + int(lum * 1.05)))
        blurred = pygame.transform.smoothscale(small, (w, h))
        shade = pygame.Surface(self.size, pygame.SRCALPHA)
        shade.fill((9, 8, 12, shade_alpha))
        blurred.blit(shade, (0, 0))
        self._blur_cache[key] = blurred
        self._blur_order.append(key)
        while len(self._blur_order) > self.max_cache:
            self._blur_cache.pop(self._blur_order.pop(0), None)
        return blurred

    @staticmethod
    def family(key: str) -> str:
        """把场景 key 归到某个视觉家族，决定配色与构图。"""
        k = (key or "title").lower()
        for prefix in ("victory", "defeat", "final", "boss", "event", "floor"):
            if k.startswith(prefix):
                return prefix
        return "title"

    def describe(self) -> list[str]:
        if not os.path.isdir(self.folder):
            return []
        out = []
        for name in sorted(os.listdir(self.folder)):
            if os.path.splitext(name)[1].lower() in EXTENSIONS:
                out.append(name)
        return out

    # ------------------------------------------------------------ 内部
    def _ensure_map(self) -> None:
        """map.json 有变动就重读，并清掉旧缓存，让新图立刻生效。"""
        try:
            mtime = os.path.getmtime(os.path.join(self.folder, "map.json"))
        except OSError:
            mtime = None
        if mtime == self._map_mtime:
            return
        self._map_mtime = mtime
        self._map = {}
        if mtime is not None:
            try:
                with open(os.path.join(self.folder, "map.json"), "r", encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                data = {}
            if isinstance(data, dict):
                self._map = {str(k): str(v) for k, v in data.items()}
        self._cache.clear()
        self._order.clear()
        self._blur_cache.clear()
        self._blur_order.clear()

    def _find_file(self, key: str) -> str | None:
        if not os.path.isdir(self.folder):
            return None
        self._ensure_map()
        mapped = self._map.get(key)
        if mapped:
            path = os.path.join(self.folder, mapped)
            if os.path.isfile(path):
                return path
            for ext in EXTENSIONS:
                if os.path.isfile(path + ext):
                    return path + ext
        safe = "".join(ch for ch in key if ch.isalnum() or ch in "_-")
        if not safe:
            return None
        for ext in EXTENSIONS:
            path = os.path.join(self.folder, safe + ext)
            if os.path.isfile(path):
                return path
        # 宽容匹配：文件名里含 key 即采用（例如 boss_malenia_01.jpg）
        for name in sorted(os.listdir(self.folder)):
            stem, ext = os.path.splitext(name)
            if ext.lower() in EXTENSIONS and safe in stem:
                return os.path.join(self.folder, name)
        return None

    def _load(self, key: str) -> pygame.Surface | None:
        path = self._find_file(key)
        if path is None:
            return None
        try:
            img = pygame.image.load(path)
        except (pygame.error, OSError):
            return None
        try:
            img = img.convert()
        except pygame.error:
            pass
        return self._cover(img)

    def _cover(self, img: pygame.Surface) -> pygame.Surface:
        """等比缩放并居中裁切，铺满窗口（不拉伸变形）。"""
        w, h = self.size
        iw, ih = img.get_size()
        if iw <= 0 or ih <= 0:
            return pygame.Surface(self.size)
        ratio = max(w / iw, h / ih)
        nw, nh = int(iw * ratio + 0.5), int(ih * ratio + 0.5)
        scaled = pygame.transform.smoothscale(img, (nw, nh))
        out = pygame.Surface(self.size)
        out.blit(scaled, ((w - nw) // 2, (h - nh) // 2))
        return out

    def _make_vignette(self, size: tuple[int, int]) -> pygame.Surface:
        """四周压暗的渐晕，让中央更聚焦。"""
        w, h = size
        sw, sh = 64, 40
        small = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for y in range(sh):
            for x in range(sw):
                dx = (x - sw / 2) / (sw / 2)
                dy = (y - sh / 2) / (sh / 2)
                d = min(1.0, math.hypot(dx, dy) / 1.25)
                alpha = int(150 * (d ** 2.2))
                if alpha:
                    small.set_at((x, y), (0, 0, 0, alpha))
        return pygame.transform.smoothscale(small, size)

    # ------------------------------------------------------------ 程序化背景
    def _procedural(self, key: str) -> pygame.Surface:
        """按 key 生成独一无二的景致。

        全部由几何图形组成，不含任何既有作品素材；同一 key 每次结果一致。
        """
        w, h = self.size
        digest = hashlib.sha256(key.encode("utf-8")).digest()
        fam = self.family(key)
        spec = _FAMILIES[fam]

        def dv(i: int) -> float:
            return digest[i % len(digest)] / 255.0

        sky_top, sky_bottom = spec["sky"]
        glow: tuple[int, int, int] = spec["glow"]
        sky_top = _lerp(sky_top, glow, dv(0) * 0.10)
        sky_bottom = _lerp(sky_bottom, glow, dv(1) * 0.12)

        canvas = _vgrad(w, h, sky_top, sky_bottom)
        horizon = int(h * (0.58 + 0.07 * dv(4)))

        # 星
        if spec["star"] > 0.0:
            for i in range(int(170 * spec["star"])):
                x = int(dv(i * 3 + 8) * w)
                y = int(dv(i * 11 + 3) * h * 0.70)
                r = 2 if dv(i * 5 + 1) > 0.90 else 1
                bright = 148 + int(100 * dv(i * 7 + 3))
                pygame.draw.circle(canvas, (bright, bright, min(255, bright + 20)),
                                   (x, y), r)

        # 主光晕
        gx = int(w * (0.32 + 0.36 * dv(2)))
        gy = int(h * (0.50 + 0.16 * dv(3)))
        big_r = int(h * 0.85)
        canvas.blit(_radial(big_r, glow, 104, 2.4), (gx - big_r, gy - big_r))
        core_r = int(h * 0.28)
        canvas.blit(_radial(core_r, (255, 255, 255), 52, 3.0), (gx - core_r, gy - core_r))

        # 光柱：从光晕处向下散开
        if fam in ("title", "final", "victory", "event"):
            quarter = pygame.Surface((max(2, w // 4), max(2, h // 4)), pygame.SRCALPHA)
            origin = (gx / 4.0, gy / 4.0)
            reach = quarter.get_height() * 2.2
            rays = 8 + int(dv(9) * 7)
            for i in range(rays):
                ang = -1.30 + 2.60 * (i / max(1, rays - 1)) + (dv(11 + i) - 0.5) * 0.10
                half = 0.020 + dv(17 + i) * 0.045
                alpha = int(14 + 30 * dv(23 + i))
                pygame.draw.polygon(quarter, (*glow, alpha), (
                    origin,
                    (origin[0] + math.sin(ang - half) * reach,
                     origin[1] + math.cos(ang - half) * reach),
                    (origin[0] + math.sin(ang + half) * reach,
                     origin[1] + math.cos(ang + half) * reach),
                ))
            canvas.blit(pygame.transform.smoothscale(quarter, (w, h)), (0, 0))

        # 远山剪影，三层，越近越亮
        layers = 3 if fam in ("title", "floor", "event", "final") else 2
        step_px = max(4, w // 96)
        for layer in range(layers):
            amp = h * (0.105 - 0.022 * layer)
            phase = dv(5 + layer) * 6.283
            pts = [(0, h)]
            for x in range(0, w + step_px, step_px):
                t = x / max(1, w)
                wave = (math.sin(t * 7.5 + phase) * 0.50
                        + math.sin(t * 17.0 + phase * 1.7) * 0.30
                        + math.sin(t * 3.1 + phase * 0.6) * 0.20)
                pts.append((x, int(horizon + layer * h * 0.055 - wave * amp)))
            pts.append((w, h))
            pygame.draw.polygon(canvas, _scale(sky_bottom, 0.26 + 0.09 * layer), pts)

        # 地面渐变（不能是一片死黑）
        ground_top = horizon + int(h * 0.14)
        ground = _vgrad(w, max(2, h - ground_top),
                        _scale(sky_bottom, 0.50), _scale(sky_bottom, 0.16))
        canvas.blit(ground, (0, ground_top))
        hz_h = max(24, int(h * 0.16))
        canvas.blit(_fog(w, hz_h, glow, 54), (0, horizon - hz_h // 2))

        # 竞技场地面光环（Boss / 终局）
        if fam in ("boss", "final"):
            arena_w, arena_h = int(w * 0.80), int(h * 0.28)
            acx, acy = w // 2, ground_top + int(h * 0.13)
            ring = pygame.Surface((arena_w, arena_h), pygame.SRCALPHA)
            for i in range(7):
                alpha = 78 - i * 10
                if alpha <= 0:
                    continue
                inset = i * 3
                pygame.draw.ellipse(ring, (*glow, alpha),
                                    pygame.Rect(inset, inset, arena_w - inset * 2,
                                                arena_h - inset * 2), width=2)
            canvas.blit(ring, (acx - arena_w // 2, acy - arena_h // 2))

        # 废墟立柱（楼层 / 事件）
        if fam in ("floor", "event"):
            count = 3 + int(dv(6) * 4)
            for i in range(count):
                px = int(w * (0.07 + 0.86 * ((i + 0.5) / count)
                              + (dv(13 + i) - 0.5) * 0.10))
                pw = max(9, int(w * (0.013 + dv(19 + i) * 0.013)))
                top_y = horizon - int(h * (0.15 + dv(27 + i) * 0.24))
                pygame.draw.rect(canvas, _scale(sky_bottom, 0.28),
                                 (px - pw // 2, top_y, pw, h - top_y))
                pygame.draw.rect(canvas, _scale(glow, 0.26),
                                 (px - pw // 2, top_y, max(1, pw // 4), h - top_y))
                pygame.draw.rect(canvas, _scale(sky_bottom, 0.36),
                                 (px - pw, top_y - int(pw * 0.55), pw * 2, int(pw * 0.65)))

        # 灯火（事件）
        if fam == "event":
            for i in range(3):
                lx = int(w * (0.17 + 0.33 * i + (dv(21 + i) - 0.5) * 0.08))
                ly = int(h * (0.33 + dv(25 + i) * 0.13))
                lr = int(h * 0.17)
                canvas.blit(_radial(lr, (242, 192, 112), 78, 2.0), (lx - lr, ly - lr))

        # 雾
        fog_h = max(28, int(h * 0.32))
        canvas.blit(_fog(w, fog_h, glow, int(26 + 18 * dv(7))), (0, horizon - fog_h // 2))

        # 浮尘 / 飞烬
        warm = fam in ("boss", "defeat", "victory", "final")
        spark_big = _radial(9, glow, 96, 2.0)
        spark_small = _radial(7, (255, 244, 216), 90, 2.0)
        for i in range(34 if warm else 14):
            px = int(dv(i * 7 + 11) * w)
            py = int(dv(i * 13 + 5) * h * 0.92)
            sp = spark_big if i % 3 else spark_small
            canvas.blit(sp, (px - sp.get_width() // 2, py - sp.get_height() // 2))

        # 上下压暗，保证状态栏与按钮区读得清
        edge = max(26, h // 8)
        band = pygame.Surface((1, h), pygame.SRCALPHA)
        for y in range(h):
            if y < edge:
                a = int(96 * (1.0 - y / edge) ** 1.5)
            elif y > h - edge:
                a = int(100 * (1.0 - (h - y) / edge) ** 1.5)
            else:
                a = 0
            band.set_at((0, y), (6, 6, 10, max(0, min(255, a))))
        canvas.blit(pygame.transform.smoothscale(band, (w, h)), (0, 0))
        return canvas
