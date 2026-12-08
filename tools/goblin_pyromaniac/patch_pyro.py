with open('/Users/mac/Documents/code/game3/tools/goblin_pyromaniac/build_pyromaniac.py', 'r') as f:
    src = f.read()

# 1. Replace build_face_goggles_and_clothes to return (obj, bone_name) tuples, fix grin/cracks, remove chest blobs, remove floating wrist wraps
old_fn_start = src.index('def build_face_goggles_and_clothes(col, mats):')
old_fn_end = src.index('def build_bomb_mesh(')

new_fn = '''def build_face_goggles_and_clothes(col, mats):
    """Build manic grinning mouth with fangs, crooked cracked goggles, belt, rags, wrist wraps.
    Returns list of (obj, rigid_bone_name) so every accessory stays 100% attached with zero detachment."""
    parts = []

    # 1. Wide manic grinning mouth cavity + irregular sharp fangs (prominently visible)
    bm_m = bmesh.new()
    add_sphere(bm_m, (0.0, -0.308, 0.848), (0.078, 0.024, 0.032), rot=(math.radians(8), 0, 0), segs=12, rings=8)
    parts.append((make_mesh_obj('Pyro_Mouth', bm_m, mats['mouth_dark'], col), 'Head'))

    bm_t = bmesh.new()
    fang_xs = [-0.052, -0.032, -0.012, 0.012, 0.032, 0.052]
    for idx, fx in enumerate(fang_xs):
        h = 0.026 if idx in (0, 5) else (0.020 if idx % 2 == 0 else 0.014)
        y_off = -0.326 + abs(fx) * 0.32
        add_cylinder(bm_t, (fx, y_off, 0.866), (fx * 1.02, y_off - 0.005, 0.866 - h), 0.008, 0.002, segs=6)
        if idx in (1, 3, 4):
            add_cylinder(bm_t, (fx, y_off + 0.003, 0.828), (fx, y_off - 0.003, 0.846), 0.007, 0.002, segs=6)
    parts.append((make_mesh_obj('Pyro_Teeth', bm_t, mats['teeth'], col), 'Head'))

    # 2. Crooked homemade windproof goggles (tilted askew, one lens cracked)
    goggle_tilt = math.radians(14.0)
    goggle_center = Vector((0.0, -0.298, 0.938))
    tilt_mat = Matrix.Translation(goggle_center) @ Euler((math.radians(8), goggle_tilt, 0), 'XYZ').to_matrix().to_4x4()

    # Leather strap wrapping tightly around head
    bm_strap = bmesh.new()
    strap_pts = 18
    for i in range(strap_pts):
        a0 = (i / strap_pts) * math.tau
        a1 = ((i + 1) / strap_pts) * math.tau
        p0 = Vector((math.sin(a0) * 0.128, -0.18 + math.cos(a0) * 0.136, 0.922 + math.sin(a0) * 0.016))
        p1 = Vector((math.sin(a1) * 0.128, -0.18 + math.cos(a1) * 0.136, 0.922 + math.sin(a1) * 0.016))
        add_cylinder(bm_strap, p0, p1, 0.014, 0.014, segs=6)
    parts.append((make_mesh_obj('Pyro_GoggleStrap', bm_strap, mats['leather'], col), 'Head'))

    bm_rim = bmesh.new()
    bm_lens = bmesh.new()
    bm_crack = bmesh.new()

    lens_specs = [
        (-0.052, 0.044, False),  # Right eye: intact
        ( 0.052, 0.048, True),   # Left eye: CRACKED lens
    ]
    for lx, rad, is_cracked in lens_specs:
        p_back = tilt_mat @ Vector((lx, 0.022, 0.0))
        p_front = tilt_mat @ Vector((lx, -0.022, 0.0))
        add_cylinder(bm_rim, p_back, p_front, rad + 0.008, rad + 0.006, segs=16)
        l_pos = tilt_mat @ Vector((lx, -0.016, 0.0))
        add_sphere(bm_lens, l_pos, (rad * 0.92, 0.014, rad * 0.92), rot=(math.radians(8), goggle_tilt, 0), segs=14, rings=8)

        if is_cracked:
            hub = Vector((lx + 0.006, -0.032, 0.004))
            branches = [
                Vector((lx - 0.034, -0.027, 0.024)),
                Vector((lx + 0.036, -0.027, 0.016)),
                Vector((lx - 0.024, -0.027, -0.030)),
                Vector((lx + 0.022, -0.027, -0.032)),
                Vector((lx + 0.002, -0.028, 0.036)),
            ]
            for bp in branches:
                add_cylinder(bm_crack, tilt_mat @ hub, tilt_mat @ bp, 0.0032, 0.0016, segs=5)

    add_cylinder(bm_rim, tilt_mat @ Vector((-0.018, -0.005, 0.004)), tilt_mat @ Vector((0.018, -0.005, 0.004)), 0.009, 0.009, segs=6)

    parts.append((make_mesh_obj('Pyro_GoggleFrame', bm_rim, mats['goggle_metal'], col), 'Head'))
    parts.append((make_mesh_obj('Pyro_GoggleLens', bm_lens, mats['goggle_lens'], col), 'Head'))
    parts.append((make_mesh_obj('Pyro_GoggleCrack', bm_crack, mats['goggle_crack'], col), 'Head'))

    # 3. Worn utility belt (weighted to Pelvis)
    bm_belt = bmesh.new()
    belt_pts = 16
    for i in range(belt_pts):
        a0 = (i / belt_pts) * math.tau
        a1 = ((i + 1) / belt_pts) * math.tau
        p0 = Vector((math.sin(a0) * 0.108, 0.015 + math.cos(a0) * 0.088, 0.455))
        p1 = Vector((math.sin(a1) * 0.108, 0.015 + math.cos(a1) * 0.088, 0.455))
        add_cylinder(bm_belt, p0, p1, 0.020, 0.020, segs=6)
    parts.append((make_mesh_obj('Pyro_Belt', bm_belt, mats['leather'], col), 'Pelvis'))

    # Chest harness straps (weighted to Spine2)
    bm_harness = bmesh.new()
    for s in (-1, 1):
        add_cylinder(bm_harness, (s * 0.085, 0.06, 0.72), (s * 0.085, -0.10, 0.72), 0.014, 0.014, segs=6)
        add_cylinder(bm_harness, (s * 0.085, -0.10, 0.72), (s * 0.075, -0.07, 0.49), 0.014, 0.014, segs=6)
    parts.append((make_mesh_obj('Pyro_Harness', bm_harness, mats['leather'], col), 'Spine2'))

    # Belt buckle
    bm_bk = bmesh.new()
    add_box(bm_bk, (0.0, -0.078, 0.455), (0.028, 0.012, 0.024))
    parts.append((make_mesh_obj('Pyro_Buckle', bm_bk, mats['brass'], col), 'Pelvis'))

    # 4. Tattered loincloth / rags (weighted to Pelvis)
    bm_rag = bmesh.new()
    add_box(bm_rag, (0.0, -0.065, 0.37), (0.070, 0.016, 0.095), rot=(math.radians(8), 0, 0))
    add_box(bm_rag, (0.0, 0.092, 0.37), (0.075, 0.016, 0.090), rot=(math.radians(-8), 0, 0))
    add_box(bm_rag, (-0.085, 0.01, 0.39), (0.018, 0.052, 0.065), rot=(0, math.radians(-10), 0))
    add_box(bm_rag, (0.085, 0.01, 0.39), (0.018, 0.052, 0.065), rot=(0, math.radians(10), 0))
    parts.append((make_mesh_obj('Pyro_Rags', bm_rag, mats['cloth'], col), 'Pelvis'))

    return parts


'''

