import bpy
import bmesh
import math
import shutil
from mathutils import Vector, Matrix

BLEND_PATH = "/Users/mac/Documents/code/game3/assets/models/goblin_v2/goblin_warrior_v2_rigged.blend"
OUT_DIR = "/Users/mac/Documents/code/game3/assets/models/goblin_v2"
GLB_ANIM = f"{OUT_DIR}/goblin_warrior_v2_animated.glb"
FBX_ANIM = f"{OUT_DIR}/goblin_warrior_v2_animated.fbx"
GLB_MODELS = "/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb"
GLB_RESOURCES = "/Users/mac/Documents/code/game3/assets/resources/models/goblin_melee.glb"

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

arm = bpy.data.objects["Goblin_Rig"]
bone = arm.data.bones["Weapon_R"]
head = bone.head_local.copy()
tail = bone.tail_local.copy()
axis = (tail - head).normalized()

# Build orthonormal basis where +Z is along the weapon axis
up_ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
x_axis = up_ref.cross(axis).normalized()
y_axis = axis.cross(x_axis).normalized()

basis = Matrix((
    (x_axis.x, y_axis.x, axis.x, head.x),
    (x_axis.y, y_axis.y, axis.y, head.y),
    (x_axis.z, y_axis.z, axis.z, head.z),
    (0.0,      0.0,      0.0,    1.0),
))

# Remove old cleaver
old_weapon = bpy.data.objects.get("Goblin_Weapon_Cleaver")
if old_weapon:
    bpy.data.objects.remove(old_weapon, do_unlink=True)
old_club = bpy.data.objects.get("Goblin_Weapon_SpikedClub")
if old_club:
    bpy.data.objects.remove(old_club, do_unlink=True)

# Materials (reuse existing)
mat_wood = bpy.data.materials["M_Wood_Handle"]
mat_leather = bpy.data.materials["M_Leather_Tan"]
mat_bronze = bpy.data.materials["M_Bronze"]
mat_iron = bpy.data.materials["M_Iron_Forged"]

mesh = bpy.data.meshes.new("Goblin_Weapon_SpikedClub_Mesh")
obj = bpy.data.objects.new("Goblin_Weapon_SpikedClub", mesh)
bpy.context.collection.objects.link(obj)

obj.data.materials.append(mat_wood)    # 0
obj.data.materials.append(mat_leather) # 1
obj.data.materials.append(mat_bronze)  # 2
obj.data.materials.append(mat_iron)    # 3

bm = bmesh.new()

def add_profile_lathe(profile, segs, mat_idx):
    """profile: list of (z, radius)"""
    rings = []
    for z, r in profile:
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            v = bm.verts.new(basis @ Vector((r * math.cos(ang), r * math.sin(ang), z)))
            ring.append(v)
        rings.append(ring)
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            f.material_index = mat_idx
            f.smooth = True
    # Cap bottom & top
    fb = bm.faces.new(list(reversed(rings[0])))
    fb.material_index = mat_idx
    ft = bm.faces.new(rings[-1])
    ft.material_index = mat_idx

# 1. Bronze pommel at bottom (-0.11 to -0.055)
add_profile_lathe([
    (-0.115, 0.014),
    (-0.105, 0.030),
    (-0.085, 0.034),
    (-0.065, 0.028),
    (-0.055, 0.022),
], 10, 2)

# 2. Leather grip wrap (-0.055 to 0.11)
add_profile_lathe([
    (-0.055, 0.023),
    (-0.025, 0.026),
    ( 0.005, 0.024),
    ( 0.035, 0.027),
    ( 0.065, 0.025),
    ( 0.095, 0.028),
    ( 0.115, 0.026),
], 10, 1)

# 3. Bronze collar guard (0.11 to 0.145)
add_profile_lathe([
    (0.110, 0.027),
    (0.122, 0.038),
    (0.138, 0.038),
    (0.148, 0.030),
], 10, 2)

# 4. Chunky tapered wooden club head (0.145 to 0.55)
add_profile_lathe([
    (0.145, 0.028),
    (0.210, 0.044),
    (0.290, 0.068),
    (0.380, 0.086),
    (0.460, 0.092),
    (0.515, 0.082),
    (0.545, 0.055),
    (0.560, 0.020),
], 12, 0)

# 5. Three forged iron reinforcement bands around the club head
for bz, br, bh in [(0.265, 0.064, 0.024), (0.375, 0.090, 0.028), (0.475, 0.094, 0.026)]:
    add_profile_lathe([
        (bz - bh * 0.5, br * 0.96),
        (bz - bh * 0.3, br * 1.04),
        (bz + bh * 0.3, br * 1.04),
        (bz + bh * 0.5, br * 0.96),
    ], 12, 3)

