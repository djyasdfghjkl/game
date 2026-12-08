import bpy
import math
import os
import sys
from mathutils import Vector, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def rebuild_aligned_shoot(arm_obj):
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

    def set_archery_base(body_yaw=-34.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.020)
        set_wrot('Pelvis', 2, 0, body_yaw * 0.55)
        set_wrot('Spine', 2, 0, body_yaw * 0.45)
        set_wrot('Neck', -2, 0, -body_yaw * 0.35)
        set_wrot('Head', -2, 0, -body_yaw * 0.65)
        set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 22, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 20, 0, 0); set_wrot('Foot_R', -10, 0, 0)

    act = bpy.data.actions.new(name='Shoot')
    arm_obj.animation_data.action = act

    # Frame 1: Stable stance
    set_stable(); key_all(1)

    # Frame 10 (DRAW_ARROW): Right hand reaches right behind shoulder to ArrowBagSocket
    set_archery_base(-14.0)
    set_wrot('UpperArm_L', -38, 0, 14); set_wrot('ForeArm_L', -12, 0, 0)
    set_wrot('UpperArm_R', -125, -24, 10); set_wrot('ForeArm_R', -75, 0, 0)
    key_all(10)

    # Frame 15: Smooth arc bringing arrow forward across chest toward bow
    set_archery_base(-26.0)
    set_wrot('UpperArm_L', -58, 0, 26); set_wrot('ForeArm_L', -10, 0, 0)
    set_wrot('UpperArm_R', -86, 0, 38); set_wrot('ForeArm_R', -34, 0, 0)
    key_all(15)

    # Frame 20 (ATTACH_ARROW): Right hand reaches forward-inward to meet BowArrowSocket on bowstring!
    set_archery_base(-34.0)
    set_wrot('UpperArm_L', -74, 0, 34); set_wrot('ForeArm_L', -8, 0, 0)
    set_wrot('UpperArm_R', -74, 0, 56); set_wrot('ForeArm_R', -14, 0, 0)
    set_wloc('BowString_Mid', 0.0, 0.02, 0.0)
    key_all(20)

    # Frame 30 (FULL_DRAW): Right elbow pulls straight back; BowString_Mid & BowArrowSocket move back in sync!
    set_archery_base(-36.0)
    set_wrot('Ear_L', 0, -4, -6); set_wrot('Ear_R', 0, 4, 6)
    set_wrot('UpperArm_L', -74, 0, 36); set_wrot('ForeArm_L', -8, 0, 0)
    set_wrot('UpperArm_R', -72, 0, -18); set_wrot('ForeArm_R', -68, 0, 0)
    set_wloc('BowString_Mid', 0.0, 0.16, 0.0)
    key_all(30)

    # Frame 38 (AIM_HOLD): Steady aim peak tension
    set_archery_base(-36.0)
    set_wrot('Ear_L', 0, -5, -7); set_wrot('Ear_R', 0, 5, 7)
    set_wrot('UpperArm_L', -74, 0, 36); set_wrot('ForeArm_L', -8, 0, 0)
    set_wrot('UpperArm_R', -72, 0, -22); set_wrot('ForeArm_R', -72, 0, 0)
    set_wloc('BowString_Mid', 0.0, 0.18, 0.0)
    key_all(38)

    # Frame 41 (RELEASE_ARROW): String snaps forward, right hand recoils cleanly back
    set_archery_base(-34.0)
    set_wrot('Ear_L', 0, 6, 4); set_wrot('Ear_R', 0, -6, -4)
    set_wrot('UpperArm_L', -78, 0, 36); set_wrot('ForeArm_L', -6, 0, 0)
    set_wrot('UpperArm_R', -62, 0, -46); set_wrot('ForeArm_R', -42, 0, 0)
    set_wloc('BowString_Mid', 0.0, -0.02, 0.0)
    key_all(41)

    # Frame 54 (RESET): Smooth recovery
    set_stable(); key_all(54)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = 'Shoot'
    strip = track.strips.new('Shoot', 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = 54
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')

def main():
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm_obj = bpy.data.objects['Goblin_Archer_Rig']

    rebuild_aligned_shoot(arm_obj)

    # Verify socket positions & distances
    scene = bpy.context.scene
    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    arm_obj.animation_data.action = bpy.data.actions['Shoot']
    for f, label in ((10, 'DRAW_ARROW'), (15, 'TRANSFER'), (20, 'ATTACH_ARROW'), (30, 'FULL_DRAW'), (38, 'AIM_HOLD'), (41, 'RELEASE')):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        p_bag  = arm_obj.matrix_world @ arm_obj.pose.bones['ArrowBagSocket'].head
        p_hand = arm_obj.matrix_world @ arm_obj.pose.bones['ArrowHandSocket'].head
        p_bow  = arm_obj.matrix_world @ arm_obj.pose.bones['BowArrowSocket'].head
        d_hb = (p_hand - p_bag).length
        d_hbow = (p_hand - p_bow).length
        print(f'F{f:02d} [{label:12s}] Hand={tuple(round(x,2) for x in p_hand)} Bow={tuple(round(x,2) for x in p_bow)} d(Hand,Bag)={d_hb:.2f} d(Hand,Bow)={d_hbow:.2f}')
    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks: t.mute = False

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
    print('ALIGNED_EXPORT_DONE')

if __name__ == '__main__':
    main()
