import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Euler, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def build_outfit_without_quiver(col, mats):
    """Same archer outfit as build_archer, minus the old merged quiver."""
    objs = ba.build_archer_outfit_and_quiver(col, mats)
    kept = []
    for o in objs:
        if o.name.startswith('A_Quiver_') or o.name.startswith('A_QArrow_') or o.name.startswith('A_QFletch_'):
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            kept.append(o)
    return kept

def build_independent_quiver_and_8_arrows(col, mats):
    """
    Build a detailed independent leather back quiver angled so its mouth sits right behind
    the archer's right shoulder (-X, +Y, Z~0.76) for natural right-hand arrow drawing.
    Also build 8 individual named arrows (QuiverArrow_0..7) + 1 HandArrow.
    """
    q_parts = []
    # Quiver angled from lower-left back (+X, +Y, Z=0.45) to upper-right shoulder (-X, +Y, Z=0.75)
    # so the right hand (-X) can naturally reach over the right shoulder to draw arrows!
    q_pts = [
        (0.08,  0.145, 0.45),
        (0.02,  0.162, 0.55),
        (-0.04, 0.172, 0.65),
        (-0.10, 0.176, 0.75),
    ]
    q_parts.append(ba.add_tube('Q_Body', q_pts, [0.044, 0.056, 0.064, 0.070], 14, col, mats['leather_tan']))
    # Dark leather rim & base cap
    q_parts.append(ba.add_tube('Q_Rim', [(-0.092, 0.175, 0.735), (-0.106, 0.177, 0.765)], [0.076, 0.076], 14, col, mats['leather_dark']))
    q_parts.append(ba.add_ellipsoid('Q_BaseCap', (0.085, 0.142, 0.442), (0.048, 0.048, 0.025), (0.2, 0.5, 0), 10, 6, col, mats['leather_dark']))
    # Decorative leather bands + bronze buckles/rivets on quiver
    q_parts.append(ba.add_tube('Q_Band1', [(0.005, 0.165, 0.575), (-0.015, 0.169, 0.605)], [0.064, 0.066], 14, col, mats['leather_dark']))
    q_parts.append(ba.add_ellipsoid('Q_Buckle', (-0.010, 0.232, 0.592), (0.024, 0.012, 0.022), seg=8, ring=6, col=col, mat=mats['bronze']))
    for rx, rz in ((-0.085, 0.745), (-0.115, 0.745)):
        q_parts.append(ba.add_ellipsoid(f'Q_Rivet_{rx:.2f}', (rx, 0.242, rz), (0.010, 0.010, 0.010), seg=6, ring=5, col=col, mat=mats['bronze']))

    bpy.ops.object.select_all(action='DESELECT')
    for o in q_parts: o.select_set(True)
    bpy.context.view_layer.objects.active = q_parts[0]
    bpy.ops.object.join()
    quiver_obj = bpy.context.active_object
    quiver_obj.name = 'Goblin_Quiver'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 8 individual named arrows neatly arranged (slightly organic offsets) inside quiver mouth
    # Quiver axis vector from base to mouth
    q_axis = (Vector(q_pts[-1]) - Vector(q_pts[0])).normalized()
    # Local perpendicular basis
    side1 = q_axis.cross(Vector((0, 1, 0))).normalized()
    side2 = side1.cross(q_axis).normalized()
    mouth = Vector(q_pts[-1])

    offsets = [
        ( 0.000,  0.000, 0.00, 0.00),
        ( 0.028,  0.004, 0.01, 0.05),
        (-0.028, -0.004, -0.01, -0.04),
        ( 0.014,  0.026, 0.015, 0.03),
        (-0.016,  0.025, -0.005, -0.05),
        ( 0.016, -0.024, -0.012, 0.04),
        (-0.015, -0.026, 0.008, -0.03),
        ( 0.034, -0.016, 0.004, 0.06),
    ]
    quiver_arrows = []
    for idx, (u, v, z_jit, tilt) in enumerate(offsets):
        base_p = mouth - q_axis * 0.16 + side1 * u + side2 * v
        tip_p  = mouth + q_axis * (0.14 + z_jit) + side1 * (u * 1.15) + side2 * (v * 1.15)
        shaft = ba.add_tube(f'QA_Shaft_{idx}', [base_p, tip_p], [0.007, 0.0065], 6, col, mats['wood'])
        f1 = ba.add_ellipsoid(f'QA_F1_{idx}', tip_p - q_axis * 0.02, (0.015, 0.005, 0.026), (0.3, -0.4 + tilt, idx * 0.7), 6, 5, col, mats['feather'])
        f2 = ba.add_ellipsoid(f'QA_F2_{idx}', tip_p - q_axis * 0.02, (0.005, 0.015, 0.026), (0.3, -0.4 + tilt, idx * 0.7 + 1.5), 6, 5, col, mats['feather'])
        bpy.ops.object.select_all(action='DESELECT')
        for o in (shaft, f1, f2): o.select_set(True)
        bpy.context.view_layer.objects.active = shaft
        bpy.ops.object.join()
        arr = bpy.context.active_object
        arr.name = f'QuiverArrow_{idx}'
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        quiver_arrows.append(arr)

    # 1 HandArrow (bound to Hand_R, positioned at right hand rest location pointing forward -Y)
    hx, hy, hz = -0.375, -0.145, 0.365
    h_shaft = ba.add_tube('HA_Shaft', [(hx, hy + 0.04, hz), (hx, hy - 0.44, hz)], [0.0075, 0.0068], 8, col, mats['wood'])
    h_head = ba.add_tube('HA_Head', [(hx, hy - 0.43, hz), (hx, hy - 0.46, hz), (hx, hy - 0.54, hz)],
                         [(0.017, 0.007), (0.021, 0.008), (0.002, 0.002)], 6, col, mats['iron'])
    hf1 = ba.add_ellipsoid('HA_F1', (hx, hy - 0.01, hz + 0.015), (0.004, 0.040, 0.016), seg=6, ring=5, col=col, mat=mats['feather'])
    hf2 = ba.add_ellipsoid('HA_F2', (hx + 0.012, hy - 0.01, hz - 0.008), (0.004, 0.040, 0.016), (0, math.radians(120), 0), seg=6, ring=5, col=col, mat=mats['feather'])
    bpy.ops.object.select_all(action='DESELECT')
    for o in (h_shaft, h_head, hf1, hf2): o.select_set(True)
    bpy.context.view_layer.objects.active = h_shaft
    bpy.ops.object.join()
    hand_arrow = bpy.context.active_object
    hand_arrow.name = 'HandArrow'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    return quiver_obj, quiver_arrows, hand_arrow

