"""Unreal Editor script: what the materials need for night and rain. Used by import_art.py and facade_materials.py.

- MPC_City, a parameter collection that City/CityWeather writes while playing: Night (0 day, 1 night), Windows (share of
  the lit windows), Wet (0 dry, 1 soaked), Rain (0 none, 1 pouring), Autumn (0 green leaves, 1 brown,
  -1 the light green of spring), Bare (0 all the leaves, 1 none), Snow (lying on the ground, 0 to 1), Snowline (metres, on the
  mountains) and Murk (0 clear air, 1 the horizon is hidden);
- M_CityGlow: plain colour that shines (shop signs), more at night;
- M_CitySkid: the black marks of tyres on the road, soft at the edges (City/StreetPhysics);
- M_CityPane: the panes of the shops, clear from the front and milky when seen along them;
- M_CityLetters: the engine's text material, with letters that shine at night (names on the shop signs);
- M_CityMountains: the Alps on the horizon (art/tools/build_mountains.py), snow above the snow line;
- M_CityRain: post process, falling drops, or flakes (Flakes 1). Four layers at fixed distances from the camera, each hidden by what is nearer;
- weather(): the node that import_art.py puts in the art materials (wet asphalt with puddles, lamps, lit windows).

Invented details: every number here (how dark wet asphalt is, puddles, which windows are lit, colours of their light).
"""
import hashlib
import json

import unreal

FOLDER = '/Game/Art/Materials'
COLLECTION, GLOW, LETTERS, RAIN = 'MPC_City', 'M_CityGlow', 'M_CityLetters', 'M_CityRain'
SKID, SMOKE, PANE, MOUNTAINS = 'M_CitySkid', 'M_CitySmoke', 'M_CityPane', 'M_CityMountains'
BEACON = 'M_CityBeacon'
VALUES = ('Night', 'Windows', 'Wet', 'Rain', 'Autumn', 'Bare', 'Snow', 'Snowline', 'Murk')
ON_SURFACES = VALUES[:4] + ('Snow',)
TAG = 'NeonTorinoWeatherVersion'

# UV in metres. Up: the vertex normal's z. Rand: one number per instance (a window of the facade kit).
SURFACE = r'''
float soak = Wet * WetScale;
float up = saturate((Up - 0.6) * 4.0);
float2 q = UV * 0.35;
float2 c = floor(q), f = frac(q);
f = f * f * (3.0 - 2.0 * f);
#define H(p) frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453)
float n = lerp(lerp(H(c), H(c + float2(1, 0)), f.x), lerp(H(c + float2(0, 1)), H(c + float2(1, 1)), f.x), f.y);
float2 e = floor(q * 3.3), t = frac(q * 3.3);
n = 0.75 * n + 0.25 * lerp(lerp(H(e), H(e + float2(1, 0)), t.x), lerp(H(e + float2(0, 1)), H(e + float2(1, 1)), t.x), t.y);
float puddle = saturate((n - 0.6) * 6.0) * soak * up;
float2 g = UV * 5.0;
float2 gc = floor(g), gf = frac(g) - 0.5;
float age = frac(Time * 1.4 + H(gc));
float r = length(gf);
float ring = sin((r - age * 0.5) * 60.0) * saturate(1.0 - abs(r - age * 0.5) * 12.0) * (1.0 - age) * Rain;
float2 ripple = gf / max(r, 0.01) * ring * 0.25;
Normal = normalize(lerp(Nor, float3(ripple, 1.0), puddle));
Rough = lerp(lerp(Ruf, Ruf * 0.45, soak * up), 0.04, puddle);
float3 col = Base * lerp(1.0, 0.55, soak * (0.4 + 0.6 * up));
// snow stays on what is open to the sky; on asphalt it is trodden and driven away first
float lies = Snow * 1.5 - lerp(0.25, 0.85, step(0.95, WetScale)) * n - 0.35 * step(0.95, WetScale);
float white = saturate(lies * 4.0) * up * step(0.01, WetScale);
col = lerp(col, float3(0.78, 0.81, 0.86) * (0.9 + 0.1 * H(floor(UV * 40.0))), white);
Rough = lerp(Rough, 0.75, white);
Normal = normalize(lerp(Normal, float3(0.0, 0.0, 1.0), white * 0.7));
float lamp = (Glow + GlowCar * CarOn) * lerp(0.35, 1.0, Night);
float glass = step(Ruf, 0.2) * LitShare;
float lit = glass * Night * step(Rand, min(1.0, Windows * LitShare));
float3 warm = lerp(float3(1.0, 0.50, 0.18), float3(1.0, 0.76, 0.48), frac(Rand * 7.3));
Emissive = Base * lamp + warm * lit * (0.18 + 0.3 * frac(Rand * 13.7)) * (0.7 + 0.6 * n);
return col;
'''

