"""Stage 3: sculpt proportions on the skin base, retopology, add weapon mesh.

Sculpt pass is procedural grab/clay displacements on the continuous base mesh.
Quadriflow then produces a quad-dominated low-poly mesh within the WeChat budget,
and the club is kept as its own object for swap/upgrade.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

bpy.ops.wm.open_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/base.blend")
obj = bpy.data.objects["GoblinBase"]
mesh = obj.data
bpy.context.view_layer.objects.active = obj
obj.select_set(True)


def falloff(d, r):
    d = min(max(d / r, 0.0), 1.0)
    return d * d * (3.0 - 2.0 * d)


def scaled_delta(v, center, scale):
    d = v.co - Vector(center)
    return Vector((d.x / scale[0], d.y / scale[1], d.z / scale[2]))


def grab(center, radius, offset, scale=(1.0, 1.0, 1.0)):
    offset = Vector(offset)
    for v in mesh.vertices:
        w = falloff(scaled_delta(v, center, scale).length, radius)
        if w > 0.0:
            v.co += offset * w


def inflate(center, radius, amount, scale=(1.0, 1.0, 1.0)):
    for v in mesh.vertices:
        w = falloff(scaled_delta(v, center, scale).length, radius)
        if w > 0.0:
            v.co += v.normal * (amount * w)


def pinch(center, radius, factor):
    for v in mesh.vertices:
        d = v.co - Vector(center)
        w = falloff(d.length, radius)
        if w > 0.0:
            v.co = Vector(center) + d * (1.0 - factor * w)


# --- proportion fixes ---
# Ears: widen the blade so they read as a goblin ear, not a spike.
for side in (1, -1):
    grab((side * 0.395, 0.015, 0.948), 0.10, (0.0, 0.0, 0.0))
    inflate((side * 0.370, 0.012, 0.930), 0.085, 0.028)
    grab((side * 0.430, 0.022, 0.958), 0.055, (0.0, 0.0, 0.004))
    inflate((side * 0.235, 0.0, 0.870), 0.070, 0.018)

# Nose: pull the tip forward and down, taper to a point.
grab((0.0, -0.290, 0.752), 0.075, (0.0, -0.045, -0.008))
grab((0.0, -0.230, 0.765), 0.075, (0.0, -0.010, 0.010))
pinch((0.0, -0.310, 0.755), 0.045, 0.45)

# Cranium height and cheek mass for the half-body head.
inflate((0.0, 0.015, 0.900), 0.130, 0.024)
inflate((0.0, -0.055, 0.710), 0.120, 0.020)

# Barrel chest, rounded belly, shoulder mass.
inflate((0.0, -0.02, 0.430), 0.145, 0.030, scale=(1.0, 1.3, 0.9))
inflate((0.0, 0.0, 0.560), 0.115, 0.018)
for side in (1, -1):
    inflate((side * 0.210, -0.01, 0.580), 0.085, 0.022)
    inflate((side * 0.300, -0.05, 0.455), 0.070, 0.014)

# Hands and feet: shape the mitts and toe length.
for side in (1, -1):
    inflate((side * 0.345, -0.10, 0.255), 0.075, 0.012)
    inflate((side * 0.125, -0.150, 0.035), 0.075, 0.010, scale=(1.0, 1.6, 1.0))
    grab((side * 0.125, -0.190, 0.030), 0.060, (side * 0.010, 0.0, 0.0))

# Smooth the lumps left by the displacement.
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.vertices_smooth(factor=0.7, repeat=4)
bpy.ops.object.mode_set(mode="OBJECT")

# --- retopology with Quadriflow ---
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.quadriflow_remesh(
    mode="FACES",
    target_faces=5200,
    target_ratio=1,
    target_edge_length=0.1,
    use_mesh_symmetry=False,
    use_preserve_sharp=True,
    use_preserve_boundary=True,
    preserve_attributes=False,
    smooth_normals=False,
    seed=0,
)

obj.name = "GoblinBody"
mesh = obj.data
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.shade_smooth()

# --- weapon: independent club mesh ---
club_mesh = bpy.data.meshes.new("GoblinClub")
club_obj = bpy.data.objects.new("GoblinClub", club_mesh)
bpy.context.collection.objects.link(club_obj)
bm = bmesh.new()
# Shaft as a tapered cylinder.
shaft = bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.052, radius2=0.038, depth=0.62)
bmesh.ops.translate(bm, vec=(0.0, 0.0, -0.31), verts=shaft["verts"])
# Head: a thick sphere.
head = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.105)
bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.40), verts=head["verts"])
# Two metal spikes.
for pos, rot in (((0.12, 0.0, 0.47), (0, 0, math.pi / 2)), ((-0.12, 0.0, 0.47), (0, -math.pi / 2, 0))):
    spike = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.022, radius2=0.002, depth=0.11)
    bmesh.ops.translate(bm, vec=pos, verts=spike["verts"])
    bmesh.ops.rotate(bm, verts=spike["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(rot[2], 4, "Z"))
bm.to_mesh(club_mesh)
bm.free()

club_obj.location = (0.345, -0.105, 0.255)
club_obj.rotation_euler = (0.22, 0.0, -0.10)
club_obj.scale = (0.85, 0.85, 0.85)
bpy.ops.object.select_all(action="DESELECT")
club_obj.select_set(True)
bpy.context.view_layer.objects.active = club_obj
bpy.ops.object.shade_smooth()

result = {
    "body": {
        "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
        "verts": len(mesh.vertices),
    },
    "club": {
        "triangles": sum(len(p.vertices) - 2 for p in club_mesh.polygons),
        "verts": len(club_mesh.vertices),
    },
    "bounds": [
        [round(min(v.co[i] for v in mesh.vertices), 3) for i in range(3)],
        [round(max(v.co[i] for v in mesh.vertices), 3) for i in range(3)],
    ],
}
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/retopo.blend")
