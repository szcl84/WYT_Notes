"""读取并校验 classes.json / levels.json。

设计原则：
- 所有数值来自 JSON，代码里不出现任何具体职业/Boss/事件的名字与数字。
- 校验失败一律抛 ConfigError，带明确的中文提示，服务端捕获后打印并退出。
"""
from __future__ import annotations

import json
import os
from typing import Any

import config

# 事件种类
EVENT_KINDS = {"check", "choice", "rest"}
FLOOR_KINDS = {"normal", "elite", "final"}

# 效果类型
EFFECT_TYPES = {"stat_buff", "heal", "damage", "loot", "none"}
EFFECT_TARGETS = {"actor", "team"}
BUFF_STATS = {"armor", "attack"}
BUFF_SCOPES = {"run", "floor"}

# Boss 机制类型——新增机制时，rules.BossRuntime 与这里要一起加
MECHANIC_TYPES = {
    "on_dodge_fail_extra_damage",
    "on_player_nat1_damage",
    "attack_bonus_every_n_turns",
    "hit_dc_bonus_below_hp_pct",
    "dc_mod_below_hp_pct",
    "revive_once_at_hp",
    "aoe_d20_check_every_n_turns",
    "attack_bonus_below_hp_pct",
}


class ConfigError(Exception):
    """配置文件缺失、格式错误或数值非法。"""


# ------------------------------------------------------------------ 通用读取
def _read_json(path: str, label: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        raise ConfigError(
            f"找不到 {label}：{path}\n"
            f"请确认文件与 server.py 在同一个目录下（当前目录：{config.BASE_DIR}）。"
        )
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"{label} 不是合法的 JSON：第 {exc.lineno} 行第 {exc.colno} 列——{exc.msg}\n"
            f"常见原因：多了一个逗号、少了引号、用了中文标点。"
        ) from exc
    except OSError as exc:
        raise ConfigError(f"无法读取 {label}：{exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{label} 的顶层必须是一个 JSON 对象 {{...}}")
    return data


def _need(data: dict[str, Any], key: str, label: str, typ: type | tuple[type, ...]):
    if key not in data:
        raise ConfigError(f"{label} 缺少字段 “{key}”")
    value = data[key]
    if not isinstance(value, typ):
        raise ConfigError(
            f"{label} 的字段 “{key}” 类型不对：应为 {typ}，实际是 {type(value).__name__}"
        )
    return value


def _need_int(data: dict[str, Any], key: str, label: str, lo: int | None = None, hi: int | None = None) -> int:
    value = _need(data, key, label, int)
    if isinstance(value, bool):  # bool 是 int 的子类，要排除
        raise ConfigError(f"{label} 的字段 “{key}” 应为整数，实际是布尔值")
    if lo is not None and value < lo:
        raise ConfigError(f"{label} 的字段 “{key}” 不能小于 {lo}（当前 {value}）")
    if hi is not None and value > hi:
        raise ConfigError(f"{label} 的字段 “{key}” 不能大于 {hi}（当前 {value}）")
    return value


# ------------------------------------------------------------------ 效果校验
def _validate_effects(effects: Any, label: str, items: dict[str, Any]) -> None:
    if effects is None:
        return
    if not isinstance(effects, list):
        raise ConfigError(f"{label} 的 effects 必须是数组")
    for i, eff in enumerate(effects, 1):
        where = f"{label} 第 {i} 个效果"
        if not isinstance(eff, dict):
            raise ConfigError(f"{where} 必须是对象")
        etype = _need(eff, "type", where, str)
        if etype not in EFFECT_TYPES:
            raise ConfigError(f"{where} 的 type “{etype}” 不认识，可选：{sorted(EFFECT_TYPES)}")
        if etype == "none":
            continue
        if etype in ("stat_buff", "heal", "damage"):
            target = _need(eff, "target", where, str)
            if target not in EFFECT_TARGETS:
                raise ConfigError(f"{where} 的 target “{target}” 不认识，可选：{sorted(EFFECT_TARGETS)}")
            _need_int(eff, "value", where, 0)
        if etype == "stat_buff":
            stat = _need(eff, "stat", where, str)
            if stat not in BUFF_STATS:
                raise ConfigError(f"{where} 的 stat “{stat}” 不认识，可选：{sorted(BUFF_STATS)}")
            scope = eff.get("scope", "run")
            if scope not in BUFF_SCOPES:
                raise ConfigError(f"{where} 的 scope “{scope}” 不认识，可选：{sorted(BUFF_SCOPES)}")
        if etype == "loot":
            item = _need(eff, "item", where, str)
            if item not in items:
                raise ConfigError(f"{where} 引用了不存在的道具 “{item}”")


