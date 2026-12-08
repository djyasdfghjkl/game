"""Phase final: voxel shell -> sculpt proportions -> smooth+decimate ->
materials -> club -> GLB for WeChat.

Uses blockout.blend as source (proven: voxel remesh yields one closed,
non-manifold-free shell). Sculpt is analytic (grab/clay/pinch), then the dense
voxel mesh is smoothed and decimated to the game budget. The club is separate.
"""
import bpy, bmesh, math
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/blockout.blend")
obj = bpy.data.objects["GoblinBlockout"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

obj.data.remesh_voxel_size = 0.012
obj.data.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
obj.name = "GoblinSculpt"
mesh = obj.data

def falloff(d, r):
    t = min(max(1.0 - d / r, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)

def sd(v, center, scale):
    d = v.co - Vector(center)
    return Vector((d.x/scale[0], d.y/scale[1], d.z/scale[2]))

def grab(center, radius, offset, scale=(1,1,1)):
    offset = Vector(offset)
    for v in mesh.vertices:
        w = falloff(sd(v, center, scale).length, radius)
        if w > 0: v.co += offset * w

def inflate(center, radius, amount, scale=(1,1,1)):
    for v in mesh.vertices:
        w = falloff(sd(v, center, scale).length, radius)
        if w > 0: v.co += v.normal * (amount * w)

def pinch(center, radius, factor):
    c = Vector(center)
    for v in mesh.vertices:
        d = v.co - c
        w = falloff(d.length, radius)
        if w > 0: v.co = c + d * (1.0 - factor * w)

# ---------------- sculpt ----------------
inflate((0.0, -0.04, 0.42), 0.18, 0.028, (1.0, 1.4, 0.95))   # belly
inflate((0.0,  0.00, 0.56), 0.13, 0.016)                       # chest
for s in (1, -1):
    inflate((s*0.20, -0.01, 0.585), 0.09, 0.020)
    inflate((s*0.30, -0.05, 0.455), 0.07, 0.012)
# Muzzle
grab((0.0, -0.200, 0.760), 0.10, (0.0, -0.025, -0.005))
grab((0.0, -0.280, 0.740), 0.08, (0.0, -0.040, -0.006))
pinch((0.0, -0.315, 0.738), 0.05, 0.38)
# Brow + eye hollows
for s in (1, -1):
    inflate((s*0.105, -0.240, 0.860), 0.075, 0.014, (1.4, 0.8, 1.0))
    pinch((s*0.088, -0.228, 0.838), 0.032, 0.30)
# Ears
for s in (1, -1):
    inflate((s*0.300, 0.005, 0.895), 0.09, 0.022)
    inflate((s*0.380, 0.012, 0.915), 0.06, 0.015)
    pinch((s*0.430, 0.018, 0.935), 0.05, 0.32)
# Hands + feet
for s in (1, -1):
    inflate((s*0.315, -0.09, 0.27), 0.07, 0.012)
    inflate((s*0.115, -0.14, 0.035), 0.08, 0.010, (1.0, 1.7, 1.0))
    grab((s*0.115, -0.19, 0.030), 0.06, (0.0, -0.012, 0.0))

# ---------------- smooth + decimate ----------------
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.vertices_smooth(factor=0.6, repeat=3)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
dec = obj.modifiers.new("Decimate", "DECIMATE")
dec.decimate_type = "COLLAPSE"
dec.ratio = 0.10
bpy.ops.object.modifier_apply(modifier="Decimate")
obj.name = "GoblinBody"
mesh = obj.data

# ---------------- materials ----------------
def make_mat(name, rgb, rough=0.72, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

skin = make_mat("GoblinSkin", (0.20, 0.53, 0.20))
belly = make_mat("GoblinBelly", (0.42, 0.66, 0.28))
leather = make_mat("GoblinLeather", (0.42, 0.27, 0.14))
eye = make_mat("GoblinEye", (1.00, 0.70, 0.03), rough=0.3)
tooth = make_mat("GoblinTooth", (0.96, 0.94, 0.87), rough=0.35)
wood = make_mat("GoblinWood", (0.28, 0.17, 0.09))
metal = make_mat("GoblinIron", (0.62, 0.65, 0.67), rough=0.38, metal=0.6)

mesh.materials.clear()
for m in (skin, belly, leather, eye, tooth):
    mesh.materials.append(m)

def assign(center, radius, index):
    c = Vector(center)
    for poly in mesh.polygons:
        acc = Vector((0,0,0))
        for v in poly.vertices:
            acc += mesh.vertices[v].co
        p = acc / len(poly.vertices)
        if (p - c).length <= radius:
            poly.material_index = index

assign((0.0, -0.06, 0.43), 0.12, 1)
assign((0.0,  0.02, 0.32), 0.19, 2)
for s in (1, -1):
    assign((s*0.088, -0.228, 0.838), 0.038, 3)
assign((0.0, -0.12, 0.645), 0.05, 4)

# ---------------- club ----------------
club_mesh = bpy.data.meshes.new("GoblinClub")
club_obj = bpy.data.objects.new("GoblinClub", club_mesh)
bpy.context.collection.objects.link(club_obj)
bm = bmesh.new()
shaft = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.045, radius2=0.032, depth=0.55)
bmesh.ops.translate(bm, vec=(0,0,-0.275), verts=shaft["verts"])
head = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.095)
bmesh.ops.translate(bm, vec=(0,0,0.36), verts=head["verts"])
for side in (1, -1):
    spike = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.019, radius2=0.002, depth=0.10)
    bmesh.ops.translate(bm, vec=(side*0.105, 0, 0.425), verts=spike["verts"])
    bmesh.ops.rotate(bm, verts=spike["verts"], cent=(side*0.105, 0, 0.425), matrix=__import__("mathutils").Matrix.Rotation(math.pi/2, 4, "Y"))
bm.to_mesh(club_mesh)
bm.free()

for poly in club_mesh.polygons:
    poly.material_index = 1 if any(club_mesh.vertices[v].co.z > 0.28 for v in poly.vertices) else 0
club_mesh.materials.append(wood)
club_mesh.materials.append(metal)

club_obj.location = (0.345, -0.115, 0.300)
club_obj.rotation_euler = (0.20, 0.0, -0.10)
bpy.ops.object.select_all(action="DESELECT")
club_obj.select_set(True)
bpy.context.view_layer.objects.active = club_obj
bpy.ops.object.shade_smooth()

# ---------------- export ----------------
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/goblin_final.blend")
bpy.ops.export_scene.gltf(
    filepath="/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb",
    export_format="GLB", export_yup=True, export_apply=True,
    export_animations=False, export_cameras=False, export_lights=False,
    export_materials="EXPORT",
)

result = {
    "body": {"triangles": sum(len(p.vertices)-2 for p in mesh.polygons), "verts": len(mesh.vertices)},
    "club": {"triangles": sum(len(p.vertices)-2 for p in club_mesh.polygons), "verts": len(club_mesh.vertices)},
    "bounds_body": [[round(min(v.co[i] for v in mesh.vertices),3) for i in range(3)],
                    [round(max(v.co[i] for v in mesh.vertices),3) for i in range(3)]],
    "materials": [m.name for m in bpy.data.materials],
    "output": "/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb",
}