src = src[:old_fn_start] + new_fn + src[old_fn_end:]

# 2. Update build_rig_and_bind to bind body with ARMATURE_AUTO and rigid-weight each accessory cleanly, then join
old_bind = '''def build_rig_and_bind(char_mesh, tank_obj, torch_obj, held_bomb, belt_bombs):'''
new_bind = '''def build_rig_and_bind(body_mesh, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs):'''
src = src.replace(old_bind, new_bind)

old_auto = '''    # Bind character mesh with automatic weights
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')'''

new_auto = '''    # Bind organic body mesh with automatic weights
    bpy.ops.object.select_all(action='DESELECT')
    body_mesh.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    # Rigid-weight each accessory part to its exact bone (100% weight, zero floating!)
    for obj, bone_name in rigid_parts:
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm_obj
        obj.parent = arm_obj'''

src = src.replace(old_auto, new_auto)

# 3. Update Throw animation so Pelvis stays upright/grounded during windup & release, and scale BombHandSocket to 0 after release
old_key = '''        if pb.name in ('Pelvis', 'Root', 'BombHandSocket'):
            pb.keyframe_insert(data_path='location', frame=frame)'''
new_key = '''        if pb.name in ('Pelvis', 'Root', 'BombHandSocket'):
            pb.keyframe_insert(data_path='location', frame=frame)
        if pb.name == 'BombHandSocket':
            pb.keyframe_insert(data_path='scale', frame=frame)'''
