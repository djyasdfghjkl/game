"""Goblin dusk camp battlefield -> GLB (Y-up, metres, low-poly, flat palette).

Run:  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/map/build_map.py

Game coords: x = left/right lane axis, y = up, z = depth (camera looks toward -z).
Blender coords: (x, -z, y); glTF exporter converts back to Y-up.
Battle rules: battlefieldHalfWidth=30, laneHalfDepth=6.2, spawn x=+-27.6.
Light is assumed to come from the upper-left (see BattleManager.setupBattleLighting).
"""
import bpy, bmesh, math, random, os
from mathutils import Matrix, Vector

ROOT = "/Users/mac/Documents/code/game3"
OUT_GLB = ROOT + "/assets/resources/models/map/goblin_camp_battlefield.glb"
OUT_BLEND = ROOT + "/tools/map/battlefield.blend"
OUT_PNG = ROOT + "/tools/map/battlefield_preview.png"
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
rng = random.Random(20261208)


def rr(a, b):
    return rng.uniform(a, b)


def lin(c):
    return (c / 255.0) ** 2.2


# ---- palette (about 26 flat colours, no noise textures) ---------------------
PALETTE = {
    "grass": (58, 78, 44), "grassDark": (44, 62, 36), "grassLight": (92, 112, 58),
    "dirt": (104, 80, 52), "dirt2": (124, 96, 62), "mud": (72, 56, 40), "scorch": (34, 28, 24),
    "wood": (98, 66, 40), "woodDark": (62, 42, 28), "bark": (52, 40, 34),
    "thatch": (130, 104, 56), "hide": (96, 68, 46), "clay": (120, 80, 52),
    "bone": (226, 214, 178), "stone": (104, 108, 94), "stoneDark": (66, 70, 62),
    "moss": (74, 98, 52), "bush": (40, 66, 40), "thorn": (30, 38, 28),
    "ridge1": (40, 46, 36), "ridge2": (92, 74, 76), "black": (10, 12, 10), "mush": (134, 92, 70),
}
EMISSIVE = {"soul": ((124, 255, 110), 3.0), "ember": ((255, 140, 50), 3.0)}
mats = {}


def get_mat(key):
    if key in mats:
        return mats[key]
    m = bpy.data.materials.new("m_" + key)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if key in EMISSIVE:
        col, strength = EMISSIVE[key]
        base = col
    else:
        base = PALETTE[key]
        strength = 0
    bsdf.inputs["Base Color"].default_value = (lin(base[0]), lin(base[1]), lin(base[2]), 1)
    bsdf.inputs["Roughness"].default_value = 1.0
    if key in EMISSIVE:
        bsdf.inputs["Emission Color"].default_value = (lin(base[0]), lin(base[1]), lin(base[2]), 1)
        bsdf.inputs["Emission Strength"].default_value = strength
    m.diffuse_color = (lin(base[0]), lin(base[1]), lin(base[2]), 1)
    mats[key] = m
    return m


bms = {}


def bm_for(key):
    if key not in bms:
        bms[key] = bmesh.new()
    return bms[key]


def xf(x, y, z, rot=0.0, w=1.0, h=1.0, l=1.0, tilt=0.0):
    return (Matrix.Translation((x, -z, y)) @ Matrix.Rotation(rot, 4, "Z")
            @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Diagonal((w, l, h, 1.0)))


def box(key, x, y, z, w, h, l, rot=0.0, tilt=0.0):
    bmesh.ops.create_cube(bm_for(key), size=1.0, matrix=xf(x, y, z, rot, w, h, l, tilt))


def cyl(key, x, y, z, r, h, seg=8, r2=None, rot=0.0, tilt=0.0, sw=1.0, sl=1.0):
    bmesh.ops.create_cone(bm_for(key), cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=(r if r2 is None else r2), depth=h,
                          matrix=xf(x, y, z, rot, sw, 1.0, sl, tilt))


