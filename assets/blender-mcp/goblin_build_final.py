import bpy, bmesh, math
from mathutils import Vector, Euler

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

C = bpy.context

def mat(name, color, rough=0.72):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = rough
    return material

M = {
    'skin': mat('Skin', (0.21, 0.52, 0.20)),
    'belly': mat('Belly', (0.43, 0.67, 0.29)),
    'dark': mat('DarkLeather', (0.11, 0.22, 0.12)),
    'leather': mat('Leather', (0.44, 0.28, 0.15)),
    'wood': mat('Wood', (0.30, 0.18, 0.10)),
    'metal': mat('Metal', (0.66, 0.68, 0.70), 0.38),
    'eye': mat('Eye', (1.00, 0.72, 0.05)),
    'tooth': mat('Tooth', (0.95, 0.92, 0.83)),
}

def new_obj(name, material):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    C.collection.objects.link(obj)
    obj.data.materials.append(M[material])
    return obj

def sphere(name, p, r, rot=(0,0,0), material='skin'):
    obj = new_obj(name, material)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=.5); bm.to_mesh(obj.data); bm.free()
    obj.location, obj.scale, obj.rotation_euler = Vector(p), Vector(r), Euler(rot)
    for poly in obj.data.polygons: poly.use_smooth = True
    return obj

def cube(name, p, s, rot=(0,0,0), material='leather'):
    obj = new_obj(name, material)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.to_mesh(obj.data); bm.free()
    obj.location, obj.scale, obj.rotation_euler = Vector(p), Vector(s), Euler(rot)
    return obj

def cone(name, p, r1, r2, depth, seg=12, rot=(0,0,0), material='leather', smooth=False):
    obj = new_obj(name, material)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth); bm.to_mesh(obj.data); bm.free()
    obj.location, obj.rotation_euler = Vector(p), Euler(rot)
    if smooth:
        for poly in obj.data.polygons: poly.use_smooth = True
    return obj

parts=[]
# Character faces Blender -Y; GLB export maps this to engine forward.
parts += [sphere('Body',(0,0,.49),(.37,.34,.36))]
parts += [sphere('Belly',(0,-.06,.44),(.28,.19,.27),material='belly')]
parts += [sphere('Head',(0,-.01,.78),(.32,.31,.29))]
parts += [sphere('Snout',(0,-.11,.70),(.17,.15,.13))]
parts += [sphere('Jaw',(0,-.04,.65),(.21,.19,.10))]
parts += [sphere('Nose',(0,-.18,.74),(.07,.06,.05))]
parts += [sphere('EyeL',(.10,-.14,.86),(.052,.048,.048),material='eye')]
parts += [sphere('EyeR',(-.10,-.14,.86),(.052,.048,.048),material='eye')]
parts += [cube('BrowL',(.10,-.14,.925),(.10,.05,.025),(0,0,-.18),'dark')]
parts += [cube('BrowR',(-.10,-.14,.925),(.10,.05,.025),(0,0,.18),'dark')]
parts += [cone('TuskL',(.065,-.15,.615),.015,.001,.055,6,(math.pi,0,0),'tooth')]
parts += [cone('TuskR',(-.065,-.15,.615),.015,.001,.055,6,(math.pi,0,0),'tooth')]
# Ears anchored into the head: more inside the sphere, root first, tip back.
parts += [cone('EarL',(.17,-.03,.88),.048,.002,.17,6,(0,-1.46,-0.10),'skin',True)]
parts += [cone('EarR',(-.17,-.03,.88),.048,.002,.17,6,(0,1.46,0.10),'skin',True)]
# Tucked arms; weapon hand overlaps the shaft.
parts += [sphere('ShoulderL',(.22,-.01,.60),(.10,.095,.105),material='leather')]
parts += [sphere('ShoulderR',(-.22,-.01,.60),(.10,.095,.105),material='leather')]
parts += [sphere('ArmL',(.28,-.03,.48),(.065,.065,.11))]
parts += [sphere('ArmR',(-.28,-.01,.48),(.065,.065,.11))]
parts += [sphere('HandL',(.31,-.07,.33),(.080,.075,.075))]
parts += [sphere('HandR',(-.31,-.04,.33),(.075,.070,.070))]
# Short leather skirt.
parts += [cone('Skirt',(0,0,.30),.23,.18,.16,14,material='leather')]
parts += [sphere('HipL',(.12,0,.19),(.10,.10,.09))]
parts += [sphere('HipR',(-.12,0,.19),(.10,.10,.09))]
parts += [sphere('LegL',(.13,-.01,.09),(.10,.10,.09))]
parts += [sphere('LegR',(-.13,-.01,.09),(.10,.10,.09))]
parts += [sphere('FootL',(.14,-.04,.022),(.11,.20,.048))]
parts += [sphere('FootR',(-.14,-.04,.022),(.11,.20,.048))]
parts += [cube('Belt',(0,0,.38),(.32,.27,.032),material='dark')]
parts += [cube('Buckle',(0,-.13,.38),(.055,.025,.042),material='metal')]
# Compact weapon, shaft passes through hand; club head touches the weapon arm silhouette.
parts += [cone('ClubShaft',(.36,-.07,.46),.018,.025,.40,8,(-.05,0,-.09),'wood',True)]
parts += [sphere('ClubHead',(.40,-.11,.67),(.09,.09,.09),material='wood')]
parts += [cone('ClubSpikeUp',(.40,-.11,.755),.011,.001,.055,6,material='metal')]
parts += [cone('ClubSpikeSide',(.485,-.12,.665),.010,.001,.055,6,(0,1.5708,0),material='metal')]
parts += [cone('ClubCollar',(.36,-.08,.59),.026,.026,.035,8,(-.05,0,-.09),'metal',True)]
parts += [sphere('Pouch',(0,.15,.42),(.10,.07,.09),material='leather')]

root = bpy.data.objects.new('GoblinMelee',None)
C.collection.objects.link(root)
for obj in parts:
    obj.name='Goblin_'+obj.name
    obj.parent=root
C.view_layer.objects.active=root
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1
bpy.ops.object.select_all(action='DESELECT')
for obj in parts: obj.select_set(True)
C.view_layer.objects.active=root
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.export_scene.gltf(filepath='/Users/mac/Documents/code/game3/assets/models/goblin_melee.glb',export_format='GLB',export_yup=True,export_apply=True,export_animations=False,export_cameras=False,export_lights=False)
result={'objects':len(parts),'triangles':sum(len(o.data.polygons)*2 for o in parts),'root':root.name}
