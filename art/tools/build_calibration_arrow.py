"""Build and export the A0 calibration asset with Blender 4.2+.

The colour palette, typography and bevel are invented calibration graphics;
they do not reproduce a real-world object. Dimensions and axes follow
art/ASSETS.md and docs/ART_PIPELINE.md.

Run from the repository root:
    blender --background --factory-startup --python art/tools/build_calibration_arrow.py
"""

import json
from pathlib import Path
import struct
import zlib

import bmesh
import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
ASSET_NAME = "SM_Calibration_Arrow"
BLEND_PATH = ROOT / "art" / "source" / f"{ASSET_NAME}.blend"
FBX_PATH = ROOT / "art" / "exports" / "Test" / f"{ASSET_NAME}.fbx"
RENDER_PATH = ROOT / "art" / "renders" / "Test" / f"{ASSET_NAME}.png"
QA_PATH = ROOT / "art" / "qa" / "Test" / f"{ASSET_NAME}.json"
PRESET_PATH = ROOT / "art" / "tools" / "export_presets" / "Neon_Torino.py"

FBX_SETTINGS = {
    "use_selection": True,
    "object_types": {"MESH", "EMPTY"},
    "global_scale": 1.0,
    "apply_scale_options": "FBX_SCALE_UNITS",
    "axis_forward": "-Y",
    "axis_up": "Z",
    "apply_unit_scale": True,
    "use_space_transform": True,
    "use_mesh_modifiers": True,
    "mesh_smooth_type": "FACE",
    "use_tspace": True,
    "add_leaf_bones": False,
    "bake_anim": False,
}


def write_base_colour(material_name, linear_colour):
    """Write a tiny sRGB texture so Unreal assigns the calibration colours."""
    set_name = material_name.removeprefix("M_")
    path = ROOT / "art" / "textures" / set_name / f"T_{set_name}_BaseColor.png"
    path.parent.mkdir(parents=True, exist_ok=True)

    def channel(value):
        srgb = 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055
        return max(0, min(255, round(srgb * 255)))

    rgb = tuple(channel(value) for value in linear_colour)
    row = b"\x00" + bytes(rgb) * 16

    def chunk(kind, data):
        payload = kind + data
        return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(row * 16))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)
    return path.relative_to(ROOT).as_posix()


def material(name, colour, roughness):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*colour, 1.0)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    return result


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_modifier(obj, modifier):
    activate(obj)
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def make_cube_mesh():
    vertices = [
        (-0.5, -0.5, 0.0),
        (0.5, -0.5, 0.0),
        (0.5, 0.5, 0.0),
        (-0.5, 0.5, 0.0),
        (-0.5, -0.5, 2.0),
        (0.5, -0.5, 2.0),
        (0.5, 0.5, 2.0),
        (-0.5, 0.5, 2.0),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    mesh = bpy.data.meshes.new(f"{ASSET_NAME}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(ASSET_NAME, mesh)
    bpy.context.collection.objects.link(obj)

    bevel = obj.modifiers.new("Calibration edge highlights", "BEVEL")
    bevel.width = 0.01
    bevel.segments = 3
    apply_modifier(obj, bevel)
    return obj


def make_top_arrow(body_material_index):
    # The tip points towards Blender -Y, which the export preset maps to Unreal +X.
    outline = [
        (-0.18, 0.40, 2.0005),
        (-0.18, -0.02, 2.0005),
        (-0.42, -0.02, 2.0005),
        (0.0, -0.44, 2.0005),
        (0.42, -0.02, 2.0005),
        (0.18, -0.02, 2.0005),
        (0.18, 0.40, 2.0005),
    ]
    mesh = bpy.data.meshes.new("Calibration_Arrow_Top")
    mesh.from_pydata(outline, [], [tuple(range(len(outline)))])
    mesh.update()
    obj = bpy.data.objects.new("Calibration_Arrow_Top", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(bpy.data.materials["M_Calibration_Arrow"])
    for polygon in obj.data.polygons:
        polygon.material_index = body_material_index
    return obj


def make_letter(body, location, rotation, material_value):
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = f"Calibration_{body}"
    obj.data.body = body
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.size = 0.52
    obj.data.extrude = 0.0005
    obj.data.resolution_u = 8
    obj.data.materials.append(material_value)
    activate(obj)
    bpy.ops.object.convert(target="MESH")
    return bpy.context.object


def save_export_preset():
    lines = ["# Generated by art/tools/build_calibration_arrow.py.", "import bpy", "op = bpy.context.active_operator"]
    for key, value in FBX_SETTINGS.items():
        lines.append(f"op.{key} = {value!r}")
    content = "\n".join(lines) + "\n"
    PRESET_PATH.parent.mkdir(parents=True, exist_ok=True)
    PRESET_PATH.write_text(content, encoding="utf-8")

    user_preset = (
        Path(bpy.utils.user_resource("SCRIPTS"))
        / "presets"
        / "operator"
        / "export_scene.fbx"
        / "Neon_Torino.py"
    )
    user_preset.parent.mkdir(parents=True, exist_ok=True)
    user_preset.write_text(content, encoding="utf-8")
    return user_preset


def point_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_studio():
    ground_material = material("M_Studio_Ground", (0.055, 0.065, 0.085), 0.85)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.012))
    ground = bpy.context.object
    ground.name = "Studio_Ground_NOT_EXPORTED"
    ground.data.materials.append(ground_material)

    bpy.ops.object.camera_add(location=(4.0, -6.0, 4.1))
    camera = bpy.context.object
    camera.name = "Studio_Camera"
    camera.data.lens = 58
    point_at(camera, (0, 0, 0.95))
    bpy.context.scene.camera = camera

    for name, location, energy, size in [
        ("Studio_Key", (1.5, -3.0, 5.5), 700.0, 4.0),
        ("Studio_Fill", (4.0, 2.0, 3.0), 500.0, 3.0),
    ]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = name
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        point_at(light, (0, 0, 1.0))

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.08, 0.08, 0.08)
    scene.render.filepath = str(RENDER_PATH)


