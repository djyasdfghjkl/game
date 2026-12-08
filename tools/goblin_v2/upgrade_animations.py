import bpy
import math
import os
from mathutils import Vector

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_v2'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'
RES_MODELS_DIR = '/Users/mac/Documents/code/game3/assets/resources/models'

def bind_rigid_mesh(obj, arm_obj, bone_name):
    if not obj or obj.type != 'MESH':
        return
    obj.vertex_groups.clear()
    vg = obj.vertex_groups.new(name=bone_name)
    vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    obj.parent = arm_obj
    obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    for m in list(obj.modifiers):
        if m.type == 'ARMATURE':
            obj.modifiers.remove(m)
    mod = obj.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm_obj

def create_all_animations(arm_obj):
    scene = bpy.context.scene
    scene.render.fps = 30

    # Clear existing actions & NLA tracks
    if arm_obj.animation_data:
        for t in list(arm_obj.animation_data.nla_tracks):
            arm_obj.animation_data.nla_tracks.remove(t)
        arm_obj.animation_data.action = None
    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)

    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb:
        b.rotation_mode = 'XYZ'

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_euler = (0.0, 0.0, 0.0)

    def set_rot(name, rx=0.0, ry=0.0, rz=0.0):
        if name in pb:
            pb[name].rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))

    def set_loc(name, x=0.0, y=0.0, z=0.0):
        if name in pb:
            pb[name].location = (x, y, z)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert(data_path='location', frame=frame)
            b.keyframe_insert(data_path='rotation_euler', frame=frame)

    # Helper: combat ready base stance (used as start/end of Idle, Attack, Hit, Death)
    def set_combat_base(breath=0.0, head_yaw=0.0, ear_bounce=0.0):
        reset_pose()
        set_loc('Pelvis', 0.0, 0.0, -0.025 + 0.018 * breath)
        set_rot('Pelvis', 4.0, 0.0, -4.0)
        set_rot('Spine', 6.0 - 4.0 * breath, 0.0, 4.0)
        set_rot('Neck', -3.0 + 2.0 * breath, 0.0, 0.0)
        set_rot('Head', -4.0 + 3.0 * breath, 0.0, head_yaw)
        set_rot('Ear_L', 0.0, -4.0 * ear_bounce, -6.0 * ear_bounce)
        set_rot('Ear_R', 0.0, 4.0 * ear_bounce, 6.0 * ear_bounce)
        # Grounded wide combat stance
        set_rot('Thigh_L', -10.0 + 4.0 * breath, 0.0, 4.0)
        set_rot('Shin_L', 16.0 - 6.0 * breath, 0.0, 0.0)
        set_rot('Foot_L', -6.0 + 2.0 * breath, 0.0, 0.0)
        set_rot('Thigh_R', -10.0 + 4.0 * breath, 0.0, -4.0)
        set_rot('Shin_R', 16.0 - 6.0 * breath, 0.0, 0.0)
        set_rot('Foot_R', -6.0 + 2.0 * breath, 0.0, 0.0)
        # Arms ready
        set_rot('UpperArm_L', 10.0 - 4.0 * breath, 0.0, -8.0)
        set_rot('ForeArm_L', -18.0, 0.0, 0.0)
        set_rot('UpperArm_R', 12.0 - 5.0 * breath, 0.0, 6.0)
        set_rot('ForeArm_R', -16.0 + 4.0 * breath, 0.0, 0.0)
        set_rot('Weapon_R', 4.0 * breath, 0.0, 0.0)

    def build_action(name, frame_end, fn):
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        fn()
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = name
        strip = track.strips.new(name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = frame_end
        arm_obj.animation_data.action = None
        return act

    # ---------------------------------------------------------
    # 1. IDLE (1..60, seamless loop: lively breathing + head glance + ear/weapon follow-through)
    # ---------------------------------------------------------
    def kf_idle():
        set_combat_base(breath=0.0, head_yaw=0.0, ear_bounce=0.0); key_all(1)
        set_combat_base(breath=1.0, head_yaw=10.0, ear_bounce=-0.8); key_all(16)
        set_combat_base(breath=0.1, head_yaw=6.0, ear_bounce=0.9); key_all(31)
        set_combat_base(breath=0.9, head_yaw=-12.0, ear_bounce=-0.7); key_all(46)
        set_combat_base(breath=0.0, head_yaw=0.0, ear_bounce=0.0); key_all(60)

    # ---------------------------------------------------------
    # 2. WALK (1..32, seamless bipedal stride, grounded feet, hip sway + counter-rotation)
    # ---------------------------------------------------------
    def kf_walk():
        # Frame 1 & 33 (loop): Right foot forward contact, Left foot back push-off
        def pose_contact(side):
            # side = +1: R forward, L back; side = -1: L forward, R back
            reset_pose()
            set_loc('Pelvis', 0.015 * side, 0.0, -0.032)
            set_rot('Pelvis', 6.0, 4.0 * side, 10.0 * side)
            set_rot('Spine', 10.0, -3.0 * side, -12.0 * side)
            set_rot('Head', -8.0, 0.0, 6.0 * side)
            set_rot('Ear_L', 0.0, -8.0, -6.0 * side)
            set_rot('Ear_R', 0.0, 8.0, -6.0 * side)
            if side > 0:
                set_rot('Thigh_R', -28.0, 0.0, 0.0); set_rot('Shin_R', 10.0, 0.0, 0.0); set_rot('Foot_R', 14.0, 0.0, 0.0)
                set_rot('Thigh_L', 24.0, 0.0, 0.0); set_rot('Shin_L', 18.0, 0.0, 0.0); set_rot('Foot_L', -20.0, 0.0, 0.0)
            else:
                set_rot('Thigh_L', -28.0, 0.0, 0.0); set_rot('Shin_L', 10.0, 0.0, 0.0); set_rot('Foot_L', 14.0, 0.0, 0.0)
                set_rot('Thigh_R', 24.0, 0.0, 0.0); set_rot('Shin_R', 18.0, 0.0, 0.0); set_rot('Foot_R', -20.0, 0.0, 0.0)
            # Opposite arm swing
            set_rot('UpperArm_L', -22.0 * side, 0.0, -6.0); set_rot('ForeArm_L', -16.0, 0.0, 0.0)
            set_rot('UpperArm_R', 20.0 * side, 0.0, 8.0); set_rot('ForeArm_R', -18.0, 0.0, 0.0)

        def pose_passing(side):
            # side = +1: R planted under body, L swinging forward
            reset_pose()
            set_loc('Pelvis', -0.018 * side, 0.0, 0.015)
            set_rot('Pelvis', 4.0, -3.0 * side, 0.0)
            set_rot('Spine', 8.0, 2.0 * side, 0.0)
            set_rot('Head', -6.0, 0.0, 0.0)
            set_rot('Ear_L', 0.0, 6.0, 4.0)
            set_rot('Ear_R', 0.0, -6.0, -4.0)
            if side > 0:
                set_rot('Thigh_R', -4.0, 0.0, 0.0); set_rot('Shin_R', 8.0, 0.0, 0.0); set_rot('Foot_R', -4.0, 0.0, 0.0)
                set_rot('Thigh_L', -14.0, 0.0, 0.0); set_rot('Shin_L', 48.0, 0.0, 0.0); set_rot('Foot_L', -12.0, 0.0, 0.0)
            else:
                set_rot('Thigh_L', -4.0, 0.0, 0.0); set_rot('Shin_L', 8.0, 0.0, 0.0); set_rot('Foot_L', -4.0, 0.0, 0.0)
                set_rot('Thigh_R', -14.0, 0.0, 0.0); set_rot('Shin_R', 48.0, 0.0, 0.0); set_rot('Foot_R', -12.0, 0.0, 0.0)
            set_rot('UpperArm_L', 4.0, 0.0, -6.0); set_rot('ForeArm_L', -20.0, 0.0, 0.0)
            set_rot('UpperArm_R', 6.0, 0.0, 8.0); set_rot('ForeArm_R', -20.0, 0.0, 0.0)

        pose_contact(1);  key_all(1)
        pose_passing(1);  key_all(9)
        pose_contact(-1); key_all(17)
        pose_passing(-1); key_all(25)
        pose_contact(1);  key_all(32)

    # ---------------------------------------------------------
    # 3. RUN (1..20, seamless aggressive forward-leaning goblin charge)
    # ---------------------------------------------------------
    def kf_run():
        def pose_stride(side):
            reset_pose()
            set_loc('Pelvis', 0.02 * side, -0.02, -0.045)
            set_rot('Pelvis', 16.0, 5.0 * side, 16.0 * side)
            set_rot('Spine', 22.0, -4.0 * side, -18.0 * side)
            set_rot('Head', -24.0, 0.0, 8.0 * side)
            set_rot('Ear_L', 0.0, -18.0, -10.0)
            set_rot('Ear_R', 0.0, 18.0, 10.0)
            if side > 0:
                set_rot('Thigh_R', -46.0, 0.0, 0.0); set_rot('Shin_R', 22.0, 0.0, 0.0); set_rot('Foot_R', 16.0, 0.0, 0.0)
                set_rot('Thigh_L', 38.0, 0.0, 0.0); set_rot('Shin_L', 42.0, 0.0, 0.0); set_rot('Foot_L', -28.0, 0.0, 0.0)
            else:
                set_rot('Thigh_L', -46.0, 0.0, 0.0); set_rot('Shin_L', 22.0, 0.0, 0.0); set_rot('Foot_L', 16.0, 0.0, 0.0)
                set_rot('Thigh_R', 38.0, 0.0, 0.0); set_rot('Shin_R', 42.0, 0.0, 0.0); set_rot('Foot_R', -28.0, 0.0, 0.0)
            set_rot('UpperArm_L', -45.0 * side, 0.0, -12.0); set_rot('ForeArm_L', -42.0, 0.0, 0.0)
            set_rot('UpperArm_R', 38.0 * side, 0.0, 14.0); set_rot('ForeArm_R', -34.0, 0.0, 0.0)
            set_rot('Weapon_R', -12.0, 0.0, 0.0)

        def pose_air(side):
            reset_pose()
            set_loc('Pelvis', 0.0, -0.02, 0.025)
            set_rot('Pelvis', 14.0, 0.0, 0.0)
            set_rot('Spine', 20.0, 0.0, 0.0)
            set_rot('Head', -22.0, 0.0, 0.0)
            set_rot('Ear_L', 0.0, -8.0, -4.0)
            set_rot('Ear_R', 0.0, 8.0, 4.0)
            if side > 0:
                set_rot('Thigh_R', -16.0, 0.0, 0.0); set_rot('Shin_R', 20.0, 0.0, 0.0)
                set_rot('Thigh_L', -22.0, 0.0, 0.0); set_rot('Shin_L', 65.0, 0.0, 0.0)
            else:
                set_rot('Thigh_L', -16.0, 0.0, 0.0); set_rot('Shin_L', 20.0, 0.0, 0.0)
                set_rot('Thigh_R', -22.0, 0.0, 0.0); set_rot('Shin_R', 65.0, 0.0, 0.0)
            set_rot('UpperArm_L', 0.0, 0.0, -12.0); set_rot('ForeArm_L', -45.0, 0.0, 0.0)
            set_rot('UpperArm_R', 0.0, 0.0, 14.0); set_rot('ForeArm_R', -38.0, 0.0, 0.0)

        pose_stride(1);  key_all(1)
        pose_air(1);     key_all(6)
        pose_stride(-1); key_all(11)
        pose_air(-1);    key_all(16)
        pose_stride(1);  key_all(20)

    # ---------------------------------------------------------
    # 4. ATTACK (1..36, Clash Royale style: coiled wind-up -> explosive lunge chop -> follow-through -> recovery)
    # ---------------------------------------------------------
    def kf_attack():
        # Frame 1: Combat ready
        set_combat_base(); key_all(1)

        # Frame 11: Deep Anticipation / Wind-up (hips coil back, cleaver raised high, ears pulled back)
        reset_pose()
        set_loc('Pelvis', 0.02, 0.04, -0.055)
        set_rot('Pelvis', 8.0, 0.0, -24.0)
        set_rot('Spine', -16.0, -6.0, -26.0)
        set_rot('Head', 12.0, 0.0, 38.0)
        set_rot('Ear_L', 0.0, -18.0, -16.0)
        set_rot('Ear_R', 0.0, 18.0, 16.0)
        set_rot('Thigh_L', -22.0, 0.0, 8.0); set_rot('Shin_L', 32.0, 0.0, 0.0); set_rot('Foot_L', -10.0, 0.0, 0.0)
        set_rot('Thigh_R', -12.0, 0.0, -8.0); set_rot('Shin_R', 26.0, 0.0, 0.0); set_rot('Foot_R', -14.0, 0.0, 0.0)
        set_rot('UpperArm_R', -108.0, 10.0, -28.0)
        set_rot('ForeArm_R', -38.0, 0.0, 0.0)
        set_rot('Weapon_R', -22.0, 0.0, 0.0)
        set_rot('UpperArm_L', 28.0, 0.0, -22.0)
        set_rot('ForeArm_L', -24.0, 0.0, 0.0)
        key_all(11)

        # Frame 17: EXPLOSIVE IMPACT (body lunges forward, hips & spine whip through, cleaver slams down-across)
        reset_pose()
        set_loc('Pelvis', -0.02, -0.08, -0.075)
        set_rot('Pelvis', 18.0, 0.0, 26.0)
        set_rot('Spine', 32.0, 8.0, 34.0)
        set_rot('Head', -22.0, 0.0, -34.0)
        set_rot('Ear_L', 0.0, 20.0, 12.0)
        set_rot('Ear_R', 0.0, -20.0, -12.0)
        set_rot('Thigh_L', -32.0, 0.0, 6.0); set_rot('Shin_L', 38.0, 0.0, 0.0); set_rot('Foot_L', -6.0, 0.0, 0.0)
        set_rot('Thigh_R', 18.0, 0.0, -6.0); set_rot('Shin_R', 20.0, 0.0, 0.0); set_rot('Foot_R', -22.0, 0.0, 0.0)
        set_rot('UpperArm_R', 68.0, -12.0, 28.0)
        set_rot('ForeArm_R', 12.0, 0.0, 0.0)
        set_rot('Weapon_R', 34.0, 0.0, 0.0)
        set_rot('UpperArm_L', -42.0, 0.0, 18.0)
        set_rot('ForeArm_L', -18.0, 0.0, 0.0)
        key_all(17)

        # Frame 23: Heavy Follow-through / Overshoot settle
        reset_pose()
        set_loc('Pelvis', -0.01, -0.06, -0.085)
        set_rot('Pelvis', 16.0, 0.0, 22.0)
        set_rot('Spine', 28.0, 6.0, 28.0)
        set_rot('Head', -18.0, 0.0, -26.0)
        set_rot('Ear_L', 0.0, 14.0, -8.0)
        set_rot('Ear_R', 0.0, -14.0, 8.0)
        set_rot('Thigh_L', -28.0, 0.0, 6.0); set_rot('Shin_L', 36.0, 0.0, 0.0); set_rot('Foot_L', -8.0, 0.0, 0.0)
        set_rot('Thigh_R', 12.0, 0.0, -6.0); set_rot('Shin_R', 22.0, 0.0, 0.0); set_rot('Foot_R', -18.0, 0.0, 0.0)
        set_rot('UpperArm_R', 76.0, -8.0, 32.0)
        set_rot('ForeArm_R', 8.0, 0.0, 0.0)
        set_rot('Weapon_R', 40.0, 0.0, 0.0)
        set_rot('UpperArm_L', -34.0, 0.0, 14.0)
        key_all(23)

        # Frame 36: Clean recovery to Combat Base
        set_combat_base(); key_all(36)

    # ---------------------------------------------------------
    # 5. HIT (1..22, sharp impact recoil + ears droop + balance recovery)
    # ---------------------------------------------------------
    def kf_hit():
        set_combat_base(); key_all(1)
        # Frame 6: Peak impact recoil
        reset_pose()
        set_loc('Pelvis', 0.03, 0.08, -0.04)
        set_rot('Pelvis', -14.0, 8.0, 12.0)
        set_rot('Spine', -26.0, 10.0, 14.0)
        set_rot('Head', -24.0, -8.0, -16.0)
        set_rot('Ear_L', 0.0, 24.0, -28.0)
        set_rot('Ear_R', 0.0, -24.0, 28.0)
        set_rot('Thigh_L', -16.0, 0.0, 6.0); set_rot('Shin_L', 24.0, 0.0, 0.0)
        set_rot('Thigh_R', -10.0, 0.0, -6.0); set_rot('Shin_R', 20.0, 0.0, 0.0)
        set_rot('UpperArm_L', -38.0, 0.0, -28.0); set_rot('ForeArm_L', -24.0, 0.0, 0.0)
        set_rot('UpperArm_R', -32.0, 0.0, 28.0); set_rot('ForeArm_R', -22.0, 0.0, 0.0)
        key_all(6)
        # Frame 13: Catch balance
        reset_pose()
        set_loc('Pelvis', 0.01, 0.03, -0.055)
        set_rot('Pelvis', -4.0, 3.0, 4.0)
        set_rot('Spine', 8.0, 0.0, 4.0)
        set_rot('Head', -6.0, 0.0, -4.0)
        set_rot('Ear_L', 0.0, 10.0, -14.0)
        set_rot('Ear_R', 0.0, -10.0, 14.0)
        set_rot('Thigh_L', -18.0, 0.0, 4.0); set_rot('Shin_L', 26.0, 0.0, 0.0)
        set_rot('Thigh_R', -18.0, 0.0, -4.0); set_rot('Shin_R', 26.0, 0.0, 0.0)
        key_all(13)
        # Frame 22: Back to Combat Base
        set_combat_base(); key_all(22)

    # ---------------------------------------------------------
    # 6. DEATH (1..42, stagger -> knees buckle -> collapse onto back -> settle on ground)
    # ---------------------------------------------------------
    def kf_death():
        set_combat_base(); key_all(1)
        # Frame 10: Heavy fatal stagger backward
        reset_pose()
        set_loc('Pelvis', 0.0, 0.09, -0.06)
        set_rot('Pelvis', -18.0, 0.0, 14.0)
        set_rot('Spine', -28.0, 0.0, 12.0)
        set_rot('Head', -26.0, 0.0, -14.0)
        set_rot('Ear_L', 0.0, 22.0, -24.0)
        set_rot('Ear_R', 0.0, -22.0, 24.0)
        set_rot('Thigh_L', -24.0, 0.0, 8.0); set_rot('Shin_L', 38.0, 0.0, 0.0)
        set_rot('Thigh_R', -18.0, 0.0, -8.0); set_rot('Shin_R', 34.0, 0.0, 0.0)
        set_rot('UpperArm_L', -48.0, 0.0, -34.0)
        set_rot('UpperArm_R', -42.0, 0.0, 32.0)
        key_all(10)
        # Frame 22: Knees give out, tipping backward
        reset_pose()
        set_loc('Pelvis', 0.0, 0.22, -0.22)
        set_rot('Pelvis', -54.0, 0.0, 18.0)
        set_rot('Spine', -18.0, 0.0, 8.0)
        set_rot('Head', -16.0, 0.0, -10.0)
        set_rot('Ear_L', 0.0, 28.0, -30.0)
        set_rot('Ear_R', 0.0, -28.0, 30.0)
        set_rot('Thigh_L', 18.0, 0.0, 12.0); set_rot('Shin_L', 52.0, 0.0, 0.0)
        set_rot('Thigh_R', 22.0, 0.0, -10.0); set_rot('Shin_R', 44.0, 0.0, 0.0)
        set_rot('UpperArm_L', -60.0, 0.0, -45.0)
        set_rot('UpperArm_R', -55.0, 0.0, 42.0)
        key_all(22)
        # Frame 33: Hit the ground on back
        reset_pose()
        set_loc('Pelvis', 0.0, 0.34, -0.30)
        set_rot('Pelvis', -84.0, 0.0, 16.0)
        set_rot('Spine', 4.0, 0.0, 4.0)
        set_rot('Head', 14.0, 0.0, 18.0)
        set_rot('Ear_L', 0.0, 34.0, -32.0)
        set_rot('Ear_R', 0.0, -34.0, 32.0)
        set_rot('Thigh_L', 6.0, 0.0, 18.0); set_rot('Shin_L', 18.0, 0.0, 0.0)
        set_rot('Thigh_R', 10.0, 0.0, -14.0); set_rot('Shin_R', 14.0, 0.0, 0.0)
        set_rot('UpperArm_L', -24.0, 0.0, -58.0); set_rot('ForeArm_L', -18.0, 0.0, 0.0)
        set_rot('UpperArm_R', -18.0, 0.0, 56.0); set_rot('ForeArm_R', -14.0, 0.0, 0.0)
        set_rot('Weapon_R', 24.0, 0.0, 0.0)
        key_all(33)
        # Frame 42: Final limp settle on ground
        reset_pose()
        set_loc('Pelvis', 0.0, 0.35, -0.31)
        set_rot('Pelvis', -86.0, 0.0, 16.0)
        set_rot('Spine', 6.0, 0.0, 4.0)
        set_rot('Head', 18.0, 0.0, 22.0)
        set_rot('Ear_L', 0.0, 36.0, -35.0)
        set_rot('Ear_R', 0.0, -36.0, 35.0)
        set_rot('Thigh_L', 4.0, 0.0, 20.0); set_rot('Shin_L', 12.0, 0.0, 0.0)
        set_rot('Thigh_R', 8.0, 0.0, -16.0); set_rot('Shin_R', 10.0, 0.0, 0.0)
        set_rot('UpperArm_L', -18.0, 0.0, -64.0); set_rot('ForeArm_L', -12.0, 0.0, 0.0)
        set_rot('UpperArm_R', -14.0, 0.0, 62.0); set_rot('ForeArm_R', -10.0, 0.0, 0.0)
        set_rot('Weapon_R', 28.0, 0.0, 0.0)
        key_all(42)

    build_action('Idle', 60, kf_idle)
    build_action('Walk', 32, kf_walk)
    build_action('Run', 20, kf_run)
    build_action('Attack', 36, kf_attack)
    build_action('Hit', 22, kf_hit)
    build_action('Death', 42, kf_death)

    bpy.ops.object.mode_set(mode='OBJECT')

def render_animation_previews(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512

    world = bpy.data.worlds.new('PreviewWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.9

    temp_objs = []
    def add_light(name, loc, rot, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo)
        temp_objs.append(lo)

    add_light('P_Key', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.96, 0.90))
    add_light('P_Fill', (-2.4, -1.8, 1.4), (70, 0, -55), 110, 2.2, (0.74, 0.86, 1.0))

    cam_d = bpy.data.cameras.new('P_Cam')
    cam_d.lens = 50
    cam = bpy.data.objects.new('P_Cam', cam_d)
    cam.location = (1.45, -2.35, 0.85)
    cam.rotation_euler = (Vector((0.0, 0.05, 0.56)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp_objs.append(cam)

    # Mute NLA tracks during direct action preview renders
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    shots = [
        ('Idle',   16, 'anim_idle.png'),
        ('Walk',   1,  'anim_walk.png'),
        ('Run',    1,  'anim_run.png'),
        ('Attack', 11, 'anim_attack_windup.png'),
        ('Attack', 17, 'anim_attack_strike.png'),
        ('Hit',    6,  'anim_hit.png'),
        ('Death',  38, 'anim_death.png'),
    ]
    for act_name, frame, fname in shots:
        arm_obj.animation_data.action = bpy.data.actions[act_name]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Restore NLA state & remove temp lights/cam
    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = False
    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)

def main():
    rigged_blend = os.path.join(OUT_DIR, 'goblin_warrior_v2_rigged.blend')
    bpy.ops.wm.open_mainfile(filepath=rigged_blend)

    arm_obj = bpy.data.objects['Goblin_Rig']
    # Ensure Armor_Buckle & Ear_Ring_Bronze are properly bound to the rig
    bind_rigid_mesh(bpy.data.objects.get('Armor_Buckle'), arm_obj, 'Pelvis')
    bind_rigid_mesh(bpy.data.objects.get('Ear_Ring_Bronze'), arm_obj, 'Ear_L')

    create_all_animations(arm_obj)
    bpy.ops.wm.save_as_mainfile(filepath=rigged_blend)

    # Export GLB to all Cocos locations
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

    render_animation_previews(arm_obj)
    print('DONE_6_ANIMATIONS:', [a.name for a in bpy.data.actions])

if __name__ == '__main__':
    main()
