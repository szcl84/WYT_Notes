"""数值配平用的无网络模拟器。

直接驱动 server.Game 跑完整局，不走 socket、不渲染界面，
因此几秒内能跑几十上百局，用来测「胜率」这种只能靠统计看出来的东西。

用法：
    python tools/balance.py                                  # 1/2/4 人各 40 局
    python tools/balance.py --players 1 --games 100
    python tools/balance.py --players 1 --games 60 \
        --set 1:enemy_hp=0.45 --set 1:enemy_attack=0.7 --set 1:player_hp=1.6

--set 只是临时覆盖 levels.json 里的 party_scaling，不会改文件；
调好之后把数字抄回 levels.json 的 meta.party_scaling 即可。
"""
from __future__ import annotations

import argparse
import os
import random
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import levels as levels_mod  # noqa: E402
import server  # noqa: E402

server.log = lambda *_a, **_k: None   # 静音服务端日志


class FakeConn:
    """冒充 ClientConn：只要 pid 和 send 就够 handle_action 用了。"""

    def __init__(self) -> None:
        self.pid: int | None = None
        self.messages: list[dict[str, Any]] = []

    def send(self, msg: dict[str, Any]) -> None:
        self.messages.append(msg)

    def close(self) -> None:
        pass


def play_one(cls_cfg: dict[str, Any], lv_cfg: dict[str, Any],
             n_players: int, seed: int, max_steps: int = 6000,
             class_ids: list[str] | None = None) -> dict[str, Any]:
    rng = random.Random(seed)
    game = server.Game(cls_cfg, lv_cfg, rng)
    if class_ids is None:
        class_ids = [c["id"] for c in cls_cfg["classes"]]

    conns: list[FakeConn] = []
    for i in range(n_players):
        conn = FakeConn()
        game.handle_join(conn, f"P{i + 1}")
        game.handle_choose(conn, class_ids[i % len(class_ids)])
        conns.append(conn)
    for conn in conns:
        game.handle_ready(conn)

    steps = 0
    while game.phase == "playing" and steps < max_steps:
        steps += 1
        pid = game.turn_pid
        conn = next((c for c in conns if c.pid == pid), None)
        if conn is None:
            break
        kind = game.prompt_kind
        if kind == "attack":
            game.handle_action(conn, {"action": "attack"})
        elif kind == "roll":
            game.handle_action(conn, {"action": "roll"})
        elif kind == "choose":
            if not game.pending_options:
                break
            game.handle_action(conn, {"action": "choose",
                                      "option": game.pending_options[0]["key"]})
        else:
            break

    return {
        "phase": game.phase,
        "floor": game.floor_index,
        "steps": steps,
        "log": list(game.logs),
    }


def apply_overrides(lv_cfg: dict[str, Any], overrides: list[str]) -> None:
    table = lv_cfg.setdefault("party_scaling", {})
    for raw in overrides:
        try:
            head, value = raw.split("=", 1)
            n, field = head.split(":", 1)
        except ValueError:
            raise SystemExit(f'--set 格式应为 人数:字段=数值，例如 1:enemy_hp=0.45，当前为 {raw!r}')
        if field not in ("enemy_hp", "enemy_attack", "player_hp"):
            raise SystemExit(f"--set 只能设 enemy_hp / enemy_attack / player_hp，当前为 {field!r}")
        table.setdefault(str(int(n)), {})[field] = float(value)


def tune_bases(lv_cfg: dict[str, Any], hp_mult: float,
               atk_mult: float, dc_delta: int, dodge_delta: int = 0) -> None:
    """对全部敌人做一次基准缩放，用来快速试探"基础数值"该怎么定。

    只是内存里的副本，不影响 levels.json。
    """
    if hp_mult == 1.0 and atk_mult == 1.0 and dc_delta == 0 and dodge_delta == 0:
        return

    def fix(spec: dict[str, Any]) -> None:
        spec["hp"] = max(1, int(round(float(spec["hp"]) * hp_mult)))
        spec["attack"] = max(0, int(round(float(spec["attack"]) * atk_mult)))
        if dc_delta:
            spec["hit_dc"] = max(1, min(20, int(spec["hit_dc"]) + dc_delta))
        if dodge_delta:
            spec["dodge_dc"] = max(1, min(20, int(spec["dodge_dc"]) + dodge_delta))
        for m in spec.get("mechanics", []):
            mtype = m.get("type")
            if mtype == "attack_bonus_every_n_turns":
                m["bonus"] = max(1, int(round(float(m["bonus"]) * atk_mult)))
            elif mtype in ("on_dodge_fail_extra_damage", "on_player_nat1_damage"):
                m["value"] = max(1, int(round(float(m["value"]) * atk_mult)))
            elif mtype == "aoe_d20_check_every_n_turns":
                m["damage"] = max(1, int(round(float(m["damage"]) * atk_mult)))
            elif mtype == "revive_once_at_hp":
                m["hp"] = max(1, int(round(float(m["hp"]) * hp_mult)))

    for spec in lv_cfg["battles"].values():
        fix(spec)
    for spec in lv_cfg["bosses"].values():
        fix(spec)
    for spec in lv_cfg["final_boss"]["phases"]:
        fix(spec)


