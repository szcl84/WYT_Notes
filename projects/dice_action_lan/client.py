"""客户端：pygame 界面 + 后台收包线程。

网络线程只负责把收到的 JSON 塞进 queue，pygame 主循环再从 queue 取——
这样界面永远不会被 socket 阻塞。

启动：python client.py
主机玩家也运行本文件，IP 填 127.0.0.1。
"""
from __future__ import annotations

import os
import math
import queue
import socket
import sys
import threading
import time
from typing import Any

import config
import protocol
import backgrounds

try:
    import pygame
except ImportError:
    raise SystemExit(
        "没有找到 pygame。请先安装：\n"
        "    python -m pip install pygame-ce\n"
        "（Python 3.13 及更早版本也可以用 pygame）"
    )


# ------------------------------------------------------------------ 字体
def pick_font_path() -> str | None:
    for path in config.FONT_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


_FONT_PATH = pick_font_path()
_font_cache: dict[tuple[int, bool], pygame.font.Font] = {}


def font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    if _FONT_PATH:
        f = pygame.font.Font(_FONT_PATH, size)
        f.set_bold(bold)
    else:
        f = pygame.font.SysFont(None, size, bold=bold)
    _font_cache[key] = f
    return f


def wrap_text(text: str, f: pygame.font.Font, max_w: int) -> list[str]:
    """按像素宽度折行。中文逐字断，英文尽量按词断。"""
    if not text:
        return [""]
    lines: list[str] = []
    cur = ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if f.size(trial)[0] <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = ch
    lines.append(cur)
    return lines


def draw_text(surf, text, f, color, x, y, max_w=None, line_gap=4, align="left") -> int:
    """绘制文本，返回占用高度。"""
    if max_w is None:
        img = f.render(text, True, color)
        rect = img.get_rect()
        if align == "center":
            rect.midtop = (x, y)
        elif align == "right":
            rect.topright = (x, y)
        else:
            rect.topleft = (x, y)
        surf.blit(img, rect)
        return rect.height
    total = 0
    for line in wrap_text(text, f, max_w):
        img = f.render(line, True, color)
        rect = img.get_rect()
        rect.topleft = (x, y + total)
        surf.blit(img, rect)
        total += rect.height + line_gap
    return total


# ------------------------------------------------------------------ 网络
class Net:
    def __init__(self) -> None:
        self.q: queue.Queue[dict[str, Any]] = queue.Queue()
        self.sock: socket.socket | None = None
        self.reader: threading.Thread | None = None
        self.connected = False

    def connect(self, host: str, port: int, timeout: float = 5.0) -> tuple[bool, str]:
        try:
            sock = socket.create_connection((host, port), timeout=timeout)
        except OSError as exc:
            return False, f"连接失败：{exc}"
        sock.settimeout(None)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock = sock
        self.connected = True
        self.reader = threading.Thread(target=self._recv_loop, daemon=True, name="net-recv")
        self.reader.start()
        return True, "已连接"

    def _recv_loop(self) -> None:
        assert self.sock is not None
        buf = protocol.LineBuffer()
        try:
            while True:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                for line in buf.feed(chunk):
                    try:
                        self.q.put(protocol.decode_line(line))
                    except protocol.ProtocolError as exc:
                        self.q.put({"type": "error", "message": f"收到无法解析的消息：{exc}"})
        except (OSError, protocol.ProtocolError):
            pass
        finally:
            self.connected = False
            self.q.put({"type": "__closed__"})

    def send(self, msg: dict[str, Any]) -> None:
        if self.sock is None or not self.connected:
            return
        try:
            protocol.send_msg(self.sock, msg)
        except OSError:
            self.connected = False

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        self.connected = False


# ------------------------------------------------------------------ 骰子动画
def hex_points(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    """正六边形顶点，用来画一颗「D20」的轮廓。"""
    pts = []
    for i in range(6):
        ang = math.pi / 6.0 + i * math.pi / 3.0
        pts.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang)))
    return pts