# leaves: how they turn yellow and brown, each tree at its own time; Turns 0: evergreen
LEAF_CODE = r'''
float t = saturate(Autumn * 1.6 - 0.6 * Rand) * Turns;
float g = dot(Base, float3(0.3, 0.6, 0.1));
float3 gold = g * lerp(float3(2.1, 1.35, 0.25), float3(1.7, 0.75, 0.25), frac(Rand * 5.7));
return lerp(Base * lerp(float3(1, 1, 1), float3(1.35, 1.3, 0.75), saturate(-Autumn) * Turns), gold, t);
'''
# and how they fall: by handfuls of 20 cm, the last ones stay on
FALL_CODE = r'''
float3 c = floor(P / 20.0);
float h = frac(sin(dot(c, float3(12.9898, 78.233, 37.719))) * 43758.5453);
return Alpha * saturate((Depth - 350.0) / 450.0) * step(saturate(Bare * 1.3 - 0.3 * Rand) * Turns * 1.01, h);
'''

LETTERS_CODE = r'''
return Color * Night * 1.2;
'''

PANE_CODE = r'''
return 0.10 + 0.55 * saturate(Edge);
'''

# u: bearing / 30 degrees, v: height / 5000 m
MOUNTAINS_CODE = r'''
#define H2(p) frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453)
float high = (1.0 - UV.y) * 5000.0; // Unreal's V goes down
// the height of the rock at this point and a little to its left: their difference is the light on the ridges
float2 relief = 0.0;
for (int k = 0; k < 2; k++)
{
    float2 q = float2(UV.x * 45.0 + k * 0.10, UV.y * 11.0);
    q.x += 0.9 * sin(q.y * 1.7 + q.x * 0.6);
    float w = 0.5;
    for (int i = 0; i < 5; i++)
    {
        float2 c = floor(q), f = frac(q);
        f = f * f * (3.0 - 2.0 * f);
        float v = lerp(lerp(H2(c), H2(c + float2(1, 0)), f.x), lerp(H2(c + float2(0, 1)), H2(c + float2(1, 1)), f.x), f.y);
        relief[k] += w * (1.0 - abs(2.0 * v - 1.0));
        q = q * 2.03 + 7.1;
        w *= 0.5;
    }
}
float n = relief.x;
float light = clamp(1.0 + 4.5 * (relief.x - relief.y), 0.45, 1.25);
float snow = smoothstep(-300.0, 300.0, high - Snowline + (n - 0.55) * 1300.0) * smoothstep(-0.16, 0.0, relief.x - relief.y + 0.10);
Alpha = lerp(0.96, 0.0, saturate(Murk));
float3 ground = lerp(float3(0.10, 0.15, 0.15), float3(0.19, 0.21, 0.24), saturate((high - 900.0) / 1300.0));
float3 rock = lerp(ground, float3(0.72, 0.77, 0.86), snow) * light;
// the air in between, thicker over the plain
float mist = lerp(0.97, 0.25, smoothstep(250.0, 2600.0, high));
return lerp(rock, float3(0.20, 0.27, 0.36), mist);
'''

GLOW_CODE = r'''
return Color * Strength * Night;
'''