def validate_asset(asset):
    asset.data.calc_loop_triangles()
    triangles = len(asset.data.loop_triangles)
    dimensions = list(asset.dimensions)
    report = {
        "asset": ASSET_NAME,
        "blender_version": bpy.app.version_string,
        "dimensions_metres": dimensions,
        "triangle_count": triangles,
        "material_slots": [slot.material.name for slot in asset.material_slots],
        "uv_layers": len(asset.data.uv_layers),
        "origin_metres": list(asset.location),
        "scale": list(asset.scale),
        "front_blender": "-Y",
        "expected_front_unreal": "+X",
        "right_blender": "+X",
        "expected_right_unreal": "+Y",
        "unreal_import_verified": False,
    }
    # Text and the top decal extend at most 0.5 mm beyond the nominal block.
    assert all(abs(actual - expected) <= 0.005 for actual, expected in zip(dimensions, (1, 1, 2))), report
    assert triangles <= 1000, report
    assert 1 <= len(asset.material_slots) <= 3, report
    assert len(asset.data.uv_layers) > 0, report
    assert asset.location.length <= 0.00001, report
    assert all(abs(value - 1.0) <= 0.00001 for value in asset.scale), report
    return report


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    body_material = material("M_Calibration_Body", (0.035, 0.12, 0.24), 0.38)
    arrow_material = material("M_Calibration_Arrow", (0.95, 0.52, 0.055), 0.3)
    letter_material = material("M_Calibration_Letter", (0.92, 0.96, 1.0), 0.25)
    texture_files = [
        write_base_colour(body_material.name, (0.035, 0.12, 0.24)),
        write_base_colour(arrow_material.name, (0.95, 0.52, 0.055)),
        write_base_colour(letter_material.name, (0.92, 0.96, 1.0)),
    ]

    body = make_cube_mesh()
    body.data.materials.append(body_material)
    arrow = make_top_arrow(0)
    front = make_letter("F", (0, -0.5005, 1.02), (1.57079632679, 0, 0), letter_material)
    right = make_letter("R", (0.5005, 0, 1.02), (1.57079632679, 0, 1.57079632679), letter_material)

    activate(body)
    arrow.select_set(True)
    front.select_set(True)
    right.select_set(True)
    bpy.ops.object.join()
    asset = bpy.context.object
    asset.name = ASSET_NAME
    asset.data.name = f"{ASSET_NAME}_Mesh"
    activate(asset)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bm = bmesh.new()
    bm.from_mesh(asset.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(asset.data)
    bm.free()

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")

    # FBX tangent export requires triangles or quads, including typography.
    triangulate = asset.modifiers.new("Bake triangles for FBX tangents", "TRIANGULATE")
    apply_modifier(asset, triangulate)

    add_studio()
    for directory in (BLEND_PATH.parent, FBX_PATH.parent, RENDER_PATH.parent, QA_PATH.parent):
        directory.mkdir(parents=True, exist_ok=True)
    user_preset = save_export_preset()
    report = validate_asset(asset)
    report["texture_files"] = texture_files
    report["export_preset_saved_in_blender_user_config"] = user_preset.is_file()
    report["repository_export_preset"] = PRESET_PATH.relative_to(ROOT).as_posix()

    activate(asset)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))
    bpy.ops.export_scene.fbx(filepath=str(FBX_PATH), **FBX_SETTINGS)
    bpy.ops.render.render(write_still=True)

    report["source_saved"] = BLEND_PATH.is_file()
    report["fbx_saved"] = FBX_PATH.is_file()
    report["render_saved"] = RENDER_PATH.is_file()
    QA_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("CALIBRATION_REPORT", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
