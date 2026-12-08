import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT_DIR = '/Users/mac/Documents/code/game3'
OUT_DIR = os.path.join(ROOT_DIR, 'assets/models/goblin_scrap_tyrant')
MODELS_DIR = os.path.join(ROOT_DIR, 'assets/models')
RES_MODELS_DIR = os.path.join(ROOT_DIR, 'assets/resources/models')
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RES_MODELS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    if obj.name not in col.objects:
        col.objects.link(obj)


def set_smooth(obj):
    if obj.type == 'MESH' and obj.data:
        obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
        obj.data.update()


def make_styled_material(name, base_color, accent_color=None, dark_color=None,
                         roughness=0.72, metallic=0.0, noise_scale=7.0,
                         emission_color=None, emission_strength=0.0,
                         use_procedural=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.28 if metallic < 0.2 else 0.55

    if accent_color is None or not use_procedural:
        bsdf.inputs['Base Color'].default_value = (*base_color, 1.0)
    else:
        tex_coord = nt.nodes.new('ShaderNodeTexCoord')
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = noise_scale
        noise.inputs['Detail'].default_value = 4.0
        noise.inputs['Roughness'].default_value = 0.62
        nt.links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.26
        ramp.color_ramp.elements[0].color = (*(dark_color or base_color), 1.0)
        e1 = ramp.color_ramp.elements.new(0.54)
        e1.color = (*base_color, 1.0)
        ramp.color_ramp.elements[2].position = 0.80
        ramp.color_ramp.elements[2].color = (*accent_color, 1.0)
        nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    if emission_color is not None and emission_strength > 0.0:
        if 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = (*emission_color, 1.0)
            bsdf.inputs['Emission Strength'].default_value = emission_strength

    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def create_materials():
    return {
        'skin': make_styled_material(
            'M_Tyrant_Skin',
            base_color=(0.18, 0.30, 0.14),
            accent_color=(0.28, 0.40, 0.19),
            dark_color=(0.10, 0.18, 0.08),
            roughness=0.76, metallic=0.0, noise_scale=4.5, use_procedural=True,
        ),
        'nose': make_styled_material(
            'M_Tyrant_RedNose',
            base_color=(0.62, 0.17, 0.14),
            accent_color=(0.76, 0.26, 0.20),
            dark_color=(0.40, 0.11, 0.10),
            roughness=0.58, metallic=0.0, noise_scale=8.0,
        ),
        'mouth': make_styled_material(
            'M_Tyrant_Mouth',
            base_color=(0.24, 0.06, 0.07),
            roughness=0.65, metallic=0.0,
        ),
        'tooth': make_styled_material(
            'M_Tyrant_YellowTooth',
            base_color=(0.78, 0.68, 0.34),
            accent_color=(0.88, 0.80, 0.48),
            dark_color=(0.48, 0.39, 0.16),
            roughness=0.45, metallic=0.0, noise_scale=12.0,
        ),
        'eye_white': make_styled_material(
            'M_Tyrant_EyeYellow',
            base_color=(0.94, 0.78, 0.18),
            roughness=0.22, metallic=0.0,
        ),
        'eye_pupil': make_styled_material(
            'M_Tyrant_EyePupil',
            base_color=(0.06, 0.03, 0.02),
            roughness=0.12, metallic=0.0,
        ),
        'leather': make_styled_material(
            'M_Tyrant_Leather',
            base_color=(0.14, 0.09, 0.06),
            accent_color=(0.24, 0.15, 0.10),
            dark_color=(0.07, 0.04, 0.03),
            roughness=0.82, metallic=0.0, noise_scale=9.0,
        ),
        'eyepatch': make_styled_material(
            'M_Tyrant_Eyepatch',
            base_color=(0.07, 0.06, 0.06),
            accent_color=(0.15, 0.13, 0.12),
            dark_color=(0.03, 0.03, 0.03),
            roughness=0.78, metallic=0.0, noise_scale=10.0,
        ),
        'cape': make_styled_material(
            'M_Tyrant_Cape',
            base_color=(0.44, 0.06, 0.06),
            accent_color=(0.48, 0.11, 0.09),
            dark_color=(0.19, 0.03, 0.04),
            roughness=0.88, metallic=0.0, noise_scale=5.5,
        ),
        'fur': make_styled_material(
            'M_Tyrant_RoyalFur',
            base_color=(0.30, 0.22, 0.15),
            roughness=0.92, metallic=0.0,
        ),
        'gem_red': make_styled_material(
            'M_Tyrant_RoyalGem',
            base_color=(0.86, 0.08, 0.10),
            roughness=0.18, metallic=0.1,
            emission_color=(0.65, 0.05, 0.06),
            emission_strength=0.7,
        ),
        'crown_iron': make_styled_material(
            'M_Tyrant_CrownIron',
            base_color=(0.20, 0.17, 0.15),
            accent_color=(0.36, 0.21, 0.12),
            dark_color=(0.08, 0.08, 0.09),
            roughness=0.62, metallic=0.72, noise_scale=9.0,
        ),
        'door_iron': make_styled_material(
            'M_Tyrant_DoorRust',
            base_color=(0.34, 0.17, 0.10),
            accent_color=(0.48, 0.22, 0.10),
            dark_color=(0.12, 0.11, 0.11),
            roughness=0.68, metallic=0.66, noise_scale=6.5,
        ),
        'chain_iron': make_styled_material(
            'M_Tyrant_ChainIron',
            base_color=(0.18, 0.19, 0.21),
            accent_color=(0.30, 0.26, 0.22),
            dark_color=(0.09, 0.09, 0.11),
            roughness=0.52, metallic=0.82, noise_scale=11.0,
        ),
        'brass': make_styled_material(
            'M_Tyrant_Brass',
            base_color=(0.76, 0.55, 0.16),
            accent_color=(0.72, 0.56, 0.24),
            dark_color=(0.30, 0.22, 0.09),
            roughness=0.36, metallic=0.84, noise_scale=10.0,
        ),
        'bone': make_styled_material(
            'M_Tyrant_Bone',
            base_color=(0.76, 0.71, 0.57),
            accent_color=(0.86, 0.82, 0.69),
            dark_color=(0.49, 0.43, 0.32),
            roughness=0.68, metallic=0.0, noise_scale=8.0,
        ),
        'mushroom_glow': make_styled_material(
            'M_Tyrant_MushroomGlow',
            base_color=(0.15, 0.92, 0.72),
            accent_color=(0.48, 1.0, 0.84),
            dark_color=(0.07, 0.48, 0.42),
            roughness=0.35, metallic=0.0, noise_scale=9.0,
            emission_color=(0.14, 0.96, 0.74),
            emission_strength=3.6,
        ),
        'mushroom_stem': make_styled_material(
            'M_Tyrant_MushroomStem',
            base_color=(0.66, 0.86, 0.76),
            roughness=0.52, metallic=0.0,
            emission_color=(0.12, 0.55, 0.44),
            emission_strength=0.65,
        ),
        'loincloth': make_styled_material(
            'M_Tyrant_Loincloth',
            base_color=(0.24, 0.17, 0.12),
            accent_color=(0.33, 0.24, 0.16),
            dark_color=(0.13, 0.09, 0.06),
            roughness=0.86, metallic=0.0, noise_scale=7.0,
        ),
    }


def add_cylinder(bm, p0, p1, r0, r1=None, segs=10):
    p0 = Vector(p0)
    p1 = Vector(p1)
    if r1 is None:
        r1 = r0
    v = p1 - p0
    length = v.length
    if length < 1e-5:
        return
    rot = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()
    mat = Matrix.Translation((p0 + p1) * 0.5) @ rot
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=mat
    )


def add_sphere(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0), segs=12, rings=8):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)


