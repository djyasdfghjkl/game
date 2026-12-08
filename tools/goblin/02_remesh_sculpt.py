"""Phase 2: voxel remesh + sculpt, then QuadriFlow retopology.

The blockout is one shell; voxel remesh welds every junction into a watertight
surface regardless of the 4-way edge ownership of the cage. The sculpt pass
pulls the silhouette toward the reference language (half-body head, protruding
nostril block, horizontal ears, barrel chest, short limbs). QuadriFlow then
builds a quad-dominated low-poly mesh within the WeChat budget.
"""
import bpy, bmesh, math
from mathutils import Vector

bpy.ops.wm.open_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/blockout.blend")
obj = bpy.data.objects["GoblinBlockout"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- weld into one continuous shell ---
obj.data.remesh_voxel_size = 0.010
obj.data.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
obj.name = "GoblinSculpt"
mesh = obj.data


def falloff(d, r):
    d = min(max(d / r, 0.0), 1.0)
    return d * d * (3.0 - 2.0 * d)


def scaled_delta(v, center, scale=(1.0, 1.0, 1.0)):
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
    center_v = Vector(center)
    for v in mesh.vertices:
        d = v.co - center_v
        w = falloff(d.length, radius)
        if w > 0.0:
            v.co = center_v + d * (1.0 - factor * w)


# --- proportion sculpt ---
# Barrel chest and rounded belly.
inflate((0.0, -0.02, 0.430), 0.155, 0.028, scale=(1.0, 1.3, 0.9))
inflate((0.0, 0.00, 0.560), 0.115, 0.016)
# Nose: pull the muzzle cone forward and taper its tip.
grab((0.0, -0.280, 0.740), 0.085, (0.0, -0.045, -0.006))
pinch((0.0, -0.335, 0.735), 0.045, 0.40)
# Brow ridge and eye sockets (carve).
grab((0.100, -0.240, 0.860), 0.075, (0.0, -0.018, 0.004))
grab((-0.100, -0.240, 0.860), 0.075, (0.0, -0.018, 0.004))
grab((0.085, -0.225, 0.835), 0.030, (0.0, 0.0, -0.012))
grab((-0.085, -0.225, 0.835), 0.030, (0.0, 0.0, -0.012))
# Ears: widen the blade and sharpen the tip.
for side in (1, -1):
    inflate((side * 0.300, 0.005, 0.895), 0.080, 0.022)
    pinch((side * 0.360, 0.010, 0.908), 0.055, 0.35)
# Cranium height for the half-body head.
inflate((0.0, 0.015, 0.940), 0.110, 0.022)
# Shoulders, elbows, knuckles.
for side in (1, -1):
    inflate((side * 0.200, -0.01, 0.580), 0.085, 0.020)
    inflate((side * 0.300, -0.05, 0.455), 0.065, 0.013)
    inflate((side * 0.315, -0.09, 0.270), 0.060, 0.010)
# Feet: pull toes forward.
for side in (1, -1):
    grab((side * 0.115, -0.150, 0.035), 0.075, (0.0, -0.025, 0.0))

bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.vertices_smooth(factor=0.7, repeat=4)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

# --- retopology to budget ---
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.quadriflow_remesh(
    mode="FACES",
    target_faces=2800,
    target_ratio=1,
    target_edge_length=0.1,
    use_mesh_symmetry=False,
    use_preserve_sharp=False,
    use_preserve_boundary=False,
    preserve_attributes=False,
    smooth_normals=True,
    seed=0,
)
obj.name = "GoblinBody"
mesh = obj.data
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.shade_smooth()

result = {
    "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
    "verts": len(mesh.vertices),
    "bounds": [
        [round(min(v.co[i] for v in mesh.vertices), 3) for i in range(3)],
        [round(max(v.co[i] for v in mesh.vertices), 3) for i in range(3)],
    ],
}
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/retopo.blend")
