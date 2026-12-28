"""Renders a corner of the city in Blender, with the same data Unreal uses: a check of the models in their place.

    blender --background --python art/tools/preview_city.py -- [view ...]      (or plain Python with bpy)

Takes unreal/import/santa_rita.glb (streets, buildings), santa_rita_facades.json (facade kit), santa_rita_scatter.json
(parked cars, crossings, lights), santa_rita_data.json (trees, benches, stops) and art/placements.json (landmarks), and
the models from art/source/*.blend. Writes art/renders/City_<view>.jpg. It is only a preview: light and materials in
Unreal are different. Trees, stops and benches are placed as City/CityProps does, without its corrections.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

import nt_art as nt  # noqa: E402

ROOT = nt.ART.parent
sys.path.insert(0, str(ROOT / 'unreal' / 'scripts'))
from art_contract import CITY_SLOTS  # noqa: E402

DATA = ROOT / 'unreal' / 'import'
# view: (camera [east, south, up], target, lens, radius of the pieces drawn)
VIEWS = {
    'Teatro_Ragazzi': ((612, 545, 34), (528, 572, 3), 28, 170),
    'Riberi_Garden': ((272, -140, 1.8), (248, -112, 4), 24, 130),
    'Riberi_Above': ((330, -10, 70), (262, -150, 0), 26, 230),
    'Kirkeby': ((688, -662, 2.2), (657, -646, 3), 26, 110),
    'Santuario': ((-44, -6, 1.7), (2, 52, 13), 26, 150),
    'Piazza': ((-62, -62, 24), (0, 30, 8), 30, 190),
    'Via_Tripoli': ((-93.5, 176, 1.7), (-141, 293, 6.5), 26, 170),
    'Tram': ((312, 128, 1.8), (268, 196, 2.6), 32, 170),
    'Stadio': ((395, 372, 30), (290, 500, 12), 30, 150),
    'Tina_Anselmi': ((-809.2, 777.6, 1.75), (-845, 759, 1.3), 26, 110),
    'Tina_Anselmi_Court': ((-826, 727.5, 1.75), (-858, 733, 2.0), 22, 110),
    'Tina_Anselmi_Above': ((-775, 835, 62), (-822, 754, 0), 30, 110),
    'San_Marino_11': ((118, 1150, 3.2), (88, 1172, 9), 22, 95),
    'San_Marino_11_Garden': ((62, 1213, 5.5), (92, 1183, 5), 24, 95),
    'Circolo_Stampa': ((-71.8, 811.5, 60), (55.8, 835.7, 0), 24, 230),
    'Circolo_Stampa_Entrance': ((23.0, 753.4, 1.8), (43.6, 763.6, 2.8), 26, 90),
    'Circolo_Stampa_Pool': ((91.3, 750.7, 4.5), (97.7, 800.7, 1.5), 22, 110),
    'Circolo_Stampa_Stadium': ((-55.8, 936.7, 7.0), (-48.5, 971.5, -1), 20, 100),
    'Pala_Inalpi': ((478, 405, 1.8), (425, 490, 6), 22, 230),
    'Pala_Inalpi_Above': ((560, 330, 110), (425, 540, 0), 26, 330),
    'Piazza_Santa_Rita': ((-62, -62, 24), (-14, 4, 0), 24, 200),
    'SME': ((355.7, 1085.1, 1.8), (318, 1043, 12), 18, 190),
    'SME_Wing': ((383, 1006, 1.8), (353.3, 972.2, 10), 18, 150),
    'SME_Above': ((525, 1064, 110), (296, 999, 0), 24, 330),
    'SME_Back': ((216.6, 898.4, 1.8), (246, 930, 6), 18, 170),
    'Parco_Rignon_Villa': ((-733.5, 356.5, 1.75), (-764, 332, 5.5), 24, 120),
    'Parco_Rignon_Viale': ((-617, 429, 1.75), (-700, 373.5, 3.2), 26, 130),
    'Parco_Rignon_Above': ((-560, 500, 115), (-735, 345, 0), 26, 230),
    'Schools_Santa_Rita': ((-480, 880, 110), (-660, 770, 0), 24, 300),
    'Garden_Montu': ((-520, 1330, 85), (-630, 1220, 0), 26, 260),
    'Garden_Via_Dina': ((-760, 1520, 95), (-890, 1390, 0), 24, 320),
    'Sport_Reale_Mutua': ((-170, 1330, 110), (-280, 1450, 0), 24, 330),
    'Sport_Osoppo': ((-400, -620, 90), (-515, -720, 0), 24, 260),
}
TRAM = ((272, 184), math.atan2(-425.5, 214))  # on the real track along corso Unione Sovietica
WALLS = {'Ochre': 'Plaster_Ochre', 'Yellow': 'Plaster_Yellow', 'Cream': 'Plaster_Cream', 'Grey': 'Plaster_Grey', 'Brick': 'Brick_Turin',
         'Church': 'Plaster_Cream', 'Public': 'Plaster_Cream', 'Garage': 'Plaster_Grey', 'Industrial': 'Plaster_Grey',
         'Commercial': 'Plaster_White'}


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


def meshes():
    """Every SM_ mesh of art/source, by name (as authored: metres, front -Y)."""
    out = {}
    for blend in sorted((nt.ART / 'source').glob('*.blend')):
        with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
            dst.meshes = [m for m in src.meshes if m.startswith('SM_') and '.' not in m and m not in out]
        for m in dst.meshes:
            if m:
                out[m.name.split('.')[0]] = m
    return out


def wall_material(slot):
    """Photographic plaster on the facade UVs, which count bays and floors of about 3 m."""
    name = next((v for k, v in WALLS.items() if slot.endswith(k)), 'Plaster_Cream')
    m = nt.material('M_' + name).copy()
    m.name = 'Wall_' + slot
    for n in m.node_tree.nodes:
        if n.type == 'MAPPING':
            k = 3.0 / nt.MATERIALS[name]['tile_metres']
            n.inputs['Scale'].default_value = (k, k, k)
    return m


def city(hidden):
    bpy.ops.import_scene.gltf(filepath=str(DATA / 'santa_rita.glb'))
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and any(o.name.startswith(h + '_') for h in hidden):
            bpy.data.objects.remove(o)
    for m in list(bpy.data.materials):
        base = m.name.split('.')[0]
        if base in CITY_SLOTS:
            m.user_remap(nt.material('M_' + CITY_SLOTS[base]))
        elif base.startswith('Facade_'):
            m.user_remap(wall_material(base))


def lift_islands():
    """Roads overlap at the same height at the junctions: harmless in Unreal, black in Cycles. Millimetres apart here."""
    rnd = random.Random(3)
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and o.name.split('_')[0] in ('Roads', 'Sidewalks', 'Areas'):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            seen = set()
            for v in bm.verts:
                if v in seen:
                    continue
                stack, dz = [v], rnd.uniform(0, 0.006)
                seen.add(v)
                while stack:
                    a = stack.pop()
                    a.co.z += dz
                    for e in a.link_edges:
                        b = e.other_vert(a)
                        if b not in seen:
                            seen.add(b)
                            stack.append(b)
            bm.to_mesh(o.data)
            bm.free()


def sky():
    w = bpy.context.scene.world
    t = w.node_tree
    n = t.nodes.new('ShaderNodeTexSky')
    n.sun_elevation, n.sun_rotation, n.sun_disc = math.radians(38), math.radians(200), False
    bg = next(x for x in t.nodes if x.type == 'BACKGROUND')
    t.links.new(n.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.16


def put(mesh, east, south, front, scale=(1, 1, 1), up=0.0, paint=None):
    """front: direction of the model's front in radians, from east towards south."""
    o = bpy.data.objects.new(mesh.name, mesh)
    o.matrix_world = (Matrix.Translation((east, -south, up)) @ Matrix.Rotation(math.pi / 2 - front, 4, 'Z')
                      @ Matrix.Diagonal((*scale, 1)))
    bpy.context.scene.collection.objects.link(o)
    if paint:
        o.material_slots[0].link = 'OBJECT'
        o.material_slots[0].material = nt.material('M_' + paint)
    return o