src = src.replace(old_key, new_key)

old_reset = '''        pb.location = (0.0, 0.0, 0.0)'''
new_reset = '''        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)'''
src = src.replace(old_reset, new_reset)

old_throw_poses = '''    # Start crouched
    pose_throw(1,  -0.02, (4, 0, 0),   (10, 0, 0),   (10, 0, 0),   (-10, 0, 0),   (-8, 0, 0),  (14, 0, 0), (-8, 0, 0),  (14, 0, 0), (-18, 0, -10), (-35, 0, 0), (10, 0, 8),   (-25, 0, 0))
    # Frame 10: Right hand reaches right down to waist belt to grab bomb
    pose_throw(10, -0.05, (8, 0, -14), (14, 0, -12), (12, 0, -10), (-14, 0, 12),  (-14, 0, 0), (24, 0, 0), (-16, 0, 0), (26, 0, 0), (-26, 0, -18), (-42, 0, 0), (32, 18, -28),(-78, 0, 0))
    # Frame 18: Lift bomb high & twist back, maniacal laugh (head tilted back)
    pose_throw(18, -0.03, (2, 0, -24), (-4, 0, -20), (-8, 0, -22), (-32, 8, 16),  (-10, 0, 0), (16, 0, 0), (-18, 0, 0), (28, 0, 0), (-45, 0, -24), (-30, 0, 0), (-125, -20, 28), (-40, 0, 0), (-8, 0, -6))
    # Frame 23: Peak windup before snap
    pose_throw(23, -0.04, (4, 0, -28), (-6, 0, -24), (-10, 0, -26),(-36, -6, 18), (-14, 0, 0), (22, 0, 0), (-22, 0, 0), (34, 0, 0), (-52, 0, -28), (-24, 0, 0), (-142, -24, 34), (-32, 0, 0), (-10, 0, -8))
    # Frame 30: RELEASE! Weight shifts forward, torso snaps, right arm whips forward
    pose_throw(30, -0.03, (14, 0, 24), (22, 0, 22),  (20, 0, 24),  (-18, 0, -18), (-24, 0, 0), (30, 0, 0), (16, 0, 0),  (12, 0, 0), (28, 0, -20),  (-25, 0, 0), (-36, 14, -10),  (-12, 0, 0), (12, 0, 10))
    # Frame 34: Follow-through crouch before smug hop
    pose_throw(34, -0.08, (12, 0, 10), (16, 0, 8),   (14, 0, 8),   (-22, 0, -6),  (-28, 0, 0), (48, 0, 0), (-28, 0, 0), (48, 0, 0), (-10, 0, -18), (-42, 0, 0), (16, 0, 16),     (-32, 0, 0), (8, 0, 4))
    # Frame 39: SMUG CELEBRATORY HOP! Both feet off ground, arms & torch raised in manic glee!
    pose_throw(39,  0.16, (-6, 0, 0),  (-4, 0, 0),   (-8, 0, 0),   (-34, 10, 0),  (18, 0, -8), (38, 0, 0), (18, 0, 8),  (38, 0, 0), (-115, 0, -26),(-22, 0, 0), (-110, 0, 26),   (-24, 0, 0), (-12, 0, 0))
    # Frame 45: Grounded landing absorption
    pose_throw(45, -0.06, (8, 0, 0),   (14, 0, 0),   (12, 0, 0),   (-16, -6, 0),  (-22, 0, 0), (38, 0, 0), (-22, 0, 0), (38, 0, 0), (-32, 0, -16), (-42, 0, 0), (-24, 0, 16),    (-38, 0, 0), (10, 0, 0))
    # Frame 52: Recover hunched Idle balance
    pose_throw(52,  0.00, (0, 0, 0),   (8, 0, 0),    (10, 0, 0),   (-10, 0, 0),   (0, 0, 0),   (0, 0, 0),  (0, 0, 0),   (0, 0, 0),  (-18, 0, -10), (-35, 0, 0), (-10, 0, 12),    (-28, 0, 0))'''

