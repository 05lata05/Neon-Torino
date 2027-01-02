"""Unreal Editor script: imports the art track's exports (art/) into /Game/Art/ with fixed settings.

1. checks the names in art/exports/ and art/textures/ against the contract art/ASSETS.md and docs/ART_PIPELINE.md
   (art_contract.py) and lists every name that breaks it in the Output Log;
2. imports every texture art/textures/<Set>/T_<Set>_<Map>.png into /Game/Art/Textures/<Set>/: BaseColor in sRGB,
   Normal as a normal map with the green channel flipped (Blender writes OpenGL normals, Unreal uses DirectX),
   ORM (R occlusion, G roughness, B metallic) as linear masks;
3. makes the master PBR material /Game/Art/Materials/M_ArtPBR (BaseColor, Normal and ORM texture parameters, UVs in
   metres divided by the texture's size: art/materials.json), its two-sided cut-out version M_ArtFoliage for leaves,
   and one instance MI_<Set> per texture set with a BaseColor;
4. imports every art/exports/<Category>/SM_<Asset>.fbx into /Game/Art/<Category>/: scale 1 (art/tools writes the
   files in centimetres with the front at +X, see art/tools/nt_art.py), no materials or textures from the FBX,
   collision from the UCX_ meshes only, Nanite for solid models, levels of detail for the trees;
5. puts the instances on the mesh slots: a slot named after a material with textures (M_Plaster_Ochre ->
   MI_Plaster_Ochre), or the only slot of a mesh -> the mesh's own set (SM_Bench_Turin -> MI_Bench_Turin);
6. puts the ground, road and roof materials on the city's meshes (art_contract.CITY_SLOTS) and updates the facade
   materials (facade_materials.py: photographic plaster, painted windows hidden where the facade kit is drawn);
7. in the open Santa Rita level, places the landmarks of art/placements.json and hides the generated volumes they
   replace;
8. writes in the Output Log the size in metres and the number of UCX_ collision shapes of every mesh, to compare
   with art/ASSETS.md (milestone A0: the calibration arrow must be 1 x 1 x 2 m, front = +X, right = +Y).

Run it with a double click on import_art.bat, or in the Unreal Editor (Tools > Execute Python Script... > this file),
after `git lfs pull`. It can be run again
at any time: a file is imported again only when it changed (SHA-1 of the file and of the import settings in the
asset's metadata), so Git sees nothing to commit when the art did not change. Assets whose file was removed from
art/ are not deleted: the log lists them.

Written in the cloud without Unreal Engine: not tried in the editor yet (roadmap box "⇄ A0: try it with
SM_Calibration_Arrow"). The axis conversion in particular is to be confirmed by A0.
"""
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import sys
import tempfile

import unreal

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.append(SCRIPT_DIR)
import art_contract  # noqa: E402 (needs SCRIPT_DIR on the path)
import facade_materials  # noqa: E402
import weather_materials  # noqa: E402

importlib.reload(art_contract)  # the editor keeps modules between runs: pick up changes to the file
importlib.reload(weather_materials)
importlib.reload(facade_materials)

ART = os.path.normpath(os.path.join(SCRIPT_DIR, '..', '..', 'art'))
DEST = '/Game/Art'
MATERIALS = DEST + '/Materials'
TEXTURES = DEST + '/Textures'
MASTER = 'M_ArtPBR'
FOLIAGE = 'M_ArtFoliage'
TURNS = 'Turns'  # parameter of the leaves that turn yellow and fall
COAT = 'M_ArtCarPaint'  # M_ArtPBR under a layer of clear varnish
CITY_FOLDER, LANDMARK_FOLDER = 'SantaRita', 'Landmarks'  # outliner folders (CITY_FOLDER: build_level.py)
CITY = '/Game/SantaRita'  # the city imported by build_level.py
TAG = 'NeonTorinoArtSha1'  # metadata on every imported asset: SHA-1 of its source file and of the settings below
VERSION_TAG = 'NeonTorinoArtMasterVersion'

# fixed import settings; changing them re-imports everything (they are part of the SHA-1)
MESH_SETTINGS = dict(scale=1.0, convert_scene=True, force_front_x_axis=False, convert_scene_unit=False,
                     combine_meshes=True, auto_generate_collision=False, one_convex_hull_per_ucx=True,
                     generate_lightmap_uvs=True, normal_import='import_normals_and_tangents', nanite=True)
