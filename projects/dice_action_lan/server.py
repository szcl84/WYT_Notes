"""服务端：唯一权威。

客户端只发送"意图"（加入、选职业、准备、攻击、掷骰、选择），
所有随机数、命中/闪避判定、伤害、分赃都在这里生成，再广播给所有人。

启动：python server.py
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import socket
import sys
import threading
import time
import traceback
from dataclasses import dataclass, field
from typing import Any

import config
import levels as levels_mod
import protocol
import rules

_print_lock = threading.Lock()


def _harden_console() -> None:
    """控制台编码不支持某个汉字时，宁可显示成 ? 也不要让服务端崩掉。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def log(msg: str) -> None:
    with _print_lock:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ------------------------------------------------------------------ 玩家
@dataclass
class Player:
    pid: int
    name: str
    class_id: str = ""
    class_name: str = ""
    base_hp: int = 0           # 职业原始血量（缩放前）
    max_hp: int = 0
    hp: int = 0
    base_attack: int = 0
    base_dex: int = 0
    base_armor: int = 0
    attack_bonus: int = 0      # run 范围加成
    armor_bonus: int = 0       # run 范围加成
    floor_armor: int = 0       # 本层临时护甲，换层清零
    alive: bool = True
    ready: bool = False
    items: list[str] = field(default_factory=list)

    @property
    def attack(self) -> int:
        return self.base_attack + self.attack_bonus

    @property
    def armor(self) -> int:
        return self.base_armor + self.armor_bonus + self.floor_armor

    @property
    def dexterity(self) -> int:
        return self.base_dex

    def reset_battle_flags(self) -> None:
        self.alive = True
        self.hp = self.max_hp
        self.attack_bonus = 0
        self.armor_bonus = 0
        self.floor_armor = 0
        self.items = []

    def snapshot(self) -> dict[str, Any]:
        return {
            "pid": self.pid,
            "name": self.name,
            "class_id": self.class_id,
            "class_name": self.class_name,
            "hp": max(0, self.hp),
            "max_hp": self.max_hp,
            "armor": self.armor,
            "attack": self.attack,
            "dexterity": self.dexterity,
            "alive": self.alive,
            "ready": self.ready,
            "items": list(self.items),
            "floor_armor": self.floor_armor,
        }


