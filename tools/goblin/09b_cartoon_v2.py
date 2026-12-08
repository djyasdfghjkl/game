"""Cartoon-ify v2: stronger squash & stretch for a Clash-Royale-like goblin.

Operates on goblin_rigged.blend (skin + 4 actions preserved). Stronger than
09: bigger head/ears/nose, rounder belly, shorter legs, bigger feet.
"""
import bpy
from mathutils import Vector

SRC = "/Users/mac/Documents/code/game3/tools/goblin/goblin_rigged.blend"
OUT_ANIM = "/Users/mac/Documents/code/game3/assets/resources/models/goblin_melee.glb"
OUT_STATIC = "/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb"

bpy.ops.wm.open_mainfile(filepath=SRC)
body = bpy.data.objects["GoblinBody"]
club = bpy.data.objects["GoblinClub"]
arm = bpy.data.objects["GoblinArmature"]

def sphere_w(v, center, radius, scale=(1,1,1)):
    d = v.co - Vector(center)
    dx, dy, dz = d.x/scale[0], d.y/scale[1], d.z/scale[2]
    t = min(max(1.0 - (dx*dx + dy*dy + dz*dz)**0.5 / radius, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)

def scale_around(mesh, center, radius, factor, anchor, scale=(1,1,1)):
    """Scale vertices within a spherical mask around `anchor` by `factor`."""
    a = Vector(anchor)
    for v in mesh.vertices:
        w = sphere_w(v, center, radius, scale)
        if w <= 0.0:
            continue
        rel = v.co - a
        v.co = a + Vector((rel.x * (1 + (factor[0]-1)*w),
                           rel.y * (1 + (factor[1]-1)*w),
                           rel.z * (1 + (factor[2]-1)*w)))

def push(mesh, center, radius, offset, scale=(1,1,1)):
    """Directional push (moves vertices along offset vector)."""
    o = Vector(offset)
    for v in mesh.vertices:
        w = sphere_w(v, center, radius, scale)
        if w > 0.0:
            v.co += o * w

mb = body.data

# --- skull: much bigger, anchored at neck (z~0.70) ---
scale_around(mb, (0.0, -0.03, 0.82), 0.34, (1.38, 1.36, 1.32), (0.0, 0.0, 0.70), (1.0, 1.15, 1.0))

# --- jaw/cheeks rounder ---
push(mb, (0.0, -0.16, 0.76), 0.14, (0.0, 0.02, 0.0), (1.1, 1.0, 1.0))

# --- ears: pull each side outward + taper tip ---
for s in (1, -1):
    scale_around(mb, (s*0.32, 0.01, 0.93), 0.20, (1.65, 1.05, 1.05), (s*0.10, 0.01, 0.88), (1.0, 0.8, 1.0))
    # sharpen tip: pull tip zone further in X
    push(mb, (s*0.38, 0.015, 0.95), 0.12, (s*0.06, 0.0, 0.0), (1.0, 0.7, 1.0))

# --- nose: thrust forward (-Y) and bigger ---
scale_around(mb, (0.0, -0.26, 0.80), 0.22, (1.15, 1.85, 1.12), (0.0, -0.06, 0.76), (1.0, 1.6, 1.0))
push(mb, (0.0, -0.34, 0.78), 0.08, (0.0, -0.035, 0.0), (1.0, 1.2, 1.0))

# --- belly/chest rounder ---
scale_around(mb, (0.0, -0.02, 0.44), 0.24, (1.22, 1.16, 1.06), (0.0, 0.0, 0.30), (1.0, 1.25, 1.0))

# --- arms: shorter + chunkier ---
for s in (1, -1):
    scale_around(mb, (s*0.28, -0.06, 0.40), 0.18, (1.18, 1.05, 0.88), (s*0.12, -0.01, 0.60), (0.7, 1.0, 1.2))

# --- legs: shorter (compress z below hip) + thicker ---
scale_around(mb, (0.0, 0.0, 0.12), 0.26, (1.30, 1.10, 0.80), (0.0, 0.0, 0.34), (2.0, 1.0, 1.2))

# --- feet: wide + big ---
scale_around(mb, (0.0, -0.02, 0.04), 0.20, (1.45, 1.55, 1.10), (0.0, 0.0, 0.12), (2.2, 1.6, 1.0))

mb.update()

# --- club: bigger mace head ---
for v in club.data.vertices:
    if v.co.z > 0.28:
        rel = v.co - Vector((0.0, 0.0, 0.42))
        v.co = Vector((0.0, 0.0, 0.42)) + rel * 1.18
club.data.update()

# report proportions
vs = [v.co for v in mb.vertices]
zmax = max(v.z for v in vs)
hwidth = max(abs(v.x) for v in vs if v.z > 0.78)
print("STATS height:", round(zmax, 3), "head+ears width:", round(hwidth*2, 3), "ratio:", round(hwidth*2/zmax, 2))

bpy.ops.wm.save_as_mainfile(filepath=SRC)

# ---- export animated ----
bpy.ops.object.select_all(action='DESELECT')
for o in (arm, body, club):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_ANIM, export_format='GLB', use_visible=True,
                          export_animations=True, export_skins=True, export_yup=True, export_apply=False)

# ---- export static ----
bpy.ops.object.select_all(action='DESELECT')
body.select_set(True); club.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.export_scene.gltf(filepath=OUT_STATIC, export_format='GLB', use_visible=True,
                          export_animations=False, export_skins=True, export_yup=True, export_apply=False)

import os
print("ANIM GLB:", os.path.getsize(OUT_ANIM), "->", OUT_ANIM)
print("STATIC GLB:", os.path.getsize(OUT_STATIC), "->", OUT_STATIC)
print("ACTIONS:", sorted(a.name for a in bpy.data.actions))