def pyramid(key, x, y, z, w, h, l, rot=0.0):
    bmesh.ops.create_cone(bm_for(key), cap_ends=True, cap_tris=False, segments=4,
                          radius1=0.7071, radius2=0.0, depth=1.0,
                          matrix=xf(x, y, z, rot + math.pi / 4, w, h, l))


def ico(key, x, y, z, r, w=1.0, h=1.0, l=1.0, rot=0.0, sub=1):
    bmesh.ops.create_icosphere(bm_for(key), subdivisions=sub, radius=r,
                               matrix=xf(x, y, z, rot, w, h, l))


# ---- ground ----------------------------------------------------------------
box("grass", 0, -0.3, -5, 140, 0.6, 100)
box("dirt", 0, 0.02, 0, 74, 0.04, 13.4)
box("dirt2", 0, 0.04, 0, 66, 0.04, 7.2)

for _ in range(46):  # ragged road edge + worn patches
    side = rng.choice([-1, 1])
    cyl("dirt", rr(-34, 34), 0.03, side * rr(6.0, 7.6), rr(0.9, 2.2), 0.06, 7, rot=rr(0, 3))
for _ in range(26):
    cyl("dirt2", rr(-30, 30), 0.055, rr(-3.6, 3.6), rr(0.9, 2.4), 0.05, 7, rot=rr(0, 3))
for _ in range(16):
    cyl("mud", rr(-28, 28), 0.065, rr(-5.5, 5.5), rr(0.5, 1.3), 0.04, 6, rot=rr(0, 3))
for _ in range(10):
    cyl("scorch", rr(-26, 26), 0.075, rr(-5, 5), rr(0.4, 0.9), 0.03, 6, rot=rr(0, 3))
for _ in range(60):  # two-tone meadow patches off the road
    z = rr(8.5, 24) if rng.random() < 0.5 else -rr(8.5, 40)
    key = "grassDark" if rng.random() < 0.6 else "moss"
    cyl(key, rr(-55, 55), 0.02, z, rr(2, 5), 0.04, 8, rot=rr(0, 3))

# ---- grass tufts / pebbles / bones on the lane ---------------------------------
for _ in range(190):
    z = rr(7.6, 20) if rng.random() < 0.4 else -rr(7.6, 22)
    if rng.random() < 0.18:
        z = rng.choice([-1, 1]) * rr(6.3, 7.4)
    x = rr(-52, 52)
    for k in range(3):
        cyl("grassLight" if k != 1 else "moss", x + rr(-0.12, 0.12), 0.22, z + rr(-0.12, 0.12),
            0.07, rr(0.35, 0.6), 4, r2=0.0, rot=rr(0, 3), tilt=rr(-0.35, 0.35))
for _ in range(46):
    ico("stone" if rng.random() < 0.6 else "stoneDark", rr(-32, 32), 0.08, rr(-6.2, 6.2),
        rr(0.1, 0.22), rr(1, 1.5), rr(0.5, 0.8), rr(1, 1.4), rot=rr(0, 3), sub=0)
for _ in range(28):  # skulls and bones left behind
    x, z = rr(-27, 27), rr(-6, 6)
    if rng.random() < 0.5:
        ico("bone", x, 0.1, z, 0.13, 1.0, 0.85, 1.0, sub=0)
        box("black", x + 0.05, 0.12, z + 0.1, 0.05, 0.04, 0.03)
    else:
        box("bone", x, 0.08, z, rr(0.5, 0.9), 0.07, 0.09, rot=rr(0, 3))
for _ in range(12):  # broken spears stuck in the dirt
    box("woodDark", rr(-24, 24), 0.45, rr(-6, 6), 0.06, 1.0, 0.06, rot=rr(0, 3), tilt=rr(0.3, 0.6))


