"""Imports the realistic people (art/real_people, made by art/tools/build_real_people.py and build_people_outfits.py) as skeletal
meshes: /Game/Art/RealPeople.

    UnrealEditor-Cmd.exe NeonTorino.uproject -run=pythonscript -script=<this file>

One opaque and one cut-out master material (hair, lashes, glasses), one for the winter clothes, dyed by the game; three textures for body and head, three levels of detail.
"""
import glob
import hashlib
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', 'art', 'real_people'))
DEST = '/Game/Art/RealPeople'
TAG = 'NeonTorinoPeopleSha1'  # metadata on the meshes: SHA-1 of everything they are made of, this script included
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


# turns bright colours round the wheel (clothes of the children: custom primitive data 0, City/PersonMesh), leaves skin, hair and pale jeans
HUE = '''float hi = max(C.r, max(C.g, C.b)), lo = min(C.r, min(C.g, C.b)), d = max(hi - lo, 1e-5);
float h = hi == C.r ? (C.g - C.b) / d : hi == C.g ? 2 + (C.b - C.r) / d : 4 + (C.r - C.g) / d;
h = frac(h / 6 + 1);
float m = smoothstep(0.5, 0.65, d / max(hi, 1e-5)) * smoothstep(0.14, 0.2, h) * (1 - smoothstep(0.93, 0.97, h));
float3 t = saturate(abs(frac(h + Turn + float3(0, 0.6667, 0.3333)) * 6 - 3) - 1);
return lerp(C, lo + d * t, Turn > 0.01 ? m : 0);'''


def bring(path, folder, options=None):
    task = unreal.AssetImportTask()
    name = os.path.splitext(os.path.basename(path))[0]
    for k, v in dict(filename=path, destination_path=folder, destination_name=name, automated=True, replace_existing=True, save=False, options=options).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    return lib.load_asset(folder + '/' + name)


def texture(path):
    t = bring(path, DEST + '/Textures')
    kind = path.rsplit('_', 1)[1]
    normal, colour = 'Normal' in kind, 'Color' in kind
    t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP if normal else unreal.TextureCompressionSettings.TC_DEFAULT)
    t.set_editor_property('srgb', colour)
    t.set_editor_property('flip_green_channel', False)
    lib.save_loaded_asset(t, False)
    return t


def master(name, some, masked):
    """some: one texture per parameter, the defaults."""
    path = DEST + '/' + name
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    P = unreal.MaterialProperty

    def sample(parameter, y, kind):
        e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, y)
        e.set_editor_property('parameter_name', parameter)
        e.set_editor_property('texture', some[parameter])
        e.set_editor_property('sampler_type', kind)
        return e
    K = unreal.MaterialSamplerType
    colour = sample('Color', 0, K.SAMPLERTYPE_COLOR)
    if masked:
        mel.connect_material_property(colour, 'RGB', P.MP_BASE_COLOR)
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property('two_sided', True)
        mel.connect_material_property(colour, 'A', P.MP_OPACITY_MASK)
        rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 300)
        rough.set_editor_property('r', 0.6)
        mel.connect_material_property(rough, '', P.MP_ROUGHNESS)
    else:
        turn = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, -200)
        turn.set_editor_property('parameter_name', 'Turn')
        turn.set_editor_property('use_custom_primitive_data', True)
        turn.set_editor_property('primitive_data_index', 0)
        hue = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -350, -100)
        hue.set_editor_property('code', HUE)
        hue.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        pins = []
        for pin in ('C', 'Turn'):
            one = unreal.CustomInput()
            one.set_editor_property('input_name', pin)
            pins.append(one)
        hue.set_editor_property('inputs', pins)
        mel.connect_material_expressions(colour, 'RGB', hue, 'C')
        mel.connect_material_expressions(turn, '', hue, 'Turn')
        mel.connect_material_property(hue, '', P.MP_BASE_COLOR)
        mel.connect_material_property(sample('Normal', 300, K.SAMPLERTYPE_NORMAL), 'RGB', P.MP_NORMAL)
        # the originals have a specular map: the lighter, the smoother
        rough = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -300, 600)
        rough.set_editor_property('const_a', 0.85)
        rough.set_editor_property('const_b', 0.35)
        mel.connect_material_expressions(sample('Specular', 600, K.SAMPLERTYPE_LINEAR_COLOR), 'R', rough, 'Alpha')
        mel.connect_material_property(rough, '', P.MP_ROUGHNESS)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mel.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