new_throw_poses = '''    # Start crouched (bomb hidden in hand until grabbed at frame 10)
    pose_throw(1,  -0.02, (2, 0, 0),   (10, 0, 0),   (10, 0, 0),   (-10, 0, 0),   (-6, 0, 0),  (12, 0, 0), (-6, 0, 0),  (12, 0, 0), (-18, 0, -10), (-35, 0, 0), (10, 0, 8),   (-25, 0, 0))
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=1)
    # Frame 10: Right hand reaches to waist belt and grabs bomb!
    pose_throw(10, -0.05, (4, 0, -10), (12, 0, -10), (10, 0, -8),  (-12, 0, 10),  (-12, 0, 0), (22, 0, 0), (-14, 0, 0), (24, 0, 0), (-24, 0, -16), (-40, 0, 0), (28, 14, -24),(-72, 0, 0))
    pb['BombHandSocket'].scale = (1.0, 1.0, 1.0); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=10)
    # Frame 18: Lift bomb high & twist back, maniacal laugh
    pose_throw(18, -0.03, (0, 0, -18), (-4, 0, -18), (-6, 0, -18), (-26, 6, 14),  (-8, 0, 0),  (14, 0, 0), (-14, 0, 0), (24, 0, 0), (-42, 0, -22), (-30, 0, 0), (-118, -18, 26), (-36, 0, 0), (-6, 0, -6))
    # Frame 23: Peak windup before snap
    pose_throw(23, -0.04, (2, 0, -22), (-6, 0, -20), (-8, 0, -22), (-30, -5, 16), (-12, 0, 0), (20, 0, 0), (-18, 0, 0), (28, 0, 0), (-48, 0, -24), (-24, 0, 0), (-132, -22, 30), (-28, 0, 0), (-8, 0, -8))
    # Frame 30: RELEASE! Weight shifts forward, torso snaps, right arm whips forward
    pose_throw(30, -0.03, (8, 0, 18),  (16, 0, 18),  (14, 0, 18),  (-14, 0, -14), (-18, 0, 0), (24, 0, 0), (12, 0, 0),  (10, 0, 0), (20, 0, -18),  (-25, 0, 0), (-42, 12, -10),  (-12, 0, 0), (8, 0, 8))
    # Frame 31: Bomb leaves hand!
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=31)
    # Frame 34: Follow-through crouch before smug hop
    pose_throw(34, -0.08, (8, 0, 8),   (14, 0, 6),   (12, 0, 6),   (-18, 0, -6),  (-24, 0, 0), (42, 0, 0), (-24, 0, 0), (42, 0, 0), (-10, 0, -16), (-40, 0, 0), (14, 0, 14),     (-30, 0, 0), (6, 0, 4))
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=34)
    # Frame 39: SMUG CELEBRATORY HOP! Both feet off ground, arms & torch raised in manic glee!
    pose_throw(39,  0.15, (-4, 0, 0),  (-4, 0, 0),   (-6, 0, 0),   (-28, 8, 0),   (16, 0, -6), (34, 0, 0), (16, 0, 6),  (34, 0, 0), (-110, 0, -24),(-22, 0, 0), (-105, 0, 24),   (-24, 0, 0), (-10, 0, 0))
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=39)
    # Frame 45: Grounded landing absorption
    pose_throw(45, -0.06, (6, 0, 0),   (12, 0, 0),   (10, 0, 0),   (-14, -6, 0),  (-20, 0, 0), (34, 0, 0), (-20, 0, 0), (34, 0, 0), (-30, 0, -16), (-40, 0, 0), (-22, 0, 16),    (-36, 0, 0), (8, 0, 0))
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=45)
    # Frame 52: Recover hunched Idle balance
    pose_throw(52,  0.00, (0, 0, 0),   (8, 0, 0),    (10, 0, 0),   (-10, 0, 0),   (0, 0, 0),   (0, 0, 0),  (0, 0, 0),   (0, 0, 0),  (-18, 0, -10), (-35, 0, 0), (-10, 0, 12),    (-28, 0, 0))
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=52)'''