# two darker lines where the tyre presses more, nothing at the edges
SKID_CODE = r'''
float v = abs(UV.y - 0.5) * 2.0;
return (0.30 + 0.28 * smoothstep(0.35, 0.65, v)) * smoothstep(1.0, 0.8, v);
'''

# the beams and rings of light of the jobs (Player/LightRing.h): bright by day and by night, fading upwards; Soft 1: a beam,
# thinner at its sides
BEACON_CODE = r'''
Alpha = lerp(0.8, 0.0, saturate(P.z / 1200.0)) * lerp(1.0, smoothstep(0.05, 0.9, abs(dot(N, V))), Soft);
return Color * lerp(2.4, 0.9, Night);
'''

# a soft round piece of smoke (Player/CarSmoke); Dense: one number per instance
SMOKE_CODE = r'''
float2 p = (UV - 0.5) * 2.0;
float a = atan2(p.y, p.x);
float edge = 0.86 + 0.08 * sin(a * 3.0 + Dense * 9.0) + 0.05 * sin(a * 7.0);
float k = saturate(1.0 - length(p) / edge);
return Dense * k * k * (3.0 - 2.0 * k);
'''

# Dir: from the camera to the pixel; Depth in cm. Streaks on cylinders around the camera.
RAIN_CODE = r'''
float3 d = -normalize(Dir);
float flat_ = max(length(d.xy), 0.05);
float az = atan2(d.y, d.x) * 0.15915494;
float sum = 0.0;
if (Flakes > 0.5)
{
    for (int j = 0; j < 6; j++)
    {
        float R = 110.0 * pow(1.75, j), gap = 34.0 + 5.0 * j;
        float count = floor(6.2832 * R / gap);
        float h = d.z / flat_ * R;
        float a = az * count + 0.7 * sin(Time * 0.6 + h / 130.0 + j * 2.0) + Time * 0.15;
        float cell = floor(a);
        cell = cell - count * floor(cell / count);
        float k = frac(sin(cell * 12.9898 + j * 78.233) * 43758.5453);
        float y = (h + Time * (85.0 + 45.0 * k)) / gap + k * 17.0;
        float k2 = frac(sin(cell * 3.7 + floor(y) * 57.3 + j) * 9631.7);
        float2 p = (float2(frac(a), frac(y)) - 0.5 - 0.6 * (float2(k2, frac(k2 * 7.7)) - 0.5)) * gap;
        float size = 0.55 + 0.0016 * R + 0.5 * frac(k2 * 3.3);
        sum += step(0.35, frac(k2 * 5.1)) * smoothstep(size, size * 0.4, length(p)) * step(R / flat_, Depth) * (0.95 - 0.08 * j);
    }
    sum = saturate(sum) * saturate((0.97 - abs(d.z)) * 5.0) * Amount;
    return lerp(Scene, Scene * 0.35 + Light * 2.6, sum * 0.85);
}
for (int i = 0; i < 4; i++)
{
    float R = 180.0 * pow(2.1, i);
    float count = floor(90.0 * pow(1.75, i));
    float h = d.z / flat_ * R;
    float a = az * count + h * Slant / R * count * 0.15915494;
    float cell = floor(a);
    cell = cell - count * floor(cell / count);
    float k = frac(sin(cell * 12.9898 + i * 78.233) * 43758.5453);
    float drop = 190.0;
    float y = (h + Time * (900.0 + 250.0 * k)) / drop + k * 17.0;
    float there = step(frac(sin(cell * 3.7 + floor(y) * 57.3 + i) * 9631.7), 0.5);
    float along = frac(y);
    float across = 1.0 - saturate(abs(frac(a) - 0.5) * 14.0);
    float near_ = step(R / flat_, Depth);
    sum += there * across * smoothstep(0.0, 0.1, along) * smoothstep(0.42, 0.1, along) * near_ * (0.55 - 0.09 * i);
}
sum *= saturate((0.95 - abs(d.z)) * 5.0) * Amount;
return Scene + (Scene * 0.25 + Light) * sum;
'''

lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def version(*parts):
    return hashlib.sha1(json.dumps(parts).encode('utf-8')).hexdigest()


