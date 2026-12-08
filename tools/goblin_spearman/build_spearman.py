import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT_DIR = '/Users/mac/Documents/code/game3'
OUT_DIR = os.path.join(ROOT_DIR, 'assets/models/goblin_spearman')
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
        bsdf.inputs['Specular IOR Level'].default_value = 0.28 if metallic < 0.2 else 0.52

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

    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def create_materials():
    return {
        'skin': make_styled_material(
            'M_Spearman_Skin',
            base_color=(0.22, 0.38, 0.16),
            accent_color=(0.32, 0.48, 0.22),
            dark_color=(0.12, 0.24, 0.09),
            roughness=0.72, metallic=0.0, noise_scale=6.0, use_procedural=True,
        ),
        'eye_yellow': make_styled_material(
            'M_Spearman_EyeYellow', base_color=(0.96, 0.78, 0.14), roughness=0.20,
        ),
        'eye_pupil': make_styled_material(
            'M_Spearman_EyePupil', base_color=(0.05, 0.03, 0.02), roughness=0.10,
        ),
        'mouth': make_styled_material(
            'M_Spearman_Mouth', base_color=(0.24, 0.06, 0.07), roughness=0.65,
        ),
        'tooth': make_styled_material(
            'M_Spearman_Tooth', base_color=(0.88, 0.82, 0.58), roughness=0.42,
        ),
        'leather_dark': make_styled_material(
            'M_Spearman_LeatherDark', base_color=(0.19, 0.11, 0.06), roughness=0.80,
        ),
        'leather_tan': make_styled_material(
            'M_Spearman_LeatherTan', base_color=(0.38, 0.23, 0.12), roughness=0.78,
        ),
        'cloth_red': make_styled_material(
            'M_Spearman_TribalCloth', base_color=(0.48, 0.11, 0.08), roughness=0.88,
        ),
        'bone': make_styled_material(
            'M_Spearman_Bone', base_color=(0.80, 0.74, 0.58), roughness=0.64,
        ),
        'rope': make_styled_material(
            'M_Spearman_Rope', base_color=(0.50, 0.39, 0.23), roughness=0.90,
        ),
        'wood_spear': make_styled_material(
            'M_Spearman_SpearWood', base_color=(0.23, 0.13, 0.07), roughness=0.82,
        ),
        'stone_iron': make_styled_material(
            'M_Spearman_SpearHead', base_color=(0.14, 0.15, 0.17), roughness=0.48, metallic=0.68,
        ),
        'bronze': make_styled_material(
            'M_Spearman_Bronze', base_color=(0.64, 0.45, 0.18), roughness=0.40, metallic=0.80,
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


def add_sphere(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0), segs=10, rings=7):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)


def add_box(bm, loc, scale=(1, 1, 1), rot=(0, 0, 0)):
    mat = Matrix.Translation(loc) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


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