def add_box(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_torus_link(bm, center, normal, major_r, minor_r, segs_u=10, segs_v=6):
    center = Vector(center)
    normal = Vector(normal).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(normal).to_matrix().to_4x4()
    mat = Matrix.Translation(center) @ rot
    ring_verts = []
    for i in range(segs_u):
        a = 2.0 * math.pi * i / segs_u
        ca, sa = math.cos(a), math.sin(a)
        loop = []
        for j in range(segs_v):
            b = 2.0 * math.pi * j / segs_v
            cb, sb = math.cos(b), math.sin(b)
            r = major_r + minor_r * cb
            # Slightly elongated oval link
            p = Vector((r * ca * 1.25, r * sa * 0.88, minor_r * sb))
            loop.append(bm.verts.new(mat @ p))
        ring_verts.append(loop)
    for i in range(segs_u):
        ni = (i + 1) % segs_u
        for j in range(segs_v):
            nj = (j + 1) % segs_v
            bm.faces.new((ring_verts[i][j], ring_verts[ni][j], ring_verts[ni][nj], ring_verts[i][nj]))


def make_mesh_obj(name, bm, mat, col):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if mat is not None:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    set_smooth(obj)
    return obj


def build_seamless_body(col, mats):
    """
    Goblin Scrap Tyrant (~2.85m tall, ~3x normal goblin mass):
    - Massive protruding sagging belly that dominates the silhouette
    - Wide heavy shoulders, thick short neck, burly arms
    - Short bowed legs (罗圈腿) with wide flat feet planted at Z=0
    - Sculpted head with brow ridge, cheekbones, open snarling jaw, pointed ears
    """
    bm = bmesh.new()

    # --- Pelvis & massive sagging belly ---
    add_sphere(bm, (0.0, 0.04, 0.92), (0.68, 0.56, 0.44), segs=18, rings=12)
    # Giant overhanging belly (protruding forward -Y and sagging down)
    add_sphere(bm, (0.0, -0.34, 1.18), (0.76, 0.68, 0.58), rot=(0.18, 0, 0), segs=20, rings=14)
    add_sphere(bm, (0.0, -0.44, 0.98), (0.68, 0.56, 0.38), rot=(0.28, 0, 0), segs=18, rings=12)
    # Love handles / heavy flanks
    for s in (-1, 1):
        add_sphere(bm, (s * 0.58, -0.06, 1.14), (0.34, 0.42, 0.38), segs=14, rings=10)

    # --- Broad upper torso, hunched back & thick shoulders ---
    add_sphere(bm, (0.0, 0.02, 1.66), (0.74, 0.54, 0.46), segs=18, rings=12)
    add_sphere(bm, (0.0, 0.16, 1.88), (0.64, 0.44, 0.34), rot=(-0.20, 0, 0), segs=16, rings=10)
    # Pectorals / heavy chest sag
    for s in (-1, 1):
        add_sphere(bm, (s * 0.34, -0.34, 1.66), (0.32, 0.24, 0.22), rot=(0.15, 0, s * -0.18), segs=12, rings=8)
        # Massive deltoids / trapezius
        add_sphere(bm, (s * 0.72, 0.02, 1.88), (0.36, 0.34, 0.32), segs=14, rings=10)
        add_sphere(bm, (s * 0.38, 0.08, 2.04), (0.34, 0.28, 0.22), segs=12, rings=8)

    # --- Thick short neck & arrogantly tilted head ---
    add_cylinder(bm, (0.0, 0.02, 1.94), (0.0, -0.04, 2.18), 0.32, 0.28, segs=14)
    # Cranium (tilted slightly back for arrogant chin-up stance)
    add_sphere(bm, (0.0, -0.06, 2.44), (0.36, 0.38, 0.34), rot=(-0.10, 0, 0), segs=18, rings=12)
    # Heavy brow ridge
    add_sphere(bm, (0.0, -0.34, 2.54), (0.32, 0.14, 0.10), rot=(-0.10, 0, 0), segs=14, rings=8)
    # Cheekbones & jowls
    for s in (-1, 1):
        add_sphere(bm, (s * 0.24, -0.28, 2.36), (0.16, 0.16, 0.13), segs=12, rings=8)
        add_sphere(bm, (s * 0.22, -0.20, 2.22), (0.17, 0.18, 0.14), segs=12, rings=8)
    # Wide protruding jaw & chin
    add_sphere(bm, (0.0, -0.32, 2.20), (0.28, 0.22, 0.15), rot=(-0.12, 0, 0), segs=14, rings=10)
    # Double chin fold
    add_sphere(bm, (0.0, -0.22, 2.08), (0.26, 0.20, 0.11), segs=12, rings=8)

    # --- Long pointed goblin ears ---
    for s in (-1, 1):
        add_cylinder(bm, (s * 0.33, -0.04, 2.46), (s * 0.68, 0.10, 2.54), 0.10, 0.045, segs=10)
        add_cylinder(bm, (s * 0.68, 0.10, 2.54), (s * 0.86, 0.18, 2.50), 0.045, 0.015, segs=8)

    # --- Burly arms (Right arm holds huge door hammer, Left arm holds bone staff) ---
    # Right side is -X, Left side is +X (character faces -Y)
    arm_specs = [
        (-1, (-0.78, 0.00, 1.84), (-1.04, -0.10, 1.38), (-1.06, -0.32, 0.96)),
        ( 1, ( 0.78, 0.00, 1.84), ( 1.04, -0.08, 1.40), ( 1.04, -0.30, 1.02)),
    ]
    for s, sh, el, wr in arm_specs:
        add_cylinder(bm, sh, el, 0.24, 0.20, segs=12)
        add_sphere(bm, el, (0.20, 0.20, 0.20), segs=10, rings=8)
        add_cylinder(bm, el, wr, 0.21, 0.17, segs=12)
        # Big meaty fists wrapped around weapon grips
        add_sphere(bm, wr, (0.17, 0.18, 0.16), segs=12, rings=8)
        # Curled fingers & thumb
        for fi in range(3):
            fz = wr[2] - 0.05 + fi * 0.05
            add_sphere(bm, (wr[0] - s * 0.04, wr[1] - 0.12, fz), (0.09, 0.07, 0.045), segs=8, rings=6)
        add_sphere(bm, (wr[0] - s * 0.09, wr[1] - 0.06, wr[2] + 0.09), (0.06, 0.09, 0.055), segs=8, rings=6)

    # --- Short bowed legs (罗圈腿) planted firmly on Z=0 ---
    for s in (-1, 1):
        hip = (s * 0.42, 0.04, 0.80)
        knee = (s * 0.56, -0.08, 0.44)
        ankle = (s * 0.44, 0.02, 0.14)
        add_cylinder(bm, hip, knee, 0.26, 0.22, segs=12)
        add_sphere(bm, knee, (0.22, 0.22, 0.20), segs=10, rings=8)
        add_cylinder(bm, knee, ankle, 0.21, 0.17, segs=12)
        # Wide flat goblin feet
        add_sphere(bm, (s * 0.44, -0.06, 0.09), (0.20, 0.28, 0.10), segs=12, rings=8)
        for ti in (-1, 0, 1):
            add_sphere(bm, (s * 0.44 + ti * 0.09, -0.30, 0.06), (0.055, 0.08, 0.055), segs=8, rings=6)

    body = make_mesh_obj('Goblin_Tyrant_Body', bm, mats['skin'], col)

    # Voxel remesh for a single seamless organic body, then smooth + decimate for mobile budget
    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.042
    remesh.use_smooth_shade = True

    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.45
    smooth.iterations = 4

    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.052

    bpy.context.view_layer.objects.active = body
    for m in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

    # Flatten sole vertices cleanly to Z=0.0
    min_z = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= min_z
        if v.co.z < 0.015:
            v.co.z = 0.0
    body.data.update()
    set_smooth(body)
    return body


def build_face_details(col, mats):
    """
    Detailed facial features bound to Head:
    - Exaggerated bulbous red nose
    - Open snarling mouth cavity + jagged crooked yellow teeth & tusks
    - Left eye (exposed, fierce yellow) + Right eye covered by black leather eyepatch & strap
    """
    head_parts = []

    # 1. Exaggerated bulbous red nose
    bm_nose = bmesh.new()
    add_sphere(bm_nose, (0.0, -0.49, 2.42), (0.145, 0.16, 0.13), rot=(0.22, 0, 0), segs=12, rings=8)
    add_sphere(bm_nose, (-0.095, -0.45, 2.38), (0.075, 0.08, 0.065), segs=8, rings=6)
    add_sphere(bm_nose, ( 0.095, -0.45, 2.38), (0.075, 0.08, 0.065), segs=8, rings=6)
    head_parts.append(make_mesh_obj('Tyrant_RedNose', bm_nose, mats['nose'], col))

    # 2. Snarling mouth cavity
    bm_mouth = bmesh.new()
    add_sphere(bm_mouth, (0.0, -0.44, 2.23), (0.25, 0.10, 0.095), rot=(-0.08, 0, 0), segs=12, rings=8)
    head_parts.append(make_mesh_obj('Tyrant_MouthCavity', bm_mouth, mats['mouth'], col))

    # 3. Crooked jagged yellow teeth + lower tusks
    bm_teeth = bmesh.new()
    # Lower tusks jutting upward
    for s, h in ((-1, 0.13), (1, 0.15)):
        add_cylinder(bm_teeth, (s * 0.17, -0.48, 2.17), (s * 0.19, -0.54, 2.17 + h), 0.036, 0.008, segs=6)
    # Upper crooked teeth
    upper_specs = [
        (-0.12, -0.50, 2.29, -0.065, 0.026),
        (-0.05, -0.52, 2.29, -0.082, 0.028),
        ( 0.02, -0.52, 2.29, -0.058, 0.025),
        ( 0.10, -0.50, 2.29, -0.076, 0.027),
    ]
    for tx, ty, tz, dh, rad in upper_specs:
        add_cylinder(bm_teeth, (tx, ty, tz), (tx + 0.008, ty - 0.015, tz + dh), rad, rad * 0.35, segs=6)
    # Lower smaller teeth
    for tx in (-0.08, 0.0, 0.08):
        add_cylinder(bm_teeth, (tx, -0.51, 2.16), (tx, -0.52, 2.23), 0.022, 0.010, segs=6)
    head_parts.append(make_mesh_obj('Tyrant_Teeth', bm_teeth, mats['tooth'], col))

    # 4. Left fierce yellow eye (+X)
    bm_eye = bmesh.new()
    add_sphere(bm_eye, (0.15, -0.42, 2.50), (0.075, 0.058, 0.068), segs=10, rings=6)
    head_parts.append(make_mesh_obj('Tyrant_EyeLeft', bm_eye, mats['eye_white'], col))

    bm_pupil = bmesh.new()
    add_sphere(bm_pupil, (0.155, -0.478, 2.50), (0.028, 0.020, 0.034), segs=8, rings=6)
    head_parts.append(make_mesh_obj('Tyrant_PupilLeft', bm_pupil, mats['eye_pupil'], col))

    # 5. Right eye black eyepatch (-X) + rough leather strap wrapping around head
    bm_patch = bmesh.new()
    add_sphere(bm_patch, (-0.16, -0.45, 2.50), (0.105, 0.048, 0.095), rot=(0.08, 0.18, -0.22), segs=10, rings=6)
    head_parts.append(make_mesh_obj('Tyrant_Eyepatch', bm_patch, mats['eyepatch'], col))

    bm_strap = bmesh.new()
    # Diagonal strap around cranium from eyepatch over right temple & across back of head
    pts = []
    steps = 18
    for i in range(steps):
        ang = 2.0 * math.pi * i / steps
        rx = 0.385 * math.sin(ang)
        ry = -0.06 - 0.395 * math.cos(ang)
        rz = 2.47 + 0.09 * math.sin(ang + 0.6)
        pts.append(Vector((rx, ry, rz)))
    for i in range(steps):
        p0 = pts[i]
        p1 = pts[(i + 1) % steps]
        add_cylinder(bm_strap, p0, p1, 0.022, 0.022, segs=6)
    head_parts.append(make_mesh_obj('Tyrant_EyepatchStrap', bm_strap, mats['leather'], col))

    return head_parts


def build_scrap_crown(col, mats):
    """
    Tilted scrap-metal crown made of jagged rusted iron plates, welded gears,
    bolts, metal shards, and bone trophies. Bound to Crown bone (child of Head).
    """
    crown_origin = Vector((0.04, -0.07, 2.65))
    tilt = Euler((0.12, 0.24, -0.10), 'XYZ').to_matrix().to_4x4()
    xf = Matrix.Translation(crown_origin) @ tilt

    bm_iron = bmesh.new()
    # Irregular scrap iron band made of overlapping riveted plates
    plate_count = 9
    for i in range(plate_count):
        a = 2.0 * math.pi * i / plate_count
        r = 0.31 + (0.015 if i % 2 == 0 else -0.008)
        h = 0.16 + 0.06 * ((i * 3) % 4) / 3.0
        pos = Vector((math.sin(a) * r, -math.cos(a) * r, 0.04 + h * 0.32))
        loc_m = xf @ Matrix.Translation(pos) @ Euler((0.08, 0.0, a), 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cube(bm_iron, size=1.0, matrix=loc_m @ Matrix.Diagonal((0.22, 0.032, h, 1.0)))
        # Jagged crown spikes welded to top
        if i % 2 == 0:
            sp_base = xf @ Vector((math.sin(a) * r, -math.cos(a) * r, 0.13))
            sp_tip = xf @ Vector((math.sin(a) * (r + 0.05), -math.cos(a) * (r + 0.05), 0.34 + (i % 3) * 0.05))
            add_cylinder(bm_iron, sp_base, sp_tip, 0.055, 0.010, segs=5)

    # Welded scrap gear on front-left of crown
    gear_c = xf @ Vector((0.19, -0.27, 0.16))
    gear_n = (xf.to_3x3() @ Vector((0.55, -0.82, 0.15))).normalized()
    add_cylinder(bm_iron, gear_c - gear_n * 0.025, gear_c + gear_n * 0.025, 0.105, 0.105, segs=12)
    # Gear teeth
    g_rot = Vector((0, 0, 1)).rotation_difference(gear_n).to_matrix().to_4x4()
    for ti in range(8):
        ta = 2.0 * math.pi * ti / 8
        td = (g_rot.to_3x3() @ Vector((math.cos(ta), math.sin(ta), 0.0))).normalized()
        add_cylinder(bm_iron, gear_c + td * 0.085, gear_c + td * 0.135, 0.022, 0.018, segs=5)

    crown_iron = make_mesh_obj('Tyrant_ScrapCrown_Iron', bm_iron, mats['crown_iron'], col)

    # Bone trophy decorations welded onto crown
    bm_bone = bmesh.new()
    b0 = xf @ Vector((-0.24, -0.20, 0.18))
    b1 = xf @ Vector((-0.38, -0.26, 0.34))
    add_cylinder(bm_bone, b0, b1, 0.026, 0.022, segs=8)
    add_sphere(bm_bone, b1, (0.042, 0.034, 0.036), segs=8, rings=6)
    crown_bone = make_mesh_obj('Tyrant_ScrapCrown_Bone', bm_bone, mats['bone'], col)

    # Royal gold/brass trim & glowing ruby centerpiece on the front of the crown
    bm_gold = bmesh.new()
    add_box(bm_gold, xf @ Vector((0.0, -0.34, 0.15)), (0.20, 0.05, 0.22), rot=(0.08, 0, 0))
    add_cylinder(bm_gold, xf @ Vector((0.0, -0.34, 0.25)), xf @ Vector((0.0, -0.36, 0.44)), 0.05, 0.012, segs=6)
    crown_gold = make_mesh_obj('Tyrant_ScrapCrown_Gold', bm_gold, mats['brass'], col)

    bm_gem = bmesh.new()
    add_sphere(bm_gem, xf @ Vector((0.0, -0.38, 0.16)), (0.068, 0.045, 0.082), segs=10, rings=6)
    crown_gem = make_mesh_obj('Tyrant_ScrapCrown_Gem', bm_gem, mats['gem_red'], col)

    return [crown_iron, crown_bone, crown_gold, crown_gem]


def build_royal_armor_and_ornaments(col, mats):
    """
    King-tier scrap regalia bound to Chest, Arms, Legs, and Belly:
    - Massive spiked scrap shoulder pauldrons with fur mantle collar
    - Crossed leather chest harness + royal gold skull medallion & trophy teeth necklace
    - Spiked forearm bracers & ankle greaves
    - Oversized golden skull belt buckle on the belly chain
    """
    chest_objs = []
    arm_r_objs = []
    arm_l_objs = []
    leg_r_objs = []
    leg_l_objs = []
    belly_objs = []

    # 1. Royal fur mantle around shoulders & neck (bound to Chest)
    bm_fur = bmesh.new()
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        fx = 0.62 * math.sin(a)
        fy = 0.05 - 0.36 * math.cos(a)
        fz = 1.98 + 0.04 * math.cos(a * 2)
        add_sphere(bm_fur, (fx, fy, fz), (0.22, 0.20, 0.14), segs=8, rings=6)
    chest_objs.append(make_mesh_obj('Tyrant_FurMantle', bm_fur, mats['fur'], col))

    # 2. Spiked scrap-iron shoulder pauldrons (left & right)
    bm_pauld = bmesh.new()
    bm_pauld_gold = bmesh.new()
    for s in (-1, 1):
        pc = Vector((s * 0.86, 0.00, 1.94))
        add_sphere(bm_pauld, pc, (0.34, 0.38, 0.24), rot=(0.0, s * 0.32, 0.0), segs=10, rings=7)
        # Layered lower plate
        add_sphere(bm_pauld, (s * 0.96, -0.02, 1.78), (0.28, 0.32, 0.14), rot=(0.0, s * 0.48, 0.0), segs=10, rings=6)
        # Tall intimidating shoulder spikes
        for ang_z, h in ((-0.35, 0.30), (0.0, 0.38), (0.35, 0.28)):
            base = pc + Vector((s * 0.12, math.sin(ang_z) * 0.18, 0.16))
            tip = base + Vector((s * 0.24, math.sin(ang_z) * 0.24, h))
            add_cylinder(bm_pauld_gold, base, tip, 0.055, 0.012, segs=6)
    chest_objs.append(make_mesh_obj('Tyrant_Pauldrons', bm_pauld, mats['crown_iron'], col))
    chest_objs.append(make_mesh_obj('Tyrant_PauldronSpikes', bm_pauld_gold, mats['brass'], col))

    # 3. Crossed leather chest straps + royal gold medallion + trophy fang necklace
    bm_harness = bmesh.new()
    add_cylinder(bm_harness, (-0.64, -0.32, 1.94), ( 0.00, -0.68, 1.62), 0.055, 0.055, segs=8)
    add_cylinder(bm_harness, ( 0.00, -0.68, 1.62), ( 0.68, -0.66, 1.12), 0.055, 0.055, segs=8)
    add_cylinder(bm_harness, ( 0.64, -0.32, 1.94), ( 0.00, -0.68, 1.62), 0.055, 0.055, segs=8)
    add_cylinder(bm_harness, ( 0.00, -0.68, 1.62), (-0.68, -0.66, 1.12), 0.055, 0.055, segs=8)
    chest_objs.append(make_mesh_obj('Tyrant_ChestHarness', bm_harness, mats['leather'], col))

    bm_med = bmesh.new()
    add_cylinder(bm_med, (0.0, -0.66, 1.62), (0.0, -0.74, 1.62), 0.22, 0.20, segs=12)
    chest_objs.append(make_mesh_obj('Tyrant_RoyalMedallion', bm_med, mats['brass'], col))
    bm_med_gem = bmesh.new()
    add_sphere(bm_med_gem, (0.0, -0.75, 1.62), (0.10, 0.055, 0.10), segs=10, rings=6)
    chest_objs.append(make_mesh_obj('Tyrant_RoyalMedallionGem', bm_med_gem, mats['gem_red'], col))

    # Trophy fang necklace hanging across upper chest
    bm_fangs = bmesh.new()
    for i in range(-3, 4):
        fx = i * 0.115
        fy = -0.50 - (3 - abs(i)) * 0.035
        fz = 1.90 - (3 - abs(i)) * 0.025
        add_cylinder(bm_fangs, (fx, fy, fz), (fx * 1.05, fy - 0.04, fz - 0.16), 0.030, 0.007, segs=6)
    chest_objs.append(make_mesh_obj('Tyrant_FangNecklace', bm_fangs, mats['bone'], col))

    # 4. Giant royal golden skull/crest buckle on front of belly chain
    bm_buckle = bmesh.new()
    add_box(bm_buckle, (0.0, -1.04, 0.88), (0.42, 0.12, 0.34), rot=(0.12, 0, 0))
    belly_objs.append(make_mesh_obj('Tyrant_KingBuckle', bm_buckle, mats['brass'], col))
    bm_bskull = bmesh.new()
    add_sphere(bm_bskull, (0.0, -1.11, 0.90), (0.14, 0.09, 0.13), segs=10, rings=7)
    add_box(bm_bskull, (0.0, -1.11, 0.78), (0.12, 0.07, 0.07))
    belly_objs.append(make_mesh_obj('Tyrant_KingBuckleSkull', bm_bskull, mats['bone'], col))

    # 5. Spiked forearm bracers (bound to Forearm_R and Forearm_L)
    for s, target_list, tag in ((-1, arm_r_objs, 'R'), (1, arm_l_objs, 'L')):
        bm_br = bmesh.new()
        p0 = Vector((s * 1.04, -0.18, 1.24))
        p1 = Vector((s * 1.06, -0.28, 1.04))
        add_cylinder(bm_br, p0, p1, 0.215, 0.195, segs=10)
        target_list.append(make_mesh_obj(f'Tyrant_Bracer_{tag}', bm_br, mats['crown_iron'], col))
        bm_bs = bmesh.new()
        for ang in (-0.7, 0.0, 0.7):
            mid = (p0 + p1) * 0.5
            out_dir = Vector((s * math.cos(ang), math.sin(ang), 0.0)).normalized()
            add_cylinder(bm_bs, mid + out_dir * 0.18, mid + out_dir * 0.32, 0.038, 0.008, segs=5)
        target_list.append(make_mesh_obj(f'Tyrant_BracerSpikes_{tag}', bm_bs, mats['brass'], col))

    # 6. Iron shin/ankle cuffs (bound to Shin_R and Shin_L)
    for s, target_list, tag in ((-1, leg_r_objs, 'R'), (1, leg_l_objs, 'L')):
        bm_gr = bmesh.new()
        add_cylinder(bm_gr, (s * 0.50, -0.03, 0.34), (s * 0.45, 0.01, 0.16), 0.215, 0.195, segs=10)
        target_list.append(make_mesh_obj(f'Tyrant_Greave_{tag}', bm_gr, mats['crown_iron'], col))

    return chest_objs, arm_r_objs, arm_l_objs, leg_r_objs, leg_l_objs, belly_objs


def build_cape(col, mats):
    """
    Tattered dark red cape with draped folds, jagged bottom hem, and collar clasp.
    Smoothly weighted to Chest -> Cape_Upper -> Cape_Lower.
    """
    bm = bmesh.new()
    cols = 11
    rows = 9
    grid = []
    for r in range(rows):
        t = r / (rows - 1)  # 0 at shoulders, 1 at bottom hem
        z = 2.04 - t * 1.70
        half_w = 0.66 + t * 0.42
        y_base = 0.40 + t * 0.36 + math.sin(t * math.pi) * 0.12
        row_verts = []
        for c in range(cols):
            u = (c / (cols - 1)) * 2.0 - 1.0  # -1..1
            x = u * half_w
            # Wrap around shoulders at top
            shoulder_wrap = (1.0 - t) * (u * u) * -0.28
            # Vertical cloth folds
            fold = math.sin(u * math.pi * 2.5) * 0.065 * (0.3 + 0.7 * t)
            # Jagged tattered hem at bottom
            hem_tear = 0.0
            if r == rows - 1:
                hem_tear = -0.14 * abs(math.sin(c * 1.9)) - (0.10 if c in (2, 7) else 0.0)
            v = bm.verts.new(Vector((x, y_base + shoulder_wrap + fold, z + hem_tear)))
            row_verts.append(v)
        grid.append(row_verts)

    for r in range(rows - 1):
        for c in range(cols - 1):
            # Skip 2 quads to form authentic tattered holes
            if (r == 5 and c == 2) or (r == 6 and c == 7):
                continue
            bm.faces.new((grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c]))

    cape_obj = make_mesh_obj('Tyrant_Cape', bm, mats['cape'], col)
    solid = cape_obj.modifiers.new('Solidify', 'SOLIDIFY')
    solid.thickness = 0.024
    bpy.context.view_layer.objects.active = cape_obj
    bpy.ops.object.modifier_apply(modifier=solid.name)
    set_smooth(cape_obj)

    # Front leather/iron collar clasp securing cape across neck
    bm_clasp = bmesh.new()
    add_cylinder(bm_clasp, (-0.54, -0.18, 1.90), (-0.18, -0.34, 1.84), 0.045, 0.045, segs=8)
    add_cylinder(bm_clasp, ( 0.54, -0.18, 1.90), ( 0.18, -0.34, 1.84), 0.045, 0.045, segs=8)
    add_sphere(bm_clasp, (0.0, -0.36, 1.83), (0.12, 0.06, 0.10), segs=10, rings=8)
    clasp_obj = make_mesh_obj('Tyrant_CapeClasp', bm_clasp, mats['brass'], col)

    return cape_obj, clasp_obj


def build_belly_chain_and_loot(col, mats):
    """
    Heavy iron chain belt conforming tightly around the giant belly with
    natural sag in front, plus hanging loot trophies (old boot, ladle, scrap plate)
    and a tattered loincloth.
    """
    bm_chain = bmesh.new()
    link_count = 20
    chain_pts = []
    for i in range(link_count):
        a = 2.0 * math.pi * i / link_count
        # Conforms to the overhanging belly silhouette
        rx = 0.84 * math.sin(a)
        ry = -0.22 - 0.84 * math.cos(a) if math.cos(a) > 0 else -0.10 - 0.60 * math.cos(a)
        # Front sag under belly weight
        sag = -0.18 * max(0.0, math.cos(a))
        rz = 1.04 + sag
        chain_pts.append(Vector((rx, ry, rz)))

    for i in range(link_count):
        p0 = chain_pts[i]
        p1 = chain_pts[(i + 1) % link_count]
        tangent = (p1 - p0).normalized()
        radial = Vector((p0.x, p0.y, 0.0)).normalized()
        # Alternate link orientation by 90 degrees like a real chain
        normal = radial if i % 2 == 0 else tangent.cross(radial).normalized()
        add_torus_link(bm_chain, (p0 + p1) * 0.5, normal, major_r=0.078, minor_r=0.026, segs_u=8, segs_v=5)

    chain_obj = make_mesh_obj('Tyrant_BellyChain', bm_chain, mats['chain_iron'], col)

    # Hanging loot trophies attached directly to chain links
    loot_objs = []

    # 1. Looted old boot hanging on left hip (+X)
    bm_boot = bmesh.new()
    boot_anchor = Vector((0.68, -0.44, 0.90))
    add_cylinder(bm_boot, boot_anchor + Vector((0, 0, 0.06)), boot_anchor - Vector((0, 0, 0.16)), 0.018, 0.018, segs=6)
    add_cylinder(bm_boot, boot_anchor - Vector((0, 0, 0.14)), boot_anchor - Vector((-0.04, 0.02, 0.42)), 0.085, 0.075, segs=8)
    add_box(bm_boot, boot_anchor - Vector((-0.07, 0.08, 0.44)), (0.14, 0.24, 0.11), rot=(0.08, 0.12, -0.35))
    loot_objs.append(make_mesh_obj('Tyrant_Loot_Boot', bm_boot, mats['leather'], col))

    # 2. Giant bent soup ladle hanging on right-front (-X)
    bm_ladle = bmesh.new()
    ladle_anchor = Vector((-0.56, -0.62, 0.90))
    add_cylinder(bm_ladle, ladle_anchor + Vector((0, 0, 0.06)), ladle_anchor - Vector((0.05, 0.04, 0.44)), 0.020, 0.016, segs=6)
    add_sphere(bm_ladle, ladle_anchor - Vector((0.06, 0.06, 0.49)), (0.11, 0.11, 0.065), rot=(0.3, 0.2, 0), segs=10, rings=7)
    loot_objs.append(make_mesh_obj('Tyrant_Loot_Ladle', bm_ladle, mats['brass'], col))

    # 3. Scrap metal plate hanging at front-left
    bm_plate = bmesh.new()
    pl_anchor = Vector((0.28, -0.84, 0.86))
    add_cylinder(bm_plate, pl_anchor + Vector((0, 0, 0.06)), pl_anchor - Vector((0, 0, 0.08)), 0.018, 0.018, segs=6)
    add_box(bm_plate, pl_anchor - Vector((0, 0.02, 0.22)), (0.24, 0.03, 0.26), rot=(0.14, 0.08, 0.18))
    loot_objs.append(make_mesh_obj('Tyrant_Loot_ScrapPlate', bm_plate, mats['door_iron'], col))

    # 4. Tattered loincloth under belly
    bm_loin = bmesh.new()
    add_box(bm_loin, (0.0, -0.52, 0.62), (0.58, 0.06, 0.44), rot=(0.18, 0, 0))
    add_box(bm_loin, (0.0,  0.42, 0.64), (0.62, 0.06, 0.42), rot=(-0.15, 0, 0))
    loot_objs.append(make_mesh_obj('Tyrant_Loincloth', bm_loin, mats['loincloth'], col))

    return chain_obj, loot_objs


def build_iron_door_hammer(col, mats):
    """
    Right hand weapon: Massive half rusted iron door (~1.45m long, ~0.82m wide),
    nearly half the Tyrant's body size! Includes thick iron grip bar that sits
    squarely inside the right palm (-1.06, -0.32, 0.96), hinges, reinforcement bars,
    rivets, and jagged broken top edge.
    """
    # Origin placed at right hand grip center
    grip_pos = Vector((-1.06, -0.32, 0.96))
    # Door extends forward-downward slightly in rest pose for imposing weight
    door_rot = Euler((math.radians(78), math.radians(-10), math.radians(12)), 'XYZ').to_matrix().to_4x4()
    xf = Matrix.Translation(grip_pos) @ door_rot

    bm_door = bmesh.new()
    # Thick iron handle/pole running through the palm
    add_cylinder(bm_door, xf @ Vector((0, 0, -0.36)), xf @ Vector((0, 0, 0.56)), 0.058, 0.062, segs=10)
    # Pommel counterweight bolt
    add_sphere(bm_door, xf @ Vector((0, 0, -0.38)), (0.09, 0.09, 0.09), segs=8, rings=6)

    # Massive half-door slab (width X=0.84, thickness Y=0.11, height Z=1.32)
    slab_m = xf @ Matrix.Translation(Vector((0.0, 0.0, 1.06)))
    bmesh.ops.create_cube(bm_door, size=1.0, matrix=slab_m @ Matrix.Diagonal((0.84, 0.11, 1.32, 1.0)))

    # Heavy perimeter & cross reinforcement iron straps
    for z_bar in (0.48, 1.06, 1.62):
        m = xf @ Matrix.Translation(Vector((0.0, 0.0, z_bar)))
        bmesh.ops.create_cube(bm_door, size=1.0, matrix=m @ Matrix.Diagonal((0.88, 0.15, 0.11, 1.0)))
    for x_bar in (-0.39, 0.39):
        m = xf @ Matrix.Translation(Vector((x_bar, 0.0, 1.06)))
        bmesh.ops.create_cube(bm_door, size=1.0, matrix=m @ Matrix.Diagonal((0.09, 0.15, 1.34, 1.0)))
    # Diagonal brace
    m_diag = xf @ Matrix.Translation(Vector((0.0, 0.0, 1.06))) @ Euler((0, 0.52, 0), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.create_cube(bm_door, size=1.0, matrix=m_diag @ Matrix.Diagonal((0.10, 0.14, 1.38, 1.0)))

    # Heavy rusted door hinges on outer edge
    for z_h in (0.64, 1.46):
        add_cylinder(bm_door, xf @ Vector((0.46, 0.0, z_h - 0.11)), xf @ Vector((0.46, 0.0, z_h + 0.11)), 0.055, 0.055, segs=8)
        m_h = xf @ Matrix.Translation(Vector((0.30, 0.0, z_h)))
        bmesh.ops.create_cube(bm_door, size=1.0, matrix=m_h @ Matrix.Diagonal((0.32, 0.16, 0.08, 1.0)))

    # Jagged broken shards along the top smashing edge
    for sx, sh in ((-0.28, 0.18), (-0.04, 0.24), (0.22, 0.16)):
        add_cylinder(bm_door, xf @ Vector((sx, 0.0, 1.70)), xf @ Vector((sx + 0.03, 0.0, 1.70 + sh)), 0.08, 0.018, segs=5)

    door_obj = make_mesh_obj('Tyrant_IronDoorHammer', bm_door, mats['door_iron'], col)

    # Brass door knocker ring & heavy rivets for visual pop
    bm_brass = bmesh.new()
    knocker_c = xf @ Vector((0.0, -0.09, 1.18))
    knocker_n = (xf.to_3x3() @ Vector((0, -1, 0))).normalized()
    add_torus_link(bm_brass, knocker_c, knocker_n, major_r=0.11, minor_r=0.025, segs_u=12, segs_v=6)
    for rx in (-0.34, 0.0, 0.34):
        for rz in (0.48, 1.06, 1.62):
            add_sphere(bm_brass, xf @ Vector((rx, -0.085, rz)), (0.034, 0.025, 0.034), segs=8, rings=6)
            add_sphere(bm_brass, xf @ Vector((rx,  0.085, rz)), (0.034, 0.025, 0.034), segs=8, rings=6)
    door_trim = make_mesh_obj('Tyrant_IronDoorTrim', bm_brass, mats['brass'], col)

    return [door_obj, door_trim]


def build_mushroom_bone_staff(col, mats):
    """
    Left hand weapon: Giant weathered human femur bone staff (~2.15m tall)
    held cleanly inside the left palm (+1.04, -0.30, 1.02), topped and ringed
    with bioluminescent fantasy mushrooms.
    """
    grip_pos = Vector((1.04, -0.30, 1.02))
    staff_rot = Euler((math.radians(10), math.radians(6), math.radians(-8)), 'XYZ').to_matrix().to_4x4()
    xf = Matrix.Translation(grip_pos) @ staff_rot

    bm_bone = bmesh.new()
    # Main femur shaft
    add_cylinder(bm_bone, xf @ Vector((0, 0, -0.95)), xf @ Vector((0, 0, 1.08)), 0.056, 0.068, segs=10)
    # Bottom condyle knobs
    add_sphere(bm_bone, xf @ Vector((-0.05, 0.0, -0.96)), (0.085, 0.075, 0.075), segs=10, rings=8)
    add_sphere(bm_bone, xf @ Vector(( 0.05, 0.0, -0.96)), (0.085, 0.075, 0.075), segs=10, rings=8)
    # Top giant femur head & trochanter
    add_sphere(bm_bone, xf @ Vector((-0.09, 0.0, 1.12)), (0.135, 0.115, 0.120), segs=12, rings=8)
    add_sphere(bm_bone, xf @ Vector(( 0.11, 0.0, 1.04)), (0.115, 0.105, 0.105), segs=12, rings=8)
    bone_obj = make_mesh_obj('Tyrant_BoneStaff', bm_bone, mats['bone'], col)

    # Leather grip wrap around palm position
    bm_wrap = bmesh.new()
    add_cylinder(bm_wrap, xf @ Vector((0, 0, -0.18)), xf @ Vector((0, 0, 0.18)), 0.072, 0.072, segs=10)
    wrap_obj = make_mesh_obj('Tyrant_BoneStaff_Wrap', bm_wrap, mats['leather'], col)

    # Glowing fantasy mushrooms sprouting from the top & upper shaft
    bm_stem = bmesh.new()
    bm_cap = bmesh.new()
    mush_specs = [
        (Vector((0.0, 0.0, 1.16)),   Vector((0.0, 0.0, 1.44)),   0.24, 0.13),  # Giant top cap
        (Vector((0.10, -0.06, 0.94)), Vector((0.28, -0.14, 1.08)), 0.14, 0.08),
        (Vector((-0.08, 0.06, 0.78)), Vector((-0.24, 0.12, 0.90)), 0.13, 0.075),
        (Vector((0.06, 0.08, 0.56)),  Vector((0.19, 0.16, 0.65)),  0.10, 0.06),
    ]
    for p0, p1, cap_r, cap_h in mush_specs:
        w0 = xf @ p0
        w1 = xf @ p1
        add_cylinder(bm_stem, w0, w1, cap_r * 0.22, cap_r * 0.15, segs=8)
        d = (w1 - w0).normalized()
        q = Vector((0, 0, 1)).rotation_difference(d).to_euler()
        add_sphere(bm_cap, w1, (cap_r, cap_r, cap_h), rot=(q.x, q.y, q.z), segs=12, rings=8)

    stem_obj = make_mesh_obj('Tyrant_Mushrooms_Stem', bm_stem, mats['mushroom_stem'], col)
    cap_obj = make_mesh_obj('Tyrant_Mushrooms_Cap', bm_cap, mats['mushroom_glow'], col)

    return [bone_obj, wrap_obj, stem_obj, cap_obj]


def bake_body_atlas(body_mesh):
    """Bake a 512x512 BaseColor texture for the Tyrant body for crisp mobile rendering."""
    bpy.context.view_layer.objects.active = body_mesh
    body_mesh.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    body_mesh.select_set(False)

    img_path = os.path.join(OUT_DIR, 'goblin_scrap_tyrant_skin.png')
    img = bpy.data.images.new('Tyrant_Skin_Atlas', width=512, height=512)
    img.filepath_raw = img_path
    img.file_format = 'PNG'

    mat = body_mesh.data.materials[0]
    nt = mat.node_tree
    tex_node = nt.nodes.new('ShaderNodeTexImage')
    tex_node.image = img
    nt.nodes.active = tex_node

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    bpy.context.view_layer.objects.active = body_mesh
    body_mesh.select_set(True)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=4)
    img.save()
    body_mesh.select_set(False)

    # Rewire Base Color to baked image
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for link in list(bsdf.inputs['Base Color'].links):
        nt.links.remove(link)
    nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])


