import bpy
import math
import os
import sys
from mathutils import Vector, Euler, Quaternion

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_archer')
import build_archer as ba

OUT_DIR = ba.OUT_DIR
MODELS_DIR = ba.MODELS_DIR
RES_MODELS_DIR = ba.RES_MODELS_DIR

def add_sockets_and_clean_hand_arrow(arm_obj):
    # Remove old skinned HandArrow mesh; Cocos will attach real goblin_arrow prefab to sockets
    old_ha = bpy.data.objects.get('HandArrow')
    if old_ha:
        bpy.data.objects.remove(old_ha, do_unlink=True)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_obj.data.edit_bones

    def upsert_socket(name, head, tail, parent_name):
        if name in eb:
            eb.remove(eb[name])
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.parent = eb[parent_name]
        b.use_connect = False
        b.use_deform = False
        return b

    # 1. ArrowBagSocket: at quiver mouth behind right shoulder, pointing along quiver axis
    upsert_socket('ArrowBagSocket', (-0.10, 0.176, 0.75), (-0.14, 0.195, 0.87), 'Spine')

    # 2. ArrowHandSocket: at right hand palm, pointing forward (-Y)
    upsert_socket('ArrowHandSocket', (-0.375, -0.145, 0.365), (-0.375, -0.265, 0.365), 'Hand_R')

    # 3. BowArrowSocket: child of BowString_Mid at nock point, pointing forward (-Y -> +Z in Cocos)
    upsert_socket('BowArrowSocket', (0.375, -0.095, 0.435), (0.375, -0.215, 0.435), 'BowString_Mid')

    bpy.ops.object.mode_set(mode='OBJECT')

def rebuild_shoot_animation(arm_obj):
    """
    7-step continuous Shoot animation (54 frames @ 30fps):
      Frame  1: Stable stance
      Frame 10 (DRAW_ARROW): Right hand reaches quiver mouth (ArrowBagSocket)
      Frame 15: Continuous arc carrying arrow from quiver toward bow
      Frame 20 (ATTACH_ARROW): Right hand meets BowArrowSocket; arrow nocked on string
      Frame 30: Full draw (BowString_Mid + BowArrowSocket pull back smoothly with right hand)
      Frame 38: Steady aim hold (arrow, bow, string aligned straight forward -Y)
      Frame 39 (RELEASE_ARROW): Release! Bowstring snaps forward, arrow detaches from BowArrowSocket
      Frame 42: Follow-through recoil
      Frame 54 (RESET): Smooth recovery to stable stance
    """
    for t in list(arm_obj.animation_data.nla_tracks):
        if t.name == 'Shoot':
            arm_obj.animation_data.nla_tracks.remove(t)
    old_act = bpy.data.actions.get('Shoot')
    if old_act:
        bpy.data.actions.remove(old_act)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'QUATERNION'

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
        # Left bow arm holds bow upright & steady pointing straight forward (-Y)
        set_wrot('UpperArm_L', -76, 0, 36); set_wrot('ForeArm_L', -8, 0, 0)
        # Right hand meets string at low tension (0.0 -> 0.15), then pulls straight back at tension=1.0
        set_wrot('UpperArm_R', -72, 0, -34*tension)
        set_wrot('ForeArm_R', -86*tension, 0, 0)
        # BowString_Mid (+ child BowArrowSocket) pulls back along +Y in sync with right hand!
        set_wloc('BowString_Mid', 0.0, 0.18 * tension, 0.0)

    act = bpy.data.actions.new(name='Shoot')
    arm_obj.animation_data.action = act

    # 1. Start stable
    set_stable(); key_all(1)

    # 2. Frame 10 (DRAW_ARROW): Reach over right shoulder to ArrowBagSocket
    reset_pose()
    set_wloc('Pelvis', 0.0, 0.0, -0.015)
    set_wrot('Pelvis', 2, 0, -12); set_wrot('Spine', 3, 0, -10); set_wrot('Head', -2, 0, 18)
    set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 20, 0, 0); set_wrot('Foot_L', -8, 0, 0)
    set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -8, 0, 0)
    set_wrot('UpperArm_L', -42, 0, 18); set_wrot('ForeArm_L', -14, 0, 0)
    set_wrot('UpperArm_R', -142, 0, -18); set_wrot('ForeArm_R', -72, 0, 0)
    key_all(10)

    # 3. Frame 15 (Move arrow smoothly from quiver forward toward bow — no teleport!)
    reset_pose()
    set_wloc('Pelvis', 0.0, 0.0, -0.018)
    set_wrot('Pelvis', 3, 0, -18); set_wrot('Spine', 3, 0, -14); set_wrot('Head', -2, 0, 24)
    set_wrot('Thigh_L', -13, 0, 0); set_wrot('Shin_L', 22, 0, 0); set_wrot('Foot_L', -9, 0, 0)
    set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 19, 0, 0); set_wrot('Foot_R', -9, 0, 0)
    set_wrot('UpperArm_L', -62, 0, 28); set_wrot('ForeArm_L', -10, 0, 0)
    set_wrot('UpperArm_R', -104, 0, -12); set_wrot('ForeArm_R', -42, 0, 0)
    key_all(15)

    # 4. Frame 20 (ATTACH_ARROW): Nock arrow onto BowArrowSocket / bowstring
    set_draw_pose(tension=0.12); key_all(20)

    # 5. Frame 30 (Full Draw)
    set_draw_pose(tension=1.0); key_all(30)

    # 6. Frame 38 (Steady Aim Hold)
    set_draw_pose(tension=1.08); key_all(38)

    # 7. Frame 41 (RELEASE_ARROW & bowstring snap)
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

    # 8. Frame 54 (RESET): Smooth recovery
    set_stable(); key_all(54)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = 'Shoot'
    strip = track.strips.new('Shoot', 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = 54
    arm_obj.animation_data.action = None
    bpy.ops.object.mode_set(mode='OBJECT')

def verify_socket_positions(arm_obj):
    scene = bpy.context.scene
    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    arm_obj.animation_data.action = bpy.data.actions['Shoot']
    for f, label in ((10, 'DRAW_ARROW'), (15, 'TRANSFER'), (20, 'ATTACH_ARROW'), (30, 'FULL_DRAW'), (39, 'RELEASE_ARROW')):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        p_bag  = arm_obj.matrix_world @ arm_obj.pose.bones['ArrowBagSocket'].head
        p_hand = arm_obj.matrix_world @ arm_obj.pose.bones['ArrowHandSocket'].head
        p_bow  = arm_obj.matrix_world @ arm_obj.pose.bones['BowArrowSocket'].head
        print(f'Frame {f:2d} [{label:13s}] Bag={tuple(round(x,2) for x in p_bag)} Hand={tuple(round(x,2) for x in p_hand)} Bow={tuple(round(x,2) for x in p_bow)}')
    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks: t.mute = False

def main():
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm_obj = bpy.data.objects['Goblin_Archer_Rig']

    add_sockets_and_clean_hand_arrow(arm_obj)
    rebuild_shoot_animation(arm_obj)
    verify_socket_positions(arm_obj)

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
    print('SOCKETS_EXPORT_DONE')

if __name__ == '__main__':
    main()