def fill(art, centre, radius):
    def near(p, r=radius):
        return math.hypot(p[0] - centre[0], p[1] - centre[1]) < r
    count = 0
    pieces = load('santa_rita_facades.json')
    mix = random.Random(5)
    half = 'SM_Facade_Window_Shutter'
    windows = [half, half, 'SM_Facade_Window_Closed', 'SM_Facade_Window_Low', 'SM_Facade_Window_Open']
    balconies = ['SM_Facade_FrenchWindow_Balcony', 'SM_Facade_Balcony_Lattice', 'SM_Facade_Balcony_Parapet']
    for b in pieces['buildings']:
        style = balconies[(b['building'] * 7919 + 13) % 3]  # one per building, as City/FacadeKit
        for w in b['walls']:
            mid = [(w['from'][0] + w['to'][0]) / 2, (w['from'][1] + w['to'][1]) / 2]
            if w['kind'] == 'party' or not near(mid):
                continue
            nx, ny = w['normal']
            front = math.atan2(ny, nx)
            along = (ny, -nx)  # towards the right for someone in the street: the model's +X (east, south)
            d = (w['to'][0] - w['from'][0], w['to'][1] - w['from'][1])
            start, order = (w['from'], 1) if d[0] * along[0] + d[1] * along[1] > 0 else (w['to'], -1)
            for level in range(b['levels']):
                row = w['upper'] if level else w['ground']
                z = 0 if not level else b['groundFloorHeight'] + (level - 1) * b['floorHeight']
                at = 0.0
                for c in row[::order]:
                    info = pieces['pieces'][c]
                    width = info['units'] * pieces['unit'] * w['scale']
                    asset = mix.choice(windows) if c == 'W' else style if c == 'B' else info['asset']
                    if asset in art:
                        put(art[asset], start[0] + along[0] * at, start[1] + along[1] * at, front, (w['scale'], 1, 1), z)
                        count += 1
                    at += width
    for key, rows in load('santa_rita_scatter.json')['instances'].items():
        name, _, paint = key.partition('|')
        for e, s, a, *more in rows:
            if near((e, s)):
                k, up = (more + [1.0, 0.0][len(more):])[:2]
                put(art[name], e, s, math.radians(a), (k, k, k), paint=paint or None, up=(0.09 if 'Road' in name or 'Car' in name else 0.05) + up)
                count += 1
    data = load('santa_rita_data.json')
    g = data['roadGraph']
    segs = [(g['nodes'][e[0]], g['nodes'][e[1]]) for e in g['edges']]

    def street(p):
        best = None
        for a, b in segs:
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
            q = (a[0] + t * dx, a[1] + t * dy)
            r = math.dist(p, q)
            if best is None or r < best[0]:
                best = (r, q)
        return math.atan2(best[1][1] - p[1], best[1][0] - p[0])
    rnd = random.Random(1774)
    for t in data['streetFurniture']['trees']:
        p = t['position']
        k = rnd.uniform(0.7, 1.2)
        if near(p, radius * 1.4):
            kind = 'SM_Tree_Platanus_A' if t.get('genus') == 'Platanus' else rnd.choice(['SM_Tree_Tilia_A', 'SM_Tree_Tilia_B'])
            put(art[kind], *p, rnd.uniform(0, 6.28), (k, k, k))
    for group, name in (('streetLamps', 'SM_Lamp_Turin_A'), ('benches', 'SM_Bench_Turin'), ('wasteBins', 'SM_Bin_Street')):
        for t in data['streetFurniture'][group]:
            if near(t['position']):
                put(art[name], *t['position'], street(t['position']), up=0.05)
    for t in data['busStops']:
        if near(t['position']):
            put(art['SM_GTT_StopPole'], *t['position'], street(t['position']), up=0.05)
    # people on the free strip of the sidewalks, some cars on the road
    k = 0
    for i, j, right, left in load('santa_rita_scatter.json')['walks']:
        a, b = g['nodes'][i], g['nodes'][j]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for off, s in ((right, 1), (left, -1)):
            u = rnd.uniform(3, 25)
            while off and u < length - 3:
                p = (a[0] + d[0] * u - d[1] * s * off, a[1] + d[1] * u + d[0] * s * off)
                if near(p):
                    person(art, 'ABCDEFGH'[k % 8], p, math.atan2(d[1], d[0]) + (math.pi if rnd.random() < 0.5 else 0), rnd.uniform(-22, 22))
                    k += 1
                u += rnd.uniform(8, 40)
    for name, info in json.loads((nt.ART / 'placements.json').read_text(encoding='utf-8'))['landmarks'].items():
        put(art[name], *info['at'], math.atan2(info['front'][1], info['front'][0]))
    return count