assert old_throw_poses in src, "old_throw_poses not found"
src = src.replace(old_throw_poses, new_throw_poses)

# 4. Update main() so we don't join rigid_parts into body before binding
old_main_join = '''    body = build_pyromaniac_body(col, mats)
    details = build_face_goggles_and_clothes(col, mats)

    # Join character body + face + goggles + leather/rags into single skinned mesh
    char_parts = [body] + details
    bpy.ops.object.select_all(action='DESELECT')
    for o in char_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.active_object
    char_mesh.name = 'Pyromaniac_Character'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Independent equipment meshes
    tank_obj = build_independent_fuel_tank(col, mats)
    torch_obj = build_independent_torch(col, mats)
    held_bomb = build_bomb_mesh('HeldBomb', col, mats, radius=0.056)
    held_bomb.location = Vector((0.23, -0.17, 0.35))

    # 4 independent cartoon bombs hanging around the waist belt
    belt_bombs = []
    belt_angles = [-1.15, -0.55, 0.55, 1.15]
    for i, ang in enumerate(belt_angles):
        bb = build_bomb_mesh(f'BeltBomb_{i}', col, mats, radius=0.044)
        bb.location = Vector((math.sin(ang) * 0.132, 0.015 - math.cos(ang) * 0.105, 0.435))
        belt_bombs.append(bb)

    # Ground pivot Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    all_objs = [char_mesh, tank_obj, torch_obj, held_bomb] + belt_bombs
    if abs(min_z) > 1e-4:
        for o in all_objs:
            o.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        for o in all_objs:
            o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Bake 512x512 BaseColor atlas for character mesh
    bake_character_atlas(char_mesh)

    # Rig & animate
    arm_obj = build_rig_and_bind(char_mesh, tank_obj, torch_obj, held_bomb, belt_bombs)'''

new_main_join = '''    body = build_pyromaniac_body(col, mats)
    rigid_parts = build_face_goggles_and_clothes(col, mats)
    rigid_objs = [o for o, _ in rigid_parts]

    # Independent equipment meshes
    tank_obj = build_independent_fuel_tank(col, mats)
    torch_obj = build_independent_torch(col, mats)
    held_bomb = build_bomb_mesh('HeldBomb', col, mats, radius=0.056)
    held_bomb.location = Vector((0.23, -0.17, 0.35))

    # 4 independent cartoon bombs hanging around the waist belt
    belt_bombs = []
    belt_angles = [-1.15, -0.55, 0.55, 1.15]
    for i, ang in enumerate(belt_angles):
        bb = build_bomb_mesh(f'BeltBomb_{i}', col, mats, radius=0.044)
        bb.location = Vector((math.sin(ang) * 0.132, 0.015 - math.cos(ang) * 0.105, 0.435))
        belt_bombs.append(bb)

    # Ground pivot Z=0
    min_z = min((body.matrix_world @ v.co).z for v in body.data.vertices)
    all_objs = [body] + rigid_objs + [tank_obj, torch_obj, held_bomb] + belt_bombs
    if abs(min_z) > 1e-4:
        for o in all_objs:
            o.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        for o in all_objs:
            o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Bake 512x512 BaseColor atlas for body mesh
    bake_character_atlas(body)

    # Rig & animate (body with ARMATURE_AUTO, accessories 100% rigid-weighted)
    arm_obj = build_rig_and_bind(body, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs)'''

assert old_main_join in src, "old_main_join not found"
src = src.replace(old_main_join, new_main_join)

with open('/Users/mac/Documents/code/game3/tools/goblin_pyromaniac/build_pyromaniac.py', 'w') as f:
    f.write(src)
print("PATCHED_OK")
