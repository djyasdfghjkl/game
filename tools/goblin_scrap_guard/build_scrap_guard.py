import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler, Matrix, Quaternion

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_scrap_guard'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'
RES_MODELS_DIR = '/Users/mac/Documents/code/game3/assets/resources/models'

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def link_obj(obj, col=None):
    if col is None:
        col = bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj

def set_smooth(obj):
    if obj.type != 'MESH':
        return
    for p in obj.data.polygons:
        p.use_smooth = True

def make_material(name, base_color, roughness=0.60, metallic=0.0,
                  subsurface=0.0, specular=0.45, accent_color=None,
                  noise_scale=18.0, bump_strength=0.08, ao_dark=0.45):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = specular
    if subsurface > 0.0 and 'Subsurface Weight' in bsdf.inputs:
        bsdf.inputs['Subsurface Weight'].default_value = subsurface
        if 'Subsurface Scale' in bsdf.inputs:
            bsdf.inputs['Subsurface Scale'].default_value = 0.02
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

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
            max(0.0, base_color[0] * 0.70),
            max(0.0, base_color[1] * 0.72),
            max(0.0, base_color[2] * 0.66),
            1.0
        )

    mix_noise = nt.nodes.new('ShaderNodeMix')
    mix_noise.data_type = 'RGBA'
    mix_noise.inputs['A'].default_value = base_color
    mix_noise.inputs['B'].default_value = accent_color
    nt.links.new(noise.outputs['Fac'], mix_noise.inputs['Factor'])

    dark_color = (
        base_color[0] * ao_dark,
        base_color[1] * ao_dark * 0.94,
        base_color[2] * ao_dark * 1.04,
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
        bump.inputs['Distance'].default_value = 0.009
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat

def create_materials():
    mats = {}
    # Dark gray-green goblin skin
    mats['skin'] = make_material('M_SG_Skin', (0.18, 0.34, 0.14, 1.0), 0.56, subsurface=0.12,
                                 accent_color=(0.25, 0.42, 0.17, 1.0), noise_scale=14.0, bump_strength=0.04, ao_dark=0.40)
    mats['brow'] = make_material('M_SG_Brow', (0.08, 0.16, 0.06, 1.0), 0.70, bump_strength=0.06)
    mats['sclera'] = make_material('M_SG_Sclera', (0.96, 0.90, 0.72, 1.0), 0.16, specular=0.75, bump_strength=0.0, ao_dark=0.85)
    mats['iris'] = make_material('M_SG_Iris', (0.95, 0.52, 0.04, 1.0), 0.12, specular=0.85, bump_strength=0.0, ao_dark=0.75)
    mats['pupil'] = make_material('M_SG_Pupil', (0.02, 0.02, 0.03, 1.0), 0.08, specular=0.90, bump_strength=0.0, ao_dark=1.0)
    mats['teeth'] = make_material('M_SG_Teeth', (0.90, 0.85, 0.68, 1.0), 0.30, bump_strength=0.02, ao_dark=0.70)
    mats['mouth'] = make_material('M_SG_Mouth', (0.34, 0.06, 0.08, 1.0), 0.50, bump_strength=0.02, ao_dark=0.38)
    # Dirty rag cloth & rough leather straps
    mats['rag'] = make_material('M_SG_Rag', (0.28, 0.24, 0.18, 1.0), 0.86,
                                accent_color=(0.18, 0.15, 0.11, 1.0), noise_scale=28.0, bump_strength=0.11)
    mats['leather'] = make_material('M_SG_Leather', (0.22, 0.12, 0.06, 1.0), 0.68,
                                    accent_color=(0.32, 0.18, 0.09, 1.0), noise_scale=24.0, bump_strength=0.10)
    # Scrap wood planks (2 tones for plank variety)
    mats['wood_a'] = make_material('M_SG_WoodA', (0.29, 0.17, 0.08, 1.0), 0.76,
                                   accent_color=(0.18, 0.10, 0.05, 1.0), noise_scale=18.0, bump_strength=0.12)
    mats['wood_b'] = make_material('M_SG_WoodB', (0.21, 0.13, 0.07, 1.0), 0.80,
                                   accent_color=(0.13, 0.08, 0.04, 1.0), noise_scale=22.0, bump_strength=0.12)
    # Rusted iron (bucket helmet, iron pot bottom, scrap mace head)
    mats['rust_iron'] = make_material('M_SG_RustIron', (0.28, 0.27, 0.28, 1.0), 0.52, metallic=0.78,
                                      accent_color=(0.46, 0.20, 0.08, 1.0), noise_scale=20.0, bump_strength=0.12)
    mats['dark_iron'] = make_material('M_SG_DarkIron', (0.18, 0.19, 0.21, 1.0), 0.44, metallic=0.85,
                                      accent_color=(0.34, 0.16, 0.07, 1.0), noise_scale=24.0, bump_strength=0.10)
    # Bone skull & tattered feather
    mats['bone'] = make_material('M_SG_Bone', (0.86, 0.81, 0.68, 1.0), 0.48,
                                 accent_color=(0.66, 0.60, 0.46, 1.0), noise_scale=18.0, bump_strength=0.06)
    mats['feather'] = make_material('M_SG_Feather', (0.68, 0.18, 0.10, 1.0), 0.74,
                                    accent_color=(0.44, 0.10, 0.06, 1.0), noise_scale=26.0, bump_strength=0.06)
    return mats

def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

def add_loft_mesh(name, rings, cap_start=True, cap_end=True, col=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vert_rings = [[bm.verts.new(p) for p in ring] for ring in rings]
    bm.verts.ensure_lookup_table()
    n_rings, n_seg = len(vert_rings), len(vert_rings[0])
    for i in range(n_rings - 1):
        r0, r1 = vert_rings[i], vert_rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try: bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError: pass
    if cap_start and n_seg >= 3:
        vc = bm.verts.new(sum((v.co for v in vert_rings[0]), Vector((0, 0, 0))) / n_seg)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try: bm.faces.new((vert_rings[0][jn], vert_rings[0][j], vc))
            except ValueError: pass
    if cap_end and n_seg >= 3:
        vc = bm.verts.new(sum((v.co for v in vert_rings[-1]), Vector((0, 0, 0))) / n_seg)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try: bm.faces.new((vert_rings[-1][j], vert_rings[-1][jn], vc))
            except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col); set_smooth(obj)
    if mat: assign_mat(obj, mat)
    return obj

def make_ring(center, rx, ry, n=14, rot_euler=(0, 0, 0)):
    rot = Euler(rot_euler, 'XYZ').to_matrix()
    return [Vector(center) + rot @ Vector((math.cos(2*math.pi*i/n)*rx, math.sin(2*math.pi*i/n)*ry, 0.0)) for i in range(n)]

def add_ellipsoid(name, loc, scale, rot=(0, 0, 0), seg=12, ring=8, col=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc; obj.rotation_euler = rot
    link_obj(obj, col); set_smooth(obj)
    if mat: assign_mat(obj, mat)
    return obj

def add_tube(name, points, radii, n_seg=10, col=None, mat=None, cap_start=True, cap_end=True):
    rings = []
    for idx, p in enumerate(points):
        p = Vector(p)
        if idx == 0: tangent = (Vector(points[1]) - p).normalized()
        elif idx == len(points) - 1: tangent = (p - Vector(points[idx - 1])).normalized()
        else: tangent = (Vector(points[idx + 1]) - Vector(points[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((0, 1, 0))
        side = tangent.cross(up).normalized()
        up2 = side.cross(tangent).normalized()
        r = radii[idx]
        rx, ry = (r[0], r[1]) if isinstance(r, (tuple, list)) else (r, r)
        rings.append([p + side*(math.cos(2*math.pi*j/n_seg)*rx) + up2*(math.sin(2*math.pi*j/n_seg)*ry) for j in range(n_seg)])
    return add_loft_mesh(name, rings, cap_start=cap_start, cap_end=cap_end, col=col, mat=mat)

def add_plank(name, center, width, thickness, height, rot_euler=(0, 0, 0), notch_side=0, warp=0.015, col=None, mat=None):
    """Build a thick weathered scrap wood plank with bevelled edges, slight warp and optional battle notch."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)
    for v in bm.verts:
        x = v.co.x * width
        y = v.co.y * thickness
        z = v.co.z * height
        # Slight organic warp & rough edges
        y += warp * math.sin((z / max(0.01, height)) * math.pi)
        if notch_side != 0 and abs(z - height * 0.15) < height * 0.12 and (x * notch_side > width * 0.25):
            x -= notch_side * width * 0.18
        v.co = Vector((x, y, z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot_euler
    link_obj(obj, col); set_smooth(obj)
    if mat: assign_mat(obj, mat)
    return obj

def build_scrap_guard_body(col, mats):
    """Stocky, hunched-forward goblin body (stable low triangular silhouette, ~1.05m tall)."""
    parts = []
    # Hunched-forward head (center around Y=-0.09, Z=0.80)
    head_rings = [
        make_ring((0, -0.07, 0.65), 0.10, 0.11, 18),
        make_ring((0, -0.09, 0.70), 0.17, 0.16, 18),
        make_ring((0, -0.09, 0.77), 0.215, 0.195, 18),
        make_ring((0, -0.08, 0.84), 0.225, 0.20, 18),
        make_ring((0, -0.06, 0.91), 0.195, 0.185, 18),
        make_ring((0, -0.05, 0.97), 0.145, 0.145, 18),
        make_ring((0, -0.05, 1.00), 0.06, 0.06, 18),
    ]
    parts.append(add_loft_mesh('SG_Head', head_rings, col=col, mat=mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'SG_Cheek_{s}', (s*0.125, -0.19, 0.76), (0.090, 0.080, 0.068), seg=12, ring=8, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('SG_Chin', (0, -0.20, 0.68), (0.095, 0.085, 0.058), (0.2, 0, 0), 12, 8, col, mats['skin']))

    # Prominent bulbous hooked nose peeking under bucket rim!
    nose_pts = [(0, -0.25, 0.82), (0, -0.33, 0.80), (0, -0.39, 0.765), (0, -0.405, 0.735), (0, -0.37, 0.715)]
    parts.append(add_tube('SG_Nose', nose_pts, [(0.044, 0.042), (0.048, 0.046), (0.044, 0.040), (0.034, 0.030), (0.018, 0.016)], 12, col, mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'SG_Nostril_{s}', (s*0.036, -0.315, 0.745), (0.032, 0.034, 0.026), col=col, mat=mats['skin']))

    # Stocky swept-back ears peeking out beneath the bucket helmet!
    for s in (-1, 1):
        ear_pts = [(s*0.19, -0.06, 0.79), (s*0.30, -0.02, 0.81), (s*0.42, 0.04, 0.835), (s*0.51, 0.09, 0.855)]
        parts.append(add_tube(f'SG_Ear_{s}', ear_pts, [(0.042, 0.060), (0.036, 0.052), (0.026, 0.038), (0.012, 0.016)], 12, col, mats['skin']))

    # Hunched stocky muscular torso (pelvis at Z=0.36, leaning forward toward head)
    torso_rings = [
        make_ring((0, 0.02, 0.32), 0.145, 0.125, 16),
        make_ring((0, 0.01, 0.40), 0.178, 0.150, 16),
        make_ring((0, -0.01, 0.49), 0.185, 0.158, 16),
        make_ring((0, -0.03, 0.58), 0.215, 0.170, 16),
        make_ring((0, -0.05, 0.66), 0.205, 0.160, 16),
        make_ring((0, -0.06, 0.72), 0.125, 0.115, 16),
    ]
    parts.append(add_loft_mesh('SG_Torso', torso_rings, col=col, mat=mats['skin']))
    # Hunched upper back hump
    parts.append(add_ellipsoid('SG_Hump', (0, 0.08, 0.62), (0.18, 0.13, 0.14), (0.3, 0, 0), 12, 8, col, mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'SG_Delt_{s}', (s*0.23, -0.03, 0.61), (0.088, 0.085, 0.082), seg=12, ring=8, col=col, mat=mats['skin']))

    # Short stocky Left Arm (+X, gripping shield handle in front!)
    l_arm = [(0.22, -0.03, 0.60), (0.27, -0.14, 0.51), (0.24, -0.26, 0.46), (0.14, -0.35, 0.46)]
    parts.append(add_tube('SG_Arm_L', l_arm, [0.072, 0.066, 0.068, 0.058], 12, col, mats['skin']))
    parts.append(add_ellipsoid('SG_Hand_L', (0.12, -0.37, 0.46), (0.062, 0.065, 0.058), seg=10, ring=8, col=col, mat=mats['skin']))

    # Short stocky Right Arm (-X, holding scrap mace tucked behind shield!)
    r_arm = [(-0.22, -0.03, 0.60), (-0.30, -0.05, 0.50), (-0.33, -0.12, 0.42), (-0.32, -0.20, 0.39)]
    parts.append(add_tube('SG_Arm_R', r_arm, [0.072, 0.066, 0.068, 0.058], 12, col, mats['skin']))
    parts.append(add_ellipsoid('SG_Hand_R', (-0.32, -0.22, 0.39), (0.062, 0.065, 0.058), seg=10, ring=8, col=col, mat=mats['skin']))

    # Wide sturdy short legs (planted wide for stable triangular tank silhouette)
    for s in (-1, 1):
        leg_pts = [(s*0.12, 0.02, 0.36), (s*0.165, -0.02, 0.24), (s*0.175, 0.00, 0.14), (s*0.180, -0.01, 0.06)]
        parts.append(add_tube(f'SG_Leg_{s}', leg_pts, [0.088, 0.076, 0.066, 0.056], 12, col, mats['skin']))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = 'SG_Body'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'; remesh.voxel_size = 0.010; remesh.use_smooth_shade = True
    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.55; smooth.iterations = 6
    bpy.ops.object.modifier_apply(modifier=remesh.name)
    bpy.ops.object.modifier_apply(modifier=smooth.name)

    # Decimate cleanly to ~2,400 tris so total scene stays well under 8,000 tris
    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'; dec.ratio = 0.062
    bpy.ops.object.modifier_apply(modifier=dec.name)
    set_smooth(body); assign_mat(body, mats['skin'])
    return body

def build_face_and_rags(col, mats):
    """Build single exposed wary eye (right side -X peek), grim mouth, dirty rag cloak, straps & heavy boots."""
    objs = []
    # Both eyes exist, left eye (+X) is mostly covered by tilted rusted bucket rim, right eye (-X) peeks out warily!
    for s in (-1, 1):
        objs.append(add_ellipsoid(f'SG_Sclera_{s}', (s*0.082, -0.255, 0.815), (0.048, 0.040, 0.046), (0, 0, -s*0.12), 10, 8, col, mats['sclera']))
        objs.append(add_ellipsoid(f'SG_Iris_{s}', (s*0.079, -0.288, 0.815), (0.028, 0.014, 0.030), (0, 0, -s*0.12), 8, 6, col, mats['iris']))
        objs.append(add_ellipsoid(f'SG_Pupil_{s}', (s*0.078, -0.298, 0.815), (0.014, 0.008, 0.016), (0, 0, -s*0.12), 8, 5, col, mats['pupil']))
        objs.append(add_ellipsoid(f'SG_HL_{s}', (s*0.070 + 0.009, -0.301, 0.826), (0.006, 0.005, 0.006), seg=6, ring=5, col=col, mat=mats['teeth']))
        brow_pts = [(s*0.02, -0.292, 0.850), (s*0.082, -0.296, 0.864), (s*0.145, -0.275, 0.872)]
        objs.append(add_tube(f'SG_Brow_{s}', brow_pts, [(0.020, 0.016), (0.022, 0.017), (0.012, 0.010)], 7, col, mats['brow']))

    # Gritting cautious mouth + fangs
    objs.append(add_ellipsoid('SG_MouthBG', (0, -0.245, 0.715), (0.105, 0.038, 0.022), (0.1, 0, 0), 10, 6, col, mats['mouth']))
    for s in (-1, 1):
        objs.append(add_tube(f'SG_Fang_{s}', [(s*0.068, -0.268, 0.695), (s*0.072, -0.282, 0.722), (s*0.075, -0.285, 0.742)], [0.015, 0.010, 0.002], 6, col, mats['teeth']))

    # Dirty tattered rag tunic / shoulder drape
    rag_rings = [
        make_ring((0, 0.01, 0.34), 0.195, 0.165, 16),
        make_ring((0, -0.01, 0.45), 0.205, 0.175, 16),
        make_ring((0, -0.03, 0.57), 0.228, 0.185, 16),
        make_ring((0, -0.05, 0.67), 0.215, 0.168, 16),
    ]
    objs.append(add_loft_mesh('SG_RagTunic', rag_rings, True, False, col, mats['rag']))

    # Rough leather belt & cross strap
    belt_rings = [
        make_ring((0, 0.01, 0.36), 0.205, 0.175, 16),
        make_ring((0, 0.01, 0.40), 0.212, 0.180, 16),
        make_ring((0, 0.01, 0.43), 0.208, 0.176, 16),
    ]
    objs.append(add_loft_mesh('SG_Belt', belt_rings, False, False, col, mats['leather']))
    objs.append(add_tube('SG_Strap', [(-0.16, -0.17, 0.66), (0.0, -0.20, 0.54), (0.17, -0.16, 0.41)], [(0.028, 0.012)]*3, 8, col, mats['leather']))

    # Heavy stubby boots (flat sole at Z=0)
    for s in (-1, 1):
        objs.append(add_tube(f'SG_BootShin_{s}', [(s*0.175, 0.00, 0.18), (s*0.180, -0.01, 0.06)], [0.082, 0.072], 10, col, mats['leather']))
        foot = add_ellipsoid(f'SG_BootFoot_{s}', (s*0.185, -0.072, 0.052), (0.092, 0.138, 0.054), (0, 0, -s*0.18), 12, 8, col, mats['leather'])
        bm = bmesh.new(); bm.from_mesh(foot.data)
        mw = foot.matrix_world; inv = mw.inverted()
        for v in bm.verts:
            wv = mw @ v.co
            if wv.z < 0.0: wv.z = 0.0; v.co = inv @ wv
        bm.to_mesh(foot.data); bm.free()
        objs.append(foot)

    return objs

def build_independent_bucket_helmet(col, mats):
    """Upside-down battered rusted iron bucket helmet covering left eye, with rim notch + tattered feather!"""
    parts = []
    # Tilted slightly toward +X (left eye) so right eye (-X) peeks out warily!
    rot_h = (math.radians(8), math.radians(16), math.radians(-8))
    c_base = Vector((0.02, -0.08, 0.84))
    rot_m = Euler(rot_h, 'XYZ').to_matrix()

    rings = []
    specs = [(0.0, 0.255, 0.240), (0.06, 0.245, 0.232), (0.14, 0.228, 0.218), (0.22, 0.205, 0.198), (0.27, 0.185, 0.180)]
    for z_off, rx, ry in specs:
        ring = []
        for i in range(18):
            a = 2.0 * math.pi * i / 18
            # Add battered dent & eye-peek cutout on front-right (-X, -Y)
            r_dent = 1.0 + 0.04 * math.sin(a * 3.0 + z_off * 12.0)
            z_cut = z_off
            if z_off < 0.02 and -2.4 < (a - math.pi) < -0.5:
                z_cut += 0.055  # broken rim notch revealing wary right eye!
            p = c_base + rot_m @ Vector((math.cos(a)*rx*r_dent, math.sin(a)*ry*r_dent, z_cut))
            ring.append(p)
        rings.append(ring)
    parts.append(add_loft_mesh('H_Bucket', rings, cap_start=False, cap_end=True, col=col, mat=mats['rust_iron']))

    # Iron hoop bands around bucket
    for zb, rb in ((0.08, 0.248), (0.20, 0.214)):
        ring_a = [c_base + rot_m @ Vector((math.cos(2*math.pi*i/16)*rb, math.sin(2*math.pi*i/16)*rb, zb)) for i in range(16)]
        ring_b = [c_base + rot_m @ Vector((math.cos(2*math.pi*i/16)*rb, math.sin(2*math.pi*i/16)*rb, zb+0.026)) for i in range(16)]
        parts.append(add_loft_mesh(f'H_Band_{zb:.2f}', [ring_a, ring_b], False, False, col, mats['dark_iron']))

    # Tattered feather stuck into bucket top-side!
    f_pts = [
        c_base + rot_m @ Vector((-0.14, 0.04, 0.22)),
        c_base + rot_m @ Vector((-0.20, 0.08, 0.34)),
        c_base + rot_m @ Vector((-0.24, 0.13, 0.44)),
        c_base + rot_m @ Vector((-0.26, 0.18, 0.51)),
    ]
    parts.append(add_tube('H_Feather', f_pts, [(0.008, 0.015), (0.012, 0.036), (0.010, 0.028), (0.003, 0.006)], 8, col, mats['feather']))

    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    helmet = bpy.context.active_object
    helmet.name = 'ScrapGuard_Helmet'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return helmet

def build_independent_scrap_shield(col, mats):
    """
    Massive irregular scrap shield (~60% visual bulk, 0.78m wide x 0.86m tall, thick & heavy)
    positioned in front of the goblin (Y ~ -0.44, Z ~ 0.46):
      - 5 uneven weathered planks with notches & warp
      - Half rusted iron pot bottom bolted onto lower-left
      - Metal patches, rough iron nails, leather straps
      - Crooked tribal skull trophy nailed to front!
    """
    parts = []
    cy = -0.44
    cz = 0.46

    # 5 uneven vertical planks forming an irregular chunky silhouette (NOT a rectangle!)
    plank_specs = [
        (-0.28, cz - 0.03, 0.15, 0.048, 0.72, (0.02, 0.06, 0.08), -1, mats['wood_a']),
        (-0.14, cz + 0.04, 0.16, 0.052, 0.84, (-0.01, -0.02, 0.03), 0, mats['wood_b']),
        ( 0.01, cz + 0.06, 0.17, 0.054, 0.88, (0.01, 0.02, 0.00), 1, mats['wood_a']),
        ( 0.16, cz + 0.01, 0.16, 0.050, 0.80, (-0.02, -0.04, -0.04), 0, mats['wood_b']),
        ( 0.29, cz - 0.06, 0.14, 0.046, 0.66, (0.03, -0.08, -0.09), 1, mats['wood_a']),
    ]
    for idx, (px, pz, pw, pt, ph, prot, notch, mat) in enumerate(plank_specs):
        parts.append(add_plank(f'SH_Plank_{idx}', (px, cy + abs(px)*0.12, pz), pw, pt, ph, prot, notch, 0.018, col, mat))

    # 2 Heavy horizontal cross-beams on back + leather straps
    for zb in (cz - 0.20, cz + 0.18):
        parts.append(add_plank(f'SH_Beam_{zb:.2f}', (0.0, cy + 0.055, zb), 0.64, 0.035, 0.085, (0, 0, 0), 0, 0.0, col, mats['leather']))
    # Rear grip handle for Left Hand (+X = 0.12, Y = -0.37, Z = 0.46)
    parts.append(add_tube('SH_Grip', [(0.12, cy + 0.05, cz - 0.12), (0.12, cy + 0.10, cz), (0.12, cy + 0.05, cz + 0.12)], [0.020, 0.022, 0.020], 8, col, mats['leather']))

    # Half Rusted Iron Pot Bottom bolted onto lower-left (+X) of shield face!
    pot = add_ellipsoid('SH_PotBottom', (0.14, cy - 0.035, cz - 0.12), (0.22, 0.065, 0.22), (0.08, -0.15, -0.1), 14, 8, col, mats['rust_iron'])
    # Flatten back half of pot so it sits flush on planks
    bm = bmesh.new(); bm.from_mesh(pot.data)
    for v in bm.verts:
        if v.co.y > 0.0: v.co.y = 0.0
    bm.to_mesh(pot.data); bm.free()
    parts.append(pot)

    # Irregular metal patch on upper-right (-X)
    parts.append(add_plank('SH_Patch', (-0.18, cy - 0.032, cz + 0.22), 0.20, 0.022, 0.16, (0.04, 0.18, 0.06), 0, 0.008, col, mats['dark_iron']))

    # Rough iron nails / studs across shield
    nail_pts = [(-0.24, cz+0.26), (-0.12, cz+0.26), (0.10, cz-0.02), (0.24, cz-0.08), (0.02, cz-0.24), (-0.22, cz-0.18)]
    for idx, (nx, nz) in enumerate(nail_pts):
        parts.append(add_ellipsoid(f'SH_Nail_{idx}', (nx, cy - 0.048 + abs(nx)*0.10, nz), (0.016, 0.014, 0.016), seg=6, ring=5, col=col, mat=mats['dark_iron']))

    # CROOKED TRIBAL SKULL TROPHY nailed to upper-center of shield!
    sk_c = Vector((-0.02, cy - 0.065, cz + 0.12))
    sk_rot = (math.radians(-6), math.radians(18), math.radians(-8))  # crooked tilted look!
    sk_m = Euler(sk_rot, 'XYZ').to_matrix()
    parts.append(add_ellipsoid('SH_Skull_Cranium', sk_c, (0.105, 0.075, 0.095), sk_rot, 12, 8, col, mats['bone']))
    parts.append(add_ellipsoid('SH_Skull_Jaw', sk_c + sk_m @ Vector((0, -0.01, -0.085)), (0.068, 0.055, 0.052), sk_rot, 10, 6, col, mats['bone']))
    # Dark sunken eye sockets & nose cavity on skull
    for sx in (-0.042, 0.042):
        parts.append(add_ellipsoid(f'SH_Skull_Eye_{sx:.2f}', sk_c + sk_m @ Vector((sx, -0.062, 0.005)), (0.026, 0.020, 0.028), sk_rot, 8, 6, col, mats['pupil']))
    parts.append(add_ellipsoid('SH_Skull_Nose', sk_c + sk_m @ Vector((0, -0.068, -0.032)), (0.014, 0.016, 0.020), sk_rot, 6, 5, col, mats['pupil']))
    # Iron nail driven right through skull forehead!
    parts.append(add_ellipsoid('SH_Skull_Nail', sk_c + sk_m @ Vector((0, -0.072, 0.058)), (0.015, 0.022, 0.015), sk_rot, 6, 5, col, mats['dark_iron']))

    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    shield = bpy.context.active_object
    shield.name = 'ScrapGuard_Shield'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return shield

def build_independent_scrap_mace(col, mats):
    """Short, chunky one-handed scrap spiked mace held in Right Hand (-0.32, -0.22, 0.39), tucked behind shield."""
    parts = []
    gx, gy, gz = -0.32, -0.22, 0.39
    # Short wooden handle extending upward-slightly-outward
    parts.append(add_tube('M_Handle', [(gx, gy, gz - 0.10), (gx, gy, gz + 0.24)], [0.022, 0.026], 8, col, mats['wood_a']))
    parts.append(add_ellipsoid('M_Pommel', (gx, gy, gz - 0.11), (0.032, 0.032, 0.026), seg=8, ring=6, col=col, mat=mats['dark_iron']))
    # Irregular chunky scrap iron head
    head = add_ellipsoid('M_Head', (gx, gy, gz + 0.30), (0.088, 0.082, 0.092), (0.2, 0.3, 0.1), 10, 7, col, mats['rust_iron'])
    bm = bmesh.new(); bm.from_mesh(head.data)
    for i, v in enumerate(bm.verts):
        v.co *= (0.88 + 0.24 * ((i * 7) % 5) / 4.0)
    bm.to_mesh(head.data); bm.free()
    parts.append(head)
    # 5 rough iron spikes protruding from mace head
    spike_dirs = [(1, 0, 0.2), (-1, 0, 0.2), (0, -1, 0.2), (0, 1, 0.2), (0, 0, 1)]
    for idx, d in enumerate(spike_dirs):
        dv = Vector(d).normalized()
        p0 = Vector((gx, gy, gz + 0.30)) + dv * 0.06
        p1 = Vector((gx, gy, gz + 0.30)) + dv * 0.155
        parts.append(add_tube(f'M_Spike_{idx}', [p0, p1], [0.018, 0.003], 6, col, mats['dark_iron']))

    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    mace = bpy.context.active_object
    mace.name = 'ScrapGuard_Mace'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return mace

def bake_character_atlas(char_mesh):
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    bpy.context.view_layer.objects.active = char_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    tex_path = os.path.join(OUT_DIR, 'goblin_scrap_guard_basecolor_512.png')
    img = bpy.data.images.new('goblin_scrap_guard_basecolor_512', width=512, height=512, alpha=False)
    for mat in char_mesh.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            tn = nt.nodes.new('ShaderNodeTexImage')
            tn.image = img; tn.select = True; nt.nodes.active = tn

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')
    img.filepath_raw = tex_path; img.file_format = 'PNG'; img.save()

    atlas_mat = bpy.data.materials.new('M_ScrapGuard_Atlas')
    atlas_mat.use_nodes = True
    nt = atlas_mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.62
    char_mesh.data.materials.clear()
    char_mesh.data.materials.append(atlas_mat)
    return tex_path

def build_rig_and_bind(char_mesh, helmet_obj, shield_obj, mace_obj):
    arm_data = bpy.data.armatures.new('ScrapGuard_Rig')
    arm_obj = bpy.data.objects.new('ScrapGuard_Rig', arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False):
        b = eb.new(name); b.head = Vector(head); b.tail = Vector(tail)
        if parent: b.parent = parent; b.use_connect = connected
        return b

    root   = add_bone('Root', (0, 0, 0.0), (0, 0, 0.14))
    pelvis = add_bone('Pelvis', (0, 0.01, 0.36), (0, 0.0, 0.46), root)
    spine  = add_bone('Spine', (0, 0.0, 0.46), (0, -0.05, 0.66), pelvis, True)
    neck   = add_bone('Neck', (0, -0.05, 0.66), (0, -0.07, 0.72), spine, True)
    head   = add_bone('Head', (0, -0.07, 0.72), (0, -0.07, 0.98), neck, True)
    # Independent Helmet bone
    add_bone('Helmet', (0.02, -0.08, 0.84), (0.02, -0.08, 1.12), head)
    add_bone('Ear_L', (0.19, -0.06, 0.79), (0.50, 0.08, 0.85), head)
    add_bone('Ear_R', (-0.19, -0.06, 0.79), (-0.50, 0.08, 0.85), head)

    # Left Arm (+X) + Independent Shield_L bone
    sh_l   = add_bone('UpperArm_L', (0.22, -0.03, 0.60), (0.26, -0.18, 0.49), spine)
    fa_l   = add_bone('ForeArm_L', (0.26, -0.18, 0.49), (0.12, -0.37, 0.46), sh_l, True)
    hand_l = add_bone('Hand_L', (0.12, -0.37, 0.46), (0.06, -0.42, 0.46), fa_l, True)
    add_bone('Shield_L', (0.0, -0.44, 0.46), (0.0, -0.44, 0.82), hand_l)

    # Right Arm (-X) + Independent Weapon_R bone
    sh_r   = add_bone('UpperArm_R', (-0.22, -0.03, 0.60), (-0.31, -0.08, 0.46), spine)
    fa_r   = add_bone('ForeArm_R', (-0.31, -0.08, 0.46), (-0.32, -0.22, 0.39), sh_r, True)
    hand_r = add_bone('Hand_R', (-0.32, -0.22, 0.39), (-0.34, -0.28, 0.38), fa_r, True)
    add_bone('Weapon_R', (-0.32, -0.22, 0.39), (-0.32, -0.22, 0.72), hand_r)

    # Sturdy wide Legs
    th_l = add_bone('Thigh_L', (0.12, 0.02, 0.36), (0.17, -0.01, 0.18), pelvis)
    shn_l = add_bone('Shin_L', (0.17, -0.01, 0.18), (0.18, -0.01, 0.05), th_l, True)
    add_bone('Foot_L', (0.18, -0.01, 0.05), (0.185, -0.15, 0.03), shn_l, True)

    th_r = add_bone('Thigh_R', (-0.12, 0.02, 0.36), (-0.17, -0.01, 0.18), pelvis)
    shn_r = add_bone('Shin_R', (-0.17, -0.01, 0.18), (-0.18, -0.01, 0.05), th_r, True)
    add_bone('Foot_R', (-0.18, -0.01, 0.05), (-0.185, -0.15, 0.03), shn_r, True)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Clean procedural skinning for character body
    bone_segs = {}
    for b in arm_data.bones:
        if b.name in ('Root', 'Helmet', 'Shield_L', 'Weapon_R'): continue
        bone_segs[b.name] = (b.head_local.copy(), b.tail_local.copy())
        char_mesh.vertex_groups.new(name=b.name)

    def dist_seg(p, a, b):
        ab = b - a; l2 = ab.length_squared
        if l2 < 1e-8: return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab*t)).length

    for v in char_mesh.data.vertices:
        p = v.co
        dists = []
        for bname, (a, b) in bone_segs.items():
            d = dist_seg(p, a, b)
            if bname == 'Ear_L' and p.x < 0.20: d += 0.5
            if bname == 'Ear_R' and p.x > -0.20: d += 0.5
            if bname == 'Head' and p.z > 0.67 and abs(p.x) < 0.23: d *= 0.62
            if ('Arm' in bname or 'Hand' in bname) and abs(p.x) < 0.18: d += 0.35
            dists.append((d, bname))
        dists.sort(key=lambda x: x[0])
        top = dists[:2]
        if top[0][0] < 1e-5:
            char_mesh.vertex_groups[top[0][1]].add([v.index], 1.0, 'REPLACE')
        else:
            w0 = 1.0 / (top[0][0]**2.6 + 1e-5)
            w1 = 1.0 / (top[1][0]**2.6 + 1e-5)
            s = w0 + w1
            char_mesh.vertex_groups[top[0][1]].add([v.index], w0/s, 'REPLACE')
            if w1/s > 0.08:
                char_mesh.vertex_groups[top[1][1]].add([v.index], w1/s, 'REPLACE')

    char_mesh.parent = arm_obj
    char_mesh.modifiers.new('Armature', 'ARMATURE').object = arm_obj

    def bind_rigid(obj, bone_name):
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
        obj.parent = arm_obj
        obj.matrix_parent_inverse = arm_obj.matrix_world.inverted()
        obj.modifiers.new('Armature', 'ARMATURE').object = arm_obj

    bind_rigid(helmet_obj, 'Helmet')
    bind_rigid(shield_obj, 'Shield_L')
    bind_rigid(mace_obj, 'Weapon_R')
    return arm_obj

def world_rot_to_bone_quat(arm_obj, bone_name, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    bone = arm_obj.data.bones[bone_name]
    M = bone.matrix_local.to_3x3()
    R_w = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_matrix()
    return (M.transposed() @ R_w @ M).to_quaternion()

def world_loc_to_bone_loc(arm_obj, bone_name, wx=0.0, wy=0.0, wz=0.0):
    bone = arm_obj.data.bones[bone_name]
    M = bone.matrix_local.to_3x3()
    return M.transposed() @ Vector((wx, wy, wz))

def create_scrap_guard_animations(arm_obj):
    """7 biomechanically stable In-place animations: Idle, Walk, Run, Defend, Attack, Hit, Death."""
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')
    pb = arm_obj.pose.bones
    for b in pb: b.rotation_mode = 'QUATERNION'

    def reset_pose():
        for b in pb:
            b.location = (0.0, 0.0, 0.0)
            b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    def set_wrot(name, rx=0.0, ry=0.0, rz=0.0):
        if name in pb: pb[name].rotation_quaternion = world_rot_to_bone_quat(arm_obj, name, rx, ry, rz)

    def set_wloc(name, wx=0.0, wy=0.0, wz=0.0):
        if name in pb: pb[name].location = world_loc_to_bone_loc(arm_obj, name, wx, wy, wz)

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
        strip.action_frame_start = 1; strip.action_frame_end = frame_end
        arm_obj.animation_data.action = None
        return act

    def set_guard_stance(breath=0.0, head_yaw=0.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.012 + 0.008*breath)
        set_wrot('Pelvis', 3.0, 0.0, 0.0)
        set_wrot('Spine', 5.0 - 2.5*breath, 0.0, 0.0)
        set_wrot('Head', -4.0 + 2.0*breath, 0.0, head_yaw)
        set_wrot('Helmet', -1.5*breath, 0.0, 0.0)
        knee = 16.0 - 3.0*breath; thigh = -knee*0.55; foot = -(thigh + knee)
        set_wrot('Thigh_L', thigh, 0, 0); set_wrot('Shin_L', knee, 0, 0); set_wrot('Foot_L', foot, 0, 0)
        set_wrot('Thigh_R', thigh, 0, 0); set_wrot('Shin_R', knee, 0, 0); set_wrot('Foot_R', foot, 0, 0)
        # Shield steady in front with gentle breathing bob; Mace tucked behind right side of shield
        set_wrot('UpperArm_L', -2.0*breath, 0, 0)
        set_wrot('UpperArm_R', 2.0*breath, 0, 0)

    # 1. IDLE (1..60, seamless wary breathing behind shield)
    def kf_idle():
        set_guard_stance(0.0, 0.0); key_all(1)
        set_guard_stance(1.0, 8.0); key_all(16)
        set_guard_stance(0.1, 4.0); key_all(31)
        set_guard_stance(0.9, -9.0); key_all(46)
        set_guard_stance(0.0, 0.0); key_all(60)

    # 2. WALK (1..36, heavy steady shield-bearer march, zero sliding/leaning)
    def kf_walk():
        def contact(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, -0.022)
            set_wrot('Pelvis', 5.0, 0.0, 5.0*side)
            set_wrot('Spine', 7.0, 0.0, -6.0*side)
            set_wrot('Head', -8.0, 0.0, 2.0*side)
            if side > 0:
                set_wrot('Thigh_R', -22, 0, 0); set_wrot('Shin_R', 8, 0, 0);  set_wrot('Foot_R', 10, 0, 0)
                set_wrot('Thigh_L', 18, 0, 0);  set_wrot('Shin_L', 14, 0, 0); set_wrot('Foot_L', -14, 0, 0)
            else:
                set_wrot('Thigh_L', -22, 0, 0); set_wrot('Shin_L', 8, 0, 0);  set_wrot('Foot_L', 10, 0, 0)
                set_wrot('Thigh_R', 18, 0, 0);  set_wrot('Shin_R', 14, 0, 0); set_wrot('Foot_R', -14, 0, 0)
            set_wrot('UpperArm_R', 10*side, 0, 0)
        def passing(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.004)
            set_wrot('Pelvis', 4.0, 0, 0); set_wrot('Spine', 6.0, 0, 0); set_wrot('Head', -7.0, 0, 0)
            if side > 0:
                set_wrot('Thigh_R', -4, 0, 0);  set_wrot('Shin_R', 8, 0, 0);  set_wrot('Foot_R', -4, 0, 0)
                set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 34, 0, 0); set_wrot('Foot_L', -8, 0, 0)
            else:
                set_wrot('Thigh_L', -4, 0, 0);  set_wrot('Shin_L', 8, 0, 0);  set_wrot('Foot_L', -4, 0, 0)
                set_wrot('Thigh_R', -12, 0, 0); set_wrot('Shin_R', 34, 0, 0); set_wrot('Foot_R', -8, 0, 0)
        contact(1); key_all(1); passing(1); key_all(10); contact(-1); key_all(19); passing(-1); key_all(28); contact(1); key_all(36)

    # 3. RUN (1..24, heavy shield-raised ramming charge!)
    def kf_run():
        def stride(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, -0.032)
            set_wrot('Pelvis', 14, 0, 8*side); set_wrot('Spine', 16, 0, -8*side); set_wrot('Head', -22, 0, 0)
            if side > 0:
                set_wrot('Thigh_R', -34, 0, 0); set_wrot('Shin_R', 16, 0, 0); set_wrot('Foot_R', 12, 0, 0)
                set_wrot('Thigh_L', 26, 0, 0);  set_wrot('Shin_L', 32, 0, 0); set_wrot('Foot_L', -20, 0, 0)
            else:
                set_wrot('Thigh_L', -34, 0, 0); set_wrot('Shin_L', 16, 0, 0); set_wrot('Foot_L', 12, 0, 0)
                set_wrot('Thigh_R', 26, 0, 0);  set_wrot('Shin_R', 32, 0, 0); set_wrot('Foot_R', -20, 0, 0)
            set_wrot('UpperArm_L', -10, 0, 0)
            set_wrot('UpperArm_R', 16*side, 0, 0)
        def air(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.008)
            set_wrot('Pelvis', 12, 0, 0); set_wrot('Spine', 14, 0, 0); set_wrot('Head', -20, 0, 0)
            if side > 0:
                set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 16, 0, 0)
                set_wrot('Thigh_L', -16, 0, 0); set_wrot('Shin_L', 46, 0, 0)
            else:
                set_wrot('Thigh_L', -10, 0, 0); set_wrot('Shin_L', 16, 0, 0)
                set_wrot('Thigh_R', -16, 0, 0); set_wrot('Shin_R', 46, 0, 0)
            set_wrot('UpperArm_L', -10, 0, 0)
        stride(1); key_all(1); air(1); key_all(7); stride(-1); key_all(13); air(-1); key_all(19); stride(1); key_all(24)

    # 4. DEFEND (1..30, hunker low behind raised massive shield!)
    def kf_defend():
        set_guard_stance(); key_all(1)
        for f in (10, 22):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.02, -0.055)
            set_wrot('Pelvis', 8, 0, 0); set_wrot('Spine', 14, 0, 0); set_wrot('Head', -10, 0, 0)
            set_wrot('Thigh_L', -24, 0, 0); set_wrot('Shin_L', 42, 0, 0); set_wrot('Foot_L', -18, 0, 0)
            set_wrot('Thigh_R', -24, 0, 0); set_wrot('Shin_R', 42, 0, 0); set_wrot('Foot_R', -18, 0, 0)
            # Brace shield firmly forward & up, tuck mace tight behind
            set_wrot('UpperArm_L', -12, 0, 0)
            set_wrot('Shield_L', -6, 0, 0)
            set_wrot('UpperArm_R', 10, 0, 12)
            key_all(f)
        set_guard_stance(); key_all(30)

    # 5. ATTACK (1..36: peek mace out right side of shield -> twist torso & swing heavy mace -> tuck back behind shield!)
    def kf_attack():
        set_guard_stance(); key_all(1)
        # Frame 11: Wind-up — open shield slightly left, extend right arm & mace out to right side (-X)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.02, -0.024)
        set_wrot('Pelvis', 4, 0, -16); set_wrot('Spine', -4, 0, -18); set_wrot('Head', 4, 0, 30)
        set_wrot('Thigh_L', -16, 0, 0); set_wrot('Shin_L', 28, 0, 0); set_wrot('Foot_L', -12, 0, 0)
        set_wrot('Thigh_R', -12, 0, 0); set_wrot('Shin_R', 24, 0, 0); set_wrot('Foot_R', -12, 0, 0)
        set_wrot('UpperArm_L', 0, 0, 14)   # Shield shifts slightly left (+X) to clear strike
        set_wrot('UpperArm_R', -72, 0, -42); set_wrot('ForeArm_R', -24, 0, 0); set_wrot('Weapon_R', -16, 0, 0)
        key_all(11)
        # Frame 18: Heavy strike — torso whips forward-left, mace bashes out past right edge of shield!
        reset_pose()
        set_wloc('Pelvis', 0.0, -0.05, -0.036)
        set_wrot('Pelvis', 10, 0, 16); set_wrot('Spine', 16, 0, 20); set_wrot('Head', -18, 0, -32)
        set_wrot('Thigh_L', -24, 0, 0); set_wrot('Shin_L', 34, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', 10, 0, 0);  set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -18, 0, 0)
        set_wrot('UpperArm_L', 0, 0, 10)
        set_wrot('UpperArm_R', 26, 0, -20); set_wrot('ForeArm_R', 10, 0, 0); set_wrot('Weapon_R', 32, 0, 0)
        key_all(18)
        # Frame 24: Follow-through
        reset_pose()
        set_wloc('Pelvis', 0.0, -0.04, -0.038)
        set_wrot('Pelvis', 8, 0, 12); set_wrot('Spine', 12, 0, 16); set_wrot('Head', -14, 0, -24)
        set_wrot('Thigh_L', -20, 0, 0); set_wrot('Shin_L', 30, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', 8, 0, 0);   set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -16, 0, 0)
        set_wrot('UpperArm_R', 32, 0, -14); set_wrot('Weapon_R', 34, 0, 0)
        key_all(24)
        # Frame 36: Tuck mace back behind shield & recover
        set_guard_stance(); key_all(36)

    # 6. HIT (1..22, shield absorbs heavy blow, helmet rattles, body recoils & stabilizes)
    def kf_hit():
        set_guard_stance(); key_all(1)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.06, -0.03)
        set_wrot('Pelvis', -10, 0, 6); set_wrot('Spine', -14, 0, 8); set_wrot('Head', -12, 0, -10)
        set_wrot('Helmet', -14, 8, 0)
        set_wrot('Thigh_L', -14, 0, 0); set_wrot('Shin_L', 26, 0, 0); set_wrot('Foot_L', -12, 0, 0)
        set_wrot('Thigh_R', -12, 0, 0); set_wrot('Shin_R', 24, 0, 0); set_wrot('Foot_R', -12, 0, 0)
        set_wrot('Shield_L', -14, 0, 0)
        key_all(6)
        set_guard_stance(0.2, 0.0); key_all(14)
        set_guard_stance(); key_all(22)

    # 7. DEATH (1..42, heavy collapse backward with shield & mace falling naturally)
    def kf_death():
        set_guard_stance(); key_all(1)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.06, -0.04)
        set_wrot('Pelvis', -14, 0, 8); set_wrot('Spine', -18, 0, 8); set_wrot('Head', -16, 0, -10)
        set_wrot('Thigh_L', -18, 0, 0); set_wrot('Shin_L', 34, 0, 0); set_wrot('Foot_L', -16, 0, 0)
        set_wrot('Thigh_R', -14, 0, 0); set_wrot('Shin_R', 30, 0, 0); set_wrot('Foot_R', -16, 0, 0)
        key_all(10)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.20, -0.16)
        set_wrot('Pelvis', -52, 0, 10); set_wrot('Spine', -12, 0, 4); set_wrot('Head', -10, 0, -8)
        set_wrot('Thigh_L', 14, 0, 0); set_wrot('Shin_L', 38, 0, 0)
        set_wrot('Thigh_R', 18, 0, 0); set_wrot('Shin_R', 32, 0, 0)
        set_wrot('UpperArm_L', -24, -30, 0); set_wrot('UpperArm_R', -20, 35, 0)
        key_all(24)
        for f, st in ((36, 0.0), (42, 1.0)):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.34, -0.25 - 0.01*st)
            set_wrot('Pelvis', -84 - 2*st, 0, 10); set_wrot('Spine', 4, 0, 0); set_wrot('Head', 14 + 4*st, 0, 12)
            set_wrot('Helmet', 12, -10, 0)
            set_wrot('Thigh_L', 4, 0, 12); set_wrot('Shin_L', 12, 0, 0)
            set_wrot('Thigh_R', 8, 0, -12); set_wrot('Shin_R', 10, 0, 0)
            set_wrot('UpperArm_L', -12, -48, 0); set_wrot('UpperArm_R', -12, 48, 0)
            key_all(f)

    build_action('Idle',   60, kf_idle)
    build_action('Walk',   36, kf_walk)
    build_action('Run',    24, kf_run)
    build_action('Defend', 30, kf_defend)
    build_action('Attack', 36, kf_attack)
    build_action('Hit',    22, kf_hit)
    build_action('Death',  42, kf_death)
    bpy.ops.object.mode_set(mode='OBJECT')

def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.samples = 24; scene.cycles.use_denoising = True
    scene.render.resolution_x = 640; scene.render.resolution_y = 640

    world = bpy.data.worlds.new('SGWorld'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []
    def add_area(name, loc, rot, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA'); ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld); lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo); temp.append(lo)

    add_area('SG_Key', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.96, 0.90))
    add_area('SG_Fill', (-2.4, -1.8, 1.4), (70, 0, -55), 115, 2.2, (0.74, 0.86, 1.0))
    add_area('SG_Rim', (0.0, 2.4, 2.2), (125, 0, 0), 210, 1.4, (0.96, 0.98, 1.0))

    cam_d = bpy.data.cameras.new('SG_Cam'); cam_d.lens = 50
    cam = bpy.data.objects.new('SG_Cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam; temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    target = Vector((0.0, -0.10, 0.56))
    views = {
        'front': Vector((0.0, -2.55, 0.68)),
        'side':  Vector((-2.55, -0.10, 0.68)),
        'back':  Vector((0.0, 2.55, 0.72)),
        '45':    Vector((1.55, -2.15, 0.78)),
    }
    shots = [
        ('Idle',   1,  'front', 'sg_front.png'),
        ('Idle',   1,  '45',    'sg_45.png'),
        ('Idle',   1,  'side',  'sg_side.png'),
        ('Idle',   1,  'back',  'sg_back.png'),
        ('Attack', 18, '45',    'sg_attack_45.png'),
        ('Defend', 15, '45',    'sg_defend_45.png'),
    ]
    for act, frame, ang, fname in shots:
        cam.location = views[ang]
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        arm_obj.animation_data.action = bpy.data.actions[act]
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)

    arm_obj.animation_data.action = None
    for t in arm_obj.animation_data.nla_tracks: t.mute = False
    for o in temp: bpy.data.objects.remove(o, do_unlink=True)

def main():
    clear_scene()
    col = ensure_collection('Goblin_ScrapGuard')
    mats = create_materials()

    body = build_scrap_guard_body(col, mats)
    face_rags = build_face_and_rags(col, mats)
    helmet_obj = build_independent_bucket_helmet(col, mats)
    shield_obj = build_independent_scrap_shield(col, mats)
    mace_obj   = build_independent_scrap_mace(col, mats)

    # Join character body + face + rags into one mesh
    char_parts = [body] + face_rags
    bpy.ops.object.select_all(action='DESELECT')
    for o in char_parts: o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.active_object
    char_mesh.name = 'ScrapGuard_Character'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ground pivot Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    all_objs = [char_mesh, helmet_obj, shield_obj, mace_obj]
    if abs(min_z) > 1e-4:
        for o in all_objs: o.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        for o in all_objs: o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Bake 512x512 character BaseColor atlas
    bake_character_atlas(char_mesh)

    # Rig & animate
    arm_obj = build_rig_and_bind(char_mesh, helmet_obj, shield_obj, mace_obj)
    create_scrap_guard_animations(arm_obj)

    # Save Blender source
    blend_path = os.path.join(OUT_DIR, 'goblin_scrap_guard.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Export GLB to Cocos paths
    for p in (
        os.path.join(OUT_DIR, 'goblin_scrap_guard.glb'),
        os.path.join(MODELS_DIR, 'goblin_scrap_guard.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_scrap_guard.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    fbx_path = os.path.join(OUT_DIR, 'goblin_scrap_guard.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=False,
        apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    render_showcase(arm_obj)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in all_objs:
        ev = o.evaluated_get(depsgraph)
        m = ev.to_mesh(); m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        ev.to_mesh_clear()
    print('SCRAP_GUARD_DONE:', {'triangles': total_tris, 'bones': len(arm_obj.data.bones), 'actions': [a.name for a in bpy.data.actions]})

if __name__ == '__main__':
    main()