def person(art, look, p, front, swing):
    """Someone mid-step, put together as City/WalkingBody does."""
    name = 'SM_Person_' + look
    k = {'A': 1.78, 'B': 1.68, 'C': 1.75, 'D': 1.66, 'E': 1.70, 'F': 1.82, 'G': 1.61, 'H': 1.73}[look] / 1.75
    side = 0.166 if look in 'BEG' else 0.188
    base = Matrix.Translation((p[0], -p[1], 0.06)) @ Matrix.Rotation(math.pi / 2 - front, 4, 'Z')
    parts = [(name, Matrix.Identity(4))]
    for s in (1, -1):
        mirror = Matrix.Scale(-1, 4, (1, 0, 0)) if s < 0 else Matrix.Identity(4)
        for part, low, x, z, a, joint, bend in (('_Leg', '_Shin', 0.095, 0.90, swing * s, 0.43, 8), ('_Arm', '_Forearm', side, 1.40, -0.8 * swing * s, 0.29, -18)):
            m = Matrix.Translation((s * x * k, 0, z * k)) @ Matrix.Rotation(math.radians(a), 4, 'X')
            parts.append((name + part, m @ mirror))
            parts.append((name + low, m @ Matrix.Translation((0, 0, -joint * k)) @ Matrix.Rotation(math.radians(bend), 4, 'X') @ mirror))
    for mesh, m in parts:
        o = bpy.data.objects.new(mesh, art[mesh])
        o.matrix_world = base @ m
        bpy.context.scene.collection.objects.link(o)


