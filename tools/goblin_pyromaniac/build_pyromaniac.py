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


def make_material(name, base_color, roughness=0.62, metallic=0.0,
                  accent_color=None, noise_scale=18.0, bump_strength=0.06,
                  ao_dark=0.45, emission_color=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    if emission_color and emission_strength > 0.0:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = emission_color
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission_strength

    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.14

    texcoord = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = 5.0
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(texcoord.outputs['Object'], noise.inputs['Vector'])

    if accent_color is None:
        accent_color = (
            max(0.0, base_color[0] * 0.68),
            max(0.0, base_color[1] * 0.70),
            max(0.0, base_color[2] * 0.65),
            1.0
        )

    mix_noise = nt.nodes.new('ShaderNodeMix')
    mix_noise.data_type = 'RGBA'
    mix_noise.inputs['A'].default_value = base_color
    mix_noise.inputs['B'].default_value = accent_color
    nt.links.new(noise.outputs['Fac'], mix_noise.inputs['Factor'])

    dark_color = (
        base_color[0] * ao_dark,
        base_color[1] * ao_dark,
        base_color[2] * ao_dark,
        1.0
    )
    mix_ao = nt.nodes.new('ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.inputs['A'].default_value = dark_color
    nt.links.new(ao.outputs['AO'], mix_ao.inputs['Factor'])
    nt.links.new(mix_noise.outputs['Result'], mix_ao.inputs['B'])
    nt.links.new(mix_ao.outputs['Result'], bsdf.inputs['Base Color'])

    if bump_strength > 0.0:
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = bump_strength
        bump.inputs['Distance'].default_value = 0.008
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def create_materials():
    return {
        # Dark gray-green skin with soot smudges
        'skin': make_material(
            'Pyro_Skin', (0.24, 0.31, 0.21, 1.0),
            roughness=0.68, accent_color=(0.12, 0.14, 0.11, 1.0),
            noise_scale=11.0, bump_strength=0.05, ao_dark=0.40
        ),
        'soot': make_material(
            'Pyro_Soot', (0.07, 0.07, 0.07, 1.0),
            roughness=0.90, accent_color=(0.14, 0.13, 0.12, 1.0),
            noise_scale=20.0, bump_strength=0.04
        ),
        'mouth_dark': make_material(
            'Pyro_MouthDark', (0.14, 0.04, 0.05, 1.0),
            roughness=0.55, noise_scale=10.0, bump_strength=0.02
        ),
        'teeth': make_material(
            'Pyro_Teeth', (0.86, 0.80, 0.62, 1.0),
            roughness=0.35, noise_scale=25.0, bump_strength=0.02
        ),
        'leather': make_material(
            'Pyro_Leather', (0.23, 0.13, 0.07, 1.0),
            roughness=0.72, accent_color=(0.13, 0.07, 0.04, 1.0),
            noise_scale=16.0, bump_strength=0.07
        ),
        'cloth': make_material(
            'Pyro_Cloth', (0.30, 0.22, 0.15, 1.0),
            roughness=0.88, accent_color=(0.16, 0.12, 0.09, 1.0),
            noise_scale=22.0, bump_strength=0.08
        ),
        'goggle_metal': make_material(
            'Pyro_GoggleMetal', (0.36, 0.27, 0.18, 1.0),
            roughness=0.42, metallic=0.75, accent_color=(0.20, 0.14, 0.09, 1.0),
            noise_scale=24.0, bump_strength=0.06
        ),
        'goggle_lens': make_material(
            'Pyro_GoggleLens', (0.86, 0.64, 0.14, 1.0),
            roughness=0.14, metallic=0.15, accent_color=(0.55, 0.36, 0.08, 1.0),
            noise_scale=8.0, bump_strength=0.01,
            emission_color=(0.95, 0.65, 0.12, 1.0), emission_strength=0.35
        ),
        'goggle_crack': make_material(
            'Pyro_GoggleCrack', (0.04, 0.03, 0.02, 1.0),
            roughness=0.25, metallic=0.1, bump_strength=0.02
        ),
        'rust_iron': make_material(
            'Pyro_RustIron', (0.36, 0.17, 0.09, 1.0),
            roughness=0.68, metallic=0.55, accent_color=(0.18, 0.15, 0.14, 1.0),
            noise_scale=14.0, bump_strength=0.12
        ),
        'dark_iron': make_material(
            'Pyro_DarkIron', (0.14, 0.14, 0.16, 1.0),
            roughness=0.46, metallic=0.78, accent_color=(0.24, 0.14, 0.09, 1.0),
            noise_scale=18.0, bump_strength=0.08
        ),
        'brass': make_material(
            'Pyro_Brass', (0.68, 0.50, 0.18, 1.0),
            roughness=0.38, metallic=0.82, accent_color=(0.42, 0.28, 0.10, 1.0),
            noise_scale=20.0, bump_strength=0.05
        ),
        'wood': make_material(
            'Pyro_Wood', (0.28, 0.17, 0.09, 1.0),
            roughness=0.82, accent_color=(0.14, 0.09, 0.05, 1.0),
            noise_scale=15.0, bump_strength=0.09
        ),
        'fuse': make_material(
            'Pyro_Fuse', (0.72, 0.62, 0.42, 1.0),
            roughness=0.90, accent_color=(0.48, 0.40, 0.25, 1.0),
            noise_scale=30.0, bump_strength=0.05
        ),
        'ember': make_material(
            'Pyro_Ember', (1.0, 0.42, 0.06, 1.0),
            roughness=0.30, emission_color=(1.0, 0.45, 0.05, 1.0), emission_strength=2.2
        ),
    }


def add_sphere(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0), segs=12, rings=8):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)