# ---- crooked huts, jars, barrels -------------------------------------------------
def hut(x, z, s=1.0, rot=0.0):
    box("wood", x, 1.0 * s, z, 3.0 * s, 2.0 * s, 2.6 * s, rot)
    box("woodDark", x, 1.0 * s, z, 3.1 * s, 0.14 * s, 2.7 * s, rot)  # plank band
    box("woodDark", x - 0.9 * s * math.cos(rot), 0.9 * s, z + 1.31 * s, 0.7 * s, 1.5 * s, 0.05, rot)  # door
    pyramid("thatch", x, 2.0 * s + 0.9 * s, z, 4.1 * s, 1.8 * s, 3.7 * s, rot)
    cyl("woodDark", x + 0.2, 3.9 * s, z, 0.07 * s, 0.7 * s, 5)
    ico("bone", x + 0.2, 4.35 * s, z, 0.22 * s, 1.0, 0.9, 1.0, sub=0)  # skull on the ridge
    # bone chime hanging from the eave
    cx, cz = x + 1.7 * s, z + 1.5 * s
    box("hide", cx, 1.75 * s, cz, 0.04, 0.7 * s, 0.04)
    for k in range(3):
        box("bone", cx + (k - 1) * 0.16, 1.2 * s - k * 0.04, cz + 0.02, 0.05, 0.3 * s, 0.05, tilt=0.1)


def jar(x, z, s=1.0):
    cyl("clay", x, 0.45 * s, z, 0.38 * s, 0.9 * s, 7, r2=0.52 * s)
    cyl("woodDark", x, 0.92 * s, z, 0.5 * s, 0.07 * s, 7)
    ico("soul", x, 1.12 * s, z, 0.26 * s, 1.0, 1.25, 1.0, sub=1)  # soul fire


def barrel(x, z, s=1.0):
    cyl("woodDark", x, 0.42 * s, z, 0.4 * s, 0.84 * s, 8, r2=0.36 * s)
    cyl("hide", x, 0.22 * s, z, 0.425 * s, 0.07 * s, 8)
    cyl("hide", x, 0.62 * s, z, 0.4 * s, 0.07 * s, 8)


def tent(x, z, s=1.0, rot=0.0):
    pyramid("hide", x, 1.1 * s, z, 3.0 * s, 2.2 * s, 3.0 * s, rot)
    box("woodDark", x, 0.55 * s, z + 1.12 * s, 0.7 * s, 1.1 * s, 0.05, rot)
    cyl("woodDark", x, 2.5 * s, z, 0.05, 0.8 * s, 5)


def dead_tree(x, z, s=1.0):
    cyl("bark", x, 2.0 * s, z, 0.34 * s, 4.0 * s, 6, r2=0.1 * s, rot=rr(0, 3))
    for k in range(3):
        a = rr(0, 6.28)
        box("bark", x + math.cos(a) * 0.5 * s, (2.6 + k * 0.5) * s, z + math.sin(a) * 0.5 * s,
            0.1, 1.3 * s, 0.1, rot=a, tilt=rr(0.6, 1.0))


def mushroom(x, z, s=1.0):
    cyl("bone", x, 0.15 * s, z, 0.07 * s, 0.3 * s, 5)
    cyl("mush", x, 0.34 * s, z, 0.22 * s, 0.14 * s, 6, r2=0.04 * s)


hut_x = [-25, -17, -8.5, 1.5, 11, 20, 28]
for i, x in enumerate(hut_x):
    hut(x + rr(-0.8, 0.8), -rr(10.8, 13.0), rr(0.95, 1.25), rr(-0.22, 0.22))
tent(-21, -9.6, 0.9, 0.3)
tent(6, -9.8, 1.0, -0.2)
tent(24, -9.5, 0.9, 0.15)
for x in [-29, -21.5, -13, -4, 5.5, 15, 25]:
    jar(x + rr(-0.6, 0.6), -rr(8.4, 9.3), rr(0.9, 1.15))