def verdict(rate: float) -> str:
    if rate >= 0.92:
        return "太容易"
    if rate >= 0.75:
        return "偏易"
    if rate >= 0.45:
        return "中等"
    if rate >= 0.2:
        return "偏难"
    return "太难"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="way to be lord · 数值配平模拟器")
    ap.add_argument("--players", default="1,2,4", help="逗号分隔的人数，如 1,2,4")
    ap.add_argument("--games", type=int, default=40, help="每种人数跑多少局")
    ap.add_argument("--seed", type=int, default=1000, help="起始随机种子")
    ap.add_argument("--set", action="append", default=[], metavar="N:FIELD=V",
                    help="临时覆盖缩放系数，可重复，如 1:enemy_hp=0.45")
    ap.add_argument("--enemy-hp-mult", type=float, default=1.0,
                    help="临时把全部敌人血量乘以该系数（试基础数值用）")
    ap.add_argument("--enemy-atk-mult", type=float, default=1.0,
                    help="临时把全部敌人攻击乘以该系数")
    ap.add_argument("--hit-dc-delta", type=int, default=0,
                    help="临时给全部敌人的命中难度加减该值（负数=玩家更容易打中）")
    ap.add_argument("--dodge-dc-delta", type=int, default=0,
                    help="临时给全部敌人的闪避难度加减该值（负数=玩家更容易闪开）")
    ap.add_argument("--class", dest="class_id", default=None,
                    help="固定全员使用该职业 id")
    ap.add_argument("--log", action="store_true", help="额外打印一局失败局的末尾日志")
    args = ap.parse_args(argv)

    cls_cfg = levels_mod.load_classes()
    lv_cfg = levels_mod.load_levels()
    apply_overrides(lv_cfg, args.set)
    tune_bases(lv_cfg, args.enemy_hp_mult, args.enemy_atk_mult,
               args.hit_dc_delta, args.dodge_dc_delta)

    all_ids = [c["id"] for c in cls_cfg["classes"]]
    name_of = {c["id"]: c["name"] for c in cls_cfg["classes"]}

    sizes = [int(x) for x in str(args.players).split(",") if x.strip()]
    print("=" * 72)
    if lv_cfg.get("party_scaling"):
        for n, sc in sorted(lv_cfg["party_scaling"].items(), key=lambda kv: int(kv[0])):
            print(f"  缩放 {n} 人：敌人血量 ×{sc.get('enemy_hp', 1):g}"
                  f"、攻击 ×{sc.get('enemy_attack', 1):g}"
                  f"、自身血量 ×{sc.get('player_hp', 1):g}")
    else:
        print("  缩放：未配置（全部 ×1.0）")
    if (args.enemy_hp_mult, args.enemy_atk_mult, args.hit_dc_delta, args.dodge_dc_delta) \
            != (1.0, 1.0, 0, 0):
        print(f"  临时基础调整：血量 ×{args.enemy_hp_mult:g}、攻击 ×{args.enemy_atk_mult:g}"
              f"、命中难度 {args.hit_dc_delta:+d}、闪避难度 {args.dodge_dc_delta:+d}")
    print("=" * 72)

    def batch(n: int, class_ids: list[str] | None) -> tuple[int, dict[int, int], list[str]]:
        wins = 0
        floors: dict[int, int] = {}
        last_log: list[str] = []
        for i in range(args.games):
            res = play_one(cls_cfg, lv_cfg, n, args.seed + i, class_ids=class_ids)
            if res["phase"] == "victory":
                wins += 1
            else:
                floors[res["floor"]] = floors.get(res["floor"], 0) + 1
                last_log = res["log"]
        return wins, floors, last_log

    def report(tag: str, wins: int, floors: dict[int, int], games: int) -> float:
        rate = wins / games if games else 0.0
        where = "、".join(f"第{f + 1}层×{c}" for f, c in sorted(floors.items())) or "—"
        print(f"{tag}通关 {wins}/{games}（{rate * 100:5.1f}%）"
              f"  评定：{verdict(rate)}   阵亡分布：{where}")
        return rate

    for n in sizes:
        if n == 1 and args.class_id is None:
            rates = []
            for cid in all_ids:
                wins, floors, last_log = batch(1, [cid])
                rates.append(report(f"1 人 / {name_of[cid]:<4}", wins, floors, args.games))
                if args.log and last_log:
                    print("  ---- 末局最后 8 行 ----")
                    for line in last_log[-8:]:
                        print("   " + line)
            avg = sum(rates) / len(rates) if rates else 0.0
            print(f"1 人平均：{avg * 100:5.1f}%  评定：{verdict(avg)}")
        else:
            ids = [args.class_id] if args.class_id else all_ids
            wins, floors, last_log = batch(n, ids)
            report(f"{n} 人", wins, floors, args.games)
            if args.log and last_log:
                print("  ---- 末局最后 10 行 ----")
                for line in last_log[-10:]:
                    print("   " + line)
        print("-" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