class DiceOverlay:
    """掷骰动画。

    服务端每次广播会带一批掷骰结果（dice.seq 递增），这里把它们排进队列，
    一颗一颗地转、停、显示点数——让玩家清楚看到"我掷出了几点"。
    """

    def __init__(self) -> None:
        self.queue: list[dict[str, Any]] = []
        self.cur: dict[str, Any] | None = None
        self.t0: float = 0.0
        self.last_seq: int = 0

    def reset(self) -> None:
        self.queue.clear()
        self.cur = None
        self.last_seq = 0

    def feed(self, dice: Any) -> None:
        if not isinstance(dice, dict):
            return
        try:
            seq = int(dice.get("seq") or 0)
        except (TypeError, ValueError):
            return
        if seq <= self.last_seq:
            return
        self.last_seq = seq
        rolls = dice.get("rolls")
        if isinstance(rolls, list):
            self.queue.extend(r for r in rolls if isinstance(r, dict))

    def _timing(self) -> tuple[float, float]:
        """队列里积压越多，单颗播得越快。"""
        n = len(self.queue)
        if n >= 3:
            return 0.16, 0.40
        if n >= 1:
            return 0.26, 0.50
        return 0.42, 0.66

    def update(self, now: float) -> None:
        while True:
            if self.cur is None:
                if not self.queue:
                    return
                self.cur = self.queue.pop(0)
                self.t0 = now
            spin, hold = self._timing()
            if now - self.t0 >= spin + hold:
                self.cur = None
                continue
            return

    def active(self) -> bool:
        return self.cur is not None

    def skip(self) -> None:
        self.queue.clear()
        self.cur = None

    def draw(self, surf: pygame.Surface, now: float) -> None:
        r = self.cur
        if r is None:
            return

        spin, hold = self._timing()
        elapsed = now - self.t0
        landed = elapsed >= spin
        roll = int(r.get("roll") or 0)
        if landed:
            value = roll
            k = min(1.0, (elapsed - spin) / max(hold, 1e-6))
            scale = 1.0 + 0.10 * max(0.0, 1.0 - k * 3.0)   # 落地弹一下
        else:
            value = int(elapsed * 24) % 20 + 1
            scale = 1.0

        ok = r.get("ok")
        if not landed:
            ring = config.COL_ACCENT
            num_color = config.COL_TEXT
        elif ok is True:
            ring = config.COL_OK
            num_color = config.COL_OK
        elif ok is False:
            ring = config.COL_BAD
            num_color = config.COL_BAD
        else:
            ring = config.COL_GOLD
            num_color = config.COL_GOLD

        # 背后压暗
        veil = pygame.Surface((config.WINDOW_W, config.WINDOW_H), pygame.SRCALPHA)
        veil.fill((8, 6, 11, 196))
        surf.blit(veil, (0, 0))

        # 实底面板，避免与背后的文字叠在一起
        panel_w, panel_h = 520, 462
        px = (config.WINDOW_W - panel_w) // 2
        py = (config.WINDOW_H - panel_h) // 2
        panel = pygame.Rect(px, py, panel_w, panel_h)
        shadow = panel.move(0, 6)
        pygame.draw.rect(surf, (10, 8, 13), shadow, border_radius=14)
        pygame.draw.rect(surf, (22, 19, 29), panel, border_radius=14)
        pygame.draw.rect(surf, (58, 52, 70), panel, width=1, border_radius=14)

        cx = config.WINDOW_W // 2
        cy = py + 200
        radius = 92 * scale

        # 六边形骰体
        pts = hex_points(cx, cy, radius)
        pygame.draw.polygon(surf, (30, 26, 38), pts)
        pygame.draw.polygon(surf, ring, pts, width=3)
        inner = hex_points(cx, cy, radius * 0.72)
        pygame.draw.polygon(surf, (44, 38, 54), inner)
        pygame.draw.polygon(surf, (70, 62, 84), inner, width=1)

        # 点数
        f_num = font(int(64 * (1.0 if landed else 0.92)), True)
        img = f_num.render(str(value), True, num_color)
        surf.blit(img, img.get_rect(center=(cx, cy - 2)))
        draw_text(surf, "D20", font(12), config.COL_DIM, cx, cy + int(radius * 0.52),
                  align="center")

        # 标题与判定线
        who = str(r.get("name") or "")
        kind = str(r.get("kind") or "")
        draw_text(surf, f"{who} · {kind}", font(24, True), config.COL_TEXT,
                  cx, py + 30, align="center")

        dc = r.get("dc")
        if dc is not None:
            draw_text(surf, f"需要 D20 ≥ {dc}", font(18), config.COL_DIM,
                      cx, cy + radius + 20, align="center")

        if landed:
            note = str(r.get("note") or "")
            if ok is True:
                verdict, vcolor = "成 功", config.COL_OK
            elif ok is False:
                verdict, vcolor = "失 败", config.COL_BAD
            else:
                verdict, vcolor = f"{roll} 点", config.COL_GOLD
            draw_text(surf, verdict, font(30, True), vcolor,
                      cx, cy + radius + 52, align="center")
            if note:
                draw_text(surf, note, font(15), config.COL_ACCENT,
                          cx, cy + radius + 96, align="center")

        draw_text(surf, "点击或按空格跳过", font(13), (120, 112, 104),
                  cx, py + panel_h - 26, align="center")


