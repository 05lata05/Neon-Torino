"""For models made by hand: exports the SELECTED objects of the open Blender file for the game.

In Blender: Scripting tab > Open > this file > Run. Select the visible parts of ONE asset (they are joined in the
export, your scene is not changed) and its UCX_ boxes; the active object gives the name (SM_<Asset>). Set CATEGORY to
the folder of art/exports/. The front of the model must face Blender's -Y; see art/tools/nt_art.py for the conversion.
"""
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

CATEGORY = 'Props'

here = Path(bpy.path.abspath('//')).resolve()
root = next(p for p in [here, *here.parents] if (p / 'art' / 'ASSETS.md').exists())
sys.path.insert(0, str(root / 'art' / 'tools'))
from nt_art import FBX_SETTINGS  # noqa: E402

TURN = Matrix(((0, -100, 0, 0), (100, 0, 0, 0), (0, 0, 100, 0), (0, 0, 0, 1)))
name = bpy.context.view_layer.objects.active.name
assert name.startswith('SM_'), 'the active object must be called SM_<Asset>'
chosen = [o for o in bpy.context.selected_objects if o.type == 'MESH']
deps = bpy.context.evaluated_depsgraph_get()
copies, visible, renamed = [], [], {}
for o in chosen:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    me.transform(TURN @ o.matrix_world)
    old = o.name
    renamed[o] = old
    o.name = old + '_keep'
    c = bpy.data.objects.new(old if old.startswith('UCX_') else 'part', me)
    bpy.context.collection.objects.link(c)
    copies.append(c)
    if not old.startswith('UCX_'):
        visible.append(c)
bpy.ops.object.select_all(action='DESELECT')
for c in visible:
    c.select_set(True)
bpy.context.view_layer.objects.active = visible[0]
if len(visible) > 1:
    bpy.ops.object.join()
visible[0].name = name
for c in copies:
    if c.name.startswith('UCX_'):
        c.select_set(True)
out = root / 'art' / 'exports' / CATEGORY / (name + '.fbx')
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=str(out), **FBX_SETTINGS)
for c in list(bpy.context.selected_objects):
    bpy.data.objects.remove(c)
for o, old in renamed.items():
    o.name = old
print('Exported', out)