def add_cylinder(bm, p0, p1, r0, r1=None, segs=10):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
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


def add_box(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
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


def build_pyromaniac_body(col, mats):
    """Build scrawny, severely hunched goblin body via blockout -> voxel remesh -> decimate."""
    bm = bmesh.new()

    # Pelvis (narrow, scrawny)
    add_sphere(bm, (0.0, 0.02, 0.44), (0.095, 0.075, 0.080), segs=14, rings=10)
    # Thin hunched waist & ribcage leaning strongly forward (-Y is forward in Blender, becomes +Z in GLB)
    add_cylinder(bm, (0.0, 0.02, 0.46), (0.0, -0.02, 0.60), 0.068, 0.072, segs=12)
    add_sphere(bm, (0.0, -0.05, 0.68), (0.105, 0.088, 0.098), rot=(math.radians(24), 0, 0), segs=16, rings=12)
    # Pronounced hunchback ridge
    add_sphere(bm, (0.0, 0.01, 0.74), (0.088, 0.075, 0.085), segs=14, rings=10)
    # Sunken thin belly
    add_sphere(bm, (0.0, -0.04, 0.55), (0.070, 0.062, 0.075), segs=12, rings=8)

    # Scrawny forward-jutting neck
    add_cylinder(bm, (0.0, -0.08, 0.76), (0.0, -0.15, 0.83), 0.044, 0.040, segs=10)

    # Oversized manic head (forward-leaning)
    add_sphere(bm, (0.0, -0.18, 0.90), (0.125, 0.135, 0.122), rot=(math.radians(12), 0, 0), segs=18, rings=14)
    # Prominent manic grin jaw & chin
    add_sphere(bm, (0.0, -0.24, 0.84), (0.092, 0.088, 0.062), segs=14, rings=10)
    # Sharp hooked goblin nose
    add_cylinder(bm, (0.0, -0.28, 0.91), (0.0, -0.36, 0.87), 0.028, 0.010, segs=10)

    # Long ragged pointed ears (flared out and slightly back)
    for s in (-1, 1):
        add_cylinder(bm, (s * 0.11, -0.17, 0.92), (s * 0.25, -0.10, 0.99), 0.030, 0.008, segs=8)
        add_sphere(bm, (s * 0.13, -0.16, 0.92), (0.032, 0.022, 0.028), segs=8, rings=6)

    # Spindly long arms (slightly bent, asymmetric readiness)
    for s in (-1, 1):
        sh = Vector((s * 0.12, -0.05, 0.74))
        el = Vector((s * 0.22, -0.04, 0.56))
        wr = Vector((s * 0.23, -0.14, 0.39))
        add_sphere(bm, sh, (0.042, 0.040, 0.042), segs=10, rings=8)
        add_cylinder(bm, sh, el, 0.030, 0.024, segs=10)
        add_sphere(bm, el, (0.028, 0.028, 0.028), segs=8, rings=6)
        add_cylinder(bm, el, wr, 0.024, 0.020, segs=10)
        # Bony clawed hand
        add_sphere(bm, wr + Vector((0, -0.02, -0.02)), (0.032, 0.036, 0.028), segs=10, rings=8)
        for fi in (-1, 0, 1):
            f_base = wr + Vector((fi * 0.014, -0.035, -0.025))
            f_tip = f_base + Vector((fi * 0.006, -0.028, -0.032))
            add_cylinder(bm, f_base, f_tip, 0.009, 0.005, segs=6)

    # Spindly bowed legs (crouched/hunched stance, grounded feet at Z=0)
    for s in (-1, 1):
        hip = Vector((s * 0.075, 0.02, 0.42))
        knee = Vector((s * 0.105, -0.06, 0.23))
        ankle = Vector((s * 0.095, 0.01, 0.055))
        add_sphere(bm, hip, (0.044, 0.044, 0.044), segs=10, rings=8)
        add_cylinder(bm, hip, knee, 0.038, 0.028, segs=10)
        add_sphere(bm, knee, (0.032, 0.032, 0.032), segs=8, rings=6)
        add_cylinder(bm, knee, ankle, 0.026, 0.020, segs=10)
        # Flat wide goblin foot on Z=0
        add_sphere(bm, (s * 0.095, -0.035, 0.028), (0.038, 0.075, 0.028), segs=10, rings=8)

    body_obj = make_mesh_obj('Pyro_Body', bm, mats['skin'], col)

    # Voxel remesh for organic unified silhouette, then smooth + decimate for mobile budget
    remesh = body_obj.modifiers.new('Remesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.016
    remesh.use_smooth_shade = True

    smooth = body_obj.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.45
    smooth.iterations = 4

    dec = body_obj.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.22

    bpy.context.view_layer.objects.active = body_obj
    body_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier='Remesh')
    bpy.ops.object.modifier_apply(modifier='Smooth')
    bpy.ops.object.modifier_apply(modifier='Decimate')
    body_obj.select_set(False)
    set_smooth(body_obj)
    return body_obj


def build_face_goggles_and_clothes(col, mats):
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


def build_bomb_mesh(name, col, mats, radius=0.058):
    """Build a standalone cartoon round iron bomb with brass cap and curved rope fuse."""
    bm_body = bmesh.new()
    add_sphere(bm_body, (0, 0, 0), (radius, radius, radius * 0.96), segs=14, rings=10)
    # Slight iron band around equator
    add_cylinder(bm_body, (0, 0, -0.008), (0, 0, 0.008), radius * 1.04, radius * 1.04, segs=14)
    obj_body = make_mesh_obj(name + '_Body', bm_body, mats['dark_iron'], col)

    bm_cap = bmesh.new()
    add_cylinder(bm_cap, (0, 0, radius * 0.85), (0, 0, radius * 1.18), radius * 0.34, radius * 0.28, segs=10)
    obj_cap = make_mesh_obj(name + '_Cap', bm_cap, mats['brass'], col)

    bm_fuse = bmesh.new()
    p0 = Vector((0, 0, radius * 1.16))
    p1 = Vector((0.012, -0.006, radius * 1.48))
    p2 = Vector((0.028, -0.012, radius * 1.62))
    add_cylinder(bm_fuse, p0, p1, 0.007, 0.006, segs=6)
    add_cylinder(bm_fuse, p1, p2, 0.006, 0.005, segs=6)
    obj_fuse = make_mesh_obj(name + '_Fuse', bm_fuse, mats['fuse'], col)

    bm_tip = bmesh.new()
    add_sphere(bm_tip, p2, (0.010, 0.010, 0.010), segs=8, rings=6)
    obj_tip = make_mesh_obj(name + '_Ember', bm_tip, mats['ember'], col)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj_body, obj_cap, obj_fuse, obj_tip):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_body
    bpy.ops.object.join()
    bomb = bpy.context.active_object
    bomb.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return bomb


