import bpy
import bmesh
import math
from mathutils import Vector, Matrix, Euler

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
                  noise_scale=18.0, bump_strength=0.08, ao_dark=0.52):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)

    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (300, 0)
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
    ao.location = (-350, 220)
    ao.samples = 8
    ao.inputs['Distance'].default_value = 0.14

    texcoord = nt.nodes.new('ShaderNodeTexCoord')
    texcoord.location = (-600, -100)

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.location = (-350, -100)
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = 4.0
    noise.inputs['Roughness'].default_value = 0.6
    nt.links.new(texcoord.outputs['Object'], noise.inputs['Vector'])

    if accent_color is None:
        accent_color = (
            max(0.0, base_color[0] * 0.72),
            max(0.0, base_color[1] * 0.76),
            max(0.0, base_color[2] * 0.68),
            1.0
        )

    mix_noise = nt.nodes.new('ShaderNodeMix')
    mix_noise.data_type = 'RGBA'
    mix_noise.location = (-100, 60)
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
    mix_ao.location = (100, 120)
    mix_ao.inputs['A'].default_value = dark_color
    nt.links.new(ao.outputs['AO'], mix_ao.inputs['Factor'])
    nt.links.new(mix_noise.outputs['Result'], mix_ao.inputs['B'])
    nt.links.new(mix_ao.outputs['Result'], bsdf.inputs['Base Color'])

    if bump_strength > 0.0:
        bump = nt.nodes.new('ShaderNodeBump')
        bump.location = (100, -140)
        bump.inputs['Strength'].default_value = bump_strength
        bump.inputs['Distance'].default_value = 0.008
        nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    return mat

def create_materials():
    mats = {}
    mats['skin'] = make_material(
        'M_Goblin_Skin',
        base_color=(0.22, 0.56, 0.12, 1.0),
        accent_color=(0.35, 0.68, 0.16, 1.0),
        roughness=0.48,
        subsurface=0.16,
        noise_scale=12.0,
        bump_strength=0.03,
        ao_dark=0.42
    )
    mats['skin_dark'] = make_material(
        'M_Goblin_Brow',
        base_color=(0.09, 0.25, 0.06, 1.0),
        accent_color=(0.06, 0.18, 0.04, 1.0),
        roughness=0.65,
        noise_scale=22.0,
        bump_strength=0.06,
        ao_dark=0.48
    )
    mats['hair'] = make_material(
        'M_Goblin_Hair',
        base_color=(0.08, 0.14, 0.05, 1.0),
        accent_color=(0.14, 0.22, 0.07, 1.0),
        roughness=0.72,
        noise_scale=28.0,
        bump_strength=0.08,
        ao_dark=0.45
    )
    mats['sclera'] = make_material(
        'M_Eye_Sclera',
        base_color=(0.98, 0.94, 0.80, 1.0),
        accent_color=(0.94, 0.88, 0.70, 1.0),
        roughness=0.14,
        specular=0.75,
        bump_strength=0.0,
        ao_dark=0.88
    )
    mats['iris'] = make_material(
        'M_Eye_Iris',
        base_color=(0.92, 0.36, 0.03, 1.0),
        accent_color=(0.99, 0.66, 0.06, 1.0),
        roughness=0.10,
        specular=0.85,
        bump_strength=0.0,
        ao_dark=0.72
    )
    mats['pupil'] = make_material(
        'M_Eye_Pupil',
        base_color=(0.02, 0.02, 0.03, 1.0),
        accent_color=(0.02, 0.02, 0.03, 1.0),
        roughness=0.06,
        specular=0.9,
        bump_strength=0.0,
        ao_dark=1.0
    )
    mats['teeth'] = make_material(
        'M_Teeth',
        base_color=(0.96, 0.92, 0.78, 1.0),
        accent_color=(0.86, 0.80, 0.62, 1.0),
        roughness=0.25,
        specular=0.65,
        bump_strength=0.01,
        ao_dark=0.75
    )
    mats['mouth'] = make_material(
        'M_Mouth_Inside',
        base_color=(0.38, 0.05, 0.08, 1.0),
        accent_color=(0.24, 0.03, 0.05, 1.0),
        roughness=0.45,
        bump_strength=0.02,
        ao_dark=0.38
    )
    mats['leather_dark'] = make_material(
        'M_Leather_Dark',
        base_color=(0.18, 0.09, 0.04, 1.0),
        accent_color=(0.26, 0.13, 0.06, 1.0),
        roughness=0.62,
        noise_scale=26.0,
        bump_strength=0.10,
        ao_dark=0.42
    )
    mats['leather_tan'] = make_material(
        'M_Leather_Tan',
        base_color=(0.44, 0.22, 0.08, 1.0),
        accent_color=(0.55, 0.30, 0.12, 1.0),
        roughness=0.56,
        noise_scale=24.0,
        bump_strength=0.09,
        ao_dark=0.48
    )
    mats['cloth_red'] = make_material(
        'M_Cloth_Accent',
        base_color=(0.64, 0.11, 0.08, 1.0),
        accent_color=(0.48, 0.07, 0.05, 1.0),
        roughness=0.76,
        noise_scale=30.0,
        bump_strength=0.08,
        ao_dark=0.45
    )
    mats['bronze'] = make_material(
        'M_Bronze',
        base_color=(0.82, 0.56, 0.18, 1.0),
        accent_color=(0.56, 0.36, 0.10, 1.0),
        roughness=0.30,
        metallic=0.90,
        noise_scale=20.0,
        bump_strength=0.04,
        ao_dark=0.45
    )
    mats['iron'] = make_material(
        'M_Iron_Forged',
        base_color=(0.40, 0.44, 0.49, 1.0),
        accent_color=(0.58, 0.62, 0.68, 1.0),
        roughness=0.32,
        metallic=0.88,
        noise_scale=22.0,
        bump_strength=0.07,
        ao_dark=0.40
    )
    mats['wood'] = make_material(
        'M_Wood_Handle',
        base_color=(0.28, 0.15, 0.07, 1.0),
        accent_color=(0.18, 0.09, 0.04, 1.0),
        roughness=0.70,
        noise_scale=16.0,
        bump_strength=0.09,
        ao_dark=0.48
    )
    return mats

