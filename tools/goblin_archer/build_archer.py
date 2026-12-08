import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler, Matrix, Quaternion

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_archer'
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

def make_material(name, base_color, roughness=0.55, metallic=0.0,
                  subsurface=0.0, specular=0.45, accent_color=None,
                  noise_scale=18.0, bump_strength=0.07, ao_dark=0.50):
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
    noise.inputs['Detail'].default_value = 4.0
    noise.inputs['Roughness'].default_value = 0.6
    nt.links.new(texcoord.outputs['Object'], noise.inputs['Vector'])

    if accent_color is None:
        accent_color = (
            max(0.0, base_color[0] * 0.74),
            max(0.0, base_color[1] * 0.78),
            max(0.0, base_color[2] * 0.70),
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
        base_color[2] * ao_dark * 1.06,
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
    mats = {}
    # Same world & art style palette as melee goblin, with archer scout accents (hood/bandana, forest leather)
    mats['skin'] = make_material('M_Archer_Skin', (0.23, 0.57, 0.13, 1.0), 0.48, subsurface=0.16,
                                 accent_color=(0.35, 0.68, 0.17, 1.0), noise_scale=12.0, bump_strength=0.03, ao_dark=0.42)
    mats['brow'] = make_material('M_Archer_Brow', (0.09, 0.25, 0.06, 1.0), 0.65,
                                 accent_color=(0.06, 0.18, 0.04, 1.0), bump_strength=0.06)
    mats['sclera'] = make_material('M_Archer_Sclera', (0.98, 0.94, 0.80, 1.0), 0.14, specular=0.75, bump_strength=0.0, ao_dark=0.88)
    mats['iris'] = make_material('M_Archer_Iris', (0.94, 0.44, 0.04, 1.0), 0.10, specular=0.85,
                                 accent_color=(0.99, 0.72, 0.08, 1.0), bump_strength=0.0, ao_dark=0.75)
    mats['pupil'] = make_material('M_Archer_Pupil', (0.02, 0.02, 0.03, 1.0), 0.06, specular=0.9, bump_strength=0.0, ao_dark=1.0)
    mats['teeth'] = make_material('M_Archer_Teeth', (0.96, 0.92, 0.78, 1.0), 0.25, specular=0.65, bump_strength=0.01, ao_dark=0.75)
    mats['mouth'] = make_material('M_Archer_Mouth', (0.38, 0.05, 0.08, 1.0), 0.45, bump_strength=0.02, ao_dark=0.38)
    mats['leather_dark'] = make_material('M_Archer_LeatherDark', (0.20, 0.11, 0.05, 1.0), 0.60,
                                         accent_color=(0.28, 0.16, 0.07, 1.0), noise_scale=24.0, bump_strength=0.09)
    mats['leather_tan'] = make_material('M_Archer_LeatherTan', (0.46, 0.25, 0.10, 1.0), 0.56,
                                        accent_color=(0.56, 0.33, 0.14, 1.0), noise_scale=22.0, bump_strength=0.08)
    mats['cloth_scout'] = make_material('M_Archer_Cloth', (0.14, 0.34, 0.22, 1.0), 0.76,
                                        accent_color=(0.10, 0.24, 0.16, 1.0), noise_scale=28.0, bump_strength=0.08)
    mats['feather'] = make_material('M_Archer_Feather', (0.78, 0.16, 0.10, 1.0), 0.65,
                                    accent_color=(0.92, 0.34, 0.12, 1.0), bump_strength=0.04)
    mats['bronze'] = make_material('M_Archer_Bronze', (0.82, 0.56, 0.18, 1.0), 0.30, metallic=0.90,
                                   accent_color=(0.56, 0.36, 0.10, 1.0), bump_strength=0.04)
    mats['wood'] = make_material('M_Archer_Wood', (0.34, 0.19, 0.08, 1.0), 0.64,
                                 accent_color=(0.22, 0.12, 0.05, 1.0), noise_scale=16.0, bump_strength=0.08)
    mats['string'] = make_material('M_Archer_String', (0.84, 0.78, 0.64, 1.0), 0.72, bump_strength=0.02)
    mats['iron'] = make_material('M_Archer_Iron', (0.42, 0.46, 0.52, 1.0), 0.32, metallic=0.88,
                                 accent_color=(0.60, 0.64, 0.70, 1.0), bump_strength=0.05)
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
            try:
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                pass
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
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    set_smooth(obj)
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
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    set_smooth(obj)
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

def add_curved_plate(name, center, radius, arc_span, z_bottom, z_top, thickness=0.014,
                     rot_euler=(0, 0, 0), seg_u=8, seg_v=2, col=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rot = Euler(rot_euler, 'XYZ').to_matrix()
    c = Vector(center)
    outer_grid, inner_grid = [], []
    for iv in range(seg_v + 1):
        tv = iv / seg_v
        z = z_bottom + (z_top - z_bottom) * tv
        r_cur = radius * (1.0 - 0.22 * (tv ** 1.5))
        ro, ri = [], []
        for iu in range(seg_u + 1):
            ang = -arc_span * 0.5 + arc_span * (iu / seg_u)
            ro.append(bm.verts.new(c + rot @ Vector((math.cos(ang)*r_cur, math.sin(ang)*r_cur, z))))
            ri.append(bm.verts.new(c + rot @ Vector((math.cos(ang)*(r_cur-thickness), math.sin(ang)*(r_cur-thickness), z))))
        outer_grid.append(ro); inner_grid.append(ri)
    for iv in range(seg_v):
        for iu in range(seg_u):
            bm.faces.new((outer_grid[iv][iu], outer_grid[iv][iu+1], outer_grid[iv+1][iu+1], outer_grid[iv+1][iu]))
            bm.faces.new((inner_grid[iv][iu+1], inner_grid[iv][iu], inner_grid[iv+1][iu], inner_grid[iv+1][iu+1]))
    for iu in range(seg_u):
        bm.faces.new((inner_grid[0][iu], inner_grid[0][iu+1], outer_grid[0][iu+1], outer_grid[0][iu]))
        bm.faces.new((outer_grid[seg_v][iu], outer_grid[seg_v][iu+1], inner_grid[seg_v][iu+1], inner_grid[seg_v][iu]))
    for iv in range(seg_v):
        bm.faces.new((outer_grid[iv][0], outer_grid[iv+1][0], inner_grid[iv+1][0], inner_grid[iv][0]))
        bm.faces.new((inner_grid[iv][seg_u], inner_grid[iv+1][seg_u], outer_grid[iv+1][seg_u], outer_grid[iv][seg_u]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col); set_smooth(obj)
    if mat: assign_mat(obj, mat)
    return obj

def build_archer_body(col, mats):
    """Build agile, leaner Goblin Archer body (same 1.22m world scale & cartoon head ratio, sleeker scout build)."""
    parts = []
    # Head (slightly sharper, cunning scout jawline)
    head_rings = [
        make_ring((0, 0.00, 0.77), 0.092, 0.105, 18),
        make_ring((0, -0.02, 0.81), 0.155, 0.155, 18),
        make_ring((0, -0.01, 0.87), 0.205, 0.185, 18),
        make_ring((0, 0.00, 0.94), 0.228, 0.198, 18),
        make_ring((0, 0.01, 1.02), 0.208, 0.195, 18),
        make_ring((0, 0.02, 1.10), 0.170, 0.170, 18),
        make_ring((0, 0.02, 1.15), 0.105, 0.105, 18),
        make_ring((0, 0.02, 1.175), 0.038, 0.038, 18),
    ]
    parts.append(add_loft_mesh('A_Head', head_rings, col=col, mat=mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'A_Cheek_{s}', (s*0.125, -0.108, 0.90), (0.088, 0.080, 0.068), (0, 0, s*0.25), 14, 10, col, mats['skin']))
        parts.append(add_ellipsoid(f'A_BrowRidge_{s}', (s*0.088, -0.164, 1.012), (0.088, 0.054, 0.038), (0.16, s*0.20, -s*0.16), 12, 8, col, mats['skin']))
    parts.append(add_ellipsoid('A_Chin', (0, -0.122, 0.798), (0.088, 0.085, 0.058), (0.22, 0, 0), 12, 8, col, mats['skin']))

    # Sharp cunning goblin nose
    nose_pts = [(0, -0.168, 0.975), (0, -0.245, 0.958), (0, -0.310, 0.932), (0, -0.330, 0.904), (0, -0.295, 0.884)]
    nose_rad = [(0.040, 0.038), (0.042, 0.040), (0.038, 0.036), (0.028, 0.026), (0.016, 0.015)]
    parts.append(add_tube('A_Nose', nose_pts, nose_rad, 12, col, mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'A_Nostril_{s}', (s*0.032, -0.232, 0.908), (0.028, 0.030, 0.024), col=col, mat=mats['skin']))

    # Sleek long swept-back archer ears
    for s in (-1, 1):
        ear_pts = [(s*0.185, 0.01, 0.95), (s*0.30, 0.06, 0.98), (s*0.43, 0.13, 1.02), (s*0.54, 0.20, 1.055), (s*0.61, 0.25, 1.075)]
        ear_rad = [(0.042, 0.066), (0.036, 0.060), (0.028, 0.046), (0.019, 0.030), (0.010, 0.014)]
        parts.append(add_tube(f'A_Ear_{s}', ear_pts, ear_rad, 12, col, mats['skin']))

    # Agile leaner torso
    torso_rings = [
        make_ring((0, 0.01, 0.38), 0.112, 0.095, 16),
        make_ring((0, 0.00, 0.45), 0.130, 0.110, 16),
        make_ring((0, -0.01, 0.53), 0.124, 0.108, 16),
        make_ring((0, -0.01, 0.62), 0.152, 0.120, 16),
        make_ring((0, 0.00, 0.70), 0.162, 0.120, 16),
        make_ring((0, 0.01, 0.75), 0.102, 0.094, 16),
        make_ring((0, 0.01, 0.81), 0.088, 0.084, 16),
    ]
    parts.append(add_loft_mesh('A_Torso', torso_rings, col=col, mat=mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'A_Delt_{s}', (s*0.195, 0.00, 0.68), (0.072, 0.070, 0.070), seg=12, ring=8, col=col, mat=mats['skin']))

    # Left Arm (+X, bow-holding arm — natural relaxed downward-forward pose)
    l_arm_pts = [(0.19, 0.00, 0.675), (0.275, -0.02, 0.575), (0.335, -0.07, 0.48), (0.365, -0.17, 0.44)]
    parts.append(add_tube('A_Arm_L', l_arm_pts, [0.058, 0.050, 0.054, 0.046], 12, col, mats['skin']))
    parts.append(add_ellipsoid('A_Hand_L', (0.375, -0.205, 0.435), (0.056, 0.062, 0.054), (0.1, 0.0, -0.2), 12, 8, col, mats['skin']))
    parts.append(add_ellipsoid('A_Thumb_L', (0.330, -0.220, 0.455), (0.026, 0.036, 0.024), (0.2, -0.2, 0.3), 8, 6, col, mats['skin']))

    # Right Arm (-X, string-drawing arm)
    r_arm_pts = [(-0.19, 0.00, 0.675), (-0.275, -0.01, 0.575), (-0.335, -0.04, 0.475), (-0.365, -0.11, 0.39)]
    parts.append(add_tube('A_Arm_R', r_arm_pts, [0.058, 0.050, 0.054, 0.046], 12, col, mats['skin']))
    parts.append(add_ellipsoid('A_Hand_R', (-0.375, -0.145, 0.365), (0.056, 0.062, 0.054), (0.2, 0.0, 0.2), 12, 8, col, mats['skin']))
    parts.append(add_ellipsoid('A_Thumb_R', (-0.330, -0.165, 0.380), (0.026, 0.036, 0.024), (0.2, 0.2, -0.3), 8, 6, col, mats['skin']))

    # Agile legs
    for s in (-1, 1):
        leg_pts = [(s*0.098, 0.00, 0.41), (s*0.125, -0.018, 0.29), (s*0.135, 0.00, 0.17), (s*0.140, -0.01, 0.08)]
        parts.append(add_tube(f'A_Leg_{s}', leg_pts, [0.072, 0.062, 0.054, 0.046], 12, col, mats['skin']))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = 'Archer_Body'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'; remesh.voxel_size = 0.0095; remesh.use_smooth_shade = True
    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.55; smooth.iterations = 7
    bpy.ops.object.modifier_apply(modifier=remesh.name)
    bpy.ops.object.modifier_apply(modifier=smooth.name)

    # Sculpt eye sockets, smirk grin & ear concha hollow
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        co = v.co
        for s in (-1, 1):
            ec = Vector((s*0.082, -0.170, 0.962))
            d = (co - ec).length
            if d < 0.068 and co.y < -0.11:
                v.co.y += 0.030 * ((1.0 - d/0.068)**1.6)
            if s*co.x > 0.21 and 0.92 < co.z < 1.07:
                t = max(0.0, min(1.0, (s*co.x - 0.19)/0.38))
                ez = 0.955 + t*0.10; ey = 0.02 + t*0.20
                dz = abs(co.z - ez)
                if co.y < ey and dz < 0.036*(1.0 - 0.4*t):
                    v.co.y += 0.016 * (1.0 - dz/(0.036*(1.0 - 0.4*t))) * (1.0 - 0.6*t)
        if -0.125 < co.x < 0.125 and 0.815 < co.z < 0.888 and co.y < -0.12:
            # Sly asymmetric archer smirk
            grin_z = 0.848 + 0.024*((co.x/0.12)**2) + 0.008*(co.x/0.12)
            dz = abs(co.z - grin_z)
            if dz < 0.030:
                tx = max(0.0, 1.0 - (abs(co.x)/0.125)**2)
                tz = (1.0 - dz/0.030)**1.5
                v.co.y += 0.036 * tx * tz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data); bm.free()

    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'; dec.ratio = 0.065
    bpy.ops.object.modifier_apply(modifier=dec.name)
    set_smooth(body); assign_mat(body, mats['skin'])
    return body

def build_face_and_hood(col, mats):
    objs = []
    # Eyes (sly narrowed scout expression)
    for s in (-1, 1):
        objs.append(add_ellipsoid(f'A_Sclera_{s}', (s*0.082, -0.170, 0.962), (0.049, 0.042, 0.048), (0, 0, -s*0.12), 12, 8, col, mats['sclera']))
        objs.append(add_ellipsoid(f'A_Iris_{s}', (s*0.079, -0.204, 0.962), (0.030, 0.015, 0.032), (0, 0, -s*0.12), 10, 6, col, mats['iris']))
        objs.append(add_ellipsoid(f'A_Pupil_{s}', (s*0.078, -0.214, 0.962), (0.016, 0.009, 0.018), (0, 0, -s*0.12), 8, 6, col, mats['pupil']))
        objs.append(add_ellipsoid(f'A_HL_{s}', (s*0.070 + 0.010, -0.217, 0.974), (0.007, 0.005, 0.007), seg=6, ring=5, col=col, mat=mats['teeth']))
        # Sharp sly eyebrows (one slightly cocked for mischievous archer look)
        cock = 0.010 if s == 1 else 0.0
        brow_pts = [(s*0.020, -0.208, 1.002), (s*0.082, -0.214, 1.024 + cock), (s*0.145, -0.190, 1.040 + cock)]
        objs.append(add_tube(f'A_Brow_{s}', brow_pts, [(0.020, 0.016), (0.022, 0.017), (0.012, 0.010)], 8, col, mats['brow']))

    # Mouth + teeth + sly fangs
    objs.append(add_ellipsoid('A_MouthBG', (0, -0.164, 0.850), (0.105, 0.040, 0.024), (0.1, 0, 0), 10, 6, col, mats['mouth']))
    for i in range(-2, 3):
        objs.append(add_ellipsoid(f'A_Tooth_{i}', (i*0.030, -0.192 + abs(i)*0.010, 0.858 + i*i*0.002), (0.014, 0.010, 0.014), seg=7, ring=5, col=col, mat=mats['teeth']))
    for s in (-1, 1):
        fang_pts = [(s*0.070, -0.188, 0.828), (s*0.074, -0.203, 0.856), (s*0.077, -0.208, 0.880)]
        objs.append(add_tube(f'A_Fang_{s}', fang_pts, [0.015, 0.010, 0.002], 7, col, mats['teeth']))

    # Scout Headband + Feather (distinct archer silhouette vs melee mohawk!)
    band_rings = [
        make_ring((0, 0.008, 1.035), 0.214, 0.204, 18),
        make_ring((0, 0.010, 1.065), 0.212, 0.202, 18),
        make_ring((0, 0.012, 1.090), 0.198, 0.192, 18),
    ]
    objs.append(add_loft_mesh('A_Headband', band_rings, cap_start=False, cap_end=False, col=col, mat=mats['cloth_scout']))
    # Scout cap crown
    cap_rings = [
        make_ring((0, 0.012, 1.085), 0.196, 0.190, 16),
        make_ring((0, 0.035, 1.155), 0.145, 0.155, 16),
        make_ring((0, 0.085, 1.210), 0.075, 0.085, 16),
        make_ring((0, 0.145, 1.235), 0.018, 0.020, 16),
    ]
    objs.append(add_loft_mesh('A_ScoutCap', cap_rings, cap_start=False, cap_end=True, col=col, mat=mats['cloth_scout']))
    # Red feather tucked into headband on left side (+X)
    f_pts = [(0.185, 0.03, 1.075), (0.24, 0.06, 1.155), (0.28, 0.10, 1.235), (0.30, 0.14, 1.295)]
    objs.append(add_tube('A_CapFeather', f_pts, [(0.008, 0.016), (0.010, 0.034), (0.008, 0.028), (0.003, 0.006)], 8, col, mats['feather']))

    # Curled fingers on both hands
    for i, off in enumerate((-0.024, -0.008, 0.008, 0.024)):
        objs.append(add_ellipsoid(f'A_Finger_L_{i}', (0.375 + off*0.5, -0.252 + abs(off)*0.25, 0.428 + off*0.3), (0.012, 0.020, 0.013), (0.25, 0, -0.25), 7, 5, col, mats['skin']))
        objs.append(add_ellipsoid(f'A_Finger_R_{i}', (-0.375 + off*0.5, -0.192 + abs(off)*0.25, 0.352 - i*0.004), (0.012, 0.020, 0.013), (0.3, 0, 0.25), 7, 5, col, mats['skin']))

    return objs

def build_archer_outfit_and_quiver(col, mats):
    objs = []
    # Light scout leather jerkin
    vest_rings = [
        make_ring((0, 0.00, 0.455), 0.155, 0.132, 16),
        make_ring((0, -0.01, 0.545), 0.158, 0.136, 16),
        make_ring((0, -0.01, 0.625), 0.182, 0.146, 16),
        make_ring((0, 0.00, 0.705), 0.186, 0.140, 16),
    ]
    objs.append(add_loft_mesh('A_Vest', vest_rings, cap_start=True, cap_end=False, col=col, mat=mats['leather_dark']))

    # Quiver strap across chest
    strap_pts = [(0.14, -0.12, 0.71), (0.04, -0.152, 0.63), (-0.06, -0.150, 0.55), (-0.14, -0.115, 0.48)]
    objs.append(add_tube('A_QuiverStrap', strap_pts, [(0.022, 0.010)]*4, 8, col, mats['leather_tan']))

    # Light single scout shoulder guard on Right (-X, string-drawing shoulder)
    objs.append(add_curved_plate('A_ShoulderGuard', (-0.19, 0.00, 0.67), 0.105, math.radians(160), -0.02, 0.065, 0.014,
                                 (0.0, math.radians(22), math.radians(180)), 8, 2, col, mats['leather_tan']))

    # Belt + Bronze Buckle + Scout Cloth Flap + Pouch
    belt_rings = [
        make_ring((0, 0.00, 0.44), 0.162, 0.140, 16),
        make_ring((0, 0.00, 0.47), 0.168, 0.146, 16),
        make_ring((0, 0.00, 0.50), 0.165, 0.142, 16),
    ]
    objs.append(add_loft_mesh('A_Belt', belt_rings, False, False, col, mats['leather_dark']))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.152, 0.47))
    buckle = bpy.context.active_object
    buckle.name = 'A_Buckle'
    buckle.scale = (0.085, 0.026, 0.072)
    bpy.ops.object.transform_apply(scale=True)
    bev = buckle.modifiers.new('Bevel', 'BEVEL'); bev.width = 0.010; bev.segments = 1
    bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth(buckle); assign_mat(buckle, mats['bronze'])
    objs.append(buckle)

    for sy, tag in ((-0.135, 'F'), (0.125, 'B')):
        c_rings = [
            make_ring((0, sy, 0.445), 0.095, 0.018, 10),
            make_ring((0, sy*1.06, 0.355), 0.105, 0.016, 10),
            make_ring((0, sy*1.12, 0.270), 0.075, 0.014, 10),
        ]
        objs.append(add_loft_mesh(f'A_Cloth_{tag}', c_rings, col=col, mat=mats['cloth_scout']))

    # Archer Bracers (important forearm guard on Left bow arm + Right wrist)
    objs.append(add_tube('A_Bracer_L', [(0.325, -0.06, 0.49), (0.355, -0.145, 0.45)], [0.064, 0.058], 10, col, mats['leather_tan']))
    objs.append(add_tube('A_Bracer_R', [(-0.325, -0.035, 0.485), (-0.355, -0.095, 0.41)], [0.062, 0.056], 10, col, mats['leather_tan']))

    # Light agile leather boots (flat sole Z=0)
    for s in (-1, 1):
        objs.append(add_tube(f'A_BootShin_{s}', [(s*0.135, 0.00, 0.205), (s*0.140, -0.01, 0.07)], [0.068, 0.060], 10, col, mats['leather_dark']))
        objs.append(add_tube(f'A_BootCuff_{s}', [(s*0.135, 0.00, 0.22), (s*0.135, 0.00, 0.185)], [0.078, 0.072], 10, col, mats['leather_tan']))
        foot = add_ellipsoid(f'A_BootFoot_{s}', (s*0.142, -0.064, 0.052), (0.076, 0.122, 0.052), (0, 0, -s*0.14), 12, 8, col, mats['leather_dark'])
        bm = bmesh.new(); bm.from_mesh(foot.data)
        mw = foot.matrix_world; inv = mw.inverted()
        for v in bm.verts:
            wv = mw @ v.co
            if wv.z < 0.0:
                wv.z = 0.0; v.co = inv @ wv
        bm.to_mesh(foot.data); bm.free()
        objs.append(foot)

    # BACK QUIVER WITH ARROW FLETCHINGS (attached to Spine)
    q_pts = [(-0.11, 0.155, 0.46), (-0.04, 0.170, 0.60), (0.04, 0.175, 0.74)]
    objs.append(add_tube('A_Quiver_Body', q_pts, [0.042, 0.052, 0.060], 12, col, mats['leather_tan']))
    objs.append(add_tube('A_Quiver_Rim', [(0.032, 0.174, 0.725), (0.048, 0.176, 0.755)], [0.066, 0.066], 12, col, mats['leather_dark']))
    # 3 arrows sticking out of quiver
    for idx, (ox, oy) in enumerate(((-0.018, 0.012), (0.015, 0.014), (0.0, -0.016))):
        a_pts = [(0.04 + ox, 0.175 + oy, 0.72), (0.07 + ox*1.2, 0.185 + oy*1.2, 0.86)]
        objs.append(add_tube(f'A_QArrow_{idx}', a_pts, [0.008, 0.007], 6, col, mats['wood']))
        objs.append(add_ellipsoid(f'A_QFletch_{idx}', (0.072 + ox*1.2, 0.186 + oy*1.2, 0.875), (0.014, 0.006, 0.028), (0, 0, idx*0.9), 6, 5, col, mats['feather']))

    return objs