# ------------------------------------------------------------------ 游戏状态机
class Game:
    def __init__(self, classes: dict[str, Any], levels: dict[str, Any], rng: random.Random) -> None:
        self.lock = threading.RLock()
        self.classes = classes
        self.lv = levels
        self.rng = rng

        self.players: dict[int, Player] = {}
        self.conns: dict[int, "ClientConn"] = {}
        self.next_pid = 1

        self.phase = "lobby"          # lobby / playing / victory / defeat
        self.logs: list[str] = []

        self.elite_boss_id: str | None = None

        self.floor_index = 0
        self.scene_queue: list[dict[str, Any]] = []
        self.scene_pos = 0
        self.scene: dict[str, Any] | None = None

        self.boss: rules.BossRuntime | None = None
        self.boss_phase_specs: list[dict[str, Any]] = []
        self.boss_phase_index = 0
        self.round_no = 1

        self.turn_pid: int | None = None
        self.prompt = ""
        self.prompt_kind = "none"     # attack / roll / choose / none
        self.pending_options: list[dict[str, Any]] = []

        # 背景 key：客户端据此换图（见 assets/backgrounds/README.txt）
        self.bg_key = "title"

        # 骰子结果：每次广播前把本批掷骰打包，客户端据此播放动画
        self.dice_seq = 0
        self.pending_rolls: list[dict[str, Any]] = []
        self.last_rolls: list[dict[str, Any]] = []

    # ------------------------------------------------------------ 日志
    def say(self, text: str) -> None:
        self.logs.append(text)
        if len(self.logs) > 400:
            del self.logs[:200]
        log(text)

    # ------------------------------------------------------------ 查询
    def alive_list(self) -> list[Player]:
        return [self.players[pid] for pid in sorted(self.players) if self.players[pid].alive]

    def first_alive_pid(self) -> int | None:
        alive = self.alive_list()
        return alive[0].pid if alive else None

    # ------------------------------------------------------------ 骰值记录
    def record_roll(self, pid: int, name: str, kind: str, roll: int,
                    dc: int | None = None, ok: bool | None = None,
                    note: str = "") -> None:
        """把一次掷骰记进待发批次。broadcast 时会统一打包给客户端。"""
        self.pending_rolls.append({
            "pid": pid,
            "name": name,
            "kind": kind,        # 命中 / 闪避 / 判定 / 分赃 / 机制名
            "roll": int(roll),
            "dc": None if dc is None else int(dc),
            "ok": ok,
            "note": note,
        })

    def next_actor_after(self, pid: int) -> int | None:
        order = [p.pid for p in self.alive_list()]
        if not order:
            return None
        if pid not in order:
            return order[0]
        idx = order.index(pid)
        return order[idx + 1] if idx + 1 < len(order) else None

    def floor_spec(self) -> dict[str, Any] | None:
        if 0 <= self.floor_index < len(self.lv["floors"]):
            return self.lv["floors"][self.floor_index]
        return None

    def floor_kind(self) -> str:
        fl = self.floor_spec()
        return fl["kind"] if fl else "normal"

    def shard_multiplier(self, p: Player) -> float:
        mult = 1.0
        for iid in p.items:
            spec = self.lv["items"].get(iid)
            if spec and spec.get("attack_multiplier"):
                mult = max(mult, float(spec["attack_multiplier"]))
        return mult

    # ------------------------------------------------------------ 人数缩放
    def party_scale(self) -> dict[str, float]:
        """按当前人数取缩放系数，缺省全为 1.0（即不缩放）。"""
        table = self.lv.get("party_scaling") or {}
        spec = table.get(str(max(1, len(self.players)))) or {}
        return {
            "enemy_hp": float(spec.get("enemy_hp", 1.0)),
            "enemy_attack": float(spec.get("enemy_attack", 1.0)),
            "player_hp": float(spec.get("player_hp", 1.0)),
        }

    def rescale_players(self) -> None:
        """大厅里人数一变就重算血量上限，玩家能直接看到单人/多人的差别。"""
        if self.phase != "lobby":
            return
        mult = self.party_scale()["player_hp"]
        for p in self.players.values():
            if p.base_hp <= 0 or abs(mult - 1.0) < 1e-9:
                continue
            new_max = max(1, int(round(p.base_hp * mult)))
            if new_max != p.max_hp:
                p.max_hp = new_max
                p.hp = new_max

    def scale_combat(self, spec: dict[str, Any]) -> dict[str, Any]:
        """按人数缩放敌人：血量走 enemy_hp，攻击与各类伤害走 enemy_attack。

        只改数值，不动结构与机制；返回的是副本，原配置不受影响。
        """
        sc = self.party_scale()
        hp_mult, atk_mult = sc["enemy_hp"], sc["enemy_attack"]
        if abs(hp_mult - 1.0) < 1e-9 and abs(atk_mult - 1.0) < 1e-9:
            return spec
        out = copy.deepcopy(spec)
        out["hp"] = max(1, int(round(float(out["hp"]) * hp_mult)))
        out["attack"] = max(0, int(round(float(out["attack"]) * atk_mult)))
        for m in out.get("mechanics", []):
            mtype = m.get("type")
            if mtype == "attack_bonus_every_n_turns":
                m["bonus"] = max(1, int(round(float(m["bonus"]) * atk_mult)))
            elif mtype in ("on_dodge_fail_extra_damage", "on_player_nat1_damage"):
                m["value"] = max(1, int(round(float(m["value"]) * atk_mult)))
            elif mtype == "aoe_d20_check_every_n_turns":
                m["damage"] = max(1, int(round(float(m["damage"]) * atk_mult)))
            elif mtype == "revive_once_at_hp":
                m["hp"] = max(1, int(round(float(m["hp"]) * hp_mult)))
        return out

    # ------------------------------------------------------------ 连接与大厅
    def add_conn(self, conn: "ClientConn") -> None:
        with self.lock:
            self.conns[-id(conn)] = conn   # 临时键，join 后改用 pid
            self.send(conn, {"type": "hello", "proto": config.PROTO_VERSION,
                             "classes": self.class_list(),
                             "phase": self.phase,
                             "max_players": self.lv["max_players"],
                             "min_players": self.lv["min_players"]})

    def class_list(self) -> list[dict[str, Any]]:
        return [
            {"id": c["id"], "name": c["name"], "hp": c["hp"],
             "attack": c["attack"], "dexterity": c["dexterity"],
             "armor": c["armor"], "desc": c.get("desc", "")}
            for c in self.classes["classes"]
        ]

    def handle_join(self, conn: "ClientConn", name: str) -> None:
        with self.lock:
            if self.phase != "lobby":
                self.send(conn, {"type": "error", "message": "本局已经开始，无法中途加入"})
                conn.close()
                return
            if len(self.players) >= int(self.lv["max_players"]):
                self.send(conn, {"type": "error", "message": "房间已满"})
                conn.close()
                return
            name = (name or "").strip()[:12] or f"褪色者{self.next_pid}"
            if any(p.name == name for p in self.players.values()):
                name = f"{name}2"
            pid = self.next_pid
            self.next_pid += 1
            p = Player(pid=pid, name=name)
            self.players[pid] = p
            self.conns[pid] = conn
            conn.pid = pid
            self.say(f"{name} 加入了房间（编号 {pid}）")
            self.rescale_players()
            self.broadcast()

    def handle_choose(self, conn: "ClientConn", class_id: str) -> None:
        with self.lock:
            pid = conn.pid
            if pid is None:
                return
            if self.phase != "lobby":
                self.send(conn, {"type": "error", "message": "开局后不能改职业"})
                return
            spec = self.classes["by_id"].get(class_id or "")
            if spec is None:
                self.send(conn, {"type": "error", "message": f"没有这个职业：{class_id}"})
                return
            p = self.players[pid]
            p.class_id = spec["id"]
            p.class_name = spec["name"]
            p.base_hp = int(spec["hp"])
            p.max_hp = p.base_hp
            p.hp = p.max_hp
            p.base_attack = int(spec["attack"])
            p.base_dex = int(spec["dexterity"])
            p.base_armor = int(spec["armor"])
            p.ready = False
            self.say(f"{p.name} 选择了职业：{p.class_name}")
            self.rescale_players()
            self.broadcast()

    def handle_ready(self, conn: "ClientConn") -> None:
        with self.lock:
            pid = conn.pid
            if pid is None or self.phase != "lobby":
                return
            p = self.players[pid]
            if not p.class_id:
                self.send(conn, {"type": "error", "message": "请先选择职业"})
                return
            p.ready = True
            self.say(f"{p.name} 已准备")
            self.broadcast()
            self.try_start()

    def try_start(self) -> None:
        if self.phase != "lobby":
            return
        if len(self.players) < int(self.lv["min_players"]):
            return
        if not all(p.ready for p in self.players.values()):
            return
        self.start_run()

    def start_run(self) -> None:
        self.rescale_players()      # 人数在这一刻锁定，血量上限按最终人数定
        self.phase = "playing"
        self.logs.clear()
        for p in self.players.values():
            p.reset_battle_flags()

        if len(self.players) == 1:
            sc = self.party_scale()
            self.say(f"—— 单人模式：敌人血量 ×{sc['enemy_hp']:.2f}、攻击 ×{sc['enemy_attack']:.2f}，"
                     f"自身血量 ×{sc['player_hp']:.2f} ——")

        # 第三层精英 Boss 在开局随机一次，整局固定
        elite_pool = []
        for fl in self.lv["floors"]:
            if fl["kind"] == "elite":
                elite_pool = fl.get("boss_pool", [])
                break
        self.elite_boss_id = self.rng.choice(elite_pool) if elite_pool else None
        if self.elite_boss_id:
            self.say(f"本局第 3 层精英 Boss：{self.lv['bosses'][self.elite_boss_id]['name']}")

        self.floor_index = 0
        names = "、".join(f"{p.name}（{p.class_name}）" for p in sorted(self.players.values(), key=lambda x: x.pid))
        self.say(f"—— 队伍出发：{names} ——")
        self.build_floor()

    # ------------------------------------------------------------ 楼层与场景
    def build_floor(self) -> None:
        fl = self.floor_spec()
        if fl is None:
            self.phase = "victory"
            self.say("★ 已经没有更多楼层，全队通关！")
            self.broadcast()
            return

        for p in self.players.values():
            p.floor_armor = 0

        lo, hi = fl["event_count"]
        n_events = self.rng.randint(int(lo), int(hi))
        pool = list(fl["event_pool"])
        self.rng.shuffle(pool)
        chosen = pool[:n_events]

        queue: list[dict[str, Any]] = [{"kind": "event", "event_id": eid} for eid in chosen]
        kind = fl["kind"]
        if kind == "normal":
            bid = self.rng.choice(fl["battle_pool"])
            queue.append({"kind": "battle", "combat": self.lv["battles"][bid],
                          "combat_id": bid, "label": "普通战斗"})
        elif kind == "elite":
            bid = self.elite_boss_id or fl["boss_pool"][0]
            queue.append({"kind": "battle", "combat": self.lv["bosses"][bid],
                          "combat_id": bid, "label": "精英 Boss"})
        else:
            queue.append({"kind": "battle", "combat": None, "combat_id": "final",
                          "label": "最终 Boss"})

        self.scene_queue = queue
        self.scene_pos = 0
        self.scene = None
        self.bg_key = fl.get("background") or f"floor_{fl['floor']}"
        self.say(f"—— 第 {fl['floor']} 层：{fl['name']}（道中事件 {n_events} 个）——")
        self.turn_pid = self.first_alive_pid()
        self.start_next_scene()

    def start_next_scene(self) -> None:
        if self.scene_pos >= len(self.scene_queue):
            self.floor_index += 1
            self.build_floor()
            return

        scene = self.scene_queue[self.scene_pos]
        self.scene_pos += 1

        if self.turn_pid is None or self.turn_pid not in self.players or not self.players[self.turn_pid].alive:
            self.turn_pid = self.first_alive_pid()

        if scene["kind"] == "event":
            ev = self.lv["events"][scene["event_id"]]
            self.scene = {"kind": "event", "event": ev, "event_id": scene["event_id"]}
            self.bg_key = ev.get("background") or f"event_{scene['event_id']}"
            self.say(f"【{ev.get('category', '事件')}】{ev['name']}")
            self.say(f"　{ev['text']}")
            if ev["kind"] == "choice":
                self.pending_options = [{"key": o["key"], "label": o["label"]} for o in ev["options"]]
                self.prompt_kind = "choose"
                self.prompt = "由当前玩家作出选择"
            elif ev["kind"] == "check":
                self.pending_options = []
                self.prompt_kind = "roll"
                self.prompt = f"掷 D20，需 ≥ {ev['dc']}"
            else:
                self.pending_options = []
                self.prompt_kind = "roll"
                self.prompt = "领取这份赐福"
            self.broadcast()
            return

        self.start_battle(scene)

    def start_battle(self, scene: dict[str, Any]) -> None:
        self.scene = {"kind": "battle", "label": scene.get("label", "战斗")}
        self.pending_options = []
        self.prompt_kind = "attack"
        self.prompt = "攻击"

        if self.floor_kind() == "final":
            fb = self.lv["final_boss"]
            self.boss_phase_specs = [self.scale_combat(s) for s in fb["phases"]]
            self.boss_phase_index = 0
            spec = self.boss_phase_specs[0]
            self.boss = rules.BossRuntime(spec, 0)
            self.bg_key = spec.get("background") or "final_phase_1"
            self.say(f"—— {fb['name']} 现身 ——")
            self.say(f"　　第一阶段：{spec['name']}（血量 {spec['hp']}，攻击 {spec['attack']}，"
                     f"命中难度 {spec['hit_dc']}，闪避难度 {spec['dodge_dc']}）")
        else:
            spec = self.scale_combat(scene["combat"])
            self.boss_phase_specs = [spec]
            self.boss_phase_index = 0
            self.boss = rules.BossRuntime(spec, 0)
            cid = scene.get("combat_id") or "enemy"
            self.bg_key = spec.get("background") or f"boss_{cid}"
            self.say(f"—— 遭遇 {spec['name']}（血量 {spec['hp']}，攻击 {spec['attack']}，"
                     f"命中难度 {spec['hit_dc']}，闪避难度 {spec['dodge_dc']}）——")

        self.round_no = 1
        assert self.boss is not None
        self.boss.begin_round(1)
        self.turn_pid = self.first_alive_pid()
        self.broadcast()

    # ------------------------------------------------------------ 玩家动作
    def handle_action(self, conn: "ClientConn", msg: dict[str, Any]) -> None:
        with self.lock:
            pid = conn.pid
            if pid is None:
                return
            if self.phase != "playing":
                self.send(conn, {"type": "error", "message": "当前不在游戏中"})
                return
            if self.scene is None:
                return
            if self.turn_pid != pid:
                who = self.players.get(self.turn_pid)
                self.send(conn, {"type": "error",
                                 "message": f"还没轮到你，现在轮到 {who.name if who else '（无人）'}"})
                return

            action = str(msg.get("action", ""))
            if self.scene["kind"] == "battle":
                if action != "attack":
                    self.send(conn, {"type": "error", "message": "战斗中只能攻击"})
                    return
                self.do_attack(pid)
            else:
                ev = self.scene["event"]
                if ev["kind"] == "choice":
                    if action != "choose":
                        self.send(conn, {"type": "error", "message": "请选择一个选项"})
                        return
                    self.do_choice(pid, str(msg.get("option", "")))
                elif ev["kind"] == "rest":
                    if action not in ("roll", "confirm"):
                        self.send(conn, {"type": "error", "message": "请领取赐福"})
                        return
                    self.do_rest(pid)
                else:
                    if action != "roll":
                        self.send(conn, {"type": "error", "message": "请先掷骰"})
                        return
                    self.do_check(pid)

    def do_attack(self, pid: int) -> None:
        p = self.players[pid]
        b = self.boss
        assert b is not None

        res = rules.resolve_hit(self.rng, b.hit_dc())
        self.say(f"{p.name} 攻击 {b.name}：D20 = {res.roll}（需 ≥ {res.dc}）")
        self.record_roll(p.pid, p.name, "命中", res.roll, res.dc, res.hit,
                         "自然 20" if res.crit else ("自然 1" if res.fumble else ""))

        if res.hit:
            mult = self.shard_multiplier(p)
            if res.crit:
                mult *= 2.0
            dmg = rules.scale_damage(p.attack, mult)
            tags = []
            if res.crit:
                tags.append("自然 20，伤害 ×2")
            if self.shard_multiplier(p) > 1.0:
                tags.append("碎片加成")
            tag_text = f"（{'，'.join(tags)}）" if tags else ""
            self.say(f"　　命中！造成 {dmg} 点伤害{tag_text}")
            for note in b.take_damage(dmg):
                self.say(f"　　{note}")
        else:
            if res.fumble:
                self.say("　　自然 1，必定失手")
            else:
                self.say("　　未命中")

        if res.fumble:
            extra, mech_name = b.nat1_hit_penalty()
            if extra > 0:
                self.say(f"　　【{mech_name}】反噬")
                self.damage_player(p, extra, mech_name, ignore_armor=True)

        if self.check_defeat():
            return
        if not b.alive:
            self.on_boss_down()
            return
        self.after_player_action(pid)

    def do_check(self, pid: int) -> None:
        p = self.players[pid]
        ev = self.scene["event"]  # type: ignore[index]
        roll = rules.roll_d20(self.rng)
        dc = int(ev["dc"])
        ok = roll >= dc
        self.record_roll(p.pid, p.name, "判定", roll, dc, ok)
        self.say(f"{p.name} 掷骰：D20 = {roll}（需 ≥ {dc}）→ {'成功' if ok else '失败'}")
        branch = ev["success"] if ok else ev["failure"]
        if branch.get("text"):
            self.say(f"　{branch['text']}")
        self.apply_effects(branch.get("effects", []), pid)
        if self.check_defeat():
            return
        self.finish_event(pid)

    def do_choice(self, pid: int, option_key: str) -> None:
        p = self.players[pid]
        ev = self.scene["event"]  # type: ignore[index]
        opt = next((o for o in ev["options"] if o["key"] == option_key), None)
        if opt is None:
            self.send(self.conns[pid], {"type": "error", "message": "没有这个选项"})
            return
        self.say(f"{p.name} 选择 {opt['key']}：{opt['label']}")
        if "roll" in opt:
            roll = rules.roll_d20(self.rng)
            dc = int(opt["roll"]["dc"])
            ok = roll >= dc
            self.record_roll(p.pid, p.name, "判定", roll, dc, ok)
            self.say(f"　掷骰：D20 = {roll}（需 ≥ {dc}）→ {'成功' if ok else '失败'}")
            branch = opt["roll"]["success"] if ok else opt["roll"]["failure"]
            if branch.get("text"):
                self.say(f"　{branch['text']}")
            self.apply_effects(branch.get("effects", []), pid)
        else:
            self.apply_effects(opt.get("effects", []), pid)

        if self.check_defeat():
            return
        self.finish_event(pid)

    def do_rest(self, pid: int) -> None:
        p = self.players[pid]
        ev = self.scene["event"]  # type: ignore[index]
        self.say(f"{p.name} 领取了【{ev['name']}】的赐福")
        self.apply_effects(ev.get("effects", []), pid)
        self.finish_event(pid)

    def finish_event(self, actor_pid: int) -> None:
        """事件结束：轮转下一位，再进入下一场景。"""
        nxt = self.next_actor_after(actor_pid)
        self.turn_pid = nxt if nxt is not None else self.first_alive_pid()
        self.scene = None
        self.pending_options = []
        self.start_next_scene()

    def after_player_action(self, pid: int) -> None:
        nxt = self.next_actor_after(pid)
        if nxt is None:
            self.boss_turn()
            return
        self.turn_pid = nxt
        self.prompt_kind = "attack"
        self.prompt = "攻击"
        self.broadcast()

    # ------------------------------------------------------------ Boss 回合
    def boss_turn(self) -> None:
        b = self.boss
        assert b is not None
        self.say(f"—— {b.name} 反击（第 {b.round_no} 回合）——")
        atk = b.attack_value()
        dodge_dc = b.dodge_dc()

        for p in self.alive_list():
            need = dodge_dc - p.dexterity
            res = rules.resolve_dodge(self.rng, need)
            self.record_roll(p.pid, p.name, "闪避", res.roll, need, res.dodged,
                             "自然 20" if res.crit_dodge else ("自然 1" if res.fumble else ""))
            if res.dodged:
                tag = "（自然 20，必定闪避）" if res.crit_dodge else ""
                self.say(f"　{p.name} 闪避 D20 = {res.roll}（需 ≥ {need}）→ 闪开{tag}")
                continue

            dmg = rules.dodge_damage(atk, p.armor)
            if res.fumble:
                dmg = rules.floor_or_plus_one(float(dmg) * 2.0)
                self.say(f"　{p.name} 闪避 D20 = {res.roll}（需 ≥ {need}）→ 自然 1，被击中且伤害翻倍")
            else:
                self.say(f"　{p.name} 闪避 D20 = {res.roll}（需 ≥ {need}）→ 被击中")

            extra, mech_name = b.dodge_fail_extra()
            if extra:
                self.say(f"　　【{mech_name}】额外 {extra} 点伤害")
            self.damage_player(p, dmg + extra, b.name, ignore_armor=True, already_scaled=True)
            if self.check_defeat():
                return

        # 全体掷骰型机制
        for m in b.aoe_mechanics():
            name = m.get("name", "魔法")
            threshold = int(m["threshold"])
            dmg = int(m["damage"])
            self.say(f"　【{name}】全体掷骰，低于 {threshold} 者受伤 {dmg} 点")
            for p in self.alive_list():
                roll = rules.roll_d20(self.rng)
                self.record_roll(p.pid, p.name, name, roll, threshold, roll >= threshold)
                if roll < threshold:
                    self.say(f"　　{p.name} D20 = {roll} → 受 {dmg} 点伤害")
                    self.damage_player(p, dmg, name, ignore_armor=True)
                else:
                    self.say(f"　　{p.name} D20 = {roll} → 无伤")
            if self.check_defeat():
                return

        # 进入下一回合
        self.round_no = b.round_no + 1
        for note in b.begin_round(self.round_no):
            self.say(f"　{note}")

        first = self.first_alive_pid()
        self.turn_pid = first
        self.prompt_kind = "attack" if first is not None else "none"
        self.prompt = "攻击"
        self.broadcast()

    # ------------------------------------------------------------ 伤害与死亡
    def damage_player(self, p: Player, amount: int, reason: str,
                      ignore_armor: bool = False, already_scaled: bool = False) -> None:
        amount = max(0, int(amount))
        if amount <= 0:
            return
        p.hp -= amount
        self.say(f"　　{p.name} 受到 {amount} 点伤害（{reason}），剩余 {max(0, p.hp)}")
        if p.hp <= 0:
            p.hp = 0
            p.alive = False
            self.say(f"　　☠ {p.name} 倒下了")

    def check_defeat(self) -> bool:
        if any(p.alive for p in self.players.values()):
            return False
        self.phase = "defeat"
        self.prompt_kind = "none"
        self.turn_pid = None
        self.bg_key = "defeat"
        self.say("★ 全队覆灭，本次冒险到此为止。")
        self.broadcast()
        return True

    # ------------------------------------------------------------ Boss 倒下
    def on_boss_down(self) -> None:
        b = self.boss
        assert b is not None
        self.say(f"★ {b.name} 已被击败")

        if self.boss_phase_index + 1 < len(self.boss_phase_specs):
            self.boss_phase_index += 1
            spec = self.boss_phase_specs[self.boss_phase_index]
            self.boss = rules.BossRuntime(spec, self.boss_phase_index)
            self.round_no = 1
            self.boss.begin_round(1)
            self.bg_key = spec.get("background") or f"final_phase_{self.boss_phase_index + 1}"
            self.say(f"—— 第二阶段：{spec['name']} 现身（血量 {spec['hp']}，攻击 {spec['attack']}，"
                     f"命中难度 {spec['hit_dc']}，闪避难度 {spec['dodge_dc']}）——")
            self.turn_pid = self.first_alive_pid()
            self.prompt_kind = "attack"
            self.prompt = "攻击"
            self.broadcast()
            return

        self.finish_battle()

    def finish_battle(self) -> None:
        revived = []
        for p in sorted(self.players.values(), key=lambda x: x.pid):
            if not p.alive:
                p.alive = True
                p.hp = p.max_hp
                revived.append(p.name)
        if revived:
            self.say(f"战斗结束，倒下的队友被赐福唤醒：{'、'.join(revived)}")
            self.say("（复活者满血回到队伍，但不参与唤醒他们的那场战斗的分赃）")

        self.boss = None
        self.scene = None
        self.floor_index += 1
        if self.floor_index >= len(self.lv["floors"]):
            self.phase = "victory"
            self.turn_pid = None
            self.prompt_kind = "none"
            self.bg_key = "victory"
            self.say("★ 全队通关！艾尔登之兽已倒下，星星的时代开始了。")
            self.broadcast()
            return
        self.build_floor()

    # ------------------------------------------------------------ 效果
    def apply_effects(self, effects: list[dict[str, Any]], actor_pid: int) -> None:
        for eff in effects or []:
            etype = eff.get("type")
            if etype in (None, "none"):
                continue
            target = eff.get("target", "actor")
            if target == "actor":
                targets = [self.players[actor_pid]] if actor_pid in self.players else []
            else:
                targets = self.alive_list()

            if etype == "stat_buff":
                stat = eff["stat"]
                value = int(eff["value"])
                scope = eff.get("scope", "run")
                for p in targets:
                    if stat == "armor":
                        if scope == "floor":
                            p.floor_armor += value
                        else:
                            p.armor_bonus += value
                        self.say(f"　　{p.name} 护甲 +{value}（{'本层' if scope == 'floor' else '本局'}，现为 {p.armor}）")
                    else:
                        p.attack_bonus += value
                        self.say(f"　　{p.name} 攻击 +{value}（现为 {p.attack}）")

            elif etype == "heal":
                value = int(eff["value"])
                for p in targets:
                    before = p.hp
                    p.hp = min(p.max_hp, p.hp + value)
                    self.say(f"　　{p.name} 回复 {p.hp - before} 点血（{p.hp}/{p.max_hp}）")

            elif etype == "damage":
                value = int(eff["value"])
                for p in targets:
                    self.damage_player(p, value, "事件伤害", ignore_armor=True)

            elif etype == "loot":
                self.grant_loot(eff["item"], actor_pid)

    def grant_loot(self, item_id: str, actor_pid: int) -> None:
        item = self.lv["items"][item_id]
        participants = [(p.pid, p.dexterity) for p in self.alive_list()]
        self.say(f"　【分赃】{item['name']}：存活成员各掷 D20")
        res = rules.roll_loot(participants, self.rng)
        for pid, roll in res.rolls.items():
            p = self.players.get(pid)
            if p:
                self.record_roll(p.pid, p.name, "分赃", roll, None, None)
                self.say(f"　　{p.name}：{roll}")
        for note in res.tie_breaks:
            self.say(f"　　{note}")
        if res.winner_pid is None:
            self.say("　　无人可分。")
            return
        winner = self.players[res.winner_pid]
        winner.items.append(item_id)
        self.say(f"★ {winner.name} 获得【{item['name']}】")

    # ------------------------------------------------------------ 断开
    def remove_conn(self, conn: "ClientConn") -> None:
        with self.lock:
            pid = conn.pid
            for key, c in list(self.conns.items()):
                if c is conn:
                    del self.conns[key]
            if pid is not None and pid in self.players:
                p = self.players.pop(pid)
                self.say(f"{p.name} 断开了连接")
                if self.phase == "playing":
                    if not self.players:
                        self.phase = "lobby"
                        self.scene = None
                        self.boss = None
                        self.bg_key = "title"
                        self.say("房间已无玩家，回到大厅")
                    else:
                        if self.turn_pid == pid:
                            nxt = self.next_actor_after(pid)
                            self.turn_pid = nxt if nxt is not None else self.first_alive_pid()
                        self.check_defeat()
                elif self.phase == "lobby":
                    self.rescale_players()
                self.broadcast()

    # ------------------------------------------------------------ 广播
    def send(self, conn: "ClientConn", msg: dict[str, Any]) -> None:
        conn.send(msg)

    def state_for(self, pid: int) -> dict[str, Any]:
        fl = self.floor_spec()
        scene_payload: dict[str, Any] | None = None
        if self.scene is not None:
            if self.scene["kind"] == "event":
                ev = self.scene["event"]
                scene_payload = {
                    "kind": "event",
                    "event_kind": ev["kind"],
                    "category": ev.get("category", "事件"),
                    "name": ev["name"],
                    "text": ev["text"],
                    "dc": ev.get("dc"),
                    "options": self.pending_options,
                    "index": self.scene_pos,
                    "total": len(self.scene_queue),
                }
            else:
                scene_payload = {
                    "kind": "battle",
                    "label": self.scene.get("label", "战斗"),
                    "index": self.scene_pos,
                    "total": len(self.scene_queue),
                }

        return {
            "type": "state",
            "proto": config.PROTO_VERSION,
            "phase": self.phase,
            "you": pid,
            "players": [p.snapshot() for p in sorted(self.players.values(), key=lambda x: x.pid)],
            "floor": fl["floor"] if fl else len(self.lv["floors"]),
            "floor_name": fl["name"] if fl else "—",
            "floor_kind": fl["kind"] if fl else "final",
            "floor_total": len(self.lv["floors"]),
            "scene": scene_payload,
            "boss": self.boss.snapshot() if self.boss else None,
            "turn_pid": self.turn_pid,
            "prompt": self.prompt,
            "prompt_kind": self.prompt_kind,
            "round": self.boss.round_no if self.boss else 0,
            "elite_boss_id": self.elite_boss_id,
            "elite_boss_name": (
                self.lv["bosses"][self.elite_boss_id]["name"]
                if self.elite_boss_id and self.elite_boss_id in self.lv["bosses"] else None
            ),
            "party_size": len(self.players),
            "party_scale": self.party_scale(),
            "items": {k: v.get("name", k) for k, v in self.lv["items"].items()},
            "bg": self.bg_key,
            "dice": {"seq": self.dice_seq, "rolls": self.last_rolls},
            "log": self.logs[-config.LOG_TAIL:],
        }

    def broadcast(self) -> None:
        # 把这一批掷骰打包成一条消息，客户端收到后播放骰子动画
        if self.pending_rolls:
            self.dice_seq += 1
            self.last_rolls = list(self.pending_rolls)
            self.pending_rolls = []

        dead: list["ClientConn"] = []
        for pid, conn in list(self.conns.items()):
            if not isinstance(pid, int):
                continue
            try:
                conn.send(self.state_for(pid))
            except Exception:
                dead.append(conn)
        for c in dead:
            c.close()