# pale cloth times a colour: coats, and in the last fifth of the texture scarves and hats (art/tools/build_people_outfits.py)
def winter_master(colour, normal):
    name = 'M_RealWinter'
    path = DEST + '/' + name
    m = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    P = unreal.MaterialProperty
    pins = []
    # the two colours are custom primitive data 1-4 and 5-8, set by City/PersonMesh
    for pin, index, default, y in (('Coat', 1, (0.04, 0.06, 0.13), -300), ('Wool', 5, (0.2, 0.03, 0.05), -100)):
        e = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, y)
        e.set_editor_property('parameter_name', pin)
        e.set_editor_property('default_value', unreal.LinearColor(*default, 1))
        e.set_editor_property('use_custom_primitive_data', True)
        e.set_editor_property('primitive_data_index', index)
        pins.append((pin, e, ''))
    for pin, map_, kind, y in (('C', colour, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, 100), ('N', normal, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, 400)):
        e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -700, y)
        e.set_editor_property('texture', map_)
        e.set_editor_property('sampler_type', kind)
        if pin == 'C':
            pins.append((pin, e, 'RGB'))
        else:
            mel.connect_material_property(e, 'RGB', P.MP_NORMAL)
    pins.append(('UV', mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, 700), ''))
    dye = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -350, 0)
    dye.set_editor_property('code', 'return saturate(C * (UV.y > 0.8 ? Wool : Coat) * 1.7);')
    dye.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    inputs = []
    for pin, _e, _out in pins:
        one = unreal.CustomInput()
        one.set_editor_property('input_name', pin)
        inputs.append(one)
    dye.set_editor_property('inputs', inputs)
    for pin, e, out in pins:
        mel.connect_material_expressions(e, out, dye, pin)
    mel.connect_material_property(dye, '', P.MP_BASE_COLOR)
    rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -350, 300)
    rough.set_editor_property('r', 0.8)
    mel.connect_material_property(rough, '', P.MP_ROUGHNESS)
    m.set_editor_property('two_sided', True)
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    mel.recompile_material(m)
    lib.save_loaded_asset(m, False)
    return m


def options():
    ui = unreal.FbxImportUI()
    for k, v in dict(import_mesh=True, import_as_skeletal=True, import_animations=False, import_materials=False, import_textures=False,
                     create_physics_asset=False, mesh_type_to_import=unreal.FBXImportType.FBXIT_SKELETAL_MESH).items():
        ui.set_editor_property(k, v)
    data = ui.get_editor_property('skeletal_mesh_import_data')
    for k, v in dict(import_uniform_scale=1.0, convert_scene=True, force_front_x_axis=False, convert_scene_unit=False,
                     normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS).items():
        data.set_editor_property(k, v)
    return ui


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
    people = [os.path.basename(f)[8:-4] for f in sorted(glob.glob(os.path.join(SOURCE, 'SK_Real_*.fbx')))]
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(SOURCE, '*_Real_*'))) + [os.path.abspath(__file__)]:
        with open(f, 'rb') as source:
            h.update(source.read())
    done = [DEST + '/SK_Real_' + who for who in people]
    if all(lib.does_asset_exist(p) and lib.get_metadata_tag(lib.load_asset(p), TAG) == h.hexdigest() for p in done):
        unreal.log('People: nothing changed')
        return
    maps = {}
    for f in glob.glob(os.path.join(SOURCE, 'T_Real_*.png')):
        _t, _r, who, rest = os.path.splitext(os.path.basename(f))[0].split('_')
        maps[who, rest] = texture(f)
    one = people[0]
    solid = master('M_RealPerson', {k: maps[one, 'Body' + k] for k in ('Color', 'Normal', 'Specular')}, False)
    cut = master('M_RealPersonCut', {'Color': next(t for (_who, rest), t in maps.items() if rest == 'OpacityColor')}, True)
    winter = winter_master(maps['Winter', 'CoatColor'], maps['Winter', 'CoatNormal']) if ('Winter', 'CoatColor') in maps else None
    made = {}
    meshes = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    for who in people:
        mesh = bring(os.path.join(SOURCE, 'SK_Real_{}.fbx'.format(who)), DEST, options())
        slots = mesh.get_editor_property('materials')
        for i, slot in enumerate(slots):
            # M_Real_<whose textures>_<part>: the clothes of the seasons share those of their person
            whose, part = str(slot.get_editor_property('material_slot_name')).split('_')[2:4]
            name = 'MI_Real_{}_{}'.format(whose, part)
            path = DEST + '/' + name
            if whose == 'Winter' or name in made:
                slot.set_editor_property('material_interface', winter if whose == 'Winter' else made[name])
                slots[i] = slot
                continue
            mi = lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, DEST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            see_through = part in ('Opacity', 'Glasses')
            mel.set_material_instance_parent(mi, cut if see_through else solid)
            for k in ('Color',) if see_through else ('Color', 'Normal', 'Specular'):
                kind = ('GlassesOpacity' if part == 'Glasses' else part) + k
                mel.set_material_instance_texture_parameter_value(mi, k, maps.get((whose, kind)) or maps[whose[:-1], kind])
            mel.update_material_instance(mi)
            lib.save_loaded_asset(mi, False)
            made[name] = mi
            slot.set_editor_property('material_interface', mi)
            slots[i] = slot
        mesh.set_editor_property('materials', slots)
        try:
            meshes.regenerate_lod(mesh, 3, True, False)
        except Exception as error:
            unreal.log_warning('People: no levels of detail for {}: {}'.format(who, error))
        lib.set_metadata_tag(mesh, TAG, h.hexdigest())
        lib.save_loaded_asset(mesh, False)
        box = mesh.get_bounds()
        unreal.log('People: {} {} LODs {} centre {} half {}'.format(who, [str(s.get_editor_property('material_slot_name')) for s in slots], meshes.get_lod_count(mesh), box.origin, box.box_extent))
    for p in lib.list_assets(DEST):
        lib.save_asset(p)


main()