# ------------------------------------------------------------------ 职业
def load_classes(path: str = config.CLASSES_PATH) -> dict[str, Any]:
    data = _read_json(path, "classes.json")
    classes = _need(data, "classes", "classes.json", list)
    if not classes:
        raise ConfigError("classes.json 里的 classes 不能为空")

    seen: set[str] = set()
    for i, c in enumerate(classes, 1):
        label = f"classes.json 第 {i} 个职业"
        if not isinstance(c, dict):
            raise ConfigError(f"{label} 必须是对象")
        cid = _need(c, "id", label, str).strip()
        if not cid:
            raise ConfigError(f"{label} 的 id 不能为空")
        if cid in seen:
            raise ConfigError(f"classes.json 里职业 id “{cid}” 重复")
        seen.add(cid)
        _need(c, "name", label, str)
        _need_int(c, "hp", label, 1)
        _need_int(c, "attack", label, 0)
        _need_int(c, "dexterity", label, 0)
        _need_int(c, "armor", label, 0)

    return {
        "raw": data,
        "classes": classes,
        "by_id": {c["id"]: c for c in classes},
    }


# ------------------------------------------------------------------ 关卡
_SCALE_FIELDS = ("enemy_hp", "enemy_attack", "player_hp")


def _parse_party_scaling(meta: dict[str, Any]) -> dict[str, dict[str, float]]:
    """解析 meta.party_scaling：{人数: {enemy_hp, enemy_attack, player_hp}}。"""
    raw = meta.get("party_scaling")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ConfigError(
            "levels.json 的 meta.party_scaling 必须是对象，键为人数、值为缩放系数"
        )
    out: dict[str, dict[str, float]] = {}
    for key, spec in raw.items():
        try:
            n = int(str(key).strip())
        except ValueError:
            raise ConfigError(
                f"levels.json 的 meta.party_scaling 键必须是人数（整数），当前为 {key!r}"
            ) from None
        if not (1 <= n <= 8):
            raise ConfigError(f"levels.json 的 meta.party_scaling 人数需在 1~8，当前为 {n}")
        if not isinstance(spec, dict):
            raise ConfigError(f'levels.json 的 meta.party_scaling["{n}"] 必须是对象')
        entry: dict[str, float] = {}
        for fname in _SCALE_FIELDS:
            if fname not in spec:
                continue
            value = spec[fname]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ConfigError(
                    f'levels.json 的 meta.party_scaling["{n}"].{fname} 必须是数字，'
                    f"当前为 {value!r}"
                )
            if not (0.05 <= float(value) <= 5.0):
                raise ConfigError(
                    f'levels.json 的 meta.party_scaling["{n}"].{fname} 需在 0.05~5 之间，'
                    f"当前为 {value}"
                )
            entry[fname] = float(value)
        out[str(n)] = entry
    return out


