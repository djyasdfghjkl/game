import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT_DIR = '/Users/mac/Documents/code/game3'
OUT_DIR = os.path.join(ROOT_DIR, 'assets/models/goblin_shaman')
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
                         roughness=0.74, metallic=0.0, noise_scale=7.0,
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
        bsdf.inputs['Specular IOR Level'].default_value = 0.28 if metallic < 0.2 else 0.50

    if accent_color is None or not use_procedural:
        bsdf.inputs['Base Color'].default_value = (*base_color, 1.0)
    else:
        tex_coord = nt.nodes.new('ShaderNodeTexCoord')
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = noise_scale
        noise.inputs['Detail'].default_value = 4.0
        noise.inputs['Roughness'].default_value = 0.65
        nt.links.new(tex_coord.outputs['Object'], noise.inputs['Vector'])

        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.24
        ramp.color_ramp.elements[0].color = (*(dark_color or base_color), 1.0)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (*base_color, 1.0)
        ramp.color_ramp.elements[2].position = 0.82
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
            'M_Shaman_Skin',
            base_color=(0.15, 0.28, 0.13),
            accent_color=(0.24, 0.37, 0.17),
            dark_color=(0.07, 0.14, 0.06),
            roughness=0.76, metallic=0.0, noise_scale=7.5, use_procedural=True,
        ),
        'eye_yellow': make_styled_material(
            'M_Shaman_EyeYellow', base_color=(0.98, 0.82, 0.12), roughness=0.20,
            emission_color=(0.80, 0.64, 0.08), emission_strength=0.45,
        ),
        'eye_pupil': make_styled_material(
            'M_Shaman_EyePupil', base_color=(0.05, 0.03, 0.02), roughness=0.10,
        ),
        'mouth': make_styled_material(
            'M_Shaman_Mouth', base_color=(0.22, 0.06, 0.08), roughness=0.65,
        ),
        'tooth': make_styled_material(
            'M_Shaman_Tooth', base_color=(0.86, 0.80, 0.56), roughness=0.44,
        ),
        'robe': make_styled_material(
            'M_Shaman_Robe', base_color=(0.17, 0.11, 0.07), roughness=0.90,
        ),
        'wrap': make_styled_material(
            'M_Shaman_ClothWrap', base_color=(0.35, 0.28, 0.20), roughness=0.88,
        ),
        'rope': make_styled_material(
            'M_Shaman_Rope', base_color=(0.42, 0.31, 0.18), roughness=0.90,
        ),
        'bone': make_styled_material(
            'M_Shaman_Bone', base_color=(0.82, 0.76, 0.60), roughness=0.64,
        ),
        'feather_purple': make_styled_material(
            'M_Shaman_FeatherPurple', base_color=(0.44, 0.16, 0.56), roughness=0.80,
        ),
        'feather_teal': make_styled_material(
            'M_Shaman_FeatherTeal', base_color=(0.14, 0.58, 0.44), roughness=0.80,
        ),
        'wood': make_styled_material(
            'M_Shaman_Deadwood', base_color=(0.20, 0.12, 0.07), roughness=0.86,
        ),
        'herb': make_styled_material(
            'M_Shaman_Herb', base_color=(0.16, 0.44, 0.18), roughness=0.82,
        ),
        'mushroom_glow': make_styled_material(
            'M_Shaman_ToxicMushroom',
            base_color=(0.46, 0.18, 0.76),
            roughness=0.35,
            emission_color=(0.52, 0.22, 0.92),
            emission_strength=2.4,
        ),
        'mushroom_spots': make_styled_material(
            'M_Shaman_MushroomSpots',
            base_color=(0.24, 0.96, 0.42),
            roughness=0.28,
            emission_color=(0.20, 0.98, 0.44),
            emission_strength=3.2,
        ),
        'potion_green': make_styled_material(
            'M_Shaman_PotionGreen',
            base_color=(0.18, 0.92, 0.38),
            roughness=0.22,
            emission_color=(0.16, 0.95, 0.36),
            emission_strength=2.6,
        ),
        'potion_purple': make_styled_material(
            'M_Shaman_PotionPurple',
            base_color=(0.68, 0.22, 0.94),
            roughness=0.22,
            emission_color=(0.72, 0.24, 0.96),
            emission_strength=2.4,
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


def build_shaman_body(col, mats):
    """
    Goblin Shaman (~1.02m hunched tribal witch-doctor):
    - Small, thin, noticeably hunched posture with slightly oversized head
    - Slender long limbs and fingers
    - Distinct goblin face: long hooked nose, crooked grin, pointed ears
    """
    bm = bmesh.new()

    # --- Hunched pelvis, thin waist, curved spine & hunched upper back ---
    add_sphere(bm, (0.0,  0.02, 0.44), (0.125, 0.105, 0.095), segs=12, rings=8)
    add_cylinder(bm, (0.0, 0.02, 0.46), (0.0, -0.02, 0.66), 0.105, 0.118, segs=12)
    add_sphere(bm, (0.0, -0.02, 0.72), (0.145, 0.125, 0.120), rot=(0.24, 0, 0), segs=14, rings=9)
    # Pronounced shaman hunchback
    add_sphere(bm, (0.0,  0.07, 0.77), (0.125, 0.100, 0.095), segs=12, rings=8)

    # --- Forward-jutting neck & slightly oversized goblin head ---
    add_cylinder(bm, (0.0, -0.02, 0.78), (0.0, -0.10, 0.87), 0.058, 0.050, segs=10)
    head_c = Vector((0.0, -0.12, 0.97))
    add_sphere(bm, head_c, (0.160, 0.175, 0.148), segs=16, rings=10)
    # Cheekbones & crooked jaw
    add_sphere(bm, (0.0, -0.23, 0.88), (0.100, 0.088, 0.056), rot=(0.0, 0.0, 0.08), segs=10, rings=7)
    # Long hooked goblin nose
    add_cylinder(bm, (0.0, -0.26, 0.96), (0.0, -0.39, 0.91), 0.036, 0.014, segs=8)
    add_sphere(bm, (0.0, -0.39, 0.91), (0.018, 0.020, 0.016), segs=8, rings=6)
    # Long drooping tribal goblin ears
    for s in (-1, 1):
        add_cylinder(bm, (s * 0.14, -0.10, 0.98), (s * 0.34, -0.03, 0.96), 0.038, 0.015, segs=8)
        add_cylinder(bm, (s * 0.34, -0.03, 0.96), (s * 0.43,  0.01, 0.92), 0.015, 0.005, segs=6)

    # --- Slender arms (Right hand holds staff at (-0.24, -0.20, 0.56); Left hand ready for hexes) ---
    arm_specs = [
        (-1, (-0.15, -0.02, 0.76), (-0.24, -0.06, 0.62), (-0.24, -0.20, 0.56)),
        ( 1, ( 0.15, -0.02, 0.76), ( 0.23, -0.08, 0.61), ( 0.19, -0.21, 0.58)),
    ]
    for s, sh, el, wr in arm_specs:
        add_cylinder(bm, sh, el, 0.042, 0.034, segs=10)
        add_sphere(bm, el, (0.035, 0.035, 0.035), segs=8, rings=6)
        add_cylinder(bm, el, wr, 0.034, 0.028, segs=10)
        add_sphere(bm, wr, (0.038, 0.040, 0.034), segs=8, rings=6)

    # --- Thin bent legs planted cleanly at Z=0 ---
    for s in (-1, 1):
        hip = (s * 0.088, 0.02, 0.41)
        knee = (s * 0.098, -0.05, 0.22)
        ankle = (s * 0.092, 0.01, 0.06)
        add_cylinder(bm, hip, knee, 0.052, 0.038, segs=10)
        add_sphere(bm, knee, (0.040, 0.042, 0.038), segs=8, rings=6)
        add_cylinder(bm, knee, ankle, 0.038, 0.028, segs=10)
        add_sphere(bm, (s * 0.092, -0.035, 0.035), (0.044, 0.088, 0.034), segs=10, rings=6)

    body = make_mesh_obj('Goblin_Shaman_Body', bm, mats['skin'], col)

    remesh = body.modifiers.new('VoxelRemesh', 'REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.014
    remesh.use_smooth_shade = True

    smooth = body.modifiers.new('Smooth', 'SMOOTH')
    smooth.factor = 0.45
    smooth.iterations = 3

    dec = body.modifiers.new('Decimate', 'DECIMATE')
    dec.ratio = 0.085

    bpy.context.view_layer.objects.active = body
    for m in list(body.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)

    min_z = min(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        v.co.z -= min_z
        if v.co.z < 0.008:
            v.co.z = 0.0
    body.data.update()
    set_smooth(body)
    return body


def build_face_and_bone_mask(col, mats):
    """
    Glowing yellow eyes, crooked grin with 2 small fangs,
    tattered bone tribal mask worn over forehead/upper face, topped with feathers.
    """
    head_objs = []

    # Glowing yellow eyes
    bm_eye = bmesh.new()
    bm_pup = bmesh.new()
    for s in (-1, 1):
        add_sphere(bm_eye, (s * 0.064, -0.275, 0.985), (0.032, 0.022, 0.025), segs=10, rings=6)
        add_sphere(bm_pup, (s * 0.064, -0.296, 0.985), (0.012, 0.008, 0.016), segs=8, rings=6)
    head_objs.append(make_mesh_obj('Shaman_Eyes', bm_eye, mats['eye_yellow'], col))
    head_objs.append(make_mesh_obj('Shaman_Pupils', bm_pup, mats['eye_pupil'], col))

    # Crooked mouth & 2 small fangs
    bm_m = bmesh.new()
    add_sphere(bm_m, (0.01, -0.268, 0.895), (0.072, 0.028, 0.022), rot=(0, 0.14, 0), segs=10, rings=6)
    head_objs.append(make_mesh_obj('Shaman_Mouth', bm_m, mats['mouth'], col))

    bm_t = bmesh.new()
    add_cylinder(bm_t, (-0.040, -0.285, 0.885), (-0.044, -0.300, 0.922), 0.010, 0.003, segs=6)
    add_cylinder(bm_t, ( 0.052, -0.282, 0.892), ( 0.056, -0.298, 0.930), 0.011, 0.003, segs=6)
    head_objs.append(make_mesh_obj('Shaman_Fangs', bm_t, mats['tooth'], col))

    # Worn bone mask resting over brow/upper face + leather tie cord
    bm_mask = bmesh.new()
    add_box(bm_mask, (0.0, -0.272, 1.075), (0.24, 0.055, 0.13), rot=(-0.22, 0.0, 0.0))
    # Cheek bone plates framing the eyes
    for s in (-1, 1):
        add_box(bm_mask, (s * 0.125, -0.255, 1.01), (0.055, 0.045, 0.11), rot=(0.0, 0.0, s * -0.28))
    # Small carved horns on mask
    for s in (-1, 1):
        add_cylinder(bm_mask, (s * 0.10, -0.26, 1.12), (s * 0.18, -0.20, 1.24), 0.022, 0.006, segs=6)
    head_objs.append(make_mesh_obj('Shaman_BoneMask', bm_mask, mats['bone'], col))

    bm_cord = bmesh.new()
    steps = 14
    for i in range(steps):
        a0 = 2.0 * math.pi * i / steps
        a1 = 2.0 * math.pi * ((i + 1) % steps) / steps
        p0 = Vector((0.168 * math.sin(a0), -0.12 - 0.175 * math.cos(a0), 1.055))
        p1 = Vector((0.168 * math.sin(a1), -0.12 - 0.175 * math.cos(a1), 1.055))
        add_cylinder(bm_cord, p0, p1, 0.015, 0.015, segs=6)
    head_objs.append(make_mesh_obj('Shaman_MaskCord', bm_cord, mats['rope'], col))

    # Feathers tucked into the top of the bone mask
    bm_fp = bmesh.new()
    bm_ft = bmesh.new()
    feather_specs = [
        (bm_fp, (-0.06, -0.22, 1.13), (-0.14, -0.14, 1.36)),
        (bm_ft, ( 0.00, -0.23, 1.14), ( 0.01, -0.15, 1.40)),
        (bm_fp, ( 0.06, -0.22, 1.13), ( 0.15, -0.14, 1.34)),
    ]
    for target_bm, p0, p1 in feather_specs:
        add_cylinder(target_bm, p0, p1, 0.018, 0.004, segs=6)
        mid = (Vector(p0) + Vector(p1)) * 0.55
        add_sphere(target_bm, mid, (0.032, 0.012, 0.095), rot=(-0.28, 0, 0), segs=8, rings=6)
    head_objs.append(make_mesh_obj('Shaman_FeathersPurple', bm_fp, mats['feather_purple'], col))
    head_objs.append(make_mesh_obj('Shaman_FeathersTeal', bm_ft, mats['feather_teal'], col))

    return head_objs


def build_shaman_garments_and_belt(col, mats):
    """
    - Tattered dark-brown tribal robe tied with leather rope
    - Animal skull & bone ornament on left shoulder (+X)
    - Waist packed with glowing potion vials, small mushrooms, bone charms, and herbs
    - Cloth wraps around forearms and shins
    """
    chest_objs = []
    pelvis_objs = []
    arm_r_objs = []
    arm_l_objs = []
    leg_r_objs = []
    leg_l_objs = []

    # 1. Tattered dark-brown tribal robe (upper tunic + ragged lower skirt)
    bm_tunic = bmesh.new()
    add_cylinder(bm_tunic, (0.0, 0.00, 0.48), (0.0, -0.02, 0.78), 0.138, 0.162, segs=12)
    chest_objs.append(make_mesh_obj('Shaman_RobeUpper', bm_tunic, mats['robe'], col))

    bm_skirt = bmesh.new()
    add_cylinder(bm_skirt, (0.0, 0.01, 0.20), (0.0, 0.01, 0.49), 0.210, 0.142, segs=12)
    pelvis_objs.append(make_mesh_obj('Shaman_RobeLower', bm_skirt, mats['robe'], col))

    # 2. Animal skull pauldron on left shoulder (+X)
    bm_skull = bmesh.new()
    add_sphere(bm_skull, (0.18, -0.02, 0.80), (0.085, 0.105, 0.072), rot=(0.18, 0.26, -0.20), segs=10, rings=7)
    add_cylinder(bm_skull, (0.20, -0.09, 0.78), (0.22, -0.17, 0.74), 0.042, 0.024, segs=8)
    for s_h in (-1, 1):
        add_cylinder(bm_skull, (0.18 + s_h * 0.04, 0.02, 0.84), (0.20 + s_h * 0.10, 0.08, 0.94), 0.018, 0.005, segs=6)
    chest_objs.append(make_mesh_obj('Shaman_ShoulderSkull', bm_skull, mats['bone'], col))

    # 3. Leather rope belt + hanging potions, mushrooms, herbs, bones
    bm_belt = bmesh.new()
    steps = 16
    for i in range(steps):
        a0 = 2.0 * math.pi * i / steps
        a1 = 2.0 * math.pi * ((i + 1) % steps) / steps
        p0 = Vector((0.155 * math.sin(a0), 0.01 - 0.140 * math.cos(a0), 0.48))
        p1 = Vector((0.155 * math.sin(a1), 0.01 - 0.140 * math.cos(a1), 0.48))
        add_cylinder(bm_belt, p0, p1, 0.020, 0.020, segs=6)
    pelvis_objs.append(make_mesh_obj('Shaman_RopeBelt', bm_belt, mats['rope'], col))

    # Hanging glowing potions on belt
    bm_pg = bmesh.new()
    add_sphere(bm_pg, (-0.155, -0.07, 0.40), (0.036, 0.036, 0.046), segs=8, rings=6)
    add_sphere(bm_pg, ( 0.085, -0.145, 0.39), (0.032, 0.032, 0.042), segs=8, rings=6)
    pelvis_objs.append(make_mesh_obj('Shaman_BeltPotionsGreen', bm_pg, mats['potion_green'], col))

    bm_pp = bmesh.new()
    add_sphere(bm_pp, ( 0.155, -0.05, 0.40), (0.034, 0.034, 0.044), segs=8, rings=6)
    pelvis_objs.append(make_mesh_obj('Shaman_BeltPotionsPurple', bm_pp, mats['potion_purple'], col))

    # Herb bundle & bone charm on belt
    bm_herb = bmesh.new()
    add_cylinder(bm_herb, (-0.07, -0.145, 0.47), (-0.09, -0.165, 0.34), 0.024, 0.040, segs=7)
    pelvis_objs.append(make_mesh_obj('Shaman_BeltHerbs', bm_herb, mats['herb'], col))

    bm_bb = bmesh.new()
    add_cylinder(bm_bb, (0.00, -0.15, 0.47), (0.00, -0.165, 0.36), 0.014, 0.012, segs=6)
    add_sphere(bm_bb, (0.00, -0.165, 0.36), (0.022, 0.018, 0.018), segs=6, rings=5)
    pelvis_objs.append(make_mesh_obj('Shaman_BeltBone', bm_bb, mats['bone'], col))

    # 4. Cloth wraps on forearms & shins
    for s, lst, tag in ((-1, arm_r_objs, 'R'), (1, arm_l_objs, 'L')):
        bm_w = bmesh.new()
        p0 = Vector((s * 0.24, -0.11, 0.60))
        p1 = Vector((s * 0.21, -0.19, 0.57))
        add_cylinder(bm_w, p0, p1, 0.040, 0.036, segs=8)
        lst.append(make_mesh_obj(f'Shaman_ArmWrap_{tag}', bm_w, mats['wrap'], col))

    for s, lst, tag in ((-1, leg_r_objs, 'R'), (1, leg_l_objs, 'L')):
        bm_w = bmesh.new()
        add_cylinder(bm_w, (s * 0.095, -0.02, 0.19), (s * 0.092, 0.005, 0.075), 0.042, 0.036, segs=8)
        lst.append(make_mesh_obj(f'Shaman_LegWrap_{tag}', bm_w, mats['wrap'], col))

    return chest_objs, pelvis_objs, arm_r_objs, arm_l_objs, leg_r_objs, leg_l_objs


def build_witch_staff(col, mats):
    """
    Independent tribal shaman staff held squarely in right hand (-0.24, -0.20, 0.56):
    - Gnarled curved deadwood shaft
    - Giant glowing purple/green toxic mushroom cap at the top
    - Bone, feather, and leather rope bindings under the mushroom
    - 2 hanging glowing potion vials on the shaft
    - Glowing green rune stone embedded at the bottom tip
    """
    grip = Vector((-0.24, -0.20, 0.56))

    # Gnarled curved deadwood segments
    pts = [
        grip + Vector(( 0.00,  0.00, -0.50)),
        grip + Vector((-0.01, -0.01, -0.18)),
        grip + Vector(( 0.00,  0.00,  0.14)),
        grip + Vector((-0.03, -0.02,  0.44)),
        grip + Vector(( 0.02, -0.04,  0.70)),
        grip + Vector(( 0.00, -0.02,  0.86)),
    ]
    bm_wood = bmesh.new()
    for i in range(len(pts) - 1):
        r0 = 0.022 + 0.004 * (i / len(pts))
        r1 = 0.022 + 0.004 * ((i + 1) / len(pts))
        add_cylinder(bm_wood, pts[i], pts[i + 1], r0, r1, segs=8)
    # Side deadwood branch hook holding potions
    hook_p = pts[3] + Vector((-0.11, -0.02, 0.06))
    add_cylinder(bm_wood, pts[3], hook_p, 0.016, 0.010, segs=6)
    staff_wood = make_mesh_obj('Goblin_Shaman_Staff_Wood', bm_wood, mats['wood'], col)

    # Giant glowing toxic mushroom at top
    top = pts[-1]
    bm_cap = bmesh.new()
    add_sphere(bm_cap, top + Vector((0, 0, 0.11)), (0.165, 0.165, 0.095), segs=14, rings=8)
    staff_mush = make_mesh_obj('Goblin_Shaman_Staff_Mushroom', bm_cap, mats['mushroom_glow'], col)

    # Glowing green spots on mushroom cap + bottom glowing green stone
    bm_glow = bmesh.new()
    for ang, r_s, z_s in [(0.0, 0.11, 0.15), (1.3, 0.12, 0.13), (2.6, 0.10, 0.16), (4.1, 0.12, 0.13), (5.3, 0.09, 0.17)]:
        add_sphere(bm_glow, top + Vector((math.cos(ang) * r_s, math.sin(ang) * r_s, z_s)), (0.028, 0.028, 0.018), segs=6, rings=5)
    # Glowing green stone at staff bottom
    add_sphere(bm_glow, pts[0] + Vector((0, 0, -0.04)), (0.036, 0.036, 0.052), segs=8, rings=6)
    staff_glow = make_mesh_obj('Goblin_Shaman_Staff_GlowDetails', bm_glow, mats['mushroom_spots'], col)

    # Rope bindings + bone cross-charm + feathers under mushroom
    bm_rope = bmesh.new()
    add_cylinder(bm_rope, pts[-1] - Vector((0, 0, 0.07)), pts[-1] + Vector((0, 0, 0.02)), 0.034, 0.036, segs=8)
    add_cylinder(bm_rope, grip - Vector((0, 0, 0.08)), grip + Vector((0, 0, 0.08)), 0.030, 0.030, segs=8)
    # Strings suspending the 2 potion vials
    add_cylinder(bm_rope, hook_p, hook_p - Vector((0, 0, 0.09)), 0.006, 0.006, segs=5)
    add_cylinder(bm_rope, pts[4], pts[4] + Vector((0.08, 0, -0.08)), 0.006, 0.006, segs=5)
    staff_rope = make_mesh_obj('Goblin_Shaman_Staff_Rope', bm_rope, mats['rope'], col)

    bm_bone = bmesh.new()
    add_cylinder(bm_bone, pts[-1] + Vector((-0.09, 0, -0.03)), pts[-1] + Vector((0.09, 0, -0.03)), 0.014, 0.014, segs=6)
    staff_bone = make_mesh_obj('Goblin_Shaman_Staff_Bone', bm_bone, mats['bone'], col)

    bm_vials_g = bmesh.new()
    add_sphere(bm_vials_g, hook_p - Vector((0, 0, 0.12)), (0.034, 0.034, 0.044), segs=8, rings=6)
    staff_vg = make_mesh_obj('Goblin_Shaman_Staff_VialGreen', bm_vials_g, mats['potion_green'], col)

    bm_vials_p = bmesh.new()
    add_sphere(bm_vials_p, pts[4] + Vector((0.08, 0, -0.11)), (0.030, 0.030, 0.040), segs=8, rings=6)
    staff_vp = make_mesh_obj('Goblin_Shaman_Staff_VialPurple', bm_vials_p, mats['potion_purple'], col)

    return [staff_wood, staff_mush, staff_glow, staff_rope, staff_bone, staff_vg, staff_vp]


def bake_body_atlas(body_mesh):
    bpy.context.view_layer.objects.active = body_mesh
    body_mesh.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')
    body_mesh.select_set(False)

    img_path = os.path.join(OUT_DIR, 'goblin_shaman_skin.png')
    img = bpy.data.images.new('Shaman_Skin_Atlas', width=512, height=512)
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


def build_rig_and_bind(body, head_objs, garment_groups, staff_objs, col):
    arm_data = bpy.data.armatures.new('GoblinShaman_Armature')
    arm_obj = bpy.data.objects.new('GoblinShaman_Rig', arm_data)
    link_obj(arm_obj, col)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones
    grip = Vector((-0.24, -0.20, 0.56))
    bones_def = [
        ('Root',       None,        (0.0,  0.00, 0.00), (0.0,  0.00, 0.16)),
        ('Pelvis',     'Root',      (0.0,  0.02, 0.44), (0.0,  0.00, 0.56)),
        ('Spine',      'Pelvis',    (0.0,  0.00, 0.56), (0.0, -0.02, 0.68)),
        ('Chest',      'Spine',     (0.0, -0.02, 0.68), (0.0, -0.02, 0.80)),
        ('Neck',       'Chest',     (0.0, -0.02, 0.80), (0.0, -0.10, 0.88)),
        ('Head',       'Neck',      (0.0, -0.10, 0.88), (0.0, -0.12, 1.12)),
        # Right arm (-X) + Staff bone
        ('UpperArm_R', 'Chest',     (-0.15, -0.02, 0.76), (-0.24, -0.06, 0.62)),
        ('Forearm_R',  'UpperArm_R',(-0.24, -0.06, 0.62), tuple(grip)),
        ('Hand_R',     'Forearm_R', tuple(grip),          (-0.24, -0.26, 0.56)),
        ('Staff_R',    'Hand_R',    tuple(grip),          tuple(grip + Vector((0, -0.02, 0.96)))),
        # Left arm (+X)
        ('UpperArm_L', 'Chest',     ( 0.15, -0.02, 0.76), ( 0.23, -0.08, 0.61)),
        ('Forearm_L',  'UpperArm_L',( 0.23, -0.08, 0.61), ( 0.19, -0.21, 0.58)),
        ('Hand_L',     'Forearm_L', ( 0.19, -0.21, 0.58), ( 0.18, -0.27, 0.58)),
        # Right leg (-X)
        ('Thigh_R',    'Pelvis',    (-0.088,  0.02, 0.41), (-0.098, -0.05, 0.22)),
        ('Shin_R',     'Thigh_R',   (-0.098, -0.05, 0.22), (-0.092,  0.01, 0.06)),
        ('Foot_R',     'Shin_R',    (-0.092,  0.01, 0.06), (-0.092, -0.10, 0.02)),
        # Left leg (+X)
        ('Thigh_L',    'Pelvis',    ( 0.088,  0.02, 0.41), ( 0.098, -0.05, 0.22)),
        ('Shin_L',     'Thigh_L',   ( 0.098, -0.05, 0.22), ( 0.092,  0.01, 0.06)),
        ('Foot_L',     'Shin_L',    ( 0.092,  0.01, 0.06), ( 0.092, -0.10, 0.02)),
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

    chest_objs, pelvis_objs, arm_r_objs, arm_l_objs, leg_r_objs, leg_l_objs = garment_groups
    bind_rigid(head_objs, 'Head')
    bind_rigid(chest_objs, 'Chest')
    bind_rigid(pelvis_objs, 'Pelvis')
    bind_rigid(arm_r_objs, 'Forearm_R')
    bind_rigid(arm_l_objs, 'Forearm_L')
    bind_rigid(leg_r_objs, 'Shin_R')
    bind_rigid(leg_l_objs, 'Shin_L')
    bind_rigid(staff_objs, 'Staff_R')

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

    # 1. Idle (1..48): Hunched witch-doctor stance, gentle breathing & staff sway
    act = new_act('Idle')
    for f, br, sw in [(1, 0.0, 0.0), (12, 1.0, 4.0), (24, 0.2, 0.0), (36, 0.9, -4.0), (48, 0.0, 0.0)]:
        reset_pose(arm_obj)
        set_world_loc(pb['Pelvis'], 0, 0, br * 0.012 - 0.01)
        set_world_rot(pb['Spine'], 8 - br * 2.5, sw * 0.4, 0)
        set_world_rot(pb['Chest'], 6 - br * 2.0, sw * 0.4, 0)
        set_world_rot(pb['Head'], -10, 0, sw * 1.4)
        set_world_rot(pb['UpperArm_R'], -6 + br * 3, -4, 0)
        set_world_rot(pb['Staff_R'], sw * 0.8, 0, 0)
        set_world_rot(pb['UpperArm_L'], 8 + br * 3, 6, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 48)

    # 2. Walk (1..28): Quick hunched shuffling steps, stable center of gravity
    act = new_act('Walk')
    for f, ph in [(1, 0.0), (8, 0.25), (15, 0.5), (22, 0.75), (28, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.020, 0, abs(s) * 0.024 - 0.015)
        set_world_rot(pb['Pelvis'], 8, s * 3.0, -s * 4.5)
        set_world_rot(pb['Spine'], 10, -s * 2.5, s * 4.5)
        set_world_rot(pb['Head'], -14, 0, 0)
        set_world_rot(pb['Thigh_R'],  s * 22.0, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 26.0, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 22.0, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 26.0, 0, 0)
        set_world_rot(pb['UpperArm_R'], -s * 10.0, -4, 0)
        set_world_rot(pb['UpperArm_L'],  s * 16.0,  6, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 28)

    # 3. Run (1..18): Urgent forward-hunched scurry, staff tilted back
    act = new_act('Run')
    for f, ph in [(1, 0.0), (5, 0.25), (10, 0.5), (14, 0.75), (18, 1.0)]:
        reset_pose(arm_obj)
        s = math.sin(ph * 2.0 * math.pi)
        set_world_loc(pb['Pelvis'], s * 0.025, -0.03, abs(s) * 0.042 - 0.035)
        set_world_rot(pb['Pelvis'], 22, s * 4.0, -s * 6.0)
        set_world_rot(pb['Spine'], 16, -s * 3.0, s * 6.0)
        set_world_rot(pb['Head'], -28, 0, 0)
        set_world_rot(pb['Thigh_R'],  s * 36.0 + 6, 0, 0)
        set_world_rot(pb['Shin_R'],  -max(0.0, -s) * 42.0 - 6, 0, 0)
        set_world_rot(pb['Thigh_L'], -s * 36.0 + 6, 0, 0)
        set_world_rot(pb['Shin_L'],  -max(0.0,  s) * 42.0 - 6, 0, 0)
        set_world_rot(pb['UpperArm_R'], 22 - s * 8, -8, 0)
        set_world_rot(pb['Staff_R'], -32, 0, 0)
        set_world_rot(pb['UpperArm_L'], s * 28.0 + 10, 8, 0)
        key_all(arm_obj, f)
    push_action_to_nla(arm_obj, act, 1, 18)

    # 4. Attack (1..30): Raise glowing mushroom staff & cast forward toxic spore bolt
    act = new_act('Attack')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 10: Raise staff back to charge
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.04, 0.02)
    set_world_rot(pb['Spine'], -8, 0, -14)
    set_world_rot(pb['Chest'], -8, 0, -14)
    set_world_rot(pb['Head'], 8, 0, 20)
    set_world_rot(pb['UpperArm_R'], -74, -10, 0)
    set_world_rot(pb['Forearm_R'], -16, 0, 0)
    set_world_rot(pb['UpperArm_L'], -24, 14, 0)
    key_all(arm_obj, 10)
    # Frame 18: Thrust staff forward to launch toxic mushroom bolt
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, -0.07, -0.03)
    set_world_rot(pb['Spine'], 16, 0, 14)
    set_world_rot(pb['Chest'], 14, 0, 14)
    set_world_rot(pb['Head'], -18, 0, -20)
    set_world_rot(pb['UpperArm_R'], -46, 6, 12)
    set_world_rot(pb['Staff_R'], 42, 0, 0)
    set_world_rot(pb['UpperArm_L'], 22, 16, 0)
    key_all(arm_obj, 18)
    reset_pose(arm_obj)
    key_all(arm_obj, 30)
    push_action_to_nla(arm_obj, act, 1, 30)

    # 5. Heal (1..36): Raise staff high with both hands, lean back slightly, radiate green heal wave
    act = new_act('Heal')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 14..24: Chanting pose with both arms raised high
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.02, 0.03)
    set_world_rot(pb['Spine'], -14, 0, 0)
    set_world_rot(pb['Chest'], -14, 0, 0)
    set_world_rot(pb['Head'], -24, 0, 0)
    set_world_rot(pb['UpperArm_R'], -112, -16, 0)
    set_world_rot(pb['Forearm_R'], -18, 0, 0)
    set_world_rot(pb['Staff_R'], 48, 0, 0)
    set_world_rot(pb['UpperArm_L'], -108,  18, 0)
    set_world_rot(pb['Forearm_L'], -16, 0, 0)
    key_all(arm_obj, 14)
    key_all(arm_obj, 24)
    reset_pose(arm_obj)
    key_all(arm_obj, 36)
    push_action_to_nla(arm_obj, act, 1, 36)

    # 6. Buff (1..34): Lift staff high then slam butt-stone onto ground to release tribal blessing ring
    act = new_act('Buff')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    # Frame 11: Lift staff up
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.0, 0.04)
    set_world_rot(pb['Spine'], -10, 0, 0)
    set_world_rot(pb['UpperArm_R'], -84, -8, 0)
    set_world_rot(pb['Staff_R'], 30, 0, 0)
    set_world_rot(pb['UpperArm_L'], -34, 14, 0)
    key_all(arm_obj, 11)
    # Frame 18: Slam staff down into ground
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, -0.04, -0.09)
    set_world_rot(pb['Spine'], 20, 0, 0)
    set_world_rot(pb['Chest'], 16, 0, 0)
    set_world_rot(pb['Head'], -18, 0, 0)
    set_world_rot(pb['UpperArm_R'], 24, -6, 0)
    set_world_rot(pb['Staff_R'], -10, 0, 0)
    set_world_rot(pb['UpperArm_L'], 18, 18, 0)
    set_world_rot(pb['Thigh_R'], 20, 0, 0)
    set_world_rot(pb['Shin_R'], -22, 0, 0)
    set_world_rot(pb['Thigh_L'], 20, 0, 0)
    set_world_rot(pb['Shin_L'], -22, 0, 0)
    key_all(arm_obj, 18)
    key_all(arm_obj, 24)
    reset_pose(arm_obj)
    key_all(arm_obj, 34)
    push_action_to_nla(arm_obj, act, 1, 34)

    # 7. Hit (1..20): Recoil backward, keep balance
    act = new_act('Hit')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.0, 0.07, -0.03)
    set_world_rot(pb['Spine'], -16, 6, -6)
    set_world_rot(pb['Chest'], -14, 6, -6)
    set_world_rot(pb['Head'], -20, 8, 8)
    set_world_rot(pb['UpperArm_R'], 16, -14, 0)
    set_world_rot(pb['UpperArm_L'], 16,  14, 0)
    key_all(arm_obj, 7)
    reset_pose(arm_obj)
    key_all(arm_obj, 20)
    push_action_to_nla(arm_obj, act, 1, 20)

    # 8. Death (1..38): Topple backward-sideways, staff releases onto ground
    act = new_act('Death')
    reset_pose(arm_obj)
    key_all(arm_obj, 1)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.05, 0.12, -0.08)
    set_world_rot(pb['Pelvis'], -24, 14, 8)
    set_world_rot(pb['Spine'], -14, 8, 0)
    set_world_rot(pb['Head'], -20, 10, 0)
    set_world_rot(pb['UpperArm_R'], -20, -24, 0)
    set_world_rot(pb['UpperArm_L'], -16,  24, 0)
    key_all(arm_obj, 14)
    reset_pose(arm_obj)
    set_world_loc(pb['Pelvis'], 0.10, 0.28, -0.36)
    set_world_rot(pb['Pelvis'], -82, 16, 12)
    set_world_rot(pb['Spine'], -6, 6, 0)
    set_world_rot(pb['Head'], 10, 10, 0)
    set_world_rot(pb['UpperArm_R'], 26, -30, 0)
    set_world_rot(pb['UpperArm_L'], 30,  34, 0)
    set_world_loc(pb['Staff_R'], -0.18, -0.10, -0.10)
    set_world_rot(pb['Staff_R'], 58, 22, -32)
    key_all(arm_obj, 28)
    key_all(arm_obj, 38)
    push_action_to_nla(arm_obj, act, 1, 38)

    arm_obj.animation_data.action = None