def build_lean_spearman_body(col, mats):
    """
    Goblin Spearman (~1.38m tall, noticeably taller & leaner than 1.05m melee goblin):
    - Agile hunter build: narrow waist, wiry athletic chest & shoulders, long lean legs
    - Sharp goblin head: long hooked nose, fierce brow ridge, long swept-back ears
    - Two-handed spear grip ready stance (Right hand back-low, Left hand forward-mid)
    """
    bm = bmesh.new()

    # --- Pelvis & lean waist ---
    add_sphere(bm, (0.0, 0.00, 0.64), (0.145, 0.115, 0.105), segs=14, rings=9)
    add_cylinder(bm, (0.0, 0.00, 0.66), (0.0, -0.01, 0.86), 0.118, 0.135, segs=12)
    # Athletic wiry ribcage & chest
    add_sphere(bm, (0.0, -0.01, 0.94), (0.175, 0.130, 0.145), segs=14, rings=10)
    for s in (-1, 1):
        add_sphere(bm, (s * 0.16, 0.00, 1.02), (0.075, 0.072, 0.068), segs=10, rings=7)

    # --- Lean neck & sharp hunter head ---
    add_cylinder(bm, (0.0, 0.00, 1.05), (0.0, -0.02, 1.15), 0.068, 0.058, segs=10)
    # Cranium
    add_sphere(bm, (0.0, -0.02, 1.27), (0.145, 0.160, 0.135), segs=14, rings=10)
    # Fierce furrowed brow ridge
    add_sphere(bm, (0.0, -0.15, 1.31), (0.132, 0.055, 0.036), rot=(0.14, 0, 0), segs=10, rings=6)
    # Sharp cheekbones & chin
    for s in (-1, 1):
        add_sphere(bm, (s * 0.095, -0.11, 1.24), (0.055, 0.055, 0.045), segs=8, rings=6)
    add_sphere(bm, (0.0, -0.13, 1.17), (0.090, 0.080, 0.055), segs=10, rings=7)
    # Long pointed goblin nose
    add_cylinder(bm, (0.0, -0.15, 1.26), (0.0, -0.27, 1.22), 0.036, 0.014, segs=8)
    add_sphere(bm, (0.0, -0.27, 1.22), (0.018, 0.020, 0.016), segs=8, rings=6)
    # Long swept-back pointed ears
    for s in (-1, 1):
        add_cylinder(bm, (s * 0.13, -0.01, 1.28), (s * 0.30, 0.08, 1.33), 0.038, 0.016, segs=8)
        add_cylinder(bm, (s * 0.30, 0.08, 1.33), (s * 0.39, 0.13, 1.32), 0.016, 0.005, segs=6)

    # --- Wiry athletic arms positioned for clean two-handed spear grip ---
    # Character faces -Y. Right side is -X, Left side is +X.
    # Spear line runs through Right hand (-0.23, -0.14, 0.72) -> Left hand (0.08, -0.28, 0.88)
    arm_specs = [
        (-1, (-0.19,  0.00, 1.01), (-0.26, -0.03, 0.83), (-0.23, -0.14, 0.72)),
        ( 1, ( 0.19,  0.00, 1.01), ( 0.22, -0.12, 0.88), ( 0.08, -0.28, 0.88)),
    ]
    for s, sh, el, wr in arm_specs:
        add_cylinder(bm, sh, el, 0.052, 0.044, segs=10)
        add_sphere(bm, el, (0.045, 0.045, 0.045), segs=8, rings=6)
        add_cylinder(bm, el, wr, 0.044, 0.036, segs=10)
        # Gripping hand
        add_sphere(bm, wr, (0.044, 0.046, 0.040), segs=10, rings=6)

    # --- Long agile hunter legs planted cleanly at Z=0 ---
    for s in (-1, 1):
        hip = (s * 0.105, 0.00, 0.60)
        knee = (s * 0.115, -0.04, 0.33)
        ankle = (s * 0.110, 0.01, 0.08)
        add_cylinder(bm, hip, knee, 0.068, 0.052, segs=10)
        add_sphere(bm, knee, (0.052, 0.054, 0.050), segs=8, rings=6)
        add_cylinder(bm, knee, ankle, 0.050, 0.038, segs=10)
        # Agile hunter feet
        add_sphere(bm, (s * 0.110, -0.04, 0.045), (0.052, 0.105, 0.042), segs=10, rings=6)

    body = make_mesh_obj('Goblin_Spearman_Body', bm, mats['skin'], col)

    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.015
    remesh.use_smooth_shade = True

    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.45
    smooth.iterations = 3

    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.085

    bpy.context.view_layer.objects.active = body
    for m in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

    # Ground soles cleanly to Z=0.0
    min_z = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= min_z
        if v.co.z < 0.008:
            v.co.z = 0.0
    body.data.update()
    set_smooth(body)
    return body


def build_face_and_headdress(col, mats):
    """
    Fierce hunter face (focused yellow eyes, 2 prominent lower fangs) +
    tribal leather, bone, and tattered red cloth headdress.
    """
    head_objs = []

    # Focused fierce eyes
    bm_eye = bmesh.new()
    bm_pup = bmesh.new()
    for s in (-1, 1):
        add_sphere(bm_eye, (s * 0.062, -0.168, 1.282), (0.032, 0.022, 0.024), segs=10, rings=6)
        add_sphere(bm_pup, (s * 0.062, -0.190, 1.282), (0.013, 0.009, 0.016), segs=8, rings=6)
    head_objs.append(make_mesh_obj('Spearman_Eyes', bm_eye, mats['eye_yellow'], col))
    head_objs.append(make_mesh_obj('Spearman_Pupils', bm_pup, mats['eye_pupil'], col))

    # Mouth & 2 sharp hunter fangs
    bm_m = bmesh.new()
    add_sphere(bm_m, (0.0, -0.152, 1.195), (0.075, 0.032, 0.026), segs=10, rings=6)
    head_objs.append(make_mesh_obj('Spearman_Mouth', bm_m, mats['mouth'], col))

    bm_f = bmesh.new()
    for s in (-1, 1):
        add_cylinder(bm_f, (s * 0.048, -0.176, 1.182), (s * 0.054, -0.194, 1.235), 0.012, 0.003, segs=6)
    head_objs.append(make_mesh_obj('Spearman_Fangs', bm_f, mats['tooth'], col))

    # Tribal hunter headdress: leather brow band + bone crest plates + tattered red cloth tail
    bm_band = bmesh.new()
    steps = 16
    for i in range(steps):
        a0 = 2.0 * math.pi * i / steps
        a1 = 2.0 * math.pi * ((i + 1) % steps) / steps
        p0 = Vector((0.155 * math.sin(a0), -0.02 - 0.168 * math.cos(a0), 1.345))
        p1 = Vector((0.155 * math.sin(a1), -0.02 - 0.168 * math.cos(a1), 1.345))
        add_cylinder(bm_band, p0, p1, 0.020, 0.020, segs=6)
    head_objs.append(make_mesh_obj('Spearman_HeaddressBand', bm_band, mats['leather_dark'], col))

    bm_bone = bmesh.new()
    # Swept bone trophies mounted on forehead & crown
    for s in (-1, 1):
        add_cylinder(bm_bone, (s * 0.05, -0.175, 1.35), (s * 0.14, -0.14, 1.50), 0.022, 0.006, segs=6)
    add_box(bm_bone, (0.0, -0.185, 1.355), (0.075, 0.024, 0.060), rot=(-0.15, 0, 0))
    head_objs.append(make_mesh_obj('Spearman_HeaddressBones', bm_bone, mats['bone'], col))

    bm_cloth = bmesh.new()
    # Tattered tribal red headscarf draping behind skull
    add_box(bm_cloth, (0.0, 0.02, 1.39), (0.24, 0.26, 0.06), rot=(-0.18, 0, 0))
    add_box(bm_cloth, (0.0, 0.16, 1.24), (0.20, 0.04, 0.24), rot=(0.24, 0, 0))
    head_objs.append(make_mesh_obj('Spearman_HeaddressCloth', bm_cloth, mats['cloth_red'], col))

    return head_objs


