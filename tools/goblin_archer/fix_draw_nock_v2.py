import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Euler, Matrix, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba
import build_draw_and_nock as bdn

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def ensure_uvs_and_clean_arrow_mats(obj):
    """Ensure arrow mesh has valid UVs and clean PBR materials so Cocos never renders magenta."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Ensure every material has a clean Principled BSDF with simple Base Color (no broken node links)
    simple_colors = {
        'M_Archer_Wood':    ((0.36, 0.20, 0.08, 1.0), 0.65, 0.0),
        'M_Archer_Iron':    ((0.55, 0.60, 0.66, 1.0), 0.30, 0.85),
        'M_Archer_Feather': ((0.85, 0.16, 0.10, 1.0), 0.60, 0.0),
    }
    for i, mat in enumerate(obj.data.materials):
        if mat and mat.name in simple_colors:
            col, rough, met = simple_colors[mat.name]
            clean_name = mat.name + '_Clean'
            cmat = bpy.data.materials.get(clean_name)
            if not cmat:
                cmat = bpy.data.materials.new(clean_name)
                cmat.use_nodes = True
                bsdf = cmat.node_tree.nodes.get('Principled BSDF')
                bsdf.inputs['Base Color'].default_value = col
                bsdf.inputs['Roughness'].default_value = rough
                bsdf.inputs['Metallic'].default_value = met
            obj.data.materials[i] = cmat

def orient_bone_world_axes(arm_obj, pb_name, x_world, y_world, z_world):
    """Orient pose bone so its local (X, Y, Z) axes match (x_world, y_world, z_world) in world space."""
    pb = arm_obj.pose.bones[pb_name]
    pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
    bpy.context.view_layer.update()
    M_cur = (arm_obj.matrix_world @ pb.matrix).to_3x3()
    R_target = Matrix((x_world.normalized(), y_world.normalized(), z_world.normalized())).transposed()
    # M_cur @ R_local = R_target  =>  R_local = M_cur^T @ R_target
    R_local = M_cur.transposed() @ R_target
    pb.rotation_quaternion = R_local.to_quaternion()
    bpy.context.view_layer.update()

def rebuild_clean_draw_and_nock(arm_obj):
    scene = bpy.context.scene
    scene.render.fps = 30

    for t in list(arm_obj.animation_data.nla_tracks):
        if t.name == 'DrawAndNock':
            arm_obj.animation_data.nla_tracks.remove(t)
    old = bpy.data.actions.get('DrawAndNock')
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
        """Keep Bow_L strictly upright (+Z) with bow limbs facing forward (-Y) and string at (+Y)."""
        # In rest pose, Bow_L head->tail (+Y) is (0,0,1), +X is (1,0,0), +Z is (0,-1,0)
        orient_bone_world_axes(arm_obj, 'Bow_L', Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))

    def set_body_and_bow(body_yaw=-18.0, bow_target=Vector((0.08, -0.34, 0.62))):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.015)
        set_wrot('Pelvis', 2.0, 0.0, body_yaw * 0.50)
        set_wrot('Spine',  2.0, 0.0, body_yaw * 0.50)
        set_wrot('Neck',  -2.0, 0.0, -body_yaw * 0.35)
        set_wrot('Head',  -2.0, 0.0, -body_yaw * 0.65)
        set_wrot('Thigh_L', -10.0, 0, 0); set_wrot('Shin_L', 20.0, 0, 0); set_wrot('Foot_L', -10.0, 0, 0)
        set_wrot('Thigh_R', -10.0, 0, 0); set_wrot('Shin_R', 20.0, 0, 0); set_wrot('Foot_R', -10.0, 0, 0)
        # Solve Left bow arm to hold bow cleanly in front of chest, strictly upright!
        solve_arm_ik('L', bow_target, pole_dir=Vector((0.8, 0.3, -0.5)))
        align_bow_upright_forward()
        bpy.context.view_layer.update()

    act = bpy.data.actions.new(name='DrawAndNock')
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    q_dir = Vector((-0.18, 0.031, 0.30)).normalized()

    # =========================================================================
    # STAGE A: REACH TO QUIVER & PULL ARROW UPWARD OUT (F01 -> F18)
    # =========================================================================
    # Frame 1: Stable ready stance, bow upright in front, arrow inside quiver
    set_body_and_bow(body_yaw=-8.0, bow_target=Vector((0.14, -0.30, 0.56)))
    solve_arm_ik('R', Vector((-0.26, -0.18, 0.48)), pole_dir=Vector((-0.8, 0.4, -0.4)))
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bag_pos + q_dir * 0.10, -q_dir)
    key_all(1)

    # Frame 10: Right hand reaches cleanly to quiver mouth behind right shoulder
    set_body_and_bow(body_yaw=-14.0, bow_target=Vector((0.10, -0.33, 0.60)))
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    hand_r = solve_arm_ik('R', bag_pos + Vector((-0.02, 0.01, 0.03)), pole_dir=Vector((-1.0, 0.2, 0.7)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, -q_dir)
    key_all(10)

    # Frame 18: Pull arrow upward & outward clear of quiver (never pointing into chest!)
    set_body_and_bow(body_yaw=-18.0, bow_target=Vector((0.08, -0.34, 0.62)))
    bag_pos = arm_obj.matrix_world @ pb['ArrowBagSocket'].head
    hand_r = solve_arm_ik('R', bag_pos + q_dir * 0.22 + Vector((-0.08, 0.0, 0.04)), pole_dir=Vector((-1.0, 0.1, 0.8)))
    # Arrow tip points forward-upward-outward, completely clear of body!
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((-0.35, -0.85, 0.35)).normalized())
    key_all(18)

    # =========================================================================
    # STAGE B: SWEEP ARROW AROUND RIGHT SIDE TO FRONT OF BODY (F18 -> F30)
    # =========================================================================
    # Frame 24: Wide outside-right arc clear of head & torso
    set_body_and_bow(body_yaw=-20.0, bow_target=Vector((0.06, -0.35, 0.62)))
    hand_r = solve_arm_ik('R', Vector((-0.26, -0.24, 0.68)), pole_dir=Vector((-1.0, 0.3, -0.2)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((0.15, -0.98, 0.05)).normalized())
    key_all(24)

    # Frame 30: Approaching bowstring horizontally from right side
    set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.05, -0.35, 0.62)))
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    hand_r = solve_arm_ik('R', bow_nock + Vector((-0.10, 0.02, 0.0)), pole_dir=Vector((-1.0, 0.3, -0.3)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', hand_r, Vector((0.04, -1.0, 0.0)).normalized())
    key_all(30)

    # =========================================================================
    # STAGE C: ACCURATE NOCKING ON BOWSTRING (F36 -> F45)
    # =========================================================================
    # Frame 36: Right hand meets BowArrowSocket EXACTLY, arrow nock on string, tip straight forward (-Y)!
    set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.04, -0.35, 0.62)))
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    hand_r = solve_arm_ik('R', bow_nock, pole_dir=Vector((-1.0, 0.3, -0.3)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(36)

    # Frame 45: Stable pre-draw hold
    set_body_and_bow(body_yaw=-22.0, bow_target=Vector((0.04, -0.35, 0.62)))
    set_wloc('BowString_Mid', 0.0, 0.02, 0.0)
    bpy.context.view_layer.update()
    bow_nock = arm_obj.matrix_world @ pb['BowArrowSocket'].head
    hand_r = solve_arm_ik('R', bow_nock, pole_dir=Vector((-1.0, 0.3, -0.3)))
    bdn.set_bone_world_transform(arm_obj, 'DrawnArrowBone', bow_nock, Vector((0.0, -1.0, 0.0)))
    key_all(45)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = 'DrawAndNock'
    strip = track.strips.new('DrawAndNock', 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = 45
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')
    return act

def main():
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm_obj = bpy.data.objects['Goblin_Archer_Rig']

    # Fix DrawnArrow UVs & clean materials so Cocos never shows magenta
    da = bpy.data.objects.get('DrawnArrow')
    if da:
        ensure_uvs_and_clean_arrow_mats(da)

    act = rebuild_clean_draw_and_nock(arm_obj)
    bdn.verify_and_render(arm_obj, act)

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
    print('FIX_V2_DONE')

if __name__ == '__main__':
    main()
