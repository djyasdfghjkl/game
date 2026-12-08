import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler, Matrix

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_pyromaniac'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'
RES_MODELS_DIR = '/Users/mac/Documents/code/game3/assets/resources/models'
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(RES_MODELS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def set_smooth(obj):
    if obj.type != 'MESH':
        return
    for p in obj.data.polygons:
        p.use_smooth = True


def make_styled_material(name, base_color, accent_color, dark_color,
                         roughness=0.68, metallic=0.0, noise_scale=14.0,
                         bump_strength=0.08, emission_color=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.35
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    if emission_color and emission_strength > 0.0:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = emission_color
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission_strength

    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = noise_scale
    n1.inputs['Detail'].default_value = 6.0
    n1.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])

    mix1 = nt.nodes.new('ShaderNodeMix')
    mix1.data_type = 'RGBA'
    mix1.inputs['A'].default_value = base_color
    mix1.inputs['B'].default_value = accent_color
    nt.links.new(n1.outputs['Fac'], mix1.inputs['Factor'])

    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.16

    mix_ao = nt.nodes.new('ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.inputs['A'].default_value = dark_color
    nt.links.new(ao.outputs['AO'], mix_ao.inputs['Factor'])
    nt.links.new(mix1.outputs['Result'], mix_ao.inputs['B'])
    nt.links.new(mix_ao.outputs['Result'], bsdf.inputs['Base Color'])

    r_map = nt.nodes.new('ShaderNodeMapRange')
    r_map.inputs['To Min'].default_value = max(0.18, roughness - 0.14)
    r_map.inputs['To Max'].default_value = min(0.95, roughness + 0.14)
    nt.links.new(n1.outputs['Fac'], r_map.inputs['Value'])
    nt.links.new(r_map.outputs['Result'], bsdf.inputs['Roughness'])

    if bump_strength > 0.0:
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = bump_strength
        bump.inputs['Distance'].default_value = 0.008
        nt.links.new(n1.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def create_materials():
    return {
        'skin': make_styled_material(
            'Pyro_Skin',
            (0.25, 0.34, 0.21, 1.0),
            (0.16, 0.21, 0.13, 1.0),
            (0.08, 0.11, 0.07, 1.0),
            roughness=0.72, noise_scale=10.0, bump_strength=0.05
        ),
        'mouth_dark': make_styled_material(
            'Pyro_MouthDark',
            (0.14, 0.04, 0.05, 1.0), (0.08, 0.02, 0.03, 1.0), (0.03, 0.01, 0.01, 1.0),
            roughness=0.58, noise_scale=12.0, bump_strength=0.02
        ),
        'teeth': make_styled_material(
            'Pyro_Teeth',
            (0.88, 0.82, 0.64, 1.0), (0.72, 0.64, 0.45, 1.0), (0.45, 0.38, 0.26, 1.0),
            roughness=0.38, noise_scale=22.0, bump_strength=0.02
        ),
        'leather': make_styled_material(
            'Pyro_Leather',
            (0.23, 0.12, 0.06, 1.0), (0.13, 0.06, 0.03, 1.0), (0.06, 0.03, 0.01, 1.0),
            roughness=0.78, noise_scale=18.0, bump_strength=0.10
        ),
        'cloth': make_styled_material(
            'Pyro_Cloth',
            (0.31, 0.23, 0.16, 1.0), (0.18, 0.13, 0.09, 1.0), (0.09, 0.06, 0.04, 1.0),
            roughness=0.90, noise_scale=26.0, bump_strength=0.11
        ),
        'iron': make_styled_material(
            'Pyro_Iron',
            (0.21, 0.21, 0.23, 1.0), (0.34, 0.17, 0.09, 1.0), (0.08, 0.08, 0.09, 1.0),
            roughness=0.52, metallic=0.72, noise_scale=16.0, bump_strength=0.11
        ),
        'rust_tank': make_styled_material(
            'Pyro_RustTank',
            (0.37, 0.19, 0.11, 1.0), (0.19, 0.18, 0.18, 1.0), (0.10, 0.05, 0.03, 1.0),
            roughness=0.66, metallic=0.58, noise_scale=12.0, bump_strength=0.15
        ),
        'brass': make_styled_material(
            'Pyro_Brass',
            (0.65, 0.47, 0.17, 1.0), (0.39, 0.25, 0.09, 1.0), (0.19, 0.12, 0.04, 1.0),
            roughness=0.40, metallic=0.80, noise_scale=20.0, bump_strength=0.06
        ),
        'goggle_lens': make_styled_material(
            'Pyro_GoggleLens',
            (0.86, 0.64, 0.15, 1.0), (0.56, 0.36, 0.07, 1.0), (0.26, 0.16, 0.04, 1.0),
            roughness=0.18, metallic=0.14, noise_scale=8.0, bump_strength=0.01,
            emission_color=(0.95, 0.65, 0.12, 1.0), emission_strength=0.26
        ),
        'crack': make_styled_material(
            'Pyro_Crack',
            (0.03, 0.02, 0.02, 1.0), (0.05, 0.04, 0.03, 1.0), (0.01, 0.01, 0.01, 1.0),
            roughness=0.30, bump_strength=0.02
        ),
        'wood': make_styled_material(
            'Pyro_Wood',
            (0.27, 0.16, 0.08, 1.0), (0.14, 0.08, 0.04, 1.0), (0.07, 0.04, 0.02, 1.0),
            roughness=0.85, noise_scale=18.0, bump_strength=0.12
        ),
        'fuse': make_styled_material(
            'Pyro_Fuse',
            (0.74, 0.64, 0.44, 1.0), (0.50, 0.42, 0.26, 1.0), (0.28, 0.22, 0.14, 1.0),
            roughness=0.92, noise_scale=30.0, bump_strength=0.06
        ),
    }


def add_cylinder(bm, p0, p1, r0, r1=None, segs=10):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 1e-5:
        return
    mid = (v0 + v1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=mat
    )


def add_sphere(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0), segs=12, rings=8):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)


