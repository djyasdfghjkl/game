import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_v2'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'
RES_MODELS_DIR = '/Users/mac/Documents/code/game3/assets/resources/models'

def refine_hands_and_ears():
    """Refine ear hollow/helix & add distinct fingers/knuckles on both hands in build_goblin.blend."""
    body = bpy.data.objects.get('Goblin_Body')
    if not body:
        return
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        co = v.co
        # Sculpt ear concha hollow (front face of ear) and crisp upper/lower rim
        for s in (-1, 1):
            if s * co.x > 0.22 and 0.93 < co.z < 1.07:
                # Center line of ear rises from z=0.96 at x=0.20 to z=1.06 at x=0.56
                t = max(0.0, min(1.0, (s * co.x - 0.20) / 0.36))
                ear_z = 0.965 + t * 0.095
                ear_y = 0.02 + t * 0.16
                dz = abs(co.z - ear_z)
                # Indent front face (smaller y) near centerline to form ear hollow
                if co.y < ear_y and dz < 0.038 * (1.0 - 0.4 * t):
                    depth = (1.0 - dz / (0.038 * (1.0 - 0.4 * t))) * (1.0 - 0.6 * t)
                    v.co.y += 0.018 * depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data)
    bm.free()

    # Add sculpted 4-finger curled knuckles on Left Hand & Right Gripping Hand
    hero_col = bpy.data.collections.get('Goblin_Hero')
    skin_mat = bpy.data.materials.get('M_Goblin_Skin')

    def add_finger(name, loc, scale, rot):
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        obj.rotation_euler = rot
        hero_col.objects.link(obj)
        for p in obj.data.polygons:
            p.use_smooth = True
        if skin_mat:
            obj.data.materials.append(skin_mat)
        return obj

    # Left fist fingers (curled knuckles at front-bottom of left hand ~ (0.385, -0.125, 0.355))
    for i, off in enumerate((-0.028, -0.008, 0.012, 0.030)):
        add_finger(f'Hand_L_Finger_{i}', (0.385 + off * 0.65, -0.175 + abs(off) * 0.3, 0.340 - i * 0.004),
                   (0.014, 0.024, 0.015), (0.35, 0.0, -0.25))

    # Right gripping fingers wrapped around cleaver handle (~ (-0.415, -0.21, 0.48))
    for i, off in enumerate((-0.026, -0.008, 0.010, 0.028)):
        add_finger(f'Hand_R_Finger_{i}', (-0.415 + off * 0.55, -0.258 + abs(off) * 0.25, 0.472 + off * 0.35),
                   (0.014, 0.023, 0.015), (0.25, 0.0, 0.3))