# 6. Sharp forged iron spikes (狼牙尖刺)
def add_spike(base_local, dir_local, base_r, length, mat_idx=3, segs=6):
    d = dir_local.normalized()
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = ref.cross(d).normalized()
    v = d.cross(u).normalized()
    ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        p = base_local + (u * math.cos(ang) + v * math.sin(ang)) * base_r
        ring.append(bm.verts.new(basis @ p))
    tip = bm.verts.new(basis @ (base_local + d * length))
    for i in range(segs):
        ni = (i + 1) % segs
        f = bm.faces.new((ring[i], ring[ni], tip))
        f.material_index = mat_idx
        f.smooth = False
    fb = bm.faces.new(list(reversed(ring)))
    fb.material_index = mat_idx

# 3 staggered rows of radial spikes (6 per row = 18 spikes)
spike_rows = [
    (0.265, 0.058, 0.017, 0.070, 0.0, 0.08),
    (0.375, 0.084, 0.021, 0.088, math.pi / 6.0, 0.05),
    (0.475, 0.088, 0.020, 0.084, 0.0, 0.14),
]
for z, rad, br, slen, phase, tilt_z in spike_rows:
    for i in range(6):
        ang = phase + 2.0 * math.pi * i / 6.0
        base_p = Vector((rad * math.cos(ang), rad * math.sin(ang), z))
        s_dir = Vector((math.cos(ang), math.sin(ang), tilt_z)).normalized()
        add_spike(base_p, s_dir, br, slen, mat_idx=3, segs=6)

# Top crown spike
add_spike(Vector((0.0, 0.0, 0.545)), Vector((0.0, 0.0, 1.0)), 0.026, 0.105, mat_idx=3, segs=6)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(mesh)
bm.free()

# Bind rigidly to Weapon_R
obj.parent = arm
mod = obj.modifiers.new(name="Armature", type='ARMATURE')
mod.object = arm
vg = obj.vertex_groups.new(name="Weapon_R")
vg.add(range(len(mesh.vertices)), 1.0, 'REPLACE')

# Count total triangles across character
total_tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent == arm:
        o.data.calc_loop_triangles()
        tris = len(o.data.loop_triangles)
        total_tris += tris
        print(f"Mesh {o.name}: {tris} tris")
print(f"Total character triangles: {total_tris}")

# Save blend
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

# Export GLB (animated, all actions)
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent == arm:
        o.select_set(True)
bpy.context.view_layer.objects.active = arm

bpy.ops.export_scene.gltf(
    filepath=GLB_ANIM,
    export_format='GLB',
    use_selection=True,
    export_apply=False,
    export_animations=True,
    export_nla_strips=False,
    export_def_bones=True,
)
shutil.copy2(GLB_ANIM, GLB_MODELS)
shutil.copy2(GLB_ANIM, GLB_RESOURCES)

bpy.ops.export_scene.fbx(
    filepath=FBX_ANIM,
    use_selection=True,
    add_leaf_bones=False,
    bake_anim=True,
    path_mode='COPY',
    embed_textures=True,
)

# Render 45-degree Idle & Attack Strike preview
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 640
scene.render.resolution_y = 640

cam = bpy.data.objects.get("Camera")
if not cam:
    cam_data = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
scene.camera = cam

def look_at(obj_cam, target):
    direction = Vector(target) - obj_cam.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    obj_cam.rotation_euler = rot_quat.to_euler()

# Idle 45 deg
idle_act = bpy.data.actions.get("Idle")
if idle_act:
    arm.animation_data.action = idle_act
    scene.frame_set(1)
cam.location = Vector((-1.65, -2.05, 1.05))
look_at(cam, (-0.15, 0.0, 0.62))
scene.render.filepath = f"{OUT_DIR}/melee_club_45.png"
bpy.ops.render.render(write_still=True)

# Attack strike 45 deg
atk_act = bpy.data.actions.get("Attack")
if atk_act:
    arm.animation_data.action = atk_act
    scene.frame_set(18)
cam.location = Vector((-1.8, -2.1, 1.1))
look_at(cam, (-0.1, -0.1, 0.6))
scene.render.filepath = f"{OUT_DIR}/melee_club_attack.png"
bpy.ops.render.render(write_still=True)

print("DONE melee spiked club upgrade!")
