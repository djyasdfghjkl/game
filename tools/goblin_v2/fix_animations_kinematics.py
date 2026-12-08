import bpy
import math
import os
from mathutils import Vector, Euler, Matrix, Quaternion

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_v2'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'
RES_MODELS_DIR = '/Users/mac/Documents/code/game3/assets/resources/models'

def world_rot_to_bone_quat(arm_obj, bone_name, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    """
    Convert a desired rotation in Character World Space into bone-local quaternion.
    Character World Space (Blender):
      Forward = -Y, Up = +Z, Character Left = +X, Character Right = -X
      rx_deg (+X): Pitch forward (head/torso lean forward; knee bends backward; thigh swings backward)
                   (-X): Pitch backward (torso leans back; thigh swings forward; arm raises forward)
      ry_deg (+Y): Roll (tilt toward character's right -X)
      rz_deg (+Z): Yaw (turn left CCW viewed from top; -Z turns right CW)
    """
    bone = arm_obj.data.bones[bone_name]
    M = bone.matrix_local.to_3x3()
    R_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_matrix()
    R_local = M.transposed() @ R_world @ M
    return R_local.to_quaternion()

def world_loc_to_bone_loc(arm_obj, bone_name, wx=0.0, wy=0.0, wz=0.0):
    """Convert a desired world-space translation delta into bone-local translation."""
    bone = arm_obj.data.bones[bone_name]
    M = bone.matrix_local.to_3x3()
    return M.transposed() @ Vector((wx, wy, wz))

def create_biomechanical_animations(arm_obj):
    scene = bpy.context.scene
    scene.render.fps = 30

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
        b.rotation_mode = 'QUATERNION'

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    def set_wrot(name, rx=0.0, ry=0.0, rz=0.0):
        if name in pb:
            pb[name].rotation_quaternion = world_rot_to_bone_quat(arm_obj, name, rx, ry, rz)

    def set_wloc(name, wx=0.0, wy=0.0, wz=0.0):
        if name in pb:
            pb[name].location = world_loc_to_bone_loc(arm_obj, name, wx, wy, wz)

    def key_all(frame):
        for b in pb:
            b.keyframe_insert(data_path='location', frame=frame)
            b.keyframe_insert(data_path='rotation_quaternion', frame=frame)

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
    # BASE STABLE COMBAT STANCE (Feet planted flat on Z=0, upright balanced CoM)
    # ---------------------------------------------------------
    def set_stable_stance(breath=0.0, head_yaw=0.0, head_pitch=0.0, ear_dip=0.0):
        reset_pose()
        # Slight athletic knee bend (~10 deg), pelvis lowered just enough (~0.008m) so feet stay grounded
        pelvis_z = -0.008 + 0.008 * breath
        set_wloc('Pelvis', 0.0, 0.0, pelvis_z)
        set_wrot('Pelvis', 2.0, 0.0, 0.0)
        set_wrot('Spine', 4.0 - 3.0 * breath, 0.0, 0.0)
        set_wrot('Neck', -2.0 + 1.5 * breath, 0.0, 0.0)
        set_wrot('Head', -2.0 + 1.5 * breath + head_pitch, 0.0, head_yaw)
        # Subtle ear follow-through (roll slightly down/up)
        set_wrot('Ear_L', 0.0, 4.0 * ear_dip, 0.0)
        set_wrot('Ear_R', 0.0, -4.0 * ear_dip, 0.0)
        # Grounded legs: thigh slightly forward (-8), knee bends back (+14), ankle compensates (-6) so sole is flat
        knee = 14.0 - 4.0 * breath
        thigh = -knee * 0.55
        foot = -(thigh + knee)
        set_wrot('Thigh_L', thigh, 0.0, 0.0)
        set_wrot('Shin_L', knee, 0.0, 0.0)
        set_wrot('Foot_L', foot, 0.0, 0.0)
        set_wrot('Thigh_R', thigh, 0.0, 0.0)
        set_wrot('Shin_R', knee, 0.0, 0.0)
        set_wrot('Foot_R', foot, 0.0, 0.0)
        # Natural relaxed combat arms
        set_wrot('UpperArm_L', -4.0 - 2.0 * breath, 0.0, 0.0)
        set_wrot('ForeArm_L', -12.0, 0.0, 0.0)
        set_wrot('UpperArm_R', -6.0 - 3.0 * breath, 0.0, 0.0)
        set_wrot('ForeArm_R', -10.0 + 2.0 * breath, 0.0, 0.0)
        set_wrot('Weapon_R', 2.0 * breath, 0.0, 0.0)

    # ---------------------------------------------------------
    # 1. IDLE (1..60, seamless loop: rock-solid stance, gentle breathing & alert head glance)
    # ---------------------------------------------------------
    def kf_idle():
        set_stable_stance(breath=0.0, head_yaw=0.0, ear_dip=0.0); key_all(1)
        set_stable_stance(breath=1.0, head_yaw=7.0, head_pitch=-2.0, ear_dip=-0.8); key_all(16)
        set_stable_stance(breath=0.1, head_yaw=4.0, head_pitch=0.0, ear_dip=0.6); key_all(31)
        set_stable_stance(breath=0.9, head_yaw=-8.0, head_pitch=-1.5, ear_dip=-0.6); key_all(46)
        set_stable_stance(breath=0.0, head_yaw=0.0, ear_dip=0.0); key_all(60)

    # ---------------------------------------------------------
    # 2. WALK (1..32, seamless bipedal gait: straight torso, alternating legs, opposite arms, grounded feet)
    # ---------------------------------------------------------
    def kf_walk():
        def contact(side):
            # side=+1: Right leg forward, Left leg back; side=-1: Left leg forward, Right leg back
            reset_pose()
            # Pelvis drops slightly at contact, gentle yaw toward forward leg (NO sideways roll!)
            set_wloc('Pelvis', 0.0, 0.0, -0.022)
            set_wrot('Pelvis', 4.0, 0.0, 6.0 * side)
            # Spine counter-rotates slightly around vertical Z so shoulders stay balanced
            set_wrot('Spine', 5.0, 0.0, -8.0 * side)
            set_wrot('Head', -7.0, 0.0, 2.0 * side)
            set_wrot('Ear_L', 0.0, 3.0, 0.0)
            set_wrot('Ear_R', 0.0, -3.0, 0.0)
            if side > 0:
                # R forward heel-strike, L back push-off
                set_wrot('Thigh_R', -24.0, 0.0, 0.0); set_wrot('Shin_R', 8.0, 0.0, 0.0);  set_wrot('Foot_R', 12.0, 0.0, 0.0)
                set_wrot('Thigh_L', 20.0, 0.0, 0.0);  set_wrot('Shin_L', 14.0, 0.0, 0.0); set_wrot('Foot_L', -16.0, 0.0, 0.0)
                # Opposite arms: L arm forward (-X), R arm back (+X)
                set_wrot('UpperArm_L', -18.0, 0.0, 0.0); set_wrot('ForeArm_L', -16.0, 0.0, 0.0)
                set_wrot('UpperArm_R', 14.0, 0.0, 0.0);  set_wrot('ForeArm_R', -10.0, 0.0, 0.0)
            else:
                set_wrot('Thigh_L', -24.0, 0.0, 0.0); set_wrot('Shin_L', 8.0, 0.0, 0.0);  set_wrot('Foot_L', 12.0, 0.0, 0.0)
                set_wrot('Thigh_R', 20.0, 0.0, 0.0);  set_wrot('Shin_R', 14.0, 0.0, 0.0); set_wrot('Foot_R', -16.0, 0.0, 0.0)
                set_wrot('UpperArm_R', -18.0, 0.0, 0.0); set_wrot('ForeArm_R', -16.0, 0.0, 0.0)
                set_wrot('UpperArm_L', 14.0, 0.0, 0.0);  set_wrot('ForeArm_L', -10.0, 0.0, 0.0)

        def passing(side):
            # side=+1: Right leg planted straight under body, Left leg lifts & swings forward
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.006)
            set_wrot('Pelvis', 3.0, 0.0, 0.0)
            set_wrot('Spine', 4.0, 0.0, 0.0)
            set_wrot('Head', -5.0, 0.0, 0.0)
            set_wrot('Ear_L', 0.0, -3.0, 0.0)
            set_wrot('Ear_R', 0.0, 3.0, 0.0)
            if side > 0:
                set_wrot('Thigh_R', -3.0, 0.0, 0.0);  set_wrot('Shin_R', 6.0, 0.0, 0.0);  set_wrot('Foot_R', -3.0, 0.0, 0.0)
                set_wrot('Thigh_L', -12.0, 0.0, 0.0); set_wrot('Shin_L', 38.0, 0.0, 0.0); set_wrot('Foot_L', -10.0, 0.0, 0.0)
            else:
                set_wrot('Thigh_L', -3.0, 0.0, 0.0);  set_wrot('Shin_L', 6.0, 0.0, 0.0);  set_wrot('Foot_L', -3.0, 0.0, 0.0)
                set_wrot('Thigh_R', -12.0, 0.0, 0.0); set_wrot('Shin_R', 38.0, 0.0, 0.0); set_wrot('Foot_R', -10.0, 0.0, 0.0)
            set_wrot('UpperArm_L', -2.0, 0.0, 0.0); set_wrot('ForeArm_L', -14.0, 0.0, 0.0)
            set_wrot('UpperArm_R', -2.0, 0.0, 0.0); set_wrot('ForeArm_R', -14.0, 0.0, 0.0)

        contact(1);  key_all(1)
        passing(1);  key_all(9)
        contact(-1); key_all(17)
        passing(-1); key_all(25)
        contact(1);  key_all(32)

    # ---------------------------------------------------------
    # 3. RUN (1..20, seamless energetic forward-leaning goblin charge)
    # ---------------------------------------------------------
    def kf_run():
        def stride(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, -0.032)
            set_wrot('Pelvis', 12.0, 0.0, 10.0 * side)
            set_wrot('Spine', 14.0, 0.0, -12.0 * side)
            set_wrot('Head', -20.0, 0.0, 2.0 * side)
            set_wrot('Ear_L', 0.0, 6.0, -10.0)
            set_wrot('Ear_R', 0.0, -6.0, 10.0)
            if side > 0:
                set_wrot('Thigh_R', -38.0, 0.0, 0.0); set_wrot('Shin_R', 16.0, 0.0, 0.0); set_wrot('Foot_R', 14.0, 0.0, 0.0)
                set_wrot('Thigh_L', 30.0, 0.0, 0.0);  set_wrot('Shin_L', 36.0, 0.0, 0.0); set_wrot('Foot_L', -24.0, 0.0, 0.0)
                set_wrot('UpperArm_L', -34.0, 0.0, 0.0); set_wrot('ForeArm_L', -32.0, 0.0, 0.0)
                set_wrot('UpperArm_R', 26.0, 0.0, 0.0);  set_wrot('ForeArm_R', -24.0, 0.0, 0.0)
            else:
                set_wrot('Thigh_L', -38.0, 0.0, 0.0); set_wrot('Shin_L', 16.0, 0.0, 0.0); set_wrot('Foot_L', 14.0, 0.0, 0.0)
                set_wrot('Thigh_R', 30.0, 0.0, 0.0);  set_wrot('Shin_R', 36.0, 0.0, 0.0); set_wrot('Foot_R', -24.0, 0.0, 0.0)
                set_wrot('UpperArm_R', -34.0, 0.0, 0.0); set_wrot('ForeArm_R', -32.0, 0.0, 0.0)
                set_wrot('UpperArm_L', 26.0, 0.0, 0.0);  set_wrot('ForeArm_L', -24.0, 0.0, 0.0)

        def flight(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.015)
            set_wrot('Pelvis', 10.0, 0.0, 0.0)
            set_wrot('Spine', 12.0, 0.0, 0.0)
            set_wrot('Head', -18.0, 0.0, 0.0)
            set_wrot('Ear_L', 0.0, -4.0, -8.0)
            set_wrot('Ear_R', 0.0, 4.0, 8.0)
            if side > 0:
                set_wrot('Thigh_R', -10.0, 0.0, 0.0); set_wrot('Shin_R', 16.0, 0.0, 0.0)
                set_wrot('Thigh_L', -18.0, 0.0, 0.0); set_wrot('Shin_L', 52.0, 0.0, 0.0)
            else:
                set_wrot('Thigh_L', -10.0, 0.0, 0.0); set_wrot('Shin_L', 16.0, 0.0, 0.0)
                set_wrot('Thigh_R', -18.0, 0.0, 0.0); set_wrot('Shin_R', 52.0, 0.0, 0.0)
            set_wrot('UpperArm_L', -6.0, 0.0, 0.0); set_wrot('ForeArm_L', -34.0, 0.0, 0.0)
            set_wrot('UpperArm_R', -6.0, 0.0, 0.0); set_wrot('ForeArm_R', -28.0, 0.0, 0.0)

        stride(1);  key_all(1)
        flight(1);  key_all(6)
        stride(-1); key_all(11)
        flight(-1); key_all(16)
        stride(1);  key_all(20)

    # ---------------------------------------------------------
    # 4. ATTACK (1..36, grounded melee cleaver chop: coiled wind-up -> forward lunge slash -> follow-through -> recover)
    # ---------------------------------------------------------
    def kf_attack():
        # Frame 1: Stable combat stance
        set_stable_stance(); key_all(1)

        # Frame 11: Anticipation / Wind-up (hips & shoulders coil right -Z, cleaver raised overhead -X, feet firmly planted!)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.02, -0.025)
        set_wrot('Pelvis', 4.0, 0.0, -18.0)
        set_wrot('Spine', -6.0, 0.0, -22.0)
        set_wrot('Head', 4.0, 0.0, 34.0)   # Eyes stay locked forward on target!
        set_wrot('Ear_L', 0.0, -6.0, -10.0)
        set_wrot('Ear_R', 0.0, 6.0, 10.0)
        # Planted athletic legs
        set_wrot('Thigh_L', -16.0, 0.0, 0.0); set_wrot('Shin_L', 28.0, 0.0, 0.0); set_wrot('Foot_L', -12.0, 0.0, 0.0)
        set_wrot('Thigh_R', -10.0, 0.0, 0.0); set_wrot('Shin_R', 22.0, 0.0, 0.0); set_wrot('Foot_R', -12.0, 0.0, 0.0)
        # Right arm raises cleaver high & back
        set_wrot('UpperArm_R', -105.0, 0.0, -16.0)
        set_wrot('ForeArm_R', -28.0, 0.0, 0.0)
        set_wrot('Weapon_R', -16.0, 0.0, 0.0)
        # Left arm balances forward
        set_wrot('UpperArm_L', -24.0, 0.0, 12.0)
        set_wrot('ForeArm_L', -22.0, 0.0, 0.0)
        key_all(11)

        # Frame 17: EXPLOSIVE SLASH IMPACT (weight shifts forward -Y, hips & spine whip left +Z, cleaver chops down-forward)
        reset_pose()
        set_wloc('Pelvis', 0.0, -0.055, -0.038)
        set_wrot('Pelvis', 10.0, 0.0, 20.0)
        set_wrot('Spine', 18.0, 0.0, 26.0)
        set_wrot('Head', -20.0, 0.0, -38.0)  # Head stays focused forward on target
        set_wrot('Ear_L', 0.0, 8.0, 8.0)
        set_wrot('Ear_R', 0.0, -8.0, -8.0)
        # Lunge stance: Left leg braced forward, Right leg pushing off
        set_wrot('Thigh_L', -26.0, 0.0, 0.0); set_wrot('Shin_L', 34.0, 0.0, 0.0); set_wrot('Foot_L', -8.0, 0.0, 0.0)
        set_wrot('Thigh_R', 12.0, 0.0, 0.0);  set_wrot('Shin_R', 18.0, 0.0, 0.0); set_wrot('Foot_R', -20.0, 0.0, 0.0)
        # Right arm slashes down & across
        set_wrot('UpperArm_R', 32.0, 0.0, 28.0)
        set_wrot('ForeArm_R', 10.0, 0.0, 0.0)
        set_wrot('Weapon_R', 28.0, 0.0, 0.0)
        # Left arm pulls back for counter-torque
        set_wrot('UpperArm_L', 28.0, 0.0, -14.0)
        set_wrot('ForeArm_L', -16.0, 0.0, 0.0)
        key_all(17)

        # Frame 23: Follow-through settle
        reset_pose()
        set_wloc('Pelvis', 0.0, -0.045, -0.042)
        set_wrot('Pelvis', 8.0, 0.0, 16.0)
        set_wrot('Spine', 14.0, 0.0, 20.0)
        set_wrot('Head', -16.0, 0.0, -30.0)
        set_wrot('Ear_L', 0.0, 6.0, 0.0)
        set_wrot('Ear_R', 0.0, -6.0, 0.0)
        set_wrot('Thigh_L', -22.0, 0.0, 0.0); set_wrot('Shin_L', 30.0, 0.0, 0.0); set_wrot('Foot_L', -8.0, 0.0, 0.0)
        set_wrot('Thigh_R', 8.0, 0.0, 0.0);   set_wrot('Shin_R', 18.0, 0.0, 0.0); set_wrot('Foot_R', -18.0, 0.0, 0.0)
        set_wrot('UpperArm_R', 38.0, 0.0, 32.0)
        set_wrot('ForeArm_R', 6.0, 0.0, 0.0)
        set_wrot('Weapon_R', 32.0, 0.0, 0.0)
        set_wrot('UpperArm_L', 22.0, 0.0, -10.0)
        key_all(23)

        # Frame 36: Smooth recovery to stable combat stance
        set_stable_stance(); key_all(36)

    # ---------------------------------------------------------
    # 5. HIT (1..22, controlled recoil backward + recovery, feet stay grounded)
    # ---------------------------------------------------------
    def kf_hit():
        set_stable_stance(); key_all(1)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.05, -0.025)
        set_wrot('Pelvis', -10.0, 0.0, 8.0)
        set_wrot('Spine', -18.0, 0.0, 10.0)
        set_wrot('Head', -16.0, 0.0, -12.0)
        set_wrot('Ear_L', 0.0, 14.0, 0.0)
        set_wrot('Ear_R', 0.0, -14.0, 0.0)
        set_wrot('Thigh_L', -14.0, 0.0, 0.0); set_wrot('Shin_L', 24.0, 0.0, 0.0); set_wrot('Foot_L', -10.0, 0.0, 0.0)
        set_wrot('Thigh_R', -10.0, 0.0, 0.0); set_wrot('Shin_R', 20.0, 0.0, 0.0); set_wrot('Foot_R', -10.0, 0.0, 0.0)
        set_wrot('UpperArm_L', -24.0, -14.0, 0.0); set_wrot('ForeArm_L', -20.0, 0.0, 0.0)
        set_wrot('UpperArm_R', -20.0, 14.0, 0.0);  set_wrot('ForeArm_R', -18.0, 0.0, 0.0)
        key_all(6)
        set_stable_stance(breath=0.3, head_pitch=4.0, ear_dip=1.0); key_all(14)
        set_stable_stance(); key_all(22)

    # ---------------------------------------------------------
    # 6. DEATH (1..42, stagger -> knees buckle -> fall onto back cleanly on ground)
    # ---------------------------------------------------------
    def kf_death():
        set_stable_stance(); key_all(1)
        # Frame 10: Stagger back
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.06, -0.04)
        set_wrot('Pelvis', -14.0, 0.0, 8.0)
        set_wrot('Spine', -20.0, 0.0, 8.0)
        set_wrot('Head', -18.0, 0.0, -10.0)
        set_wrot('Ear_L', 0.0, 18.0, 0.0)
        set_wrot('Ear_R', 0.0, -18.0, 0.0)
        set_wrot('Thigh_L', -18.0, 0.0, 0.0); set_wrot('Shin_L', 34.0, 0.0, 0.0); set_wrot('Foot_L', -16.0, 0.0, 0.0)
        set_wrot('Thigh_R', -14.0, 0.0, 0.0); set_wrot('Shin_R', 30.0, 0.0, 0.0); set_wrot('Foot_R', -16.0, 0.0, 0.0)
        set_wrot('UpperArm_L', -30.0, -22.0, 0.0)
        set_wrot('UpperArm_R', -26.0, 22.0, 0.0)
        key_all(10)
        # Frame 24: Tipping backward
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.20, -0.18)
        set_wrot('Pelvis', -52.0, 0.0, 10.0)
        set_wrot('Spine', -14.0, 0.0, 4.0)
        set_wrot('Head', -10.0, 0.0, -8.0)
        set_wrot('Ear_L', 0.0, 22.0, 0.0)
        set_wrot('Ear_R', 0.0, -22.0, 0.0)
        set_wrot('Thigh_L', 14.0, 0.0, 0.0); set_wrot('Shin_L', 40.0, 0.0, 0.0)
        set_wrot('Thigh_R', 18.0, 0.0, 0.0); set_wrot('Shin_R', 34.0, 0.0, 0.0)
        set_wrot('UpperArm_L', -20.0, -40.0, 0.0)
        set_wrot('UpperArm_R', -16.0, 40.0, 0.0)
        key_all(24)
        # Frame 36 & 42: Lying flat on back on ground
        for f, settle in ((36, 0.0), (42, 1.0)):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.34, -0.29 - 0.01 * settle)
            set_wrot('Pelvis', -84.0 - 2.0 * settle, 0.0, 10.0)
            set_wrot('Spine', 4.0, 0.0, 0.0)
            set_wrot('Head', 14.0 + 4.0 * settle, 0.0, 12.0)
            set_wrot('Ear_L', 0.0, 26.0, 0.0)
            set_wrot('Ear_R', 0.0, -26.0, 0.0)
            set_wrot('Thigh_L', 4.0, 0.0, 12.0);  set_wrot('Shin_L', 12.0, 0.0, 0.0)
            set_wrot('Thigh_R', 8.0, 0.0, -12.0); set_wrot('Shin_R', 10.0, 0.0, 0.0)
            set_wrot('UpperArm_L', -10.0, -52.0, 0.0)
            set_wrot('UpperArm_R', -10.0, 52.0, 0.0)
            set_wrot('Weapon_R', 20.0, 0.0, 0.0)
            key_all(f)

    build_action('Idle', 60, kf_idle)
    build_action('Walk', 32, kf_walk)
    build_action('Run', 20, kf_run)
    build_action('Attack', 36, kf_attack)
    build_action('Hit', 22, kf_hit)
    build_action('Death', 42, kf_death)

    bpy.ops.object.mode_set(mode='OBJECT')

