import bpy
import math
import os
from mathutils import Vector

OUT_DIR = '/Users/mac/Documents/code/game3/assets/models/goblin_v2'
MODELS_DIR = '/Users/mac/Documents/code/game3/assets/models'

def optimize_and_export():
    blend_path = os.path.join(OUT_DIR, 'goblin_warrior_v2.blend')
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    # 1. Slightly decimate Goblin_Body so total scene is safely under 7,500 tris
    body = bpy.data.objects.get('Goblin_Body')
    if body:
        dec = body.modifiers.new('FinalDecimate', 'DECIMATE')
        dec.decimate_type = 'COLLAPSE'
        dec.ratio = 0.65
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.modifier_apply(modifier=dec.name)

    # Save updated source .blend with studio lighting
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    # 2. Render 4 clean eye-level hero showcase angles (Front, 3/4, Side, Back)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.image_settings.file_format = 'PNG'

    cam = bpy.data.objects.get('HeroCam')
    target = Vector((0.0, 0.0, 0.62))
    views = [
        ('render_front.png', Vector((0.0, -2.55, 0.72))),
        ('render_34.png',    Vector((1.35, -2.20, 0.78))),
        ('render_side.png',  Vector((-2.55, 0.0, 0.72))),
        ('render_back.png',  Vector((0.0, 2.55, 0.75))),
    ]
    rendered = []
    for fname, loc in views:
        cam.location = loc
        cam.rotation_euler = (target - loc).to_track_quat('-Z', 'Y').to_euler()
        out_png = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_png
        bpy.ops.render.render(write_still=True)
        rendered.append(out_png)

    # 3. Prepare clean game-ready export (remove studio lights/camera, join into Character + Weapon)
    studio_col = bpy.data.collections.get('Studio_Setup')
    if studio_col:
        for obj in list(studio_col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(studio_col)

    hero_col = bpy.data.collections.get('Goblin_Hero')
    char_objs = []
    weap_objs = []
    for obj in list(hero_col.objects):
        if obj.type == 'MESH':
            if obj.name.startswith('Weapon_'):
                weap_objs.append(obj)
            else:
                char_objs.append(obj)

    def join_group(objs, new_name):
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs:
            # Bake parent transform if any
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        res = bpy.context.active_object
        res.name = new_name
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        return res

    char_mesh = join_group(char_objs, 'Goblin_Character')
    weap_mesh = join_group(weap_objs, 'Goblin_Weapon_Cleaver')

    # Remove empty weapon root if still present
    wroot = bpy.data.objects.get('Weapon_Cleaver_Root')
    if wroot:
        bpy.data.objects.remove(wroot, do_unlink=True)

    # Ensure ground pivot at Z=0
    min_z = min((char_mesh.matrix_world @ v.co).z for v in char_mesh.data.vertices)
    if abs(min_z) > 1e-4:
        char_mesh.location.z -= min_z
        weap_mesh.location.z -= min_z
        bpy.ops.object.select_all(action='DESELECT')
        char_mesh.select_set(True)
        weap_mesh.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Generate clean Smart UV for baking 512x512 BaseColor texture atlas
    bpy.ops.object.select_all(action='DESELECT')
    char_mesh.select_set(True)
    bpy.context.view_layer.objects.active = char_mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
    bpy.ops.object.mode_set(mode='OBJECT')

    # Bake 512x512 stylized BaseColor texture for Cocos Creator
    tex_path = os.path.join(OUT_DIR, 'goblin_basecolor_512.png')
    img = bpy.data.images.new('goblin_basecolor_512', width=512, height=512, alpha=False)
    for mat in char_mesh.data.materials:
        if mat and mat.use_nodes:
            nt = mat.node_tree
            tex_node = nt.nodes.new('ShaderNodeTexImage')
            tex_node.image = img
            tex_node.select = True
            nt.nodes.active = tex_node

    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type='DIFFUSE')
    img.filepath_raw = tex_path
    img.file_format = 'PNG'
    img.save()

    # Replace character materials with 1 single optimized PBR material using the baked 512x512 texture
    atlas_mat = bpy.data.materials.new('M_Goblin_Atlas')
    atlas_mat.use_nodes = True
    nt = atlas_mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex_node = nt.nodes.new('ShaderNodeTexImage')
    tex_node.image = img
    nt.links.new(tex_node.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.55
    char_mesh.data.materials.clear()
    char_mesh.data.materials.append(atlas_mat)

    # Export GLB (Y-up, metre units, Cocos Creator & WeChat minigame ready)
    glb_v2 = os.path.join(OUT_DIR, 'goblin_warrior_v2.glb')
    glb_main = os.path.join(MODELS_DIR, 'goblin_melee.glb')
    fbx_v2 = os.path.join(OUT_DIR, 'goblin_warrior_v2.fbx')

    bpy.ops.export_scene.gltf(
        filepath=glb_v2,
        export_format='GLB',
        use_selection=False,
        export_yup=True,
        export_apply=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    bpy.ops.export_scene.gltf(
        filepath=glb_main,
        export_format='GLB',
        use_selection=False,
        export_yup=True,
        export_apply=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    bpy.ops.export_scene.fbx(
        filepath=fbx_v2,
        use_selection=False,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        path_mode='COPY',
        embed_textures=True,
    )

    # Final triangle count
    depsgraph = bpy.context.evaluated_depsgraph_get()
    counts = {}
    total_tris = 0
    for o in (char_mesh, weap_mesh):
        ev = o.evaluated_get(depsgraph)
        m = ev.to_mesh()
        m.calc_loop_triangles()
        t = len(m.loop_triangles)
        counts[o.name] = t
        total_tris += t
        ev.to_mesh_clear()

    return {
        'total_triangles': total_tris,
        'per_mesh': counts,
        'glb_v2': glb_v2,
        'glb_main': glb_main,
        'fbx_v2': fbx_v2,
        'texture': tex_path,
        'renders': rendered,
    }

if __name__ == '__main__':
    print(optimize_and_export())
