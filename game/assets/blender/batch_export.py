#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Скрипт для Blender (4.x/5.x): генерирует low-poly прототипы ассетов
мобильной RPG «Сера Бездны» и экспортирует FBX (fallback glTF) для UE5.

Запуск из терминала:   blender --background --python batch_export.py
Или в GUI Blender:     Scripting -> Open Script -> Run Script
Бюджеты треугольников — под мобильные устройства (game_config.PIPELINE).
"""
import math, os, sys

try:
    import bpy
except ImportError:
    print("Этот скрипт должен запускаться ВНУТРИ Blender "
          "(blender --background --python batch_export.py). bpy не найден.")
    sys.exit(1)

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "exported"))
os.makedirs(OUT, exist_ok=True)

MOBILE_TRI_BUDGET = {"hero": 20000, "beast": 12000, "prop": 4000, "weapon": 2500}

def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures):
        for b in list(coll):
            if b.users == 0:
                coll.remove(b)

def simple_mat(name, color, metallic=0.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    return m

def add_cyl(name, r, depth, loc, verts=10, mat=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    o = bpy.context.object; o.name = name
    if mat: o.data.materials.append(mat)
    return o

def add_cube(name, size, loc, scale=(1, 1, 1), mat=None):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    if mat: o.data.materials.append(mat)
    return o

def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def join(objs, active, new_name):
    bpy.ops.object.select_all(action="DESELECT")
    for p in objs: p.select_set(True)
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.join()
    o = bpy.context.object; o.name = new_name
    return o

# ------------------------------------------------------------ герой (Кай)
def build_hero():
    skin = simple_mat("M_Skin", (0.76, 0.55, 0.44))
    armor = simple_mat("M_LeatherGray", (0.25, 0.24, 0.26), 0.3, 0.5)
    parts = [
        add_cube("Hero_Torso", 1.0, (0, 0, 1.15), (0.55, 0.35, 0.75), armor),
        add_cube("Hero_Head", 0.45, (0, 0, 1.85), (1, 1, 1.1), skin),
        add_cube("Hero_Hair", 0.47, (0, 0.02, 1.95), (1, 1, 0.6), simple_mat("M_Hair", (0.08, 0.06, 0.05))),
        add_cyl("Hero_ArmL", 0.11, 0.8, (-0.45, 0, 1.15), 8, armor),
        add_cyl("Hero_ArmR", 0.11, 0.8, (0.45, 0, 1.15), 8, armor),
        add_cyl("Hero_LegL", 0.14, 0.9, (-0.18, 0, 0.45), 8, armor),
        add_cyl("Hero_LegR", 0.14, 0.9, (0.18, 0, 0.45), 8, armor),
        add_cube("Hero_Cape", 0.9, (0, 0.35, 1.0), (0.7, 0.08, 0.9), simple_mat("M_Wool", (0.35, 0.12, 0.1))),
        add_cube("Weapon_Sword_Blade", 0.06, (0.1, 0.3, 1.5), (1, 1, 9),
                 simple_mat("M_Steel", (0.8, 0.8, 0.85), 1.0, 0.25)),
        add_cyl("Weapon_Sword_Hilt", 0.05, 0.35, (0.1, 0.3, 0.95), 6, simple_mat("M_Wood", (0.3, 0.18, 0.1))),
    ]
    return join(parts, parts[0], "SK_KaiVeteran")

# ------------------------------------------------------- чудовище (химера)
def build_beast():
    hide = simple_mat("M_BeastHide", (0.35, 0.28, 0.2), 0.1, 0.8)
    bone = simple_mat("M_Bone", (0.85, 0.8, 0.7))
    body = add_cube("Beast_Body", 1.4, (0, 0, 0.9), (1.2, 0.7, 0.6), hide)
    head = add_cube("Beast_Head", 0.6, (0.9, 0, 1.3), (1, 0.8, 0.8), hide)
    hornL = add_cyl("Beast_HornL", 0.06, 0.5, (1.05, 0.18, 1.7), 6, bone)
    hornR = add_cyl("Beast_HornR", 0.06, 0.5, (1.05, -0.18, 1.7), 6, bone)
    legs = [add_cyl(f"Beast_Leg{i}", 0.12, 0.85, (x, y, 0.42), 8, hide)
            for i, (x, y) in enumerate([(0.6, 0.4), (0.6, -0.4), (-0.6, 0.4), (-0.6, -0.4)])]
    tail = add_cyl("Beast_Tail", 0.09, 1.1, (-1.2, 0, 1.0), 6, hide)
    tail.rotation_euler = (0, math.radians(70), 0)
    return join([body, head, hornL, hornR, tail] + legs, body, "SK_Chimera")

# ------------------------------------------------------------------ пропы
def build_props():
    props = []
    trunk = add_cyl("Prop_Tree_Trunk", 0.25, 3.0, (0, 0, 1.5), 7, simple_mat("M_Bark", (0.25, 0.16, 0.1)))
    crown = add_cyl("Prop_Tree_Crown", 1.4, 2.2, (0, 0, 3.6), 8, simple_mat("M_Leaves", (0.1, 0.35, 0.12)))
    props.append(join([trunk, crown], trunk, "SM_PineTree"))
    props.append(add_cube("SM_Rock", 1.0, (3, 0, 0.4), (1, 0.8, 0.6), simple_mat("M_Stone", (0.4, 0.4, 0.42))))
    props.append(add_cube("SM_AbyssShrine", 1.2, (6, 0, 0.6), (1, 1, 1.4),
                          simple_mat("M_Obsidian", (0.05, 0.03, 0.08), 0.6, 0.3)))
    return props

# ---------------------------------------------------------------- экспорт
def export_fbx(objs, filename):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, filename)
    try:
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True,
                                 mesh_smooth_type="FACE", add_leaf_bones=False,
                                 path_mode="COPY", embed_textures=True)
        return path
    except Exception as e:
        print("[export][WARN] FBX недоступен:", e, "-> fallback glTF")
        try:
            p2 = path.replace(".fbx", ".glb")
            bpy.ops.export_scene.gltf(filepath=p2, use_selection=True)
            return p2
        except Exception as e2:
            print("[export][WARN] glTF тоже нет:", e2)
            return None

def main():
    clean_scene()
    hero = build_hero()
    beast = build_beast()
    props = build_props()
    for o, key in [(hero, "hero"), (beast, "beast")] + [(p, "prop") for p in props]:
        t = tri_count(o)
        budget = MOBILE_TRI_BUDGET[key]
        print(f"[tri] {o.name}: {t} / {budget} {'OK' if t <= budget else 'OVER-BUDGET!'}")
    exported = [export_fbx([hero], "SK_KaiVeteran.fbx"),
                export_fbx([beast], "SK_Chimera.fbx"),
                export_fbx(props, "SM_WorldProps.fbx")]
    print("[export]", [p for p in exported if p])
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "sera_prototype.blend"))
        print("[save] sera_prototype.blend")
    except Exception as e:
        print("[save][WARN]", e)

if __name__ == "__main__":
    main()