def build_tribal_armor(col, mats):
    """
    Asymmetric tribal hunter gear:
    - Bone shoulder pauldron on left (+X) shoulder (facing enemy during thrust)
    - Crossed leather chest straps + asymmetric leather cuirass
    - Rope/leather waist belt with bone ornaments, hunter teeth & tattered loincloth
    - Leather knee guards & leg wraps (绑腿)
    """
    chest_objs = []
    pelvis_objs = []
    leg_r_objs = []
    leg_l_objs = []

    # 1. Crossed leather chest harness
    bm_straps = bmesh.new()
    add_cylinder(bm_straps, (-0.15, -0.06, 1.05), ( 0.14, -0.13, 0.68), 0.020, 0.020, segs=6)
    add_cylinder(bm_straps, ( 0.15, -0.06, 1.05), (-0.14, -0.13, 0.68), 0.020, 0.020, segs=6)
    add_cylinder(bm_straps, (-0.15,  0.07, 1.05), ( 0.14,  0.11, 0.68), 0.020, 0.020, segs=6)
    add_cylinder(bm_straps, ( 0.15,  0.07, 1.05), (-0.14,  0.11, 0.68), 0.020, 0.020, segs=6)
    # Asymmetric leather chest pad on left side
    add_box(bm_straps, (0.07, -0.135, 0.92), (0.16, 0.032, 0.18), rot=(0.06, 0.0, -0.22))
    chest_objs.append(make_mesh_obj('Spearman_ChestArmor', bm_straps, mats['leather_dark'], col))

    # 2. Asymmetric bone pauldron on left shoulder (+X)
    bm_pauld = bmesh.new()
    add_sphere(bm_pauld, (0.21, -0.01, 1.05), (0.11, 0.125, 0.075), rot=(0.0, 0.36, 0.0), segs=10, rings=7)
    add_cylinder(bm_pauld, (0.23, -0.02, 1.09), (0.34, 0.02, 1.22), 0.024, 0.006, segs=6)
    add_cylinder(bm_pauld, (0.23,  0.05, 1.07), (0.33, 0.10, 1.16), 0.020, 0.005, segs=6)
    chest_objs.append(make_mesh_obj('Spearman_BonePauldron', bm_pauld, mats['bone'], col))

    # 3. Waist rope belt + bone trophies + predator fangs + tattered loincloth
    bm_belt = bmesh.new()
    steps = 16
    for i in range(steps):
        a0 = 2.0 * math.pi * i / steps
        a1 = 2.0 * math.pi * ((i + 1) % steps) / steps
        p0 = Vector((0.158 * math.sin(a0), -0.132 * math.cos(a0), 0.67))
        p1 = Vector((0.158 * math.sin(a1), -0.132 * math.cos(a1), 0.67))
        add_cylinder(bm_belt, p0, p1, 0.022, 0.022, segs=6)
    pelvis_objs.append(make_mesh_obj('Spearman_RopeBelt', bm_belt, mats['rope'], col))

    bm_loin = bmesh.new()
    add_box(bm_loin, (0.0, -0.135, 0.54), (0.16, 0.024, 0.24), rot=(0.10, 0, 0))
    add_box(bm_loin, (0.0,  0.125, 0.55), (0.17, 0.024, 0.22), rot=(-0.10, 0, 0))
    pelvis_objs.append(make_mesh_obj('Spearman_Loincloth', bm_loin, mats['cloth_red'], col))

    bm_trophies = bmesh.new()
    # Hanging hunter teeth & bone charm on hip
    for i in range(-2, 3):
        tx = i * 0.042
        add_cylinder(bm_trophies, (tx, -0.145, 0.65), (tx * 1.05, -0.162, 0.56), 0.011, 0.003, segs=5)
    add_cylinder(bm_trophies, (-0.165, -0.02, 0.65), (-0.185, -0.03, 0.50), 0.018, 0.015, segs=6)
    add_sphere(bm_trophies, (-0.185, -0.03, 0.50), (0.024, 0.020, 0.020), segs=6, rings=5)
    pelvis_objs.append(make_mesh_obj('Spearman_BeltBones', bm_trophies, mats['bone'], col))

    # 4. Leather knee guards & leg wraps (绑腿)
    for s, target_list, tag in ((-1, leg_r_objs, 'R'), (1, leg_l_objs, 'L')):
        bm_leg = bmesh.new()
        # Knee guard
        add_sphere(bm_leg, (s * 0.115, -0.088, 0.34), (0.056, 0.032, 0.062), segs=8, rings=6)
        # Shin leather wraps
        add_cylinder(bm_leg, (s * 0.113, -0.025, 0.28), (s * 0.110, 0.005, 0.095), 0.054, 0.044, segs=10)
        target_list.append(make_mesh_obj(f'Spearman_LegWrap_{tag}', bm_leg, mats['leather_tan'], col))

    return chest_objs, pelvis_objs, leg_r_objs, leg_l_objs


