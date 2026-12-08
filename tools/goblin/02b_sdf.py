"""Stage 2b: sculpt as a continuous implicit surface.

Blender metaballs act as a smooth-union field. Each limb is a chain of
overlapping elements spaced closer than their influence radius, which is what
keeps the whole character a single watertight shell instead of floating blobs.
Negative elements carve the eye sockets, nostrils and mouth.
"""
import bpy, math
from mathutils import Euler


def reset():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


reset()
mb = bpy.data.metaballs.new("GoblinSculpt")
mb.resolution = 0.005
mb.render_resolution = 0.005
mb.threshold = 0.62
obj = bpy.data.objects.new("GoblinSculpt", mb)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj


def blob(pos, radius, size=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), stiffness=4.0, negative=False):
    elem = mb.elements.new()
    elem.co = pos
    elem.radius = radius
    elem.size_x, elem.size_y, elem.size_z = size
    elem.rotation = Euler(rot, "XYZ").to_quaternion()
    elem.stiffness = stiffness
    elem.use_negative = negative
    return elem


def chain(points, radius, size, rot=(0.0, 0.0, 0.0)):
    """A limb segment chain: guarantees overlap so it never breaks apart."""
    for point in points:
        blob(point, radius, size, rot)


# --- torso column: hips, belly, chest, shoulders ---
blob((0.0, 0.015, 0.335), 0.215, (1.02, 0.95, 0.82))
blob((0.0, -0.015, 0.445), 0.235, (1.05, 0.98, 0.90))
blob((0.0, -0.010, 0.560), 0.220, (1.06, 0.94, 0.84))
blob((0.0, 0.000, 0.638), 0.170, (0.96, 0.85, 0.70))
# --- head: cranium, jaw, cheeks ---
blob((0.0, 0.005, 0.792), 0.255, (1.02, 0.96, 0.92))
blob((0.0, -0.045, 0.700), 0.195, (0.98, 0.94, 0.72))
blob((0.098, -0.140, 0.722), 0.105, (1.0, 1.0, 0.9))
blob((-0.098, -0.140, 0.722), 0.105, (1.0, 1.0, 0.9))
# --- brow ridge, angled inward for the scowl ---
blob((0.102, -0.210, 0.848), 0.086, (1.65, 0.80, 0.52), rot=(0.0, -0.20, 0.0))
blob((-0.102, -0.210, 0.848), 0.086, (1.65, 0.80, 0.52), rot=(0.0, 0.20, 0.0))
# --- nose: three overlapping lobes tapering to a blunt tip ---
blob((0.0, -0.215, 0.778), 0.082, (1.05, 1.10, 0.85), stiffness=5.0)
blob((0.0, -0.278, 0.772), 0.068, (0.95, 1.10, 0.85), stiffness=5.0)
blob((0.0, -0.325, 0.765), 0.052, (0.90, 1.00, 0.80), stiffness=5.0)
# --- chin ---
blob((0.0, -0.118, 0.618), 0.095, (1.25, 1.05, 0.62))
# --- ears: chains of flattened blades, angled outward and up ---
chain([(0.195, -0.005, 0.862), (0.252, 0.000, 0.884), (0.312, 0.004, 0.906)], 0.088, (1.55, 0.40, 0.95), rot=(0.0, -0.30, 0.0))
chain([(0.340, 0.008, 0.922), (0.382, 0.010, 0.938), (0.420, 0.012, 0.950)], 0.050, (1.30, 0.30, 0.85), rot=(0.0, -0.42, 0.0))
chain([(-0.195, -0.005, 0.862), (-0.252, 0.000, 0.884), (-0.312, 0.004, 0.906)], 0.088, (1.55, 0.40, 0.95), rot=(0.0, 0.30, 0.0))
chain([(-0.340, 0.008, 0.922), (-0.382, 0.010, 0.938), (-0.420, 0.012, 0.950)], 0.050, (1.30, 0.30, 0.85), rot=(0.0, 0.42, 0.0))
# --- arms: overlapping chain from deltoid to wrist, then a mitt hand ---
for side in (1, -1):
    chain([(side * 0.212, -0.015, 0.596), (side * 0.258, -0.030, 0.528), (side * 0.292, -0.048, 0.452)], 0.082, (1.05, 1.0, 1.25), rot=(0.0, side * 0.18, 0.0))
    chain([(side * 0.310, -0.062, 0.392), (side * 0.322, -0.074, 0.330)], 0.066, (1.0, 1.0, 1.15), rot=(0.0, side * 0.10, 0.0))
    blob((side * 0.330, -0.092, 0.272), 0.070, (1.10, 1.15, 0.92))
# --- legs: thigh, shin, ankle, foot ---
for side in (1, -1):
    chain([(side * 0.098, -0.005, 0.300), (side * 0.110, -0.008, 0.222), (side * 0.118, -0.014, 0.146)], 0.086, (1.0, 1.0, 1.20))
    chain([(side * 0.124, -0.020, 0.092), (side * 0.128, -0.028, 0.050)], 0.070, (1.0, 1.05, 0.95))
    chain([(side * 0.128, -0.055, 0.032), (side * 0.130, -0.098, 0.030), (side * 0.132, -0.140, 0.028)], 0.060, (1.15, 1.35, 0.70))
# --- leather skirt band ---
blob((0.0, 0.000, 0.298), 0.190, (1.10, 1.00, 0.62))

# --- carved detail ---
for side in (1, -1):
    blob((side * 0.098, -0.248, 0.862), 0.058, (1.0, 0.95, 0.92), stiffness=5.0, negative=True)
    blob((side * 0.040, -0.318, 0.752), 0.024, (1.0, 1.0, 1.0), stiffness=5.0, negative=True)
blob((0.0, -0.262, 0.648), 0.066, (1.45, 0.85, 0.30), stiffness=5.0, negative=True)
for side in (1, -1):
    blob((side * 0.272, -0.020, 0.880), 0.072, (1.70, 0.34, 0.60), rot=(0.0, side * 0.30, 0.0), negative=True)

bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.convert(target="MESH")
mesh_obj = bpy.context.view_layer.objects.active
mesh_obj.name = "GoblinSculpt"
bpy.ops.object.shade_smooth()

result = {
    "triangles": sum(len(p.vertices) - 2 for p in mesh_obj.data.polygons),
    "verts": len(mesh_obj.data.vertices),
    "bounds": [
        [round(min(v.co[i] for v in mesh_obj.data.vertices), 4) for i in range(3)],
        [round(max(v.co[i] for v in mesh_obj.data.vertices), 4) for i in range(3)],
    ],
}
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/sdf.blend")
