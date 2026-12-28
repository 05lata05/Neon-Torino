"""Furniture of the rooms, made from models of Poly Haven (CC0, docs/CREDITS.md): school desk and chair, teacher's desk, wall clock, plants.

    python art/tools/build_textures.py Room_Desk ...     first: their texture sets
    blender --background --python art/tools/build_room_props.py

The models are kept in .osm-cache/polyhaven (not in Git) and downloaded when missing. The rooms (art/tools/rooms.py) say where the
furniture stands: rows of `instances` in art/placements.json, placed by City/StreetScene. Pivot in the middle of the base (the clock:
the middle of its back); front = -Y: where one looks when sitting on the chair; the desks turn the same side as their pupil.

Invented details: the sizes are those of Italian schools (single desk 70 x 50 cm, seats at 44 cm), not of the original models.
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import nt_art as nt  # noqa: E402

KEEP = nt.ART.parent / '.osm-cache' / 'polyhaven'
UA = {'User-Agent': 'asset-list/1.0'}
# asset: (model, width, depth, height, share of the triangles kept, {material of the model: ours}, half turns)
PROPS = {
    'SM_Room_Desk': ('SchoolDesk_01', 0.65, 0.5, 0.74, 0.5, {'': 'M_Room_Desk'}, 0),
    'SM_Room_Chair': ('SchoolChair_01', 0.46, 0.54, 0.83, 0.5, {'': 'M_Room_Chair'}, 0),
    'SM_Room_Teacher_Desk': ('metal_office_desk', 1.5, 0.7, 0.76, 0.5, {'': 'M_Room_Teacher_Desk'}, 0),
    'SM_Room_Clock': ('wall_clock', 0.32, 0.05, 0.32, 0.5, {'glass': None, '': 'M_Room_Clock'}, 0),
    'SM_Room_Plant': ('potted_plant_02', 0.75, 0.7, 1.0, 0.25, {'leaves': 'M_Room_Plant_Leaves', '': 'M_Room_Plant_Pot'}, 0),
    'SM_Room_Plant_Small': ('potted_plant_04', 0.17, 0.18, 0.27, 0.4, {'': 'M_Room_Plant_Small'}, 0),
}


def fetch(model):
    folder = KEEP / model
    found = list(folder.glob('*.gltf'))
    if found:
        return found[0]

    def get(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
            return r.read()
    entry = json.loads(get('https://api.polyhaven.com/files/' + model))['gltf']['1k']['gltf']
    for rel, one in entry['include'].items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(get(one['url']))
    path = folder / entry['url'].split('/')[-1]
    path.write_bytes(get(entry['url']))
    return path


def build(name):
    model, w, d, h, share, mats, turns = PROPS[name]
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(fetch(model)))
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o not in old]
    a = nt.Asset(name, 'Rooms', 20000, collision=False)
    parts = []
    for o in new:
        if o.type != 'MESH':
            continue
        if share < 1:
            o.modifiers.new('less', 'DECIMATE').ratio = share
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        me.transform(o.matrix_world)
        for i, m in enumerate(o.data.materials):
            ours = next(v for k, v in mats.items() if k in m.name[len(model):])
            if not ours:
                continue
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != i], context='FACES')
            parts.append((bm, ours))
    pts = [v.co.copy() for bm, _m in parts for v in bm.verts]
    lo, hi = [Vector([pick(p[k] for p in pts) for k in range(3)]) for pick in (min, max)]
    size, mid = hi - lo, (lo + hi) / 2
    base = Vector((mid.x, hi.y if name == 'SM_Room_Clock' else mid.y, mid.z if name == 'SM_Room_Clock' else lo.z))
    fit = Matrix.Rotation(turns * 3.141592653589793, 4, 'Z') @ Matrix.Diagonal((w / size.x, d / size.y, h / size.z, 1)) @ Matrix.Translation(-base)
    for bm, ours in parts:
        a._add(bm, ours, fit, uv='keep')
    for o in new:
        bpy.data.objects.remove(o)
    return a


def main():
    nt.reset()
    kit = [build(name) for name in PROPS]
    for a in kit:
        a.export()
    x = 0
    for a in kit:
        a.place((x, 0, 1.5 if 'Clock' in a.name else 0))
        x += 1.3
    nt.save('Room_Props')
    nt.write_qa('A7_Room_Props', kit)
    nt.studio((3.2, 0, 0.5), (3.2, -9, 3), 30)
    nt.camera((3.2, 0, 0.7), (4.5, -7.0, 2.6), 32)
    nt.render(nt.ART / 'renders' / 'A7_Room_Props.jpg', (1500, 640), 20)
    nt.camera((0.6, 0, 0.5), (2.2, 3.0, 1.7), 40)
    nt.render(nt.ART / 'renders' / 'A7_Room_Props_Back.jpg', (900, 600), 16)


if __name__ == '__main__':
    main()