def build_tribal_spear(col, mats):
    """
    Independent tribal spear (~2.25m long, ~1.63x character height):
    - Passes cleanly through Right hand (-0.23, -0.14, 0.72) and Left hand (0.08, -0.28, 0.88)
    - Rough dark brown wooden shaft
    - Jagged black stone/scrap-iron spearhead secured with leather rope & bone pins
    - Bronze counterweight butt-cap at the tail
    """
    hand_r = Vector((-0.23, -0.14, 0.72))
    hand_l = Vector(( 0.08, -0.28, 0.88))
    axis = (hand_l - hand_r).normalized()
    rot_m = Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    xf = Matrix.Translation(hand_r) @ rot_m

    # Shaft runs from -0.78 (tail) to +1.18 (blade socket); blade tip reaches +1.50 (total ~2.28m)
    bm_wood = bmesh.new()
    add_cylinder(bm_wood, xf @ Vector((0, 0, -0.74)), xf @ Vector((0, 0, 1.12)), 0.022, 0.025, segs=10)
    spear_wood = make_mesh_obj('Goblin_Spear_Shaft', bm_wood, mats['wood_spear'], col)

    # Jagged black stone/scrap-iron spearhead
    bm_head = bmesh.new()
    # Main double-edged leaf/jagged blade
    v_base_l = bm_head.verts.new(xf @ Vector((-0.055,  0.00, 1.12)))
    v_base_r = bm_head.verts.new(xf @ Vector(( 0.055,  0.00, 1.12)))
    v_mid_l  = bm_head.verts.new(xf @ Vector((-0.068,  0.00, 1.24)))
    v_mid_r  = bm_head.verts.new(xf @ Vector(( 0.062,  0.00, 1.26)))
    v_tip    = bm_head.verts.new(xf @ Vector(( 0.000,  0.00, 1.52)))
    v_rdg_f  = bm_head.verts.new(xf @ Vector(( 0.000, -0.024, 1.22)))
    v_rdg_b  = bm_head.verts.new(xf @ Vector(( 0.000,  0.024, 1.22)))
    v_bot_f  = bm_head.verts.new(xf @ Vector(( 0.000, -0.022, 1.08)))
    v_bot_b  = bm_head.verts.new(xf @ Vector(( 0.000,  0.022, 1.08)))

    faces = [
        (v_bot_f, v_base_r, v_rdg_f), (v_bot_f, v_rdg_f, v_base_l),
        (v_rdg_f, v_base_r, v_mid_r), (v_rdg_f, v_mid_r, v_tip),
        (v_rdg_f, v_tip, v_mid_l),    (v_rdg_f, v_mid_l, v_base_l),
        (v_bot_b, v_rdg_b, v_base_r), (v_bot_b, v_base_l, v_rdg_b),
        (v_rdg_b, v_mid_r, v_base_r), (v_rdg_b, v_tip, v_mid_r),
        (v_rdg_b, v_mid_l, v_tip),    (v_rdg_b, v_base_l, v_mid_l),
    ]
    for f in faces:
        bm_head.faces.new(f)
    bmesh.ops.recalc_face_normals(bm_head, faces=bm_head.faces)
    spear_head = make_mesh_obj('Goblin_Spear_Head', bm_head, mats['stone_iron'], col)

    # Leather rope lashing + bone cross-pin securing the spearhead
    bm_rope = bmesh.new()
    for z_r in (1.03, 1.06, 1.09, 1.12):
        add_cylinder(bm_rope, xf @ Vector((0, 0, z_r - 0.014)), xf @ Vector((0, 0, z_r + 0.014)), 0.032, 0.032, segs=10)
    # Grip wraps at both hands
    add_cylinder(bm_rope, xf @ Vector((0, 0, -0.09)), xf @ Vector((0, 0, 0.09)), 0.029, 0.029, segs=10)
    add_cylinder(bm_rope, xf @ Vector((0, 0,  0.29)), xf @ Vector((0, 0, 0.45)), 0.029, 0.029, segs=10)
    spear_rope = make_mesh_obj('Goblin_Spear_Lashing', bm_rope, mats['rope'], col)

    bm_pin = bmesh.new()
    add_cylinder(bm_pin, xf @ Vector((-0.075, 0, 1.07)), xf @ Vector((0.075, 0, 1.07)), 0.010, 0.010, segs=6)
    spear_pin = make_mesh_obj('Goblin_Spear_BonePin', bm_pin, mats['bone'], col)

    # Bronze tail cap & counterweight ring
    bm_tail = bmesh.new()
    add_cylinder(bm_tail, xf @ Vector((0, 0, -0.74)), xf @ Vector((0, 0, -0.86)), 0.026, 0.008, segs=8)
    add_cylinder(bm_tail, xf @ Vector((0, 0, -0.71)), xf @ Vector((0, 0, -0.75)), 0.032, 0.032, segs=8)
    spear_tail = make_mesh_obj('Goblin_Spear_TailCap', bm_tail, mats['bronze'], col)

    return [spear_wood, spear_head, spear_rope, spear_pin, spear_tail]