# ------------------------------------------------------------------ 连接
class ClientConn:
    def __init__(self, sock: socket.socket, addr: tuple[str, int], game: Game) -> None:
        self.sock = sock
        self.addr = addr
        self.game = game
        self.pid: int | None = None
        self._send_lock = threading.Lock()
        self._closed = False
        self._buf = protocol.LineBuffer()
        self._joined = False

    def send(self, msg: dict[str, Any]) -> None:
        if self._closed:
            return
        with self._send_lock:
            try:
                protocol.send_msg(self.sock, msg)
            except OSError:
                self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass
        self.game.remove_conn(self)

    def reader_loop(self) -> None:
        started = time.time()
        self.sock.settimeout(config.SOCKET_RECV_TIMEOUT)
        try:
            while not self._closed:
                try:
                    chunk = self.sock.recv(4096)
                except socket.timeout:
                    if not self._joined and time.time() - started > config.JOIN_TIMEOUT:
                        log(f"{self.addr} 连上后 {config.JOIN_TIMEOUT:.0f}s 未加入，断开")
                        break
                    continue
                except OSError:
                    break
                if not chunk:
                    break
                try:
                    lines = self._buf.feed(chunk)
                except protocol.ProtocolError as exc:
                    self.send({"type": "error", "message": f"消息不合法：{exc}"})
                    break
                for line in lines:
                    self.on_line(line)
        except Exception:
            log("连接线程异常：\n" + traceback.format_exc())
        finally:
            self.close()

    def on_line(self, line: bytes) -> None:
        try:
            msg = protocol.decode_line(line)
        except protocol.ProtocolError as exc:
            self.send({"type": "error", "message": f"消息不合法：{exc}"})
            return

        mtype = str(msg.get("type", ""))
        try:
            if mtype == "join":
                if self._joined:
                    self.send({"type": "error", "message": "已经加入过了"})
                    return
                self._joined = True
                self.game.handle_join(self, str(msg.get("name", "")))
            elif mtype == "choose":
                self.game.handle_choose(self, str(msg.get("class", "")))
            elif mtype == "ready":
                self.game.handle_ready(self)
            elif mtype == "action":
                self.game.handle_action(self, msg)
            elif mtype == "ping":
                self.send({"type": "pong"})
            else:
                self.send({"type": "error", "message": f"未知消息类型：{mtype}"})
        except Exception:
            log("处理消息时异常：\n" + traceback.format_exc())
            self.send({"type": "error", "message": "服务端处理这条消息时出错了，详见服务端控制台"})