def tram(art, at, direction):
    """A tram standing at `at`, heading `direction` (radians from east towards south)."""
    s = 14.0
    for i, length in enumerate((7.0, 4.4, 5.6, 4.4, 6.2)):
        c = s - length / 2
        put(art['SM_GTT8000_Module%d' % i], at[0] + math.cos(direction) * c, at[1] + math.sin(direction) * c, direction, up=0.02)
        s -= length + 0.1


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    names = [a for a in args if a in VIEWS] or list(VIEWS)
    for name in names:
        eye, target, lens, radius = VIEWS[name]
        nt.reset()
        landmarks = json.loads((nt.ART / 'placements.json').read_text(encoding='utf-8'))['landmarks']
        city([i['hides'] for i in landmarks.values() if i.get('hides')])
        lift_islands()
        art = meshes()
        centre = ((eye[0] + target[0]) / 2, (eye[1] + target[1]) / 2)
        print(name, fill(art, centre, radius), 'pieces')
        nt.studio((target[0], -target[1], target[2]), (eye[0], -eye[1], eye[2]), lens, sun=(48, 0, 150), ground=False, strength=1.0)
        sky()
        if name == 'Tram':
            tram(art, *TRAM)
        nt.render(nt.ART / 'renders' / 'City_{}.jpg'.format(name), (1600, 900), 24)


if __name__ == '__main__':
    main()