def build_rig_and_bind(body, head_parts, crown_parts, cape_obj, clasp_obj,
                       chain_obj, loot_objs, door_parts, staff_parts,
                       armor_groups, col):
    arm_data = bpy.data.armatures.new('GoblinScrapTyrant_Armature')
    arm_obj = bpy.data.objects.new('GoblinScrapTyrant_Rig', arm_data)
    link_obj(arm_obj, col)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    bones_def = [
        ('Root',         None,        (0.0,  0.0,  0.0),   (0.0,  0.0,  0.30)),
        ('Pelvis',       'Root',      (0.0,  0.0,  0.90),  (0.0,  0.0,  1.15)),
        ('Belly',        'Pelvis',    (0.0, -0.20, 1.12),  (0.0, -0.68, 1.06)),
        ('Spine',        'Pelvis',    (0.0,  0.0,  1.15),  (0.0,  0.0,  1.52)),
        ('Chest',        'Spine',     (0.0,  0.0,  1.52),  (0.0,  0.0,  1.96)),
        ('Neck',         'Chest',     (0.0,  0.0,  1.96),  (0.0, -0.04, 2.20)),
        ('Head',         'Neck',      (0.0, -0.04, 2.20),  (0.0, -0.06, 2.74)),
        ('Crown',        'Head',      (0.05, -0.07, 2.74), (0.08, -0.07, 3.05)),
        ('Cape_Upper',   'Chest',     (0.0,  0.26, 1.92),  (0.0,  0.48, 1.15)),
        ('Cape_Lower',   'Cape_Upper',(0.0,  0.48, 1.15),  (0.0,  0.68, 0.34)),
        # Right arm (-X)
        ('UpperArm_R',   'Chest',     (-0.78,  0.00, 1.84), (-1.04, -0.10, 1.38)),
        ('Forearm_R',    'UpperArm_R',(-1.04, -0.10, 1.38), (-1.06, -0.32, 0.96)),
        ('Hand_R',       'Forearm_R', (-1.06, -0.32, 0.96), (-1.06, -0.46, 0.86)),
        ('Weapon_R',     'Hand_R',    (-1.06, -0.32, 0.96), (-1.06, -1.40, 0.96)),
        # Left arm (+X)
        ('UpperArm_L',   'Chest',     ( 0.78,  0.00, 1.84), ( 1.04, -0.08, 1.40)),
        ('Forearm_L',    'UpperArm_L',( 1.04, -0.08, 1.40), ( 1.04, -0.30, 1.02)),
        ('Hand_L',       'Forearm_L', ( 1.04, -0.30, 1.02), ( 1.04, -0.44, 0.92)),
        ('Weapon_L',     'Hand_L',    ( 1.04, -0.30, 1.02), ( 1.04, -0.30, 2.20)),
        # Right leg (-X)
        ('Thigh_R',      'Pelvis',    (-0.42,  0.04, 0.80), (-0.56, -0.08, 0.44)),
        ('Shin_R',       'Thigh_R',   (-0.56, -0.08, 0.44), (-0.44,  0.02, 0.14)),
        ('Foot_R',       'Shin_R',    (-0.44,  0.02, 0.14), (-0.44, -0.30, 0.04)),
        # Left leg (+X)
        ('Thigh_L',      'Pelvis',    ( 0.42,  0.04, 0.80), ( 0.56, -0.08, 0.44)),
        ('Shin_L',       'Thigh_L',   ( 0.56, -0.08, 0.44), ( 0.44,  0.02, 0.14)),
        ('Foot_L',       'Shin_L',    ( 0.44,  0.02, 0.14), ( 0.44, -0.30, 0.04)),
    ]
    created = {}
    for name, parent, head, tail in bones_def:
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = True
        if parent:
            b.parent = created[parent]
        created[name] = b

    bpy.ops.object.mode_set(mode='OBJECT')

    # Bind main body with automatic weights
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    # Helper for rigid single-bone skinning
    def bind_rigid(objs, bone_name):
        for o in objs:
            o.parent = arm_obj
            mod = o.modifiers.new('Armature', 'ARMATURE')
            mod.object = arm_obj
            vg = o.vertex_groups.new(name=bone_name)
            vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')

    bind_rigid(head_parts, 'Head')
    bind_rigid(crown_parts, 'Crown')
    chest_objs, arm_r_objs, arm_l_objs, leg_r_objs, leg_l_objs, belly_objs = armor_groups
    bind_rigid([clasp_obj] + chest_objs, 'Chest')
    bind_rigid([chain_obj] + loot_objs + belly_objs, 'Belly')
    bind_rigid(arm_r_objs, 'Forearm_R')
    bind_rigid(arm_l_objs, 'Forearm_L')
    bind_rigid(leg_r_objs, 'Shin_R')
    bind_rigid(leg_l_objs, 'Shin_L')
    bind_rigid(door_parts, 'Weapon_R')
    bind_rigid(staff_parts, 'Weapon_L')

    # Smooth vertical gradient weights for Cape (Chest -> Cape_Upper -> Cape_Lower)
    cape_obj.parent = arm_obj
    cmod = cape_obj.modifiers.new('Armature', 'ARMATURE')
    cmod.object = arm_obj
    vg_ch = cape_obj.vertex_groups.new(name='Chest')
    vg_cu = cape_obj.vertex_groups.new(name='Cape_Upper')
    vg_cl = cape_obj.vertex_groups.new(name='Cape_Lower')
    for v in cape_obj.data.vertices:
        z = v.co.z
        if z > 1.78:
            vg_ch.add([v.index], 1.0, 'REPLACE')
        elif z > 1.12:
            t = (1.78 - z) / (1.78 - 1.12)
            vg_ch.add([v.index], 1.0 - t, 'REPLACE')
            vg_cu.add([v.index], t, 'REPLACE')
        else:
            t = min(1.0, max(0.0, (1.12 - z) / (1.12 - 0.30)))
            vg_cu.add([v.index], 1.0 - t, 'REPLACE')
            vg_cl.add([v.index], t, 'REPLACE')

    return arm_obj


