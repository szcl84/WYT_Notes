"""离屏渲染客户端界面并存成 PNG（开发用，验证排版）。

在无显示器环境下也能跑：用 SDL 的 dummy 驱动。
用法：python tools/shot.py [输出目录]
"""
from __future__ import annotations

import json
import os
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

import client  # noqa: E402
import config  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "shots")
os.makedirs(OUT, exist_ok=True)


def slot(pid, name, cls, hp, mx, armor, atk, dex, alive=True, items=None):
    return {
        "pid": pid, "name": name, "class_id": "x", "class_name": cls,
        "hp": hp, "max_hp": mx, "armor": armor, "attack": atk, "dexterity": dex,
        "alive": alive, "ready": True, "items": items or [], "floor_armor": 0,
    }


def battle_state() -> dict:
    return {
        "type": "state", "proto": 1, "phase": "playing", "you": 1,
        "bg": "boss_malenia",
        "players": [
            slot(1, "阿尔法", "观星者", 5, 7, 1, 3, 1),
            slot(2, "贝塔", "武士", 7, 10, 1, 1, 3),
            slot(3, "伽马", "祷告师", 0, 7, 2, 2, 3, alive=False),
        ],
        "floor": 3, "floor_name": "王城 · 灰烬回廊", "floor_kind": "elite", "floor_total": 5,
        "scene": {"kind": "battle", "label": "精英 Boss", "index": 2, "total": 3},
        "boss": {
            "name": "米凯拉的锋刃 · 玛莲妮亚", "hp": 23, "max_hp": 40, "attack": 4,
            "hit_dc": 12, "dodge_dc": 14, "round": 4, "phase_index": 0,
            "mechanics": ["猩红腐败", "水鸟乱舞"], "active": ["水鸟乱舞"],
        },
        "turn_pid": 1, "prompt": "攻击", "prompt_kind": "attack", "round": 4,
        "elite_boss_id": "malenia", "elite_boss_name": "米凯拉的锋刃 · 玛莲妮亚",
        "items": {"alexander_shard": "亚历山大的碎片"},
        "log": [
            "—— 第 3 层：王城 · 灰烬回廊（道中事件 1 个）——",
            "【判定事件】战士壶 · 亚历山大的约定",
            "阿尔法 掷骰：D20 = 17（需 ≥ 12）→ 成功",
            "★ 阿尔法 获得【亚历山大的碎片】",
            "—— 遭遇 米凯拉的锋刃 · 玛莲妮亚（血量 40，攻击 3）——",
            "阿尔法 攻击 米凯拉的锋刃 · 玛莲妮亚：D20 = 18（需 ≥ 12）",
            "　　命中！造成 4 点伤害（碎片加成）",
            "—— 米凯拉的锋刃 · 玛莲妮亚 反击（第 3 回合）——",
            "　【水鸟乱舞】第 3 回合：攻击 +1",
            "　伽马 闪避 D20 = 3（需 ≥ 11）→ 被击中",
            "　　【猩红腐败】额外 1 点伤害",
            "　　伽马 受到 6 点伤害（米凯拉的锋刃 · 玛莲妮亚），剩余 0",
            "　　☠ 伽马 倒下了",
        ],
    }


def event_state() -> dict:
    st = battle_state()
    st.update({
        "bg": "event_merchant",
        "scene": {
            "kind": "event", "event_kind": "choice", "category": "选择事件",
            "name": "神秘商人",
            "text": "披着破布的人坐在路旁，膝上摊着几件来路不明的甲片。「血也是钱。」他说。",
            "dc": None,
            "options": [
                {"key": "A", "label": "交出 2 点血，换 1 点护甲"},
                {"key": "B", "label": "什么都不买，直接离开"},
            ],
            "index": 1, "total": 3,
        },
        "boss": None,
        "prompt": "由当前玩家作出选择",
        "prompt_kind": "choose",
    })
    return st


def lobby_state() -> dict:
    return {
        "type": "state", "proto": 1, "phase": "lobby", "you": 1,
        "players": [
            slot(1, "阿尔法", "观星者", 7, 7, 0, 3, 1),
            slot(2, "贝塔", "武士", 10, 10, 0, 1, 3),
            slot(3, "伽马", "", 0, 0, 0, 0, 0),
        ],
        "floor": 1, "floor_name": "", "floor_kind": "normal", "floor_total": 5,
        "scene": None, "boss": None, "turn_pid": None, "prompt": "",
        "prompt_kind": "none", "round": 0,
        "elite_boss_id": None, "elite_boss_name": None,
        "party_size": 3,
        "party_scale": {"enemy_hp": 0.81, "enemy_attack": 1.0, "player_hp": 1.08},
        "items": {}, "log": [],
    }


def main() -> int:
    app = client.App()

    with open(os.path.join(ROOT, "classes.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    app.classes = data["classes"]

    app.screen_name = "connect"
    app.draw()
    pygame.image.save(app.screen, os.path.join(OUT, "1_connect.png"))

    app.screen_name = "lobby"
    app.selected_class = "astrologer"
    app.state = lobby_state()
    app.draw()
    pygame.image.save(app.screen, os.path.join(OUT, "2_lobby.png"))

    app.screen_name = "game"
    app.state = battle_state()
    app.bg_key = app.state["bg"]
    app.draw()
    pygame.image.save(app.screen, os.path.join(OUT, "3_battle.png"))

    app.state = event_state()
    app.bg_key = app.state["bg"]
    app.draw()
    pygame.image.save(app.screen, os.path.join(OUT, "4_event.png"))

    app.state = battle_state()
    app.state["phase"] = "victory"
    app.state["bg"] = "victory"
    app.state["boss"] = None
    app.state["scene"] = None
    app.bg_key = "victory"
    app.draw()
    pygame.image.save(app.screen, os.path.join(OUT, "5_victory.png"))

    # ---- 骰子动画：命中成功（落地帧）
    app.state = battle_state()
    app.bg_key = app.state["bg"]
    app.dice_anim.reset()
    app.dice_anim.feed({"seq": 1, "rolls": [{
        "pid": 1, "name": "阿尔法", "kind": "命中", "roll": 17,
        "dc": 12, "ok": True, "note": "",
    }]})
    now = time.time()
    app.dice_anim.update(now)
    app.backgrounds.draw(app.screen, app.bg_key, config.BG_DIM)
    app.draw_game()
    app.dice_anim.draw(app.screen, now + 0.85)
    pygame.image.save(app.screen, os.path.join(OUT, "6_dice_hit.png"))

    # ---- 骰子动画：闪避失败 + 自然 1
    app.dice_anim.reset()
    app.dice_anim.feed({"seq": 2, "rolls": [{
        "pid": 2, "name": "贝塔", "kind": "闪避", "roll": 1,
        "dc": 9, "ok": False, "note": "自然 1",
    }]})
    now = time.time()
    app.dice_anim.update(now)
    app.backgrounds.draw(app.screen, app.bg_key, config.BG_DIM)
    app.draw_game()
    app.dice_anim.draw(app.screen, now + 0.85)
    pygame.image.save(app.screen, os.path.join(OUT, "7_dice_fail.png"))

    pygame.quit()
    print("已输出到", OUT)
    for name in sorted(os.listdir(OUT)):
        if name.endswith(".png"):
            print("  ", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
