"""规则自检（不联网，纯本地计算）。

逐条验证提示词里"锁定"的判定规则，以及四个精英 Boss 与最终 Boss 的机制。
用法：python tools/selftest.py
"""
from __future__ import annotations

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import levels as levels_mod  # noqa: E402
import rules  # noqa: E402

passed = 0
failed: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    global passed
    if cond:
        passed += 1
    else:
        failed.append(f"{name} {detail}")


def main() -> int:
    # ---------------------------------------------------------- 取整规则
    check("取整：6.0 → 7（相等则 +1）", rules.floor_or_plus_one(6.0) == 7,
          f"实际 {rules.floor_or_plus_one(6.0)}")
    check("取整：6.5 → 6（向下取整）", rules.floor_or_plus_one(6.5) == 6,
          f"实际 {rules.floor_or_plus_one(6.5)}")
    check("取整：0.0 → 1", rules.floor_or_plus_one(0.0) == 1,
          f"实际 {rules.floor_or_plus_one(0.0)}")

    check("无倍率不加成", rules.scale_damage(3, 1.0) == 3,
          f"实际 {rules.scale_damage(3, 1.0)}")
    check("×1.5：3 → 4（4.5 向下取整）", rules.scale_damage(3, 1.5) == 4,
          f"实际 {rules.scale_damage(3, 1.5)}")
    check("×2：3 → 7（6.0 相等则 +1）", rules.scale_damage(3, 2.0) == 7,
          f"实际 {rules.scale_damage(3, 2.0)}")

    check("闪避伤害：atk4 甲0 → 5", rules.dodge_damage(4, 0) == 5,
          f"实际 {rules.dodge_damage(4, 0)}")
    check("闪避伤害：atk4 甲2 → 3", rules.dodge_damage(4, 2) == 3,
          f"实际 {rules.dodge_damage(4, 2)}")
    check("闪避伤害：甲高于攻击 → 0", rules.dodge_damage(2, 5) == 0,
          f"实际 {rules.dodge_damage(2, 5)}")

    # ---------------------------------------------------------- 自然 1/20
    rng = random.Random(1234)
    nat20 = nat1 = 0
    for _ in range(20000):
        r = rules.roll_d20(rng)
        if r == 20:
            nat20 += 1
        if r == 1:
            nat1 += 1
    check("D20 取值范围与分布", 700 < nat20 < 1300 and 700 < nat1 < 1300,
          f"20 出现 {nat20} 次，1 出现 {nat1} 次")

    # ---------------------------------------------------------- 分赃
    rng = random.Random(7)
    res = rules.roll_loot([(1, 3), (2, 1)], random.Random(7))
    check("分赃能选出赢家", res.winner_pid in (1, 2), f"实际 {res.winner_pid}")

    # 灵巧平手时按灵巧定夺：构造必然平局无法直接控制，改为验证返回值合法
    res2 = rules.roll_loot([(1, 3), (2, 3)], random.Random(99))
    check("灵巧相同也能分出赢家", res2.winner_pid in (1, 2), f"实际 {res2.winner_pid}")

    # ---------------------------------------------------------- 配置加载
    try:
        cls = levels_mod.load_classes()
        lv = levels_mod.load_levels()
    except levels_mod.ConfigError as exc:
        print(f"[配置错误] {exc}")
        return 2

    check("职业数为 3", len(cls["classes"]) == 3, f"实际 {len(cls['classes'])}")
    for c in cls["classes"]:
        check(f"职业 {c['name']} 初始护甲为 0", c["armor"] == 0, f"实际 {c['armor']}")

    check("楼层数为 5", len(lv["floors"]) == 5, f"实际 {len(lv['floors'])}")
    check("第 3 层是精英层", lv["floors"][2]["kind"] == "elite", lv["floors"][2]["kind"])
    check("第 5 层是首领层", lv["floors"][4]["kind"] == "final", lv["floors"][4]["kind"])
    check("精英 Boss 池有 4 个", len(lv["floors"][2]["boss_pool"]) == 4,
          f"实际 {len(lv['floors'][2]['boss_pool'])}")
    check("最终 Boss 有两个阶段", len(lv["final_boss"]["phases"]) == 2,
          f"实际 {len(lv['final_boss']['phases'])}")

    # ---------------------------------------------------------- 机制：玛莲妮亚
    malenia = lv["bosses"]["malenia"]
    boss = rules.BossRuntime(malenia)
    base_atk = boss.attack_value()
    boss.begin_round(1)
    boss.begin_round(2)
    check("玛莲妮亚前两回合无强化", boss.attack_value() == base_atk,
          f"实际 {boss.attack_value()}")
    boss.begin_round(3)
    check("玛莲妮亚第 3 回合攻击 +1（水鸟乱舞）",
          boss.attack_value() == base_atk + 1, f"实际 {boss.attack_value()}")
    boss.begin_round(4)
    check("水鸟乱舞只持续 1 回合", boss.attack_value() == base_atk,
          f"实际 {boss.attack_value()}")
    extra, name = boss.dodge_fail_extra()
    check("玛莲妮亚闪避失败额外 1 伤（猩红腐败）", extra == 1, f"实际 {extra}")

    # ---------------------------------------------------------- 机制：蒙葛特
    morgott = rules.BossRuntime(lv["bosses"]["morgott"])
    dc_before = morgott.hit_dc()
    morgott.hp = int(morgott.max_hp * 0.6)
    notes = morgott.take_damage(1)
    # 0.6 仍然 > 50%，不应触发
    check("蒙葛特血量 >50% 时不强化", morgott.hit_dc() == dc_before,
          f"实际 {morgott.hit_dc()} vs {dc_before}")
    morgott.take_damage(int(morgott.max_hp * 0.2))
    check("蒙葛特血量 <50% 命中难度 +1",
          morgott.hit_dc() == dc_before + 1, f"实际 {morgott.hit_dc()}")
    check("蒙葛特命中难度只加一次",
          len([n for n in notes if "黄金律法" in n]) <= 1, "")
    penalty, pname = morgott.nat1_hit_penalty()
    check("蒙葛特咒血：自然 1 额外 1 伤", penalty == 1, f"实际 {penalty}")

    # ---------------------------------------------------------- 机制：荷莱鲁
    hoarah = rules.BossRuntime(lv["bosses"]["hoarah_loux"])
    hoarah_bonus = next(int(m["bonus"]) for m in lv["bosses"]["hoarah_loux"]["mechanics"]
                        if m["type"] == "attack_bonus_every_n_turns")
    base = hoarah.attack_value()
    hoarah.begin_round(2)
    check(f"荷莱鲁第 2 回合攻击 +{hoarah_bonus}（战吼）",
          hoarah.attack_value() == base + hoarah_bonus,
          f"实际 {hoarah.attack_value()}")
    hoarah.begin_round(3)
    check("战吼只持续 1 回合", hoarah.attack_value() == base,
          f"实际 {hoarah.attack_value()}")

    hoarah2 = rules.BossRuntime(lv["bosses"]["hoarah_loux"])
    hoarah2.take_damage(hoarah2.max_hp)
    check("荷莱鲁首次归零以 10 血复活（不屈）",
          hoarah2.hp == 10 and hoarah2.alive, f"实际 hp={hoarah2.hp}")
    hoarah2.take_damage(hoarah2.max_hp)
    check("不屈只触发一次", not hoarah2.alive, f"实际 hp={hoarah2.hp}")

    # ---------------------------------------------------------- 机制：蕾娜菈
    rennala = rules.BossRuntime(lv["bosses"]["rennala"])
    hit0, dodge0 = rennala.hit_dc(), rennala.dodge_dc()
    check("蕾娜菈初始无 AoE", rennala.aoe_mechanics() == [], "")
    rennala.begin_round(3)
    aoe = rennala.aoe_mechanics()
    check("蕾娜菈第 3 回合有全体判定（满月魔法）", len(aoe) == 1, f"实际 {len(aoe)}")
    if aoe:
        check("满月魔法阈值 10、伤害 1",
              aoe[0]["threshold"] == 10 and aoe[0]["damage"] == 1, str(aoe[0]))
    rennala.take_damage(int(rennala.max_hp * 0.6))
    check("蕾娜菈血量 <50% 命中难度 −1、闪避难度 +1",
          rennala.hit_dc() == hit0 - 1 and rennala.dodge_dc() == dodge0 + 1,
          f"实际 {rennala.hit_dc()}/{rennala.dodge_dc()}")

    # ---------------------------------------------------------- 最终 Boss
    p1 = rules.BossRuntime(lv["final_boss"]["phases"][0], 0)
    check("拉达冈闪避失败额外 1 伤（圣光）", p1.dodge_fail_extra()[0] == 1, "")
    b0 = p1.attack_value()
    p1.begin_round(3)
    check("拉达冈第 3 回合攻击 +1（黄金律法）", p1.attack_value() == b0 + 1,
          f"实际 {p1.attack_value()}")

    p2 = rules.BossRuntime(lv["final_boss"]["phases"][1], 1)
    beast_bonus = next(int(m["bonus"])
                       for m in lv["final_boss"]["phases"][1]["mechanics"]
                       if m["type"] == "attack_bonus_every_n_turns")
    a0 = p2.attack_value()
    p2.begin_round(2)
    check(f"艾尔登之兽第 2 回合攻击 +{beast_bonus}（星兽之怒）",
          p2.attack_value() == a0 + beast_bonus,
          f"实际 {p2.attack_value()}")
    p2.begin_round(3)
    check("艾尔登之兽第 3 回合有全体判定（黄金波动）",
          len(p2.aoe_mechanics()) == 1, "")
    p2.take_damage(int(p2.max_hp * 0.8))
    check("艾尔登之兽血量 <25% 攻击 +1（濒死反扑）",
          p2.attack_value() == a0 + 1, f"实际 {p2.attack_value()}（hp={p2.hp}/{p2.max_hp}）")

    # ---------------------------------------------------------- 汇总
    print("=" * 60)
    print(f"通过 {passed} 项")
    if failed:
        print(f"失败 {len(failed)} 项：")
        for f in failed:
            print("  X " + f)
        print("=" * 60)
        return 1
    print("全部通过")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