def add_box(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_cube(bm, size=2.0, matrix=mat)


def add_strap_path(bm, pts, width=0.018, thickness=0.008):
    """Build a flat leather strap with real thickness along a 3D curve of points."""
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        diff = p1 - p0
        if diff.length < 1e-5:
            continue
        mid = (p0 + p1) * 0.5
        quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
        mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((width, thickness, diff.length * 0.55, 1.0))
        bmesh.ops.create_cube(bm, size=2.0, matrix=mat)


def make_mesh_obj(name, bm, mat, col):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    if mat:
        obj.data.materials.append(mat)
    set_smooth(obj)
    return obj


def build_seamless_body(col, mats):
    """
    Seamless single-mesh Skin Modifier body from feet up through hunched torso and neck.
    Clean anatomical limb volume, sturdy legs, real palms and curled fingers.
    """
    mesh = bpy.data.meshes.new('Pyro_Body')
    obj = bpy.data.objects.new('Pyro_Body', mesh)
    link_obj(obj, col)

    nodes = [
        ((0.0,  0.02, 0.44), (0.095, 0.082)),  # 0: Pelvis (root)
        ((0.0,  0.00, 0.54), (0.082, 0.072)),  # 1: Waist
        ((0.0, -0.04, 0.67), (0.125, 0.105)),  # 2: Chest / hunched ribcage
        ((0.0, -0.08, 0.76), (0.068, 0.064)),  # 3: Neck base
        ((0.0, -0.16, 0.91), (0.064, 0.064)),  # 4: Neck top tucked cleanly inside head
    ]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4)]

    def add_node(pos, rad, parent_idx):
        idx = len(nodes)
        nodes.append((pos, rad))
        edges.append((parent_idx, idx))
        return idx

    # Sturdy muscular legs & grounded flat feet
    for s in (-1, 1):
        hip   = add_node((s * 0.085,  0.02, 0.42), (0.060, 0.060), 0)
        thigh = add_node((s * 0.105, -0.02, 0.31), (0.052, 0.054), hip)
        knee  = add_node((s * 0.115, -0.05, 0.22), (0.042, 0.044), thigh)
        calf  = add_node((s * 0.112,  0.00, 0.13), (0.044, 0.046), knee)
        ankle = add_node((s * 0.108,  0.01, 0.045),(0.032, 0.034), calf)
        add_node((s * 0.108,  0.04, 0.030),(0.032, 0.026), ankle)
        midf  = add_node((s * 0.110, -0.04, 0.028),(0.042, 0.026), ankle)
        add_node((s * 0.112, -0.11, 0.022),(0.044, 0.020), midf)

    # Muscular arms + palms + curled fingers (left hand curled around torch grip)
    for s in (-1, 1):
        sh   = add_node((s * 0.14, -0.04, 0.71), (0.050, 0.048), 2)
        bi   = add_node((s * 0.20, -0.04, 0.62), (0.038, 0.038), sh)
        el   = add_node((s * 0.23, -0.04, 0.54), (0.034, 0.034), bi)
        fa   = add_node((s * 0.24, -0.10, 0.46), (0.036, 0.034), el)
        wr   = add_node((s * 0.24, -0.15, 0.40), (0.026, 0.024), fa)
        palm = add_node((s * 0.24, -0.19, 0.37), (0.034, 0.024), wr)

        curl = 1.0 if s == -1 else 0.45
        for fi in (-1, 0, 1):
            f1 = add_node((s * 0.24 + fi * 0.016, -0.22, 0.35), (0.009, 0.009), palm)
            add_node((s * 0.24 + fi * 0.016 - s * 0.014 * curl, -0.22 + 0.014 * curl, 0.325), (0.007, 0.007), f1)
        t1 = add_node((s * 0.24 - s * 0.028, -0.20, 0.365), (0.010, 0.010), palm)
        add_node((s * 0.24 - s * 0.038, -0.215, 0.35), (0.008, 0.008), t1)

    mesh.from_pydata([n[0] for n in nodes], edges, [])
    mesh.update()

    skin_mod = obj.modifiers.new('Skin', 'SKIN')
    skin_mod.use_smooth_shade = True
    skin_mod.branch_smoothing = 0.65
    for i, (_, (rx, ry)) in enumerate(nodes):
        sv = obj.data.skin_vertices[0].data[i]
        sv.radius = (rx, ry)
        sv.use_root = (i == 0)

    sub_mod = obj.modifiers.new('Subsurf', 'SUBSURF')
    sub_mod.levels = 2
    sub_mod.render_levels = 2

    sm_mod = obj.modifiers.new('Smooth', 'SMOOTH')
    sm_mod.factor = 0.35
    sm_mod.iterations = 3

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier='Skin')
    bpy.ops.object.modifier_apply(modifier='Subsurf')
    bpy.ops.object.modifier_apply(modifier='Smooth')

    dec = obj.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.25
    bpy.ops.object.modifier_apply(modifier='Decimate')
    obj.select_set(False)
    set_smooth(obj)

    # Flatten sole of feet at Z=0
    min_z = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:
        v.co.z -= min_z
        if v.co.z < 0.008:
            v.co.z = 0.0
    obj.data.update()

    obj.data.materials.append(mats['skin'])
    return obj


def build_sculpted_goblin_head(col, mats):
    """
    Dedicated Clash-style sculpted goblin head: rounded cranium, brow ridge, cheeks,
    hooked nose, expressive pointed ears, and wide manic toothy grin.
    """
    bm = bmesh.new()
    # Base cranium + jaw
    add_sphere(bm, (0.0, -0.17, 0.94), (0.128, 0.138, 0.125), rot=(math.radians(8), 0, 0), segs=20, rings=14)
    add_sphere(bm, (0.0, -0.22, 0.865), (0.098, 0.096, 0.068), segs=16, rings=10)
    # Brow ridge
    add_sphere(bm, (0.0, -0.275, 0.975), (0.102, 0.042, 0.030), segs=14, rings=8)
    # Hooked goblin nose
    add_cylinder(bm, (0.0, -0.285, 0.935), (0.0, -0.375, 0.895), 0.030, 0.011, segs=10)
    add_sphere(bm, (0.0, -0.375, 0.895), (0.012, 0.012, 0.012), segs=8, rings=6)
    # Pointed goblin ears
    for s in (-1, 1):
        add_cylinder(bm, (s * 0.11, -0.17, 0.94), (s * 0.27, -0.10, 1.01), 0.034, 0.007, segs=10)
        add_sphere(bm, (s * 0.12, -0.17, 0.94), (0.034, 0.026, 0.032), segs=8, rings=6)

    head_obj = make_mesh_obj('Pyro_Head', bm, mats['skin'], col)
    # Subtle voxel remesh ONLY on the head to unify nose/ears/brow cleanly, then smooth + decimate
    rem = head_obj.modifiers.new('Remesh', 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.014
    rem.use_smooth_shade = True
    sm = head_obj.modifiers.new('Smooth', 'SMOOTH')
    sm.factor = 0.45
    sm.iterations = 4
    dec = head_obj.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.17

    bpy.context.view_layer.objects.active = head_obj
    head_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier='Remesh')
    bpy.ops.object.modifier_apply(modifier='Smooth')
    bpy.ops.object.modifier_apply(modifier='Decimate')
    head_obj.select_set(False)
    set_smooth(head_obj)

    # Wide manic grinning mouth + irregular sharp fangs
    bm_m = bmesh.new()
    add_sphere(bm_m, (0.0, -0.300, 0.858), (0.074, 0.022, 0.026), rot=(math.radians(8), 0, 0), segs=12, rings=8)
    mouth_obj = make_mesh_obj('Pyro_Mouth', bm_m, mats['mouth_dark'], col)

    bm_t = bmesh.new()
    for idx, fx in enumerate([-0.048, -0.028, -0.010, 0.010, 0.028, 0.048]):
        h = 0.024 if idx in (0, 5) else (0.018 if idx % 2 == 0 else 0.013)
        y_off = -0.316 + abs(fx) * 0.28
        add_cylinder(bm_t, (fx, y_off, 0.873), (fx * 1.02, y_off - 0.004, 0.873 - h), 0.007, 0.002, segs=6)
        if idx in (1, 3, 4):
            add_cylinder(bm_t, (fx, y_off + 0.002, 0.840), (fx, y_off - 0.003, 0.856), 0.006, 0.002, segs=6)
    teeth_obj = make_mesh_obj('Pyro_Teeth', bm_t, mats['teeth'], col)

    return [
        (head_obj, 'Head'),
        (mouth_obj, 'Head'),
        (teeth_obj, 'Head'),
    ]