TEXTURE_SETTINGS = {
    'BaseColor': dict(srgb=True, compression='TC_DEFAULT', flip_green=False),
    'Normal': dict(srgb=False, compression='TC_NORMALMAP', flip_green=True),
    'ORM': dict(srgb=False, compression='TC_MASKS', flip_green=False),
}
# default textures of the master: mid grey; flat normal; occlusion 1, roughness 0.8, metallic 0
DEFAULTS = {'BaseColor': (128, 128, 128), 'Normal': (128, 128, 255), 'ORM': (255, 204, 0)}
DEFAULT_SET = 'ArtDefault'
MAPS_ORDER = art_contract.MAPS

lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


TABLE = art_contract.material_table(os.path.join(ART, 'materials.json'))


def set_optional(target, name, value):
    """Sets a property that only improves the result: a name that this Unreal version does not know is only reported."""
    try:
        target.set_editor_property(name, value)
    except Exception as error:
        unreal.log_warning('Art: property {} not set: {}'.format(name, error))


def use_classic_fbx_importer():
    """The settings of fbx_options() belong to the classic FBX importer: recent versions prefer Interchange, which may
    ignore them (scale, UCX_ collision). Returns to the default when the editor restarts."""
    try:
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        unreal.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
    except Exception as error:
        unreal.log_warning('Art: classic FBX importer not selected: {}'.format(error))


def file_sha1(path, settings):
    h = hashlib.sha1(json.dumps(settings, sort_keys=True).encode('utf-8'))
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def is_current(asset_path, sha1):
    if not lib.does_asset_exist(asset_path):
        return False
    return lib.get_metadata_tag(lib.load_asset(asset_path), TAG) == sha1


def run_import(filename, destination, name, options=None):
    task = unreal.AssetImportTask()
    task.set_editor_property('filename', filename)
    task.set_editor_property('destination_path', destination)
    task.set_editor_property('destination_name', name)
    task.set_editor_property('automated', True)
    task.set_editor_property('replace_existing', True)
    task.set_editor_property('save', False)
    if options is not None:
        task.set_editor_property('options', options)
    tools.import_asset_tasks([task])
    path = destination + '/' + name
    return lib.load_asset(path) if lib.does_asset_exist(path) else None


# ---- textures and materials ----

def import_texture(path, set_name, map_name, settings=None):
    """Imports one texture with the settings of its map; returns the texture (None if the import failed)."""
    settings = settings or TEXTURE_SETTINGS[map_name]
    destination = TEXTURES + '/' + set_name
    name = 'T_{}_{}'.format(set_name, map_name)
    sha1 = file_sha1(path, settings)
    if is_current(destination + '/' + name, sha1):
        return lib.load_asset(destination + '/' + name), False
    texture = run_import(path, destination, name)
    if texture is None:
        unreal.log_error('Art: could not import ' + path)
        return None, False
    texture.set_editor_property('srgb', settings['srgb'])
    texture.set_editor_property('compression_settings', getattr(unreal.TextureCompressionSettings,
                                                                settings['compression']))
    texture.set_editor_property('flip_green_channel', settings['flip_green'])
    lib.set_metadata_tag(texture, TAG, sha1)
    lib.save_loaded_asset(texture, False)
    return texture, True


def default_textures():
    """The master's default textures, written as tiny PNGs and imported with the same settings as the art."""
    folder = tempfile.mkdtemp(prefix='neontorino_art_')
    result = {}
    for map_name, rgb in DEFAULTS.items():
        path = os.path.join(folder, 'T_{}_{}.png'.format(DEFAULT_SET, map_name))
        art_contract.solid_png(path, rgb)
        result[map_name], _ = import_texture(path, DEFAULT_SET, map_name)
    shutil.rmtree(folder, ignore_errors=True)
    if any(t is None for t in result.values()):
        raise RuntimeError('Could not import the default textures of ' + MASTER + ': check the Output Log')
    return result