def render_3angle_checks(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 480
    scene.render.resolution_y = 480

    world = bpy.data.worlds.new('CheckWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.9

    temp_objs = []
    ld = bpy.data.lights.new('C_Key', type='AREA')
    ld.energy = 260; ld.size = 1.8
    lo = bpy.data.objects.new('C_Key', ld)
    lo.location = (2.2, -2.5, 2.5)
    lo.rotation_euler = (math.radians(52), 0, math.radians(42))
    scene.collection.objects.link(lo)
    temp_objs.append(lo)

    cam_d = bpy.data.cameras.new('C_Cam')
    cam_d.lens = 50
    cam = bpy.data.objects.new('C_Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp_objs.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, 0.0, 0.58))
    angles = {
        'front': Vector((0.0, -2.55, 0.70)),
        'side':  Vector((-2.55, 0.0, 0.70)),
        '45':    Vector((1.65, -2.05, 0.78)),
    }

    checks = [
        ('Idle',   16, 'front', 'chk_idle_front.png'),
        ('Walk',   1,  'side',  'chk_walk_side.png'),
        ('Walk',   1,  '45',    'chk_walk_45.png'),
        ('Attack', 11, '45',    'chk_attack_windup_45.png'),
        ('Attack', 17, '45',    'chk_attack_strike_45.png'),
        ('Attack', 17, 'side',  'chk_attack_strike_side.png'),
    ]
    for act_name, frame, ang, fname in checks:
        cam.location = angles[ang]
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        arm_obj.animation_data.action = bpy.data.actions[act_name]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = False
    for o in temp_objs:
        bpy.data.objects.remove(o, do_unlink=True)

def main():
    rigged_blend = os.path.join(OUT_DIR, 'goblin_warrior_v2_rigged.blend')
    bpy.ops.wm.open_mainfile(filepath=rigged_blend)

    arm_obj = bpy.data.objects['Goblin_Rig']
    create_biomechanical_animations(arm_obj)
    bpy.ops.wm.save_as_mainfile(filepath=rigged_blend)

    # Export GLB to all Cocos locations
    for path in (
        os.path.join(OUT_DIR, 'goblin_warrior_v2_animated.glb'),
        os.path.join(MODELS_DIR, 'goblin_melee.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_melee.glb'),
    ):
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

    render_3angle_checks(arm_obj)
    print('FIXED_ALL_6_ANIMATIONS:', [a.name for a in bpy.data.actions])

if __name__ == '__main__':
    main()