def build_bow_and_string(col, mats):
    """Build stylized Recurve Goblin Bow in Left Hand (+X) with riggable BowString_Mid vertex group."""
    # Bow grip center at Left Hand: (0.375, -0.205, 0.435)
    gx, gy, gz = 0.375, -0.205, 0.435
    # Recurve bow limbs in local Y-Z plane (facing forward -Y, limbs curve back +Y)
    bow_pts = [
        (gx, gy + 0.11, gz - 0.36),  # bottom tip
        (gx, gy + 0.03, gz - 0.22),
        (gx, gy - 0.01, gz - 0.08),
        (gx, gy,        gz),          # grip center
        (gx, gy - 0.01, gz + 0.08),
        (gx, gy + 0.03, gz + 0.22),
        (gx, gy + 0.11, gz + 0.36),  # top tip
    ]
    bow_rads = [(0.010, 0.010), (0.015, 0.020), (0.018, 0.024), (0.020, 0.022), (0.018, 0.024), (0.015, 0.020), (0.010, 0.010)]
    bow_limbs = add_tube('Bow_Limbs', bow_pts, bow_rads, 10, col, mats['wood'])
    bow_grip = add_tube('Bow_Grip', [(gx, gy, gz - 0.06), (gx, gy, gz + 0.06)], [0.024, 0.024], 10, col, mats['leather_tan'])
    tip_t = add_ellipsoid('Bow_TipTop', (gx, gy + 0.11, gz + 0.365), (0.016, 0.016, 0.020), seg=8, ring=6, col=col, mat=mats['bronze'])
    tip_b = add_ellipsoid('Bow_TipBot', (gx, gy + 0.11, gz - 0.365), (0.016, 0.016, 0.020), seg=8, ring=6, col=col, mat=mats['bronze'])

    # Join rigid bow parts
    bpy.ops.object.select_all(action='DESELECT')
    for o in (bow_limbs, bow_grip, tip_t, tip_b): o.select_set(True)
    bpy.context.view_layer.objects.active = bow_limbs
    bpy.ops.object.join()
    bow_obj = bpy.context.active_object
    bow_obj.name = 'Goblin_Bow'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Riggable Bowstring (3 control stations: Top tip, Mid nock point, Bottom tip)
    str_pts = [
        (gx, gy + 0.11, gz - 0.355),
        (gx, gy + 0.11, gz),          # Mid nock point -> weighted to BowString_Mid bone!
        (gx, gy + 0.11, gz + 0.355),
    ]
    string_obj = add_tube('Goblin_BowString', str_pts, [0.005, 0.005, 0.005], 6, col, mats['string'])
    bpy.ops.object.select_all(action='DESELECT')
    string_obj.select_set(True)
    bpy.context.view_layer.objects.active = string_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    return bow_obj, string_obj

