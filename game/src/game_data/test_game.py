#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Смоук-тест всей игровой логики (прогрессия/бой/скины/пропуск/экспорт)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from game_config import (GAME_TITLE, MAIN_QUESTLINE, SKILL_TREES,
                         skill_points_awarded_by_story, SEASON_PASS)
from progression import Progression, xp_for_level
from combat import Player, Fighter, simulate_battle

def test_story_unlocks_skills():
    p = Progression()
    total = 0
    for q in MAIN_QUESTLINE:
        r = p.complete_quest(q["id"])
        assert r["ok"], q["id"]
        total += r["skill_points_gained"]
    boss_quests = sum(1 for q in MAIN_QUESTLINE
                      if any(w in q["summary"].lower() for w in ("босс", "пожиратель", "ярл", "жец")))
    assert total == 3 * len(MAIN_QUESTLINE) + 5 * boss_quests, (total, boss_quests)
    assert p.skill_points == total
    # ветки открыты ровно теми квестами, что заявлены
    expected_trees = {q["unlocks_skill_tree"] for q in MAIN_QUESTLINE if q["unlocks_skill_tree"]}
    assert p.unlocked_trees == expected_trees
    # тратим очки в открытую ветку
    while p.skill_points and p.spend_skill_point("sword"): pass
    assert p.skills["sword"] > 0
    # закрытую ветку прокачать нельзя
    assert not p.spend_skill_point("abyss_pact") or "abyss_pact" in p.unlocked_trees
    print(f"[OK] Сюжет выдал {total} очков навыков (расчёт: {skill_points_awarded_by_story()}), "
          f"открыто веток: {len(p.unlocked_trees)}")

def test_skins_and_pass():
    p = Progression()
    for q in MAIN_QUESTLINE: p.complete_quest(q["id"])   # фарм пропуск-опыта через сюжет
    assert p.pass_level >= 5, p.pass_level
    r = p.claim_pass_reward(1)
    assert r["ok"] and not r.get("paid_skin")            # без покупки — только free-трек
    p.buy_season_pass()                                   # IAP $4.99
    r5 = p.claim_pass_reward(5)
    assert r5["ok"] and r5["paid_skin"] in p.skins_owned # платный трек даёт скин
    p.shards = 1000
    assert p.buy_skin("skin_flame_blade", 300)
    assert not p.buy_skin("skin_rich", 10000)             # не хватает осколков
    p.equip_skin("weapon", "skin_flame_blade")
    assert p.loadout["weapon"] == "skin_flame_blade"
    print(f"[OK] Пропуск ур.{p.pass_level}, скинов куплено/получено: {len(p.skins_owned)}, "
          f"экипирован {p.loadout['weapon']}")

def test_save_load():
    p = Progression()
    p.complete_quest("MQ01"); p.add_xp(500); p.buy_season_pass()
    path = "/tmp/sera_save.json"
    p.to_json(path)
    q = Progression.from_json(path)
    assert q.completed_quests == ["MQ01"] and q.pass_purchased and q.level == p.level
    print("[OK] Автосейв/загрузка JSON")

def test_combat_weakness():
    hero = Player(name="Кай", hp=200, atk=30, defense=2, level=10,
                  skills={"sword": 8, "beast_slaying": 10}, blade_type="silver")
    striga = Fighter(name="Стрига", hp=150, atk=18, defense=1.5, is_beast="striga")
    res = simulate_battle(hero, striga)
    assert res["win"], res
    # без серебра бой дольше — слабость реально работает
    hero2 = Player(name="Кай", hp=200, atk=30, defense=2, level=10, skills={})
    res2 = simulate_battle(hero2, striga)
    assert res2["turns"] > res["turns"], (res["turns"], res2["turns"])
    print(f"[OK] Бой: серебро+навыки -> победа за {res['turns']} ходов, "
          f"без подготовки -> {res2['turns']} (или поражение win={res2['win']})")

if __name__ == "__main__":
    print("=" * 60); print("ТЕСТЫ:", GAME_TITLE); print("=" * 60)
    test_story_unlocks_skills()
    test_skins_and_pass()
    test_save_load()
    test_combat_weakness()
    print("=" * 60); print("ВСЕ ТЕСТЫ ПРОЙДЕНЫ ✔")