for x in [-27, -19, -10, -1, 8, 17, 26]:
    barrel(x + rr(-0.6, 0.6), -rr(8.6, 9.6), rr(0.9, 1.2))
    if rng.random() < 0.7:
        barrel(x + rr(0.7, 1.3), -rr(8.2, 9.2), rr(0.8, 1.0))
for x in [-33, -14, 12, 33, -44, 44]:
    dead_tree(x + rr(-1, 1), -rr(15, 19), rr(0.9, 1.4))
for _ in range(26):
    mushroom(rr(-40, 40), rng.choice([-1, 1]) * rr(8, 15), rr(0.8, 1.6))

# ---- lane fence of short stakes (zone divider) and torches -------------------------
for side, zf in ((-1, -7.5), (1, 7.5)):
    x = -33.0
    while x < 33.0:
        h = rr(0.8, 1.15) if side < 0 else rr(0.5, 0.8)
        cyl("wood", x, h / 2, zf + rr(-0.06, 0.06), 0.11, h, 5)
        cyl("woodDark", x, h + 0.14, zf, 0.11, 0.28, 5, r2=0.0)
        x += rr(0.9, 1.3)
    box("hide", 0, 0.5 if side < 0 else 0.32, zf, 66, 0.07, 0.07)
for x in range(-30, 31, 6):
    cyl("woodDark", x, 0.9, -7.9, 0.07, 1.8, 5)
    ico("ember", x, 1.9, -7.9, 0.17, 1.0, 1.4, 1.0, sub=0)

# ---- left: goblin palisade wall + gate + watchtowers ---------------------------------
box("stoneDark", -31.6, 0.35, 0, 1.8, 0.7, 18.6)
z = -8.6
while z <= 8.61:
    if abs(z) > 1.7:
        h = rr(3.0, 3.8)
        cyl("wood", -31.3 + rr(-0.12, 0.12), 0.7 + h / 2, z, 0.3, h, 6)
        cyl("woodDark", -31.3, 0.7 + h + 0.3, z, 0.3, 0.6, 6, r2=0.0)
    z += 0.68
box("hide", -31.0, 2.1, 0, 0.12, 0.14, 18.0)
box("hide", -31.0, 3.0, 0, 0.12, 0.14, 18.0)
for sz in (-1, 1):
    box("woodDark", -31.3, 2.4, sz * 2.0, 0.7, 4.2, 0.7)
box("woodDark", -31.3, 4.5, 0, 0.7, 0.55, 4.7)
ico("bone", -30.9, 5.0, 0, 0.5, 0.9, 1.0, 1.1, sub=1)
for sz in (-1, 1):  # two watchtowers
    tz = sz * 9.2
    box("wood", -31.4, 2.4, tz, 1.7, 4.8, 1.7)
    box("woodDark", -31.4, 4.9, tz, 2.6, 0.3, 2.6)
    pyramid("thatch", -31.4, 6.0, tz, 3.0, 1.9, 3.0)
    cyl("woodDark", -30.2, 1.4, tz + sz * 0.1, 0.08, 2.8, 5)
    ico("soul", -30.2, 3.0, tz, 0.3, 1.0, 1.2, 1.0, sub=1)
for sz in (-1, 1):  # sandbag-like barrels in front of the wall
    for k in range(3):
        barrel(-29.4, sz * (3.4 + k * 1.1), 0.9)

# ---- right: enemy thicket and bone totems ---------------------------------------
for _ in range(60):
    x = rr(31.0, 38.0)
    z = rr(-10, 10)
    h = rr(1.4, 3.6)
    cyl("thorn", x, h / 2, z, rr(0.18, 0.4), h, 5, r2=0.0, rot=rr(0, 3), tilt=rr(-0.35, 0.35))