def render_showcase(arm_obj):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 22
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.image_settings.file_format = 'PNG'

    world = bpy.data.worlds.new('Shaman_World')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.11, 0.13, 0.16, 1.0)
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

    add_area('Key',  ( 2.4, -2.8, 2.8), (52, 0,  42), 340, 2.0, (1.0, 0.95, 0.88))
    add_area('Fill', (-2.6, -2.0, 1.8), (70, 0, -55), 150, 2.4, (0.74, 0.86, 1.0))
    add_area('Rim',  ( 0.0,  2.8, 2.4), (125, 0,  0), 260, 1.6, (1.0, 0.90, 0.86))

    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = 45
    cam = bpy.data.objects.new('Cam', cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    temp.append(cam)

    for t in arm_obj.animation_data.nla_tracks:
        t.mute = True

    target = Vector((0.0, -0.06, 0.68))
    views = {
        'front': Vector(( 0.0, -2.8, 0.78)),
        'side':  Vector((-2.8, -0.06, 0.78)),
        'back':  Vector(( 0.0,  2.8, 0.82)),
        '45':    Vector(( 1.9, -2.3, 0.92)),
    }
    shots = [
        ('Idle',   1,  'front', 'shaman_front.png'),
        ('Idle',   1,  'side',  'shaman_side.png'),
        ('Idle',   1,  'back',  'shaman_back.png'),
        ('Idle',   1,  '45',    'shaman_45.png'),
        ('Attack', 18, '45',    'shaman_attack.png'),
        ('Heal',   18, '45',    'shaman_heal.png'),
        ('Buff',   18, '45',    'shaman_buff.png'),
        ('Death',  28, '45',    'shaman_death.png'),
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
    col = ensure_collection('Goblin_Shaman')
    mats = create_materials()

    body = build_shaman_body(col, mats)
    head_objs = build_face_and_bone_mask(col, mats)
    garment_groups = build_shaman_garments_and_belt(col, mats)
    staff_objs = build_witch_staff(col, mats)

    bake_body_atlas(body)
    arm_obj = build_rig_and_bind(body, head_objs, garment_groups, staff_objs, col)
    create_animations(arm_obj)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, 'goblin_shaman.blend'))

    for p in (
        os.path.join(OUT_DIR, 'goblin_shaman.glb'),
        os.path.join(MODELS_DIR, 'goblin_shaman.glb'),
        os.path.join(RES_MODELS_DIR, 'goblin_shaman.glb'),
    ):
        bpy.ops.export_scene.gltf(
            filepath=p, export_format='GLB', use_selection=False,
            export_yup=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS',
            export_materials='EXPORT', export_texcoords=True, export_normals=True,
        )

    bpy.ops.export_scene.fbx(
        filepath=os.path.join(OUT_DIR, 'goblin_shaman.fbx'),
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
    print(f'SHAMAN_STATS: tris={total_tris}, bones={len(arm_obj.data.bones)}, mats={len(bpy.data.materials)}, Z=[{min_z:.3f}, {max_z:.3f}], actions={[a.name for a in bpy.data.actions]}')


if __name__ == '__main__':
    main()