UV_SCALE = 'UVScale'
SHADE = 'Shade'  # times the base colour
# night and rain (weather_materials.py): parameters of the instances, 0 where a set is not named
WEATHER = ('WetScale', 'Glow', 'GlowCar', 'LitShare')
SET_WEATHER = {
    'Asphalt_City': dict(WetScale=1.0), 'Asphalt_Sidewalk': dict(WetScale=1.0), 'Porphyry_Cobbles': dict(WetScale=1.0),
    'Paving_Blocks': dict(WetScale=1.0), 'Road_Paint_White': dict(WetScale=0.7), 'Road_Paint_Blue': dict(WetScale=0.7),
    'Luserna_Stone': dict(WetScale=0.8), 'Roof_Flat': dict(WetScale=0.8), 'RoofTiles_Coppi': dict(WetScale=0.6),
    'Gravel_Park': dict(WetScale=0.5), 'Grass_Park': dict(WetScale=0.3), 'Clay_Court': dict(WetScale=0.5),
    'Light_White': dict(Glow=4.0), 'Light_Red': dict(Glow=4.0), 'Light_Green': dict(Glow=5.0),
    'Light_Amber': dict(Glow=4.0), 'Light_Blue': dict(Glow=4.0), 'Display': dict(Glow=1.0),
    'Facade_Trim': dict(LitShare=1.0),
    'Stained_Glass': dict(Glow=0.35),  # a faint light of its own: nothing shines through a mesh
}
# instances of a set with other values: name -> (set, values). VARIANT_SLOTS says where they go
VARIANTS = {
    'Concrete_Ground': ('Concrete_Stadium', dict(WetScale=0.9, Shade=0.5)),  # the squares and yards of the city, open to the rain
    'Asphalt_Pavement': ('Asphalt_Sidewalk', dict(WetScale=1.0, Shade=0.55)),  # Turin's pavements: grey asphalt, not white in the sun
    'Light_White_Car': ('Light_White', dict(GlowCar=5.0)),  # parked cars are dark, the ones that drive are not
    'Light_Red_Car': ('Light_Red', dict(GlowCar=3.0)),
    'Facade_Trim_Shop': ('Facade_Trim', dict(LitShare=3.0)),  # shop windows: lit until late
}
# the bodies of the cars: the same paint, varnished (parent COAT). The benches and the doors keep the plain one
CAR_PAINTS = ('White', 'Silver', 'Black', 'Blue', 'Red', 'Teal', 'Maroon', 'Police')
VARIANTS.update({'Paint_{}_Car'.format(p): ('Paint_' + p, {}) for p in CAR_PAINTS})


def variant(set_name, category='', mesh_name='', city_slot=''):
    if city_slot:
        if city_slot.endswith('Sidewalk') and set_name == 'Asphalt_Sidewalk':
            return 'Asphalt_Pavement'
        return 'Concrete_Ground' if city_slot.endswith('Ground') and set_name == 'Concrete_Stadium' else set_name
    if category == 'Vehicles' and set_name in ('Light_White', 'Light_Red'):
        return set_name + '_Car'
    if category == 'Vehicles' and set_name + '_Car' in VARIANTS:
        return set_name + '_Car'
    return 'Facade_Trim_Shop' if mesh_name == 'SM_Facade_Ground_Shop' and set_name == 'Facade_Trim' else set_name


SAMPLERS = {
    'BaseColor': 'SAMPLERTYPE_COLOR',
    'Normal': 'SAMPLERTYPE_NORMAL',
    'ORM': 'SAMPLERTYPE_MASKS',
}