def collection():
    path = FOLDER + '/' + COLLECTION
    if lib.does_asset_exist(path):
        made = lib.load_asset(path)
        rows = list(made.get_editor_property('scalar_parameters'))
        missing = [n for n in VALUES if n not in [str(r.get_editor_property('parameter_name')) for r in rows]]
        for name in missing:
            row = unreal.CollectionScalarParameter()
            row.set_editor_property('parameter_name', name)
            rows.append(row)
        if missing:
            made.set_editor_property('scalar_parameters', rows)
            lib.save_loaded_asset(made, False)
        return made
    made = tools.create_asset(COLLECTION, FOLDER, unreal.MaterialParameterCollection,
                              unreal.MaterialParameterCollectionFactoryNew())
    rows = []
    for name in VALUES:
        row = unreal.CollectionScalarParameter()
        row.set_editor_property('parameter_name', name)
        row.set_editor_property('default_value', 0.0)
        rows.append(row)
    made.set_editor_property('scalar_parameters', rows)
    lib.save_loaded_asset(made, False)
    return made


def value(material, name, x, y):
    """Node that reads one value of MPC_City."""
    node = mel.create_material_expression(material, unreal.MaterialExpressionCollectionParameter, x, y)
    node.set_editor_property('collection', collection())
    node.set_editor_property('parameter_name', name)
    return node


def scalar(material, name, default, x, y):
    node = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, x, y)
    node.set_editor_property('parameter_name', name)
    node.set_editor_property('default_value', default)
    return node


def custom(material, code, inputs, outputs, x, y):
    """Custom node; inputs: {name: (node, output pin)}; outputs besides the float3 it returns: {name: size}."""
    node = mel.create_material_expression(material, unreal.MaterialExpressionCustom, x, y)
    node.set_editor_property('code', code)
    node.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    rows = []
    for name in inputs:
        row = unreal.CustomInput()
        row.set_editor_property('input_name', name)
        rows.append(row)
    node.set_editor_property('inputs', rows)
    extra = []
    for name, size in outputs.items():
        row = unreal.CustomOutput()
        row.set_editor_property('output_name', name)
        row.set_editor_property('output_type', getattr(unreal.CustomMaterialOutputType, 'CMOT_FLOAT{}'.format(size)))
        extra.append(row)
    if extra:
        node.set_editor_property('additional_outputs', extra)
    for name, (source, pin) in inputs.items():
        if not mel.connect_material_expressions(source, pin, node, name):
            unreal.log_error('Weather: input {} not connected in {}'.format(name, material.get_name()))
    return node


def weather(material, uv_metres, textures):
    """The node for the art materials; textures: {map: sampler node}. Outputs: base colour, Normal, Rough, Emissive."""
    up = mel.create_material_expression(material, unreal.MaterialExpressionVertexNormalWS, -500, 700)
    up_z = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -300, 700)
    for channel, on in (('r', False), ('g', False), ('b', True), ('a', False)):
        up_z.set_editor_property(channel, on)
    mel.connect_material_expressions(up, '', up_z, '')
    car = scalar(material, 'CarOn', 0.0, -500, 1100)  # switched on by the cars that drive (custom primitive data 0)
    car.set_editor_property('use_custom_primitive_data', True)
    car.set_editor_property('primitive_data_index', 0)
    inputs = {
        'Base': (textures['BaseColor'], 'RGB'), 'Nor': (textures['Normal'], 'RGB'), 'Ruf': (textures['ORM'], 'G'),
        'UV': (uv_metres, ''), 'Up': (up_z, ''), 'CarOn': (car, ''),
        'Time': (mel.create_material_expression(material, unreal.MaterialExpressionTime, -500, 800), ''),
        'Rand': (mel.create_material_expression(material, unreal.MaterialExpressionPerInstanceRandom, -500, 900), ''),
    }
    for k, name in enumerate(('WetScale', 'Glow', 'GlowCar', 'LitShare')):
        inputs[name] = (scalar(material, name, 0.0, -800, 700 + 90 * k), '')
    for k, name in enumerate(ON_SURFACES):
        inputs[name] = (value(material, name, -800, 1100 + 90 * k), '')
    return custom(material, SURFACE, inputs, {'Normal': 3, 'Rough': 1, 'Emissive': 3}, 0, 300)


