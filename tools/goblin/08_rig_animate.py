"""Rig goblin_final.blend with an armature, skin both meshes, bake 4 actions
(Idle/Walk/Attack/Hurt) and export a skinned animated GLB for Cocos Creator.

Run:  blender -b tools/goblin/goblin_final.blend -P tools/goblin/08_rig_animate.py
"""
import bpy
import math
from mathutils import Vector, Euler

OUT = "/Users/mac/Documents/code/game3/assets/resources/models/goblin_melee.glb"
FPS = 30.0

# ----------------------------------------------------------------------------
# 1. Scene prep ---------------------------------------------------------------
# ----------------------------------------------------------------------------
bpy.ops.object.select_all(action='DESELECT')
body = bpy.data.objects["GoblinBody"]
club = bpy.data.objects["GoblinClub"]
for o in (body, club):
    o.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ----------------------------------------------------------------------------
# 2. Build armature -----------------------------------------------------------
# Y-up is Cocos convention but Blender scene is Z-up: keep Z-up in Blender and
# let the glTF exporter do the Y-up conversion automatically.
# ----------------------------------------------------------------------------
bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
arm_obj = bpy.context.active_object
arm_obj.name = "GoblinArmature"
arm_obj.data.name = "GoblinArmature"

eb = arm_obj.data.edit_bones
for b in eb:
    eb.remove(b)

def add_bone(name, head, tail, parent=None):
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    if parent:
        b.parent = eb[parent]
    return b

# proportions from the sculpted goblin (feet at z=0, head ~z=0.95)
add_bone("Root",     (0.000, 0.000, 0.02), (0.000, 0.000, 0.52))
add_bone("Hips",     (0.000, 0.000, 0.52), (0.000, 0.020, 0.60), "Root")
add_bone("Spine",    (0.000, 0.020, 0.60), (0.000, 0.030, 0.68), "Hips")
add_bone("Chest",    (0.000, 0.030, 0.68), (0.000, 0.010, 0.78), "Spine")
add_bone("Head",     (0.000, 0.010, 0.78), (0.000, -0.040, 0.92), "Chest")
add_bone("Arm.L",    (-0.300, 0.020, 0.70), (-0.420, 0.030, 0.62), "Chest")
add_bone("Arm.R",    (0.300, 0.020, 0.70), (0.420, 0.060, 0.66), "Chest")
add_bone("Hand.L",   (-0.420, 0.030, 0.62), (-0.480, 0.030, 0.56), "Arm.L")
add_bone("Hand.R",   (0.420, 0.060, 0.66), (0.480, 0.080, 0.62), "Arm.R")
add_bone("Club",     (0.480, 0.080, 0.62), (0.560, 0.110, 0.74), "Hand.R")
add_bone("Leg.L",    (-0.110, 0.000, 0.52), (-0.110, 0.000, 0.26), "Hips")
add_bone("Leg.R",    (0.110, 0.000, 0.52), (0.110, 0.000, 0.26), "Hips")
add_bone("Foot.L",   (-0.110, 0.000, 0.26), (-0.110, 0.030, 0.10), "Leg.L")
add_bone("Foot.R",   (0.110, 0.000, 0.26), (0.110, 0.030, 0.10), "Leg.R")

# pose mode: set rotation mode XYZ for all pose bones (easier euler keys)
bpy.ops.object.mode_set(mode='OBJECT')
arm_obj.select_set(True)
bpy.context.view_layer.objects.active = arm_obj
bpy.ops.object.mode_set(mode='POSE')
for pb in arm_obj.pose.bones:
    pb.rotation_mode = 'XYZ'
bpy.ops.object.mode_set(mode='OBJECT')

# ----------------------------------------------------------------------------
# 3. Skinning (automatic weights) ---------------------------------------------
# ----------------------------------------------------------------------------
for o in (body, club):
    o.select_set(True)
bpy.context.view_layer.objects.active = arm_obj
arm_obj.select_set(True)
try:
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
except RuntimeError as e:
    print("AUTO weights failed:", e)
    # fallback: nearest-bone weights
    for o in (body, club):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_NAME')
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.object.mode_set(mode='OBJECT')

# ----------------------------------------------------------------------------
# 4. Actions -----------------------------------------------------------------
# ----------------------------------------------------------------------------
bpy.context.scene.render.fps = int(FPS)

def new_action(name, frames):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    for n in frames:
        bpy.context.scene.frame_set(n)
        arm_obj.keyframe_insert(data_path="pose_bones")
    return act

def set_pose(pose_rot, root_loc=None):
    for bone_name, euler in pose_rot.items():
        pb = arm_obj.pose.bones[bone_name]
        pb.rotation_euler = Euler(euler)
    if root_loc is not None:
        arm_obj.pose.bones["Root"].location = Vector(root_loc)

def key_frame(n):
    bpy.context.scene.frame_set(n)
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path="rotation_euler", index=-1)
    arm_obj.keyframe_insert(data_path="location", index=-1)

