#!/usr/bin/env python3
"""What fills Santa Rita's streets: parked cars, painted lines, traffic lights, fountains, from OpenStreetMap.

    python3 tools/fetch_osm.py                   # downloads the .osm tiles into .osm-cache/
    python3 tools/street_scene.py [tiles dir]    # -> data/santa_rita_street_scene.json, unreal/import/santa_rita_scatter.json
    python3 tools/street_scene.py --layout       # only the second file, from the first (no download needed)

data/santa_rita_street_scene.json is the extract of the map: roads with their parking tags, crossings, signals,
fountains, bollards, containers, in metres [east, south] from the export's origin. The scatter file says which model of
art/ASSETS.md goes where: {"Asset|Paint": [[east, south, degrees(, scale(, height))], ...]}, degrees = direction of the model's
front, from east towards south; height = metres above (below) the street. `lights` (a sixth number, 1: only when the player is near) are lamps that really light the covered
places: [east, south, height, candelas, reach in metres]. Unreal draws it with City/StreetScene. `zebras`: [east, south, angle of the road, its width, 1 with lights]; `crossings`, the ways over them: [walk, side (1: on the right of its
direction), metres along it, the same three where one arrives, [[zebra, side where one leaves it], ...]]. `walks` are the sides of the streets where people walk: [node, node,
distance from the axis (metres) on the right, on the left (0: no room)], nodes of santa_rita_data.json's road graph. `groups`, where people stand together: [east, south, angle, kind (0: anywhere on a sidewalk, 1: by a bar, 2: at the
gate of a school), stage of the school as in art/tools/rooms.py (-1: none)]; `tables` of the bars on the sidewalk: [east, south, angle from one chair to the other, shop of santa_rita_shops.json, 1: far
enough from the wall for a parasol].

From the data: where and on which side of each road one can park, parallel, diagonal or perpendicular, paid parking
(blue lines), rows of trees and their genus when mapped, position of crossings, traffic lights and their direction, "toret" fountains, bollards, containers.
From other sources (links in art/refs/README.md): the species of the rows of a few streets (STREET_TREES, a thesis on Santa Rita's
trees); elsewhere rows without a genus take one species each, drawn with the shares of the city's street trees (CITY_TREES, 2013
census), planes along the main roads (class P): real shares, invented places. How often each car is parked: Traffic in
unreal/NeonTorino/Config/DefaultGame.ini, [/Script/NeonTorino.CarSpecs], the same as the traffic's.
From art/placements.json: what the art track puts in the places it models (`props`), instead of the generated trees.
Invented details: street lamps every 26 m on alternate sides where none is mapped; trees every 8 m along the mapped rows, moved off the carriageway of the export, 0.75-1.15 of the
model's size; which place is taken (seeded, 82%), by which car and colour; the size of the places (5.3 m parallel,
2.6 m side by side); the distance from the kerb (half on it in streets narrower than 9 m); cars in car parks in rows; crossings are zebras 3 m long as wide as the
road of the export; two light poles per direction on wide roads; dashed lines between the lanes, 3 m every 7.5 m; railings at the crossings with lights on wide roads;
where people stop to chat; which bars have tables outside: all those with room for them that leaves the door and the walking strip free, at most four each (Turin's
real permits are not in the data).
"""
import json
import math
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_map import ROAD_CLS, load_osm, to_xy  # noqa: E402

SCENE = ROOT / 'data' / 'santa_rita_street_scene.json'
REMOVED = ROOT / 'data' / 'removed_buildings.json'
PLACES = ROOT / 'art' / 'placements.json'
SHOPS = ROOT / 'unreal' / 'import' / 'santa_rita_shops.json'
SCATTER = ROOT / 'unreal' / 'import' / 'santa_rita_scatter.json'
CONFIG = ROOT / 'unreal' / 'NeonTorino' / 'Config' / 'DefaultGame.ini'
GAMEPLAY = ROOT / 'unreal' / 'import' / 'santa_rita_data.json'
WIDTH = {'P': 15, 'S': 11, 'T': 9, 'V': 5, 'X': 8, 'R': 7.5}  # RW of tools/export_gltf.mjs
MIN_STREET = 7.5  # the same as in tools/export_gltf.mjs
TAKEN = 0.82
LAMP_STEP = 26.0  # metres between two street lamps along the street
PAINTS = ['Paint_White'] * 6 + ['Paint_Silver'] * 6 + ['Paint_Black'] * 5 + ['Paint_Blue'] * 3 + ['Paint_Red'] * 2 + ['Paint_Teal']

TREES = {  # genus: models
    'Tilia': ['SM_Tree_Tilia_A', 'SM_Tree_Tilia_B'], 'Platanus': ['SM_Tree_Platanus_A', 'SM_Tree_Platanus_B'],
    'Celtis': ['SM_Tree_Celtis_A', 'SM_Tree_Celtis_B'], 'Acer': ['SM_Tree_Acer_A'], 'Acer red': ['SM_Tree_Acer_B'],
    'Aesculus': ['SM_Tree_Aesculus_A'], 'Quercus': ['SM_Tree_Quercus_A'], 'Prunus': ['SM_Tree_Prunus_A']}
CITY_TREES = {'Platanus': 30.0, 'Tilia': 19.35, 'Celtis': 10.59, 'Acer': 10.36, 'Aesculus': 6.11, 'Prunus': 4.08}  # % of Turin's
STREET_TREES = {  # street: species, and the one between the two carriageways if another
    'Corso Orbassano': ('Tilia', None), 'Corso Sebastopoli': ('Celtis', None), 'Corso Siracusa': ('Platanus', None),
    'Corso Cosenza': ('Acer red', 'Quercus'), 'Via Bernardo De Canal': ('Celtis', None), 'Corso Unione Sovietica': ('Platanus', None),
    # round Piazza d'Armi (page of the City on the park)
    'Corso Monte Lungo': ('Platanus', None), 'Corso Galileo Ferraris': ('Platanus', None), 'Corso Quattro Novembre': ('Platanus', None)}


