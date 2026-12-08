"""Cartoon-ify the rigged goblin in-place (weights + actions preserved).

Keeps the armature topology and all 4 actions; only body/club vertex shapes
change. Blender Z-up coordinates (feet z=0, head ~z=1.05).

Run: blender -b tools/goblin/goblin_final.blend -P tools/goblin/09_cartoon_morph.py
"""
import bpy
from mathutils import Vector

SRC = "/Users/mac/Documents/code/game3/tools/goblin/goblin_rigged.blend"
OUT_ANIM = "/Users/mac/Documents/code/game3/assets/resources/models/goblin_melee.glb"
OUT_STATIC = "/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb"

bpy.ops.wm.open_mainfile(filepath=SRC)

# drop leftover duplicate action from earlier runs
dup = bpy.data.actions.get("Idle.001")
if dup:
    bpy.data.actions.remove(dup)

body = bpy.data.objects["GoblinBody"]
club = bpy.data.objects["GoblinClub"]
arm = bpy.data.objects["GoblinArmature"]

def smooth_mask(v, center, radius, scale=(1, 1, 1)):
    d = v.co - Vector(center)
    t = min(max(1.0 - (d.x / scale[0] * d.x / scale[0] + d.y / scale[1] * d.y / scale[1] + d.z / scale[2] * d.z / scale[2]) ** 0.5 / radius, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)

def morph(mesh, transforms, origin):
    """transforms: list of (center, radius, scale, factor_vec) applied around `origin`."""
    for v in mesh.vertices:
        for (center, radius, scale, factor) in transforms:
            w = smooth_mask(v, center, radius, scale)
            if w <= 0.0:
                continue
            rel = v.co - Vector(origin)
            v.co = (Vector(origin) + Vector((
                rel.x * (1.0 + (factor[0] - 1.0) * w),
                rel.y * (1.0 + (factor[1] - 1.0) * w),
                rel.z * (1.0 + (factor[2] - 1.0) * w),
            )))

# --- Body: bigger head, longer ears, prominent nose, round torso, stubby legs ---
H = (1.22, 1.22, 1.20)   # head overall
E = (1.42, 1.00, 1.00)   # ears stretch outward
N = (1.10, 1.45, 1.05)   # nose thrust forward
B = (1.14, 1.10, 1.00)   # belly/chest rounder
L = (1.20, 1.00, 0.86)   # legs shorter + chunkier
F = (1.28, 1.00, 1.00)   # big flat feet

body_transforms = [
    # skull dome + cheeks (scale around base of head)
    ((0.0, -0.02, 0.80), 0.30, (1.0, 1.1, 1.0), H),
    # ears: pull outward along X, tips sharpen (mask by |x| far)
    ((0.0, 0.01, 0.93), 0.42, (1.4, 0.7, 1.0), E),
    # nose cone: extends -Y (front is -Y)
    ((0.0, -0.24, 0.80), 0.24, (1.0, 1.5, 1.0), N),
    # torso: rounder belly + chest
    ((0.0, -0.01, 0.46), 0.22, (1.0, 1.2, 1.0), B),
    # arms: slightly shorter + thicker (|x| band)
    ((0.0, -0.05, 0.42), 0.16, (2.6, 1.0, 1.4), (1.12, 1.0, 0.92)),
    # legs: shorter, chunkier
    ((0.0, 0.0, 0.14), 0.20, (2.2, 1.0, 1.1), L),
    # feet: wider
    ((0.0, -0.02, 0.05), 0.22, (2.4, 1.6, 1.0), F),
]

morph(body.data, body_transforms, origin=(0.0, 0.0, 0.30))
body.data.update()

# --- Club: slightly bigger mace head for cartoon weight ---
for v in club.data.vertices:
    if v.co.z > 0.28:
        rel = v.co - Vector((0.0, 0.0, 0.42))
        v.co = Vector((0.0, 0.0, 0.42)) + rel * 1.16
club.data.update()

# report deltas
before = {o.name: (max(v.co.z for v in o.data.vertices) if o.data.vertices else 0.0) for o in (body, club)}
bpy.ops.wm.save_as_mainfile(filepath=SRC)

# ---- export animated version (keeps rig + 4 actions) ----
bpy.ops.object.select_all(action='DESELECT')
for o in (arm, body, club):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(
    filepath=OUT_ANIM,
    export_format='GLB',
    use_visible=True,
    export_animations=True,
    export_skins=True,
    export_yup=True,
    export_apply=False,
)

# ---- export static version (body + club only) ----
bpy.ops.object.select_all(action='DESELECT')
body.select_set(True)
club.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.export_scene.gltf(
    filepath=OUT_STATIC,
    export_format='GLB',
    use_visible=True,
    export_animations=False,
    export_skins=True,
    export_yup=True,
    export_apply=False,
)

import os
print("ANIM GLB:", os.path.getsize(OUT_ANIM), "bytes ->", OUT_ANIM)
print("STATIC GLB:", os.path.getsize(OUT_STATIC), "bytes ->", OUT_STATIC)
print("ACTIONS KEPT:", [a.name for a in bpy.data.actions])
