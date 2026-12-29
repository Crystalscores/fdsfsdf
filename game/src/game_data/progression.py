# -*- coding: utf-8 -*-
"""Ядро прогрессии: уровни, навыки (очки из сюжета), скины, боевой пропуск.
Этот же контракт реализуют UE-классы (SeraHero.cpp / GAS GameFeatures)."""
import json
from game_config import SKILL_TREES, MAIN_QUESTLINE

MAX_LEVEL = 70

def xp_for_level(n: int) -> int:
    """Мягкая мобильная кривая опыта: быстрый старт, длинный хвост."""
    return int(60 * (n ** 1.55))

class Progression:
    def __init__(self):
        self.level = 1
        self.xp = 0
        self.skill_points = 0                        # только из квестов/боссов/руин
        self.skills = {k: 0 for k in SKILL_TREES}    # вложения в ветки
        self.unlocked_trees = set()
        self.completed_quests = []
        self.shards = 0                              # валюта 'Осколки' (скины)
        self.skins_owned = set()
        self.pass_purchased = False                  # куплен ли боевой пропуск (IAP)
        self.pass_xp = 0                             # опыт пропуска (уровни 1..50)
        self.loadout = {"character": "default", "weapon": "default", "effect": "none"}

    # ---------- сюжет -> навыки ----------
    def complete_quest(self, quest_id: str) -> dict:
        q = next((x for x in MAIN_QUESTLINE if x["id"] == quest_id), None)
        if not q or quest_id in self.completed_quests:
            return {"ok": False, "why": "already_done_or_unknown"}
        self.completed_quests.append(quest_id)
        gained = 3
        if q.get("unlocks_skill_tree"):
            self.unlocked_trees.add(q["unlocks_skill_tree"])
        s = q["summary"].lower()
        if "босс" in s or "пожиратель" in s or "ярл" in s or "жец" in s:
            gained += 5
        self.skill_points += gained
        self.add_xp(xp_for_level(min(self.level + 2, MAX_LEVEL)) // 2)
        self.add_pass_xp(400)
        return {"ok": True, "skill_points_gained": gained,
                "tree_unlocked": q.get("unlocks_skill_tree")}

    def spend_skill_point(self, tree: str) -> bool:
        if tree not in self.unlocked_trees or self.skill_points <= 0:
            return False
        if self.skills[tree] >= SKILL_TREES[tree]["cap"]:
            return False
        self.skills[tree] += 1
        self.skill_points -= 1
        return True

    # ---------- опыт ----------
    def add_xp(self, amount: int):
        self.xp += amount
        while self.level < MAX_LEVEL and self.xp >= xp_for_level(self.level + 1):
            self.level += 1
            self.add_pass_xp(100)

    def add_pass_xp(self, amount: int):
        self.pass_xp += amount

    @property
    def pass_level(self) -> int:
        return min(50, self.pass_xp // 1000 + 1)

    # ---------- скины / пропуск ----------
    def buy_season_pass(self):
        self.pass_purchased = True

    def claim_pass_reward(self, lvl: int) -> dict:
        if lvl > self.pass_level:
            return {"ok": False, "why": "level_locked"}
        reward = {"shards": 50, "free_skin": f"free_skin_S1_{lvl}" if lvl % 10 == 0 else None}
        self.shards += reward["shards"]
        if reward["free_skin"]:
            self.skins_owned.add(reward["free_skin"])
        if self.pass_purchased and lvl % 5 == 0:
            paid = f"pass_s1_l{lvl}_skin"
            self.skins_owned.add(paid)
            reward["paid_skin"] = paid
        return {"ok": True, **reward}

    def buy_skin(self, skin_id: str, price_shards: int = 300) -> bool:
        if self.shards >= price_shards:
            self.shards -= price_shards
            self.skins_owned.add(skin_id)
            return True
        return False

    def equip_skin(self, category: str, skin_id: str):
        assert category in ("character", "weapon", "effect")
        self.loadout[category] = skin_id

    # ---------- сохранение (мобильный автосейв) ----------
    def to_json(self, path: str):
        data = dict(self.__dict__)
        data["unlocked_trees"] = sorted(self.unlocked_trees)
        data["skins_owned"] = sorted(self.skins_owned)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)

    @classmethod
    def from_json(cls, path: str) -> "Progression":
        p = cls()
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        for k, v in d.items():
            setattr(p, k, set(v) if k in ("unlocked_trees", "skins_owned") else v)
        return p
