"""Phase 3-5: sculpt on the closed-skin base, retopologize, assign materials,
add the club, and export a WeChat-friendly GLB.

Base is the closed manifold shell from 03 (Skin + Subdivision applied). All
sculpt ops keep it manifold, then QuadriFlow rebuilds it to the budget. The
club is a separate object so it can be upgraded/swapped later.
"""
import bpy, bmesh, math
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/base.blend")
obj = bpy.data.objects["GoblinBase"]
obj.name = "GoblinBody"
mesh = obj.data
bpy.context.view_layer.objects.active = obj
obj.select_set(True)


def falloff(d, r):
    d = min(max(d / r, 0.0), 1.0)
    return d * d * (3.0 - 2.0 * d)


def sd(v, center, scale):
    d = v.co - Vector(center)
    return Vector((d.x / scale[0], d.y / scale[1], d.z / scale[2]))


def grab(center, radius, offset, scale=(1, 1, 1)):
    offset = Vector(offset)
    for v in mesh.vertices:
        w = falloff(sd(v, center, scale).length, radius)
        if w > 0:
            v.co += offset * w


def inflate(center, radius, amount, scale=(1, 1, 1)):
    for v in mesh.vertices:
        w = falloff(sd(v, center, scale).length, radius)
        if w > 0:
            v.co += v.normal * (amount * w)


def pinch(center, radius, factor):
    c = Vector(center)
    for v in mesh.vertices:
        d = v.co - c
        w = falloff(d.length, radius)
        if w > 0:
            v.co = c + d * (1.0 - factor * w)


# ---------------- sculpt ----------------
# Barrel chest and round belly (mobile-game chunky silhouette).
inflate((0, -0.02, 0.43), 0.16, 0.030, (1, 1.35, 0.95))
inflate((0, 0.00, 0.56), 0.12, 0.018)
# Shoulders.
for s in (1, -1):
    inflate((s * 0.21, -0.01, 0.585), 0.09, 0.022)
    inflate((s * 0.30, -0.05, 0.455), 0.07, 0.014)

# Muzzle: pull the snout node forward and down, taper the tip.
grab((0, -0.15, 0.745), 0.12, (0, -0.030, -0.004))
grab((0, -0.245, 0.740), 0.09, (0, -0.045, -0.006))
pinch((0, -0.29, 0.735), 0.05, 0.40)
# Nostril crease.
grab((0, -0.20, 0.720), 0.03, (0, 0.008, -0.004))

# Brow ridge + eye hollows.
for s in (1, -1):
    inflate((s * 0.10, -0.235, 0.862), 0.075, 0.014, (1.4, 0.8, 1))
    pinch((s * 0.085, -0.225, 0.838), 0.032, 0.30)

# Ears: widen into a goblin blade, sharpen the tips.
for s in (1, -1):
    inflate((s * 0.30, 0.005, 0.89), 0.09, 0.024)
    inflate((s * 0.38, 0.012, 0.92), 0.06, 0.018)
    pinch((s * 0.43, 0.018, 0.945), 0.05, 0.35)

# Hands and feet.
for s in (1, -1):
    inflate((s * 0.34, -0.10, 0.255), 0.075, 0.014)
    inflate((s * 0.13, -0.19, 0.035), 0.08, 0.012, (1, 1.7, 1))
    grab((s * 0.13, -0.24, 0.03), 0.06, (0, -0.015, 0))

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.vertices_smooth(factor=0.6, repeat=3)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

# ---------------- retopology ----------------
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
try:
    bpy.ops.object.quadriflow_remesh(
        mode="FACES", target_faces=3000, target_ratio=1,
        target_edge_length=0.1, use_mesh_symmetry=False,
        use_preserve_sharp=False, use_preserve_boundary=False,
        preserve_attributes=False, smooth_normals=True, seed=0,
    )
    retopo = True
except Exception as exc:
    retopo = False
    print("QUADRIFLOW_FAILED", exc)

obj = bpy.context.view_layer.objects.active
mesh = obj.data
obj.name = "GoblinBody"

# ---------------- materials ----------------
def make_mat(name, rgb, rough=0.72, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

skin = make_mat("GoblinSkin", (0.20, 0.52, 0.20))
eye = make_mat("GoblinEye", (1.00, 0.70, 0.03), rough=0.3)
tooth = make_mat("GoblinTooth", (0.96, 0.94, 0.87), rough=0.35)

mesh.materials.clear()
mesh.materials.append(skin)
mesh.materials.append(eye)
mesh.materials.append(tooth)

def assign_material(center, radius, material_index):
    c = Vector(center)
    for poly in mesh.polygons:
        p_center = Vector((0.0, 0.0, 0.0))
        for v in poly.vertices:
            p_center += mesh.vertices[v].co
        p_center /= len(poly.vertices)
        if (p_center - c).length <= radius:
            poly.material_index = material_index

# Eye yellow patches on both eye hollows.
for s in (1, -1):
    assign_material((s * 0.085, -0.225, 0.838), 0.036, 1)
# Teeth tusk patches at the lower jaw tip.
assign_material((0, -0.155, 0.640), 0.05, 2)

# ---------------- club (independent object) ----------------
club_mesh = bpy.data.meshes.new("GoblinClub")
club_obj = bpy.data.objects.new("GoblinClub", club_mesh)
bpy.context.collection.objects.link(club_obj)
bm = bmesh.new()
shaft = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.05, radius2=0.036, depth=0.62)
bmesh.ops.translate(bm, vec=(0, 0, -0.31), verts=shaft["verts"])
head = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.10)
bmesh.ops.translate(bm, vec=(0, 0, 0.40), verts=head["verts"])
for side in (1, -1):
    spike = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.021, radius2=0.002, depth=0.11)
    bmesh.ops.translate(bm, vec=(side * 0.115, 0, 0.47), verts=spike["verts"])
    bmesh.ops.rotate(bm, verts=spike["verts"], cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.pi / 2, 4, "Y"))
bm.to_mesh(club_mesh)
bm.free()

wood = make_mat("GoblinWood", (0.28, 0.17, 0.09))
metal = make_mat("GoblinIron", (0.63, 0.66, 0.68), rough=0.38, metal=0.6)
club_mesh.materials.append(wood)
club_mesh.materials.append(metal)
# Assign metal to the head and spikes by material slots.
for i, poly in enumerate(club_mesh.polygons):
    z = club_mesh.vertices[club_mesh.polygons[i].vertices[0]].co.z
    if 0.30 < z < 0.52 or any(
        club_mesh.vertices[v].co.length > 0.10 and club_mesh.vertices[v].co.z > 0.35
        for v in club_mesh.polygons[i].vertices
    ):
        poly.material_index = 1

club_obj.location = (0.345, -0.105, 0.26)
club_obj.rotation_euler = (0.20, 0.0, -0.10)
bpy.ops.object.select_all(action="DESELECT")
club_obj.select_set(True)
bpy.context.view_layer.objects.active = club_obj
bpy.ops.object.shade_smooth()

# ---------------- export ----------------
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/final.blend")
bpy.ops.export_scene.gltf(
    filepath="/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb",
    export_format="GLB",
    export_yup=True,
    export_apply=True,
    export_animations=False,
    export_cameras=False,
    export_lights=False,
    export_materials="EXPORT",
)

result = {
    "retopo_ok": retopo,
    "body": {
        "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
        "verts": len(mesh.vertices),
    },
    "club": {
        "triangles": sum(len(p.vertices) - 2 for p in club_mesh.polygons),
        "verts": len(club_mesh.vertices),
    },
    "materials": [m.name for m in bpy.data.materials],
}