def build_conformed_equipment(col, mats):
    """
    Build all equipment with REAL physical mounting & zero floating parts:
    1. Crooked windproof goggles conformed to face curve + leather head strap + cracked left lens
    2. Metal back frame + shoulder & waist leather straps bolting the dented rusty fuel tank to the body
    3. Thick leather utility belt + loincloth + 4 belt bombs hung by real leather loops & metal rings
    4. Torch gripped directly inside the curled left-hand fingers (no floating flame sphere)
    """
    rigid_parts = []

    # 1. CROOKED WINDPROOF GOGGLES (conformed to face, cracked left lens)
    goggle_tilt = math.radians(12.0)
    goggle_center = Vector((0.0, -0.296, 0.958))
    tilt_mat = Matrix.Translation(goggle_center) @ Euler((math.radians(6), goggle_tilt, 0), 'XYZ').to_matrix().to_4x4()

    # Leather strap hugging cranium tightly
    bm_strap = bmesh.new()
    strap_pts = []
    for i in range(21):
        a = (i / 20.0) * math.tau
        strap_pts.append(Vector((math.sin(a) * 0.130, -0.175 + math.cos(a) * 0.138, 0.950 + math.sin(a) * 0.014)))
    add_strap_path(bm_strap, strap_pts, width=0.016, thickness=0.007)
    rigid_parts.append((make_mesh_obj('Pyro_GoggleStrap', bm_strap, mats['leather'], col), 'Head'))

    bm_rim = bmesh.new()
    bm_lens = bmesh.new()
    bm_crack = bmesh.new()
    for lx, rad, is_cracked, yaw in [(-0.048, 0.042, False, math.radians(-12)), (0.048, 0.045, True, math.radians(12))]:
        eye_mat = tilt_mat @ Matrix.Translation((lx, 0.0, 0.0)) @ Euler((0, 0, yaw), 'XYZ').to_matrix().to_4x4()
        add_cylinder(bm_rim, eye_mat @ Vector((0, 0.026, 0)), eye_mat @ Vector((0, -0.020, 0)), rad + 0.008, rad + 0.006, segs=16)
        add_sphere(bm_lens, eye_mat @ Vector((0, -0.015, 0)), (rad * 0.90, 0.012, rad * 0.90), rot=(math.radians(6), goggle_tilt, yaw), segs=14, rings=8)
        if is_cracked:
            hub = Vector((0.005, -0.029, 0.004))
            for bp in [
                Vector((-0.032, -0.024, 0.022)),
                Vector(( 0.034, -0.024, 0.016)),
                Vector((-0.022, -0.024, -0.028)),
                Vector(( 0.020, -0.024, -0.030)),
                Vector(( 0.002, -0.025, 0.034)),
            ]:
                add_cylinder(bm_crack, eye_mat @ hub, eye_mat @ bp, 0.0030, 0.0015, segs=5)
    # Nose bridge connecting both rims
    add_cylinder(bm_rim, tilt_mat @ Vector((-0.016, -0.004, 0.002)), tilt_mat @ Vector((0.016, -0.004, 0.002)), 0.009, 0.009, segs=6)
    rigid_parts.append((make_mesh_obj('Pyro_GoggleFrame', bm_rim, mats['iron'], col), 'Head'))
    rigid_parts.append((make_mesh_obj('Pyro_GoggleLens', bm_lens, mats['goggle_lens'], col), 'Head'))
    rigid_parts.append((make_mesh_obj('Pyro_GoggleCrack', bm_crack, mats['crack'], col), 'Head'))

    # 2. BACKPACK METAL FRAME + CONFORMED SHOULDER & WAIST HARNESS STRAPS
    bm_frame = bmesh.new()
    # Two vertical iron frame rails resting against the back
    for s in (-1, 1):
        add_cylinder(bm_frame, (s * 0.095, 0.095, 0.50), (s * 0.095, 0.055, 0.80), 0.012, 0.012, segs=8)
        # Mounting brackets clamping tank to frame
        add_cylinder(bm_frame, (s * 0.095, 0.075, 0.62), (s * 0.095, 0.145, 0.65), 0.012, 0.012, segs=8)
        add_cylinder(bm_frame, (s * 0.095, 0.062, 0.76), (s * 0.095, 0.135, 0.78), 0.012, 0.012, segs=8)
    # Horizontal crossbars
    add_cylinder(bm_frame, (-0.105, 0.088, 0.54), (0.105, 0.088, 0.54), 0.011, 0.011, segs=8)
    add_cylinder(bm_frame, (-0.105, 0.062, 0.77), (0.105, 0.062, 0.77), 0.011, 0.011, segs=8)
    rigid_parts.append((make_mesh_obj('Pyro_BackFrame', bm_frame, mats['iron'], col), 'Spine2'))

    # Conformed leather shoulder straps hugging over shoulders & down chest to belt
    bm_harness = bmesh.new()
    for s in (-1, 1):
        sh_pts = [
            (s * 0.095,  0.065, 0.77),  # bolted to upper back frame
            (s * 0.100,  0.010, 0.79),  # over shoulder ridge
            (s * 0.098, -0.075, 0.75),  # front deltoid
            (s * 0.088, -0.118, 0.66),  # hugging chest curve
            (s * 0.076, -0.102, 0.56),  # tapering to waist
            (s * 0.072, -0.088, 0.46),  # anchored into utility belt
        ]
        add_strap_path(bm_harness, sh_pts, width=0.020, thickness=0.008)
    # Horizontal chest buckle strap connecting both shoulder straps
    add_strap_path(bm_harness, [(-0.088, -0.120, 0.65), (0.0, -0.132, 0.65), (0.088, -0.120, 0.65)], width=0.014, thickness=0.007)
    rigid_parts.append((make_mesh_obj('Pyro_Harness', bm_harness, mats['leather'], col), 'Spine2'))

    # Chest strap brass buckle (physically mounted on the chest strap!)
    bm_cbk = bmesh.new()
    add_box(bm_cbk, (0.0, -0.134, 0.65), (0.020, 0.008, 0.018))
    rigid_parts.append((make_mesh_obj('Pyro_ChestBuckle', bm_cbk, mats['brass'], col), 'Spine2'))

    # 3. UTILITY BELT + LOINCLOTH (hugging pelvis tightly)
    bm_belt = bmesh.new()
    belt_pts = []
    for i in range(21):
        a = (i / 20.0) * math.tau
        belt_pts.append(Vector((math.sin(a) * 0.112, 0.018 + math.cos(a) * 0.094, 0.455)))
    add_strap_path(bm_belt, belt_pts, width=0.026, thickness=0.011)
    rigid_parts.append((make_mesh_obj('Pyro_Belt', bm_belt, mats['leather'], col), 'Pelvis'))

    bm_bk = bmesh.new()
    add_box(bm_bk, (0.0, -0.080, 0.455), (0.030, 0.012, 0.026))
    rigid_parts.append((make_mesh_obj('Pyro_BeltBuckle', bm_bk, mats['brass'], col), 'Pelvis'))

    # Tattered cloth loincloth with real thickness
    bm_rag = bmesh.new()
    add_box(bm_rag, (0.0, -0.072, 0.365), (0.072, 0.012, 0.092), rot=(math.radians(8), 0, 0))
    add_box(bm_rag, (0.0,  0.100, 0.365), (0.076, 0.012, 0.088), rot=(math.radians(-8), 0, 0))
    rigid_parts.append((make_mesh_obj('Pyro_Loincloth', bm_rag, mats['cloth'], col), 'Pelvis'))

    # 4. INDEPENDENT RUSTY FUEL TANK (bolted onto the back frame, zero gap!)
    bm_tank = bmesh.new()
    add_cylinder(bm_tank, (0.0, 0.0, -0.17), (0.0, 0.0, 0.17), 0.138, 0.128, segs=16)
    add_sphere(bm_tank, (0.0, 0.0, 0.17), (0.128, 0.128, 0.052), segs=16, rings=8)
    add_sphere(bm_tank, (0.0, 0.0, -0.17), (0.138, 0.138, 0.048), segs=16, rings=8)
    # Welded scrap patch plate
    add_box(bm_tank, (0.04, 0.128, 0.03), (0.062, 0.010, 0.070), rot=(0.05, 0.12, 0.25))
    obj_tank = make_mesh_obj('FuelTank_Main', bm_tank, mats['rust_tank'], col)

    bm_trim = bmesh.new()
    for hz in (-0.10, 0.02, 0.11):
        add_cylinder(bm_trim, (0, 0, hz - 0.013), (0, 0, hz + 0.013), 0.145, 0.145, segs=16)
    # Exhaust chimney pipe
    add_cylinder(bm_trim, (0.052, 0.02, 0.18), (0.090, 0.045, 0.33), 0.030, 0.026, segs=10)
    add_cylinder(bm_trim, (0.088, 0.043, 0.32), (0.094, 0.049, 0.35), 0.036, 0.036, segs=10)
    obj_trim = make_mesh_obj('FuelTank_Trim', bm_trim, mats['iron'], col)

    bm_valve = bmesh.new()
    add_cylinder(bm_valve, (-0.058, 0.02, 0.18), (-0.078, 0.03, 0.24), 0.020, 0.020, segs=10)
    add_cylinder(bm_valve, (-0.078, 0.03, 0.24), (-0.083, 0.032, 0.255), 0.034, 0.034, segs=10)
    obj_valve = make_mesh_obj('FuelTank_Valve', bm_valve, mats['brass'], col)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj_tank, obj_trim, obj_valve):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_tank
    bpy.ops.object.join()
    tank_obj = bpy.context.active_object
    tank_obj.name = 'FuelTank'
    # Positioned flush against the back frame rails
    tank_obj.location = Vector((0.0, 0.20, 0.72))
    tank_obj.rotation_euler = Euler((math.radians(16), math.radians(-3), 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # 5. INDEPENDENT TORCH (wooden handle passing cleanly through curled left hand!)
    bm_wood = bmesh.new()
    add_cylinder(bm_wood, (0, 0, -0.14), (0, 0, 0.25), 0.016, 0.024, segs=10)
    obj_wood = make_mesh_obj('Torch_Handle', bm_wood, mats['wood'], col)

    bm_trag = bmesh.new()
    add_cylinder(bm_trag, (0, 0, 0.18), (0, 0, 0.29), 0.032, 0.042, segs=10)
    obj_trag = make_mesh_obj('Torch_Rag', bm_trag, mats['cloth'], col)

    bm_cage = bmesh.new()
    add_cylinder(bm_cage, (0, 0, 0.23), (0, 0, 0.25), 0.045, 0.045, segs=10)
    add_cylinder(bm_cage, (0, 0, 0.28), (0, 0, 0.30), 0.047, 0.047, segs=10)
    obj_cage = make_mesh_obj('Torch_Cage', bm_cage, mats['iron'], col)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj_wood, obj_trag, obj_cage):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_wood
    bpy.ops.object.join()
    torch_obj = bpy.context.active_object
    torch_obj.name = 'Torch'
    # Exact left palm grip coordinate (-0.238, -0.205, 0.355)
    torch_obj.location = Vector((-0.238, -0.205, 0.355))
    torch_obj.rotation_euler = Euler((math.radians(-22), math.radians(-10), 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    return rigid_parts, tank_obj, torch_obj


def build_bomb_mesh(name, col, mats, radius=0.048, with_belt_loop=False):
    """Cartoon iron bomb with brass cap, curved rope fuse, and optional real leather belt-hanging loop."""
    parts = []
    bm_b = bmesh.new()
    add_sphere(bm_b, (0, 0, 0), (radius, radius, radius * 0.96), segs=14, rings=10)
    add_cylinder(bm_b, (0, 0, -0.007), (0, 0, 0.007), radius * 1.04, radius * 1.04, segs=14)
    parts.append(make_mesh_obj(name + '_Body', bm_b, mats['iron'], col))

    bm_c = bmesh.new()
    add_cylinder(bm_c, (0, 0, radius * 0.85), (0, 0, radius * 1.18), radius * 0.34, radius * 0.28, segs=10)
    parts.append(make_mesh_obj(name + '_Cap', bm_c, mats['brass'], col))

    bm_f = bmesh.new()
    p0 = Vector((0, 0, radius * 1.16))
    p1 = Vector((0.011, -0.006, radius * 1.48))
    p2 = Vector((0.025, -0.012, radius * 1.62))
    add_cylinder(bm_f, p0, p1, 0.006, 0.005, segs=6)
    add_cylinder(bm_f, p1, p2, 0.005, 0.004, segs=6)
    parts.append(make_mesh_obj(name + '_Fuse', bm_f, mats['fuse'], col))

    if with_belt_loop:
        # Real leather hanging strap + iron ring connecting bomb neck up to the belt
        bm_lp = bmesh.new()
        add_cylinder(bm_lp, (0, 0, radius * 1.05), (0, 0, radius * 1.85), 0.007, 0.007, segs=6)
        parts.append(make_mesh_obj(name + '_Loop', bm_lp, mats['leather'], col))

    bpy.ops.object.select_all(action='DESELECT')
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    bomb = bpy.context.active_object
    bomb.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bomb


def bake_body_atlas(body_mesh):
    """Bake 512x512 BaseColor texture for body mesh."""
    bpy.ops.object.select_all(action='DESELECT')
    body_mesh.select_set(True)
    bpy.context.view_layer.objects.active = body_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    img = bpy.data.images.new('Pyro_BaseColor_512', width=512, height=512, alpha=False)
    tex_path = os.path.join(OUT_DIR, 'goblin_pyromaniac_basecolor_512.png')
    img.filepath_raw = tex_path
    img.file_format = 'PNG'

    for mat in body_mesh.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            tex_node = nt.nodes.new('ShaderNodeTexImage')
            tex_node.image = img
            nt.nodes.active = tex_node

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')
    img.save()

    baked_mat = bpy.data.materials.new('Pyro_Body_Baked')
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.70
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    body_mesh.data.materials.clear()
    body_mesh.data.materials.append(baked_mat)


def build_rig_and_bind(body_mesh, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs):
    arm_data = bpy.data.armatures.new('GoblinPyromaniac_Armature')
    arm_obj = bpy.data.objects.new('GoblinPyromaniac_Armature', arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, deform=True):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
        return b

    add_bone('Root',   (0.0, 0.0, 0.0),    (0.0, 0.0, 0.14),   None, deform=False)
    add_bone('Pelvis', (0.0, 0.02, 0.44),  (0.0, 0.00, 0.54),  'Root')
    add_bone('Spine1', (0.0, 0.00, 0.54),  (0.0, -0.04, 0.67), 'Pelvis')
    add_bone('Spine2', (0.0, -0.04, 0.67), (0.0, -0.08, 0.76), 'Spine1')
    add_bone('Neck',   (0.0, -0.08, 0.76), (0.0, -0.14, 0.85), 'Spine2')
    add_bone('Head',   (0.0, -0.14, 0.85), (0.0, -0.18, 1.04), 'Neck')

    for side, s in (('L', -1), ('R', 1)):
        add_bone(f'UpperArm.{side}', (s * 0.14, -0.04, 0.71), (s * 0.23, -0.04, 0.54), 'Spine2')
        add_bone(f'LowerArm.{side}', (s * 0.23, -0.04, 0.54), (s * 0.24, -0.15, 0.40), f'UpperArm.{side}')
        add_bone(f'Hand.{side}',     (s * 0.24, -0.15, 0.40), (s * 0.24, -0.22, 0.35), f'LowerArm.{side}')

    for side, s in (('L', -1), ('R', 1)):
        add_bone(f'Thigh.{side}', (s * 0.085,  0.02, 0.42), (s * 0.115, -0.05, 0.22), 'Pelvis')
        add_bone(f'Shin.{side}',  (s * 0.115, -0.05, 0.22), (s * 0.108,  0.01, 0.045), f'Thigh.{side}')
        add_bone(f'Foot.{side}',  (s * 0.108,  0.01, 0.045),(s * 0.112, -0.11, 0.02), f'Shin.{side}')

    # Equipment sockets
    add_bone('FuelTankSocket',   (0.0, 0.20, 0.72),    (0.0, 0.20, 0.88),    'Spine2', deform=False)
    add_bone('TankSmokeSocket',  (0.092, 0.245, 1.05), (0.092, 0.245, 1.16), 'FuelTankSocket', deform=False)
    add_bone('TorchSocket',      (-0.238, -0.205, 0.355), (-0.238, -0.205, 0.50), 'Hand.L', deform=False)
    add_bone('TorchFlameSocket', (-0.238, -0.315, 0.645), (-0.238, -0.315, 0.75), 'TorchSocket', deform=False)
    add_bone('BombHandSocket',   (0.24, -0.20, 0.35),  (0.24, -0.20, 0.45),  'Hand.R', deform=False)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Bind body with automatic weights
    bpy.ops.object.select_all(action='DESELECT')
    body_mesh.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    # Rigid-weight head & mounted accessories (100% attached, zero detachment)
    for obj, bone_name in rigid_parts:
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
        mod = obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = arm_obj
        obj.parent = arm_obj

    def parent_to_bone(obj, bone_name):
        world_mat = obj.matrix_world.copy()
        obj.parent = arm_obj
        obj.parent_type = 'BONE'
        obj.parent_bone = bone_name
        bone = arm_obj.data.bones[bone_name]
        bone_tail_mat = arm_obj.matrix_world @ Matrix.Translation(bone.tail_local) @ bone.matrix_local.to_3x3().to_4x4()
        obj.matrix_parent_inverse = bone_tail_mat.inverted()
        obj.matrix_world = world_mat

    parent_to_bone(tank_obj, 'FuelTankSocket')
    parent_to_bone(torch_obj, 'TorchSocket')
    parent_to_bone(held_bomb, 'BombHandSocket')
    for bb in belt_bombs:
        parent_to_bone(bb, 'Pelvis')

    return arm_obj


def set_pose_euler(pb, rx=0.0, ry=0.0, rz=0.0):
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))


def key_all(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path='rotation_euler', frame=frame)
        if pb.name in ('Pelvis', 'Root', 'BombHandSocket'):
            pb.keyframe_insert(data_path='location', frame=frame)
        if pb.name == 'BombHandSocket':
            pb.keyframe_insert(data_path='scale', frame=frame)


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def push_action_to_nla(arm_obj, action, start_f, end_f):
    action.use_fake_user = True
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = action.name
    strip = track.strips.new(action.name, start_f, action)
    strip.frame_end = end_f


def create_animations(arm_obj):
    arm_obj.animation_data_create()
    pb = arm_obj.pose.bones

    # 1. Idle (1..48)
    act_idle = bpy.data.actions.new('Idle')
    arm_obj.animation_data.action = act_idle
    for f in range(1, 49, 4):
        t = (f - 1) / 48.0 * math.tau
        laugh = math.sin(t * 3.0)
        breath = math.sin(t)
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, breath * 0.012)
        set_pose_euler(pb['Spine1'], 6 + breath * 3, 0, laugh * 2.0)
        set_pose_euler(pb['Spine2'], 8 + laugh * 3, 0, -laugh * 2.0)
        set_pose_euler(pb['Head'], -8 + laugh * 9, laugh * 4, math.sin(t * 2.0) * 5)
        set_pose_euler(pb['UpperArm.L'], -14 + breath * 4, 0, -8)
        set_pose_euler(pb['LowerArm.L'], -28 + math.sin(t + 0.5) * 6, 0, 0)
        set_pose_euler(pb['UpperArm.R'], -8 + laugh * 5, 0, 10)
        set_pose_euler(pb['LowerArm.R'], -22 + laugh * 6, 0, 0)
        key_all(arm_obj, f)
    reset_pose(arm_obj)
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
    set_pose_euler(pb['Spine1'], 6, 0, 0)
    set_pose_euler(pb['Spine2'], 8, 0, 0)
    set_pose_euler(pb['Head'], -8, 0, 0)
    set_pose_euler(pb['UpperArm.L'], -14, 0, -8)
    set_pose_euler(pb['LowerArm.L'], -28, 0, 0)
    set_pose_euler(pb['UpperArm.R'], -8, 0, 10)
    set_pose_euler(pb['LowerArm.R'], -22, 0, 0)
    key_all(arm_obj, 48)
    push_action_to_nla(arm_obj, act_idle, 1, 48)

    # 2. Walk (1..32)
    act_walk = bpy.data.actions.new('Walk')
    arm_obj.animation_data.action = act_walk
    for f in range(1, 33, 4):
        t = (f - 1) / 32.0 * math.tau
        s, c = math.sin(t), math.cos(t)
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, abs(c) * 0.020 - 0.01)
        set_pose_euler(pb['Pelvis'], 4, 0, s * 6)
        set_pose_euler(pb['Spine1'], 8, 0, -s * 5)
        set_pose_euler(pb['Spine2'], 8, 0, -s * 4)
        set_pose_euler(pb['Head'], -8, 0, s * 4)
        set_pose_euler(pb['Thigh.L'], s * 26, 0, 0)
        set_pose_euler(pb['Shin.L'], max(0.0, -c) * 30, 0, 0)
        set_pose_euler(pb['Thigh.R'], -s * 26, 0, 0)
        set_pose_euler(pb['Shin.R'], max(0.0, c) * 30, 0, 0)
        set_pose_euler(pb['UpperArm.L'], -20 - s * 5, 0, -10)
        set_pose_euler(pb['LowerArm.L'], -36, 0, 0)
        set_pose_euler(pb['UpperArm.R'], s * 20, 0, 10)
        set_pose_euler(pb['LowerArm.R'], -18, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_walk, 1, 32)

    # 3. Run (1..20)
    act_run = bpy.data.actions.new('Run')
    arm_obj.animation_data.action = act_run
    for f in range(1, 21, 2):
        t = (f - 1) / 20.0 * math.tau
        s, c = math.sin(t), math.cos(t)
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, abs(c) * 0.042 - 0.022)
        set_pose_euler(pb['Pelvis'], 10, 0, s * 10)
        set_pose_euler(pb['Spine1'], 16, 0, -s * 10)
        set_pose_euler(pb['Spine2'], 12, 0, -s * 8)
        set_pose_euler(pb['Head'], -20, s * 6, s * 6)
        set_pose_euler(pb['Thigh.L'], s * 44, 0, 0)
        set_pose_euler(pb['Shin.L'], max(0.0, -c) * 54 + 8, 0, 0)
        set_pose_euler(pb['Thigh.R'], -s * 44, 0, 0)
        set_pose_euler(pb['Shin.R'], max(0.0, c) * 54 + 8, 0, 0)
        set_pose_euler(pb['UpperArm.L'], -28 - s * 14, 0, -16)
        set_pose_euler(pb['LowerArm.L'], -44, 0, 0)
        set_pose_euler(pb['UpperArm.R'], s * 38, 0, 16)
        set_pose_euler(pb['LowerArm.R'], -34, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_run, 1, 20)

    # 4. Prepare (1..30)
    act_prep = bpy.data.actions.new('Prepare')
    arm_obj.animation_data.action = act_prep
    for f, pz, s1, s2, hd, th, sh, ual, lal, uar, lar in [
        (1,  0.00,  6,  8, -8,  0,  0, -14, -28,  -8, -22),
        (12,-0.06, 16, 14,-20, 16, 28, -20, -40,  20, -50),
        (22,-0.07, 18, 16,-22, 18, 32, -22, -42,  26, -56),
        (30,-0.06, 16, 14,-18, 16, 28, -20, -40,  22, -52),
    ]:
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, pz)
        set_pose_euler(pb['Spine1'], s1, 0, -6)
        set_pose_euler(pb['Spine2'], s2, 0, -6)
        set_pose_euler(pb['Head'], hd, 6, 8)
        set_pose_euler(pb['Thigh.L'], -th, 0, -6)
        set_pose_euler(pb['Shin.L'], sh, 0, 0)
        set_pose_euler(pb['Thigh.R'], -th, 0, 6)
        set_pose_euler(pb['Shin.R'], sh, 0, 0)
        set_pose_euler(pb['UpperArm.L'], ual, 0, -12)
        set_pose_euler(pb['LowerArm.L'], lal, 0, 0)
        set_pose_euler(pb['UpperArm.R'], uar, 0, -10)
        set_pose_euler(pb['LowerArm.R'], lar, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_prep, 1, 30)

    # 5. Throw (1..52) — Grab from belt -> Windup + Manic Laugh -> Release -> Smug Hop -> Land
    act_throw = bpy.data.actions.new('Throw')
    arm_obj.animation_data.action = act_throw

    def pose_throw(f, pz, pel_r, s1_r, s2_r, hd_r, th_l, sh_l, th_r, sh_r, ual, lal, uar, lar, show_bomb=True):
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (1.0, 1.0, 1.0) if show_bomb else (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, pz)
        set_pose_euler(pb['Pelvis'], *pel_r)
        set_pose_euler(pb['Spine1'], *s1_r)
        set_pose_euler(pb['Spine2'], *s2_r)
        set_pose_euler(pb['Head'], *hd_r)
        set_pose_euler(pb['Thigh.L'], *th_l)
        set_pose_euler(pb['Shin.L'], *sh_l)
        set_pose_euler(pb['Thigh.R'], *th_r)
        set_pose_euler(pb['Shin.R'], *sh_r)
        set_pose_euler(pb['UpperArm.L'], *ual)
        set_pose_euler(pb['LowerArm.L'], *lal)
        set_pose_euler(pb['UpperArm.R'], *uar)
        set_pose_euler(pb['LowerArm.R'], *lar)
        key_all(arm_obj, f)

    pose_throw(1,  -0.02, (2, 0, 0),   (8, 0, 0),    (8, 0, 0),    (-8, 0, 0),    (-6, 0, 0),  (12, 0, 0), (-6, 0, 0),  (12, 0, 0), (-14, 0, -8),  (-28, 0, 0), (8, 0, 8),     (-22, 0, 0), False)
    pose_throw(10, -0.05, (4, 0, -10), (12, 0, -10), (10, 0, -8),  (-12, 0, 10),  (-12, 0, 0), (22, 0, 0), (-14, 0, 0), (24, 0, 0), (-22, 0, -14), (-38, 0, 0), (26, 14, -22), (-68, 0, 0), True)
    pose_throw(18, -0.03, (0, 0, -18), (-4, 0, -16), (-6, 0, -16), (-24, 6, 14),  (-8, 0, 0),  (14, 0, 0), (-14, 0, 0), (24, 0, 0), (-38, 0, -20), (-28, 0, 0), (-115, -16, 24),(-34, 0, 0), True)
    pose_throw(23, -0.04, (2, 0, -22), (-6, 0, -18), (-8, 0, -20), (-28, -5, 16), (-12, 0, 0), (20, 0, 0), (-18, 0, 0), (28, 0, 0), (-44, 0, -22), (-22, 0, 0), (-128, -20, 28),(-26, 0, 0), True)
    pose_throw(30, -0.03, (8, 0, 18),  (14, 0, 16),  (12, 0, 16),  (-12, 0, -14), (-16, 0, 0), (22, 0, 0), (12, 0, 0),  (10, 0, 0), (18, 0, -16),  (-24, 0, 0), (-40, 12, -10), (-12, 0, 0), True)
    pose_throw(31, -0.04, (8, 0, 16),  (14, 0, 14),  (12, 0, 14),  (-14, 0, -12), (-18, 0, 0), (26, 0, 0), (8, 0, 0),   (14, 0, 0), (14, 0, -16),  (-26, 0, 0), (-28, 10, -8),  (-16, 0, 0), False)
    pose_throw(34, -0.08, (8, 0, 8),   (12, 0, 6),   (10, 0, 6),   (-16, 0, -6),  (-24, 0, 0), (42, 0, 0), (-24, 0, 0), (42, 0, 0), (-10, 0, -16), (-38, 0, 0), (14, 0, 14),    (-28, 0, 0), False)
    pose_throw(39,  0.15, (-4, 0, 0),  (-4, 0, 0),   (-6, 0, 0),   (-26, 8, 0),   (16, 0, -6), (34, 0, 0), (16, 0, 6),  (34, 0, 0), (-105, 0, -22),(-20, 0, 0), (-100, 0, 22),  (-22, 0, 0), False)
    pose_throw(45, -0.06, (6, 0, 0),   (10, 0, 0),   (10, 0, 0),   (-12, -6, 0),  (-20, 0, 0), (34, 0, 0), (-20, 0, 0), (34, 0, 0), (-28, 0, -14), (-38, 0, 0), (-20, 0, 14),   (-34, 0, 0), False)
    pose_throw(52,  0.00, (0, 0, 0),   (6, 0, 0),    (8, 0, 0),    (-8, 0, 0),    (0, 0, 0),   (0, 0, 0),  (0, 0, 0),   (0, 0, 0),  (-14, 0, -8),  (-28, 0, 0), (-8, 0, 10),    (-22, 0, 0), False)
    push_action_to_nla(arm_obj, act_throw, 1, 52)

    # 6. Hit (1..24)
    act_hit = bpy.data.actions.new('Hit')
    arm_obj.animation_data.action = act_hit
    for f, pz, pel_x, s1_x, s2_x, hd_x, th_x, sh_x in [
        (1,  0.00,  0,   6,   8,  -8,   0,  0),
        (7, -0.03,-12, -14, -16, -24, -14, 24),
        (14,-0.04, -8, -10, -10, -18, -12, 20),
        (24, 0.00,  0,   6,   8,  -8,   0,  0),
    ]:
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = (0.0, 0.0, pz)
        set_pose_euler(pb['Pelvis'], pel_x, 0, 0)
        set_pose_euler(pb['Spine1'], s1_x, 0, 6)
        set_pose_euler(pb['Spine2'], s2_x, 0, 6)
        set_pose_euler(pb['Head'], hd_x, 0, -8)
        set_pose_euler(pb['Thigh.L'], th_x, 0, 0)
        set_pose_euler(pb['Shin.L'], sh_x, 0, 0)
        set_pose_euler(pb['Thigh.R'], th_x, 0, 0)
        set_pose_euler(pb['Shin.R'], sh_x, 0, 0)
        set_pose_euler(pb['UpperArm.L'], -40 if f == 7 else -14, 0, -22 if f == 7 else -8)
        set_pose_euler(pb['LowerArm.L'], -26, 0, 0)
        set_pose_euler(pb['UpperArm.R'], -34 if f == 7 else -8, 0, 24 if f == 7 else 10)
        set_pose_euler(pb['LowerArm.R'], -20, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_hit, 1, 24)

    # 7. Death (1..36)
    act_death = bpy.data.actions.new('Death')
    arm_obj.animation_data.action = act_death
    for f, ploc, pel, s1, s2, hd, ual, uar in [
        (1,  (0.0, 0.0, 0.0),   (0, 0, 0),    (6, 0, 0),   (8, 0, 0),   (-8, 0, 0),  (-14, 0, -8),  (-8, 0, 10)),
        (10, (0.0, 0.06,-0.08), (-22, 0, 12), (-14, 0, 10),(-12, 0, 8), (-26, 0, 14),(-52, 0, -32), (-46, 0, 32)),
        (22, (0.0, 0.16,-0.26), (-62, 0, 22), (-16, 0, 12),(-10, 0, 10),(-14, 0, 18),(-76, 0, -52), (-70, 0, 50)),
        (32, (0.0, 0.24,-0.35), (-86, 0, 24), (-6, 0, 8),  (-4, 0, 6),  (12, 0, 20), (-84, 0, -66), (-80, 0, 60)),
        (36, (0.0, 0.25,-0.36), (-88, 0, 24), (-4, 0, 8),  (-2, 0, 6),  (14, 0, 20), (-86, 0, -68), (-82, 0, 62)),
    ]:
        reset_pose(arm_obj)
        pb['BombHandSocket'].scale = (0.001, 0.001, 0.001)
        pb['Pelvis'].location = ploc
        set_pose_euler(pb['Pelvis'], *pel)
        set_pose_euler(pb['Spine1'], *s1)
        set_pose_euler(pb['Spine2'], *s2)
        set_pose_euler(pb['Head'], *hd)
        set_pose_euler(pb['UpperArm.L'], *ual)
        set_pose_euler(pb['LowerArm.L'], -16, 0, 0)
        set_pose_euler(pb['UpperArm.R'], *uar)
        set_pose_euler(pb['LowerArm.R'], -16, 0, 0)
        set_pose_euler(pb['Thigh.L'], 18 if f >= 22 else -10, 0, -10)
        set_pose_euler(pb['Shin.L'], 22 if f >= 22 else 18, 0, 0)
        set_pose_euler(pb['Thigh.R'], 14 if f >= 22 else -8, 0, 14)
        set_pose_euler(pb['Shin.R'], 16 if f >= 22 else 16, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_death, 1, 36)

    arm_obj.animation_data.action = None