def build_standalone_arrow(mats):
    """Export standalone Goblin Arrow GLB (origin at nock/center, pointing -Y in Blender -> +Z in Cocos) for Cocos projectile pooling."""
    col = ensure_collection('Arrow_Standalone')
    # Shaft length 0.56m along -Y (forward)
    shaft = add_tube('Arrow_Shaft', [(0, 0.0, 0), (0, -0.48, 0)], [0.008, 0.007], 8, col, mats['wood'])
    head = add_tube('Arrow_Head', [(0, -0.47, 0), (0, -0.50, 0), (0, -0.58, 0)], [(0.018, 0.008), (0.022, 0.009), (0.002, 0.002)], 6, col, mats['iron'])
    f1 = add_ellipsoid('Arrow_F1', (0, -0.05, 0.016), (0.004, 0.042, 0.018), seg=6, ring=5, col=col, mat=mats['feather'])
    f2 = add_ellipsoid('Arrow_F2', (0.014, -0.05, -0.008), (0.004, 0.042, 0.018), (0, math.radians(120), 0), 6, 5, col, mats['feather'])
    f3 = add_ellipsoid('Arrow_F3', (-0.014, -0.05, -0.008), (0.004, 0.042, 0.018), (0, math.radians(-120), 0), 6, 5, col, mats['feather'])

    bpy.ops.object.select_all(action='DESELECT')
    for o in (shaft, head, f1, f2, f3): o.select_set(True)
    bpy.context.view_layer.objects.active = shaft
    bpy.ops.object.join()
    arrow = bpy.context.active_object
    arrow.name = 'Goblin_Arrow'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Export standalone arrow GLB to Cocos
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

    # Remove standalone arrow from character scene after exporting
    bpy.data.objects.remove(arrow, do_unlink=True)
    bpy.data.collections.remove(col)