# ------------------------------------------------------------------ 启动
def local_ip_hint() -> list[str]:
    ips: list[str] = []
    try:
        host = socket.gethostname()
        for info in socket.getaddrinfo(host, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return ips


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="way to be lord · 服务端")
    parser.add_argument("--host", default=config.HOST, help="监听地址，默认 0.0.0.0")
    parser.add_argument("--port", type=int, default=config.PORT, help="监听端口，默认 50007")
    parser.add_argument("--seed", type=int, default=None, help="固定随机种子（调试用）")
    parser.add_argument("--classes", default=config.CLASSES_PATH, help="职业配置路径")
    parser.add_argument("--levels", default=config.LEVELS_PATH, help="关卡配置路径")
    args = parser.parse_args(argv)

    _harden_console()

    try:
        classes = levels_mod.load_classes(args.classes)
        levels = levels_mod.load_levels(args.levels)
    except levels_mod.ConfigError as exc:
        print("=" * 66)
        print(" 配置有问题，服务端无法启动")
        print("-" * 66)
        print(str(exc))
        print("=" * 66)
        return 2

    rng = random.Random(args.seed)
    rules.configure(levels["raw"].get("meta", {}))
    log(f"伤害取整口径：{rules.rounding_mode()}"
        + ("（提示词原规则：整数结果再 +1）" if rules.rounding_mode() == "plus_one"
           else "（纯向下取整，较宽松）"))
    game = Game(classes, levels, rng)

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind((args.host, args.port))
    except OSError as exc:
        print(f"端口 {args.port} 绑定失败：{exc}")
        print("可能原因：端口被占用（先关掉旧的 server.py），或权限不足（换一个端口）。")
        return 3
    srv.listen(8)

    log("=" * 52)
    log(f"服务端已启动，监听 {args.host}:{args.port}")
    log(f"职业 {len(classes['classes'])} 个；关卡 {len(levels['floors'])} 层；"
        f"事件 {len(levels['events'])} 个；精英 Boss {len(levels['bosses'])} 个")
    log(f"本机测试：客户端填 127.0.0.1，端口 {args.port}")
    for ip in local_ip_hint():
        log(f"局域网测试：客户端填 {ip}")
    log("等待玩家加入……（Ctrl+C 结束）")
    log("=" * 52)

    try:
        while True:
            try:
                sock, addr = srv.accept()
            except OSError:
                break
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn = ClientConn(sock, addr, game)
            log(f"收到连接：{addr[0]}:{addr[1]}")
            game.add_conn(conn)
            threading.Thread(target=conn.reader_loop, daemon=True,
                             name=f"conn-{addr[1]}").start()
    except KeyboardInterrupt:
        log("收到 Ctrl+C，服务端退出")
    finally:
        try:
            srv.close()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