def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = 'PNG'

    world = bpy.data.worlds.new('Pyro_World')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.14, 0.16, 0.19, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []

    def add_area(name, loc, rot, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo)
        temp.append(lo)

    add_area('Key', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.95, 0.88))
    add_area('Fill', (-2.4, -1.8, 1.4), (70, 0, -55), 115, 2.2, (0.76, 0.86, 1.0))
    add_area('Rim', (0.0, 2.4, 2.2), (125, 0, 0), 210, 1.4, (1.0, 0.92, 0.84))

    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = 50
    cam = bpy.data.objects.new('Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, -0.02, 0.56))
    views = {
        'front': Vector((0.0, -2.55, 0.66)),
        'side':  Vector((-2.55, -0.02, 0.66)),
        'back':  Vector((0.0, 2.55, 0.70)),
        '45':    Vector((1.55, -2.15, 0.76)),
    }
    shots = [
        ('Idle',  1,  'front', 'pyro_v2_front.png'),
        ('Idle',  1,  'side',  'pyro_v2_side.png'),
        ('Idle',  1,  'back',  'pyro_v2_back.png'),
        ('Idle',  1,  '45',    'pyro_v2_45.png'),
        ('Throw', 23, '45',    'pyro_v2_throw_windup.png'),
        ('Throw', 39, '45',    'pyro_v2_throw_hop.png'),
    ]
    for act, frame, ang, fname in shots:
        cam.location = views[ang]
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        arm_obj.animation_data.action = bpy.data.actions[act]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks:
        t.mute = False
    for o in temp:
        bpy.data.objects.remove(o, do_unlink=True)


def main():
    clear_scene()
    col = ensure_collection('Goblin_Pyromaniac_V2')
    mats = create_materials()

    body = build_seamless_body(col, mats)
    head_parts = build_sculpted_goblin_head(col, mats)
    equip_parts, tank_obj, torch_obj = build_conformed_equipment(col, mats)
    rigid_parts = head_parts + equip_parts

    # Independent held bomb + 4 belt bombs with real hanging loops
    held_bomb = build_bomb_mesh('HeldBomb', col, mats, radius=0.054, with_belt_loop=False)
    held_bomb.location = Vector((0.24, -0.20, 0.35))

    belt_bombs = []
    for i, ang in enumerate([-1.12, -0.52, 0.52, 1.12]):
        bb = build_bomb_mesh(f'BeltBomb_{i}', col, mats, radius=0.044, with_belt_loop=True)
        bb.location = Vector((math.sin(ang) * 0.132, 0.018 - math.cos(ang) * 0.110, 0.405))
        belt_bombs.append(bb)

    bake_body_atlas(body)
    arm_obj = build_rig_and_bind(body, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs)
    create_animations(arm_obj)

    # Save .blend
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, 'goblin_pyromaniac.blend'))

    # Export GLB to all Cocos paths
    for p in (
        os.path.join(OUT_DIR, 'goblin_pyromaniac.glb'),
        os.path.join(MODELS_DIR, 'goblin_pyromaniac.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_pyromaniac.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    # Export FBX
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, 'goblin_pyromaniac.fbx'),
        use_selection=False, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', bake_anim=True,
        bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    render_showcase(arm_obj)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    all_objs = [body] + [o for o, _ in rigid_parts] + [tank_obj, torch_obj, held_bomb] + belt_bombs
    total_tris = 0
    for o in all_objs:
        ev = o.evaluated_get(depsgraph)
        m = ev.to_mesh()
        m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        ev.to_mesh_clear()

    print('PYROMANIAC_V2_DONE:', {
        'triangles': total_tris,
        'bones': len(arm_obj.data.bones),
        'actions': [a.name for a in bpy.data.actions],
    })


if __name__ == '__main__':
    main()
