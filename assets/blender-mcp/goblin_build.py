import bpy, bmesh
from mathutils import Vector, Euler

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

C = bpy.context
V = lambda v: Vector(v)

def material(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*color, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.72
        bsdf.inputs['Metallic'].default_value = 0.0
    return mat

mats = {
    'skin': material('GoblinSkin', (0.27, 0.58, 0.24)),
    'dark': material('GoblinDark', (0.14, 0.27, 0.14)),
    'leather': material('GoblinLeather', (0.51, 0.34, 0.16)),
    'metal': material('GoblinMetal', (0.65, 0.68, 0.70)),
    'wood': material('GoblinWood', (0.32, 0.20, 0.10)),
    'eyes': material('GoblinEyes', (1.0, 0.75, 0.08)),
    'tongue': material('GoblinTongue', (0.75, 0.22, 0.28)),
}

def add(name, loc=(0,0,0), rot=(0,0,0), scale=(1,1,1), mat='skin', shade_smooth=False):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    C.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.5)
    bm.to_mesh(mesh); bm.free()
    obj.location = V(loc); obj.rotation_euler = Euler(rot); obj.scale = V(scale)
    obj.data.materials.append(mats[mat])
    if shade_smooth:
        for poly in obj.data.polygons: poly.use_smooth = True
    return obj

def box(name, loc, scale, mat='leather', rot=(0,0,0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    C.collection.objects.link(obj)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(mesh); bm.free()
    obj.location = V(loc); obj.scale = V(scale); obj.rotation_euler = Euler(rot)
    obj.data.materials.append(mats[mat])
    return obj

def cyl(name, loc, scale, mat='wood', verts=8, rot=(0,0,0)):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    C.collection.objects.link(obj)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=0.5, radius2=0.5, depth=1); bm.to_mesh(mesh); bm.free()
    obj.location = V(loc); obj.scale = V(scale); obj.rotation_euler = Euler(rot)
    obj.data.materials.append(mats[mat])
    return obj

parts = {}
parts['body'] = add('Body', (0,0,0.47), scale=(0.34,0.28,0.34), mat='skin', shade_smooth=True)
parts['belly'] = add('Belly', (0,0.08,0.45), scale=(0.26,0.17,0.25), mat='leather', shade_smooth=True)
parts['head'] = add('Head', (0,0,0.84), scale=(0.31,0.27,0.27), mat='skin', shade_smooth=True)
parts['jaw'] = add('Jaw', (0,0.025,0.69), scale=(0.23,0.20,0.10), mat='skin', shade_smooth=True)
parts['tongue'] = add('Tongue', (0,0.10,0.665), scale=(0.09,0.13,0.04), mat='tongue', rot=(-0.25,0,0), shade_smooth=True)
parts['earL'] = add('EarL', (0.175,0,0.93), scale=(0.055,0.035,0.11), mat='skin', rot=(0,0.75,0), shade_smooth=True)
parts['earR'] = add('EarR', (-0.175,0,0.93), scale=(0.055,0.035,0.11), mat='skin', rot=(0,-0.75,0), shade_smooth=True)
parts['nose'] = add('Nose', (0,0.11,0.83), scale=(0.07,0.07,0.06), mat='skin', shade_smooth=True)
parts['eyeL'] = add('EyeL', (0.085,0.10,0.875), scale=(0.045,0.045,0.045), mat='eyes', shade_smooth=True)
parts['eyeR'] = add('EyeR', (-0.085,0.10,0.875), scale=(0.045,0.045,0.045), mat='eyes', shade_smooth=True)
parts['browL'] = box('BrowL', (0.095,0.095,0.925), scale=(0.08,0.035,0.022), mat='dark', rot=(0,0,-0.18))
parts['browR'] = box('BrowR', (-0.095,0.095,0.925), scale=(0.08,0.035,0.022), mat='dark', rot=(0,0,0.18))
parts['toothL'] = box('ToothL', (0.065,0.11,0.675), scale=(0.022,0.03,0.045), mat='eyes')
parts['toothR'] = box('ToothR', (-0.065,0.11,0.675), scale=(0.022,0.03,0.045), mat='eyes')
parts['shoulderL'] = add('ShoulderL', (0.22,0,0.68), scale=(0.115,0.11,0.10), mat='leather', shade_smooth=True)
parts['shoulderR'] = add('ShoulderR', (-0.22,0,0.68), scale=(0.115,0.11,0.10), mat='leather', shade_smooth=True)
parts['armL'] = add('ArmL', (0.32,0,0.47), scale=(0.075,0.075,0.18), mat='skin', shade_smooth=True)
parts['armR'] = add('ArmR', (-0.32,0,0.47), scale=(0.075,0.075,0.18), mat='skin', shade_smooth=True)
parts['handL'] = add('HandL', (0.35,0.02,0.26), scale=(0.09,0.075,0.075), mat='skin', rot=(0.18,0,0), shade_smooth=True)
parts['handR'] = add('HandR', (-0.35,-0.02,0.26), scale=(0.09,0.075,0.075), mat='skin', rot=(0.18,0,0), shade_smooth=True)
parts['loincloth'] = box('Loincloth', (0,0.02,0.19), scale=(0.28,0.18,0.18), mat='leather')
parts['belt'] = box('Belt', (0,0,0.30), scale=(0.30,0.22,0.055), mat='dark')
parts['buckle'] = box('Buckle', (0,0.10,0.30), scale=(0.06,0.025,0.045), mat='metal')
parts['thighL'] = add('ThighL', (0.13,0,0.13), scale=(0.10,0.10,0.16), mat='skin', shade_smooth=True)
parts['thighR'] = add('ThighR', (-0.13,0,0.13), scale=(0.10,0.10,0.16), mat='skin', shade_smooth=True)
parts['footL'] = add('FootL', (0.14,0.025,0.025), scale=(0.12,0.20,0.055), mat='skin', shade_smooth=True)
parts['footR'] = add('FootR', (-0.14,0.025,0.025), scale=(0.12,0.20,0.055), mat='skin', shade_smooth=True)
parts['clubShaft'] = cyl('ClubShaft', (0.46,0.05,0.53), scale=(0.035,0.035,0.34), mat='wood', verts=8, rot=(0.18,0,-0.12))
parts['clubHead'] = add('ClubHead', (0.49,0.12,0.71), scale=(0.13,0.12,0.12), mat='metal', shade_smooth=True)
parts['clubSpike'] = cyl('ClubSpike', (0.49,0.13,0.81), scale=(0.015,0.015,0.07), mat='metal', verts=6)
parts['strap'] = box('Strap', (0.30,0.03,0.70), scale=(0.13,0.04,0.025), mat='leather', rot=(0,0,0.35))

root = bpy.data.objects.new('GoblinMelee', None)
C.collection.objects.link(root)
for obj in parts.values(): obj.name = 'Goblin_' + obj.name; obj.parent = root
C.view_layer.objects.active = root
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 1.0
bpy.ops.object.select_all(action='DESELECT')
for obj in parts.values(): obj.select_set(True)
C.view_layer.objects.active = root
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.export_scene.gltf(filepath='/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb', export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_cameras=False, export_lights=False)
result = {'objects': len(parts), 'triangles': sum(len(obj.data.polygons)*2 for obj in parts.values()), 'output': '/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb'}