def load_levels(path: str = config.LEVELS_PATH) -> dict[str, Any]:
    data = _read_json(path, "levels.json")
    meta = data.get("meta", {}) if isinstance(data.get("meta", {}), dict) else {}
    min_players = meta.get("min_players", 1)
    max_players = meta.get("max_players", 4)
    if not (isinstance(min_players, int) and isinstance(max_players, int)):
        raise ConfigError("levels.json 的 meta.min_players / max_players 必须是整数")
    if not (1 <= min_players <= max_players <= 8):
        raise ConfigError(
            f"levels.json 的 meta 不合理：需要 1 ≤ min_players ≤ max_players ≤ 8，"
            f"当前 min={min_players} max={max_players}"
        )
    rounding = str(meta.get("damage_rounding", "plus_one")).strip().lower()
    if rounding not in ("plus_one", "floor"):
        raise ConfigError(
            f"levels.json 的 meta.damage_rounding 只能是 \"plus_one\" 或 \"floor\"，"
            f"当前为 {rounding!r}"
        )
    party_scaling = _parse_party_scaling(meta)

    items = _need(data, "items", "levels.json", dict)
    events = _need(data, "events", "levels.json", dict)
    battles = _need(data, "battles", "levels.json", dict)
    bosses = _need(data, "bosses", "levels.json", dict)
    floors = _need(data, "floors", "levels.json", list)

    if not events:
        raise ConfigError("levels.json 的 events 不能为空")
    if not floors:
        raise ConfigError("levels.json 的 floors 不能为空")

    # ---- 道具
    for iid, item in items.items():
        label = f"levels.json 道具 “{iid}”"
        if not isinstance(item, dict):
            raise ConfigError(f"{label} 必须是对象")
        _need(item, "name", label, str)
        mult = item.get("attack_multiplier", 1.0)
        if not isinstance(mult, (int, float)) or mult < 1:
            raise ConfigError(f"{label} 的 attack_multiplier 必须是不小于 1 的数字")

    # ---- 事件
    for eid, ev in events.items():
        label = f"levels.json 事件 “{eid}”"
        if not isinstance(ev, dict):
            raise ConfigError(f"{label} 必须是对象")
        _need(ev, "name", label, str)
        kind = _need(ev, "kind", label, str)
        if kind not in EVENT_KINDS:
            raise ConfigError(f"{label} 的 kind “{kind}” 不认识，可选：{sorted(EVENT_KINDS)}")
        _need(ev, "text", label, str)

        if kind == "check":
            _need_int(ev, "dc", label, 1, 20)
            for branch in ("success", "failure"):
                br = _need(ev, branch, label, dict)
                _need(br, "text", f"{label}.{branch}", str)
                _validate_effects(br.get("effects"), f"{label}.{branch}", items)
        elif kind == "choice":
            options = _need(ev, "options", label, list)
            if not options:
                raise ConfigError(f"{label} 是选择事件，options 不能为空")
            keys = set()
            for j, opt in enumerate(options, 1):
                olabel = f"{label} 选项 {j}"
                if not isinstance(opt, dict):
                    raise ConfigError(f"{olabel} 必须是对象")
                key = _need(opt, "key", olabel, str)
                if key in keys:
                    raise ConfigError(f"{label} 的选项 key “{key}” 重复")
                keys.add(key)
                _need(opt, "label", olabel, str)
                if "roll" in opt:
                    roll = _need(opt, "roll", olabel, dict)
                    _need_int(roll, "dc", f"{olabel}.roll", 1, 20)
                    for branch in ("success", "failure"):
                        br = _need(roll, branch, f"{olabel}.roll", dict)
                        _need(br, "text", f"{olabel}.roll.{branch}", str)
                        _validate_effects(br.get("effects"), f"{olabel}.roll.{branch}", items)
                    if "effects" in opt:
                        raise ConfigError(f"{olabel} 不能同时有 effects 与 roll，二者选一")
                else:
                    _validate_effects(opt.get("effects"), olabel, items)
        else:  # rest
            _validate_effects(ev.get("effects"), label, items)

    # ---- 普通战斗与 Boss
    def _validate_combatant(spec: dict[str, Any], label: str) -> None:
        if not isinstance(spec, dict):
            raise ConfigError(f"{label} 必须是对象")
        _need(spec, "name", label, str)
        _need_int(spec, "hp", label, 1)
        _need_int(spec, "attack", label, 0)
        _need_int(spec, "hit_dc", label, 1, 20)
        _need_int(spec, "dodge_dc", label, 1, 20)
        mechs = spec.get("mechanics", [])
        if not isinstance(mechs, list):
            raise ConfigError(f"{label} 的 mechanics 必须是数组")
        for k, m in enumerate(mechs, 1):
            mlabel = f"{label} 第 {k} 个机制"
            if not isinstance(m, dict):
                raise ConfigError(f"{mlabel} 必须是对象")
            mtype = _need(m, "type", mlabel, str)
            if mtype not in MECHANIC_TYPES:
                raise ConfigError(
                    f"{mlabel} 的 type “{mtype}” 不认识。\n"
                    f"已支持：{sorted(MECHANIC_TYPES)}"
                )
            if mtype in ("on_dodge_fail_extra_damage", "on_player_nat1_damage"):
                _need_int(m, "value", mlabel, 1)
            elif mtype == "attack_bonus_every_n_turns":
                _need_int(m, "every", mlabel, 1)
                _need_int(m, "bonus", mlabel, 1)
                dur = m.get("duration_turns", 1)
                if not isinstance(dur, int) or dur < 1:
                    raise ConfigError(f"{mlabel} 的 duration_turns 必须是不小于 1 的整数")
            elif mtype == "hit_dc_bonus_below_hp_pct":
                _need_int(m, "pct", mlabel, 1, 99)
                _need_int(m, "bonus", mlabel, 1)
            elif mtype == "dc_mod_below_hp_pct":
                _need_int(m, "pct", mlabel, 1, 99)
                for key in ("hit_dc", "dodge_dc"):
                    if key in m and not isinstance(m[key], int):
                        raise ConfigError(f"{mlabel} 的 {key} 必须是整数（可正可负）")
            elif mtype == "revive_once_at_hp":
                _need_int(m, "hp", mlabel, 1)
            elif mtype == "aoe_d20_check_every_n_turns":
                _need_int(m, "every", mlabel, 1)
                _need_int(m, "threshold", mlabel, 1, 20)
                _need_int(m, "damage", mlabel, 1)
            elif mtype == "attack_bonus_below_hp_pct":
                _need_int(m, "pct", mlabel, 1, 99)
                _need_int(m, "bonus", mlabel, 1)

    for bid, spec in battles.items():
        _validate_combatant(spec, f"levels.json 普通战斗 “{bid}”")

    for bid, spec in bosses.items():
        _validate_combatant(spec, f"levels.json 精英 Boss “{bid}”")

    final_boss = data.get("final_boss")
    if final_boss is None:
        raise ConfigError("levels.json 缺少 final_boss（第五层首领）")
    if not isinstance(final_boss, dict):
        raise ConfigError("levels.json 的 final_boss 必须是对象")
    _need(final_boss, "name", "levels.json final_boss", str)
    phases = _need(final_boss, "phases", "levels.json final_boss", list)
    if len(phases) < 1:
        raise ConfigError("levels.json 的 final_boss.phases 至少要有一个阶段")
    for i, ph in enumerate(phases, 1):
        _validate_combatant(ph, f"levels.json final_boss 第 {i} 阶段")

    # ---- 楼层
    for i, fl in enumerate(floors, 1):
        label = f"levels.json 第 {i} 层"
        if not isinstance(fl, dict):
            raise ConfigError(f"{label} 必须是对象")
        _need_int(fl, "floor", label, 1, 99)
        _need(fl, "name", label, str)
        kind = _need(fl, "kind", label, str)
        if kind not in FLOOR_KINDS:
            raise ConfigError(f"{label} 的 kind “{kind}” 不认识，可选：{sorted(FLOOR_KINDS)}")

        ec = _need(fl, "event_count", label, list)
        if len(ec) != 2 or not all(isinstance(x, int) for x in ec):
            raise ConfigError(f"{label} 的 event_count 必须形如 [1, 2]")
        if not (0 <= ec[0] <= ec[1] <= 6):
            raise ConfigError(f"{label} 的 event_count 不合理：需要 0 ≤ 小值 ≤ 大值 ≤ 6，当前 {ec}")

        pool = fl.get("event_pool", [])
        if not isinstance(pool, list) or not pool:
            raise ConfigError(f"{label} 的 event_pool 不能为空")
        for eid in pool:
            if eid not in events:
                raise ConfigError(f"{label} 的 event_pool 引用了不存在的事件 “{eid}”")

        if kind == "normal":
            bp = fl.get("battle_pool", [])
            if not isinstance(bp, list) or not bp:
                raise ConfigError(f"{label} 是普通层，battle_pool 不能为空")
            for bid in bp:
                if bid not in battles:
                    raise ConfigError(f"{label} 的 battle_pool 引用了不存在的战斗 “{bid}”")
        elif kind == "elite":
            bp = fl.get("boss_pool", [])
            if not isinstance(bp, list) or not bp:
                raise ConfigError(f"{label} 是精英层，boss_pool 不能为空")
            for bid in bp:
                if bid not in bosses:
                    raise ConfigError(f"{label} 的 boss_pool 引用了不存在的 Boss “{bid}”")

    return {
        "raw": data,
        "items": items,
        "events": events,
        "battles": battles,
        "bosses": bosses,
        "final_boss": final_boss,
        "floors": floors,
        "min_players": min_players,
        "max_players": max_players,
        "party_scaling": party_scaling,
    }


def load_all() -> tuple[dict[str, Any], dict[str, Any]]:
    """一次加载两份配置，任一失败就抛 ConfigError。"""
    return load_classes(), load_levels()


if __name__ == "__main__":
    # 直接运行本文件可当作"配置自检"
    try:
        cls, lv = load_all()
    except ConfigError as exc:
        print(f"[配置错误] {exc}")
        raise SystemExit(2)
    print(f"classes.json 正常：{len(cls['classes'])} 个职业")
    print(f"levels.json 正常：{len(lv['floors'])} 层、{len(lv['events'])} 个事件、"
          f"{len(lv['battles'])} 场普通战斗、{len(lv['bosses'])} 个精英 Boss")
    if lv["party_scaling"]:
        table = "、".join(
            f"{n} 人 hp×{v.get('enemy_hp', 1):g}/atk×{v.get('enemy_attack', 1):g}"
            f"/自身hp×{v.get('player_hp', 1):g}"
            for n, v in sorted(lv["party_scaling"].items(), key=lambda kv: int(kv[0]))
        )
        print(f"  人数缩放：{table}")