def build_armature_and_skin(char_mesh, weap_mesh):
    """Create clean game-ready humanoid+ears+weapon skeleton and bind meshes."""
    arm_data = bpy.data.armatures.new('Goblin_Rig')
    arm_obj = bpy.data.objects.new('Goblin_Rig', arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = parent
            b.use_connect = connected
        return b

    root = add_bone('Root', (0, 0, 0.0), (0, 0, 0.15))
    pelvis = add_bone('Pelvis', (0, 0, 0.42), (0, 0, 0.52), root)
    spine = add_bone('Spine', (0, 0, 0.52), (0, 0, 0.72), pelvis, True)
    neck = add_bone('Neck', (0, 0, 0.72), (0, 0, 0.80), spine, True)
    head = add_bone('Head', (0, 0, 0.80), (0, 0, 1.12), neck, True)

    # Ears (for expressive bounce in idle/walk/attack/hurt!)
    add_bone('Ear_L', (0.20, 0.01, 0.96), (0.58, 0.20, 1.07), head)
    add_bone('Ear_R', (-0.20, 0.01, 0.96), (-0.58, 0.20, 1.07), head)

    # Left Arm (+X)
    sh_l = add_bone('UpperArm_L', (0.20, 0.0, 0.68), (0.32, -0.01, 0.52), spine)
    fa_l = add_bone('ForeArm_L', (0.32, -0.01, 0.52), (0.38, -0.12, 0.36), sh_l, True)
    add_bone('Hand_L', (0.38, -0.12, 0.36), (0.40, -0.18, 0.32), fa_l, True)

    # Right Arm (-X) + Weapon Bone
    sh_r = add_bone('UpperArm_R', (-0.20, 0.0, 0.68), (-0.33, -0.05, 0.53), spine)
    fa_r = add_bone('ForeArm_R', (-0.33, -0.05, 0.53), (-0.415, -0.21, 0.48), sh_r, True)
    hand_r = add_bone('Hand_R', (-0.415, -0.21, 0.48), (-0.46, -0.26, 0.46), fa_r, True)
    add_bone('Weapon_R', (-0.415, -0.21, 0.48), (-0.58, -0.50, 0.78), hand_r)

    # Legs
    th_l = add_bone('Thigh_L', (0.11, 0.0, 0.41), (0.145, -0.01, 0.21), pelvis)
    shn_l = add_bone('Shin_L', (0.145, -0.01, 0.21), (0.15, -0.01, 0.05), th_l, True)
    add_bone('Foot_L', (0.15, -0.01, 0.05), (0.155, -0.15, 0.03), shn_l, True)

    th_r = add_bone('Thigh_R', (-0.11, 0.0, 0.41), (-0.145, -0.01, 0.21), pelvis)
    shn_r = add_bone('Shin_R', (-0.145, -0.01, 0.21), (-0.15, -0.01, 0.05), th_r, True)
    add_bone('Foot_R', (-0.15, -0.01, 0.05), (-0.155, -0.15, 0.03), shn_r, True)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Assign clean procedural skin weights to Goblin_Character (robust, zero heat-fail!)
    bone_segments = {}
    for b in arm_data.bones:
        if b.name in ('Root', 'Weapon_R'):
            continue
        bone_segments[b.name] = (b.head_local.copy(), b.tail_local.copy())
        if b.name not in char_mesh.vertex_groups:
            char_mesh.vertex_groups.new(name=b.name)

    def dist_to_seg(p, a, b):
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    for v in char_mesh.data.vertices:
        p = v.co
        # Hard-route ears, head, arms, legs for crisp deformation
        dists = []
        for bname, (a, b) in bone_segments.items():
            d = dist_to_seg(p, a, b)
            # Bias ear bones only when vertex is outside head width
            if bname == 'Ear_L' and p.x < 0.21:
                d += 0.5
            if bname == 'Ear_R' and p.x > -0.21:
                d += 0.5
            # Bias head/neck for upper vertices
            if bname == 'Head' and p.z > 0.77 and abs(p.x) < 0.23:
                d *= 0.65
            # Prevent arms grabbing torso
            if ('Arm' in bname or 'Hand' in bname) and abs(p.x) < 0.17:
                d += 0.35
            dists.append((d, bname))
        dists.sort(key=lambda x: x[0])
        top = dists[:2]
        if top[0][0] < 1e-5:
            char_mesh.vertex_groups[top[0][1]].add([v.index], 1.0, 'REPLACE')
        else:
            w0 = 1.0 / (top[0][0] ** 2.6 + 1e-5)
            w1 = 1.0 / (top[1][0] ** 2.6 + 1e-5)
            s = w0 + w1
            char_mesh.vertex_groups[top[0][1]].add([v.index], w0 / s, 'REPLACE')
            if w1 / s > 0.08:
                char_mesh.vertex_groups[top[1][1]].add([v.index], w1 / s, 'REPLACE')

    char_mesh.parent = arm_obj
    mod = char_mesh.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm_obj

    # Bind weapon rigidly to Weapon_R bone
    vg = weap_mesh.vertex_groups.new(name='Weapon_R')
    vg.add([v.index for v in weap_mesh.data.vertices], 1.0, 'REPLACE')
    weap_mesh.parent = arm_obj
    wmod = weap_mesh.modifiers.new('Armature', 'ARMATURE')
    wmod.object = arm_obj

    return arm_obj

def create_animations(arm_obj):
    """Create Idle, Walk, Attack, Hurt actions and push them to NLA tracks for glTF export."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'XYZ'

    def reset_pose():
        for b in pb:
            b.location = (0, 0, 0)
            b.rotation_euler = (0, 0, 0)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert(data_path='location', frame=frame)
            b.keyframe_insert(data_path='rotation_euler', frame=frame)

    def set_rot(name, rx=0, ry=0, rz=0):
        if name in pb:
            pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))

    def set_loc(name, x=0, y=0, z=0):
        if name in pb:
            pb[name].location = (x, y, z)

    def build_action(name, frame_end, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        keyframes_fn()
        # Push to NLA track so glTF exports all 4 named clips cleanly
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = frame_end
        arm_obj.animation_data.action = None
        return act

    # 1. Idle (1..40, breathing bounce + ear twitch + weapon sway)
    def kf_idle():
        for f, s in ((1, 0.0), (20, 1.0), (40, 0.0)):
            reset_pose()
            set_loc('Pelvis', 0, 0, -0.025 * s)
            set_rot('Spine', 4 * s, 0, 0)
            set_rot('Head', -3 * s, 0, 4 * math.sin(s * math.pi))
            set_rot('Ear_L', 0, 0, -8 * s)
            set_rot('Ear_R', 0, 0, 8 * s)
            set_rot('UpperArm_R', 6 * s, 0, 4 * s)
            set_rot('UpperArm_L', 4 * s, 0, -4 * s)
            key_all(f)

    # 2. Walk (1..24, energetic cartoon goblin stride)
    def kf_walk():
        poses = [
            (1,  1.0),
            (7,  0.0),
            (13, -1.0),
            (19, 0.0),
            (25, 1.0),
        ]
        for f, phase in poses:
            reset_pose()
            bob = 0.035 * abs(phase)
            set_loc('Pelvis', 0, 0, bob - 0.02)
            set_rot('Pelvis', 0, 0, 8 * phase)
            set_rot('Spine', 12, 0, -10 * phase)
            set_rot('Head', -8, 0, 6 * phase)
            set_rot('Ear_L', 0, -10 * abs(phase), -6 * phase)
            set_rot('Ear_R', 0, 10 * abs(phase), -6 * phase)
            set_rot('Thigh_L', 34 * phase, 0, 0)
            set_rot('Shin_L', max(0, -28 * phase), 0, 0)
            set_rot('Thigh_R', -34 * phase, 0, 0)
            set_rot('Shin_R', max(0, 28 * phase), 0, 0)
            set_rot('UpperArm_L', -26 * phase, 0, 0)
            set_rot('UpperArm_R', 22 * phase, 0, 0)
            key_all(f)

    # 3. Attack (1..24, wind-up overhead -> heavy cleaver chop -> follow-through -> recover)
    def kf_attack():
        # Frame 1: ready
        reset_pose()
        key_all(1)
        # Frame 8: wind up high
        reset_pose()
        set_loc('Pelvis', 0, 0, 0.03)
        set_rot('Spine', -14, 0, -22)
        set_rot('Head', 10, 0, 18)
        set_rot('UpperArm_R', -95, 0, -25)
        set_rot('ForeArm_R', -25, 0, 0)
        set_rot('UpperArm_L', 20, 0, -15)
        set_rot('Ear_L', 0, 0, -15)
        set_rot('Ear_R', 0, 0, 15)
        key_all(8)
        # Frame 14: heavy downward slash!
        reset_pose()
        set_loc('Pelvis', 0, -0.05, -0.05)
        set_rot('Spine', 28, 0, 32)
        set_rot('Head', -15, 0, -20)
        set_rot('UpperArm_R', 65, 0, 20)
        set_rot('ForeArm_R', 15, 0, 0)
        set_rot('Weapon_R', 28, 0, 0)
        set_rot('UpperArm_L', -35, 0, 15)
        key_all(14)
        # Frame 24: recover
        reset_pose()
        key_all(24)

    # 4. Hurt (1..18, recoil backward + ears droop)
    def kf_hurt():
        reset_pose()
        key_all(1)
        reset_pose()
        set_loc('Pelvis', 0, 0.05, -0.03)
        set_rot('Spine', -24, 0, 10)
        set_rot('Head', -18, 0, -12)
        set_rot('Ear_L', 0, 20, -22)
        set_rot('Ear_R', 0, -20, 22)
        set_rot('UpperArm_L', -28, 0, -20)
        set_rot('UpperArm_R', -24, 0, 22)
        key_all(7)
        reset_pose()
        key_all(18)

    build_action('Idle', 40, kf_idle)
    build_action('Walk', 25, kf_walk)
    build_action('Attack', 24, kf_attack)
    build_action('Hurt', 18, kf_hurt)

    bpy.ops.object.mode_set(mode='OBJECT')

def run():
    blend_path = os.path.join(OUT_DIR, 'goblin_warrior_v2.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    # 1. Refine ears & add distinct fingers on both hands
    refine_hands_and_ears()

    # 2. Remove studio setup for clean game asset
    studio_col = bpy.data.collections.get('Studio_Setup')
    if studio_col:
        for obj in list(studio_col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(studio_col)

    hero_col = bpy.data.collections.get('Goblin_Hero')
    char_objs = []
    weap_objs = []
    for obj in list(hero_col.objects):
        if obj.type == 'MESH':
            if obj.name.startswith('Weapon_'):
                weap_objs.append(obj)
            else:
                char_objs.append(obj)

    def join_group(objs, new_name):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        res = bpy.context.active_object
        res.name = new_name
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        return res

    char_mesh = join_group(char_objs, 'Goblin_Character')
    weap_mesh = join_group(weap_objs, 'Goblin_Weapon_Cleaver')

    wroot = bpy.data.objects.get('Weapon_Cleaver_Root')
    if wroot:
        bpy.data.objects.remove(wroot, do_unlink=True)

    # Ground pivot at Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    if abs(min_z) > 1e-4:
        char_mesh.location.z -= min_z
        weap_mesh.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        char_mesh.select_set(True)
        weap_mesh.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Smart UV + Bake 512x512 BaseColor Atlas
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    bpy.context.view_layer.objects.active = char_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    tex_path = os.path.join(OUT_DIR, 'goblin_basecolor_512.png')
    img = bpy.data.images.new('goblin_basecolor_512', width=512, height=512, alpha=False)
    for mat in char_mesh.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            tex_node = nt.nodes.new('ShaderNodeTexImage')
            tex_node.image = img
            tex_node.select = True
            nt.nodes.active = tex_node

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')
    img.filepath_raw = tex_path
    img.file_format = 'PNG'
    img.save()

    atlas_mat = bpy.data.materials.new('M_Goblin_Atlas')
    atlas_mat.use_nodes = True
    nt = atlas_mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex_node = nt.nodes.new('ShaderNodeTexImage')
    tex_node.image = img
    nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.55
    char_mesh.data.materials.clear()
    char_mesh.data.materials.append(atlas_mat)

    # 3. Rig & Animate (Idle, Walk, Attack, Hurt)
    arm_obj = build_armature_and_skin(char_mesh, weap_mesh)
    create_animations(arm_obj)

    # Save rigged .blend
    rigged_blend = os.path.join(OUT_DIR, 'goblin_warrior_v2_rigged.blend')
    bpy.ops.wm.save_as_mainfile(filepath=rigged_blend)

    # 4. Export animated GLB to all 3 locations (archive, assets/models, assets/resources/models)
    glb_targets = [
        os.path.join(OUT_DIR, 'goblin_warrior_v2_animated.glb'),
        os.path.join(MODELS_DIR, 'goblin_melee.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_melee.glb'),
    ]
    for path in glb_targets:
        bpy.ops.export_scene.gltf(
            filepath=path,
            export_format='GLB',
            use_selection=False,
            export_yup=True,
            export_apply=False,
            export_skins=True,
            export_animations=True,
            export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT',
            export_texcoords=True,
            export_normals=True,
        )

    # Export FBX with animations
    fbx_path = os.path.join(OUT_DIR, 'goblin_warrior_v2_animated.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=False,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        bake_anim=True,
        bake_anim_use_nla_strips=True,
        bake_anim_use_all_actions=False,
        path_mode='COPY',
        embed_textures=True,
    )

    return {
        'rigged_blend': rigged_blend,
        'glb_targets': glb_targets,
        'fbx': fbx_path,
        'actions': [a.name for a in bpy.data.actions],
        'bones': len(arm_obj.data.bones),
    }

if __name__ == '__main__':
    print(run())