def bake_character_atlas(char_mesh):
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    bpy.context.view_layer.objects.active = char_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    tex_path = os.path.join(OUT_DIR, 'goblin_archer_basecolor_512.png')
    img = bpy.data.images.new('goblin_archer_basecolor_512', width=512, height=512, alpha=False)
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

    atlas_mat = bpy.data.materials.new('M_Goblin_Archer_Atlas')
    atlas_mat.use_nodes = True
    nt = atlas_mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.55
    char_mesh.data.materials.clear()
    char_mesh.data.materials.append(atlas_mat)
    return tex_path

def build_rig_and_bind(char_mesh, bow_obj, string_obj):
    arm_data = bpy.data.armatures.new('Goblin_Archer_Rig')
    arm_obj = bpy.data.objects.new('Goblin_Archer_Rig', arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False):
        b = eb.new(name); b.head = Vector(head); b.tail = Vector(tail)
        if parent: b.parent = parent; b.use_connect = connected
        return b

    root = add_bone('Root', (0, 0, 0.0), (0, 0, 0.15))
    pelvis = add_bone('Pelvis', (0, 0, 0.41), (0, 0, 0.51), root)
    spine = add_bone('Spine', (0, 0, 0.51), (0, 0, 0.71), pelvis, True)
    neck = add_bone('Neck', (0, 0, 0.71), (0, 0, 0.79), spine, True)
    head = add_bone('Head', (0, 0, 0.79), (0, 0, 1.11), neck, True)
    add_bone('Ear_L', (0.19, 0.01, 0.95), (0.58, 0.23, 1.07), head)
    add_bone('Ear_R', (-0.19, 0.01, 0.95), (-0.58, 0.23, 1.07), head)

    # Left Arm (+X) holds Bow + BowString_Mid
    sh_l = add_bone('UpperArm_L', (0.19, 0.0, 0.675), (0.31, -0.05, 0.52), spine)
    fa_l = add_bone('ForeArm_L', (0.31, -0.05, 0.52), (0.375, -0.205, 0.435), sh_l, True)
    hand_l = add_bone('Hand_L', (0.375, -0.205, 0.435), (0.41, -0.26, 0.42), fa_l, True)
    bow_b = add_bone('Bow_L', (0.375, -0.205, 0.435), (0.375, -0.205, 0.75), hand_l)
    add_bone('BowString_Mid', (0.375, -0.095, 0.435), (0.375, -0.02, 0.435), bow_b)

    # Right Arm (-X) draws string
    sh_r = add_bone('UpperArm_R', (-0.19, 0.0, 0.675), (-0.31, -0.03, 0.52), spine)
    fa_r = add_bone('ForeArm_R', (-0.31, -0.03, 0.52), (-0.375, -0.145, 0.365), sh_r, True)
    add_bone('Hand_R', (-0.375, -0.145, 0.365), (-0.41, -0.20, 0.34), fa_r, True)

    # Legs
    th_l = add_bone('Thigh_L', (0.10, 0.0, 0.41), (0.135, -0.01, 0.21), pelvis)
    shn_l = add_bone('Shin_L', (0.135, -0.01, 0.21), (0.14, -0.01, 0.05), th_l, True)
    add_bone('Foot_L', (0.14, -0.01, 0.05), (0.145, -0.15, 0.03), shn_l, True)

    th_r = add_bone('Thigh_R', (-0.10, 0.0, 0.41), (-0.135, -0.01, 0.21), pelvis)
    shn_r = add_bone('Shin_R', (-0.135, -0.01, 0.21), (-0.14, -0.01, 0.05), th_r, True)
    add_bone('Foot_R', (-0.14, -0.01, 0.05), (-0.145, -0.15, 0.03), shn_r, True)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Clean procedural skinning for Archer_Character
    bone_segs = {}
    for b in arm_data.bones:
        if b.name in ('Root', 'Bow_L', 'BowString_Mid'): continue
        bone_segs[b.name] = (b.head_local.copy(), b.tail_local.copy())
        char_mesh.vertex_groups.new(name=b.name)

    def dist_seg(p, a, b):
        ab = b - a; l2 = ab.length_squared
        if l2 < 1e-8: return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab*t)).length

    for v in char_mesh.data.vertices:
        p = v.co
        # Quiver on back (y > 0.11, 0.44 < z < 0.90) rigidly follows Spine!
        if p.y > 0.11 and 0.44 < p.z < 0.92 and abs(p.x) < 0.18:
            char_mesh.vertex_groups['Spine'].add([v.index], 1.0, 'REPLACE')
            continue
        dists = []
        for bname, (a, b) in bone_segs.items():
            d = dist_seg(p, a, b)
            if bname == 'Ear_L' and p.x < 0.20: d += 0.5
            if bname == 'Ear_R' and p.x > -0.20: d += 0.5
            if bname == 'Head' and p.z > 0.76 and abs(p.x) < 0.22: d *= 0.65
            if ('Arm' in bname or 'Hand' in bname) and abs(p.x) < 0.16: d += 0.35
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

    # Bind Bow rigidly to Bow_L
    vg_bow = bow_obj.vertex_groups.new(name='Bow_L')
    vg_bow.add([v.index for v in bow_obj.data.vertices], 1.0, 'REPLACE')
    bow_obj.parent = arm_obj
    bow_obj.modifiers.new('Armature', 'ARMATURE').object = arm_obj

    # Bind BowString: tips -> Bow_L, middle nock point -> BowString_Mid!
    vg_sb = string_obj.vertex_groups.new(name='Bow_L')
    vg_sm = string_obj.vertex_groups.new(name='BowString_Mid')
    gz = 0.435
    for v in string_obj.data.vertices:
        if abs(v.co.z - gz) < 0.12:
            vg_sm.add([v.index], 1.0, 'REPLACE')
        else:
            vg_sb.add([v.index], 1.0, 'REPLACE')
    string_obj.parent = arm_obj
    string_obj.modifiers.new('Armature', 'ARMATURE').object = arm_obj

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