def car_shares():
    """{model: how often it is seen}, from the game's own table of cars."""
    lines = re.findall(r'^\+Cars=\((.*)\)', CONFIG.read_text(encoding='utf-8'), re.M)
    shares = {re.search(r'Name="(\w+)"', x)[1]: float(re.search(r'Traffic=([\d.]+)', x)[1]) for x in lines}
    return {k: v for k, v in shares.items() if v > 0 and k != 'SM_Car_Taxi'}  # taxis wait at their ranks, not along the kerb


def gameplay():
    return json.loads(GAMEPLAY.read_text(encoding='utf-8'))


def road_width(cls, lanes):
    """The same rule as tools/export_gltf.mjs."""
    w = WIDTH[cls]
    if lanes > 0 and cls not in 'XV':
        w = min(18, max(w * 0.6, lanes * 3.3 + 1.5))
    return max(w, MIN_STREET) if cls in 'RT' else w


def number(text):
    try:
        return int(float(str(text).split(';')[0]))
    except ValueError:
        return 0


# ---------------------------------------------------------------- the extract

def parking(tags):
    """{side: [position, orientation, paid]} for 'left' and 'right', new and old tagging scheme."""
    out = {}
    for side in ('left', 'right'):
        def tag(name, side=side):
            return tags.get('parking:{}{}'.format(side, name)) or tags.get('parking:both' + name)
        where, how = tag(''), tag(':orientation')
        old = tags.get('parking:lane:' + side) or tags.get('parking:lane:both')
        if not where and old in ('parallel', 'diagonal', 'perpendicular'):
            where, how = tags.get('parking:lane:both:' + old) or 'on_street', old
        if where in ('parallel', 'diagonal', 'perpendicular'):  # a common mistake: the orientation as the position
            where, how = 'on_street', where
        if tag(':restriction') in ('no_stopping', 'no_parking') and where in (None, 'no', 'yes'):
            continue
        if not where or where in ('no', 'separate', 'none'):
            continue
        where = 'kerb' if where in ('on_kerb', 'street_side') else 'half' if where == 'half_on_kerb' else 'lane'
        out[side] = [where, how or 'parallel', 1 if tag(':fee') == 'yes' else 0]
    return out


def extract(folder):
    nodes, ways, _rels = load_osm(sorted(str(p) for p in Path(folder).glob('*.osm')))
    ox, oy = gameplay()['coordinates']['originMapMetres']
    graph = gameplay()['roadGraph']['nodes']
    x0, x1 = min(p[0] for p in graph), max(p[0] for p in graph)
    y0, y1 = min(p[1] for p in graph), max(p[1] for p in graph)
    pos, tags = {}, {}
    for i, n in nodes.items():
        lat, lon = n[0], n[1]
        x, y = to_xy(lat, lon)
        pos[i] = (round(x - ox, 1), round(y - oy, 1))
        if len(n) > 2 and n[2]:
            tags[i] = n[2]

    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    roads, lots, rows = [], [], []
    for wid, w in sorted(ways.items(), key=lambda kv: int(kv[0])):
        refs, t = (w[0], w[1]) if isinstance(w[1], dict) else (w[1], w[0])
        pts = [pos[r] for r in refs if r in pos]
        if len(pts) < 2 or not any(inside(p) for p in pts):
            continue
        cls = ROAD_CLS.get(t.get('highway'))
        if cls and cls != 'X':
            marks = []
            for k, r in enumerate(refs):
                nt = tags.get(r, {})
                if nt.get('highway') == 'crossing' or (nt.get('highway') == 'traffic_signals' and nt.get('crossing')):
                    painted = nt.get('crossing:markings') != 'no' and nt.get('crossing') != 'unmarked'
                    if painted:
                        marks.append([k, 'crossing', 1 if nt.get('crossing') == 'traffic_signals' or nt.get('crossing:signals') == 'yes' else 0])
                if nt.get('highway') == 'traffic_signals':
                    marks.append([k, 'signals', nt.get('traffic_signals:direction') or nt.get('direction') or ''])
            roads.append(dict(osmId=wid, cls=cls, lanes=number(t.get('lanes', 0)), oneway=1 if t.get('oneway') == 'yes' else 0,
                              pts=[list(p) for p in pts], ends=[refs[0], refs[-1]], parking=parking(t), marks=marks,
                              bridge=1 if t.get('tunnel') or t.get('covered') == 'yes' else 0))
        elif t.get('amenity') == 'parking' and refs[0] == refs[-1] and t.get('parking', 'surface') in ('surface', 'street_side'):
            lots.append([list(p) for p in pts])
        elif t.get('natural') == 'tree_row':
            genus = (t.get('genus') or t.get('species') or '').split(' ')[0]
            rows.append([genus, [list(p) for p in pts]])
    points = {'toret': [], 'bollard': [], 'container': []}
    for i, t in sorted(tags.items(), key=lambda kv: int(kv[0])):
        if not inside(pos[i]):
            continue
        if t.get('amenity') == 'drinking_water' and t.get('fountain') in ('toret', None):
            points['toret'].append(list(pos[i]))
        elif t.get('barrier') == 'bollard':
            points['bollard'].append(list(pos[i]))
        elif t.get('amenity') in ('recycling', 'waste_disposal'):
            points['container'].append(list(pos[i]))
    # junctions: nodes shared by several roads, numbered
    count = {}
    for r in roads:
        for e in r['ends']:
            count[e] = count.get(e, 0) + 1
    shared = {}
    for wid, w in ways.items():
        refs, t = (w[0], w[1]) if isinstance(w[1], dict) else (w[1], w[0])
        if ROAD_CLS.get(t.get('highway')):
            for r in set(refs):
                shared[r] = shared.get(r, 0) + 1
    ids = {r['osmId'] for r in roads}
    for r in roads:
        w = ways[r['osmId']]
        refs = w[0] if isinstance(w[1], dict) else w[1]
        refs = [q for q in refs if q in pos]
        r['junctions'] = [k for k, q in enumerate(refs) if shared.get(q, 0) > 1]
        del r['ends']
    assert ids
    out = dict(version=1, attribution='© OpenStreetMap contributors (ODbL)',
               coordinates=dict(units='metres', axes=['east', 'south'], originMapMetres=[ox, oy]), roads=roads, carParks=lots, treeRows=rows, points=points)
    text = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    SCENE.write_text(text.replace('{"osmId"', '\n{"osmId"') + '\n', encoding='utf-8')
    return out


