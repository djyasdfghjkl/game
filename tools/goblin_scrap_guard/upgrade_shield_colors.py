import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Euler

sys.path.insert(0, '/Users/mac/Documents/code/game3/tools/goblin_scrap_guard')
import build_scrap_guard as bsg

OUT_DIR = bsg.OUT_DIR
MODELS_DIR = bsg.MODELS_DIR
RES_MODELS_DIR = bsg.RES_MODELS_DIR

def make_simple_pbr(name, color, roughness=0.55, metallic=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = color
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

def build_colorful_scrap_shield(col):
    """Rebuild ScrapGuard_Shield with rich Clash-Royale-style tribal colors, brass trim, and crisp contrast."""
    m_wood_warm  = make_simple_pbr('M_SH_WoodWarm',   (0.46, 0.25, 0.10, 1.0), 0.65, 0.0)
    m_wood_dark  = make_simple_pbr('M_SH_WoodDark',   (0.24, 0.13, 0.06, 1.0), 0.70, 0.0)
    m_paint_red  = make_simple_pbr('M_SH_TribalRed',  (0.76, 0.14, 0.10, 1.0), 0.58, 0.0)
    m_paint_yel  = make_simple_pbr('M_SH_TribalYel',  (0.92, 0.66, 0.12, 1.0), 0.55, 0.0)
    m_paint_teal = make_simple_pbr('M_SH_TribalTeal', (0.14, 0.46, 0.44, 1.0), 0.58, 0.0)
    m_brass      = make_simple_pbr('M_SH_Brass',      (0.88, 0.62, 0.18, 1.0), 0.28, 0.88)
    m_rust_pot   = make_simple_pbr('M_SH_RustPot',    (0.32, 0.35, 0.40, 1.0), 0.42, 0.82)
    m_rust_patch = make_simple_pbr('M_SH_RustOrange', (0.58, 0.24, 0.08, 1.0), 0.52, 0.65)
    m_bone       = make_simple_pbr('M_SH_SkullBone',  (0.95, 0.90, 0.76, 1.0), 0.42, 0.0)
    m_eye_glow   = make_simple_pbr('M_SH_SkullEye',   (0.08, 0.04, 0.04, 1.0), 0.30, 0.0)
    m_leather    = make_simple_pbr('M_SH_Leather',    (0.30, 0.15, 0.07, 1.0), 0.62, 0.0)

    parts = []
    cy = -0.44
    cz = 0.46

    # 5 uneven planks with rich alternating wood + tribal painted accents
    plank_specs = [
        (-0.28, cz - 0.03, 0.15, 0.048, 0.72, (0.02, 0.06, 0.08), -1, m_paint_red),
        (-0.14, cz + 0.04, 0.16, 0.052, 0.84, (-0.01, -0.02, 0.03), 0, m_wood_warm),
        ( 0.01, cz + 0.06, 0.17, 0.054, 0.88, (0.01, 0.02, 0.00), 1, m_wood_dark),
        ( 0.16, cz + 0.01, 0.16, 0.050, 0.80, (-0.02, -0.04, -0.04), 0, m_wood_warm),
        ( 0.29, cz - 0.06, 0.14, 0.046, 0.66, (0.03, -0.08, -0.09), 1, m_paint_teal),
    ]
    for idx, (px, pz, pw, pt, ph, prot, notch, mat) in enumerate(plank_specs):
        parts.append(bsg.add_plank(f'SH_Plank_{idx}', (px, cy + abs(px)*0.12, pz), pw, pt, ph, prot, notch, 0.018, col, mat))

    # Bold yellow tribal war-paint chevrons / stripes across top & bottom
    parts.append(bsg.add_plank('SH_Stripe_Top', (-0.02, cy - 0.026, cz + 0.31), 0.46, 0.014, 0.075, (0.0, 0.06, 0.0), 0, 0.008, col, m_paint_yel))
    parts.append(bsg.add_plank('SH_Stripe_Bot', (-0.04, cy - 0.026, cz - 0.26), 0.42, 0.014, 0.065, (0.0, -0.05, 0.0), 0, 0.008, col, m_paint_red))

    # Heavy horizontal cross-beams on back + leather grip
    for zb in (cz - 0.20, cz + 0.18):
        parts.append(bsg.add_plank(f'SH_Beam_{zb:.2f}', (0.0, cy + 0.055, zb), 0.64, 0.035, 0.085, (0, 0, 0), 0, 0.0, col, m_leather))
    parts.append(bsg.add_tube('SH_Grip', [(0.12, cy + 0.05, cz - 0.12), (0.12, cy + 0.10, cz), (0.12, cy + 0.05, cz + 0.12)], [0.020, 0.022, 0.020], 8, col, m_leather))

    # Half Rusted Iron Pot Bottom with brass rim studs on lower-left (+X)
    pot = bsg.add_ellipsoid('SH_PotBottom', (0.14, cy - 0.035, cz - 0.12), (0.22, 0.065, 0.22), (0.08, -0.15, -0.1), 14, 8, col, m_rust_pot)
    bm = bmesh.new(); bm.from_mesh(pot.data)
    for v in bm.verts:
        if v.co.y > 0.0: v.co.y = 0.0
    bm.to_mesh(pot.data); bm.free()
    parts.append(pot)

    # Warm rust-orange iron patch on upper-right (-X)
    parts.append(bsg.add_plank('SH_Patch', (-0.18, cy - 0.032, cz + 0.20), 0.20, 0.022, 0.16, (0.04, 0.18, 0.06), 0, 0.008, col, m_rust_patch))

    # Bright forged brass rivets/studs for crisp commercial mobile-game pop!
    nail_pts = [(-0.24, cz+0.25), (-0.12, cz+0.25), (0.10, cz-0.02), (0.24, cz-0.08), (0.02, cz-0.24), (-0.22, cz-0.18), (0.14, cz+0.28), (-0.26, cz+0.02)]
    for idx, (nx, nz) in enumerate(nail_pts):
        parts.append(bsg.add_ellipsoid(f'SH_Nail_{idx}', (nx, cy - 0.048 + abs(nx)*0.10, nz), (0.019, 0.016, 0.019), seg=8, ring=6, col=col, mat=m_brass))

    # Crooked bright ivory tribal skull trophy nailed to upper-center!
    sk_c = Vector((-0.02, cy - 0.065, cz + 0.10))
    sk_rot = (math.radians(-6), math.radians(18), math.radians(-8))
    sk_m = Euler(sk_rot, 'XYZ').to_matrix()
    parts.append(bsg.add_ellipsoid('SH_Skull_Cranium', sk_c, (0.110, 0.078, 0.098), sk_rot, 12, 8, col, m_bone))
    parts.append(bsg.add_ellipsoid('SH_Skull_Jaw', sk_c + sk_m @ Vector((0, -0.01, -0.085)), (0.070, 0.056, 0.054), sk_rot, 10, 6, col, m_bone))
    for sx in (-0.042, 0.042):
        parts.append(bsg.add_ellipsoid(f'SH_Skull_Eye_{sx:.2f}', sk_c + sk_m @ Vector((sx, -0.064, 0.005)), (0.027, 0.020, 0.029), sk_rot, 8, 6, col, m_eye_glow))
    parts.append(bsg.add_ellipsoid('SH_Skull_Nose', sk_c + sk_m @ Vector((0, -0.070, -0.032)), (0.014, 0.016, 0.020), sk_rot, 6, 5, col, m_eye_glow))
    # Brass nail driven through skull forehead
    parts.append(bsg.add_ellipsoid('SH_Skull_Nail', sk_c + sk_m @ Vector((0, -0.074, 0.058)), (0.017, 0.024, 0.017), sk_rot, 6, 5, col, m_brass))

    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    shield = bpy.context.active_object
    shield.name = 'ScrapGuard_Shield'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return shield

def main():
    blend_path = os.path.join(OUT_DIR, 'goblin_scrap_guard.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm_obj = bpy.data.objects['ScrapGuard_Rig']
    col = bpy.data.collections.get('Goblin_ScrapGuard') or bpy.context.scene.collection

    # Replace old shield with colorful upgraded shield, bound to Shield_L
    old_sh = bpy.data.objects.get('ScrapGuard_Shield')
    if old_sh:
        bpy.data.objects.remove(old_sh, do_unlink=True)

    new_sh = build_colorful_scrap_shield(col)
    vg = new_sh.vertex_groups.new(name='Shield_L')
    vg.add([v.index for v in new_sh.data.vertices], 1.0, 'REPLACE')
    new_sh.parent = arm_obj
    new_sh.matrix_parent_inverse = arm_obj.matrix_world.inverted()
    new_sh.modifiers.new('Armature', 'ARMATURE').object = arm_obj

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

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

    # Render updated front & 45 preview
    bsg.render_showcase(arm_obj)
    print('SHIELD_COLOR_UPGRADE_DONE')

if __name__ == '__main__':
    main()