def create_archer_animations(arm_obj):
    """Create 7 biomechanically sound animations: Idle, Walk, Run, Aim, Shoot, Hit, Death."""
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
        strip.action_frame_start = 1
        strip.action_frame_end = frame_end
        arm_obj.animation_data.action = None
        return act

    def set_stable_stance(breath=0.0, head_yaw=0.0, ear_dip=0.0):
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.008 + 0.008*breath)
        set_wrot('Pelvis', 2.0, 0.0, 0.0)
        set_wrot('Spine', 4.0 - 3.0*breath, 0.0, 0.0)
        set_wrot('Neck', -2.0 + 1.5*breath, 0.0, 0.0)
        set_wrot('Head', -2.0 + 1.5*breath, 0.0, head_yaw)
        set_wrot('Ear_L', 0.0, 4.0*ear_dip, 0.0)
        set_wrot('Ear_R', 0.0, -4.0*ear_dip, 0.0)
        knee = 14.0 - 4.0*breath; thigh = -knee*0.55; foot = -(thigh + knee)
        set_wrot('Thigh_L', thigh, 0, 0); set_wrot('Shin_L', knee, 0, 0); set_wrot('Foot_L', foot, 0, 0)
        set_wrot('Thigh_R', thigh, 0, 0); set_wrot('Shin_R', knee, 0, 0); set_wrot('Foot_R', foot, 0, 0)
        set_wrot('UpperArm_L', -10.0 - 2.0*breath, 0, 0); set_wrot('ForeArm_L', -14.0, 0, 0)
        set_wrot('UpperArm_R', -4.0 - 2.0*breath, 0, 0);  set_wrot('ForeArm_R', -12.0, 0, 0)

    def set_full_draw_aim_pose(tension=1.0):
        """Archery stance: body angled ~38 deg right (-Z) so Left bow arm points straight forward (-Y),
        Right hand pulls BowString_Mid back toward cheek, Head turns +38 deg left to sight down the arrow!"""
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.022)
        set_wrot('Pelvis', 3.0, 0.0, -24.0)
        set_wrot('Spine', 3.0, 0.0, -18.0)
        set_wrot('Neck', -2.0, 0.0, 14.0)
        set_wrot('Head', -2.0, 0.0, 28.0)  # Looking dead ahead (-Y) along bow sightline
        set_wrot('Ear_L', 0.0, -4.0*tension, -6.0*tension)
        set_wrot('Ear_R', 0.0, 4.0*tension, 6.0*tension)
        # Wide grounded archer stance
        set_wrot('Thigh_L', -14.0, 0, 0); set_wrot('Shin_L', 24.0, 0, 0); set_wrot('Foot_L', -10.0, 0, 0)
        set_wrot('Thigh_R', -10.0, 0, 0); set_wrot('Shin_R', 20.0, 0, 0); set_wrot('Foot_R', -10.0, 0, 0)
        # Left bow arm extended forward toward target (-Y)
        set_wrot('UpperArm_L', -76.0, 0.0, 36.0)
        set_wrot('ForeArm_L', -8.0, 0.0, 0.0)
        # Right draw arm: elbow high, pulling string back
        set_wrot('UpperArm_R', -72.0, 0.0, -34.0*tension)
        set_wrot('ForeArm_R', -86.0*tension, 0.0, 0.0)
        # Pull bowstring back (+Y in world) proportionally to tension!
        set_wloc('BowString_Mid', 0.0, 0.18 * tension, 0.0)

    # 1. IDLE (1..60, seamless loop)
    def kf_idle():
        set_stable_stance(0.0, 0.0, 0.0); key_all(1)
        set_stable_stance(1.0, 8.0, -0.8); key_all(16)
        set_stable_stance(0.1, 4.0, 0.6); key_all(31)
        set_stable_stance(0.9, -9.0, -0.6); key_all(46)
        set_stable_stance(0.0, 0.0, 0.0); key_all(60)

    # 2. WALK (1..32, seamless bipedal gait)
    def kf_walk():
        def contact(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, -0.020)
            set_wrot('Pelvis', 4.0, 0.0, 6.0*side)
            set_wrot('Spine', 5.0, 0.0, -8.0*side)
            set_wrot('Head', -7.0, 0.0, 2.0*side)
            if side > 0:
                set_wrot('Thigh_R', -24, 0, 0); set_wrot('Shin_R', 8, 0, 0);  set_wrot('Foot_R', 12, 0, 0)
                set_wrot('Thigh_L', 20, 0, 0);  set_wrot('Shin_L', 14, 0, 0); set_wrot('Foot_L', -16, 0, 0)
                set_wrot('UpperArm_L', -16, 0, 0); set_wrot('ForeArm_L', -18, 0, 0)
                set_wrot('UpperArm_R', 14, 0, 0);  set_wrot('ForeArm_R', -10, 0, 0)
            else:
                set_wrot('Thigh_L', -24, 0, 0); set_wrot('Shin_L', 8, 0, 0);  set_wrot('Foot_L', 12, 0, 0)
                set_wrot('Thigh_R', 20, 0, 0);  set_wrot('Shin_R', 14, 0, 0); set_wrot('Foot_R', -16, 0, 0)
                set_wrot('UpperArm_R', -18, 0, 0); set_wrot('ForeArm_R', -16, 0, 0)
                set_wrot('UpperArm_L', 8, 0, 0);   set_wrot('ForeArm_L', -16, 0, 0)
        def passing(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.006)
            set_wrot('Pelvis', 3.0, 0.0, 0.0); set_wrot('Spine', 4.0, 0.0, 0.0); set_wrot('Head', -5.0, 0.0, 0.0)
            if side > 0:
                set_wrot('Thigh_R', -3, 0, 0);  set_wrot('Shin_R', 6, 0, 0);  set_wrot('Foot_R', -3, 0, 0)
                set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 36, 0, 0); set_wrot('Foot_L', -10, 0, 0)
            else:
                set_wrot('Thigh_L', -3, 0, 0);  set_wrot('Shin_L', 6, 0, 0);  set_wrot('Foot_L', -3, 0, 0)
                set_wrot('Thigh_R', -12, 0, 0); set_wrot('Shin_R', 36, 0, 0); set_wrot('Foot_R', -10, 0, 0)
            set_wrot('UpperArm_L', -6, 0, 0); set_wrot('ForeArm_L', -16, 0, 0)
            set_wrot('UpperArm_R', -2, 0, 0); set_wrot('ForeArm_R', -14, 0, 0)
        contact(1); key_all(1); passing(1); key_all(9); contact(-1); key_all(17); passing(-1); key_all(25); contact(1); key_all(32)

    # 3. RUN (1..20, seamless agile scout run)
    def kf_run():
        def stride(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, -0.030)
            set_wrot('Pelvis', 12, 0, 10*side); set_wrot('Spine', 14, 0, -12*side); set_wrot('Head', -20, 0, 2*side)
            set_wrot('Ear_L', 0, 6, -10); set_wrot('Ear_R', 0, -6, 10)
            if side > 0:
                set_wrot('Thigh_R', -38, 0, 0); set_wrot('Shin_R', 16, 0, 0); set_wrot('Foot_R', 14, 0, 0)
                set_wrot('Thigh_L', 30, 0, 0);  set_wrot('Shin_L', 36, 0, 0); set_wrot('Foot_L', -24, 0, 0)
                set_wrot('UpperArm_L', -28, 0, 0); set_wrot('ForeArm_L', -34, 0, 0)
                set_wrot('UpperArm_R', 26, 0, 0);  set_wrot('ForeArm_R', -24, 0, 0)
            else:
                set_wrot('Thigh_L', -38, 0, 0); set_wrot('Shin_L', 16, 0, 0); set_wrot('Foot_L', 14, 0, 0)
                set_wrot('Thigh_R', 30, 0, 0);  set_wrot('Shin_R', 36, 0, 0); set_wrot('Foot_R', -24, 0, 0)
                set_wrot('UpperArm_R', -34, 0, 0); set_wrot('ForeArm_R', -32, 0, 0)
                set_wrot('UpperArm_L', 12, 0, 0);  set_wrot('ForeArm_L', -28, 0, 0)
        def flight(side):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.0, 0.014)
            set_wrot('Pelvis', 10, 0, 0); set_wrot('Spine', 12, 0, 0); set_wrot('Head', -18, 0, 0)
            if side > 0:
                set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 16, 0, 0)
                set_wrot('Thigh_L', -18, 0, 0); set_wrot('Shin_L', 50, 0, 0)
            else:
                set_wrot('Thigh_L', -10, 0, 0); set_wrot('Shin_L', 16, 0, 0)
                set_wrot('Thigh_R', -18, 0, 0); set_wrot('Shin_R', 50, 0, 0)
            set_wrot('UpperArm_L', -10, 0, 0); set_wrot('ForeArm_L', -32, 0, 0)
            set_wrot('UpperArm_R', -6, 0, 0);  set_wrot('ForeArm_R', -28, 0, 0)
        stride(1); key_all(1); flight(1); key_all(6); stride(-1); key_all(11); flight(-1); key_all(16); stride(1); key_all(20)

    # 4. AIM (1..26: reach back to quiver -> nock arrow -> raise bow & draw string to steady aim)
    def kf_aim():
        set_stable_stance(); key_all(1)
        # Frame 8: Right hand reaches over right shoulder toward back quiver, Left hand begins raising bow
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.016)
        set_wrot('Pelvis', 2.0, 0.0, -12.0)
        set_wrot('Spine', 3.0, 0.0, -10.0)
        set_wrot('Head', -2.0, 0.0, 18.0)
        set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 20, 0, 0); set_wrot('Foot_L', -8, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -8, 0, 0)
        set_wrot('UpperArm_L', -45.0, 0.0, 18.0); set_wrot('ForeArm_L', -16.0, 0.0, 0.0)
        set_wrot('UpperArm_R', -118.0, 0.0, -10.0); set_wrot('ForeArm_R', -65.0, 0.0, 0.0)
        key_all(8)
        # Frame 16: Nock arrow on string (hands meet near bow grip, tension=0.2)
        set_full_draw_aim_pose(tension=0.2); key_all(16)
        # Frame 26: Full steady draw & aim (tension=1.0) — seamlessly hands off to Shoot!
        set_full_draw_aim_pose(tension=1.0); key_all(26)

    # 5. SHOOT (1..24: starts at full draw -> slight extra tension -> crisp release + string snap -> follow-through -> recover)
    def kf_shoot():
        # Frame 1: Full draw (matches end of Aim seamlessly!)
        set_full_draw_aim_pose(tension=1.0); key_all(1)
        # Frame 5: Peak draw tension before release
        set_full_draw_aim_pose(tension=1.12); key_all(5)
        # Frame 8: RELEASE! Bowstring snaps forward (0.0), right hand recoils back, bow arm holds firm with slight kick
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.01, -0.024)
        set_wrot('Pelvis', 2.0, 0.0, -22.0)
        set_wrot('Spine', 0.0, 0.0, -20.0)
        set_wrot('Neck', -1.0, 0.0, 14.0)
        set_wrot('Head', -2.0, 0.0, 26.0)
        set_wrot('Ear_L', 0.0, 6.0, 4.0); set_wrot('Ear_R', 0.0, -6.0, -4.0)
        set_wrot('Thigh_L', -14, 0, 0); set_wrot('Shin_L', 24, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 20, 0, 0); set_wrot('Foot_R', -10, 0, 0)
        set_wrot('UpperArm_L', -82.0, 0.0, 36.0); set_wrot('ForeArm_L', -6.0, 0.0, 0.0)
        set_wrot('UpperArm_R', -58.0, 0.0, -56.0); set_wrot('ForeArm_R', -45.0, 0.0, 0.0)
        set_wloc('BowString_Mid', 0.0, -0.02, 0.0)  # String snaps forward!
        key_all(8)
        # Frame 14: Follow-through settle
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.0, -0.018)
        set_wrot('Pelvis', 2.0, 0.0, -16.0); set_wrot('Spine', 2.0, 0.0, -12.0); set_wrot('Head', -2.0, 0.0, 20.0)
        set_wrot('Thigh_L', -12, 0, 0); set_wrot('Shin_L', 20, 0, 0); set_wrot('Foot_L', -8, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 18, 0, 0); set_wrot('Foot_R', -8, 0, 0)
        set_wrot('UpperArm_L', -68.0, 0.0, 28.0); set_wrot('ForeArm_L', -10.0, 0.0, 0.0)
        set_wrot('UpperArm_R', -38.0, 0.0, -32.0); set_wrot('ForeArm_R', -28.0, 0.0, 0.0)
        set_wloc('BowString_Mid', 0.0, 0.0, 0.0)
        key_all(14)
        # Frame 24: Return to stable combat stance
        set_stable_stance(); key_all(24)

    # 6. HIT (1..22)
    def kf_hit():
        set_stable_stance(); key_all(1)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.05, -0.024)
        set_wrot('Pelvis', -10, 0, 8); set_wrot('Spine', -18, 0, 10); set_wrot('Head', -16, 0, -12)
        set_wrot('Ear_L', 0, 14, 0); set_wrot('Ear_R', 0, -14, 0)
        set_wrot('Thigh_L', -14, 0, 0); set_wrot('Shin_L', 24, 0, 0); set_wrot('Foot_L', -10, 0, 0)
        set_wrot('Thigh_R', -10, 0, 0); set_wrot('Shin_R', 20, 0, 0); set_wrot('Foot_R', -10, 0, 0)
        set_wrot('UpperArm_L', -22, -12, 0); set_wrot('UpperArm_R', -20, 12, 0)
        key_all(6)
        set_stable_stance(0.3, 0.0, 1.0); key_all(14)
        set_stable_stance(); key_all(22)

    # 7. DEATH (1..42)
    def kf_death():
        set_stable_stance(); key_all(1)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.06, -0.04)
        set_wrot('Pelvis', -14, 0, 8); set_wrot('Spine', -20, 0, 8); set_wrot('Head', -18, 0, -10)
        set_wrot('Thigh_L', -18, 0, 0); set_wrot('Shin_L', 34, 0, 0); set_wrot('Foot_L', -16, 0, 0)
        set_wrot('Thigh_R', -14, 0, 0); set_wrot('Shin_R', 30, 0, 0); set_wrot('Foot_R', -16, 0, 0)
        set_wrot('UpperArm_L', -30, -20, 0); set_wrot('UpperArm_R', -26, 20, 0)
        key_all(10)
        reset_pose()
        set_wloc('Pelvis', 0.0, 0.20, -0.18)
        set_wrot('Pelvis', -52, 0, 10); set_wrot('Spine', -14, 0, 4); set_wrot('Head', -10, 0, -8)
        set_wrot('Thigh_L', 14, 0, 0); set_wrot('Shin_L', 40, 0, 0)
        set_wrot('Thigh_R', 18, 0, 0); set_wrot('Shin_R', 34, 0, 0)
        set_wrot('UpperArm_L', -20, -40, 0); set_wrot('UpperArm_R', -16, 40, 0)
        key_all(24)
        for f, st in ((36, 0.0), (42, 1.0)):
            reset_pose()
            set_wloc('Pelvis', 0.0, 0.34, -0.29 - 0.01*st)
            set_wrot('Pelvis', -84 - 2*st, 0, 10); set_wrot('Spine', 4, 0, 0); set_wrot('Head', 14 + 4*st, 0, 12)
            set_wrot('Ear_L', 0, 26, 0); set_wrot('Ear_R', 0, -26, 0)
            set_wrot('Thigh_L', 4, 0, 12); set_wrot('Shin_L', 12, 0, 0)
            set_wrot('Thigh_R', 8, 0, -12); set_wrot('Shin_R', 10, 0, 0)
            set_wrot('UpperArm_L', -10, -52, 0); set_wrot('UpperArm_R', -10, 52, 0)
            key_all(f)

    build_action('Idle',  60, kf_idle)
    build_action('Walk',  32, kf_walk)
    build_action('Run',   20, kf_run)
    build_action('Aim',   26, kf_aim)
    build_action('Shoot', 24, kf_shoot)
    build_action('Hit',   22, kf_hit)
    build_action('Death', 42, kf_death)
    bpy.ops.object.mode_set(mode='OBJECT')

