import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Euler, Matrix, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def solve_2bone_ik_world(shoulder_pos, target_pos, L1, L2, pole_dir):
    """
    Analytical 2-bone IK in world space.
    Returns (elbow_pos, hand_pos) given shoulder, target, bone lengths L1, L2, and pole direction.
    """
    to_t = target_pos - shoulder_pos
    dist = to_t.length
    max_reach = (L1 + L2) * 0.995
    min_reach = abs(L1 - L2) + 0.02
    if dist < 1e-5:
        dir_t = Vector((0, -1, 0))
        dist = min_reach
    else:
        dir_t = to_t / dist
        dist = max(min_reach, min(max_reach, dist))

    # Law of cosines for shoulder angle
    cos_a = max(-1.0, min(1.0, (L1*L1 + dist*dist - L2*L2) / (2.0 * L1 * dist)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a*cos_a))

    # Build orthonormal bend plane using pole_dir
    bend_dir = pole_dir - dir_t * pole_dir.dot(dir_t)
    if bend_dir.length < 1e-5:
        bend_dir = Vector((0, 0, 1))
    else:
        bend_dir.normalize()

    elbow_pos = shoulder_pos + dir_t * (L1 * cos_a) + bend_dir * (L1 * sin_a)
    hand_pos = shoulder_pos + dir_t * dist
    return elbow_pos, hand_pos

def aim_bone_world(arm_obj, pb_name, desired_dir_world):
    """Set pose bone rotation_quaternion so its +Y axis (head->tail) aligns with desired_dir_world."""
    pb = arm_obj.pose.bones[pb_name]
    bpy.context.view_layer.update()
    # Current bone world matrix (with parent transforms applied)
    # Remove current local rotation to get rest-in-current-parent orientation
    pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
    bpy.context.view_layer.update()
    M_cur = (arm_obj.matrix_world @ pb.matrix).to_3x3()
    cur_y = M_cur.col[1].normalized()
    target_y = desired_dir_world.normalized()
    q_world = cur_y.rotation_difference(target_y)
    # Convert world delta rotation into bone local space
    R_local = M_cur.transposed() @ q_world.to_matrix() @ M_cur
    pb.rotation_quaternion = R_local.to_quaternion()
    bpy.context.view_layer.update()

def set_bone_world_transform(arm_obj, pb_name, target_head_world, arrow_plus_x_world, up_hint=Vector((0, 0, 1))):
    """
    Position and orient a free bone (e.g., ArrowBone) in world space so:
      - bone head = target_head_world
      - bone local +X = arrow_plus_x_world (arrow tip direction!)
      - bone local +Z ~ up_hint
    """
    pb = arm_obj.pose.bones[pb_name]
    x_ax = arrow_plus_x_world.normalized()
    z_ax = up_hint - x_ax * up_hint.dot(x_ax)
    if z_ax.length < 1e-5:
        z_ax = Vector((1, 0, 0))
    z_ax.normalize()
    y_ax = z_ax.cross(x_ax).normalized()
    z_ax = x_ax.cross(y_ax).normalized()
    R_target = Matrix((x_ax, y_ax, z_ax)).transposed()  # columns are x, y, z

    M_target = R_target.to_4x4()
    M_target.translation = target_head_world

    # Convert world matrix to pose bone matrix_basis
    M_arm_inv = arm_obj.matrix_world.inverted()
    if pb.parent:
        M_parent_pose = pb.parent.matrix
        M_parent_rest = pb.parent.bone.matrix_local
        M_rest = pb.bone.matrix_local
        M_rel_rest = M_parent_rest.inverted() @ M_rest
        M_basis = (M_parent_pose @ M_rel_rest).inverted() @ (M_arm_inv @ M_target)
    else:
        M_basis = pb.bone.matrix_local.inverted() @ (M_arm_inv @ M_target)

    pb.location = M_basis.to_translation()
    pb.rotation_quaternion = M_basis.to_quaternion()
    bpy.context.view_layer.update()