def bake_body_atlas(body_mesh):
    bpy.context.view_layer.objects.active = body_mesh
    body_mesh.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    body_mesh.select_set(False)

    img_path = os.path.join(OUT_DIR, 'goblin_spearman_skin.png')
    img = bpy.data.images.new('Spearman_Skin_Atlas', width=512, height=512)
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

    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for link in list(bsdf.inputs['Base Color'].links):
        nt.links.remove(link)
    nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])


def build_rig_and_bind(body, head_objs, armor_groups, spear_objs, col):
    arm_data = bpy.data.armatures.new('GoblinSpearman_Armature')
    arm_obj = bpy.data.objects.new('GoblinSpearman_Rig', arm_data)
    link_obj(arm_obj, col)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    hand_r = Vector((-0.23, -0.14, 0.72))
    hand_l = Vector(( 0.08, -0.28, 0.88))
    spear_tip = hand_r + (hand_l - hand_r).normalized() * 1.45

    bones_def = [
        ('Root',       None,        (0.0,  0.00, 0.00), (0.0,  0.00, 0.20)),
        ('Pelvis',     'Root',      (0.0,  0.00, 0.64), (0.0,  0.00, 0.78)),
        ('Spine',      'Pelvis',    (0.0,  0.00, 0.78), (0.0, -0.01, 0.92)),
        ('Chest',      'Spine',     (0.0, -0.01, 0.92), (0.0,  0.00, 1.06)),
        ('Neck',       'Chest',     (0.0,  0.00, 1.06), (0.0, -0.02, 1.16)),
        ('Head',       'Neck',      (0.0, -0.02, 1.16), (0.0, -0.02, 1.38)),
        # Right arm (-X)
        ('UpperArm_R', 'Chest',     (-0.19,  0.00, 1.01), (-0.26, -0.03, 0.83)),
        ('Forearm_R',  'UpperArm_R',(-0.26, -0.03, 0.83), tuple(hand_r)),
        ('Hand_R',     'Forearm_R', tuple(hand_r),        (-0.21, -0.19, 0.73)),
        # Independent Spear bone parented to Hand_R
        ('Spear_R',    'Hand_R',    tuple(hand_r),        tuple(spear_tip)),
        # Left arm (+X)
        ('UpperArm_L', 'Chest',     ( 0.19,  0.00, 1.01), ( 0.22, -0.12, 0.88)),
        ('Forearm_L',  'UpperArm_L',( 0.22, -0.12, 0.88), tuple(hand_l)),
        ('Hand_L',     'Forearm_L', tuple(hand_l),        ( 0.04, -0.32, 0.89)),
        # Right leg (-X)
        ('Thigh_R',    'Pelvis',    (-0.105,  0.00, 0.60), (-0.115, -0.04, 0.33)),
        ('Shin_R',     'Thigh_R',   (-0.115, -0.04, 0.33), (-0.110,  0.01, 0.08)),
        ('Foot_R',     'Shin_R',    (-0.110,  0.01, 0.08), (-0.110, -0.12, 0.03)),
        # Left leg (+X)
        ('Thigh_L',    'Pelvis',    ( 0.105,  0.00, 0.60), ( 0.115, -0.04, 0.33)),
        ('Shin_L',     'Thigh_L',   ( 0.115, -0.04, 0.33), ( 0.110,  0.01, 0.08)),
        ('Foot_L',     'Shin_L',    ( 0.110,  0.01, 0.08), ( 0.110, -0.12, 0.03)),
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

    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')

    def bind_rigid(objs, bone_name):
        for o in objs:
            o.parent = arm_obj
            mod = o.modifiers.new('Armature', 'ARMATURE')
            mod.object = arm_obj
            vg = o.vertex_groups.new(name=bone_name)
            vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')

    chest_objs, pelvis_objs, leg_r_objs, leg_l_objs = armor_groups
    bind_rigid(head_objs, 'Head')
    bind_rigid(chest_objs, 'Chest')
    bind_rigid(pelvis_objs, 'Pelvis')
    bind_rigid(leg_r_objs, 'Shin_R')
    bind_rigid(leg_l_objs, 'Shin_L')
    bind_rigid(spear_objs, 'Spear_R')

    return arm_obj


def set_world_rot(pb, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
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

    # 1. Idle (1..48): Alert two-handed spear guard, subtle breathing & watchful head scan
    act = new_act('Idle')
    for f, br, scan in [(1, 0.0, 0.0), (12, 1.0, 5.0), (24, 0.2, 0.0), (36, 0.9, -5.0), (48, 0.0, 0.0)]:
        reset_pose(arm_obj)
        set_world_loc(pb['Pelvis'], 0, 0, br * 0.014 - 0.01)
        set_world_rot(pb['Spine'], 4 - br * 2.0, 0, -6)
        set_world_rot(pb['Chest'], 2 - br * 1.5, 0, -6)
        set_world_rot(pb['Head'], -4, 0, 12 + scan)
        set_world_rot(pb['Thigh_R'], -6, 0, 0)
        set_world_rot(pb['Shin_R'],  8, 0, 0)
        set_world_rot(pb['Thigh_L'],  8, 0, 0)
        set_world_rot(pb['Shin_L'], -6, 0, 0)
        set_world_rot(pb['UpperArm_R'], br * 2.5, 0, 0)
        set_world_rot(pb['UpperArm_L'], br * 2.5, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 48)

    # 2. Walk (1..32): Agile hunter stride, steady spear, balanced hip shift
    act = new_act('Walk')
    for f, ph in [(1, 0.0), (9, 0.25), (17, 0.5), (25, 0.75), (32, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.025, 0, abs(s) * 0.032 - 0.02)
        set_world_rot(pb['Pelvis'], 5, s * 2.5, -s * 5.0)
        set_world_rot(pb['Spine'], 5, -s * 2.0, s * 5.0)
        set_world_rot(pb['Head'], -6, 0, 0)
        set_world_rot(pb['Thigh_R'],  s * 28.0, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 32.0, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 28.0, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 32.0, 0, 0)
        # Keep spear steady with slight rhythmic bounce
        set_world_rot(pb['UpperArm_R'], -s * 4.0, 0, 0)
        set_world_rot(pb['UpperArm_L'], -s * 4.0, 0, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 32)

    # 3. Run (1..20): Fast predatory lean forward, spear angled back-low for agile sprint
    act = new_act('Run')
    for f, ph in [(1, 0.0), (6, 0.25), (11, 0.5), (16, 0.75), (20, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.03, -0.04, abs(s) * 0.055 - 0.05)
        set_world_rot(pb['Pelvis'], 22, s * 3.5, -s * 7.0)
        set_world_rot(pb['Spine'], 14, -s * 2.5, s * 7.0)
        set_world_rot(pb['Head'], -24, 0, 0)
        set_world_rot(pb['Thigh_R'],  s * 42.0 + 8, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 48.0 - 8, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 42.0 + 8, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 48.0 - 8, 0, 0)
        # Spear swept back along right flank during sprint
        set_world_rot(pb['UpperArm_R'], 24 - s * 6, -8, -12)
        set_world_rot(pb['UpperArm_L'], 18 - s * 6, 8, -10)
        set_world_rot(pb['Spear_R'], -28, 0, -18)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 20)

    # 4. Attack (1..30): Back foot push -> pelvis shift -> crisp two-handed forward spear thrust -> recover
    act = new_act('Attack')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 9: Coil back (draw spear back)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.03, 0.08, -0.05)
    set_world_rot(pb['Spine'], -4, 0, -24)
    set_world_rot(pb['Chest'], -4, 0, -22)
    set_world_rot(pb['Head'], 4, 0, 40)
    set_world_rot(pb['UpperArm_R'], 26, -10, -18)
    set_world_rot(pb['Forearm_R'], 16, 0, 0)
    set_world_rot(pb['UpperArm_L'], 12, 8, -12)
    set_world_rot(pb['Thigh_R'], -18, 0, 0)
    set_world_rot(pb['Shin_R'],  20, 0, 0)
    set_world_rot(pb['Thigh_L'],  20, 0, 0)
    set_world_rot(pb['Shin_L'], -16, 0, 0)
    key_all(arm_obj, 9)
    # Frame 16: Explosive forward thrust
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], -0.02, -0.14, -0.07)
    set_world_rot(pb['Spine'], 14, 0, 20)
    set_world_rot(pb['Chest'], 12, 0, 22)
    set_world_rot(pb['Head'], -18, 0, -34)
    set_world_rot(pb['UpperArm_R'], -44, 8, 16)
    set_world_rot(pb['Forearm_R'], -18, 0, 0)
    set_world_rot(pb['UpperArm_L'], -34, -6, 14)
    set_world_rot(pb['Spear_R'], -28, 0, -24)
    set_world_rot(pb['Thigh_R'], -28, 0, 0)
    set_world_rot(pb['Shin_R'],  14, 0, 0)
    set_world_rot(pb['Thigh_L'],  32, 0, 0)
    set_world_rot(pb['Shin_L'], -28, 0, 0)
    key_all(arm_obj, 16)
    # Frame 30: Recover to guard
    reset_pose(arm_obj)
    key_all(arm_obj, 30)
    push_action_to_nla(arm_obj, act, 1, 30)

    # 5. HeavyAttack (1..42): Deep crouch windup -> explosive full-body piercing lunge -> hold -> recover
    act = new_act('HeavyAttack')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 15: Deep crouched coil, spear pulled far back
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.05, 0.12, -0.13)
    set_world_rot(pb['Spine'], 12, 0, -32)
    set_world_rot(pb['Chest'], 8, 0, -28)
    set_world_rot(pb['Head'], -12, 0, 52)
    set_world_rot(pb['UpperArm_R'], 38, -14, -22)
    set_world_rot(pb['Forearm_R'], 24, 0, 0)
    set_world_rot(pb['UpperArm_L'], 18, 10, -16)
    set_world_rot(pb['Thigh_R'], -30, 0, 0)
    set_world_rot(pb['Shin_R'],  42, 0, 0)
    set_world_rot(pb['Thigh_L'],  32, 0, 0)
    set_world_rot(pb['Shin_L'], -38, 0, 0)
    key_all(arm_obj, 15)
    # Frame 24: Full-extension piercing heavy lunge
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], -0.03, -0.22, -0.10)
    set_world_rot(pb['Spine'], 22, 0, 28)
    set_world_rot(pb['Chest'], 18, 0, 26)
    set_world_rot(pb['Head'], -26, 0, -44)
    set_world_rot(pb['UpperArm_R'], -62, 12, 22)
    set_world_rot(pb['Forearm_R'], -24, 0, 0)
    set_world_rot(pb['UpperArm_L'], -46, -10, 18)
    set_world_rot(pb['Spear_R'], -34, 0, -28)
    set_world_rot(pb['Thigh_R'], -38, 0, 0)
    set_world_rot(pb['Shin_R'],  18, 0, 0)
    set_world_rot(pb['Thigh_L'],  44, 0, 0)
    set_world_rot(pb['Shin_L'], -40, 0, 0)
    key_all(arm_obj, 24)
    # Frame 30: Impact hold
    key_all(arm_obj, 30)
    # Frame 42: Recover
    reset_pose(arm_obj)
    key_all(arm_obj, 42)
    push_action_to_nla(arm_obj, act, 1, 42)

    # 6. Hit (1..20): Crisp stagger recoil, keeps footing
    act = new_act('Hit')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.09, -0.04)
    set_world_rot(pb['Spine'], -18, 5, -8)
    set_world_rot(pb['Chest'], -16, 6, -8)
    set_world_rot(pb['Head'], -22, 8, 8)
    set_world_rot(pb['UpperArm_R'], 16, -14, 0)
    set_world_rot(pb['UpperArm_L'], 16,  14, 0)
    key_all(arm_obj, 7)
    reset_pose(arm_obj)
    key_all(arm_obj, 20)
    push_action_to_nla(arm_obj, act, 1, 20)

    # 7. Death (1..38): Lose balance, fall backward-sideways, spear drops naturally from hand
    act = new_act('Death')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 14: Staggering back
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.06, 0.14, -0.10)
    set_world_rot(pb['Pelvis'], -26, 12, 8)
    set_world_rot(pb['Spine'], -18, 8, 0)
    set_world_rot(pb['Head'], -24, 10, 0)
    set_world_rot(pb['UpperArm_R'], -22, -24, 0)
    set_world_rot(pb['UpperArm_L'], -18,  26, 0)
    set_world_rot(pb['Spear_R'], 22, 18, 0)
    key_all(arm_obj, 14)
    # Frame 28: Ground impact & spear release onto floor
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.12, 0.36, -0.52)
    set_world_rot(pb['Pelvis'], -82, 18, 12)
    set_world_rot(pb['Spine'], -8, 6, 0)
    set_world_rot(pb['Head'], 10, 12, 0)
    set_world_rot(pb['UpperArm_R'], 28, -32, 0)
    set_world_rot(pb['UpperArm_L'], 34,  38, 0)
    set_world_rot(pb['Thigh_R'], 14, -12, 0)
    set_world_rot(pb['Thigh_L'], -8,  14, 0)
    # Spear drops away from right hand onto ground
    set_world_loc(pb['Spear_R'], -0.22, -0.12, -0.14)
    set_world_rot(pb['Spear_R'], 55, 25, -35)
    key_all(arm_obj, 28)
    key_all(arm_obj, 38)
    push_action_to_nla(arm_obj, act, 1, 38)

    arm_obj.animation_data.action = None