def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.samples = 24; scene.cycles.use_denoising = True
    scene.render.resolution_x = 640; scene.render.resolution_y = 640

    world = bpy.data.worlds.new('ArcherWorld'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
    bg.inputs['Strength'].default_value = 0.90

    temp = []
    def add_area(name, loc, rot, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc; lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo); temp.append(lo)

    add_area('A_Key', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.96, 0.90))
    add_area('A_Fill', (-2.4, -1.8, 1.4), (70, 0, -55), 110, 2.2, (0.74, 0.86, 1.0))
    add_area('A_Rim', (0.0, 2.4, 2.2), (125, 0, 0), 200, 1.4, (0.96, 0.98, 1.0))

    cam_d = bpy.data.cameras.new('A_Cam'); cam_d.lens = 52
    cam = bpy.data.objects.new('A_Cam', cam_d)
    scene.collection.objects.link(cam); scene.camera = cam; temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks: t.mute = True
    target = Vector((0.0, 0.0, 0.60))
    views = {
        'front': Vector((0.0, -2.55, 0.72)),
        'side':  Vector((-2.55, 0.0, 0.72)),
        'back':  Vector((0.0, 2.55, 0.75)),
        '45':    Vector((1.50, -2.15, 0.78)),
    }
    shots = [
        ('Idle',  1,  'front', 'archer_front.png'),
        ('Idle',  1,  '45',    'archer_45.png'),
        ('Idle',  1,  'side',  'archer_side.png'),
        ('Idle',  1,  'back',  'archer_back.png'),
        ('Aim',   26, '45',    'archer_aim_45.png'),
        ('Shoot', 8,  '45',    'archer_shoot_45.png'),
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
    col = ensure_collection('Goblin_Archer')
    mats = create_materials()

    # 1. Export standalone arrow GLB first
    build_standalone_arrow(mats)

    # 2. Build character, outfit, quiver, bow & riggable bowstring
    body = build_archer_body(col, mats)
    face_objs = build_face_and_hood(col, mats)
    outfit_objs = build_archer_outfit_and_quiver(col, mats)
    bow_obj, string_obj = build_bow_and_string(col, mats)

    # Join character parts into one mesh (keep bow & bowstring separate for clean materials & rigging)
    char_parts = [body] + face_objs + outfit_objs
    bpy.ops.object.select_all(action='DESELECT')
    for o in char_parts: o.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    char_mesh = bpy.context.active_object
    char_mesh.name = 'Goblin_Archer_Character'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ensure ground pivot at Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    if abs(min_z) > 1e-4:
        for o in (char_mesh, bow_obj, string_obj):
            o.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        for o in (char_mesh, bow_obj, string_obj): o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 3. Bake 512x512 BaseColor texture atlas
    bake_character_atlas(char_mesh)

    # 4. Rig & Animate (7 independent actions)
    arm_obj = build_rig_and_bind(char_mesh, bow_obj, string_obj)
    create_archer_animations(arm_obj)

    # Save Blender source file
    blend_path = os.path.join(OUT_DIR, 'goblin_archer.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # Export GLB to Cocos Creator paths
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

    # Export FBX
    fbx_path = os.path.join(OUT_DIR, 'goblin_archer.fbx')
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=False,
        apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
        bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    # Render showcase + Aim/Shoot checks
    render_showcase(arm_obj)

    # Report triangle counts
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for o in (char_mesh, bow_obj, string_obj):
        ev = o.evaluated_get(depsgraph)
        m = ev.to_mesh(); m.calc_loop_triangles()
        total_tris += len(m.loop_triangles)
        ev.to_mesh_clear()
    print('ARCHER_DONE:', {'triangles': total_tris, 'bones': len(arm_obj.data.bones), 'actions': [a.name for a in bpy.data.actions]})

if __name__ == '__main__':
    main()