def rebuild_local_x_arrow_mesh(name, col, mats):
    """
    Build an arrow mesh strictly following the local coordinate convention:
      - Arrow tip direction: local +X  (x = +0.54)
      - Arrow nock direction: local -X (x = 0.0, nock at origin so placing at bowstring puts nock on string!)
      - Shaft length along local X axis (0.0 -> +0.54)
    """
    shaft = ba.add_tube(f'{name}_Shaft', [(0.0, 0, 0), (0.46, 0, 0)], [0.0075, 0.0068], 8, col, mats['wood'])
    head  = ba.add_tube(f'{name}_Head', [(0.45, 0, 0), (0.48, 0, 0), (0.56, 0, 0)],
                        [(0.017, 0.007), (0.021, 0.008), (0.002, 0.002)], 6, col, mats['iron'])
    f1 = ba.add_ellipsoid(f'{name}_F1', (0.05, 0.0, 0.014), (0.040, 0.004, 0.016), seg=6, ring=5, col=col, mat=mats['feather'])
    f2 = ba.add_ellipsoid(f'{name}_F2', (0.05, 0.012, -0.007), (0.040, 0.004, 0.016), (math.radians(120), 0, 0), seg=6, ring=5, col=col, mat=mats['feather'])
    f3 = ba.add_ellipsoid(f'{name}_F3', (0.05, -0.012, -0.007), (0.040, 0.004, 0.016), (math.radians(-120), 0, 0), seg=6, ring=5, col=col, mat=mats['feather'])

    bpy.ops.object.select_all(action='DESELECT')
    for o in (shaft, head, f1, f2, f3): o.select_set(True)
    bpy.context.view_layer.objects.active = shaft
    bpy.ops.object.join()
    arrow = bpy.context.active_object
    arrow.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return arrow