def set_world_rot(pb, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
    """
    World-space anatomical rotation mapped cleanly to bone-local quaternion
    (prevents crooked limbs / inverted axes).
    """
    M = pb.bone.matrix_local.to_3x3()
    R_world = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), 'XYZ').to_matrix()
    R_local = M.transposed() @ R_world @ M
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = R_local.to_quaternion()


def set_world_loc(pb, dx=0.0, dy=0.0, dz=0.0):
    M = pb.bone.matrix_local.to_3x3()
    pb.location = M.transposed() @ Vector((dx, dy, dz))


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def key_all(arm_obj, frame):
    for pb in arm_obj.pose.bones:
        pb.keyframe_insert(data_path='rotation_quaternion', frame=frame)
        pb.keyframe_insert(data_path='location', frame=frame)


def push_action_to_nla(arm_obj, action, start_f, end_f):
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = action.name
    strip = track.strips.new(action.name, start_f, action)
    strip.action_frame_start = start_f
    strip.action_frame_end = end_f


def create_animations(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.animation_data_create()
    pb = arm_obj.pose.bones

    def new_act(name):
        act = bpy.data.actions.new(name)
        arm_obj.animation_data.action = act
        reset_pose(arm_obj)
        return act

    # 1. Idle (1..60): Arrogant belly-out stance, heavy breathing, brief belly pat & laugh
    act = new_act('Idle')
    for f, breath, laugh, cape_sway in [
        (1,  0.0, 0.0,  0.0),
        (15, 1.0, 0.0,  4.0),
        (30, 0.2, 1.0, -3.0),
        (45, 0.8, 0.6,  5.0),
        (60, 0.0, 0.0,  0.0),
    ]:
        reset_pose(arm_obj)
        set_world_loc(pb['Pelvis'], 0, 0, breath * 0.025)
        set_world_rot(pb['Spine'], -4 - breath * 2.5 - laugh * 4.0, 0, 0)
        set_world_rot(pb['Chest'], -3 - breath * 2.0 - laugh * 5.0, 0, 0)
        set_world_rot(pb['Belly'], breath * 5.0 + laugh * 6.0, 0, 0)
        set_world_rot(pb['Head'], -6 - laugh * 12.0, 0, math.sin(f * 0.1) * 4.0)
        set_world_rot(pb['Crown'], laugh * 4.0, 0, 0)
        # Right arm resting heavy door hammer
        set_world_rot(pb['UpperArm_R'], 6 + breath * 2, -6, 0)
        set_world_rot(pb['Forearm_R'], 14, 0, 0)
        # Left arm holding staff upright
        set_world_rot(pb['UpperArm_L'], -4 - laugh * 6, 6, 0)
        set_world_rot(pb['Forearm_L'], 18 + laugh * 8, 0, 0)
        set_world_rot(pb['Cape_Upper'], 6 + cape_sway, 0, 0)
        set_world_rot(pb['Cape_Lower'], 8 + cape_sway * 1.4, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 60)

    # 2. Walk (1..40): Heavy waddling steps, weight shift side-to-side, belly & cape follow
    act = new_act('Walk')
    for f, ph in [(1, 0.0), (11, 0.25), (21, 0.5), (31, 0.75), (40, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        c = math.cos(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.08, 0, abs(s) * 0.055 - 0.03)
        set_world_rot(pb['Pelvis'], 4, s * 5.5, -s * 6.0)
        set_world_rot(pb['Spine'], 4, -s * 4.0, s * 7.0)
        set_world_rot(pb['Chest'], 2, -s * 3.0, s * 5.0)
        set_world_rot(pb['Belly'], 4 + abs(c) * 5.0, s * 6.0, 0)
        set_world_rot(pb['Head'], -4, 0, -s * 4.0)
        # Alternating short heavy strides
        set_world_rot(pb['Thigh_R'],  s * 24.0, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 26.0, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 24.0, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 26.0, 0, 0)
        # Counter-swing arms
        set_world_rot(pb['UpperArm_R'], -s * 14.0 + 6, -8, 0)
        set_world_rot(pb['Forearm_R'], 16, 0, 0)
        set_world_rot(pb['UpperArm_L'],  s * 16.0 - 4,  8, 0)
        set_world_rot(pb['Forearm_L'], 20, 0, 0)
        set_world_rot(pb['Cape_Upper'], 12 + abs(s) * 8, -s * 6, 0)
        set_world_rot(pb['Cape_Lower'], 14 + abs(c) * 10, -s * 9, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 40)

    # 3. Run (1..24): Heavy stomping charge, forward lean, rapid thick steps
    act = new_act('Run')
    for f, ph in [(1, 0.0), (7, 0.25), (13, 0.5), (19, 0.75), (24, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        c = math.cos(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.10, -0.05, abs(s) * 0.08 - 0.06)
        set_world_rot(pb['Pelvis'], 16, s * 7.0, -s * 9.0)
        set_world_rot(pb['Spine'], 14, -s * 5.0, s * 10.0)
        set_world_rot(pb['Chest'], 10, -s * 4.0, s * 8.0)
        set_world_rot(pb['Belly'], 10 + abs(c) * 8.0, s * 8.0, 0)
        set_world_rot(pb['Head'], -14, 0, -s * 5.0)
        set_world_rot(pb['Thigh_R'],  s * 34.0 + 6, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 38.0 - 6, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 34.0 + 6, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 38.0 - 6, 0, 0)
        set_world_rot(pb['UpperArm_R'], -s * 22.0 + 18, -12, 0)
        set_world_rot(pb['Forearm_R'], 26, 0, 0)
        set_world_rot(pb['UpperArm_L'],  s * 24.0 + 10,  10, 0)
        set_world_rot(pb['Forearm_L'], 28, 0, 0)
        set_world_rot(pb['Cape_Upper'], 28 + abs(s) * 10, -s * 8, 0)
        set_world_rot(pb['Cape_Lower'], 34 + abs(c) * 12, -s * 12, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 24)

    # 4. Attack (1..44): Heavy door-hammer windup -> body-twist overhead slam -> weighty recovery
    act = new_act('Attack')
    # Frame 1: Ready
    reset_pose(arm_obj)
    set_world_rot(pb['UpperArm_R'], 6, -6, 0)
    set_world_rot(pb['Forearm_R'], 14, 0, 0)
    key_all(arm_obj, 1)
    # Frame 16: Deep windup, torso twisted right (-Z), door hoisted high behind shoulder
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.06, 0.08, -0.06)
    set_world_rot(pb['Spine'], -12, 6, -24)
    set_world_rot(pb['Chest'], -14, 8, -28)
    set_world_rot(pb['Head'], 8, 0, 32)
    set_world_rot(pb['UpperArm_R'], -115, -24, -15)
    set_world_rot(pb['Forearm_R'], -28, 0, 0)
    set_world_rot(pb['Weapon_R'], -20, 0, 0)
    set_world_rot(pb['UpperArm_L'], 22, 18, 10)
    set_world_rot(pb['Forearm_L'], 25, 0, 0)
    set_world_rot(pb['Cape_Upper'], 18, 12, 0)
    set_world_rot(pb['Cape_Lower'], 24, 16, 0)
    key_all(arm_obj, 16)
    # Frame 24: Explosive downward slam with forward weight transfer
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], -0.05, -0.14, -0.14)
    set_world_rot(pb['Spine'], 24, -6, 22)
    set_world_rot(pb['Chest'], 22, -4, 24)
    set_world_rot(pb['Belly'], 14, 0, 0)
    set_world_rot(pb['Head'], -18, 0, -24)
    set_world_rot(pb['UpperArm_R'], 62, 14, 18)
    set_world_rot(pb['Forearm_R'], 20, 0, 0)
    set_world_rot(pb['Weapon_R'], 28, 0, 0)
    set_world_rot(pb['UpperArm_L'], -28, 22, -12)
    set_world_rot(pb['Thigh_R'], 16, 0, 0)
    set_world_rot(pb['Shin_R'], -18, 0, 0)
    set_world_rot(pb['Cape_Upper'], 38, -10, 0)
    set_world_rot(pb['Cape_Lower'], 48, -14, 0)
    key_all(arm_obj, 24)
    # Frame 31: Impact settle / heavy follow-through
    set_world_loc(pb['Pelvis'], -0.05, -0.16, -0.18)
    set_world_rot(pb['Weapon_R'], 34, 0, 0)
    set_world_rot(pb['Cape_Upper'], 24, -4, 0)
    set_world_rot(pb['Cape_Lower'], 30, -6, 0)
    key_all(arm_obj, 31)
    # Frame 44: Recover to Idle
    reset_pose(arm_obj)
    set_world_rot(pb['UpperArm_R'], 6, -6, 0)
    set_world_rot(pb['Forearm_R'], 14, 0, 0)
    key_all(arm_obj, 44)
    push_action_to_nla(arm_obj, act, 1, 44)

    # 5. SpecialAttack (1..44): Raise glowing mushroom bone staff high & slam it down for magic shockwave
    act = new_act('SpecialAttack')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 14: Raise bone staff high, arrogant roar
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.04, 0.06)
    set_world_rot(pb['Spine'], -14, -6, 12)
    set_world_rot(pb['Chest'], -16, -6, 14)
    set_world_rot(pb['Head'], -22, 0, -10)
    set_world_rot(pb['UpperArm_L'], -52, 22, 16)
    set_world_rot(pb['Forearm_L'], -26, 12, 0)
    set_world_rot(pb['Weapon_L'], 62, 0, 0)
    set_world_rot(pb['UpperArm_R'], 16, -14, 0)
    set_world_rot(pb['Cape_Upper'], 24, 0, 0)
    set_world_rot(pb['Cape_Lower'], 34, 0, 0)
    key_all(arm_obj, 14)
    # Frame 24: Staff slam forward-down releasing mushroom magic
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, -0.10, -0.10)
    set_world_rot(pb['Spine'], 18, 4, -14)
    set_world_rot(pb['Chest'], 18, 4, -16)
    set_world_rot(pb['Head'], -10, 0, 12)
    set_world_rot(pb['UpperArm_L'], 48, -10, -14)
    set_world_rot(pb['Forearm_L'], 18, 0, 0)
    set_world_rot(pb['Weapon_L'], 24, 0, 0)
    set_world_rot(pb['UpperArm_R'], -18, -16, 0)
    set_world_rot(pb['Cape_Upper'], 36, 8, 0)
    set_world_rot(pb['Cape_Lower'], 44, 12, 0)
    key_all(arm_obj, 24)
    # Frame 44: Recover
    reset_pose(arm_obj)
    key_all(arm_obj, 44)
    push_action_to_nla(arm_obj, act, 1, 44)

    # 6. Hit (1..22): Heavy recoil, belly jiggle, keeps balance
    act = new_act('Hit')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.14, -0.06)
    set_world_rot(pb['Spine'], -20, 6, -8)
    set_world_rot(pb['Chest'], -18, 8, -10)
    set_world_rot(pb['Belly'], -14, 0, 0)
    set_world_rot(pb['Head'], -24, 10, 8)
    set_world_rot(pb['Crown'], -12, 8, 0)
    set_world_rot(pb['UpperArm_R'], 18, -18, 0)
    set_world_rot(pb['UpperArm_L'], 18,  18, 0)
    set_world_rot(pb['Cape_Upper'], 28, 0, 0)
    set_world_rot(pb['Cape_Lower'], 36, 0, 0)
    key_all(arm_obj, 8)
    reset_pose(arm_obj)
    key_all(arm_obj, 22)
    push_action_to_nla(arm_obj, act, 1, 22)

    # 7. Death (1..44): Heavy topple to the left side (+X) with natural weapon & cape collapse
    act = new_act('Death')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 16: Staggering off-balance
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.14, 0.08, -0.14)
    set_world_rot(pb['Pelvis'], -10, 22, 10)
    set_world_rot(pb['Spine'], -14, 16, 0)
    set_world_rot(pb['Head'], -18, 14, 0)
    set_world_rot(pb['UpperArm_R'], -28, -22, 0)
    set_world_rot(pb['UpperArm_L'],  22,  26, 0)
    set_world_rot(pb['Cape_Upper'], 24, 14, 0)
    key_all(arm_obj, 16)
    # Frame 34: Heavy crash onto side
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.56, 0.12, -0.58)
    set_world_rot(pb['Pelvis'], 8, 78, 12)
    set_world_rot(pb['Spine'], 6, 10, 0)
    set_world_rot(pb['Head'], 12, 14, 0)
    set_world_rot(pb['Crown'], 26, 18, 0)
    set_world_rot(pb['UpperArm_R'], 38, -28, 0)
    set_world_rot(pb['UpperArm_L'], 48,  34, 0)
    set_world_rot(pb['Thigh_R'], 18, -16, 0)
    set_world_rot(pb['Thigh_L'], -12, 12, 0)
    set_world_rot(pb['Cape_Upper'], 18, 22, 0)
    set_world_rot(pb['Cape_Lower'], 24, 28, 0)
    key_all(arm_obj, 34)
    # Frame 44: Settled
    key_all(arm_obj, 44)
    push_action_to_nla(arm_obj, act, 1, 44)

    arm_obj.animation_data.action = None