def fresh(name, tag):
    """The material to fill, or None when it is already up to date."""
    path = FOLDER + '/' + name
    if lib.does_asset_exist(path):
        material = lib.load_asset(path)
        if lib.get_metadata_tag(material, TAG) == tag:
            return None
        mel.delete_all_material_expressions(material)
        return material
    return tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def finish(material, tag):
    mel.recompile_material(material)
    lib.set_metadata_tag(material, TAG, tag)
    lib.save_loaded_asset(material, False)


def ensure():
    """MPC_City, M_CityGlow, M_CitySkid, M_CityLetters and M_CityRain; returns how many materials were made again."""
    collection()
    made = 0
    tag = version(GLOW_CODE, 2)
    material = fresh(GLOW, tag)
    if material:
        material.set_editor_property('used_with_instanced_static_meshes', True)
        colour = mel.create_material_expression(material, unreal.MaterialExpressionVectorParameter, -600, 0)
        colour.set_editor_property('parameter_name', 'Color')
        node = custom(material, GLOW_CODE, {
            'Color': (colour, ''), 'Strength': (scalar(material, 'Strength', 0.8, -600, 200), ''),
            'Night': (value(material, 'Night', -600, 300), '')}, {}, -200, 100)
        mel.connect_material_property(colour, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        finish(material, tag)
        made += 1
    tag = version(SKID_CODE, 1)
    material = fresh(SKID, tag)
    if material:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property('used_with_instanced_static_meshes', True)
        colour = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -600, 0)
        colour.set_editor_property('constant', unreal.LinearColor(0.012, 0.012, 0.013, 1))
        uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -600, 200)
        node = custom(material, SKID_CODE, {'UV': (uv, '')}, {}, -200, 200)
        mel.connect_material_property(colour, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_OPACITY)
        finish(material, tag)
        made += 1
    tag = version(PANE_CODE, 1)
    material = fresh(PANE, tag)
    if material:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property('two_sided', True)
        material.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE)
        colour = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -600, 0)
        colour.set_editor_property('constant', unreal.LinearColor(0.02, 0.03, 0.03, 1))
        rough = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -600, 120)
        rough.set_editor_property('r', 0.04)
        look = mel.create_material_expression(material, unreal.MaterialExpressionFresnel, -600, 240)
        node = custom(material, PANE_CODE, {'Edge': (look, '')}, {}, -200, 200)
        mel.connect_material_property(colour, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_OPACITY)
        finish(material, tag)
        made += 1
    tag = version(MOUNTAINS_CODE, 3)
    material = fresh(MOUNTAINS, tag)
    if material:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE)
        material.set_editor_property('use_translucency_vertex_fog', False)  # it would vanish: its haze is in the code
        uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -600, 0)
        rough = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -600, 120)
        rough.set_editor_property('r', 1.0)
        node = custom(material, MOUNTAINS_CODE, {
            'UV': (uv, ''), 'Snowline': (value(material, 'Snowline', -600, 200), ''), 'Murk': (value(material, 'Murk', -600, 300), '')}, {'Alpha': 1}, -200, 100)
        mel.connect_material_property(node, 'return', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(rough, '', unreal.MaterialProperty.MP_ROUGHNESS)
        mel.connect_material_property(node, 'Alpha', unreal.MaterialProperty.MP_OPACITY)
        finish(material, tag)
        made += 1
    tag = version(SMOKE_CODE, 1)
    material = fresh(SMOKE, tag)
    if material:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property('used_with_instanced_static_meshes', True)
        material.set_editor_property('two_sided', True)
        pins = []
        for index in (0, 1):  # opacity, darkness: read for each vertex, the pixels cannot
            data = mel.create_material_expression(material, unreal.MaterialExpressionPerInstanceCustomData, -900, 200 * index)
            data.set_editor_property('data_index', index)
            pins.append(mel.create_material_expression(material, unreal.MaterialExpressionVertexInterpolator, -650, 200 * index))
            mel.connect_material_expressions(data, '', pins[index], '')
        uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -650, 400)
        colour = custom(material, 'return lerp(0.62, 0.02, Dark);', {'Dark': (pins[1], '')}, {}, -300, 0)
        node = custom(material, SMOKE_CODE, {'UV': (uv, ''), 'Dense': (pins[0], '')}, {}, -300, 250)
        mel.connect_material_property(colour, '', unreal.MaterialProperty.MP_BASE_COLOR)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_OPACITY)
        finish(material, tag)
        made += 1
    tag = version(BEACON_CODE, 2)
    material = fresh(BEACON, tag)
    if material:
        material.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
        material.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
        material.set_editor_property('used_with_instanced_static_meshes', True)
        colour = mel.create_material_expression(material, unreal.MaterialExpressionVectorParameter, -600, 0)
        colour.set_editor_property('parameter_name', 'Color')
        node = custom(material, BEACON_CODE, {
            'Color': (colour, ''), 'Soft': (scalar(material, 'Soft', 0.0, -600, 200), ''),
            'Night': (value(material, 'Night', -600, 300), ''),
            'P': (mel.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -600, 400), ''),
            'N': (mel.create_material_expression(material, unreal.MaterialExpressionVertexNormalWS, -600, 500), ''),
            'V': (mel.create_material_expression(material, unreal.MaterialExpressionCameraVectorWS, -600, 600), '')},
            {'Alpha': 1}, -200, 100)
        mel.connect_material_property(node, 'return', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.connect_material_property(node, 'Alpha', unreal.MaterialProperty.MP_OPACITY)
        finish(material, tag)
        made += 1
    tag = version(LETTERS_CODE, 1)
    path = FOLDER + '/' + LETTERS
    material = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if not material or lib.get_metadata_tag(material, TAG) != tag:
        material = material or lib.duplicate_asset('/Engine/EngineMaterials/DefaultTextMaterialOpaque', path)
        colour = mel.create_material_expression(material, unreal.MaterialExpressionVertexColor, -600, 800)
        node = custom(material, LETTERS_CODE, {
            'Color': (colour, ''), 'Night': (value(material, 'Night', -600, 950), '')}, {}, -200, 800)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        finish(material, tag)
        made += 1
    tag = version(RAIN_CODE, 4)
    material = fresh(RAIN, tag)
    if material:
        material.set_editor_property('material_domain', unreal.MaterialDomain.MD_POST_PROCESS)
        material.set_editor_property('blendable_location', unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_DOF)
        scene = mel.create_material_expression(material, unreal.MaterialExpressionSceneTexture, -700, 0)
        scene.set_editor_property('scene_texture_id', unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
        rgb = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -450, 0)
        for channel, on in (('r', True), ('g', True), ('b', True), ('a', False)):
            rgb.set_editor_property(channel, on)
        mel.connect_material_expressions(scene, 'Color', rgb, '')
        depth = mel.create_material_expression(material, unreal.MaterialExpressionSceneDepth, -700, 200)
        node = custom(material, RAIN_CODE, {
            'Scene': (rgb, ''), 'Depth': (depth, ''),
            'Dir': (mel.create_material_expression(material, unreal.MaterialExpressionCameraVectorWS, -700, 300), ''),
            'Time': (mel.create_material_expression(material, unreal.MaterialExpressionTime, -700, 400), ''),
            'Amount': (scalar(material, 'Amount', 0.0, -700, 500), ''),
            'Light': (scalar(material, 'Light', 0.1, -700, 600), ''),
            'Flakes': (scalar(material, 'Flakes', 0.0, -700, 800), ''),
            'Slant': (scalar(material, 'Slant', 0.12, -700, 700), '')}, {}, -200, 100)
        mel.connect_material_property(node, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        finish(material, tag)
        made += 1
    return made