def bind_rigid(obj, arm_obj, bone_name):
    obj.vertex_groups.clear()
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    obj.parent = arm_obj
    obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    obj.modifiers.new('Armature', 'ARMATURE').object = arm_obj

def upgrade_shoot_animation(arm_obj):
    """Replace only the Shoot action with the complete 6-phase archery cycle (1..54 @ 30fps):
       1..10: Reach over right shoulder to quiver mouth (frame 10 = grab arrow!)
       10..20: Pull arrow out & nock onto bowstring
       20..30: Draw bowstring smoothly to full draw
       30..38: Steady aim hold
       38..42: Release! String snaps forward, arrow fires at frame 39!
       42..54: Natural follow-through & recover to stable stance.
    """
    # Remove old Shoot NLA track & action
    for t in list(arm_obj.animation_data.nla_tracks):
        if t.name == 'Shoot':
            arm_obj.animation_data.nla_tracks.remove(t)
    old_act = bpy.data.actions.get('Shoot')
    if old_act:
        bpy.data.actions.remove(old_act)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    def set_wrot(name, rx=0.0, ry=0.0, rz=0.0):
        if name in pb: pb[name].rotation_quaternion = ba.world_rot_to_bone_quat(arm_obj, name, rx, ry, rz)

    def set_wloc(name, wx=0.0, wy=0.0, wz=0.0):
        if name in pb: pb[name].location = ba.world_loc_to_bone_loc(arm_obj, name, wx, wy, wz)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert(data_path='location', frame=frame)
            b.keyframe_insert(data_path='rotation_quaternion', frame=frame)

    def set_stable():
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.008)
        set_wrot('Pelvis', 2, 0, 0); set_wrot('Spine', 4, 0, 0); set_wrot('Neck', -2, 0, 0); set_wrot('Head', -2, 0, 0)
        set_wrot('Thigh_L', -7.7, 0, 0); set_wrot('Shin_L', 14, 0, 0); set_wrot('Foot_L', -6.3, 0, 0)
        set_wrot('Thigh_R', -7.7, 0, 0); set_wrot('Shin_R', 14, 0, 0); set_wrot('Foot_R', -6.3, 0, 0)
        set_wrot('UpperArm_L', -10, 0, 0); set_wrot('ForeArm_L', -14, 0, 0)
        set_wrot('UpperArm_R', -4, 0, 0);  set_wrot('ForeArm_R', -12, 0, 0)

    def set_draw_pose(tension=1.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.022)
        set_wrot('Pelvis', 3, 0, -24); set_wrot('Spine', 3, 0, -18)
        set_wrot('Neck', -2, 0, 14);   set_wrot('Head', -2, 0, 28)
        set_wrot('Ear_L', 0, -4*tension, -6*tension); set_wrot('Ear_R', 0, 4*tension, 6*tension)
        set_wrot('Thigh_L', -14, 0, 0); set_wrot('Shin_L', 24, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 20, 0, 0); set_wrot('Foot_R', -10, 0, 0)
        set_wrot('UpperArm_L', -76, 0, 36); set_wrot('ForeArm_L', -8, 0, 0)
        set_wrot('UpperArm_R', -72, 0, -34*tension); set_wrot('ForeArm_R', -86*tension, 0, 0)
        set_wloc('BowString_Mid', 0.0, 0.18 * tension, 0.0)

    act = bpy.data.actions.new(name='Shoot')
    arm_obj.animation_data.action = act

    # Frame 1: Stable stance
    set_stable(); key_all(1)

    # Frame 10: REACH TO QUIVER (Right hand reaches over right shoulder directly to quiver mouth!)
    reset_pose()
    set_wloc('Pelvis', 0.0, 0.0, -0.015)
    set_wrot('Pelvis', 2, 0, -12); set_wrot('Spine', 3, 0, -10); set_wrot('Head', -2, 0, 18)
    set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 20, 0, 0); set_wrot('Foot_L', -8, 0, 0)
    set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -8, 0, 0)
    set_wrot('UpperArm_L', -42, 0, 18); set_wrot('ForeArm_L', -14, 0, 0)
    # Right arm reaches up & back behind right shoulder to quiver mouth (-0.10, 0.176, 0.75)
    set_wrot('UpperArm_R', -142, 0, -18)
    set_wrot('ForeArm_R', -72, 0, 0)
    key_all(10)

    # Frame 20: NOCK ARROW (Bring arrow forward to bow grip & string)
    set_draw_pose(tension=0.18); key_all(20)

    # Frame 30: FULL DRAW
    set_draw_pose(tension=1.0); key_all(30)

    # Frame 38: STEADY AIM HOLD (slight tension peak right before release)
    set_draw_pose(tension=1.10); key_all(38)

    # Frame 41: RELEASE / SHOOT! (Bowstring snaps forward, right hand recoils back)
    reset_pose()
    set_wloc('Pelvis', 0.0, 0.01, -0.024)
    set_wrot('Pelvis', 2, 0, -22); set_wrot('Spine', 0, 0, -20)
    set_wrot('Neck', -1, 0, 14);   set_wrot('Head', -2, 0, 26)
    set_wrot('Ear_L', 0, 6, 4);    set_wrot('Ear_R', 0, -6, -4)
    set_wrot('Thigh_L', -14, 0, 0); set_wrot('Shin_L', 24, 0, 0); set_wrot('Foot_L', -10, 0, 0)
    set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 20, 0, 0); set_wrot('Foot_R', -10, 0, 0)
    set_wrot('UpperArm_L', -82, 0, 36); set_wrot('ForeArm_L', -6, 0, 0)
    set_wrot('UpperArm_R', -58, 0, -56); set_wrot('ForeArm_R', -45, 0, 0)
    set_wloc('BowString_Mid', 0.0, -0.02, 0.0)
    key_all(41)

    # Frame 54: Smooth recovery to stable stance
    set_stable(); key_all(54)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = 'Shoot'
    strip = track.strips.new('Shoot', 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = 54
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')

def render_quiver_checks(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.samples = 20; scene.cycles.use_denoising = True
    scene.render.resolution_x = 512; scene.render.resolution_y = 512

    world = bpy.data.worlds.new('QWorld'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []
    for name, loc, rot, en in (
        ('Q_Key', (2.2, -2.5, 2.5), (52, 0, 42), 250),
        ('Q_Rim', (-1.5, 2.5, 2.2), (125, 0, -25), 220),
    ):
        ld = bpy.data.lights.new(name, type='AREA'); ld.energy = en; ld.size = 1.8
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo); temp.append(lo)

    cam_d = bpy.data.cameras.new('Q_Cam'); cam_d.lens = 50
    cam = bpy.data.objects.new('Q_Cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam; temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    target = Vector((0.0, 0.0, 0.62))
    views = {
        'front': Vector((0.0, -2.55, 0.72)),
        'back':  Vector((-0.35, 2.45, 0.78)),
        'side':  Vector((-2.50, 0.20, 0.72)),
    }
    shots = [
        ('Idle',  1,  'back',  'quiver_back.png'),
        ('Shoot', 10, 'back',  'quiver_reach_back.png'),
        ('Shoot', 10, 'side',  'quiver_reach_side.png'),
        ('Shoot', 30, 'front', 'quiver_draw_front.png'),
    ]
    for act, frame, ang, fname in shots:
        cam.location = views[ang]
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        arm_obj.animation_data.action = bpy.data.actions[act]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks: t.mute = False
    for o in temp: bpy.data.objects.remove(o, do_unlink=True)

def main():
    ba.clear_scene()
    col = ba.ensure_collection('Goblin_Archer')
    mats = ba.create_materials()

    # Rebuild character cleanly without old merged quiver
    body = ba.build_archer_body(col, mats)
    face_objs = ba.build_face_and_hood(col, mats)
    outfit_objs = build_outfit_without_quiver(col, mats)
    bow_obj, string_obj = ba.build_bow_and_string(col, mats)
    quiver_obj, quiver_arrows, hand_arrow = build_independent_quiver_and_8_arrows(col, mats)

    # Join character mesh
    char_parts = [body] + face_objs + outfit_objs
    bpy.ops.object.select_all(action='DESELECT')
    for o in char_parts: o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.active_object
    char_mesh.name = 'Goblin_Archer_Character'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ground pivot Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    all_objs = [char_mesh, bow_obj, string_obj, quiver_obj, hand_arrow] + quiver_arrows
    if abs(min_z) > 1e-4:
        for o in all_objs: o.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        for o in all_objs: o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Bake character atlas
    ba.bake_character_atlas(char_mesh)

    # Rig & bind character + bow + string
    arm_obj = ba.build_rig_and_bind(char_mesh, bow_obj, string_obj)
    # Bind independent Quiver & 8 QuiverArrows rigidly to Spine; HandArrow rigidly to Hand_R
    bind_rigid(quiver_obj, arm_obj, 'Spine')
    for qa in quiver_arrows:
        bind_rigid(qa, arm_obj, 'Spine')
    bind_rigid(hand_arrow, arm_obj, 'Hand_R')

    # Create all 7 animations & upgrade Shoot to full 6-phase archery cycle
    ba.create_archer_animations(arm_obj)
    upgrade_shoot_animation(arm_obj)

    # Save Blender source
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Export GLB & FBX
    for p in (
        os.path.join(OUT_DIR, 'goblin_archer.glb'),
        os.path.join(MODELS_DIR, 'goblin_archer.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_archer.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    fbx_path = os.path.join(OUT_DIR, 'goblin_archer.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=False,
        apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    render_quiver_checks(arm_obj)
    print('QUIVER_UPGRADE_DONE:', {'quiver_arrows': len(quiver_arrows), 'actions': [a.name for a in bpy.data.actions]})

if __name__ == '__main__':
    main()
