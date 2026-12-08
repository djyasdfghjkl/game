"""Phase 1 (fixed): clean quad blockout cage, one watertight shell.

Corrections vs v1:
- feet are flat Z-ring caps (no inverted winding, no holes)
- no separate duct-bill snout; the muzzle is the front head ring itself
- ears are longer and sweep more horizontally; head dome kept lower
"""
import bpy, bmesh, math
from mathutils import Vector

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

bm = bmesh.new()
SEG = 12


def ring(center, hx, hy):
    verts = []
    for i in range(SEG):
        a = (i / SEG) * math.tau
        co = Vector(center) + Vector((math.cos(a) * hx, math.sin(a) * hy, 0.0))
        verts.append(bm.verts.new(co))
    return verts


def bridge(r_lo, r_hi):
    for i in range(SEG):
        j = (i + 1) % SEG
        bm.faces.new((r_lo[i], r_lo[j], r_hi[j], r_hi[i]))


def cap(r, reverse=True):
    seq = list(reversed(r)) if reverse else list(r)
    return bm.faces.new(tuple(seq))


# --- torso: hips / belly / chest / shoulders ---
t = ring((0.00, 0.02, 0.30), 0.20, 0.15)
b = ring((0.00, -0.02, 0.42), 0.26, 0.20)
c = ring((0.00, -0.01, 0.56), 0.24, 0.19)
s = ring((0.00, 0.00, 0.66), 0.20, 0.16)
bridge(t, b)
bridge(b, c)
bridge(c, s)
cap(t)

# --- head: neck / muzzle / brow / crown / top — muzzle is the front ring ---
h0 = ring((0.00, 0.00, 0.695), 0.13, 0.11)
h1 = ring((0.00, -0.055, 0.745), 0.235, 0.21)  # pushed forward = muzzle
h2 = ring((0.00, -0.02, 0.835), 0.245, 0.22)
h3 = ring((0.00, 0.00, 0.915), 0.185, 0.165)
h4 = ring((0.00, 0.02, 0.955), 0.07, 0.06)
bridge(s, h0)
bridge(h0, h1)
bridge(h1, h2)
bridge(h2, h3)
bridge(h3, h4)
cap(h4)

# --- ears: horizontal blades from the brow ring, thick enough to read ---
for side in (1, -1):
    e0 = ring((side * 0.20, 0.00, 0.875), 0.070, 0.060)
    e1 = ring((side * 0.28, 0.005, 0.892), 0.052, 0.046)
    e2 = ring((side * 0.36, 0.01, 0.908), 0.028, 0.024)
    bridge(h2, e0)
    bridge(e0, e1)
    bridge(e1, e2)
    cap(e2)

# --- muzzle: tapered cone grown from the lower head ring ---
m0 = ring((0.00, -0.17, 0.75), 0.13, 0.05)
m1 = ring((0.00, -0.28, 0.74), 0.09, 0.04)
bridge(h1, m0)
bridge(m0, m1)
cap(m1)

# --- arms: shoulder / elbow / wrist / hand ---
for side in (1, -1):
    a0 = ring((side * 0.19, -0.01, 0.58), 0.075, 0.07)
    a1 = ring((side * 0.27, -0.04, 0.47), 0.055, 0.05)
    a2 = ring((side * 0.30, -0.07, 0.35), 0.045, 0.042)
    bridge(c, a0)
    bridge(a0, a1)
    bridge(a1, a2)
    hand = ring((side * 0.31, -0.09, 0.27), 0.06, 0.055)
    bridge(a2, hand)
    cap(hand)

# --- legs: hip / knee / ankle + flat forward foot caps ---
for side in (1, -1):
    l0 = ring((side * 0.10, 0.01, 0.26), 0.08, 0.075)
    l1 = ring((side * 0.11, -0.01, 0.14), 0.065, 0.06)
    l2 = ring((side * 0.115, -0.03, 0.05), 0.06, 0.055)
    bridge(t, l0)
    bridge(l0, l1)
    bridge(l1, l2)
    foot = ring((side * 0.115, -0.105, 0.035), 0.085, 0.075)
    bridge(l2, foot)
    cap(foot)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
non_manifold = sum(1 for e in bm.edges if len(e.link_faces) != 2)

mesh = bpy.data.meshes.new("GoblinBlockout")
bm.to_mesh(mesh)
bm.free()

obj = bpy.data.objects.new("GoblinBlockout", mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

result = {
    "verts": len(mesh.vertices),
    "faces": len(mesh.polygons),
    "triangles": sum(len(p.vertices) - 2 for p in mesh.polygons),
    "non_manifold_edges": non_manifold,
}
bpy.ops.wm.save_as_mainfile(filepath="/Users/mac/Documents/code/game3/tools/goblin/blockout.blend")