def build_master(defaults, name=MASTER, masked=False):
    """M_ArtPBR (and M_ArtFoliage, masked: two-sided, cut by the alpha of BaseColor, light through the leaves). UVs are
    in metres: UVScale = 1 / metres covered by the texture. BaseColor -> base colour; Normal -> normal; ORM: R -> ambient
    occlusion, G -> roughness, B -> metallic. Rebuilt only when this function's layout version changes."""
    path = MATERIALS + '/' + name
    version = weather_materials.version('9' if masked else '6', masked, weather_materials.SURFACE)
    if lib.does_asset_exist(path):
        material = lib.load_asset(path)
        if lib.get_metadata_tag(material, VERSION_TAG) == version:
            return material, False
        mel.delete_all_material_expressions(material)
    else:
        material = tools.create_asset(name, MATERIALS, unreal.Material, unreal.MaterialFactoryNew())
    # the game places the art as instances and Nanite meshes: without these flags the running game draws grey
    set_optional(material, 'used_with_instanced_static_meshes', True)
    set_optional(material, 'used_with_nanite', True)
    if name == COAT:  # full coat, roughness 0.1: the engine's values when the two pins are free
        material.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_CLEAR_COAT)
    if masked:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        material.set_editor_property('two_sided', True)
        material.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    # Unreal's V is 1 - V of Blender: one metre less, or the strips of a 2 m trim sheet would be half a sheet off
    raw = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -1400, 0)
    flip = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -1400, 150)
    flip.set_editor_property('r', 0.0)
    flip.set_editor_property('g', -1.0)
    metres = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1200, 0)
    mel.connect_material_expressions(raw, '', metres, 'A')
    mel.connect_material_expressions(flip, '', metres, 'B')
    scale = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -1000, 150)
    scale.set_editor_property('parameter_name', UV_SCALE)
    scale.set_editor_property('default_value', 1.0)
    uv = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -800, 50)
    mel.connect_material_expressions(metres, '', uv, 'A')
    mel.connect_material_expressions(scale, '', uv, 'B')
    nodes = {}
    for y, map_name in enumerate(MAPS_ORDER):
        node = mel.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D,
                                              -500, -300 + 300 * y)
        node.set_editor_property('parameter_name', map_name)
        node.set_editor_property('texture', defaults[map_name])
        node.set_editor_property('sampler_type', getattr(unreal.MaterialSamplerType, SAMPLERS[map_name]))
        if not (mel.connect_material_expressions(uv, '', node, 'UVs')
                or mel.connect_material_expressions(uv, '', node, 'Coordinates')):
            unreal.log_error('Art: could not connect the UV scale to {} in {}'.format(map_name, name))
        nodes[map_name] = node
    if masked:
        # darker than the texture, and less light through the leaves: whole crowns went yellow in the sun
        rand = mel.create_material_expression(material, unreal.MaterialExpressionPerInstanceRandom, -1000, -600)
        turns = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -1000, -500)
        turns.set_editor_property('parameter_name', TURNS)
        turns.set_editor_property('default_value', 0.0)
        leaf = weather_materials.custom(material, weather_materials.LEAF_CODE, {
            'Base': (nodes['BaseColor'], 'RGB'), 'Rand': (rand, ''), 'Turns': (turns, ''),
            'Autumn': (weather_materials.value(material, 'Autumn', -1000, -700), '')}, {}, -300, -600)
        for y, (share, pin) in enumerate(((0.75, unreal.MaterialProperty.MP_BASE_COLOR), (0.4, unreal.MaterialProperty.MP_SUBSURFACE_COLOR))):
            less = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -100, -300 + 150 * y)
            less.set_editor_property('const_b', share)
            mel.connect_material_expressions(leaf, '', less, 'A')
            mel.connect_material_property(less, '', pin)
        mel.connect_material_property(nodes['Normal'], 'RGB', unreal.MaterialProperty.MP_NORMAL)
        mel.connect_material_property(nodes['ORM'], 'G', unreal.MaterialProperty.MP_ROUGHNESS)
        # almost no mirror: against the sun the edges of the crowns went white
        dull = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -100, 150)
        dull.set_editor_property('r', 0.05)
        mel.connect_material_property(dull, '', unreal.MaterialProperty.MP_SPECULAR)
    else:
        look = weather_materials.weather(material, metres, nodes)
        shade = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, 200, 200)
        shade.set_editor_property('parameter_name', SHADE)
        shade.set_editor_property('default_value', 1.0)
        shaded = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 400, 0)
        mel.connect_material_expressions(look, 'return', shaded, 'A')
        mel.connect_material_expressions(shade, '', shaded, 'B')
        mel.connect_material_property(shaded, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(look, 'Normal', unreal.MaterialProperty.MP_NORMAL)
        mel.connect_material_property(look, 'Rough', unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(look, 'Emissive', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(nodes['ORM'], 'R', unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(nodes['ORM'], 'B', unreal.MaterialProperty.MP_METALLIC)
    if masked:
        # leaves right in front of the camera open up, or a crown would hide the car that drives under it
        # (their shadow stays whole: seen from the sun the depth is another one)
        depth = mel.create_material_expression(material, unreal.MaterialExpressionShadowReplace, -300, 700)
        far = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -500, 800)
        far.set_editor_property('r', 10000.0)
        pixel = mel.create_material_expression(material, unreal.MaterialExpressionPixelDepth, -500, 700)
        ok = mel.connect_material_expressions(pixel, '', depth, 'Default') and mel.connect_material_expressions(far, '', depth, 'Shadow')
        if not ok:
            unreal.log_error('Art: the shadow of the leaves is not connected')
        near = weather_materials.custom(material, weather_materials.FALL_CODE, {
            'P': (mel.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -500, 900), ''),
            'Rand': (rand, ''), 'Turns': (turns, ''), 'Bare': (weather_materials.value(material, 'Bare', -500, 1000), ''),
            'Alpha': (nodes['BaseColor'], 'A'),
            'Depth': (depth, '')}, {}, -100, 600)
        mel.connect_material_property(near, '', unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(material)
    lib.set_metadata_tag(material, VERSION_TAG, version)
    lib.save_loaded_asset(material, False)
    return material, True



def build_instance(name, textures, master, defaults, set_name=None, values=None):
    """MI_<Set> with the set's textures (the master's defaults for the missing maps). Saved only when it changes.
    A variant has its own name, and the texture scale of set_name."""
    set_name = set_name or name
    path = MATERIALS + '/MI_' + name
    if lib.does_asset_exist(path):
        mi = lib.load_asset(path)
        dirty = False
    else:
        mi = tools.create_asset('MI_' + name, MATERIALS, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
        dirty = True
    if mi.get_editor_property('parent') != master:
        mel.set_material_instance_parent(mi, master)
        dirty = True
    for map_name in MAPS_ORDER:
        wanted = textures.get(map_name) or defaults[map_name]
        if mel.get_material_instance_texture_parameter_value(mi, map_name) != wanted:
            mel.set_material_instance_texture_parameter_value(mi, map_name, wanted)
            dirty = True
    uv_scale = 1.0 / float(TABLE.get(set_name, {}).get('tile_metres', 1))
    if abs(mel.get_material_instance_scalar_parameter_value(mi, UV_SCALE) - uv_scale) > 1e-4:
        mel.set_material_instance_scalar_parameter_value(mi, UV_SCALE, uv_scale)
        dirty = True
    if TABLE.get(set_name, {}).get('masked'):
        falls = 1.0 if set_name.startswith('Leaves_') and set_name != 'Leaves_Cedrus' else 0.0
        if abs(mel.get_material_instance_scalar_parameter_value(mi, TURNS) - falls) > 1e-4:
            mel.set_material_instance_scalar_parameter_value(mi, TURNS, falls)
            dirty = True
    else:
        values = SET_WEATHER.get(set_name, {}) if values is None else values
        for key in (*WEATHER, SHADE):
            if abs(mel.get_material_instance_scalar_parameter_value(mi, key) - values.get(key, float(key == SHADE))) > 1e-4:
                mel.set_material_instance_scalar_parameter_value(mi, key, values.get(key, float(key == SHADE)))
                dirty = True
    if dirty:
        mel.update_material_instance(mi)
        lib.save_loaded_asset(mi, False)
    return mi, dirty


# ---- meshes ----

FOLIAGE_LODS = ((1.0, 1.0), (0.45, 0.35), (0.15, 0.12))  # (share of the triangles, screen size)


def is_foliage(entry):
    """Trees: leaf cards cut by alpha are cheaper with levels of detail than with Nanite."""
    return entry['category'] == 'Trees'


def add_lods(mesh):
    try:
        options = unreal.StaticMeshReductionOptions()
        options.set_editor_property('auto_compute_lod_screen_size', False)
        steps = []
        for share, screen in FOLIAGE_LODS:
            step = unreal.StaticMeshReductionSettings()
            step.set_editor_property('percent_triangles', share)
            step.set_editor_property('screen_size', screen)
            steps.append(step)
        options.set_editor_property('reduction_settings', steps)
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_lods(mesh, options)
    except Exception as error:  # the tree still works, only slower far away
        unreal.log_warning('Art: no levels of detail on {}: {}'.format(mesh.get_name(), error))


def fbx_options(nanite):
    s = MESH_SETTINGS
    ui = unreal.FbxImportUI()
    ui.set_editor_property('import_mesh', True)
    ui.set_editor_property('import_as_skeletal', False)
    ui.set_editor_property('import_animations', False)
    ui.set_editor_property('import_materials', False)  # the materials come from art/textures and M_ArtPBR
    ui.set_editor_property('import_textures', False)
    ui.set_editor_property('mesh_type_to_import', unreal.FBXImportType.FBXIT_STATIC_MESH)
    data = ui.get_editor_property('static_mesh_import_data')
    set_optional(data, 'import_uniform_scale', s['scale'])
    set_optional(data, 'convert_scene', s['convert_scene'])
    set_optional(data, 'force_front_x_axis', s['force_front_x_axis'])
    set_optional(data, 'convert_scene_unit', s['convert_scene_unit'])
    set_optional(data, 'combine_meshes', s['combine_meshes'])
    set_optional(data, 'auto_generate_collision', s['auto_generate_collision'])
    set_optional(data, 'one_convex_hull_per_ucx', s['one_convex_hull_per_ucx'])
    set_optional(data, 'generate_lightmap_u_vs', s['generate_lightmap_uvs'])
    set_optional(data, 'normal_import_method',
                             unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
    set_optional(data, 'build_nanite', nanite)
    return ui


START_CAR = ('/Game/Vehicles/SportsCar/SM_SportsCar', '/Game/Vehicles/SportsCar/SM_SportsCar_Glass')  # of Unreal's template


def is_car_body(entry):
    return entry['name'].startswith(('SM_Car_', 'SM_GTT_Bus')) and entry['name'].endswith('_Body')


SEE_THROUGH = ('SM_GTT_Bus_Glass', 'SM_GTT_Bus_Leaf', 'SM_Car_Sport_Glass', 'SM_GTT8000_DoorLeaf', 'SM_GTT8000_Module0_Glass',
               'SM_GTT8000_Module1_Glass', 'SM_GTT8000_Module2_Glass', 'SM_GTT8000_Module3_Glass', 'SM_GTT8000_Module4_Glass')  # slot M_Shop_Glass: Nanite draws no see-through material


def shop_pane():
    return lib.load_asset('{}/{}'.format(weather_materials.FOLDER, weather_materials.PANE))


def keep_triangles(mesh):
    """Bodies of the cars: the game reads all their triangles to dent them (Player/CarDents)."""
    settings = mesh.get_editor_property('nanite_settings')
    settings.set_editor_property('fallback_target', unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
    settings.set_editor_property('fallback_percent_triangles', 1.0)
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, settings, True)
    mesh.set_editor_property('allow_cpu_access', True)


def import_mesh(entry):
    destination = DEST + '/' + entry['category']
    settings = dict(MESH_SETTINGS, lods=FOLIAGE_LODS, nanite=False) if is_foliage(entry) else MESH_SETTINGS
    if is_car_body(entry):
        settings = dict(MESH_SETTINGS, dents=1)
    if entry['name'] in SEE_THROUGH:
        settings = dict(MESH_SETTINGS, nanite=False)
    sha1 = file_sha1(entry['path'], settings)
    path = destination + '/' + entry['name']
    if is_current(path, sha1):
        return lib.load_asset(path), False
    if lib.does_asset_exist(path):
        # a re-import keeps the first name of a slot: without slots it takes those of the file, also when the materials changed
        lib.load_asset(path).set_editor_property('static_materials', [])
    mesh = run_import(entry['path'], destination, entry['name'], fbx_options(settings['nanite']))
    if not isinstance(mesh, unreal.StaticMesh):
        unreal.log_error('Art: could not import {} as a static mesh'.format(entry['path']))
        return None, False
    if is_foliage(entry):
        add_lods(mesh)
    if is_car_body(entry):
        keep_triangles(mesh)
    lib.set_metadata_tag(mesh, TAG, sha1)
    return mesh, True


def assign_materials(mesh, instances, sets, category=''):
    """Puts MI_<Set> on the slots (art_contract.material_for_slot); returns the slots left without a set."""
    slots = mesh.static_materials
    changed, bare = False, []
    for index, slot in enumerate(slots):
        slot_name = str(slot.material_slot_name)
        if slot_name.endswith('Shop_Glass'):
            if slot.material_interface != shop_pane():
                mesh.set_material(index, shop_pane())
                changed = True
            continue
        set_name = art_contract.material_for_slot(slot_name, mesh.get_name(), len(slots), sets)
        if set_name is None:
            bare.append(slot_name)
            continue
        set_name = variant(set_name, category, mesh.get_name())
        if slot.material_interface != instances[set_name]:
            mesh.set_material(index, instances[set_name])
            changed = True
    return changed, bare


def dress_city(instances, sets):
    """Puts the art materials on the ground, road and roof slots of the imported city; returns the meshes changed."""
    if not lib.does_directory_exist(CITY):
        return 0
    changed = 0
    for path in lib.list_assets(CITY, recursive=True, include_folder=False):
        mesh = lib.load_asset(path)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        dirty = False
        for index, slot in enumerate(mesh.static_materials):
            slot_name = str(slot.material_slot_name)
            set_name = art_contract.city_set(slot_name, sets)
            set_name = set_name and variant(set_name, city_slot=slot_name)
            if slot_name.endswith('Shop_Glass'):
                pane = shop_pane()
                if slot.material_interface != pane:
                    mesh.set_material(index, pane)
                    dirty = True
            if set_name and slot.material_interface != instances[set_name]:
                mesh.set_material(index, instances[set_name])
                dirty = True
        if dirty:
            lib.save_loaded_asset(mesh, False)
            changed += 1
    return changed


SEEN_FROM_AFAR = ('SM_Arco_Olimpico', 'SM_Lingotto')  # always loaded: they stand out over the roofs


def is_volume(label, group):
    """True for the meshes of a group of the export: its name and the numbers of the city tile ("Filadelfia_9_8", not
    "Block_Filadelfia_181_3_5")."""
    return re.fullmatch(re.escape(group) + r'(_-?\d+)+', label) is not None


def place_landmarks():
    """Puts the landmark models in the open level (created once, then only corrected) and hides the volumes of the
    export they replace. The city lies with X = east, Y = south, in centimetres (glTF import)."""
    path = os.path.join(ART, 'placements.json')
    if not os.path.isfile(path):
        return
    with open(path, encoding='utf-8') as f:
        landmarks = json.load(f)['landmarks']
    # World Partition keeps in memory only the actors near the camera: load the landmarks and their volumes first
    partition = unreal.WorldPartitionBlueprintLibrary
    wanted = tuple(landmarks) + tuple(info['hides'] + '_' for info in landmarks.values() if info.get('hides'))
    guids = [d.guid for d in partition.get_actor_descs() if any(w in str(d.label) for w in wanted)]
    if guids:
        partition.load_actors(guids)
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = [a for a in subsystem.get_all_level_actors() if isinstance(a, unreal.StaticMeshActor)]
    if not any(str(a.get_folder_path()) == CITY_FOLDER for a in actors):
        unreal.log_warning('Art: the Santa Rita level is not open, landmarks not placed')
        return
    changed = False
    # `copies`: the same model again, where the real buildings are twins
    places = [(name, name, info) for name, info in landmarks.items()]
    places += [('{}_Copy{}'.format(name, i), name, dict(info, **copy))
               for name, info in landmarks.items() for i, copy in enumerate(info.get('copies', ()), 2)]
    for label, name, info in places:
        found = '{}/Landmarks/{}'.format(DEST, name)
        if not lib.does_asset_exist(found):
            continue
        (east, south), (fe, fs) = info['at'], info['front']
        where = unreal.Vector(east * 100.0, south * 100.0, 0.0)
        turn = unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(fs, fe)))
        actor = next((a for a in actors if a.get_actor_label() == label), None)
        if actor is None:
            actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor, where, turn)
            actor.set_actor_label(label)
            actor.set_folder_path(LANDMARK_FOLDER)
            changed = True
        mesh = lib.load_asset(found)
        if actor.static_mesh_component.static_mesh != mesh:
            actor.modify()
            actor.static_mesh_component.set_static_mesh(mesh)
            changed = True
        if (actor.get_actor_location() - where).length() > 1.0 or abs(actor.get_actor_rotation().yaw - turn.yaw) % 360.0 > 0.1:
            actor.modify()  # or the new place is not saved
            actor.set_actor_location_and_rotation(where, turn, False, False)
            changed = True
        if name.startswith(SEEN_FROM_AFAR) and actor.get_editor_property('is_spatially_loaded') is not False:
            actor.modify()
            actor.set_editor_property('is_spatially_loaded', False)
            changed = True
        if not info.get('hides'):
            continue  # it stands on open ground: no generated volume to replace
        volumes = [a for a in actors if str(a.get_folder_path()) == CITY_FOLDER
                   and is_volume(str(a.get_actor_label()), info['hides'])]
        if not volumes:
            unreal.log_warning('Art: generated volume "{}" not found: run build_level.py again'.format(info['hides']))
        # one model may stand for several buildings: each volume must be near one of them
        points = info.get('replaces') or [info['at']]
        points = points if isinstance(points[0], list) else [points]
        for volume in volumes:
            centre, half = volume.get_actor_bounds(False)
            if not any(abs(centre.x - e * 100.0) < half.x + 6000.0 and abs(centre.y - s * 100.0) < half.y + 6000.0 for e, s in points):
                unreal.log_warning('Art: {} is far from its volume {}: check the axes of the city'.format(name, centre))
            if not volume.get_editor_property('hidden'):
                volume.modify()  # the setters below do not mark the actor as changed: without this it is not saved
                volume.set_actor_hidden_in_game(True)
                volume.set_actor_enable_collision(False)
                volume.set_is_temporarily_hidden_in_editor(True)
                changed = True
    if changed:
        unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log('Art: {} landmarks checked in the level'.format(len(places)))


def measured_sizes():
    """{mesh name: size in metres along Unreal's X, Y, Z}, from the measurements written by art/tools (art/qa)."""
    sizes = {}
    folder = os.path.join(ART, 'qa')
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith('.json'):
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                for asset in json.load(f):
                    width, depth, height = asset['size_blender_m']
                    sizes[asset['asset']] = (depth, width, height)
    return sizes


def report_mesh(mesh, expected):
    box = mesh.get_bounding_box()
    size = [(b - a) / 100.0 for a, b in ((box.min.x, box.max.x), (box.min.y, box.max.y), (box.min.z, box.max.z))]
    if expected and any(abs(a - b) > 0.02 + 0.02 * b for a, b in zip(size, expected)):
        unreal.log_error('Art: {} came in with the wrong size or direction: {} m instead of {}'.format(
            mesh.get_name(), [round(v, 2) for v in size], [round(v, 2) for v in expected]))
    # boxes and spheres are counted apart from convex hulls, which is what UCX_ meshes become
    counter = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    collision = counter.get_simple_collision_count(mesh) + counter.get_convex_collision_count(mesh)
    unreal.log('Art: {} size X {:.2f} x Y {:.2f} x Z {:.2f} m, bottom at Z {:.2f} m, {} UCX_ collision shapes, {} '
               'material slots'.format(mesh.get_name(), size[0], size[1], size[2], box.min.z / 100.0, collision,
                                       len(mesh.static_materials)))


def stale_assets(meshes, sets):
    """Assets under /Game/Art whose file is no longer in art/ (listed, never deleted)."""
    expected = {DEST + '/' + m['category'] + '/' + m['name'] for m in meshes}
    expected |= {TEXTURES + '/' + s + '/T_' + s + '_' + k for s, maps in sets.items() for k in maps}
    stale = []
    for path in lib.list_assets(DEST, recursive=True, include_folder=False):
        path = path.split('.')[0]
        if path.startswith(MATERIALS) or path.startswith(TEXTURES + '/' + DEFAULT_SET + '/'):
            continue
        asset = lib.load_asset(path)
        if lib.get_metadata_tag(asset, TAG) and path not in expected:
            stale.append(path)
    return stale


def main():
    if not os.path.isdir(ART):
        raise RuntimeError('Missing {}: the script must stay in unreal/scripts/ of the repository'.format(ART))
    with open(os.path.join(ART, 'ASSETS.md'), encoding='utf-8') as f:
        contract = art_contract.contract_names(f.read())
    meshes, mesh_problems = art_contract.scan_exports(os.path.join(ART, 'exports'), contract)
    sets, texture_problems = art_contract.scan_textures(os.path.join(ART, 'textures'), contract)
    for where, problem, imported in mesh_problems + texture_problems:
        unreal.log_warning('Art: {}: {}{}'.format(where, problem, '' if imported else ' (not imported)'))

    use_classic_fbx_importer()
    defaults = default_textures()
    weather_materials.ensure()
    master, master_rebuilt = build_master(defaults)
    foliage, _ = build_master(defaults, FOLIAGE, True)
    coat, _ = build_master(defaults, COAT)
    instances, textures_imported, instances_changed = {}, 0, 0
    for set_name, maps in sorted(sets.items()):
        textures = {}
        for map_name, path in maps.items():
            textures[map_name], imported = import_texture(path, set_name, map_name)
            textures_imported += imported
        if textures.get('BaseColor') is not None:
            instances[set_name], dirty = build_instance(
                set_name, textures, foliage if TABLE.get(set_name, {}).get('masked') else master, defaults)
            instances_changed += dirty
            for name, (base, values) in VARIANTS.items():
                if base == set_name:
                    instances[name], dirty = build_instance(
                        name, textures, coat if name.startswith('Paint_') else master, defaults, set_name, values)
                    instances_changed += dirty

    meshes_imported, bare_slots = 0, []
    sizes = measured_sizes()
    for entry in meshes:
        mesh, imported = import_mesh(entry)
        if mesh is None:
            continue
        meshes_imported += imported
        changed, bare = assign_materials(mesh, instances, sets, entry['category'])
        bare_slots += ['{}.{}'.format(mesh.get_name(), s) for s in bare]
        if imported or changed:
            lib.save_loaded_asset(mesh, False)
        report_mesh(mesh, sizes.get(mesh.get_name()))
    for path in START_CAR:
        mesh = lib.load_asset(path) if lib.does_asset_exist(path) else None
        if mesh and not mesh.get_editor_property('allow_cpu_access'):
            keep_triangles(mesh)
            lib.save_loaded_asset(mesh, False)
    if bare_slots:
        unreal.log_warning('Art: material slots without a texture set (name the Blender material M_<Set> with '
                           'art/textures/<Set>/): ' + ', '.join(bare_slots))
    dressed = dress_city(instances, sets)
    facade_materials.ensure()
    place_landmarks()
    stale = stale_assets(meshes, sets)
    if stale:
        unreal.log_warning('Art: assets whose file is no longer in art/ (delete them by hand if unused): '
                           + ', '.join(stale))
    problems = len(mesh_problems) + len(texture_problems)
    unreal.log('Art imported: {} meshes ({} re-imported), {} texture sets ({} textures re-imported, {} material '
               'instances updated){}, {} city meshes dressed, {} contract problems'.format(
                   len(meshes), meshes_imported, len(sets), textures_imported, instances_changed,
                   ', master material rebuilt' if master_rebuilt else '', dressed, problems))


main()
