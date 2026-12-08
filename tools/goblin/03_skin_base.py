"""Stage 1-2: skeleton-driven base mesh.

The Skin modifier grows a continuous quad shell around a graph of edges, with a
per-vertex radius. That is the standard way to get an organic base mesh with
edge loops around joints, and it produces one connected surface instead of an
assembly of primitives. Subdivision then rounds the blocky skin result.
"""
import bpy, bmesh, math
from mathutils import Vector

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

mesh = bpy.data.meshes.new("GoblinSkeleton")
obj = bpy.data.objects.new("GoblinBase", mesh)
bpy.context.collection.objects.link(obj)

# node: name -> (position, radius)
nodes = {
    # spine
    "pelvis":   ((0.0, 0.02, 0.300), 0.150),
    "belly":    ((0.0, -0.02, 0.420), 0.175),
    "chest":    ((0.0, -0.01, 0.560), 0.155),
    "neck":     ((0.0, 0.00, 0.645), 0.090),
    # head
    "head":     ((0.0, 0.01, 0.790), 0.200),
    "skull":    ((0.0, 0.02, 0.900), 0.150),
    "snout":    ((0.0, -0.15, 0.745), 0.105),
    "nose":     ((0.0, -0.285, 0.752), 0.045),
    "jaw":      ((0.0, -0.075, 0.640), 0.105),
    # ears
    "earL1":    ((0.230, 0.00, 0.870), 0.050),
    "earL2":    ((0.360, 0.01, 0.920), 0.028),
    "earL3":    ((0.455, 0.02, 0.960), 0.004),
    "earR1":    ((-0.230, 0.00, 0.870), 0.050),
    "earR2":    ((-0.360, 0.01, 0.920), 0.028),
    "earR3":    ((-0.455, 0.02, 0.960), 0.004),
    # arms
    "shL":      ((0.215, -0.01, 0.580), 0.090),
    "elL":      ((0.300, -0.05, 0.455), 0.062),
    "wrL":      ((0.335, -0.08, 0.330), 0.050),
    "handL":    ((0.345, -0.10, 0.255), 0.062),
    "shR":      ((-0.215, -0.01, 0.580), 0.090),
    "elR":      ((-0.300, -0.05, 0.455), 0.062),
    "wrR":      ((-0.335, -0.08, 0.330), 0.050),
    "handR":    ((-0.345, -0.10, 0.255), 0.062),
    # legs
    "hipL":     ((0.105, 0.00, 0.245), 0.090),
    "kneeL":    ((0.115, -0.01, 0.140), 0.072),
    "ankL":     ((0.120, -0.03, 0.048), 0.060),
    "toeL":     ((0.125, -0.190, 0.030), 0.045),
    "hipR":     ((-0.105, 0.00, 0.245), 0.090),
    "kneeR":    ((-0.115, -0.01, 0.140), 0.072),
    "ankR":     ((-0.120, -0.03, 0.048), 0.060),
    "toeR":     ((-0.125, -0.190, 0.030), 0.045),
}

edges = [
    ("pelvis", "belly"), ("belly", "chest"), ("chest", "neck"), ("neck", "head"),
    ("head", "skull"), ("head", "snout"), ("snout", "nose"), ("snout", "jaw"),
    ("head", "earL1"), ("earL1", "earL2"), ("earL2", "earL3"),
    ("head", "earR1"), ("earR1", "earR2"), ("earR2", "earR3"),
    ("chest", "shL"), ("shL", "elL"), ("elL", "wrL"), ("wrL", "handL"),
    ("chest", "shR"), ("shR", "elR"), ("elR", "wrR"), ("wrR", "handR"),
    ("pelvis", "hipL"), ("hipL", "kneeL"), ("kneeL", "ankL"), ("ankL", "toeL"),
    ("pelvis", "hipR"), ("hipR", "kneeR"), ("kneeR", "ankR"), ("ankR", "toeR"),
]

index = {name: i for i, name in enumerate(nodes)}
bm = bmesh.new()
verts = []
for name, (pos, _radius) in nodes.items():
    verts.append(bm.verts.new(Vector(pos)))
bm.verts.index_update()
for a, b in edges:
    bm.edges.new((verts[index[a]], verts[index[b]]))
bm.to_mesh(mesh)
bm.free()

bpy.context.view_layer.objects.active = obj
obj.select_set(True)

skin = obj.modifiers.new("Skin", "SKIN")
skin.use_smooth_shade = True
skin.branch_smoothing = 0.35
skin.use_x_symmetry = False

skin_layer = obj.data.skin_vertices[0].data if obj.data.skin_vertices else None
if skin_layer is None:
    # Skin modifier initialises its vertex layer lazily; force an update.
    bpy.context.view_layer.update()
    skin_layer = obj.data.skin_vertices[0].data
for name, (pos, radius) in nodes.items():
    data = skin_layer[index[name]]
    data.radius = (radius, radius)
    data.use_root = (name == "pelvis")

subsurf = obj.modifiers.new("Subdivision", "SUBSURF")
subsurf.levels = 2
subsurf.render_levels = 2

bpy.ops.object.modifier_apply(modifier="Skin")
bpy.ops.object.modifier_apply(modifier="Subdivision")

# Relax the voxel/skin artefacts into a flowing surface.
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.vertices_smooth(factor=0.5, repeat=6)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()

result = {
    "triangles": sum(len(p.vertices) - 2 for p in obj.data.polygons),
    "verts": len(obj.data.vertices),
    "bounds": [
        [round(min(v.co[i] for v in obj.data.vertices), 3) for i in range(3)],
        [round(max(v.co[i] for v in obj.data.vertices), 3) for i in range(3)],
    ],
}
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/base.blend")