def build_independent_fuel_tank(col, mats):
    """Huge rusty irregular metal fuel tank / repurposed iron pot on the hunched back."""
    # Main dented/irregular barrel pot
    bm_tank = bmesh.new()
    add_cylinder(bm_tank, (0.0, 0.0, -0.18), (0.0, 0.0, 0.18), 0.145, 0.132, segs=14)
    add_sphere(bm_tank, (0.0, 0.0, 0.18), (0.132, 0.132, 0.055), segs=14, rings=8)
    add_sphere(bm_tank, (0.0, 0.0, -0.18), (0.145, 0.145, 0.050), segs=14, rings=8)
    # Irregular patched metal plate on back
    add_box(bm_tank, (0.04, 0.135, 0.03), (0.065, 0.012, 0.075), rot=(0.05, 0.14, 0.25))
    obj_tank = make_mesh_obj('FuelTank_Main', bm_tank, mats['rust_iron'], col)

    # Dark iron weld bands, rivets & crooked exhaust chimney pipe
    bm_trim = bmesh.new()
    for hz in (-0.11, 0.02, 0.12):
        add_cylinder(bm_trim, (0, 0, hz - 0.014), (0, 0, hz + 0.014), 0.152, 0.152, segs=14)
    # Exhaust pipe sticking out the top-right (where black smoke puffs out!)
    add_cylinder(bm_trim, (0.055, 0.02, 0.19), (0.095, 0.05, 0.34), 0.032, 0.028, segs=10)
    add_cylinder(bm_trim, (0.093, 0.048, 0.33), (0.099, 0.054, 0.36), 0.038, 0.038, segs=10)
    obj_trim = make_mesh_obj('FuelTank_Trim', bm_trim, mats['dark_iron'], col)

    # Brass pressure gauge / valve cap
    bm_valve = bmesh.new()
    add_cylinder(bm_valve, (-0.06, 0.02, 0.19), (-0.08, 0.03, 0.25), 0.022, 0.022, segs=10)
    add_cylinder(bm_valve, (-0.08, 0.03, 0.25), (-0.085, 0.032, 0.265), 0.036, 0.036, segs=10)
    obj_valve = make_mesh_obj('FuelTank_Valve', bm_valve, mats['brass'], col)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj_tank, obj_trim, obj_valve):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_tank
    bpy.ops.object.join()
    tank = bpy.context.active_object
    tank.name = 'FuelTank'
    # Position on the hunched back
    tank.location = Vector((0.0, 0.18, 0.74))
    tank.rotation_euler = Euler((math.radians(22), math.radians(-4), 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return tank


def build_independent_torch(col, mats):
    """Burning torch held in left hand (flame is independent VFX in Cocos, only ember core here)."""
    bm_wood = bmesh.new()
    add_cylinder(bm_wood, (0, 0, -0.14), (0, 0, 0.26), 0.016, 0.024, segs=8)
    obj_wood = make_mesh_obj('Torch_Handle', bm_wood, mats['wood'], col)

    # Oil-soaked rag wrap near top
    bm_rag = bmesh.new()
    add_cylinder(bm_rag, (0, 0, 0.19), (0, 0, 0.30), 0.034, 0.044, segs=10)
    obj_rag = make_mesh_obj('Torch_Rag', bm_rag, mats['cloth'], col)

    # Scrap iron cage ring
    bm_cage = bmesh.new()
    add_cylinder(bm_cage, (0, 0, 0.24), (0, 0, 0.26), 0.048, 0.048, segs=10)
    add_cylinder(bm_cage, (0, 0, 0.29), (0, 0, 0.31), 0.050, 0.050, segs=10)
    obj_cage = make_mesh_obj('Torch_Cage', bm_cage, mats['dark_iron'], col)

    # Glowing ember core at tip (actual flame is independent Cocos VFX on TorchFlameSocket)
    bm_em = bmesh.new()
    add_sphere(bm_em, (0, 0, 0.32), (0.034, 0.034, 0.042), segs=10, rings=8)
    obj_em = make_mesh_obj('Torch_EmberCore', bm_em, mats['ember'], col)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (obj_wood, obj_rag, obj_cage, obj_em):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_wood
    bpy.ops.object.join()
    torch = bpy.context.active_object
    torch.name = 'Torch'
    # Placed at left hand position
    torch.location = Vector((-0.23, -0.16, 0.38))
    torch.rotation_euler = Euler((math.radians(-18), math.radians(-12), 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return torch


def bake_character_atlas(char_mesh):
    """Bake 512x512 BaseColor texture atlas for mobile performance."""
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    bpy.context.view_layer.objects.active = char_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    img = bpy.data.images.new('Pyro_BaseColor_512', width=512, height=512, alpha=False)
    tex_path = os.path.join(OUT_DIR, 'goblin_pyromaniac_basecolor_512.png')
    img.filepath_raw = tex_path
    img.file_format = 'PNG'

    # Add temporary bake target node to each material
    bake_nodes = []
    for mat in char_mesh.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        tex_node = nt.nodes.new('ShaderNodeTexImage')
        tex_node.image = img
        nt.nodes.active = tex_node
        bake_nodes.append((nt, tex_node))

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')
    img.save()

    # Replace character materials with single baked mobile material
    baked_mat = bpy.data.materials.new('Pyro_Character_Baked')
    baked_mat.use_nodes = True
    nt = baked_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.65
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    char_mesh.data.materials.clear()
    char_mesh.data.materials.append(baked_mat)


def build_rig_and_bind(body_mesh, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs):
    """Build clean humanoid rig + independent equipment sockets."""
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

    # Core spine (hunched)
    add_bone('Root',   (0.0, 0.0, 0.0),    (0.0, 0.0, 0.14),   None, deform=False)
    add_bone('Pelvis', (0.0, 0.02, 0.44),  (0.0, 0.01, 0.54),  'Root')
    add_bone('Spine1', (0.0, 0.01, 0.54),  (0.0, -0.04, 0.66), 'Pelvis')
    add_bone('Spine2', (0.0, -0.04, 0.66), (0.0, -0.09, 0.78), 'Spine1')
    add_bone('Neck',   (0.0, -0.09, 0.78), (0.0, -0.15, 0.84), 'Spine2')
    add_bone('Head',   (0.0, -0.15, 0.84), (0.0, -0.20, 1.02), 'Neck')

    # Arms
    for side, s in (('L', -1), ('R', 1)):
        add_bone(f'UpperArm.{side}', (s * 0.12, -0.05, 0.74), (s * 0.22, -0.04, 0.56), 'Spine2')
        add_bone(f'LowerArm.{side}', (s * 0.22, -0.04, 0.56), (s * 0.23, -0.14, 0.39), f'UpperArm.{side}')
        add_bone(f'Hand.{side}',     (s * 0.23, -0.14, 0.39), (s * 0.23, -0.20, 0.34), f'LowerArm.{side}')

    # Legs
    for side, s in (('L', -1), ('R', 1)):
        add_bone(f'Thigh.{side}', (s * 0.075, 0.02, 0.42),  (s * 0.105, -0.06, 0.23), 'Pelvis')
        add_bone(f'Shin.{side}',  (s * 0.105, -0.06, 0.23), (s * 0.095, 0.01, 0.055), f'Thigh.{side}')
        add_bone(f'Foot.{side}',  (s * 0.095, 0.01, 0.055), (s * 0.095, -0.09, 0.02), f'Shin.{side}')

    # Independent equipment sockets
    add_bone('FuelTankSocket',  (0.0, 0.18, 0.74),    (0.0, 0.18, 0.90),    'Spine2', deform=False)
    add_bone('TankSmokeSocket', (0.096, 0.23, 1.07),  (0.096, 0.23, 1.18),  'FuelTankSocket', deform=False)
    add_bone('TorchSocket',     (-0.23, -0.16, 0.38), (-0.23, -0.16, 0.52), 'Hand.L', deform=False)
    add_bone('TorchFlameSocket',(-0.23, -0.25, 0.69), (-0.23, -0.25, 0.80), 'TorchSocket', deform=False)
    add_bone('BombHandSocket',  (0.23, -0.17, 0.35),  (0.23, -0.17, 0.45),  'Hand.R', deform=False)
    add_bone('BeltBombSocket',  (0.11, -0.05, 0.44),  (0.11, -0.05, 0.52),  'Pelvis', deform=False)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Bind organic body mesh with automatic weights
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
        obj.parent = arm_obj

    # Parent independent equipment to their socket bones (preserving world transform)
    def parent_to_bone(obj, bone_name):
        world_mat = obj.matrix_world.copy()
        obj.parent = arm_obj
        obj.parent_type = 'BONE'
        obj.parent_bone = bone_name
        # Blender bone parenting uses tail of bone as origin; compensate cleanly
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
    """Create 7 in-place animations: Idle, Walk, Run, Prepare, Throw (hero!), Hit, Death."""
    arm_obj.animation_data_create()
    pb = arm_obj.pose.bones

    # 1. Idle (1..48): Hunched stance, maniacal laughing, breathing, torch sway, tank bob
    act_idle = bpy.data.actions.new('Idle')
    arm_obj.animation_data.action = act_idle
    for f in range(1, 49, 4):
        t = (f - 1) / 48.0 * math.tau
        laugh = math.sin(t * 3.0)
        breath = math.sin(t)
        reset_pose(arm_obj)
        pb['Pelvis'].location = (0.0, 0.0, breath * 0.014)
        set_pose_euler(pb['Spine1'], 8 + breath * 3, 0, laugh * 2.5)
        set_pose_euler(pb['Spine2'], 10 + laugh * 4, 0, -laugh * 2.0)
        set_pose_euler(pb['Head'], -10 + laugh * 10, laugh * 5, math.sin(t * 2.0) * 6)
        set_pose_euler(pb['UpperArm.L'], -18 + breath * 5, 0, -10)
        set_pose_euler(pb['LowerArm.L'], -35 + math.sin(t + 0.5) * 8, 0, 0)
        set_pose_euler(pb['UpperArm.R'], -10 + laugh * 6, 0, 12)
        set_pose_euler(pb['LowerArm.R'], -28 + laugh * 8, 0, 0)
        set_pose_euler(pb['FuelTankSocket'], breath * 3 + laugh * 2, 0, laugh * 3)
        key_all(arm_obj, f)
    # Close loop smoothly
    reset_pose(arm_obj)
    pb['Pelvis'].location = (0.0, 0.0, 0.0)
    set_pose_euler(pb['Spine1'], 8, 0, 0)
    set_pose_euler(pb['Spine2'], 10, 0, 0)
    set_pose_euler(pb['Head'], -10, 0, 0)
    set_pose_euler(pb['UpperArm.L'], -18, 0, -10)
    set_pose_euler(pb['LowerArm.L'], -35, 0, 0)
    set_pose_euler(pb['UpperArm.R'], -10, 0, 12)
    set_pose_euler(pb['LowerArm.R'], -28, 0, 0)
    key_all(arm_obj, 48)
    push_action_to_nla(arm_obj, act_idle, 1, 48)

    # 2. Walk (1..32): Natural spindly alternating stride, torch held steady
    act_walk = bpy.data.actions.new('Walk')
    arm_obj.animation_data.action = act_walk
    for f in range(1, 33, 4):
        t = (f - 1) / 32.0 * math.tau
        s = math.sin(t)
        c = math.cos(t)
        reset_pose(arm_obj)
        pb['Pelvis'].location = (0.0, 0.0, abs(c) * 0.022 - 0.01)
        set_pose_euler(pb['Pelvis'], 4, 0, s * 6)
        set_pose_euler(pb['Spine1'], 10, 0, -s * 5)
        set_pose_euler(pb['Spine2'], 8, 0, -s * 4)
        set_pose_euler(pb['Head'], -10, 0, s * 4)
        # Legs
        set_pose_euler(pb['Thigh.L'], s * 28, 0, 0)
        set_pose_euler(pb['Shin.L'], max(0.0, -c) * 32, 0, 0)
        set_pose_euler(pb['Foot.L'], -s * 12, 0, 0)
        set_pose_euler(pb['Thigh.R'], -s * 28, 0, 0)
        set_pose_euler(pb['Shin.R'], max(0.0, c) * 32, 0, 0)
        set_pose_euler(pb['Foot.R'], s * 12, 0, 0)
        # Left arm holds torch steady, right arm swings
        set_pose_euler(pb['UpperArm.L'], -24 - s * 6, 0, -10)
        set_pose_euler(pb['LowerArm.L'], -42, 0, 0)
        set_pose_euler(pb['UpperArm.R'], s * 22, 0, 10)
        set_pose_euler(pb['LowerArm.R'], -20, 0, 0)
        set_pose_euler(pb['FuelTankSocket'], abs(c) * 4, 0, -s * 4)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_walk, 1, 32)

    # 3. Run (1..20): Frantic hunched forward sprint with comedic energy
    act_run = bpy.data.actions.new('Run')
    arm_obj.animation_data.action = act_run
    for f in range(1, 21, 2):
        t = (f - 1) / 20.0 * math.tau
        s = math.sin(t)
        c = math.cos(t)
        reset_pose(arm_obj)
        pb['Pelvis'].location = (0.0, 0.0, abs(c) * 0.045 - 0.025)
        set_pose_euler(pb['Pelvis'], 12, 0, s * 10)
        set_pose_euler(pb['Spine1'], 18, 0, -s * 10)
        set_pose_euler(pb['Spine2'], 14, 0, -s * 8)
        set_pose_euler(pb['Head'], -24, s * 8, s * 6)
        set_pose_euler(pb['Thigh.L'], s * 46, 0, 0)
        set_pose_euler(pb['Shin.L'], max(0.0, -c) * 58 + 8, 0, 0)
        set_pose_euler(pb['Thigh.R'], -s * 46, 0, 0)
        set_pose_euler(pb['Shin.R'], max(0.0, c) * 58 + 8, 0, 0)
        set_pose_euler(pb['UpperArm.L'], -32 - s * 16, 0, -18)
        set_pose_euler(pb['LowerArm.L'], -48, 0, 0)
        set_pose_euler(pb['UpperArm.R'], s * 42, 0, 18)
        set_pose_euler(pb['LowerArm.R'], -38, 0, 0)
        set_pose_euler(pb['FuelTankSocket'], 6 + abs(c) * 6, 0, -s * 8)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_run, 1, 20)

    # 4. Prepare (1..30): Crouch low, scan target, right hand hovering by waist bombs
    act_prep = bpy.data.actions.new('Prepare')
    arm_obj.animation_data.action = act_prep
    prep_keys = [
        (1,  0.00,  8,  10, -10,  0,   0, -18, -35, -10, -28),
        (12, -0.07, 18, 16, -24, 18,  32, -22, -45,  22, -55),
        (22, -0.08, 20, 18, -26, 20,  36, -24, -48,  28, -62),
        (30, -0.07, 18, 16, -22, 18,  32, -22, -45,  24, -56),
    ]
    for f, pz, s1, s2, hd, th, sh, ual, lal, uar, lar in prep_keys:
        reset_pose(arm_obj)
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

    # 5. Throw (1..52) — HERO ANIMATION:
    #    1-10: Reach to waist belt & grab bomb
    #   10-22: Wind up arm back + torso twist + manic head-back laugh
    #   22-30: Forward weight transfer, whip arm forward, release at frame 30
    #   30-44: Smug celebratory little hop!
    #   44-52: Grounded landing & recover balance
    act_throw = bpy.data.actions.new('Throw')
    arm_obj.animation_data.action = act_throw

    def pose_throw(f, pz, pel_r, s1_r, s2_r, hd_r, th_l, sh_l, th_r, sh_r, ual, lal, uar, lar, tank_r=(0, 0, 0)):
        reset_pose(arm_obj)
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
        set_pose_euler(pb['FuelTankSocket'], *tank_r)
        key_all(arm_obj, f)

    # Start crouched (bomb hidden in hand until grabbed at frame 10)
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
    pb['BombHandSocket'].scale = (0.001, 0.001, 0.001); pb['BombHandSocket'].keyframe_insert(data_path='scale', frame=52)
    push_action_to_nla(arm_obj, act_throw, 1, 52)

    # 6. Hit (1..24): Natural backward recoil with grounded center of gravity
    act_hit = bpy.data.actions.new('Hit')
    arm_obj.animation_data.action = act_hit
    hit_keys = [
        (1,  0.00, 0,   8,  10, -10, 0,  0),
        (7, -0.03, -14,-16,-18, -28, -14, 24),
        (14,-0.04, -10,-10,-12, -20, -12, 20),
        (24, 0.00, 0,   8,  10, -10, 0,  0),
    ]
    for f, pz, pel_x, s1_x, s2_x, hd_x, th_x, sh_x in hit_keys:
        reset_pose(arm_obj)
        pb['Pelvis'].location = (0.0, 0.0, pz)
        set_pose_euler(pb['Pelvis'], pel_x, 0, 0)
        set_pose_euler(pb['Spine1'], s1_x, 0, 6)
        set_pose_euler(pb['Spine2'], s2_x, 0, 6)
        set_pose_euler(pb['Head'], hd_x, 0, -10)
        set_pose_euler(pb['Thigh.L'], th_x, 0, 0)
        set_pose_euler(pb['Shin.L'], sh_x, 0, 0)
        set_pose_euler(pb['Thigh.R'], th_x, 0, 0)
        set_pose_euler(pb['Shin.R'], sh_x, 0, 0)
        set_pose_euler(pb['UpperArm.L'], -45 if f == 7 else -18, 0, -24 if f == 7 else -10)
        set_pose_euler(pb['LowerArm.L'], -28, 0, 0)
        set_pose_euler(pb['UpperArm.R'], -38 if f == 7 else -10, 0, 26 if f == 7 else 12)
        set_pose_euler(pb['LowerArm.R'], -22, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act_hit, 1, 24)

    # 7. Death (1..36): Lose balance and collapse naturally to the ground
    act_death = bpy.data.actions.new('Death')
    arm_obj.animation_data.action = act_death
    death_keys = [
        (1,  (0.0, 0.0, 0.0),   (0, 0, 0),    (8, 0, 0),   (10, 0, 0),  (-10, 0, 0), (-18, 0, -10), (-10, 0, 12)),
        (10, (0.0, 0.06, -0.08),(-22, 0, 12), (-14, 0, 10),(-12, 0, 8), (-28, 0, 14),(-55, 0, -35), (-48, 0, 35)),
        (22, (0.0, 0.16, -0.26),(-62, 0, 22), (-18, 0, 12),(-10, 0, 10),(-15, 0, 18),(-78, 0, -55), (-72, 0, 52)),
        (32, (0.0, 0.24, -0.35),(-86, 0, 24), (-6, 0, 8),  (-4, 0, 6),  (12, 0, 20), (-86, 0, -68), (-82, 0, 62)),
        (36, (0.0, 0.25, -0.36),(-88, 0, 24), (-4, 0, 8),  (-2, 0, 6),  (14, 0, 20), (-88, 0, -70), (-84, 0, 64)),
    ]
    for f, ploc, pel, s1, s2, hd, ual, uar in death_keys:
        reset_pose(arm_obj)
        pb['Pelvis'].location = ploc
        set_pose_euler(pb['Pelvis'], *pel)
        set_pose_euler(pb['Spine1'], *s1)
        set_pose_euler(pb['Spine2'], *s2)
        set_pose_euler(pb['Head'], *hd)
        set_pose_euler(pb['UpperArm.L'], *ual)
        set_pose_euler(pb['LowerArm.L'], -18, 0, 0)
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
    """Render front, side, back, 45-deg turnaround + key action previews."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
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

    add_area('Pyro_Key', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.95, 0.88))
    add_area('Pyro_Fill', (-2.4, -1.8, 1.4), (70, 0, -55), 115, 2.2, (0.76, 0.86, 1.0))
    add_area('Pyro_Rim', (0.0, 2.4, 2.2), (125, 0, 0), 210, 1.4, (1.0, 0.92, 0.84))

    cam_d = bpy.data.cameras.new('Pyro_Cam')
    cam_d.lens = 50
    cam = bpy.data.objects.new('Pyro_Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, -0.04, 0.56))
    views = {
        'front': Vector((0.0, -2.55, 0.66)),
        'side':  Vector((-2.55, -0.04, 0.66)),
        'back':  Vector((0.0, 2.55, 0.70)),
        '45':    Vector((1.55, -2.15, 0.76)),
    }
    shots = [
        ('Idle',    1,  'front', 'pyro_front.png'),
        ('Idle',    1,  'side',  'pyro_side.png'),
        ('Idle',    1,  'back',  'pyro_back.png'),
        ('Idle',    1,  '45',    'pyro_45.png'),
        ('Walk',    9,  '45',    'pyro_walk_45.png'),
        ('Run',     7,  '45',    'pyro_run_45.png'),
        ('Prepare', 20, '45',    'pyro_prepare_45.png'),
        ('Throw',   23, '45',    'pyro_throw_windup_45.png'),
        ('Throw',   30, '45',    'pyro_throw_release_45.png'),
        ('Throw',   39, '45',    'pyro_throw_hop_45.png'),
        ('Hit',     7,  '45',    'pyro_hit_45.png'),
        ('Death',   34, '45',    'pyro_death_45.png'),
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


def export_standalone_bomb(mats):
    """Export standalone goblin_bomb.glb for Cocos Creator projectile spawning."""
    clear_scene()
    col = ensure_collection('Goblin_Bomb')
    bomb_mats = create_materials()
    bomb = build_bomb_mesh('GoblinBomb', col, bomb_mats, radius=0.062)
    for p in (
        os.path.join(OUT_DIR, 'goblin_bomb.glb'),
        os.path.join(MODELS_DIR, 'goblin_bomb.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_bomb.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=True, export_materials='EXPORT',
        )


def main():
    clear_scene()
    col = ensure_collection('Goblin_Pyromaniac')
    mats = create_materials()

    body = build_pyromaniac_body(col, mats)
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
    arm_obj = build_rig_and_bind(body, rigid_parts, tank_obj, torch_obj, held_bomb, belt_bombs)
    create_animations(arm_obj)

    # Save Blender source
    blend_path = os.path.join(OUT_DIR, 'goblin_pyromaniac.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Export GLB to Cocos paths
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

    # Export FBX with embedded textures
    fbx_path = os.path.join(OUT_DIR, 'goblin_pyromaniac.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=False,
        apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    # Render showcase & action previews
    render_showcase(arm_obj)

    # Report stats
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in all_objs:
        ev = o.evaluated_get(depsgraph)
        m = ev.to_mesh()
        m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        ev.to_mesh_clear()

    stats = {
        'triangles': total_tris,
        'bones': len(arm_obj.data.bones),
        'actions': [a.name for a in bpy.data.actions],
        'materials': len(bpy.data.materials),
    }

    # Export standalone bomb GLB
    export_standalone_bomb(mats)
    print('PYROMANIAC_DONE:', stats)


if __name__ == '__main__':
    main()