def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = 'PNG'

    world = bpy.data.worlds.new('Tyrant_World')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.12, 0.14, 0.17, 1.0)
    bg.inputs['Strength'].default_value = 0.85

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

    add_area('Key',  ( 4.5, -5.0, 5.2), (52, 0,  42), 1400, 3.6, (1.0, 0.95, 0.88))
    add_area('Fill', (-4.8, -3.8, 3.2), (70, 0, -55),  620, 4.2, (0.74, 0.86, 1.0))
    add_area('Rim',  ( 0.0,  5.0, 4.8), (125, 0,  0), 1100, 3.0, (1.0, 0.90, 0.82))

    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = 45
    cam = bpy.data.objects.new('Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, -0.08, 1.42))
    views = {
        'front': Vector(( 0.0, -5.8, 1.55)),
        'side':  Vector((-5.8, -0.05, 1.55)),
        'back':  Vector(( 0.0,  5.8, 1.65)),
        '45':    Vector(( 3.8, -4.6, 1.80)),
    }
    shots = [
        ('Idle',          1,  'front', 'tyrant_front.png'),
        ('Idle',          1,  'side',  'tyrant_side.png'),
        ('Idle',          1,  'back',  'tyrant_back.png'),
        ('Idle',          1,  '45',    'tyrant_45.png'),
        ('Attack',        24, '45',    'tyrant_attack_slam.png'),
        ('SpecialAttack', 14, '45',    'tyrant_special_cast.png'),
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
    col = ensure_collection('Goblin_Scrap_Tyrant')
    mats = create_materials()

    body = build_seamless_body(col, mats)
    head_parts = build_face_details(col, mats)
    crown_parts = build_scrap_crown(col, mats)
    cape_obj, clasp_obj = build_cape(col, mats)
    chain_obj, loot_objs = build_belly_chain_and_loot(col, mats)
    door_parts = build_iron_door_hammer(col, mats)
    staff_parts = build_mushroom_bone_staff(col, mats)
    armor_groups = build_royal_armor_and_ornaments(col, mats)

    bake_body_atlas(body)
    arm_obj = build_rig_and_bind(
        body, head_parts, crown_parts, cape_obj, clasp_obj,
        chain_obj, loot_objs, door_parts, staff_parts, armor_groups, col
    )
    create_animations(arm_obj)

    # Save .blend source
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, 'goblin_scrap_tyrant.blend'))

    # Export GLB to all Cocos paths
    for p in (
        os.path.join(OUT_DIR, 'goblin_scrap_tyrant.glb'),
        os.path.join(MODELS_DIR, 'goblin_scrap_tyrant.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_scrap_tyrant.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    # Export FBX backup
    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, 'goblin_scrap_tyrant.fbx'),
        use_selection=False, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', bake_anim=True,
        bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    render_showcase(arm_obj)

    # Report stats
    dg = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    min_z, max_z = 1e9, -1e9
    for o in bpy.data.objects:
        if o.type == 'MESH':
            eo = o.evaluated_get(dg)
            m = eo.to_mesh()
            m.calc_loop_triangles()
            total_tris += len(m.loop_triangles)
            for v in m.vertices:
                z = (eo.matrix_world @ v.co).z
                min_z = min(min_z, z)
                max_z = max(max_z, z)
            eo.to_mesh_clear()
    print(f'TYRANT_STATS: tris={total_tris}, bones={len(arm_obj.data.bones)}, mats={len(bpy.data.materials)}, Z=[{min_z:.3f}, {max_z:.3f}], actions={[a.name for a in bpy.data.actions]}')


if __name__ == '__main__':
    main()