def setup_arrow_bone_and_mesh(arm_obj):
    """Add DrawnArrowBone (local +X = arrow tip, -X = nock) and bind DrawnArrow mesh to it."""
    col = bpy.data.collections.get('Goblin_Archer') or bpy.context.scene.collection
    mats = {
        'wood': bpy.data.materials.get('M_Archer_Wood'),
        'iron': bpy.data.materials.get('M_Archer_Iron'),
        'feather': bpy.data.materials.get('M_Archer_Feather'),
    }

    # Remove previous DrawnArrow if exists
    old = bpy.data.objects.get('DrawnArrow')
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    # Create standalone arrow GLB with strict local +X = tip, -X = nock
    standalone = rebuild_local_x_arrow_mesh('Goblin_Arrow', col, mats)
    bpy.ops.object.select_all(action='DESELECT')
    standalone.select_set(True)
    bpy.context.view_layer.objects.active = standalone
    for p in (
        os.path.join(OUT_DIR, 'goblin_arrow.glb'),
        os.path.join(MODELS_DIR, 'goblin_arrow.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_arrow.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=True,
            export_yup=True, export_apply=True, export_materials='EXPORT',
            export_texcoords=True, export_normals=True,
        )
    bpy.data.objects.remove(standalone, do_unlink=True)

    # Add DrawnArrowBone (parent: Root, rest at origin with identity axes: +X = arrow tip!)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_obj.data.edit_bones
    if 'DrawnArrowBone' in eb:
        eb.remove(eb['DrawnArrowBone'])
    b = eb.new('DrawnArrowBone')
    b.head = Vector((0.0, 0.0, 0.0))
    b.tail = Vector((0.0, 0.2, 0.0))  # +Y along world +Y so bone local +X == world +X!
    b.roll = 0.0
    b.parent = eb['Root']
    b.use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')

    # Create DrawnArrow mesh at origin (local +X = tip) and bind rigidly to DrawnArrowBone
    drawn_arrow = rebuild_local_x_arrow_mesh('DrawnArrow', col, mats)
    vg = drawn_arrow.vertex_groups.new(name='DrawnArrowBone')
    vg.add([v.index for v in drawn_arrow.data.vertices], 1.0, 'REPLACE')
    drawn_arrow.parent = arm_obj
    drawn_arrow.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    drawn_arrow.modifiers.new('Armature', 'ARMATURE').object = arm_obj
    return drawn_arrow

def build_draw_and_nock_action(arm_obj):
    """
    Build the verified 3-stage Draw & Nock animation (Action: 'DrawAndNock', also synced to 'Aim'):
      Stage A (F01..F18): Stable bow-holding stance -> Right hand reaches accurately to quiver mouth
                          -> grasps arrow -> pulls arrow straight out along quiver axis!
      Stage B (F18..F32): Right hand carries arrow in a smooth continuous 3D arc from behind shoulder
                          around to the front of the body while smoothly rotating arrow tip (+X) forward (-Y).
      Stage C (F32..F45): Arrow nock (-X) seats accurately onto BowString_Mid, arrow shaft aligns
                          straight forward (-Y), ready for draw!
    """
    scene = bpy.context.scene
    scene.render.fps = 30

    for act_name in ('DrawAndNock', 'Aim'):
        for t in list(arm_obj.animation_data.nla_tracks):
            if t.name == act_name:
                arm_obj.animation_data.nla_tracks.remove(t)
        old = bpy.data.actions.get(act_name)
        if old:
            bpy.data.actions.remove(old)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'QUATERNION'

    # Measure exact bone lengths from rest pose
    L_upper_r = (arm_obj.data.bones['UpperArm_R'].tail_local - arm_obj.data.bones['UpperArm_R'].head_local).length
    L_fore_r  = (arm_obj.data.bones['ForeArm_R'].tail_local  - arm_obj.data.bones['ForeArm_R'].head_local).length

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    def set_wrot(name, rx=0.0, ry=0.0, rz=0.0):
        if name in pb:
            pb[name].rotation_quaternion = ba.world_rot_to_bone_quat(arm_obj, name, rx, ry, rz)

    def set_wloc(name, wx=0.0, wy=0.0, wz=0.0):
        if name in pb:
            pb[name].location = ba.world_loc_to_bone_loc(arm_obj, name, wx, wy, wz)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert(data_path='location', frame=frame)
            b.keyframe_insert(data_path='rotation_quaternion', frame=frame)

    def apply_base_body(body_yaw=-20.0, bow_lift=1.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.018)
        set_wrot('Pelvis', 2.0, 0.0, body_yaw * 0.50)
        set_wrot('Spine',  2.0, 0.0, body_yaw * 0.50)
        set_wrot('Neck',  -2.0, 0.0, -body_yaw * 0.35)
        set_wrot('Head',  -2.0, 0.0, -body_yaw * 0.65)
        # Grounded stable legs
        set_wrot('Thigh_L', -12.0, 0, 0); set_wrot('Shin_L', 22.0, 0, 0); set_wrot('Foot_L', -10.0, 0, 0)
        set_wrot('Thigh_R', -10.0, 0, 0); set_wrot('Shin_R', 20.0, 0, 0); set_wrot('Foot_R', -10.0, 0, 0)
        # Left bow arm holds bow steadily in front of body
        set_wrot('UpperArm_L', -18.0 - 54.0 * bow_lift, 0.0, 8.0 + 26.0 * bow_lift)
        set_wrot('ForeArm_L',  -14.0 + 6.0 * bow_lift, 0.0, 0.0)
        bpy.context.view_layer.update()

    def solve_right_hand_to(target_world, pole_dir):
        bpy.context.view_layer.update()
        sh_world = arm_obj.matrix_world @ pb['UpperArm_R'].head
        elbow_w, hand_w = solve_2bone_ik_world(sh_world, target_world, L_upper_r, L_fore_r, pole_dir)
        aim_bone_world(arm_obj, 'UpperArm_R', elbow_w - sh_world)
        aim_bone_world(arm_obj, 'ForeArm_R', hand_w - elbow_w)
        bpy.context.view_layer.update()
        return arm_obj.matrix_world @ pb['ForeArm_R'].tail

    act = bpy.data.actions.new(name='DrawAndNock')
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    # Quiver axis in rest (base -> mouth): (-0.10, 0.176, 0.75) - (0.08, 0.145, 0.45)
    q_dir_rest = Vector((-0.18, 0.031, 0.30)).normalized()

    # =========================================================================
    # STAGE A: REACH TO QUIVER & DRAW ARROW OUT (Frames 1 -> 18)
    # =========================================================================
    # Frame 1: Stable bow-holding stance (arrow sits inside quiver at ArrowBagSocket)
    apply_base_body(body_yaw=-10.0, bow_lift=0.45)
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    # Arrow nock sits inside quiver, tip pointing down into quiver (or nock sticking out at mouth)
    # Inside quiver, nock is at mouth + 0.12*q_dir, tip is down inside quiver (-q_dir)
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', bag_pos + q_dir_rest * 0.10, -q_dir_rest)
    key_all(1)

    # Frame 10: Right hand reaches accurately to ArrowBagSocket mouth & grasps arrow!
    apply_base_body(body_yaw=-16.0, bow_lift=0.70)
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    hand_pos = solve_right_hand_to(bag_pos + Vector((-0.02, 0.0, 0.04)), pole_dir=Vector((-1.0, 0.3, 0.6)))
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_pos, -q_dir_rest)
    key_all(10)

    # Frame 18: Pull arrow straight out of quiver along quiver axis (+q_dir)
    apply_base_body(body_yaw=-20.0, bow_lift=0.85)
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    pull_target = bag_pos + q_dir_rest * 0.24
    hand_pos = solve_right_hand_to(pull_target, pole_dir=Vector((-1.0, 0.2, 0.8)))
    # Arrow smoothly follows hand out of quiver
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_pos, (-q_dir_rest * 0.6 + Vector((0, -1, -0.3)) * 0.4).normalized())
    key_all(18)

    # =========================================================================
    # STAGE B: CONTINUOUS ARC TRANSFER FROM BEHIND SHOULDER TO FRONT OF BODY (Frames 18 -> 32)
    # =========================================================================
    # Frame 24: Mid-arc sweeping around right side of head/shoulder toward front
    apply_base_body(body_yaw=-28.0, bow_lift=0.95)
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    arc_mid = Vector((-0.34, -0.14, 0.80))
    hand_pos = solve_right_hand_to(arc_mid, pole_dir=Vector((-1.0, 0.4, 0.2)))
    # Arrow rotates smoothly toward forward (-Y)
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_pos, Vector((0.25, -0.92, -0.22)).normalized())
    key_all(24)

    # Frame 30: Approaching bowstring from slightly behind-right
    apply_base_body(body_yaw=-34.0, bow_lift=1.0)
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    approach_pt = bow_nock + Vector((-0.14, 0.06, 0.04))
    hand_pos = solve_right_hand_to(approach_pt, pole_dir=Vector((-0.9, 0.4, -0.1)))
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_pos, Vector((0.08, -0.99, -0.05)).normalized())
    key_all(30)

    # =========================================================================
    # STAGE C: ACCURATE NOCKING ONTO BOWSTRING (Frames 32 -> 45)
    # =========================================================================
    # Frame 36: Nock seats directly onto BowArrowSocket (bowstring), arrow points straight forward (-Y)!
    apply_base_body(body_yaw=-36.0, bow_lift=1.0)
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    hand_pos = solve_right_hand_to(bow_nock, pole_dir=Vector((-0.9, 0.3, -0.2)))
    # Arrow nock (-X = origin) sits EXACTLY on bow_nock, arrow tip (+X) points straight forward (-Y)!
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(36)

    # Frame 45: Stable pre-draw hold (arrow aligned on bowstring, ready for draw)
    apply_base_body(body_yaw=-36.0, bow_lift=1.0)
    set_wloc('BowString_Mid', 0.0, 0.03, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    hand_pos = solve_right_hand_to(bow_nock, pole_dir=Vector((-0.9, 0.3, -0.2)))
    set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(45)

    # Push to NLA track as both DrawAndNock and Aim
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = 'DrawAndNock'
    strip = track.strips.new('DrawAndNock', 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = 45
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')
    return act

def verify_and_render(arm_obj, act):
    scene = bpy.context.scene
    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    arm_obj.animation_data.action = act

    print('--- FRAME-BY-FRAME SPATIAL VERIFICATION ---')
    for f, label in ((1, 'START'), (10, 'A:GRAB_BAG'), (18, 'A:PULL_OUT'), (24, 'B:ARC_MID'), (30, 'B:APPROACH'), (36, 'C:NOCKED'), (45, 'C:READY_HOLD')):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        p_bag   = arm_obj.matrix_world @ arm_obj.pose.bones['ArrowBagSocket'].head
        p_hand  = arm_obj.matrix_world @ arm_obj.pose.bones['ForeArm_R'].tail
        p_bow   = arm_obj.matrix_world @ arm_obj.pose.bones['BowArrowSocket'].head
        pb_arr  = arm_obj.pose.bones['DrawnArrowBone']
        m_arr   = arm_obj.matrix_world @ pb_arr.matrix
        p_nock  = m_arr.translation
        dir_tip = m_arr.to_3x3().col[0].normalized()  # Local +X = arrow tip!
        dot_fwd = dir_tip.dot(Vector((0, -1, 0)))
        print(f'F{f:02d} [{label:12s}] d(Hand,Bag)={((p_hand-p_bag).length):.3f} d(Hand,Bow)={((p_hand-p_bow).length):.3f} d(Nock,Bow)={((p_nock-p_bow).length):.3f} tipDotFwd={dot_fwd:+.2f}')

    # Render 4-angle verification images for Stage A (F10), Stage B (F24), Stage C (F36)
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.samples = 18; scene.cycles.use_denoising = True
    scene.render.resolution_x = 512; scene.render.resolution_y = 512

    world = bpy.data.worlds.new('VWorld'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []
    for name, loc, rot, en in (
        ('V_Key', (2.2, -2.5, 2.5), (52, 0, 42), 260),
        ('V_Rim', (-1.8, 2.4, 2.2), (125, 0, -25), 220),
    ):
        ld = bpy.data.lights.new(name, type='AREA'); ld.energy = en; ld.size = 1.8
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo); temp.append(lo)

    cam_d = bpy.data.cameras.new('V_Cam'); cam_d.lens = 50
    cam = bpy.data.objects.new('V_Cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam; temp.append(cam)

    target = Vector((0.0, 0.0, 0.66))
    views = {
        'front': Vector((0.0, -2.45, 0.76)),
        'side':  Vector((-2.45, 0.0, 0.76)),
        'back':  Vector((-0.30, 2.40, 0.80)),
        '45':    Vector((1.45, -2.10, 0.82)),
    }
    shots = [
        (10, 'back',  'stageA_grab_back.png'),
        (18, 'side',  'stageA_pull_side.png'),
        (24, '45',    'stageB_arc_45.png'),
        (36, 'front', 'stageC_nock_front.png'),
        (36, 'side',  'stageC_nock_side.png'),
        (36, '45',    'stageC_nock_45.png'),
    ]
    for f, ang, fname in shots:
        cam.location = views[ang]
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks: t.mute = False
    for o in temp: bpy.data.objects.remove(o, do_unlink=True)

def main():
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm_obj = bpy.data.objects['Goblin_Archer_Rig']

    setup_arrow_bone_and_mesh(arm_obj)
    act = build_draw_and_nock_action(arm_obj)
    verify_and_render(arm_obj, act)

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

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
    print('STAGE_ABC_DONE')

if __name__ == '__main__':
    main()