# ---------------------------------------------------------------- the layout

class Grid:
    """Circles already taken, to keep things from overlapping."""

    def __init__(self, cell=8.0):
        self.cell, self.c = cell, {}

    def key(self, p):
        return int(p[0] // self.cell), int(p[1] // self.cell)

    def add(self, p, r):
        self.c.setdefault(self.key(p), []).append((p[0], p[1], r))

    def free(self, p, r):
        a, b = self.key(p)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for x, y, q in self.c.get((a + i, b + j), ()):
                    if (x - p[0]) ** 2 + (y - p[1]) ** 2 < (r + q) ** 2:
                        return False
        return True


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)) if l2 else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


class Segments:
    def __init__(self, cell=40.0):
        self.cell, self.g = cell, {}

    def add(self, a, b, w, owner):
        c = self.cell
        for i in range(int((min(a[0], b[0]) - 20) // c), int((max(a[0], b[0]) + 20) // c) + 1):
            for j in range(int((min(a[1], b[1]) - 20) // c), int((max(a[1], b[1]) + 20) // c) + 1):
                self.g.setdefault((i, j), []).append((a, b, w, owner))

    def near(self, p):
        return self.g.get((int(p[0] // self.cell), int(p[1] // self.cell)), ())


def in_ring(p, r):
    c, j = False, len(r) - 1
    for i in range(len(r)):
        if (r[i][1] > p[1]) != (r[j][1] > p[1]) and p[0] < (r[j][0] - r[i][0]) * (p[1] - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]:
            c = not c
        j = i
    return c


def decode(text, q):
    """Outlines of data/torino.json (the encoding of tools/build_map.py)."""
    pts, i, x, y = [], 0, 0, 0

    def num():
        nonlocal i
        r = s = 0
        while True:
            b = ord(text[i]) - 63
            i += 1
            r |= (b & 0x1f) << s
            s += 5
            if b < 0x20:
                return ~(r >> 1) if r & 1 else r >> 1
    while i < len(text):
        x += num()
        y += num()
        pts.append((x * q, y * q))
    return pts


def cross_ways(zebras, walks, nodes, streets, things, built):
    """Ways across the streets: from a sidewalk, over one zebra or several with islands between them, to another sidewalk."""
    strips = Segments()
    for n, (i, j, *offsets) in enumerate(walks):
        a, b = nodes[i], nodes[j]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for side, o in zip((1, -1), offsets):
            if o:
                q = (-d[1] * side * o, d[0] * side * o)
                strips.add((a[0] + q[0], a[1] + q[1]), (b[0] + q[0], b[1] + q[1]), 0, (n, side))

    def free(a, b):
        steps = max(1, int(math.dist(a, b) / 0.5))
        trouble = 0
        for k in range(steps + 1):
            p = (a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
            if built(p) or any(seg_dist(p, u, v) < w / 2 - 0.3 for u, v, w, _o in streets.near(p)):
                return False
            trouble += not things.free(p, 0.2)
        return trouble <= 1

    def kerb(z, t):
        p, d, w, _lit = zebras[z]
        return (p[0] - d[1] * t * (w / 2 + 0.7), p[1] + d[0] * t * (w / 2 + 0.7))

    links, ends = {}, {}
    for z in range(len(zebras)):
        for t in (1, -1):
            k = kerb(z, t)
            ends.setdefault((int(k[0] // 16), int(k[1] // 16)), []).append((z, t))
            best = (14.0, None)
            for a, b, _w, owner in set(strips.near(k)):
                length = math.dist(a, b)
                d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
                u = max(0.0, min(length, (k[0] - a[0]) * d[0] + (k[1] - a[1]) * d[1]))
                at = (a[0] + d[0] * u, a[1] + d[1] * u)
                if math.dist(at, k) < best[0] and free(at, k):
                    best = (math.dist(at, k), (*owner, round(u, 1)))
            links[z, t] = best[1]
    ways, done = [], set()
    for z in range(len(zebras)):
        for t in (1, -1):
            if not links[z, t]:
                continue
            path, at = [[z, -t]], (z, -t)  # entered from the side t, left on the other
            while not links[at] and len(path) < 5:
                k, out = kerb(*at), (-zebras[at[0]][1][1] * at[1], zebras[at[0]][1][0] * at[1])
                best = (16.0, None)
                cell = int(k[0] // 16), int(k[1] // 16)
                for other, side in [e for i in (-1, 0, 1) for j in (-1, 0, 1) for e in ends.get((cell[0] + i, cell[1] + j), ())]:
                    way = (zebras[other][1][1] * side, -zebras[other][1][0] * side)
                    to = kerb(other, side)
                    if (other not in [p[0] for p in path] and way[0] * out[0] + way[1] * out[1] > 0.7
                            and math.dist(to, k) < best[0] and free(k, to)):
                        best = (math.dist(to, k), (other, -side))
                if not best[1]:
                    break
                at = best[1]
                path.append(list(at))
            key = frozenset(p[0] for p in path)
            if links[at] and key not in done and links[at][:2] != links[z, t][:2]:
                done.add(key)
                ways.append([*links[z, t], *links[at], path])
    used = sorted({p[0] for way in ways for p in way[6]})
    index = {z: n for n, z in enumerate(used)}
    rows = [[round(zebras[z][0][0], 2), round(zebras[z][0][1], 2), round(math.degrees(math.atan2(zebras[z][1][1], zebras[z][1][0])) % 360, 1),
             round(zebras[z][2], 2), 1 if zebras[z][3] else 0] for z in used]
    return rows, [[*way[:6], [[index[z], t] for z, t in way[6]]] for way in ways]


TABLE = (0.83, 0.42)  # half of a table with its two chairs: along the line of the chairs, across


def standing_places(walks, graph, streets, tracks, things, built, places):
    """Where people stand together and where the bars put their tables: off the strip where the others walk (docstring above)."""
    strips, driven = Segments(), Segments()
    for i, j, k in graph['edges']:  # where the traffic drives: not always as wide as the road that is drawn
        driven.add(graph['nodes'][i], graph['nodes'][j], road_width(graph['streets'][k]['class'], graph['streets'][k]['lanes'] or 0), None)
    for i, j, *offsets in walks:
        a, b = graph['nodes'][i], graph['nodes'][j]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for s, o in zip((1, -1), offsets):
            if o:
                strips.add((a[0] - d[1] * s * o, a[1] + d[0] * s * o), (b[0] - d[1] * s * o, b[1] + d[0] * s * o), 0, None)
    taken = Grid()

    def room(p, r, strip=0.45):
        """A circle on a sidewalk, with nothing in it, that nobody walks through."""
        return (things.free(p, r) and taken.free(p, r) and not any(built((p[0] + r * x, p[1] + r * y)) for x, y in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
                and not any(seg_dist(p, a, b) < w / 2 + r + 0.15 for where in (streets, driven) for a, b, w, _o in where.near(p))
                and not any(seg_dist(p, a, b) < r + 1.5 for a, b, _w, _o in tracks.near(p))
                and not any(seg_dist(p, a, b) < r + strip for a, b, _w, _o in strips.near(p)))
    shops = json.loads(SHOPS.read_text(encoding='utf-8'))['shops']
    doors = []
    for s in shops:
        x = sum(s['front']) / 2
        doors.append(tuple(s['corner'][k] + s['right'][k] * x for k in (0, 1)))
    for s, door in zip(shops, doors):  # one goes in and out
        for k in (0.5, 1.5, 2.5):
            taken.add((door[0] + s['out'][0] * k, door[1] + s['out'][1] * k), 0.75)
    tables, groups = [], []
    for n, (s, door) in enumerate(zip(shops, doors)):
        if s['sells'] not in ('coffee', 'icecream', 'meal', 'cake'):
            continue
        right, out, width = s['right'], s['out'], s['size'][0]
        mine, angle = [], round(math.degrees(math.atan2(right[1], right[0])) % 360, 1)
        for deep in (0.62, 1.75):
            x = TABLE[0]
            while x <= width - TABLE[0] and len(mine) < 4:
                p = [s['corner'][k] + right[k] * x + out[k] * deep for k in (0, 1)]
                if all(room((p[0] + right[0] * t, p[1] + right[1] * t), TABLE[1], 0.35) for t in (-0.45, 0, 0.45)):
                    mine.append(p)
                    x += 2 * TABLE[0] + 0.25
                else:
                    x += 0.1
        for p in mine:
            for t in (-0.45, 0, 0.45):
                taken.add((p[0] + right[0] * t, p[1] + right[1] * t), TABLE[1])
            tables.append([round(p[0], 2), round(p[1], 2), angle, n, int(seg_dist(p, s['corner'], [s['corner'][k] + right[k] * width for k in (0, 1)]) > 1.2)])
        # those who chat, or smoke, in front of it
        spot = next((p for deep in (1.0, 1.5, 2.0, 2.6, 3.2, 4.0) for x in (0.8, width - 0.8, -0.9, width + 0.9)
                     for p in [[s['corner'][k] + right[k] * x + out[k] * deep for k in (0, 1)]] if room(p, 0.8)), None)
        if spot:
            taken.add(spot, 0.8)
            groups.append([round(spot[0], 2), round(spot[1], 2), angle, 1, -1])
    # the gates of the schools are where their models want no parked cars
    for name, place in places.items():
        rooms = [row[5] // 10 for key, rows in place['instances'].items() if key.startswith('SM_Room_Chair') for row in rows if len(row) > 6]
        if not name.startswith('SM_School_') or not rooms:
            continue
        stage = max(set(rooms), key=rooms.count)
        for x, y, _r in place['keepClear']:
            ways = [(seg_dist((x, y), a, b) - w / 2, a, b) for a, b, w, _o in streets.near((x, y))]
            if not ways or min(ways)[0] > 20:
                continue
            _far, a, b = min(ways)
            length = math.dist(a, b)
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            side = 1 if (a[0] - x) * -d[1] + (a[1] - y) * d[0] > 0 else -1
            out = (-d[1] * side, d[0] * side)  # towards the street
            spots = sorted((math.hypot(u, v), x + d[0] * u + out[0] * v, y + d[1] * u + out[1] * v)
                           for u in (k * 0.5 for k in range(-28, 29)) for v in (k * 0.5 for k in range(1, 40)))
            mine = 0
            for _far, e, s in spots:
                if mine < 7 and room((e, s), 0.8, 0.3):
                    taken.add((e, s), 0.95)
                    groups.append([round(e, 2), round(s, 2), round(math.degrees(math.atan2(d[1], d[0])) % 360, 1), 2, stage])
                    mine += 1
    # anywhere else, a place every forty metres or so
    chats = Grid(24.0)
    for g in groups:
        chats.add(g[:2], 20.0)
    for i, j, *offsets in walks:
        a, b = graph['nodes'][i], graph['nodes'][j]
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        for s, o in zip((1, -1), offsets):
            for u in range(8, int(length) - 7, 4):
                for more in (1.3, -1.3, 1.8, 2.6) if o else ():
                    p = (a[0] + d[0] * u - d[1] * s * (o + more), a[1] + d[1] * u + d[0] * s * (o + more))
                    if chats.free(p, 20.0) and room(p, 0.8):
                        chats.add(p, 20.0)
                        taken.add(p, 0.8)
                        groups.append([round(p[0], 2), round(p[1], 2), round(math.degrees(math.atan2(d[1], d[0])) % 360, 1), 0, -1])
                        break
    return groups, tables


def layout(scene):
    rnd = random.Random(1982)
    game = gameplay()
    ox, oy = scene['coordinates']['originMapMetres']
    out = {}

    def put(model, p, angle, scale=None):
        row = [round(p[0], 2), round(p[1], 2), round(math.degrees(angle) % 360, 1)]
        out.setdefault(model, []).append(row + ([round(scale, 2)] if scale else []))
    cars = Grid()
    blocked = Grid(16.0)  # junctions, crossings, stops
    tracks, streets = Segments(), Segments()
    for line in game['tramTracks']:
        for a, b in zip(line, line[1:]):
            tracks.add(a, b, 0, None)
    town = json.loads((ROOT / 'data' / 'torino.json').read_text(encoding='utf-8'))
    gone = [b['at'] for b in json.loads(REMOVED.read_text(encoding='utf-8'))['buildings']]
    houses = {}
    for b in town['B']:
        ring = [(x - ox, y - oy) for x, y in decode(b[2], town['qb'])]
        if any(in_ring(p, ring) for p in gone):
            continue
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        for i in range(int(min(xs) // 40), int(max(xs) // 40) + 1):
            for j in range(int(min(ys) // 40), int(max(ys) // 40) + 1):
                houses.setdefault((i, j), []).append(ring)

    def built(p):
        return any(in_ring(p, r) for r in houses.get((int(p[0] // 40), int(p[1] // 40)), ()))
    roads = [r for r in scene['roads'] if not r['bridge']]
    for n, r in enumerate(roads):
        r['w'] = road_width(r['cls'], r['lanes'])
        for a, b in zip(r['pts'], r['pts'][1:]):
            streets.add(a, b, r['w'], n)
        for k in r['junctions']:
            blocked.add(r['pts'][k], 5.5)
        for k, what, _x in r['marks']:
            blocked.add(r['pts'][k], 3.5 if what == 'crossing' else 1.0)
    for s in game['busStops'] + game['tramStops']:
        blocked.add(s['position'], 9.0)

    # where the game's traffic drives (Transit/CityTraffic): the lanes of its road graph, kept free of parked cars
    lanes_ = Segments()
    graph = game['roadGraph']
    for i, j, k in graph['edges']:
        a, b, street = graph['nodes'][i], graph['nodes'][j], graph['streets'][k]
        length = math.dist(a, b)
        if length < 0.1:
            continue
        w = road_width(street['class'], street['lanes'] or 0)
        usable = max(1.0, w / 2 - (2.1 if w >= 9 else 1.3))
        if not street['oneway']:
            offsets = [min(3.5, max(1.0, usable / 2))]
        else:
            offsets = [usable / 2, -usable / 2] if usable > 3 else [0]
        for o in offsets:
            sx, sy = -(b[1] - a[1]) / length * o, (b[0] - a[0]) / length * o
            lanes_.add((a[0] + sx, a[1] + sy), (b[0] + sx, b[1] + sy), 0, None)

    def clear(p, n, reach):
        """Away from the tram tracks, the other roads and the houses."""
        if any(seg_dist(p, a, b) < reach + 1.5 for a, b, _w, _o in tracks.near(p)):
            return False
        if any(o != n and seg_dist(p, a, b) < w / 2 + 0.4 for a, b, w, o in streets.near(p)):
            return False
        return not built(p)

    # places of the art track with their own trees, benches, lamps (art/placements.json)
    named_places = json.loads(PLACES.read_text(encoding='utf-8')).get('props', {})
    places = named_places.values()

    def dressed(p):
        return any(in_ring(p, r) or min(seg_dist(p, a, b) for a, b in zip(r, r[1:] + r[:1])) < 3.0 for r in (i['instead'] for i in places if 'instead' in i))
    for place in places:  # driveways and entrances: no parked cars in front of them
        for x, y, r in place.get('keepClear', ()):
            blocked.add((x, y), r)
    # rows of trees, before the cars: these must leave them free
    trunks = Grid()
    for t in game['streetFurniture']['trees']:
        trunks.add(t['position'], 2.0)
    named = [(graph['nodes'][i], graph['nodes'][j], graph['streets'][k]['name']) for i, j, k in graph['edges']
             if graph['streets'][k]['name'] in STREET_TREES]

    def known(p):
        """The species of the street this tree stands in, if a source gives it."""
        near = [(seg_dist(p, a, b), a, b, name) for a, b, name in named]
        d, a, b, name = min(near, default=(99, None, None, None))
        if d > 22:
            return None
        sides, middle = STREET_TREES[name]

        def side(a, b):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        along = (b[0] - a[0], b[1] - a[1])
        for e, u, v, other in near:  # a carriageway of the same street on the other side: this is the middle
            same = 1 if (v[0] - u[0]) * along[0] + (v[1] - u[1]) * along[1] > 0 else -1
            if middle and other == name and e < 22 and side(u, v) * same * side(a, b) < 0:
                return middle
        return sides
    for number_, (genus, pts) in enumerate(scene['treeRows']):
        run = 1.0
        own = random.Random(number_)  # one species for the whole row
        drawn = own.choices(list(CITY_TREES), list(CITY_TREES.values()))[0]
        for a, b in zip(pts, pts[1:]):
            length = math.dist(a, b)
            if length < 0.3:
                continue
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            while run < length:
                p = (a[0] + d[0] * run, a[1] + d[1] * run)
                run += 8.0
                main = any(roads[o]['cls'] == 'P' and seg_dist(p, u, v) < w / 2 + 12 for u, v, w, o in streets.near(p))
                for u, v, w, _o in streets.near(p):  # the export's roads can be wider than the real ones
                    gap = w / 2 + 0.7 - seg_dist(p, u, v)
                    if gap > 0:
                        k = math.dist(u, v) or 1
                        nrm = (-(v[1] - u[1]) / k, (v[0] - u[0]) / k)
                        side = 1 if (p[0] - u[0]) * nrm[0] + (p[1] - u[1]) * nrm[1] >= 0 else -1
                        p = (p[0] + nrm[0] * side * gap, p[1] + nrm[1] * side * gap)
                if (built(p) or not trunks.free(p, 1.5) or any(seg_dist(p, u, v) < w / 2 + 0.3 for u, v, w, _o in streets.near(p))
                        or any(seg_dist(p, u, v) < 2.2 for u, v, _w, _o in tracks.near(p)) or not blocked.free(p, 0.3)):
                    continue
                trunks.add(p, 1.5)
                cars.add(p, 0.35)
                species = genus if genus in TREES else known(p) or ('Platanus' if main else drawn)
                tree = (own.choice(TREES[species]), p, rnd.uniform(0, 6.283), rnd.uniform(0.75, 1.15))
                if not dressed(p):
                    put(*tree)
            run -= length

    models, vans = car_shares(), []

    def park(p, angle, n, length, front_free=None):
        ends = [(p[0] + math.cos(angle) * k, p[1] + math.sin(angle) * k) for k in (-1.35, 0, 1.35)]
        if not all(cars.free(e, 0.86) for e in ends) or not blocked.free(p, 1.5) or not all(clear(e, n, 1.0) for e in ends):
            return False
        if any(seg_dist(e, a, b) < 1.85 for e in ends for a, b, _w, _o in lanes_.near(e)):
            return False
        for e in ends:
            cars.add(e, 0.86)
        if rnd.random() < TAKEN:
            model, paint = rnd.choices(list(models), list(models.values()))[0], rnd.choice(PAINTS)
            if model == 'SM_Car_Van':
                if length < 3.3 or any(math.dist(p, q) < 6 for q in vans):
                    model = 'SM_Car_Supermini'  # too long for a place across the kerb, or for two in a row
                else:
                    vans.append(p)
                    paint = PAINTS[0] if len(vans) % 4 else paint
            put(model + '|' + paint, (p[0] + rnd.gauss(0, 0.06), p[1] + rnd.gauss(0, 0.06)),
                angle + rnd.gauss(0, 0.018) + (math.pi if rnd.random() < 0.12 and length < 4 else 0))
        return True

    for n, r in enumerate(roads):
        pts, w = r['pts'], r['w']
        for side, (where, how, paid) in r['parking'].items():
            s = 1 if side == 'right' else -1
            parallel = how not in ('diagonal', 'perpendicular')
            step = 5.3 if parallel else 3.3 if how == 'diagonal' else 2.6
            # narrow streets of the export: half on the kerb, so a car can still drive through
            depth = (1.0 if w >= 9 else 0.3) if parallel else 2.0
            off = {'lane': w / 2 - depth, 'half': w / 2, 'kerb': w / 2 + depth + 0.15}[where]
            if not parallel and where == 'lane' and w < 10:
                off = w / 2 + 0.6  # no room on the narrow carriageway of the export
            run = step / 2
            for a, b in zip(pts, pts[1:]):
                length = math.dist(a, b)
                if length < 0.5:
                    continue
                d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
                right = (-d[1], d[0])
                along = math.atan2(d[1], d[0])
                while run < length:
                    p = (a[0] + d[0] * run + right[0] * s * off, a[1] + d[1] * run + right[1] * s * off)
                    turn = 0 if parallel else s * (math.pi / 4 if how == 'diagonal' else math.pi / 2)
                    face = along + turn if s > 0 or r['oneway'] or not parallel else along + math.pi
                    if park(p, face, n, step) and paid and parallel and where == 'lane':
                        q = off - 1.15
                        put('SM_Road_Line_Blue', (a[0] + d[0] * run + right[0] * s * q, a[1] + d[1] * run + right[1] * s * q), along)
                    run += step
                run -= length
    # car parks: double rows across the longest side
    for ring in scene['carParks']:
        a, b = max(zip(ring, ring[1:]), key=lambda e: math.dist(*e))
        length = math.dist(a, b)
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        m = (-d[1], d[0])
        c = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
        us = [(p[0] - c[0]) * d[0] + (p[1] - c[1]) * d[1] for p in ring]
        vs = [(p[0] - c[0]) * m[0] + (p[1] - c[1]) * m[1] for p in ring]
        v, row = min(vs) + 2.8, 0
        while v < max(vs) - 2.0:
            u = min(us) + 1.6
            while u < max(us) - 1.4:
                p = (c[0] + d[0] * u + m[0] * v, c[1] + d[1] * u + m[1] * v)
                face = math.atan2(m[1], m[0]) + (math.pi if row % 2 == 0 else 0)
                tips = [(p[0] + math.cos(face) * k, p[1] + math.sin(face) * k) for k in (-2.2, 2.2)]
                if all(in_ring(t, ring) for t in tips):
                    park(p, face, None, 2.6)
                u += 2.6
            v += 5.4 if row % 2 else 11.0
            row += 1
    # dashed lines between the lanes of the main roads (mapped lanes; two-way roads: at least the middle one)
    for n, r in enumerate(roads):
        lanes = r['lanes'] or (1 if r['oneway'] else 2)
        if lanes < 2 or r['cls'] == 'V' or (r['cls'] == 'R' and not r['lanes']):
            continue
        if sum(math.dist(a, b) for a, b in zip(r['pts'], r['pts'][1:])) < 40:
            continue  # short links inside the junctions
        w = min(r['w'], lanes * 3.3)
        run = 2.0
        for a, b in zip(r['pts'], r['pts'][1:]):
            length = math.dist(a, b)
            if length < 0.5:
                continue
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            while run < length:
                for i in range(1, lanes):
                    o = (i / lanes - 0.5) * w
                    p = (a[0] + d[0] * run - d[1] * o, a[1] + d[1] * run + d[0] * o)
                    if blocked.free(p, 4.0) and clear(p, n, 0.2):
                        put('SM_Road_Dash', p, math.atan2(d[1], d[0]))
                run += 7.5
            run -= length
    # crossings and traffic lights
    seen, lights, zebras = Grid(), Grid(), []

    def frame(r, k):
        pts = r['pts']
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        length = math.dist(a, b) or 1
        return pts[k], ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    for n, r in enumerate(roads):
        for k, what, info in r['marks']:
            p, d = frame(r, k)
            right, half = (-d[1], d[0]), r['w'] / 2
            along = math.atan2(d[1], d[0])
            if what == 'crossing':
                if not seen.free(p, 1.2):
                    continue
                seen.add(p, 1.2)
                zebras.append((p, d, r['w'], info))
                count = int((r['w'] - 0.5) // 1.0)
                for i in range(count):
                    o = (i - (count - 1) / 2) * 1.0
                    q = (p[0] + right[0] * o, p[1] + right[1] * o)
                    if not any(seg_dist(q, a, b) < 1.0 for a, b, _w, _o in tracks.near(q)):
                        put('SM_Road_Stripe', q, along)
                if info and r['w'] >= 9:
                    for s in (-1, 1):  # railings on both sides of the crossing, along the kerb
                        for t in (-1, 1):
                            q = (p[0] + right[0] * s * (half + 0.45) + d[0] * t * 3.1, p[1] + right[1] * s * (half + 0.45) + d[1] * t * 3.1)
                            if cars.free(q, 0.8) and lights.free(q, 0.8) and clear(q, n, 0.8):
                                put('SM_Barrier_Turin', q, along + math.pi / 2)
            elif what == 'signals':
                ways = {'forward': (1,), 'backward': (-1,)}.get(info, (1,) if r['oneway'] else (1, -1))
                for g in ways:  # g = 1: for the cars that follow the way's direction
                    for s in ((1, -1) if r['oneway'] and r['w'] >= 10 else (1,)):
                        q = (p[0] + right[0] * g * s * (half + 0.55), p[1] + right[1] * g * s * (half + 0.55))
                        if lights.free(q, 0.6) and clear(q, n, 0.3):
                            lights.add(q, 0.6)
                            put('SM_TrafficLight_Turin', q, along + (math.pi if g > 0 else 0))

    def to_street(p):
        best = min(((seg_dist(p, a, b), a, b, w) for a, b, w, _o in streets.near(p)), default=None, key=lambda e: e[0])
        if not best:
            return 0.0, 99.0
        _d, a, b, w = best
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
        return math.atan2(a[1] + t * dy - p[1], a[0] + t * dx - p[0]), best[0] - w / 2
    for kind, model in (('toret', 'SM_Toret'), ('bollard', 'SM_Bollard_Stone'), ('container', 'SM_Dumpster')):
        for p in scene['points'][kind]:
            angle, gap = to_street(p)
            if gap < 0.6 and kind != 'bollard':  # mapped on the carriageway: onto the sidewalk
                p = [p[0] - math.cos(angle) * (0.9 - gap), p[1] - math.sin(angle) * (0.9 - gap)]
            put(model, p, angle)
            if kind == 'container':  # they stand in rows of three
                for k in (-1, 1):
                    put(model, (p[0] - math.sin(angle) * 1.6 * k, p[1] + math.cos(angle) * 1.6 * k), angle)
    for place in places:
        for model, rows_ in place['instances'].items():
            out.setdefault(model, []).extend(rows_)
    # street lamps, one side after the other: OpenStreetMap maps only a few dozen in the whole district
    poles = Grid(20.0)
    lamp_rows = [t['position'] for t in game['streetFurniture']['streetLamps']]
    lamp_rows += [row for k, v in out.items() if k.startswith('SM_Lamp') for row in v]
    for row in lamp_rows:
        poles.add(row[:2], 9.0)
    solid = Grid()
    for key, rows_ in out.items():
        if not key.startswith(('SM_Car', 'SM_Road', 'SM_Room')):
            for row in rows_:
                solid.add(row[:2], 0.7)
    for n, r in enumerate(roads):
        pts, side, run = r['pts'], 1, LAMP_STEP / 2
        for a, b in zip(pts, pts[1:]):
            length = math.dist(a, b)
            if length < 0.5:
                continue
            d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            while run < length:
                for shift in (0, 2, -2, 4, -4, 6, -6):  # the first free place of the kerb
                    u = run + shift
                    if not 0 <= u <= length:
                        continue
                    o = side * (r['w'] / 2 + 0.55)
                    p = (a[0] + d[0] * u - d[1] * o, a[1] + d[1] * u + d[0] * o)
                    if (poles.free(p, 9.0) and solid.free(p, 0.3) and cars.free(p, 0.2) and trunks.free(p, 0.3) and blocked.free(p, 0.0)
                            and clear(p, n, 0.5) and not dressed(p)):
                        poles.add(p, 9.0)
                        put('SM_Lamp_Turin_A', p, math.atan2(-d[0] * side, d[1] * side))
                        break
                side = -side
                run += LAMP_STEP
            run -= length
    # where people walk: on each side of every street, the free strip nearest to the kerb
    things = Grid()
    for key, rows_ in out.items():
        model = key.split('|')[0]
        if model.startswith('SM_Car'):
            for x, y, a, *more in rows_:
                for k in (-1.3, 0, 1.3) if len(more) < 2 or more[1] > -1 else ():  # not the ones underground
                    things.add((x + math.cos(math.radians(a)) * k, y + math.sin(math.radians(a)) * k), 0.9)
        elif not model.startswith('SM_Road'):
            for x, y, *_r in rows_:
                things.add((x, y), 0.35 if model != 'SM_Dumpster' else 0.8)
    for kind in ('trees', 'benches', 'wasteBins', 'streetLamps'):
        for t in game['streetFurniture'][kind]:
            things.add(t['position'], 0.5)
    walks, done = [], set()
    for i, j, k in graph['edges']:
        if (min(i, j), max(i, j)) in done:
            continue
        done.add((min(i, j), max(i, j)))
        a, b, street = graph['nodes'][i], graph['nodes'][j], graph['streets'][k]
        length = math.dist(a, b)
        if length < 1:
            continue
        d = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        w = road_width(street['class'], street['lanes'] or 0)
        sides = []
        for s in (1, -1):
            best = (0.12, 0)  # at most 12% of the way in trouble
            for step in range(16):
                o = w / 2 + 0.9 + 0.35 * step
                at = [(a[0] + d[0] * u - d[1] * s * o, a[1] + d[1] * u + d[0] * s * o)
                      for u in (2.0 + q * 1.5 for q in range(max(1, int((length - 4) / 1.5))))]
                trouble = sum(1.0 for p in at if not things.free(p, 0.28)) + sum(3.0 for p in at if built(p))
                trouble += sum(1.0 for p in at if any(seg_dist(p, u, v) < q / 2 + 0.2 for u, v, q, _o in streets.near(p)))
                score = trouble / len(at) + 0.004 * step
                if score < best[0]:
                    best = (score, round(o, 2))
            sides.append(best[1])
        if any(sides):
            walks.append([i, j, *sides])
    zebras, crossings = cross_ways(zebras, walks, graph['nodes'], streets, things, built)
    groups, tables = standing_places(walks, graph, streets, tracks, things, built, named_places)
    # past the edge of the map the city has no streets nor buildings: only the trees stay, as a horizon, and what lines the drawn roads
    edge = town['clip']
    west, north, east, south = edge[0] - ox, edge[1] - oy, edge[2] - ox, edge[3] - oy
    drawn = Grid(16.0)
    for i, j, _k in graph['edges']:
        a, b = graph['nodes'][i], graph['nodes'][j]
        for q in range(int(math.dist(a, b) / 10) + 1):
            t = min(1.0, q * 10 / max(math.dist(a, b), 0.1))
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if not (west < p[0] < east and north < p[1] < south):
                drawn.add(p, 14.0)
    for key in [k for k in out if not k.startswith('SM_Tree')]:
        out[key] = [row for row in out[key] if (west < row[0] < east and north < row[1] < south) or not drawn.free(row, 0.0)]
        if not out[key]:
            del out[key]
    result = dict(version=1, attribution=scene['attribution'], coordinates=scene['coordinates'],
                  angle='degrees from east towards south: direction of the front of the model',
                  walks=walks, zebras=zebras, crossings=crossings, groups=groups, tables=tables, lights=[row for place in places for row in place.get('lights', ())],
                  stands=[row for place in places for row in place.get('stands', ())],
                  instances={k: sorted(v) for k, v in sorted(out.items())})
    SCATTER.write_text(json.dumps(result, separators=(',', ':'), ensure_ascii=False).replace('"SM_', '\n"SM_') + '\n', encoding='utf-8')
    return result


def main():
    args = sys.argv[1:]
    if '--layout' in args:
        scene = json.loads(SCENE.read_text(encoding='utf-8'))
    else:
        scene = extract(args[0] if args else ROOT / '.osm-cache')
    result = layout(scene)
    total = {}
    for k, v in result['instances'].items():
        total[k.split('|')[0]] = total.get(k.split('|')[0], 0) + len(v)
    print(len(result['walks']), 'streets with room to walk')
    print('street scene:', ', '.join('{} {}'.format(v, k) for k, v in total.items()))


if __name__ == '__main__':
    main()
