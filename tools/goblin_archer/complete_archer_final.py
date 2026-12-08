import bpy
import math
import os
import sys
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba
import build_draw_and_nock as bdn
import fix_draw_nock_v2 as fv2

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def build_final_draw_and_shoot(arm_obj):
    scene = bpy.context.scene
    scene.render.fps = 30

    # Replace DrawAndNock & Shoot cleanly (keep Idle, Walk, Run, Hit, Death untouched)
    for name in ('DrawAndNock', 'Shoot'):
        for t in list(arm_obj.animation_data.nla_tracks):
            if t.name == name:
                arm_obj.animation_data.nla_tracks.remove(t)
        old = bpy.data.actions.get(name)
        if old:
            bpy.data.actions.remove(old)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'QUATERNION'

    L_up_l = (arm_obj.data.bones['UpperArm_L'].tail_local - arm_obj.data.bones['UpperArm_L'].head_local).length
    L_fa_l = (arm_obj.data.bones['ForeArm_L'].tail_local  - arm_obj.data.bones['ForeArm_L'].head_local).length
    L_up_r = (arm_obj.data.bones['UpperArm_R'].tail_local - arm_obj.data.bones['UpperArm_R'].head_local).length
    L_fa_r = (arm_obj.data.bones['ForeArm_R'].tail_local  - arm_obj.data.bones['ForeArm_R'].head_local).length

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

    def solve_arm_ik(side, target_world, pole_dir):
        bpy.context.view_layer.update()
        up_name = f'UpperArm_{side}'
        fa_name = f'ForeArm_{side}'
        L1 = L_up_l if side == 'L' else L_up_r
        L2 = L_fa_l if side == 'L' else L_fa_r
        sh_w = arm_obj.matrix_world @ pb[up_name].head
        el_w, ha_w = bdn.solve_2bone_ik_world(sh_w, target_world, L1, L2, pole_dir)
        bdn.aim_bone_world(arm_obj, up_name, el_w - sh_w)
        bdn.aim_bone_world(arm_obj, fa_name, ha_w - el_w)
        bpy.context.view_layer.update()
        return arm_obj.matrix_world @ pb[fa_name].tail

    def align_bow_upright_forward():
        fv2.orient_bone_world_axes(arm_obj, 'Bow_L', Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))

    def set_body_and_bow(body_yaw=-18.0, bow_target=Vector((0.08, -0.39, 0.62)), ear_tension=0.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.015)
        set_wrot('Pelvis', 2.0, 0.0, body_yaw * 0.50)
        set_wrot('Spine',  2.0, 0.0, body_yaw * 0.50)
        set_wrot('Neck',  -2.0, 0.0, -body_yaw * 0.35)
        set_wrot('Head',  -2.0, 0.0, -body_yaw * 0.65)
        if abs(ear_tension) > 1e-4:
            set_wrot('Ear_L', 0.0, -4.0 * ear_tension, -5.0 * ear_tension)
            set_wrot('Ear_R', 0.0,  4.0 * ear_tension,  5.0 * ear_tension)
        set_wrot('Thigh_L', -10.0, 0, 0); set_wrot('Shin_L', 20.0, 0, 0); set_wrot('Foot_L', -10.0, 0, 0)
        set_wrot('Thigh_R', -10.0, 0, 0); set_wrot('Shin_R', 20.0, 0, 0); set_wrot('Foot_R', -10.0, 0, 0)
        # Hold bow further forward (-0.39) so bowstring and hands have clean clearance from chest!
        solve_arm_ik('L', bow_target, pole_dir=Vector((0.9, 0.25, -0.4)))
        align_bow_upright_forward()
        bpy.context.view_layer.update()

    q_dir = Vector((-0.18, 0.031, 0.30)).normalized()

    def write_draw_nock_keyframes():
        # Frame 1: Stable ready stance
        set_body_and_bow(body_yaw=-8.0, bow_target=Vector((0.15, -0.34, 0.57)))
        solve_arm_ik('R', Vector((-0.28, -0.20, 0.48)), pole_dir=Vector((-0.9, 0.3, -0.4)))
        bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bag_pos + q_dir * 0.10, -q_dir)
        key_all(1)

        # Frame 10 (DRAW_ARROW): Reach cleanly to quiver mouth
        set_body_and_bow(body_yaw=-14.0, bow_target=Vector((0.11, -0.37, 0.60)))
        bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
        hand_r = solve_arm_ik('R', bag_pos + Vector((-0.025, 0.01, 0.035)), pole_dir=Vector((-1.0, 0.15, 0.75)))
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, -q_dir)
        key_all(10)

        # Frame 18: Pull arrow upward & outward clear of quiver and shoulder
        set_body_and_bow(body_yaw=-18.0, bow_target=Vector((0.08, -0.39, 0.62)))
        bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
        hand_r = solve_arm_ik('R', bag_pos + q_dir * 0.22 + Vector((-0.11, -0.02, 0.05)), pole_dir=Vector((-1.0, 0.1, 0.8)))
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((-0.35, -0.86, 0.32)).normalized())
        key_all(18)

        # Frame 24: Wide outside-right arc (extra clearance from torso & head, zero clipping!)
        set_body_and_bow(body_yaw=-20.0, bow_target=Vector((0.06, -0.39, 0.62)))
        hand_r = solve_arm_ik('R', Vector((-0.30, -0.26, 0.67)), pole_dir=Vector((-1.0, 0.25, -0.2)))
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((0.14, -0.99, 0.04)).normalized())
        key_all(24)

        # Frame 30: Horizontal approach to bowstring
        set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.05, -0.39, 0.62)))
        bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
        hand_r = solve_arm_ik('R', bow_nock + Vector((-0.11, 0.02, 0.0)), pole_dir=Vector((-1.0, 0.25, -0.3)))
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((0.03, -1.0, 0.0)).normalized())
        key_all(30)

        # Frame 36 (ATTACH_ARROW): Exact nock onto BowArrowSocket
        set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.05, -0.39, 0.62)))
        bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
        solve_arm_ik('R', bow_nock, pole_dir=Vector((-1.0, 0.25, -0.3)))
        bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
        key_all(36)

    # 1. Build DrawAndNock (F01..F45)
    act_dn = bpy.data.actions.new(name='DrawAndNock')
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act_dn
    write_draw_nock_keyframes()
    set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.05, -0.39, 0.62)))
    set_wloc('BowString_Mid', 0.0, 0.02, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    solve_arm_ik('R', bow_nock, pole_dir=Vector((-1.0, 0.25, -0.3)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(45)

    t_dn = arm_obj.animation_data.nla_tracks.new()
    t_dn.name = 'DrawAndNock'
    s_dn = t_dn.strips.new('DrawAndNock', 1, act_dn)
    s_dn.action_frame_start = 1; s_dn.action_frame_end = 45
    arm_obj.animation_data.action = None

    # 2. Build Complete 7-Step Shoot (F01..F66 @ 30fps = 2.20s)
    act_sh = bpy.data.actions.new(name='Shoot')
    arm_obj.animation_data.action = act_sh
    write_draw_nock_keyframes()

    # Frame 46 (FULL_DRAW): Pull bowstring & arrow straight back smoothly with right hand!
    set_body_and_bow(body_yaw=-26.0, bow_target=Vector((0.04, -0.40, 0.62)), ear_tension=1.0)
    set_wloc('BowString_Mid', 0.0, 0.16, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    # Pull right hand cleanly to bow_nock (slight -X offset avoids chest clipping while staying on string)
    solve_arm_ik('R', bow_nock + Vector((-0.02, 0.0, 0.0)), pole_dir=Vector((-1.0, 0.4, 0.15)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(46)

    # Frame 52 (AIM_HOLD): Steady aim hold right before release
    set_body_and_bow(body_yaw=-26.0, bow_target=Vector((0.04, -0.40, 0.62)), ear_tension=1.1)
    set_wloc('BowString_Mid', 0.0, 0.18, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    solve_arm_ik('R', bow_nock + Vector((-0.02, 0.0, 0.0)), pole_dir=Vector((-1.0, 0.4, 0.15)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(52)

    # Frame 55 (RELEASE_ARROW recoil): Bowstring snaps forward, right hand recoils cleanly back!
    set_body_and_bow(body_yaw=-24.0, bow_target=Vector((0.05, -0.41, 0.63)), ear_tension=-0.8)
    set_wloc('BowString_Mid', 0.0, -0.015, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    solve_arm_ik('R', Vector((-0.26, -0.02, 0.62)), pole_dir=Vector((-1.0, 0.5, 0.1)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(55)

    # Frame 66 (RESET): Smooth recovery back to stable ready stance
    set_body_and_bow(body_yaw=-8.0, bow_target=Vector((0.15, -0.34, 0.57)))
    solve_arm_ik('R', Vector((-0.28, -0.20, 0.48)), pole_dir=Vector((-0.9, 0.3, -0.4)))
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bag_pos + q_dir * 0.10, -q_dir)
    key_all(66)

    t_sh = arm_obj.animation_data.nla_tracks.new()
    t_sh.name = 'Shoot'
    s_sh = t_sh.strips.new('Shoot', 1, act_sh)
    s_sh.action_frame_start = 1; s_sh.action_frame_end = 66
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')
    return act_sh

def render_final_shoot_checks(arm_obj, act_sh):
    scene = bpy.context.scene
    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    arm_obj.animation_data.action = act_sh

    for f, label in ((10, 'DRAW'), (24, 'ARC'), (36, 'NOCK'), (46, 'FULL_DRAW'), (52, 'AIM_HOLD'), (55, 'RELEASE')):
        scene.frame_set(f); bpy.context.view_layer.update()
        p_hand = arm_obj.matrix_world @ arm_obj.pose.bones['ForeArm_R'].tail
        p_bow  = arm_obj.matrix_world @ arm_obj.pose.bones['BowArrowSocket'].head
        m_arr  = arm_obj.matrix_world @ arm_obj.pose.bones['DrawnArrowBone'].matrix
        dot_fwd = m_arr.to_3x3().col[0].normalized().dot(Vector((0, -1, 0)))
        print(f'F{f:02d} [{label:9s}] d(Hand,Bow)={(p_hand-p_bow).length:.3f} d(Nock,Bow)={(m_arr.translation-p_bow).length:.3f} tipDotFwd={dot_fwd:+.2f}')

    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.samples = 18; scene.cycles.use_denoising = True
    scene.render.resolution_x = 512; scene.render.resolution_y = 512
    world = bpy.data.worlds.new('FWorld'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []
    ld = bpy.data.lights.new('F_Key', type='AREA'); ld.energy = 260; ld.size = 1.8
    lo = bpy.data.objects.new('F_Key', ld); lo.location = (2.2, -2.5, 2.5)
    lo.rotation_euler = (math.radians(52), 0, math.radians(42))
    scene.collection.objects.link(lo); temp.append(lo)

    cam_d = bpy.data.cameras.new('F_Cam'); cam_d.lens = 50
    cam = bpy.data.objects.new('F_Cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam; temp.append(cam)

    target = Vector((0.0, 0.0, 0.64))
    for f, loc, fname in (
        (46, Vector((1.45, -2.10, 0.80)), 'final_fulldraw_45.png'),
        (55, Vector((1.45, -2.10, 0.80)), 'final_release_45.png'),
    ):
        cam.location = loc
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

    # Re-export clean standalone arrow GLB with UVs & clean PBR materials
    col = bpy.data.collections.get('Goblin_Archer') or bpy.context.scene.collection
    mats = {
        'wood': bpy.data.materials.get('M_Archer_Wood'),
        'iron': bpy.data.materials.get('M_Archer_Iron'),
        'feather': bpy.data.materials.get('M_Archer_Feather'),
    }
    standalone = bdn.rebuild_local_x_arrow_mesh('Goblin_Arrow', col, mats)
    fv2.ensure_uvs_and_clean_arrow_mats(standalone)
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

    act_sh = build_final_draw_and_shoot(arm_obj)
    render_final_shoot_checks(arm_obj, act_sh)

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

    fbx_path = os.path.join(OUT_DIR, 'goblin_archer.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=False,
        apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )
    print('FINAL_ARCHER_COMPLETE')

if __name__ == '__main__':
    main()