def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = 'PNG'

    world = bpy.data.worlds.new('Spearman_World')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.13, 0.15, 0.18, 1.0)
    bg.inputs['Strength'].default_value = 0.88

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

    add_area('Key',  ( 2.8, -3.2, 3.2), (52, 0,  42), 420, 2.2, (1.0, 0.95, 0.88))
    add_area('Fill', (-3.0, -2.4, 2.0), (70, 0, -55), 180, 2.6, (0.74, 0.86, 1.0))
    add_area('Rim',  ( 0.0,  3.2, 2.8), (125, 0,  0), 320, 1.8, (1.0, 0.92, 0.84))

    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = 45
    cam = bpy.data.objects.new('Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, -0.05, 0.78))
    views = {
        'front': Vector(( 0.0, -3.4, 0.88)),
        'side':  Vector((-3.4, -0.05, 0.88)),
        'back':  Vector(( 0.0,  3.4, 0.92)),
        '45':    Vector(( 2.3, -2.7, 1.05)),
    }
    shots = [
        ('Idle',        1,  'front', 'spearman_front.png'),
        ('Idle',        1,  'side',  'spearman_side.png'),
        ('Idle',        1,  'back',  'spearman_back.png'),
        ('Idle',        1,  '45',    'spearman_45.png'),
        ('Run',         6,  '45',    'spearman_run.png'),
        ('Attack',      16, '45',    'spearman_attack_thrust.png'),
        ('HeavyAttack', 24, '45',    'spearman_heavy_lunge.png'),
        ('Death',       28, '45',    'spearman_death.png'),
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
    col = ensure_collection('Goblin_Spearman')
    mats = create_materials()

    body = build_lean_spearman_body(col, mats)
    head_objs = build_face_and_headdress(col, mats)
    armor_groups = build_tribal_armor(col, mats)
    spear_objs = build_tribal_spear(col, mats)

    bake_body_atlas(body)
    arm_obj = build_rig_and_bind(body, head_objs, armor_groups, spear_objs, col)
    create_animations(arm_obj)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, 'goblin_spearman.blend'))

    for p in (
        os.path.join(OUT_DIR, 'goblin_spearman.glb'),
        os.path.join(MODELS_DIR, 'goblin_spearman.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_spearman.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, 'goblin_spearman.fbx'),
        use_selection=False, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', bake_anim=True,
        bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
        path_mode='COPY', embed_textures=True,
    )

    render_showcase(arm_obj)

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
    print(f'SPEARMAN_STATS: tris={total_tris}, bones={len(arm_obj.data.bones)}, mats={len(bpy.data.materials)}, Z=[{min_z:.3f}, {max_z:.3f}], actions={[a.name for a in bpy.data.actions]}')


if __name__ == '__main__':
    main()
