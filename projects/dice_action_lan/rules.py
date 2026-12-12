"""判定核心：骰子、命中、闪避、伤害取整、分赃、Boss 机制。

本文件不含任何具体 Boss 的名字或数字——所有机制都由 levels.json 的
mechanics 字段驱动，这里只负责"解释"机制类型。
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Iterable

DICE = 20

# 取整口径：'plus_one' 为提示词锁定的规则（整数结果再 +1）；
# 'floor' 为纯向下取整（更宽松）。由 levels.json 的 meta.damage_rounding 决定。
_ROUNDING: str = "plus_one"


def configure(meta: dict) -> None:
    """按 levels.json 的 meta 配置取整口径。"""
    global _ROUNDING
    mode = str(meta.get("damage_rounding", "plus_one")).strip().lower()
    if mode not in ("plus_one", "floor"):
        raise ValueError(f"meta.damage_rounding 只能是 plus_one 或 floor，收到 {mode!r}")
    _ROUNDING = mode


def rounding_mode() -> str:
    return _ROUNDING


# ------------------------------------------------------------------ 骰子
def roll_d20(rng: random.Random) -> int:
    return rng.randint(1, DICE)


def is_nat20(value: int) -> bool:
    return value == DICE


def is_nat1(value: int) -> bool:
    return value == 1


# ------------------------------------------------------------------ 取整
def floor_or_plus_one(value: float) -> int:
    """提示词锁定的取整规则：向下取整；若取整后与原数相等（没丢小数）则 +1。

    这条规则会让"整数结果"额外 +1，目的是让加成永远至少产生 1 点效果。
    例：3 × 2 = 6.0 → 取整 6，与 6.0 相等 → 7。

    若把 levels.json 的 meta.damage_rounding 改成 "floor"，则不做这一步 +1。
    """
    v = math.floor(value)
    if _ROUNDING == "plus_one" and float(v) == float(value):
        v += 1
    return v


def scale_damage(base: int, multiplier: float = 1.0) -> int:
    """把攻击值乘上倍率（含碎片与暴击），最后统一取整一次。

    multiplier == 1.0 时不做任何加成，直接返回原值，避免平白 +1。
    """
    if abs(multiplier - 1.0) < 1e-9:
        return max(0, int(base))
    return max(0, floor_or_plus_one(base * multiplier))


def dodge_damage(boss_attack: int, armor: int) -> int:
    """闪避失败时的掉血：Boss 攻击 − 护甲，再按取整规则处理。"""
    raw = boss_attack - armor
    if raw < 0:
        return 0
    if raw == 0:
        return max(0, floor_or_plus_one(0.0))
    return max(0, floor_or_plus_one(float(raw)))


# ------------------------------------------------------------------ 结果结构
@dataclass
class HitResult:
    roll: int
    dc: int
    hit: bool
    crit: bool          # 自然 20：必中且伤害 ×2
    fumble: bool        # 自然 1：必失


@dataclass
class DodgeResult:
    roll: int
    dc: int
    dodged: bool
    crit_dodge: bool    # 自然 20：必闪
    fumble: bool        # 自然 1：必中且伤害 ×2


def resolve_hit(rng: random.Random, hit_dc: int) -> HitResult:
    roll = roll_d20(rng)
    if is_nat20(roll):
        return HitResult(roll, hit_dc, True, True, False)
    if is_nat1(roll):
        return HitResult(roll, hit_dc, False, False, True)
    return HitResult(roll, hit_dc, roll >= hit_dc, False, False)


def resolve_dodge(rng: random.Random, dodge_dc_minus_dex: int) -> DodgeResult:
    roll = roll_d20(rng)
    if is_nat20(roll):
        return DodgeResult(roll, dodge_dc_minus_dex, True, True, False)
    if is_nat1(roll):
        return DodgeResult(roll, dodge_dc_minus_dex, False, False, True)
    return DodgeResult(roll, dodge_dc_minus_dex, roll >= dodge_dc_minus_dex, False, False)


# ------------------------------------------------------------------ 分赃
@dataclass
class LootResult:
    winner_pid: int | None
    rolls: dict[int, int]
    tie_breaks: list[str] = field(default_factory=list)


def roll_loot(
    participants: Iterable[tuple[int, int]],
    rng: random.Random,
) -> LootResult:
    """分赃掷骰。participants 为 (pid, dexterity) 序列。

    规则：各掷 D20，点数最大者得；平局灵巧高者得；仍平局则重掷。
    """
    pool = list(participants)
    if not pool:
        return LootResult(None, {}, ["没有可参与分赃的玩家"])
    dex = {pid: d for pid, d in pool}

    total_rolls: dict[int, int] = {}
    tie_notes: list[str] = []
    current = [pid for pid, _ in pool]
    guard = 0

    while True:
        guard += 1
        if guard > 200:  # 极端情况（几乎不可能）兜底，避免死循环
            fallback = rng.choice(current)
            tie_notes.append("重掷次数过多，按随机定夺")
            return LootResult(fallback, total_rolls, tie_notes)

        rolls = {pid: roll_d20(rng) for pid in current}
        total_rolls.update(rolls)
        best = max(rolls.values())
        top = [pid for pid, r in rolls.items() if r == best]

        if len(top) == 1:
            return LootResult(top[0], total_rolls, tie_notes)

        # 平局：比灵巧
        best_dex = max(dex[pid] for pid in top)
        by_dex = [pid for pid in top if dex[pid] == best_dex]
        if len(by_dex) == 1:
            tie_notes.append(
                f"点数并列 {best}，按灵巧定夺（{dex[by_dex[0]]} 最高）"
            )
            return LootResult(by_dex[0], total_rolls, tie_notes)

        tie_notes.append(f"点数与灵巧皆并列（{best} / 灵巧 {best_dex}），重掷")
        current = by_dex


# ------------------------------------------------------------------ Boss 运行时
class BossRuntime:
    """按 mechanics 配置计算命中难度、闪避难度、攻击值与回合效果。

    新增机制时，只需在 levels.MECHANIC_TYPES 与本类的分支里各加一处。
    """

    def __init__(self, spec: dict[str, Any], phase_index: int = 0) -> None:
        self.spec = spec
        self.phase_index = phase_index
        self.name: str = spec["name"]
        self.max_hp: int = int(spec["hp"])
        self.hp: int = self.max_hp
        self.round_no: int = 1
        self.mechanics: list[dict[str, Any]] = list(spec.get("mechanics", []))

        self.flags: set[str] = set()          # 一次性机制的标记
        self._timed: list[tuple[int, int, str]] = []   # (到期回合, 加成, 名称)
        self._perm_attack: int = 0
        self._hit_dc_delta: int = 0
        self._dodge_dc_delta: int = 0
        self.revived: bool = False

        self._apply_threshold_effects()       # 初始就可能已满足条件（血量满一般不满足）

    # ---------------- 派生数值
    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def hp_pct(self) -> float:
        return 100.0 * self.hp / self.max_hp if self.max_hp else 0.0

    def attack_value(self) -> int:
        timed = sum(bonus for expire, bonus, _ in self._timed if expire >= self.round_no)
        return max(0, int(self.spec["attack"]) + self._perm_attack + timed)

    def hit_dc(self) -> int:
        return int(self.spec["hit_dc"]) + self._hit_dc_delta

    def dodge_dc(self) -> int:
        return int(self.spec["dodge_dc"]) + self._dodge_dc_delta

    def active_timed_names(self) -> list[str]:
        return [
            name for expire, bonus, name in self._timed
            if expire >= self.round_no and bonus
        ]

    # ---------------- 回合
    def begin_round(self, round_no: int) -> list[str]:
        """回合开始时刷新临时加成，返回需要写进日志的说明。"""
        self.round_no = round_no
        notes: list[str] = []
        # 清掉过期
        self._timed = [(e, b, n) for (e, b, n) in self._timed if e >= round_no]

        for m in self.mechanics:
            if m["type"] != "attack_bonus_every_n_turns":
                continue
            every = int(m["every"])
            if every <= 0 or round_no % every != 0:
                continue
            dur = int(m.get("duration_turns", 1))
            expire = round_no + dur - 1
            self._timed.append((expire, int(m["bonus"]), m.get("name", "强化")))
            notes.append(
                f"【{m.get('name', '强化')}】第 {round_no} 回合：攻击 +{m['bonus']}"
                + (f"（持续 {dur} 回合）" if dur > 1 else "")
            )
        return notes

    # ---------------- 受击
    def take_damage(self, amount: int) -> list[str]:
        """扣血，处理"首次归零复活"与血量阈值机制。返回日志。"""
        notes: list[str] = []
        if amount <= 0 or not self.alive:
            return notes
        self.hp -= amount
        notes.extend(self._try_revive())
        if self.alive:
            notes.extend(self._apply_threshold_effects())
        return notes

    def _try_revive(self) -> list[str]:
        if self.hp > 0:
            return []
        for m in self.mechanics:
            if m["type"] != "revive_once_at_hp":
                continue
            key = f"revive:{m.get('id', 'revive')}"
            if key in self.flags or self.revived:
                continue
            self.flags.add(key)
            self.revived = True
            self.hp = int(m["hp"])
            return [f"【{m.get('name', '不屈')}】{self.name} 倒下后又站了起来，回复 {self.hp} 点血！"]
        return []

    def _apply_threshold_effects(self) -> list[str]:
        """处理"血量首次低于 X%"类机制。一次性触发，之后长期有效。"""
        notes: list[str] = []
        pct = self.hp_pct

        for m in self.mechanics:
            mtype = m["type"]
            key_base = m.get("id", mtype)

            if mtype == "hit_dc_bonus_below_hp_pct":
                key = f"{key_base}:{m['pct']}"
                if pct < float(m["pct"]) and key not in self.flags:
                    self.flags.add(key)
                    self._hit_dc_delta += int(m["bonus"])
                    notes.append(
                        f"【{m.get('name', '强化')}】{self.name} 血量低于 {m['pct']}%，"
                        f"命中难度 +{m['bonus']}（现为 {self.hit_dc()}）"
                    )

            elif mtype == "dc_mod_below_hp_pct":
                key = f"{key_base}:{m['pct']}"
                if pct < float(m["pct"]) and key not in self.flags:
                    self.flags.add(key)
                    self._hit_dc_delta += int(m.get("hit_dc", 0))
                    self._dodge_dc_delta += int(m.get("dodge_dc", 0))
                    notes.append(
                        f"【{m.get('name', '强化')}】{self.name} 血量低于 {m['pct']}%，"
                        f"命中难度 {self.hit_dc()}、闪避难度 {self.dodge_dc()}"
                    )

            elif mtype == "attack_bonus_below_hp_pct":
                key = f"{key_base}:{m['pct']}"
                if pct < float(m["pct"]) and key not in self.flags:
                    self.flags.add(key)
                    self._perm_attack += int(m["bonus"])
                    notes.append(
                        f"【{m.get('name', '强化')}】{self.name} 血量低于 {m['pct']}%，"
                        f"攻击 +{m['bonus']}（现为 {self.attack_value()}）"
                    )
        return notes

    # ---------------- 机制查询
    def dodge_fail_extra(self) -> tuple[int, str]:
        """闪避失败时的额外伤害（不受护甲减免，也不吃自然 1 的 ×2）。"""
        total = 0
        names: list[str] = []
        for m in self.mechanics:
            if m["type"] == "on_dodge_fail_extra_damage":
                total += int(m["value"])
                names.append(m.get("name", "额外伤害"))
        return total, "、".join(names)

    def nat1_hit_penalty(self) -> tuple[int, str]:
        """玩家命中掷出自然 1 时，该玩家额外受到的伤害。"""
        total = 0
        names: list[str] = []
        for m in self.mechanics:
            if m["type"] == "on_player_nat1_damage":
                total += int(m["value"])
                names.append(m.get("name", "反噬"))
        return total, "、".join(names)

    def aoe_mechanics(self) -> list[dict[str, Any]]:
        """本回合生效的"全体掷骰"机制。"""
        out: list[dict[str, Any]] = []
        for m in self.mechanics:
            if m["type"] != "aoe_d20_check_every_n_turns":
                continue
            every = int(m["every"])
            if every > 0 and self.round_no % every == 0:
                out.append(m)
        return out

    # ---------------- 上报给客户端
    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "hp": max(0, self.hp),
            "max_hp": self.max_hp,
            "attack": self.attack_value(),
            "hit_dc": self.hit_dc(),
            "dodge_dc": self.dodge_dc(),
            "round": self.round_no,
            "phase_index": self.phase_index,
            "mechanics": [m.get("name", m["type"]) for m in self.mechanics],
            "active": self.active_timed_names(),
        }