# ------------------------------------------------------------------ 控件
class Button:
    def __init__(self, rect: tuple[int, int, int, int], label: str,
                 kind: str = "normal", payload: Any = None) -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.kind = kind
        self.payload = payload

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)

    def draw(self, surf, enabled=True, selected=False, hover=False) -> None:
        if not enabled:
            bg, fg, border = (40, 36, 46), (110, 104, 96), (70, 64, 76)
        elif selected:
            bg, fg, border = (74, 60, 96), config.COL_GOLD, config.COL_GOLD
        elif hover:
            bg, fg, border = (64, 56, 76), config.COL_TEXT, config.COL_ACCENT
        else:
            bg, fg, border = config.COL_PANEL_2, config.COL_TEXT, config.COL_BORDER
        pygame.draw.rect(surf, bg, self.rect, border_radius=6)
        pygame.draw.rect(surf, border, self.rect, width=1, border_radius=6)
        f = font(17)
        img = f.render(self.label, True, fg)
        surf.blit(img, img.get_rect(center=self.rect.center))


class TextInput:
    def __init__(self, rect, label: str, value: str = "") -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.value = value
        self.focused = False
        self.cursor_t = 0.0

    def draw(self, surf) -> None:
        pygame.draw.rect(surf, config.COL_INPUT, self.rect, border_radius=5)
        pygame.draw.rect(surf, config.COL_GOLD if self.focused else config.COL_BORDER,
                         self.rect, width=1, border_radius=5)
        f = font(15)
        surf.blit(f.render(self.label, True, config.COL_DIM),
                  (self.rect.x + 10, self.rect.y - 20))
        tf = font(19)
        img = tf.render(self.value, True, config.COL_TEXT)
        surf.blit(img, (self.rect.x + 10, self.rect.centery - img.get_height() // 2))
        if self.focused and int(self.cursor_t * 2) % 2 == 0:
            cx = self.rect.x + 10 + img.get_width() + 2
            pygame.draw.line(surf, config.COL_TEXT, (cx, self.rect.y + 8),
                             (cx, self.rect.bottom - 8), 2)

    def handle_key(self, event) -> None:
        if not self.focused:
            return
        if event.key == pygame.K_BACKSPACE:
            self.value = self.value[:-1]
        elif event.key in (pygame.K_RETURN, pygame.K_TAB):
            pass
        else:
            ch = event.unicode
            if ch and ch.isprintable() and len(self.value) < 24:
                self.value += ch


# ------------------------------------------------------------------ 主程序
class App:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("way to be lord · 褪色者的合作远征")
        self.screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H))
        self.clock = pygame.time.Clock()
        self.net = Net()
        self.running = True

        self.screen_name = "connect"
        self.error_msg = ""
        self.error_until = 0.0

        self.in_name = TextInput((440, 300, 300, 40), "名字", "褪色者")
        self.in_ip = TextInput((440, 380, 300, 40), "服务器 IP", "127.0.0.1")
        self.in_port = TextInput((440, 460, 300, 40), "端口", str(config.PORT))
        self.focus = 0
        self.in_name.focused = True

        self.btn_connect = Button((440, 530, 300, 46), "连接服务器", "connect")

        self.classes: list[dict[str, Any]] = []
        self.state: dict[str, Any] | None = None
        self.selected_class: str = ""
        self.my_pid: int | None = None
        self.dice_anim = DiceOverlay()
        self.bg_key = "title"
        self._glass_cache: dict[tuple, pygame.Surface] = {}
        self.backgrounds = backgrounds.Backgrounds(
            config.BG_DIR, (config.WINDOW_W, config.WINDOW_H)
        )

    # ---------------- 网络消息
    def pump_net(self) -> None:
        while True:
            try:
                msg = self.net.q.get_nowait()
            except queue.Empty:
                break
            self.on_msg(msg)

    def on_msg(self, msg: dict[str, Any]) -> None:
        mtype = msg.get("type")
        if mtype == "hello":
            self.classes = msg.get("classes", [])
        elif mtype == "state":
            self.state = msg
            self.my_pid = msg.get("you", self.my_pid)
            self.bg_key = str(msg.get("bg") or "title")
            self.dice_anim.feed(msg.get("dice"))
            phase = msg.get("phase")
            if phase in ("playing", "victory", "defeat"):
                self.screen_name = "game"
            elif phase == "lobby" and self.screen_name != "game":
                self.screen_name = "lobby"
        elif mtype == "error":
            self.show_error(str(msg.get("message", "未知错误")))
        elif mtype == "__closed__":
            self.show_error("与服务器的连接已断开")
            self.screen_name = "connect"
            self.state = None

    def show_error(self, text: str) -> None:
        self.error_msg = text
        self.error_until = time.time() + 5.0
        print(f"[错误] {text}")

    # ---------------- 事件
    def handle_events(self) -> None:
        now = time.time()
        for ti in (self.in_name, self.in_ip, self.in_port):
            ti.cursor_t = now
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            # 骰子动画播放期间，任意点击/空格先用于跳过
            if self.dice_anim.active():
                if (event.type == pygame.MOUSEBUTTONDOWN
                        or (event.type == pygame.KEYDOWN
                            and event.key in (pygame.K_SPACE, pygame.K_RETURN,
                                              pygame.K_ESCAPE))):
                    self.dice_anim.skip()
                continue

            if self.screen_name == "connect":
                self.handle_connect_events(event)
            elif self.screen_name == "lobby":
                self.handle_lobby_events(event)
            else:
                self.handle_game_events(event)

    def handle_connect_events(self, event) -> None:
        inputs = [self.in_name, self.in_ip, self.in_port]
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, ti in enumerate(inputs):
                ti.focused = ti.rect.collidepoint(event.pos)
                if ti.focused:
                    self.focus = i
            if self.btn_connect.hit(event.pos):
                self.do_connect()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.focus = (self.focus + 1) % len(inputs)
                for i, ti in enumerate(inputs):
                    ti.focused = (i == self.focus)
            elif event.key == pygame.K_RETURN:
                self.do_connect()
            else:
                inputs[self.focus].handle_key(event)

    def do_connect(self) -> None:
        name = self.in_name.value.strip() or "褪色者"
        host = self.in_ip.value.strip() or "127.0.0.1"
        try:
            port = int(self.in_port.value.strip() or config.PORT)
        except ValueError:
            self.show_error("端口必须是数字")
            return
        ok, text = self.net.connect(host, port)
        if not ok:
            self.show_error(text)
            return
        self.dice_anim.reset()
        self.net.send({"type": "join", "name": name})
        self.screen_name = "lobby"

    def handle_lobby_events(self, event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for btn in self.class_buttons():
            if btn.hit(event.pos):
                self.selected_class = btn.payload
                self.net.send({"type": "choose", "class": self.selected_class})
                return
        if self.btn_ready().hit(event.pos) and self.selected_class:
            self.net.send({"type": "ready"})

    def handle_game_events(self, event) -> None:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for btn in self.action_buttons():
            if btn.hit(event.pos):
                self.net.send({"type": "action", "action": btn.kind,
                               "option": btn.payload})
                return

    # ---------------- 布局辅助
    def class_buttons(self) -> list[Button]:
        out: list[Button] = []
        x, y, w, h, gap = 60, 210, 320, 200, 24
        for i, c in enumerate(self.classes):
            rect = (x + (i % 3) * (w + gap), y + (i // 3) * (h + gap), w, h)
            out.append(Button(rect, c["name"], "class", c["id"]))
        return out

    def btn_ready(self) -> Button:
        return Button((config.WINDOW_W // 2 - 130, 520, 260, 48), "准备出发", "ready")

    def action_buttons(self) -> list[Button]:
        st = self.state or {}
        kind = st.get("prompt_kind", "none")
        x, y, w, h, gap = 348, 660, 220, 52, 16
        out: list[Button] = []
        if kind == "attack":
            out.append(Button((x, y, 260, h), "攻　击", "attack"))
        elif kind == "roll":
            out.append(Button((x, y, 260, h), "掷　骰", "roll"))
        elif kind == "choose":
            for i, opt in enumerate(st.get("scene", {}).get("options", []) or []):
                out.append(Button((x + i * (w + gap), y, w, h),
                                  f"{opt['key']} · {opt['label'][:14]}", "choose", opt["key"]))
        return out

    # ---------------- 绘制
    def draw(self) -> None:
        self.backgrounds.draw(self.screen, self.bg_key, config.BG_DIM)
        if self.screen_name == "connect":
            self.draw_connect()
        elif self.screen_name == "lobby":
            self.draw_lobby()
        else:
            self.draw_game()

        now = time.time()
        self.dice_anim.update(now)
        if self.dice_anim.active():
            self.dice_anim.draw(self.screen, now)

        self.draw_error()
        pygame.display.flip()

    def draw_error(self) -> None:
        if time.time() > self.error_until or not self.error_msg:
            return
        f = font(16)
        lines = wrap_text(self.error_msg, f, config.WINDOW_W - 120)
        h = len(lines) * (f.get_height() + 4) + 20
        rect = pygame.Rect(60, config.WINDOW_H - h - 20, config.WINDOW_W - 120, h)
        pygame.draw.rect(self.screen, (62, 26, 26), rect, border_radius=6)
        pygame.draw.rect(self.screen, config.COL_BAD, rect, width=1, border_radius=6)
        draw_text(self.screen, self.error_msg, f, (240, 200, 196), rect.x + 14, rect.y + 10, rect.w - 28)

    # ---- 连接界面
    def draw_connect(self) -> None:
        draw_text(self.screen, "way to be lord", font(46, True), config.COL_GOLD,
                  config.WINDOW_W // 2, 120, align="center")
        draw_text(self.screen, "褪色者的合作远征 · 局域网联机", font(19), config.COL_DIM,
                  config.WINDOW_W // 2, 182, align="center")
        draw_text(self.screen, "主机玩家先启动 server.py，这里 IP 填 127.0.0.1；其他电脑填主机的局域网 IP。",
                  font(15), config.COL_DIM, config.WINDOW_W // 2, 216, align="center")

        for ti in (self.in_name, self.in_ip, self.in_port):
            ti.draw(self.screen)
        self.btn_connect.draw(self.screen, hover=True)
        draw_text(self.screen, "Tab 切换输入框　·　Enter 直接连接", font(14), config.COL_DIM,
                  config.WINDOW_W // 2, 598, align="center")

    # ---- 大厅界面
    def draw_lobby(self) -> None:
        st = self.state or {}
        draw_text(self.screen, "选择你的出身", font(34, True), config.COL_GOLD, 60, 70)
        draw_text(self.screen, "初始护甲皆为 0，护甲要在冒险中争取。", font(16), config.COL_DIM, 60, 120)
        players = st.get("players", [])
        n_players = len(players)
        scale = st.get("party_scale") or {}
        enemy_hp = float(scale.get("enemy_hp", 1.0))
        player_hp = float(scale.get("player_hp", 1.0))
        draw_text(self.screen, f"已加入 {n_players} / 4 人", font(16), config.COL_ACCENT, 60, 150)
        mode = "单人模式（一人也能通关）" if n_players == 1 else f"{n_players} 人组队"
        draw_text(self.screen, f"{mode}　敌人血量 ×{enemy_hp:.2f}　自身血量 ×{player_hp:.2f}",
                  font(15), config.COL_DIM, 60, 178)

        mouse = pygame.mouse.get_pos()
        for btn, c in zip(self.class_buttons(), self.classes):
            sel = self.selected_class == c["id"]
            hover = btn.hit(mouse)
            self.glass(btn.rect, (52, 44, 64) if sel else config.COL_PANEL, 64, 8)
            pygame.draw.rect(self.screen, config.COL_GOLD if sel else config.COL_BORDER,
                             btn.rect, width=2 if sel else 1, border_radius=8)
            x, y = btn.rect.x + 18, btn.rect.y + 16
            draw_text(self.screen, c["name"], font(24, True),
                      config.COL_GOLD if sel or hover else config.COL_TEXT, x, y)
            y += 40
            eff_hp = max(1, int(round(c["hp"] * player_hp)))
            hp_text = (f"血量 {eff_hp}" if eff_hp != c["hp"]
                       else f"血量 {c['hp']}")
            y += draw_text(self.screen, f"{hp_text}　攻击 {c['attack']}　"
                                        f"灵巧 {c['dexterity']}　护甲 {c['armor']}",
                           font(15), config.COL_ARMOR, x, y, btn.rect.w - 36)
            y += 8
            draw_text(self.screen, c.get("desc", ""), font(14), config.COL_DIM,
                      x, y, btn.rect.w - 36, line_gap=3)

        # 已加入的玩家
        px = 60
        py = 452
        for p in st.get("players", []):
            tag = f"{p['name']}（{p['class_name'] or '未选'}）"
            if p.get("ready"):
                tag += " 已准备"
            draw_text(self.screen, tag, font(15),
                      config.COL_OK if p.get("ready") else config.COL_DIM, px, py)
            px += font(15).size(tag)[0] + 28

        ready_btn = self.btn_ready()
        ready_btn.draw(self.screen, enabled=bool(self.selected_class))
        if not self.selected_class:
            draw_text(self.screen, "先点一张出身卡", font(14), config.COL_DIM,
                      ready_btn.rect.centerx, ready_btn.rect.bottom + 10, align="center")

    # ---- 游戏界面
    def draw_game(self) -> None:
        st = self.state
        if not st:
            draw_text(self.screen, "等待服务器状态……", font(22), config.COL_DIM,
                      config.WINDOW_W // 2, config.WINDOW_H // 2, align="center")
            return

        self.draw_header(st)
        self.draw_players(st)
        self.draw_boss(st)
        self.draw_scene(st)
        self.draw_log(st)
        self.draw_actions(st)

    def draw_header(self, st) -> None:
        self.glass(pygame.Rect(0, 0, config.WINDOW_W, 68), (14, 12, 18), 110, 0)
        f = font(20, True)
        floor_txt = f"第 {st['floor']} / {st['floor_total']} 层 · {st['floor_name']}"
        draw_text(self.screen, floor_txt, f, config.COL_GOLD, 20, 16)
        elite = st.get("elite_boss_name")
        if elite:
            draw_text(self.screen, f"本局精英：{elite}", font(15), config.COL_DIM, 20, 44)

        phase = st["phase"]
        if phase == "victory":
            draw_text(self.screen, "★ 全队通关 ★", font(26, True), config.COL_OK,
                      config.WINDOW_W - 330, 18)
        elif phase == "defeat":
            draw_text(self.screen, "全队覆灭", font(26, True), config.COL_BAD,
                      config.WINDOW_W - 300, 18)
        else:
            turn = self.turn_label(st)
            draw_text(self.screen, turn, font(17), config.COL_ACCENT,
                      config.WINDOW_W - 20, 22, align="right")
        pygame.draw.line(self.screen, config.COL_BORDER, (16, 68),
                         (config.WINDOW_W - 16, 68), 1)

    def turn_label(self, st) -> str:
        turn_pid = st.get("turn_pid")
        for p in st.get("players", []):
            if p["pid"] == turn_pid:
                who = p["name"]
                break
        else:
            who = "—"
        if turn_pid == st.get("you"):
            return f"轮到你了：{who}"
        return f"下一位：{who}"

    def glass(self, rect: pygame.Rect, color: tuple[int, int, int], alpha: int = 74,
              radius: int = 8) -> None:
        """磨砂玻璃面板：以模糊化的背景作底，再压一层半透明色。

        背景因此处处可见，而文字仍有足够对比。合成结果按「尺寸+配色+场景」缓存。
        """
        key = (rect.w, rect.h, color, alpha, radius, self.bg_key)
        surf = self._glass_cache.get(key)
        if surf is None:
            surf = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            try:
                surf.blit(self.backgrounds.get_blurred(self.bg_key), (0, 0))
            except (pygame.error, OSError):
                surf.fill((18, 16, 22, 255))
            tint = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pygame.draw.rect(tint, (*color, alpha), tint.get_rect(), border_radius=radius)
            surf.blit(tint, (0, 0))
            mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(),
                             border_radius=radius)
            surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            if len(self._glass_cache) > 64:
                self._glass_cache.clear()
            self._glass_cache[key] = surf
        self.screen.blit(surf, rect.topleft)

    def panel(self, rect, title: str | None = None):
        self.glass(rect, config.COL_PANEL, config.GLASS_ALPHA, 8)
        pygame.draw.rect(self.screen, config.COL_BORDER, rect, width=1, border_radius=8)
        if title:
            draw_text(self.screen, title, font(14), config.COL_DIM,
                      rect.x + 14, rect.y + 10)

    def draw_players(self, st) -> None:
        rect = pygame.Rect(16, 80, 300, config.WINDOW_H - 96)
        self.panel(rect, "队伍")
        y = rect.y + 36
        for p in st.get("players", []):
            card = pygame.Rect(rect.x + 10, y, rect.w - 20, 104)
            mine = p["pid"] == st.get("you")
            self.glass(card, (44, 38, 54) if mine else (36, 32, 44), 56, 6)
            if mine:
                pygame.draw.rect(self.screen, config.COL_GOLD, card, width=1, border_radius=6)

            alive = p["alive"]
            name_color = config.COL_TEXT if alive else (110, 100, 96)
            draw_text(self.screen, p["name"], font(18, True), name_color, card.x + 10, card.y + 8)
            if mine:
                draw_text(self.screen, "你", font(13), config.COL_GOLD, card.right - 12, card.y + 10, align="right")
            draw_text(self.screen, p["class_name"] or "未选", font(13), config.COL_DIM,
                      card.x + 10, card.y + 32)
            if not alive:
                draw_text(self.screen, "已倒下", font(13), config.COL_BAD, card.right - 12, card.y + 32, align="right")

            # 血条
            bar = pygame.Rect(card.x + 10, card.y + 54, card.w - 20, 12)
            pygame.draw.rect(self.screen, config.COL_HP_BG, bar, border_radius=3)
            ratio = 0.0 if p["max_hp"] <= 0 else max(0.0, p["hp"] / p["max_hp"])
            if ratio > 0:
                fill = pygame.Rect(bar.x, bar.y, int(bar.w * ratio), bar.h)
                pygame.draw.rect(self.screen, config.COL_HP, fill, border_radius=3)
            draw_text(self.screen, f"{p['hp']}/{p['max_hp']}", font(12), config.COL_TEXT,
                      bar.right - 4, card.y + 51, align="right")

            draw_text(self.screen, f"攻 {p['attack']}　甲 {p['armor']}　巧 {p['dexterity']}",
                      font(13), config.COL_ARMOR, card.x + 10, card.y + 72)
            items = p.get("items") or []
            if items:
                names = "、".join(st.get("items", {}).get(i, i) for i in items)
                draw_text(self.screen, f"持有：{names}", font(12), config.COL_OK,
                          card.x + 10, card.y + 88, card.w - 20)
            y += 112

    def draw_boss(self, st) -> None:
        rect = pygame.Rect(332, 80, config.WINDOW_W - 348, 226)
        self.panel(rect)
        boss = st.get("boss")
        if not boss:
            draw_text(self.screen, "此刻没有敌人。", font(18), config.COL_DIM, rect.x + 18, rect.y + 18)
            return

        draw_text(self.screen, boss["name"], font(24, True), config.COL_TEXT, rect.x + 18, rect.y + 14)
        mech = "、".join(boss.get("mechanics") or []) or "无特殊机制"
        draw_text(self.screen, f"机制：{mech}", font(14), config.COL_ACCENT, rect.x + 18, rect.y + 48)

        # 阶段提示
        if st.get("floor_kind") == "final":
            phase_txt = f"第 {boss['phase_index'] + 1} 阶段"
            draw_text(self.screen, phase_txt, font(15), config.COL_GOLD, rect.x + 18, rect.y + 70)

        bar = pygame.Rect(rect.x + 18, rect.y + 96, rect.w - 36, 26)
        pygame.draw.rect(self.screen, config.COL_HP_BG, bar, border_radius=4)
        ratio = max(0.0, boss["hp"] / boss["max_hp"]) if boss["max_hp"] else 0.0
        if ratio > 0:
            pygame.draw.rect(self.screen, config.COL_HP,
                             pygame.Rect(bar.x, bar.y, int(bar.w * ratio), bar.h), border_radius=4)
        pygame.draw.rect(self.screen, config.COL_BORDER, bar, width=1, border_radius=4)
        draw_text(self.screen, f"{boss['hp']} / {boss['max_hp']}", font(15, True),
                  config.COL_TEXT, bar.centerx, bar.centery - 9, align="center")

        stats = (f"攻击 {boss['attack']}　命中难度 {boss['hit_dc']}　"
                 f"闪避难度 {boss['dodge_dc']}　回合 {boss['round']}")
        draw_text(self.screen, stats, font(15), config.COL_TEXT, rect.x + 18, rect.y + 136)
        active = boss.get("active") or []
        if active:
            draw_text(self.screen, "当前强化：" + "、".join(active), font(14),
                      config.COL_BAD, rect.x + 18, rect.y + 162)
        if st.get("floor_kind") == "final":
            draw_text(self.screen, "拉达冈倒下后，艾尔登之兽会以满血现身。", font(13),
                      config.COL_DIM, rect.x + 18, rect.y + 190)

    def draw_scene(self, st) -> None:
        rect = pygame.Rect(332, 316, config.WINDOW_W - 348, 172)
        self.panel(rect)
        scene = st.get("scene")
        if not scene:
            msg = {"victory": "远征成功。", "defeat": "队伍倒在了这里。",
                   "lobby": "等待队友准备。"}.get(st["phase"], "……")
            draw_text(self.screen, msg, font(20, True), config.COL_TEXT, rect.x + 18, rect.y + 16)
            return

        if scene["kind"] == "event":
            draw_text(self.screen, f"{scene['category']} · {scene['name']}",
                      font(19, True), config.COL_GOLD, rect.x + 18, rect.y + 14)
            y = rect.y + 46
            y += draw_text(self.screen, scene["text"], font(15), config.COL_TEXT,
                           rect.x + 18, y, rect.w - 36, line_gap=4)
            if scene.get("dc"):
                draw_text(self.screen, f"判定难度 {scene['dc']}", font(14),
                          config.COL_ACCENT, rect.x + 18, y + 4)
        else:
            draw_text(self.screen, scene.get("label", "战斗"), font(19, True),
                      config.COL_GOLD, rect.x + 18, rect.y + 14)
            draw_text(self.screen, st.get("prompt", ""), font(15), config.COL_TEXT,
                      rect.x + 18, rect.y + 46)

            boss = st.get("boss")
            me = next((p for p in st.get("players", []) if p["pid"] == st.get("you")), None)
            if boss and me and me.get("alive"):
                shard = "亚历山大的碎片" in [
                    st.get("items", {}).get(i, "") for i in (me.get("items") or [])
                ]
                mult = "（含碎片 ×1.5）" if shard else ""
                draw_text(self.screen,
                          f"你的攻击 {me['attack']}{mult}　命中需 D20 ≥ {boss['hit_dc']}",
                          font(15), config.COL_ARMOR, rect.x + 18, rect.y + 72)
                draw_text(self.screen,
                          f"被反击时你需 D20 ≥ {boss['dodge_dc'] - me['dexterity']}"
                          f"（Boss 闪避难度 {boss['dodge_dc']} − 你的灵巧 {me['dexterity']}）",
                          font(14), config.COL_DIM, rect.x + 18, rect.y + 98)

        turn_pid = st.get("turn_pid")
        if turn_pid == st.get("you") and st["phase"] == "playing":
            draw_text(self.screen, "（轮到你行动）", font(14), config.COL_OK,
                      rect.x + 18, rect.bottom - 26)

    def draw_log(self, st) -> None:
        rect = pygame.Rect(332, 496, config.WINDOW_W - 348, 150)
        self.panel(rect, "战斗记录")
        f = font(13)
        lines: list[tuple[str, tuple[int, int, int]]] = []
        for entry in st.get("log", []):
            color = config.COL_TEXT
            if entry.startswith("★"):
                color = config.COL_GOLD
            elif "☠" in entry or "倒下" in entry:
                color = config.COL_BAD
            elif entry.startswith("　　"):
                color = config.COL_DIM
            lines.append((entry, color))

        y = rect.y + 32
        max_y = rect.bottom - 8
        for entry, color in lines:
            if y > max_y - f.get_height():
                break
            img = f.render(entry, True, color)
            self.screen.blit(img, (rect.x + 12, y))
            y += img.get_height() + 3

    def draw_actions(self, st) -> None:
        if st.get("phase") != "playing":
            return
        buttons = self.action_buttons()
        mouse = pygame.mouse.get_pos()
        my_turn = st.get("turn_pid") == st.get("you")
        if not buttons:
            draw_text(self.screen, "等待其他玩家行动……", font(17), config.COL_DIM,
                      348, 676)
            return
        for btn in buttons:
            btn.draw(self.screen, enabled=my_turn, hover=my_turn and btn.hit(mouse))

    # ---------------- 主循环
    def run(self) -> None:
        while self.running:
            self.pump_net()
            self.handle_events()
            self.draw()
            self.clock.tick(config.FPS)
        self.net.close()
        pygame.quit()


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass
    app = App()
    try:
        app.run()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