def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

def add_loft_mesh(name, rings, cap_start=True, cap_end=True, col=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vert_rings = []
    for ring in rings:
        vring = [bm.verts.new(p) for p in ring]
        vert_rings.append(vring)
    bm.verts.ensure_lookup_table()

    n_rings = len(vert_rings)
    n_seg = len(vert_rings[0])
    for i in range(n_rings - 1):
        r0 = vert_rings[i]
        r1 = vert_rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try:
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            except ValueError:
                pass

    if cap_start and n_seg >= 3:
        center = sum((v.co for v in vert_rings[0]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(center)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try:
                bm.faces.new((vert_rings[0][jn], vert_rings[0][j], vc))
            except ValueError:
                pass
    if cap_end and n_seg >= 3:
        center = sum((v.co for v in vert_rings[-1]), Vector((0, 0, 0))) / n_seg
        vc = bm.verts.new(center)
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            try:
                bm.faces.new((vert_rings[-1][j], vert_rings[-1][jn], vc))
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    set_smooth(obj)
    if mat:
        assign_mat(obj, mat)
    return obj

def make_ring(center, rx, ry, n=14, rot_euler=(0, 0, 0)):
    rot = Euler(rot_euler, 'XYZ').to_matrix()
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        local = Vector((math.cos(a) * rx, math.sin(a) * ry, 0.0))
        pts.append(Vector(center) + rot @ local)
    return pts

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
    if mat:
        assign_mat(obj, mat)
    return obj

def add_tube_along_points(name, points, radii, n_seg=10, col=None, mat=None, cap_start=True, cap_end=True):
    rings = []
    for idx, p in enumerate(points):
        p = Vector(p)
        if idx == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif idx == len(points) - 1:
            tangent = (p - Vector(points[idx - 1])).normalized()
        else:
            tangent = (Vector(points[idx + 1]) - Vector(points[idx - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.92 else Vector((0, 1, 0))
        side = tangent.cross(up).normalized()
        up2 = side.cross(tangent).normalized()
        r = radii[idx]
        if isinstance(r, (tuple, list)):
            rx, ry = r[0], r[1]
        else:
            rx = ry = r
        ring = []
        for j in range(n_seg):
            a = 2.0 * math.pi * j / n_seg
            ring.append(p + side * (math.cos(a) * rx) + up2 * (math.sin(a) * ry))
        rings.append(ring)
    return add_loft_mesh(name, rings, cap_start=cap_start, cap_end=cap_end, col=col, mat=mat)

def add_curved_plate(name, center, radius, arc_span, z_bottom, z_top, thickness=0.016,
                     rot_euler=(0, 0, 0), seg_u=8, seg_v=3, col=None, mat=None):
    """Create a stylized curved armor plate (shoulder pauldron layer) instead of a sphere."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rot = Euler(rot_euler, 'XYZ').to_matrix()
    c = Vector(center)

    outer_grid = []
    inner_grid = []
    for iv in range(seg_v + 1):
        tv = iv / seg_v
        z = z_bottom + (z_top - z_bottom) * tv
        # Taper radius slightly toward top for natural pauldron dome
        r_cur = radius * (1.0 - 0.22 * (tv ** 1.5))
        row_out = []
        row_in = []
        for iu in range(seg_u + 1):
            tu = iu / seg_u
            ang = -arc_span * 0.5 + arc_span * tu
            p_out = c + rot @ Vector((math.cos(ang) * r_cur, math.sin(ang) * r_cur, z))
            p_in = c + rot @ Vector((math.cos(ang) * (r_cur - thickness), math.sin(ang) * (r_cur - thickness), z))
            row_out.append(bm.verts.new(p_out))
            row_in.append(bm.verts.new(p_in))
        outer_grid.append(row_out)
        inner_grid.append(row_in)

    for iv in range(seg_v):
        for iu in range(seg_u):
            bm.faces.new((outer_grid[iv][iu], outer_grid[iv][iu+1], outer_grid[iv+1][iu+1], outer_grid[iv+1][iu]))
            bm.faces.new((inner_grid[iv][iu+1], inner_grid[iv][iu], inner_grid[iv+1][iu], inner_grid[iv+1][iu+1]))

    # Close perimeter edges
    for iu in range(seg_u):
        bm.faces.new((inner_grid[0][iu], inner_grid[0][iu+1], outer_grid[0][iu+1], outer_grid[0][iu]))
        bm.faces.new((outer_grid[seg_v][iu], outer_grid[seg_v][iu+1], inner_grid[seg_v][iu+1], inner_grid[seg_v][iu]))
    for iv in range(seg_v):
        bm.faces.new((outer_grid[iv][0], outer_grid[iv+1][0], inner_grid[iv+1][0], inner_grid[iv][0]))
        bm.faces.new((inner_grid[iv][seg_u], inner_grid[iv+1][seg_u], outer_grid[iv+1][seg_u], outer_grid[iv][seg_u]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    set_smooth(obj)
    if mat:
        assign_mat(obj, mat)
    return obj

def build_body_organic(col, mats):
    parts = []

    # 1. HEAD CRANIUM + JAW + CHEEKS (facing -Y in Blender -> +Z in GLB)
    head_rings = [
        make_ring((0, 0.00, 0.78), 0.10, 0.11, 20),
        make_ring((0, -0.02, 0.82), 0.165, 0.16, 20),
        make_ring((0, -0.01, 0.88), 0.215, 0.19, 20),
        make_ring((0, 0.00, 0.95), 0.238, 0.205, 20),
        make_ring((0, 0.01, 1.03), 0.215, 0.20, 20),
        make_ring((0, 0.02, 1.11), 0.175, 0.175, 20),
        make_ring((0, 0.02, 1.16), 0.11, 0.11, 20),
        make_ring((0, 0.02, 1.185), 0.04, 0.04, 20),
    ]
    parts.append(add_loft_mesh('Body_Head', head_rings, col=col, mat=mats['skin']))

    for s in (-1, 1):
        parts.append(add_ellipsoid(f'Body_Cheek_{s}', (s * 0.132, -0.11, 0.91), (0.095, 0.085, 0.072), (0, 0, s * 0.25), seg=16, ring=12, col=col, mat=mats['skin']))
        parts.append(add_ellipsoid(f'Body_BrowRidge_{s}', (s * 0.092, -0.168, 1.022), (0.092, 0.058, 0.040), (0.18, s * 0.22, -s * 0.18), seg=14, ring=10, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('Body_Chin', (0, -0.125, 0.808), (0.098, 0.088, 0.062), (0.2, 0, 0), seg=14, ring=10, col=col, mat=mats['skin']))

    # 2. HOOKED GOBLIN NOSE
    nose_pts = [
        (0, -0.17, 0.985),
        (0, -0.245, 0.965),
        (0, -0.305, 0.935),
        (0, -0.325, 0.905),
        (0, -0.295, 0.885),
    ]
    nose_rad = [(0.044, 0.042), (0.048, 0.045), (0.045, 0.042), (0.036, 0.032), (0.020, 0.018)]
    parts.append(add_tube_along_points('Body_Nose', nose_pts, nose_rad, n_seg=14, col=col, mat=mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'Body_NostrilWing_{s}', (s * 0.036, -0.235, 0.915), (0.033, 0.035, 0.026), seg=12, ring=8, col=col, mat=mats['skin']))

    # 3. HUGE SWEPT-BACK POINTED GOBLIN EARS (thicker near tip so voxel remesh stays crisp & smooth)
    for s in (-1, 1):
        ear_pts = [
            (s * 0.19, 0.01, 0.96),
            (s * 0.30, 0.05, 0.988),
            (s * 0.42, 0.105, 1.022),
            (s * 0.53, 0.165, 1.055),
            (s * 0.60, 0.215, 1.075),
        ]
        ear_rad = [(0.046, 0.072), (0.040, 0.066), (0.032, 0.052), (0.022, 0.034), (0.012, 0.016)]
        parts.append(add_tube_along_points(f'Body_Ear_{s}', ear_pts, ear_rad, n_seg=14, col=col, mat=mats['skin']))

    # 4. COMPACT MUSCULAR TORSO (slimmed slightly inside vest so zero clipping!)
    torso_rings = [
        make_ring((0, 0.01, 0.38), 0.120, 0.100, 18),
        make_ring((0, 0.00, 0.45), 0.142, 0.118, 18),
        make_ring((0, -0.01, 0.53), 0.138, 0.118, 18),
        make_ring((0, -0.01, 0.62), 0.168, 0.130, 18),
        make_ring((0, 0.00, 0.70), 0.178, 0.130, 18),
        make_ring((0, 0.01, 0.76), 0.112, 0.102, 18),
        make_ring((0, 0.01, 0.82), 0.095, 0.090, 18),
    ]
    parts.append(add_loft_mesh('Body_Torso', torso_rings, col=col, mat=mats['skin']))
    for s in (-1, 1):
        parts.append(add_ellipsoid(f'Body_Delt_{s}', (s * 0.21, 0.00, 0.685), (0.080, 0.078, 0.078), seg=14, ring=10, col=col, mat=mats['skin']))

    # 5. ARMS & HANDS
    l_arm_pts = [
        (0.205, 0.00, 0.68),
        (0.285, 0.01, 0.58),
        (0.345, -0.02, 0.48),
        (0.375, -0.09, 0.39),
    ]
    l_arm_rad = [0.066, 0.058, 0.064, 0.054]
    parts.append(add_tube_along_points('Body_Arm_L', l_arm_pts, l_arm_rad, n_seg=14, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('Body_Hand_L', (0.385, -0.125, 0.355), (0.064, 0.070, 0.060), (0.2, 0.1, -0.2), seg=14, ring=10, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('Body_Thumb_L', (0.335, -0.155, 0.365), (0.030, 0.040, 0.026), (0.3, -0.3, 0.4), seg=10, ring=8, col=col, mat=mats['skin']))

    # Right arm raised slightly forward-outward to showcase the war cleaver!
    r_arm_pts = [
        (-0.205, 0.00, 0.68),
        (-0.295, -0.02, 0.58),
        (-0.365, -0.07, 0.50),
        (-0.405, -0.17, 0.48),
    ]
    r_arm_rad = [0.066, 0.058, 0.064, 0.054]
    parts.append(add_tube_along_points('Body_Arm_R', r_arm_pts, r_arm_rad, n_seg=14, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('Body_Hand_R', (-0.415, -0.21, 0.48), (0.064, 0.070, 0.062), (0.1, 0.0, 0.2), seg=14, ring=10, col=col, mat=mats['skin']))
    parts.append(add_ellipsoid('Body_Thumb_R', (-0.365, -0.23, 0.505), (0.030, 0.040, 0.026), (0.2, 0.3, -0.3), seg=10, ring=8, col=col, mat=mats['skin']))

    # 6. LEGS (feet stop inside boots so zero green clipping on boot top!)
    for s in (-1, 1):
        leg_pts = [
            (s * 0.105, 0.00, 0.41),
            (s * 0.135, -0.020, 0.29),
            (s * 0.145, 0.00, 0.17),
            (s * 0.148, -0.01, 0.08),
        ]
        leg_rad = [0.080, 0.070, 0.060, 0.050]
        parts.append(add_tube_along_points(f'Body_Leg_{s}', leg_pts, leg_rad, n_seg=14, col=col, mat=mats['skin']))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = 'Goblin_Body'

    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.0095
    remesh.adaptivity = 0.0
    remesh.use_smooth_shade = True

    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.55
    smooth.iterations = 7

    bpy.ops.object.modifier_apply(modifier=remesh.name)
    bpy.ops.object.modifier_apply(modifier=smooth.name)

    # Sculpt eye sockets & wide mischievous grin cavity
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for v in bm.verts:
        co = v.co
        for s in (-1, 1):
            ec = Vector((s * 0.085, -0.175, 0.972))
            d = (co - ec).length
            if d < 0.072 and co.y < -0.11:
                t = (1.0 - d / 0.072) ** 1.6
                v.co.y += 0.032 * t
        if -0.135 < co.x < 0.135 and 0.822 < co.z < 0.896 and co.y < -0.12:
            grin_z = 0.855 + 0.026 * ((co.x / 0.125) ** 2)
            dz = abs(co.z - grin_z)
            if dz < 0.034:
                tx = max(0.0, 1.0 - (abs(co.x) / 0.135) ** 2)
                tz = (1.0 - dz / 0.034) ** 1.5
                v.co.y += 0.040 * tx * tz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body.data)
    bm.free()

    # Decimate body cleanly to ~3,200 triangles
    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = 0.085
    dec.use_collapse_triangulate = False
    bpy.ops.object.modifier_apply(modifier=dec.name)

    set_smooth(body)
    assign_mat(body, mats['skin'])
    return body

def build_face_features(col, mats):
    objs = []
    for s in (-1, 1):
        eye = add_ellipsoid(f'Eye_Sclera_{s}', (s * 0.085, -0.175, 0.972), (0.052, 0.044, 0.052), (0, 0, -s * 0.12), seg=12, ring=8, col=col, mat=mats['sclera'])
        objs.append(eye)
        iris = add_ellipsoid(f'Eye_Iris_{s}', (s * 0.082, -0.210, 0.972), (0.032, 0.016, 0.034), (0, 0, -s * 0.12), seg=10, ring=6, col=col, mat=mats['iris'])
        objs.append(iris)
        pupil = add_ellipsoid(f'Eye_Pupil_{s}', (s * 0.081, -0.221, 0.972), (0.017, 0.010, 0.019), (0, 0, -s * 0.12), seg=8, ring=6, col=col, mat=mats['pupil'])
        objs.append(pupil)
        hl = add_ellipsoid(f'Eye_Highlight_{s}', (s * 0.072 + 0.012, -0.224, 0.985), (0.008, 0.006, 0.008), seg=6, ring=5, col=col, mat=mats['teeth'])
        objs.append(hl)

        brow_pts = [
            (s * 0.022, -0.214, 1.012),
            (s * 0.085, -0.220, 1.036),
            (s * 0.152, -0.195, 1.055),
        ]
        brow_rad = [(0.022, 0.018), (0.024, 0.019), (0.013, 0.011)]
        objs.append(add_tube_along_points(f'Brow_{s}', brow_pts, brow_rad, n_seg=8, col=col, mat=mats['skin_dark']))

    # Wild spiky goblin hair tuft on crown (gives awesome Clash-style silhouette!)
    tuft_specs = [
        ([(0.0, 0.00, 1.15), (0.0, -0.05, 1.24), (0.0, -0.09, 1.29)], [0.042, 0.026, 0.005]),
        ([(0.0, 0.05, 1.14), (0.0, 0.03, 1.23), (0.0, 0.02, 1.28)], [0.038, 0.022, 0.005]),
        ([(0.04, 0.02, 1.15), (0.07, -0.01, 1.22), (0.09, -0.03, 1.26)], [0.030, 0.018, 0.004]),
        ([(-0.04, 0.02, 1.15), (-0.07, -0.01, 1.22), (-0.09, -0.03, 1.26)], [0.030, 0.018, 0.004]),
    ]
    for idx, (pts, rads) in enumerate(tuft_specs):
        objs.append(add_tube_along_points(f'Hair_Tuft_{idx}', pts, rads, n_seg=7, col=col, mat=mats['hair']))

    # Mouth interior
    mouth_bg = add_ellipsoid('Mouth_Interior', (0, -0.168, 0.858), (0.112, 0.042, 0.028), (0.1, 0, 0), seg=12, ring=8, col=col, mat=mats['mouth'])
    objs.append(mouth_bg)

    # Upper teeth row
    for i in range(-2, 3):
        tx = i * 0.032
        ty = -0.197 + abs(i) * 0.011
        tz = 0.866 + (i * i) * 0.002
        tooth = add_ellipsoid(f'Tooth_Up_{i}', (tx, ty, tz), (0.015, 0.011, 0.015), seg=8, ring=6, col=col, mat=mats['teeth'])
        objs.append(tooth)

    # Two bold symmetrical lower fangs poking up clearly!
    for s in (-1, 1):
        fang_pts = [
            (s * 0.074, -0.192, 0.834),
            (s * 0.078, -0.208, 0.864),
            (s * 0.082, -0.214, 0.892),
        ]
        fang_rad = [0.017, 0.011, 0.002]
        objs.append(add_tube_along_points(f'Fang_{s}', fang_pts, fang_rad, n_seg=7, col=col, mat=mats['teeth']))

    # Bronze ear ring on left ear (+X)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.034, minor_radius=0.008,
        major_segments=12, minor_segments=6,
        location=(0.45, 0.125, 0.995),
        rotation=(0.3, 0.8, 0.4)
    )
    ring_obj = bpy.context.active_object
    ring_obj.name = 'Ear_Ring_Bronze'
    set_smooth(ring_obj)
    assign_mat(ring_obj, mats['bronze'])
    objs.append(ring_obj)

    return objs

def build_armor_and_outfit(col, mats):
    objs = []

    # 1. Stitched Brown Leather Vest (cleanly encloses torso with zero clipping)
    vest_rings = [
        make_ring((0, 0.00, 0.46), 0.168, 0.145, 16),
        make_ring((0, -0.01, 0.55), 0.172, 0.152, 16),
        make_ring((0, -0.01, 0.63), 0.202, 0.165, 16),
        make_ring((0, 0.00, 0.715), 0.206, 0.156, 16),
    ]
    vest = add_loft_mesh('Armor_Vest', vest_rings, cap_start=True, cap_end=False, col=col, mat=mats['leather_dark'])
    objs.append(vest)

    # Diagonal leather chest strap with bronze clasp
    strap_pts = [
        (-0.155, -0.135, 0.72),
        (-0.05, -0.172, 0.64),
        (0.06, -0.168, 0.56),
        (0.155, -0.130, 0.49),
    ]
    objs.append(add_tube_along_points('Armor_ChestStrap', strap_pts, [(0.026, 0.012)] * 4, n_seg=8, col=col, mat=mats['leather_tan']))

    # 2. Layered Curved Leather Shoulder Pauldron (+X) — NO sphere look!
    pauldron_top = add_curved_plate(
        'Armor_Pauldron_Top',
        center=(0.205, 0.00, 0.68),
        radius=0.125, arc_span=math.radians(175),
        z_bottom=-0.02, z_top=0.075, thickness=0.018,
        rot_euler=(0.0, math.radians(-22), 0.0),
        seg_u=8, seg_v=3, col=col, mat=mats['leather_tan']
    )
    pauldron_bot = add_curved_plate(
        'Armor_Pauldron_Bot',
        center=(0.220, 0.00, 0.635),
        radius=0.115, arc_span=math.radians(155),
        z_bottom=-0.03, z_top=0.045, thickness=0.015,
        rot_euler=(0.0, math.radians(-12), 0.0),
        seg_u=8, seg_v=2, col=col, mat=mats['leather_dark']
    )
    objs.extend([pauldron_top, pauldron_bot])

    # Bronze rivets along pauldron rim
    for a in (-0.7, 0.0, 0.7):
        rx = 0.215 + math.cos(a) * 0.125
        ry = math.sin(a) * 0.125
        rz = 0.685
        objs.append(add_ellipsoid(f'Pauldron_Rivet_{a:.1f}', (rx, ry, rz), (0.013, 0.013, 0.013), seg=6, ring=5, col=col, mat=mats['bronze']))

    # 3. Chunky Leather Belt + Forged Bronze Buckle + Red Loincloth + Side Pouch
    belt_rings = [
        make_ring((0, 0.00, 0.445), 0.176, 0.155, 16),
        make_ring((0, 0.00, 0.475), 0.184, 0.162, 16),
        make_ring((0, 0.00, 0.505), 0.180, 0.158, 16),
    ]
    objs.append(add_loft_mesh('Armor_Belt', belt_rings, cap_start=False, cap_end=False, col=col, mat=mats['leather_dark']))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, -0.168, 0.475))
    buckle = bpy.context.active_object
    buckle.name = 'Armor_Buckle'
    buckle.scale = (0.105, 0.032, 0.085)
    bpy.ops.object.transform_apply(scale=True)
    bev = buckle.modifiers.new('Bevel', 'BEVEL')
    bev.width = 0.012
    bev.segments = 1
    bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth(buckle)
    assign_mat(buckle, mats['bronze'])
    objs.append(buckle)

    for side_y, tag in ((-0.148, 'Front'), (0.138, 'Back')):
        cloth_rings = [
            make_ring((0, side_y, 0.45), 0.105, 0.022, 10),
            make_ring((0, side_y * 1.06, 0.36), 0.115, 0.020, 10),
            make_ring((0, side_y * 1.12, 0.27), 0.085, 0.016, 10),
        ]
        objs.append(add_loft_mesh(f'Armor_Cloth_{tag}', cloth_rings, col=col, mat=mats['cloth_red']))

    pouch = add_ellipsoid('Armor_Pouch', (0.188, -0.02, 0.42), (0.052, 0.065, 0.068), (0, -0.15, 0), seg=10, ring=8, col=col, mat=mats['leather_tan'])
    objs.append(pouch)

    # 4. Leather Bracers
    bracer_l = add_tube_along_points(
        'Armor_Bracer_L',
        [(0.335, -0.015, 0.49), (0.365, -0.07, 0.415)],
        [0.074, 0.068], n_seg=10, col=col, mat=mats['leather_tan']
    )
    bracer_r = add_tube_along_points(
        'Armor_Bracer_R',
        [(-0.355, -0.065, 0.51), (-0.395, -0.145, 0.49)],
        [0.074, 0.068], n_seg=10, col=col, mat=mats['leather_tan']
    )
    objs.extend([bracer_l, bracer_r])

    # 5. Chunky Leather Boots (completely encloses feet, flat sole at Z=0.0)
    for s in (-1, 1):
        boot_shin = add_tube_along_points(
            f'Armor_BootShin_{s}',
            [(s * 0.145, 0.00, 0.215), (s * 0.148, -0.01, 0.07)],
            [0.078, 0.068], n_seg=12, col=col, mat=mats['leather_dark']
        )
        boot_cuff = add_tube_along_points(
            f'Armor_BootCuff_{s}',
            [(s * 0.145, 0.00, 0.23), (s * 0.145, 0.00, 0.19)],
            [0.088, 0.082], n_seg=12, col=col, mat=mats['leather_tan']
        )
        boot_foot = add_ellipsoid(
            f'Armor_BootFoot_{s}',
            (s * 0.152, -0.068, 0.055),
            (0.085, 0.132, 0.056),
            (0, 0, -s * 0.15), seg=12, ring=8, col=col, mat=mats['leather_dark']
        )
        # Flatten sole to Z=0.0
        bm = bmesh.new()
        bm.from_mesh(boot_foot.data)
        mat_w = boot_foot.matrix_world
        inv_w = mat_w.inverted()
        for v in bm.verts:
            wv = mat_w @ v.co
            if wv.z < 0.0:
                wv.z = 0.0
                v.co = inv_w @ wv
        bm.to_mesh(boot_foot.data)
        bm.free()
        objs.extend([boot_shin, boot_cuff, boot_foot])

    return objs

def build_weapon_war_cleaver(col, mats):
    """Build iconic Goblin Spiked War Cleaver angled outward-forward for clear heroic silhouette."""
    objs = []
    pivot = bpy.data.objects.new('Weapon_Cleaver_Root', None)
    link_obj(pivot, col)
    pivot.location = (-0.415, -0.21, 0.48)
    # Angled forward & slightly outward so full blade silhouette reads cleanly from front & 3/4
    pivot.rotation_euler = Euler((math.radians(-42), math.radians(-38), math.radians(18)), 'XYZ')

    handle = add_tube_along_points(
        'Weapon_Handle',
        [(0, 0, -0.18), (0, 0, 0.0), (0, 0, 0.22)],
        [0.026, 0.024, 0.030], n_seg=10, col=col, mat=mats['wood']
    )
    handle.parent = pivot
    objs.append(handle)

    pommel = add_ellipsoid('Weapon_Pommel', (0, 0, -0.20), (0.042, 0.042, 0.036), seg=10, ring=6, col=col, mat=mats['bronze'])
    pommel.parent = pivot
    objs.append(pommel)

    for gz in (-0.07, 0.0, 0.07):
        wrap = add_ellipsoid(f'Weapon_Wrap_{gz:.2f}', (0, 0, gz), (0.030, 0.030, 0.022), seg=10, ring=6, col=col, mat=mats['leather_tan'])
        wrap.parent = pivot
        objs.append(wrap)

    guard = add_ellipsoid('Weapon_Guard', (0, 0, 0.22), (0.056, 0.046, 0.032), seg=10, ring=6, col=col, mat=mats['bronze'])
    guard.parent = pivot
    objs.append(guard)

    blade_mesh = bpy.data.meshes.new('Weapon_Blade')
    bm = bmesh.new()
    profile = [
        (0.04, 0.23),
        (0.05, 0.46),
        (0.07, 0.68),
        (-0.02, 0.76),
        (-0.165, 0.66),
        (-0.155, 0.50),
        (-0.105, 0.46),
        (-0.145, 0.41),
        (-0.085, 0.25),
    ]
    thick = 0.022
    front_verts = []
    back_verts = []
    for y, z in profile:
        tx = thick * (0.28 if y < -0.06 else 1.0)
        front_verts.append(bm.verts.new((tx, y, z)))
        back_verts.append(bm.verts.new((-tx, y, z)))
    bm.faces.new(front_verts)
    bm.faces.new(list(reversed(back_verts)))
    n = len(profile)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((front_verts[i], front_verts[inext], back_verts[inext], back_verts[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(blade_mesh)
    bm.free()

    blade = bpy.data.objects.new('Weapon_Blade', blade_mesh)
    link_obj(blade, col)
    bev = blade.modifiers.new('Bevel', 'BEVEL')
    bev.width = 0.006
    bev.segments = 1
    bpy.ops.object.modifier_apply(modifier=bev.name)
    set_smooth(blade)
    assign_mat(blade, mats['iron'])
    blade.parent = pivot
    objs.append(blade)

    for sz in (0.39, 0.57):
        spike = add_tube_along_points(
            f'Weapon_Spike_{sz:.2f}',
            [(0, 0.05, sz), (0, 0.14, sz + 0.02)],
            [0.022, 0.003], n_seg=6, col=col, mat=mats['iron']
        )
        spike.parent = pivot
        objs.append(spike)

    for rz in (0.32, 0.53):
        rivet = add_ellipsoid(f'Weapon_Rivet_{rz:.2f}', (0, 0.0, rz), (0.026, 0.016, 0.016), seg=6, ring=5, col=col, mat=mats['bronze'])
        rivet.parent = pivot
        objs.append(rivet)

    return pivot, objs

def setup_studio_scene():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 32
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960

    world = bpy.data.worlds.new('StudioWorld')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.14, 0.17, 0.23, 1.0)
        bg.inputs['Strength'].default_value = 0.90

    studio_col = ensure_collection('Studio_Setup')

    def add_area(name, loc, rot_deg, energy, size, color):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        studio_col.objects.link(lo)
        return lo

    add_area('KeyLight', (2.2, -2.5, 2.5), (52, 0, 42), 260, 1.8, (1.0, 0.96, 0.90))
    add_area('FillLight', (-2.4, -1.8, 1.4), (70, 0, -55), 110, 2.2, (0.74, 0.86, 1.0))
    add_area('RimLight', (0.0, 2.4, 2.2), (125, 0, 0), 210, 1.4, (0.96, 0.98, 1.0))

    cam_data = bpy.data.cameras.new('HeroCam')
    cam_data.lens = 55
    cam = bpy.data.objects.new('HeroCam', cam_data)
    studio_col.objects.link(cam)
    cam.location = (1.10, -2.35, 0.90)
    direction = Vector((0.0, 0.0, 0.62)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

def build():
    clear_scene()
    col = ensure_collection('Goblin_Hero')
    mats = create_materials()

    build_body_organic(col, mats)
    build_face_features(col, mats)
    build_armor_and_outfit(col, mats)
    build_weapon_war_cleaver(col, mats)

    setup_studio_scene()

    blend_path = '/Users/mac/Documents/code/game3/assets/models/goblin_v2/goblin_warrior_v2.blend'
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    for obj in col.objects:
        if obj.type == 'MESH':
            ev = obj.evaluated_get(depsgraph)
            m = ev.to_mesh()
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            ev.to_mesh_clear()

    return {
        'blend': blend_path,
        'total_triangles': total_tris,
        'mesh_objects': sum(1 for o in col.objects if o.type == 'MESH')
    }

if __name__ == '__main__':
    res = build()
    print('BUILD_RESULT:', res)
