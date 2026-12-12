"""全局配置：端口、路径、协议常量、界面配色。

只放"不随关卡变化"的东西。职业、关卡、Boss 数值一律在
classes.json / levels.json 里，不写在这里。
"""
from __future__ import annotations

import os
from typing import Final

# ---------------------------------------------------------------- 网络
HOST: Final[str] = "0.0.0.0"      # 服务端监听所有网卡
PORT: Final[int] = 50007          # 默认端口，防火墙需放行
MAX_LINE_BYTES: Final[int] = 1 << 20   # 单条 JSON 消息上限 1MB，防恶意超长行
SOCKET_RECV_TIMEOUT: Final[float] = 0.5
JOIN_TIMEOUT: Final[float] = 60.0      # 连上后多少秒内不发送 join 就踢掉
LOG_TAIL: Final[int] = 14              # 每次广播携带的日志条数

# ---------------------------------------------------------------- 文件路径
BASE_DIR: Final[str] = os.path.dirname(os.path.abspath(__file__))
CLASSES_PATH: Final[str] = os.path.join(BASE_DIR, "classes.json")
LEVELS_PATH: Final[str] = os.path.join(BASE_DIR, "levels.json")
ASSETS_DIR: Final[str] = os.path.join(BASE_DIR, "assets")
BG_DIR: Final[str] = os.path.join(ASSETS_DIR, "backgrounds")
BG_DIM: Final[int] = 64          # 背景压暗程度（0~255），越大越暗；文字可读性主要由磨砂面板保证
GLASS_ALPHA: Final[int] = 74     # 面板底色不透明度（0~255），越小背景越透

# ---------------------------------------------------------------- 协议
ENC: Final[str] = "utf-8"
DELIM: Final[str] = "\n"
PROTO_VERSION: Final[int] = 1

# ---------------------------------------------------------------- 界面
WINDOW_W: Final[int] = 1180
WINDOW_H: Final[int] = 760
FPS: Final[int] = 60

COL_BG = (17, 15, 20)
COL_PANEL = (31, 27, 37)
COL_PANEL_2 = (43, 38, 51)
COL_BORDER = (74, 66, 86)
COL_TEXT = (228, 222, 212)
COL_DIM = (146, 138, 128)
COL_GOLD = (214, 178, 96)
COL_HP = (178, 56, 56)
COL_HP_BG = (68, 26, 26)
COL_ARMOR = (116, 148, 190)
COL_OK = (126, 190, 118)
COL_BAD = (206, 94, 86)
COL_ACCENT = (156, 128, 200)
COL_INPUT = (58, 50, 68)

# 中文字体候选（Windows 常见路径），逐个尝试，找不到就退回系统默认
FONT_CANDIDATES: Final[tuple[str, ...]] = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
)
