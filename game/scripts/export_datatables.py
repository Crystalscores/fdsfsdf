#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Экспорт дизайна (game_config.py) в JSON/CSV для Data Tables Unreal Engine."""
import json, csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "game_data"))
import game_config as G

OUT = os.path.join(os.path.dirname(__file__), "..", "unreal_datatables")
os.makedirs(OUT, exist_ok=True)

def dump(name, obj):
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    print("[export]", name + ".json")

dump("DT_Quests", G.MAIN_QUESTLINE)
dump("DT_SkillTrees", [{"id": k, **v} for k, v in G.SKILL_TREES.items()])
dump("DT_Bestiary", [{"id": b[0], "name": b[1], "type": b[2], "region": b[3],
                      "lvl_min": b[4][0], "lvl_max": b[4][1], "weakness": b[5]}
                     for b in G.BESTIARY])
dump("DT_Regions", [{"name": k, **v} for k, v in G.REGIONS.items()])
dump("DT_SeasonPass", G.SEASON_PASS)
dump("DT_Skins", G.SKIN_CATEGORIES)

with open(os.path.join(OUT, "DT_Quests.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["RowName", "Title", "Region", "Summary", "UnlocksSkillTree"])
    for q in G.MAIN_QUESTLINE:
        w.writerow([q["id"], q["title"], q["region"], q["summary"],
                    q["unlocks_skill_tree"] or "None"])
print("[export] DT_Quests.csv — импортируется в UE через 'Import CSV' в Data Table")