for tz in (-4.5, 4.5):
    cyl("woodDark", 31.5, 2.2, tz, 0.3, 4.4, 6)
    for k in range(3):
        ico("bone", 31.5, 3.2 + k * 0.55, tz, 0.3, 1.0, 0.9, 1.0, sub=0)
    ico("ember", 31.5, 5.0, tz, 0.22, 1.0, 1.3, 1.0, sub=0)

# ---- foreground bushes / rocks (kept sparse so the UI stays readable) ----------------
for _ in range(26):
    ico("bush", rr(-52, 52), 0.4, rr(11, 20), rr(0.7, 1.3), 1.4, 0.8, 1.2, rot=rr(0, 3))
for _ in range(20):
    ico("stoneDark" if rng.random() < 0.5 else "stone", rr(-50, 50), 0.4, rr(9.5, 18),
        rr(0.5, 1.1), 1.3, 0.8, 1.0, rot=rr(0, 3))

# ---- horizon: ridge silhouettes and the enemy tide -------------------------------------
x = -80.0
while x < 80:
    r = rr(18, 24)
    h = rr(3, 5)
    cyl("ridge2", x, h / 2 - 1, -50 - rr(0, 4), r, h, 7, r2=r * rr(0.35, 0.5), rot=rr(0, 3))
    x += rr(14, 19)
x = -72.0
while x < 72:
    r = rr(10, 14)
    h = rr(1.4, 2.4)
    cyl("ridge1", x, h / 2 - 0.6, -33 - rr(0, 3), r, h, 7, r2=r * rr(0.4, 0.55), rot=rr(0, 3))
    x += rr(11, 15)
for _ in range(150):  # tiny black silhouettes crawling over the ridge line
    x = rr(-52, 52)
    z = -rr(24.5, 28.5)
    h = rr(0.9, 1.5)
    box("black", x, h / 2, z, 0.45, h, 0.3)
    cyl("black", x, h + 0.12, z, 0.17, 0.3, 5)
    if rng.random() < 0.4:
        box("black", x + 0.3, h * 0.9, z, 0.06, h * 1.3, 0.06, tilt=rr(-0.15, 0.15))

# ---- build objects -------------------------------------------------------------------------
objs = []
total_tris = 0
for key, bm in bms.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("map_" + key)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_mat(key))
    ob = bpy.data.objects.new("Map_" + key, me)
    bpy.context.scene.collection.objects.link(ob)
    objs.append(ob)
    total_tris += sum(len(p.vertices) - 2 for p in me.polygons)
print("MAP_TRIS", total_tris, "MESHES", len(objs), "MATERIALS", len(mats))

# ---- preview camera mirrors BattleManager.setupBattleCamera -------------------------------------
scene = bpy.context.scene
cam_data = bpy.data.cameras.new("PrevCam")
cam_data.sensor_fit = "VERTICAL"
cam_data.sensor_height = 24.0
cam_data.lens = 12.0 / math.tan(math.radians(22.5))
cam = bpy.data.objects.new("PrevCam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -31.0, 20.0)
target = bpy.data.objects.new("Target", None)
scene.collection.objects.link(target)
target.location = (0, 0.35, 1.05)
con = cam.constraints.new("TRACK_TO")
con.target = target
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"
scene.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 5.0
sun.data.color = (1.0, 0.7, 0.45)
sun.rotation_euler = (math.radians(50), 0, math.radians(-50))  # from upper-left
scene.collection.objects.link(sun)
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.filepath = OUT_PNG
try:
    scene.render.engine = "BLENDER_EEVEE"
except Exception:
    scene.render.engine = "BLENDER_WORKBENCH"
scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.55, 0.30, 0.22)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

bpy.ops.object.select_all(action="DESELECT")
for ob in objs:
    ob.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", use_selection=True,
                          export_apply=True, export_yup=True)
print("EXPORTED", OUT_GLB, os.path.getsize(OUT_GLB))
try:
    bpy.ops.render.render(write_still=True)
    print("RENDERED", OUT_PNG)
except Exception as e:
    print("RENDER_FAILED", e)
