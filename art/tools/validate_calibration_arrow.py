"""Round-trip the calibration FBX into an empty Blender scene and check it.

Run from the repository root after build_calibration_arrow.py:
    blender --background --factory-startup --python art/tools/validate_calibration_arrow.py
"""

import json
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
ASSET_NAME = "SM_Calibration_Arrow"
FBX_PATH = ROOT / "art" / "exports" / "Test" / f"{ASSET_NAME}.fbx"
QA_PATH = ROOT / "art" / "qa" / "Test" / f"{ASSET_NAME}.json"


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    minimum = [min(point[axis] for point in points) for axis in range(3)]
    maximum = [max(point[axis] for point in points) for axis in range(3)]
    return minimum, maximum


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=str(FBX_PATH))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    assert len(meshes) == 1, f"Expected one imported mesh, found {len(meshes)}"
    asset = meshes[0]
    minimum, maximum = bounds(meshes)
    dimensions = [maximum[axis] - minimum[axis] for axis in range(3)]
    assert all(abs(actual - expected) <= 0.005 for actual, expected in zip(dimensions, (1, 1, 2))), dimensions
    assert abs(minimum[2]) <= 0.002, f"Asset does not stand on z=0: {minimum[2]}"

    material_names = {slot.material.name for slot in asset.material_slots if slot.material}
    assert "M_Calibration_Arrow" in material_names, material_names
    arrow_vertices = [
        asset.matrix_world @ asset.data.vertices[index].co
        for polygon in asset.data.polygons
        if asset.data.materials[polygon.material_index].name == "M_Calibration_Arrow"
        for index in polygon.vertices
    ]
    arrow_tip = min(arrow_vertices, key=lambda vertex: vertex.y)
    assert arrow_tip.y < -0.40, f"Arrow no longer points to Blender -Y: {list(arrow_tip)}"
    assert abs(arrow_tip.x) < 0.01, f"Arrow tip is off-centre: {list(arrow_tip)}"

    letter_vertices = [
        asset.matrix_world @ asset.data.vertices[index].co
        for polygon in asset.data.polygons
        if asset.data.materials[polygon.material_index].name == "M_Calibration_Letter"
        for index in polygon.vertices
    ]
    front_letter = [vertex for vertex in letter_vertices if vertex.y < -0.49]
    right_letter = [vertex for vertex in letter_vertices if vertex.x > 0.49]
    assert len(front_letter) >= 12, "F was not preserved on Blender -Y"
    assert len(right_letter) >= 12, "R was not preserved on Blender +X"

    report = json.loads(QA_PATH.read_text(encoding="utf-8"))
    report["blender_fbx_roundtrip"] = {
        "passed": True,
        "imported_dimensions_metres": dimensions,
        "minimum_z_metres": minimum[2],
        "arrow_tip_metres": list(arrow_tip),
        "front_letter_vertex_references": len(front_letter),
        "right_letter_vertex_references": len(right_letter),
        "material_names": sorted(material_names),
    }
    QA_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("ROUNDTRIP_REPORT", json.dumps(report["blender_fbx_roundtrip"], indent=2))


if __name__ == "__main__":
    main()