# ---- Idle: breathing + tiny bob -------------------------------------------
arm_obj.animation_data_create()
arm_obj.animation_data.action = bpy.data.actions.new("Idle")
bpy.data.actions["Idle"].use_fake_user = True
bpy.context.scene.frame_set(0)
set_pose({"Chest": (0.02, 0, 0), "Head": (0.03, 0, 0)}, root_loc=(0, 0, 0))
key_frame(0)
bpy.context.scene.frame_set(15)
set_pose({"Chest": (-0.02, 0, 0), "Head": (-0.03, 0, 0)}, root_loc=(0, 0, -0.015))
key_frame(15)
bpy.context.scene.frame_set(30)
set_pose({"Chest": (0.02, 0, 0), "Head": (0.03, 0, 0)}, root_loc=(0, 0, 0))
key_frame(30)

# ---- Walk: leg/arm swings + bob -------------------------------------------
arm_obj.animation_data.action = bpy.data.actions.new("Walk")
bpy.data.actions["Walk"].use_fake_user = True
bpy.context.scene.frame_set(0)
set_pose({"Leg.L": (-0.55, 0, 0), "Leg.R": (0.55, 0, 0),
          "Arm.L": (-0.35, 0, 0), "Arm.R": (0.35, 0, 0),
          "Spine": (0.10, 0, 0)}, root_loc=(0, 0, 0.02))
key_frame(0)
bpy.context.scene.frame_set(15)
set_pose({"Leg.L": (0.0, 0, 0), "Leg.R": (0.0, 0, 0),
          "Arm.L": (0.0, 0, 0), "Arm.R": (0.0, 0, 0),
          "Spine": (0.08, 0, 0)}, root_loc=(0, 0, -0.015))
key_frame(15)
bpy.context.scene.frame_set(30)
set_pose({"Leg.L": (0.55, 0, 0), "Leg.R": (-0.55, 0, 0),
          "Arm.L": (0.35, 0, 0), "Arm.R": (-0.35, 0, 0),
          "Spine": (0.10, 0, 0)}, root_loc=(0, 0, 0.02))
key_frame(30)

# ---- Attack: wind up -> overhead slam -> recover ---------------------------
arm_obj.animation_data.action = bpy.data.actions.new("Attack")
bpy.data.actions["Attack"].use_fake_user = True
bpy.context.scene.frame_set(0)
set_pose({"Arm.R": (-1.2, 0.3, 0), "Hand.R": (-0.8, 0, 0), "Club": (-0.9, 0.2, 0),
          "Arm.L": (0.4, 0, 0), "Head": (0.05, 0, 0),
          "Spine": (0.12, 0, 0)}, root_loc=(0, 0, 0.01))
key_frame(0)
bpy.context.scene.frame_set(12)
set_pose({"Arm.R": (-0.2, -0.3, 0), "Hand.R": (-0.5, 0.2, 0), "Club": (-1.4, 0.1, 0),
          "Arm.L": (-0.5, 0, 0), "Head": (-0.12, 0, 0),
          "Spine": (-0.18, 0, 0)}, root_loc=(0, 0, -0.04))
key_frame(12)
bpy.context.scene.frame_set(36)
set_pose({"Arm.R": (0, 0, 0.1), "Hand.R": (0, 0, 0), "Club": (0.1, 0, 0),
          "Arm.L": (0, 0, 0), "Head": (0, 0, 0),
          "Spine": (0, 0, 0)}, root_loc=(0, 0, 0))
key_frame(36)

# ---- Hurt: lean back -------------------------------------------------------
arm_obj.animation_data.action = bpy.data.actions.new("Hurt")
bpy.data.actions["Hurt"].use_fake_user = True
bpy.context.scene.frame_set(0)
set_pose({"Spine": (0.18, 0.10, 0), "Chest": (0.25, 0.05, 0), "Head": (0.30, 0.05, 0),
          "Arm.L": (-0.8, 0, 0), "Arm.R": (-0.8, 0, 0),
          "Leg.L": (-0.15, 0, 0), "Leg.R": (-0.15, 0, 0)}, root_loc=(0, -0.05, 0.03))
key_frame(0)
bpy.context.scene.frame_set(24)
set_pose({"Spine": (0, 0, 0), "Chest": (0, 0, 0), "Head": (0, 0, 0),
          "Arm.L": (0, 0, 0), "Arm.R": (0, 0, 0),
          "Leg.L": (0, 0, 0), "Leg.R": (0, 0, 0)}, root_loc=(0, 0, 0))
key_frame(24)

arm_obj.animation_data.action = bpy.data.actions["Idle"]
arm_obj.animation_data.action.use_fake_user = True
bpy.context.scene.frame_set(0)

# ----------------------------------------------------------------------------
# 5. Export GLB ----------------------------------------------------------------
# ----------------------------------------------------------------------------
import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
arm_obj.select_set(True)
body.select_set(True)
club.select_set(True)
bpy.context.view_layer.objects.active = arm_obj
try:
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format='GLB',
        use_visible=True,
        export_animations=True,
        export_skins=True,
        export_yup=True,
        export_apply=False,
    )
except TypeError:
    # older/newer arg names
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format='GLB',
        use_visible=True,
        export_animations=True,
        export_skins=True,
    )
print("EXPORTED:", OUT, os.path.getsize(OUT))
print("ACTIONS:", [a.name for a in bpy.data.actions])

bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/goblin_rigged.blend")
print("SAVED rigged blend: goblin_rigged.blend")
