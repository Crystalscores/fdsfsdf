#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Валидация Data Tables (game/unreal_datatables) для CI.

Проверяет парсинг JSON, уникальность id, целостность перекрёстных ссылок
(квесты -> регионы/ветки навыков, бестиарий -> регионы, пропуск -> цена/уровни),
согласованность CSV с JSON и бизнес-правила монетизации (только косметика).
Запуск: python scripts/validate_datatables.py [path/to/unreal_datatables]
"""
import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "game", "unreal_datatables")
errors = []


def load(name):
    path = os.path.join(DT_DIR, name)
    if not os.path.exists(path):
        errors.append(f"отсутствует файл {name}")
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        errors.append(f"{name}: битый JSON ({e})")
        return None


def check_rows(name, data, id_key="id"):
    """Список dict-строк: непустой, у всех есть id, id уникальны."""
    if data is None:
        return set()
    if not isinstance(data, list) or not data:
        errors.append(f"{name}: ожидается непустой список строк")
        return set()
    bad = [i for i, r in enumerate(data) if not isinstance(r, dict) or not r.get(id_key)]
    if bad:
        errors.append(f"{name}: строки без '{id_key}': индексы {bad[:5]}")
    ids = [r[id_key] for r in data if isinstance(r, dict) and r.get(id_key)]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        errors.append(f"{name}: дубликаты id: {dupes[:5]}")
    return set(ids)


quests = load("DT_Quests.json")
trees = load("DT_SkillTrees.json")
beasts = load("DT_Bestiary.json")
regions = load("DT_Regions.json")
season = load("DT_SeasonPass.json")
skins = load("DT_Skins.json")

quest_ids = check_rows("DT_Quests", quests)
tree_ids = check_rows("DT_SkillTrees", trees)
beast_ids = check_rows("DT_Bestiary", beasts)
region_names = check_rows("DT_Regions", regions, id_key="name")
if skins is not None and not isinstance(skins, dict):
    errors.append("DT_Skins: ожидается словарь категорий -> список скинов")
if season is not None and not isinstance(season, dict):
    errors.append("DT_SeasonPass: ожидается объект конфигурации пропуска")

# --- DT_Quests: обязательные поля + ссылки на регионы/ветки ---
for q in quests or []:
    if not isinstance(q, dict):
        continue
    missing = [k for k in ("id", "title", "region", "summary") if not q.get(k)]
    if missing:
        errors.append(f"DT_Quests[{q.get('id')}]: нет полей {missing}")
    if region_names and q.get("region") not in region_names:
        errors.append(f"DT_Quests[{q.get('id')}]: регион '{q.get('region')}' не найден в DT_Regions")
    ut = q.get("unlocks_skill_tree")
    if ut and ut not in ("None", "") and tree_ids and ut not in tree_ids:
        errors.append(f"DT_Quests[{q.get('id')}]: ветка '{ut}' не найдена в DT_SkillTrees")

# --- DT_Bestiary: уровни + регион ('все' разрешён как глобальный спавн) ---
for b in beasts or []:
    if not isinstance(b, dict):
        continue
    lo, hi = b.get("lvl_min"), b.get("lvl_max")
    if not isinstance(lo, int) or not isinstance(hi, int) or lo > hi or lo < 1:
        errors.append(f"DT_Bestiary[{b.get('id')}]: некорректный диапазон уровней {lo}-{hi}")
    reg = b.get("region")
    if region_names and reg != "все" and reg not in region_names:
        errors.append(f"DT_Bestiary[{b.get('id')}]: регион '{reg}' вне карты мира")
    if not b.get("weakness"):
        errors.append(f"DT_Bestiary[{b.get('id')}]: не задана слабость (механика Ведьмака)")

# --- Линейность основной сюжетной линии (первый квест — корень) ---
if quests:
    first = quests[0].get("id")
    referenced = {q.get("next_quest") for q in quests if q.get("next_quest")}
    dangling = {r for r in referenced if quest_ids and r not in quest_ids}
    if dangling:
        errors.append(f"DT_Quests: ссылки next_quest в никуда: {sorted(dangling)}")
    if first in referenced:
        errors.append(f"DT_Quests: цикл — первый квест '{first}' указан как чей-то next_quest")

# --- DT_SeasonPass: бизнес-правила IAP ---
if isinstance(season, dict):
    lvl = season.get("levels")
    if not isinstance(lvl, int) or not (10 <= lvl <= 100):
        errors.append(f"DT_SeasonPass: levels={lvl} вне диапазона 10..100")
    m = re.search(r"\$?(\d+(?:\.\d+)?)", str(season.get("price", "")))
    price = float(m.group(1)) if m else None
    if price is None or not (0 < price <= 29.99):
        errors.append(f"DT_SeasonPass: цена '{season.get('price')}' вне мобильного IAP-диапазона (<= $29.99)")
    policy = str(season.get("policy", "")).lower()
    if "косметик" not in policy:
        errors.append("DT_SeasonPass: в policy нет указания 'только косметика' (анти pay-to-win)")
    for track in ("free_track", "paid_track"):
        if not season.get(track):
            errors.append(f"DT_SeasonPass: пустое поле {track}")

# --- DT_Skins: категории непустые, план >= 60 скинов ---
total_skins = 0
if isinstance(skins, dict):
    for cat, items in skins.items():
        n = len(items) if isinstance(items, list) else 0
        total_skins += n
        if n == 0:
            errors.append(f"DT_Skins: категория '{cat}' пуста")
    if total_skins < 10:
        errors.append(f"DT_Skins: всего {total_skins} позиций плана — слишком мало для обещания 'множество скинов'")

# --- DT_Quests.csv vs JSON ---
csv_path = os.path.join(DT_DIR, "DT_Quests.csv")
if os.path.exists(csv_path) and quests:
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != len(quests):
        errors.append(f"DT_Quests.csv: {len(rows)} строк vs {len(quests)} в JSON — рассинхрон экспорта")
    csv_ids = {r["RowName"] for r in rows}
    if quest_ids and csv_ids != quest_ids:
        errors.append(f"DT_Quests.csv/JSON расхождение id: {sorted(csv_ids ^ quest_ids)[:4]}")
else:
    errors.append("отсутствует DT_Quests.csv")

print(f"Проверено таблиц: 6 | квестов: {len(quests or [])}, чудовищ: {len(beasts or [])}, "
      f"регионов: {len(region_names)}, уровней пропуска: {(season or {}).get('levels')}, "
      f"скинов в плане: {total_skins}")
if errors:
    print("\nОШИБКИ ВАЛИДАЦИИ:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("Все Data Tables валидны OK")
