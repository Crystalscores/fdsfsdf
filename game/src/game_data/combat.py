# -*- coding: utf-8 -*-
"""Боевая модель (баланс-чек для real-time боёвки в UE):
меч/секира/магия, слабости чудовищ как в Ведьмаке."""
from dataclasses import dataclass, field
from game_config import BESTIARY

WEAKNESS_TABLE = {b[0]: b[5] for b in BESTIARY}
BESTIARY_INFO = {b[0]: {"name": b[1], "type": b[2], "levels": b[4]} for b in BESTIARY}

@dataclass
class Fighter:
    name: str
    hp: float
    atk: float
    defense: float = 1.0
    is_beast: str = None                 # id из бестиария
    blade_type: str = "steel"            # steel / silver

@dataclass
class Player(Fighter):
    level: int = 1
    skills: dict = field(default_factory=dict)   # tree -> rank
    style: str = "sword"                          # sword / axe / magic

    def base_attack(self) -> float:
        tree = {"sword": "sword", "axe": "axe", "magic": "war_magic"}[self.style]
        rank = self.skills.get(tree, 0)
        return self.atk * (1 + 0.06 * rank) * (1 + 0.02 * self.level)

def damage_calc(attacker, defender, sign=None) -> float:
    """Урон с учётом слабостей: точный знак/серебро против нечестивых."""
    raw = attacker.base_attack() if isinstance(attacker, Player) else attacker.atk
    mult = 1.0
    if defender.is_beast:
        weak = WEAKNESS_TABLE.get(defender.is_beast, "")
        if sign and sign.lower() in weak.lower():
            mult *= 2.0
        if defender.is_beast in ("wraith", "striga", "ghoul", "chimera") \
                and getattr(attacker, "blade_type", "steel") == "silver":
            mult *= 1.5
    if isinstance(attacker, Player) and attacker.skills.get("beast_slaying", 0) >= 10:
        mult *= 1.25
    return max(1.0, raw * mult / defender.defense)

def simulate_battle(player: Player, enemy: Fighter, max_turns: int = 60) -> dict:
    """Пошаговый прокси-бой: проверка баланса перед переносом в UE."""
    log = []
    p, e = player.hp, enemy.hp
    for t in range(max_turns):
        dmg = damage_calc(player, enemy, sign="igni" if player.style == "magic" else None)
        e -= dmg
        log.append(f"T{t}: герой -> {enemy.name} -{dmg:.0f}")
        if e <= 0:
            return {"win": True, "turns": t + 1, "hp_left": round(p), "log_tail": log[-3:]}
        dmg_back = max(1.0, enemy.atk / player.defense)
        p -= dmg_back
        log.append(f"T{t}: {enemy.name} -> герой -{dmg_back:.0f}")
        if p <= 0:
            return {"win": False, "turns": t + 1, "hp_left": 0, "log_tail": log[-3:]}
    return {"win": p > e, "turns": max_turns, "hp_left": round(p), "log_tail": log[-3:]}
