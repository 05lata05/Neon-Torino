"""Catalogue of every building of the game area, to study and model its real facades one by one.

    python art/tools/study_facades.py <folder with the OSM tiles of tools/fetch_osm.py> [--photos]

Writes art/refs/Santa_Rita_Facades/catalog.json (one building per line) and STUDY.md beside it (the totals and what every
field means). Buildings, streets, addresses, levels and colours come from OpenStreetMap (ODbL); where OSM has no level
count, the one of data/torino.json is taken: it comes from the heights of Arpa Piemonte (CC BY 2.5). Coordinates are metres
[east, south] from the export's origin. What other studies saw on photos is read from every seen_*.json of the same folder
and merged by OSM id, else by address; the script also runs with none. Standard library only, not Blender.

--photos: NOT TRIED. With a token of the official Mapillary API v4 in the environment variable MAPILLARY_TOKEN, stores for
every front the IDs of the 3 most recent pictures taken 6-35 m in front of it and looking at it. No token was available: no
request was ever sent, only choose_photos() was checked, on made-up cameras. It does not check that the view is free (trees,
vehicles, another building). Later runs without --photos keep the IDs already stored.

Chosen here, not in the data: a wall is a front when a street passes within REACH metres, roughly parallel to it and with
no building in between (REACH_ADDRESS for the street of the building's own address); garages do not hide the building behind them; a tiny building=yes or service counts as minor.
"""
import glob
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'art' / 'refs' / 'Santa_Rita_Facades'
LAT, LON, KX, KY = 45.0571, 7.6282, 78653.96734960107, 111132  # as in tools/build_map.py
ORIGIN = (1468, 1174)  # the export's origin in map metres
CLIP = (500, 400, 3180, 3120)  # the game area in map metres, CLIP of tools/build_map.py
AROUND = 60  # metres outside the area whose buildings still hide walls and take addresses
REACH = 35  # metres from a wall to the axis of the street it faces
REACH_ADDRESS = 60  # the same, for the street of the building's own address
PARTY = 1.0  # a neighbour closer than this shares the wall
NEAR_ADDRESS = 6
CELL = 25
MINOR = ('garage', 'garages', 'roof', 'shed', 'kiosk', 'carport', 'hut', 'guardhouse')
STREETS = ('primary', 'secondary', 'tertiary', 'trunk', 'residential', 'unclassified', 'living_street', 'pedestrian', 'service',
           'primary_link', 'secondary_link', 'tertiary_link', 'trunk_link')
TAGS = dict(name='name', colour='building:colour', material='building:material', roof='roof:shape', roof_colour='roof:colour',
            roof_material='roof:material', roof_levels='roof:levels', height='height', year='start_date')
KINDS = dict(r='housing', h='house', c='church', p='public', m='commercial', i='industrial', g='garage', u='unknown')


# ---------------------------------------------------------------- geometry
def area(r):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1])) / 2


def mean(r):
    return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))


def inside(p, ring):
    odd = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            odd = not odd
    return odd


def edge(p, ring):
    return min(distance(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def box(pts, m=0.0):
    return min(p[0] for p in pts) - m, min(p[1] for p in pts) - m, max(p[0] for p in pts) + m, max(p[1] for p in pts) + m


def cells(b):
    return ((i, j) for i in range(int(b[0] // CELL), int(b[2] // CELL) + 1) for j in range(int(b[1] // CELL), int(b[3] // CELL) + 1))


def bearing(dx, dy):
    """Degrees clockwise from north of a direction [east, south]."""
    return math.degrees(math.atan2(dx, -dy)) % 360


def in_area(pts, m=0):
    return any(CLIP[0] - m <= x + ORIGIN[0] <= CLIP[2] + m and CLIP[1] - m <= y + ORIGIN[1] <= CLIP[3] + m for x, y in pts)


# ---------------------------------------------------------------- reading
def read(folder):
    nodes, ways, rels = {}, {}, {}
    files = sorted(glob.glob(str(Path(folder) / 'tile_*.osm')))
    if not files:
        sys.exit(f'no tile_*.osm in {folder}: run tools/fetch_osm.py')
    for f in files:
        for e in ET.parse(f).getroot():
            t = {x.get('k'): x.get('v') for x in e.iter('tag')}
            if e.tag == 'node':
                p = ((float(e.get('lon')) - LON) * KX - ORIGIN[0], (LAT - float(e.get('lat'))) * KY - ORIGIN[1])
                nodes[e.get('id')] = (p, t)
            elif e.tag == 'way':
                ways[e.get('id')] = ([x.get('ref') for x in e.iter('nd')], t)
            elif e.tag == 'relation':
                rels[e.get('id')] = ([(m.get('type'), m.get('ref'), m.get('role')) for m in e.iter('member')], t)
    return nodes, ways, rels


def stitch(ids, nodes, ways):
    """Joins the outer ways of a multipolygon into closed rings."""
    parts = [list(ways[i][0]) for i in ids if i in ways and all(n in nodes for n in ways[i][0])]
    rings = []
    while parts:
        cur = parts.pop(0)
        while cur[0] != cur[-1]:
            for i, s in enumerate(parts):
                if cur[-1] in (s[0], s[-1]):
                    cur += (s if s[0] == cur[-1] else s[::-1])[1:]
                    parts.pop(i)
                    break
            else:
                break
        if cur[0] == cur[-1] and len(cur) > 3:
            rings.append([nodes[n][0] for n in cur[:-1]])
    return rings


def is_building(t):  # the rule of tools/build_map.py
    return t.get('building', 'no') != 'no' and t.get('layer', '0')[:1] != '-' and t.get('location') != 'underground'


def buildings_of(nodes, ways, rels):
    """Every building of the area and just around it, the same footprint mapped twice only once."""
    found = []
    for i, (refs, t) in ways.items():
        if is_building(t) and len(refs) > 3 and refs[0] == refs[-1] and all(n in nodes for n in refs):
            found.append(dict(osm='way ' + i, ids={i}, ring=[nodes[n][0] for n in refs[:-1]], tags=dict(t)))
    for i, (members, t) in rels.items():
        if is_building(t) and t.get('type') == 'multipolygon':
            outer = [m[1] for m in members if m[0] == 'way' and m[2] in ('outer', '')]
            for k, ring in enumerate(stitch(outer, nodes, ways)):
                own = {w for w in outer if w in ways and nodes.get(ways[w][0][0], [None])[0] in ring}
                found.append(dict(osm=f'relation {i}' + (f'#{k + 1}' if k else ''), ids={i} | own, ring=ring, tags=dict(t)))
    result, grid, doubles = [], defaultdict(list), []
    for b in found:
        b['area'] = abs(area(b['ring']))
        if b['area'] < 6 or not in_area(b['ring'], AROUND):
            continue
        c = b['centre'] = mean(b['ring'])
        same = next((o for cell in cells(box([c], 3)) for o in grid[cell]
                     if math.dist(c, o['centre']) < 3 and abs(o['area'] - b['area']) < 0.1 * o['area'] + 2), None)
        if same:
            same['ids'] |= b['ids']
            same['tags'] = {**b['tags'], **same['tags']}
            doubles.append((b['osm'], same['osm']))
            continue
        b['in'] = in_area(b['ring'])
        b['minor'] = b['tags']['building'] in MINOR or b['area'] < 30 and b['tags']['building'] in ('yes', 'service')
        grid[int(c[0] // CELL), int(c[1] // CELL)].append(b)
        result.append(b)
    return result, doubles


def decode(s, q):
    pts, i, p = [], 0, [0, 0]
    while i < len(s):
        for k in (0, 1):
            r = shift = 0
            while True:
                c = ord(s[i]) - 63
                i += 1
                r |= (c & 31) << shift
                shift += 5
                if c < 32:
                    break
            p[k] += ~(r >> 1) if r & 1 else r >> 1
        pts.append((p[0] * q, p[1] * q))
    return pts


# ---------------------------------------------------------------- what the game has
def game_match(buildings, data):
    """Gives every building its index in B of data/torino.json: same outline after the rounding, else the closest twin."""
    rows, exact, grid, left = [], defaultdict(list), defaultdict(list), []
    for i, b in enumerate(data['B']):
        r = decode(b[2], data['qb'])
        c = mean(r)
        rows.append((r, c, abs(area(r))))
        exact[tuple(r)].append(i)
        grid[int(c[0] // CELL), int(c[1] // CELL)].append(i)
    used = {}
    for b in buildings:
        q = []
        for x, y in b['ring']:
            p = tuple(round((v + o) / data['qb']) * data['qb'] for v, o in zip((x, y), ORIGIN))
            if not q or q[-1] != p:
                q.append(p)
        b['row'] = next((i for i in exact.get(tuple(q), ()) if i not in used), None)
        if b['row'] is None:
            left.append(b)
        else:
            used[b['row']] = b
    loose = 0
    for b in left:  # changed in OSM since data/torino.json was made
        c = (b['centre'][0] + ORIGIN[0], b['centre'][1] + ORIGIN[1])
        near = [(math.dist(c, rows[i][1]), i) for cell in cells(box([c], 5)) for i in grid[cell]
                if i not in used and math.dist(c, rows[i][1]) < 5 and abs(rows[i][2] - b['area']) < 0.3 * b['area'] + 10]
        if near:
            b['row'] = min(near)[1]
            used[b['row']] = b
            loose += 1
    return used, loose


def levels_of(t):
    try:
        return max(0, int(float(t.get('building:levels', '0').split(';')[0])))
    except ValueError:
        return 0


def rule_material(data, i, kit):
    """Facade material of tools/facades.mjs. `historic` needs a pitched roof: a low home that the facade kit left out has one."""
    use, kind = data['BF'][i], data['B'][i][1]
    if i in kit:
        return kit[i]
    by_use = dict(c='Church', p='Public', m='Commercial', i='Industrial', g='Garage')
    fixed = {1: 'Church', 3: 'Garage', 2: 'Public', 4: 'Public'}.get(kind) or by_use.get(use.lower())
    if fixed:
        return 'Facade_' + fixed
    historic = use.lower() == 'h' or data['B'][i][0] <= 3
    if use.isupper() and not historic:
        return 'Facade_Block_Brick'
    return pick(decode(data['B'][i][2], data['qb']), ('Historic_Yellow', 'Historic_Ochre', 'Historic_Cream') if historic
                else ('Block_Ochre', 'Block_Yellow', 'Block_Cream', 'Block_Grey', 'Block_Brick'))


def pick(ring, palette):
    x, y = (math.floor(v + 0.5) for v in mean(ring))
    return 'Facade_' + palette[((x * 73856093 ^ y * 19349663) & 0xffffffff) % len(palette)]


def mark_modelled(buildings, data, placements):
    """The models of art/placements.json that stand for a building: by `replaces` (points inside it), by `replacesLandmarks`
    (shapes of L in data/torino.json), or, for the first landmarks, by the generated volume they hide at their own place."""
    lost = []
    for model, l in placements['landmarks'].items():
        points = l.get('replaces') or []
        points = points if points and isinstance(points[0], list) else [points] if points else []
        rings = []
        for name in l.get('replacesLandmarks', ()):
            land = data['L'][name]
            rings += [r['outer'] for r in land['buildings']] if 'buildings' in land else [land['outer']]
        if not points and not rings and l.get('hides'):
            points = [l['at']]
        for p in points:
            # the first landmarks give the place of the model, which may fall on the wall itself
            hit = [b for b in buildings if inside(p, b['ring']) or not l.get('replaces') and edge(p, b['ring']) < 1]
            for b in hit:
                b.setdefault('models', []).append(model)
            if not hit:
                lost.append(f'{model} {p}')
        for r in rings:
            c, size = mean(r), abs(area(r))
            c = (c[0] - ORIGIN[0], c[1] - ORIGIN[1])
            hit = [b for b in buildings if math.dist(c, b['centre']) < 3 and abs(size - b['area']) < 0.15 * size + 5]
            for b in hit:
                b.setdefault('models', []).append(model)
            if not hit:
                lost.append(f'{model} outline at [{c[0]:.0f}, {c[1]:.0f}]')
    return lost


# ---------------------------------------------------------------- fronts
def walls_of(ring):
    """Outline walls as (from, to, outward normal): vertices along an almost straight wall are joined."""
    if area(ring) < 0:
        ring = ring[::-1]
    pts = list(ring)
    i = 0
    while len(pts) > 3 and i < len(pts):
        if distance(pts[i], pts[i - 1], pts[(i + 1) % len(pts)]) < 0.25:
            pts.pop(i)
        else:
            i += 1
    for a, b in zip(pts, pts[1:] + pts[:1]):
        d = math.dist(a, b)
        if d >= 2:
            yield a, b, d, ((b[1] - a[1]) / d, -(b[0] - a[0]) / d)


def fronts_of(b, solid, streets, minor, reach=REACH, only=None):
    """Parts of the outline from which, looking straight out, a street comes before any building; `only`: that street alone."""
    fronts = []
    for a, c, d, n in walls_of(b['ring']):
        t = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
        sweep = box([a, c, (a[0] + n[0] * reach, a[1] + n[1] * reach), (c[0] + n[0] * reach, c[1] + n[1] * reach)], 1)

        def local(p):
            x, y = p[0] - a[0], p[1] - a[1]
            return x * t[0] + y * t[1], x * n[0] + y * n[1]
        blocks, roads = [], []
        keys = list(cells(sweep))
        for s in {s for k in keys for s in solid.get(k, ())}:
            own = s[2] == b['osm']
            if not own and s[2] in minor and not b['minor']:
                continue
            p, q = local(s[0]), local(s[1])
            low = 0.05 if own else -PARTY
            if max(p[1], q[1]) > low and min(p[1], q[1]) < reach and max(p[0], q[0]) > 0 and min(p[0], q[0]) < d:
                blocks.append((p, q, low))
        for s in {s for k in keys for s in streets.get(k, ())}:
            if only is not None and s[2] != only:
                continue
            p, q = local(s[0]), local(s[1])
            if abs(q[1] - p[1]) <= abs(q[0] - p[0]) and max(p[0], q[0]) > 0 and min(p[0], q[0]) < d:
                roads.append((p, q, s[2]))
        if not roads:
            continue
        count = max(1, round(d / 2))
        seen = []
        for k in range(count):
            u = (k + 0.5) * d / count
            wall, road = reach, (reach, None)
            for p, q, low in blocks:
                if (p[0] > u) != (q[0] > u):
                    v = p[1] + (u - p[0]) * (q[1] - p[1]) / (q[0] - p[0])
                    if low < v < wall:
                        wall = v
            for p, q, name in roads:
                if (p[0] > u) != (q[0] > u):
                    v = p[1] + (u - p[0]) * (q[1] - p[1]) / (q[0] - p[0])
                    if 0 < v < road[0]:
                        road = (v, name)
            seen.append(road if road[1] is not None and road[0] < wall and wall > PARTY else None)
        runs, start = [], None
        for k, s in enumerate(seen + [None]):
            if s and start is None:
                start = k
            elif not s and start is not None:
                runs.append([start, k])
                start = None
        joined = []
        for r in runs:  # a hole of up to 2 samples in a front is a junction or a pillar
            if joined and r[0] - joined[-1][1] <= 2:
                joined[-1][1] = r[1]
            else:
                joined.append(r)
        for i, j in joined:
            length = (j - i) * d / count
            if length < 2:
                continue
            hits = [s for s in seen[i:j] if s]
            name = Counter(s[1] for s in hits).most_common(1)[0][0]
            away = sorted(s[0] for s in hits if s[1] == name)
            end = [[round(a[m] + t[m] * k * d / count, 1) for m in (0, 1)] for k in (i, j)]
            fronts.append({'from': end[0], 'to': end[1], 'length': round(length, 1), 'faces': round(bearing(*n)) % 360,
                           'street': name or None, 'distance': round(away[len(away) // 2], 1)})
    return fronts


def street_lines(nodes, ways):
    grid = defaultdict(list)
    for refs, t in ways.values():
        kind = t.get('highway')
        if kind not in STREETS or t.get('area') == 'yes' or t.get('tunnel', 'no') != 'no' or t.get('layer', '0')[:1] == '-':
            continue
        if kind in ('service', 'pedestrian') and 'name' not in t:  # driveways and courtyards
            continue
        pts = [nodes[n][0] for n in refs if n in nodes]
        for a, b in zip(pts, pts[1:]):
            for c in cells(box([a, b])):
                grid[c].append((a, b, t.get('name', '')))
    return grid


# ---------------------------------------------------------------- addresses
SHORT = {'v': 'via', 'c': 'corso', 'cso': 'corso', 'pza': 'piazza', 'pzza': 'piazza', 'pz': 'piazza', 'ple': 'piazzale', 'vle': 'viale',
         'lgo': 'largo', 'str': 'strada'}
SAINTS = ('s', 'san', 'santa', 'sant', 'santo', 'sta', 'sto')


def street_key(s):
    s = unicodedata.normalize('NFKD', s.lower().replace('’', "'")).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(c|p|v|l)\.\s?(so|zza|za|le|go)\b', r'\1\2', s)
    words = re.sub(r"[^a-z0-9]+", ' ', s).split()
    return ' '.join([SHORT.get(words[0], words[0])] + ['san' if w in SAINTS else w for w in words[1:]]) if words else ''


def number_key(s):
    """'12 / A' and '12a' are the same door, '170/4' stays itself, a staircase ('scala B') is dropped,
    an inner building ('2 int. 46') is not."""
    s = re.sub(r'\b(scala|sc\.).*', '', s.lower())
    s = re.sub(r'\s+', '', re.sub(r'\b(interno|int\b\.?)', 'int', s))
    return re.sub(r'[/-](?=[a-z])', '', s)


def number_order(s):
    m = re.match(r'\d+', s)
    return (int(m[0]) if m else 99999, s)


def split_address(text):
    """'c.so Orbassano 120/A-124, angolo via Gorizia' -> street, [numbers]."""
    text = re.split(r'\b(?:angolo|ang\.|corner|at the corner|,?\s*(?:10\d{3})\b|torino|turin)', text, flags=re.I)[0].strip(' ,;')
    m = re.match(r"^(.*?[^\d\s,])[\s,]+(?:n\.?\s*|civico\s*)?(\d.*)$", text)
    if not m:
        return street_key(text), []
    numbers = []
    for part in re.split(r'\s*(?:,|;|\+|&|\be\b(?!$)|\band\b)\s*', m[2]):
        r = re.match(r'^(\d+)\s*/?\s*[a-z]?\s*[-–]\s*(\d+)\s*/?\s*[a-z]?$', part, flags=re.I)
        if r and 0 < int(r[2]) - int(r[1]) <= 40:
            step = 2 if (int(r[2]) - int(r[1])) % 2 == 0 else 1  # one side of the street
            numbers += [str(k) for k in range(int(r[1]), int(r[2]) + 1, step)]
        elif part:
            numbers.append(number_key(part))
    return street_key(m[1]), numbers


def give_addresses(buildings, nodes):
    grid, left = defaultdict(list), 0
    for b in buildings:
        b['doors'] = defaultdict(set)
        for c in cells(box(b['ring'], NEAR_ADDRESS)):
            grid[c].append(b)
        t = b['tags']
        if 'addr:street' in t and 'addr:housenumber' in t:
            b['doors'][t['addr:street'].strip(' ,')] |= {n.strip() for n in re.split('[;,]', t['addr:housenumber'])}
    for p, t in nodes.values():
        if 'addr:housenumber' not in t or not (t.get('addr:street') or t.get('addr:place')) or not in_area([p], AROUND):
            continue
        near = []
        for b in grid.get((int(p[0] // CELL), int(p[1] // CELL)), ()):
            d = 0 if inside(p, b['ring']) else edge(p, b['ring'])
            if d <= NEAR_ADDRESS:
                near.append((d, b['minor'], b['area'], b['osm'], b))
        if near:
            doors = min(near, key=lambda n: n[:4])[4]['doors']
            doors[(t.get('addr:street') or t['addr:place']).strip(' ,')] |= {n.strip() for n in re.split('[;,]', t['addr:housenumber'])}
        elif in_area([p]):
            left += 1
    return left


# ---------------------------------------------------------------- what the other studies saw
def merge_seen(buildings):
    by_id, by_door, streets, missing, notes = {}, defaultdict(list), defaultdict(set), [], []
    for b in buildings:
        for i in b['ids']:
            by_id[i] = b
        for s, numbers in b['doors'].items():
            k = street_key(s)
            words = k.split()
            for i in range(1, len(words)):  # 'via De Bernardi' is enough for 'Via Lamberto De Bernardi', if no other street has it
                for j in range(i + 1, len(words) + 1):
                    streets[' '.join([words[0]] + words[i:j])].add(k)
            for n in numbers:
                by_door[k, number_key(n)].append(b)
                plain = re.match(r'\d+', n)
                if plain and plain[0] != number_key(n):
                    by_door[k, '~' + plain[0]].append(b)
    records, known = 0, {k for names in streets.values() for k in names}
    for f in sorted(OUT.glob('seen_*.json')):
        try:
            rows = json.loads(f.read_text(encoding='utf-8-sig'))['buildings']
        except (ValueError, KeyError, TypeError, OSError) as e:
            notes.append(f'{f.name}: not readable, left out ({e})')
            continue
        for r in rows:
            records += 1
            text = str(r.get('address') or '')
            street, numbers = split_address(text)
            full = street if street in known else None
            if not full and len(streets.get(street, ())) == 1:
                full = next(iter(streets[street]))
            doors = []  # every building that has one of the numbers
            for n in numbers if full else ():
                plain = re.match(r'\d+', n)
                hit = by_door.get((full, n)) or plain and (by_door.get((full, plain[0])) or by_door.get((full, '~' + plain[0]))) or []
                if len({b['osm'] for b in hit if not b['minor']}) > 1:
                    notes.append(f'{f.name}: {text}: number {n} is on several buildings, given to the largest')
                for b in sorted(hit, key=lambda b: (b['minor'], -b['area']))[:1]:
                    if not any(b is o for o in doors):
                        doors.append(b)
            osm = re.search(r'\d{4,}', str(r.get('osm') or ''))
            hits, how = ([by_id[osm[0]]], 'osm') if osm and osm[0] in by_id else (doors, 'address')
            label = f'{f.name}: {r.get("osm") or "no OSM id"}, {text or "no address"}'
            if not hits:
                missing.append(label)
                continue
            if how == 'osm' and doors and not any(hits[0] is b for b in doors):
                notes.append(f'{label}: that address belongs to {doors[0]["osm"]}; the OSM id was followed')
            if how == 'address' and len(hits) > 1:
                notes.append(f'{label}: covers {len(hits)} buildings, given to all')
            for b in hits:
                keep = {k: v for k, v in r.items() if v not in (None, '', [])}
                b.setdefault('seen', []).append({**keep, 'file': f.name, 'matched_by': how})
    return records, missing, notes


# ---------------------------------------------------------------- pictures (not tried, see the top)
def choose_photos(front, images, count=3):
    """The most recent images whose camera stands 6-35 m in front of the wall, beside it by no more than 5 m, and looks at its
    middle within 35 degrees (a panorama looks everywhere). images: dicts with id, at [east, south], angle, pano, time."""
    (ax, ay), (bx, by) = front['from'], front['to']
    d = math.hypot(bx - ax, by - ay)
    t, m = ((bx - ax) / d, (by - ay) / d), ((ax + bx) / 2, (ay + by) / 2)
    n = (t[1], -t[0])
    good = []
    for i in images:
        x, y = i['at'][0] - m[0], i['at'][1] - m[1]
        if not 6 <= x * n[0] + y * n[1] <= 35 or abs(x * t[0] + y * t[1]) > d / 2 + 5:
            continue
        if not i['pano']:
            if i['angle'] is None or abs((i['angle'] - bearing(-x, -y) + 180) % 360 - 180) > 35:
                continue
        good.append(i)
    return [i['id'] for i in sorted(good, key=lambda i: -i['time'])[:count]]


def fetch_images(west, south, east, north, token):
    """Images of a box in degrees; a box that fills an answer is asked again in four parts."""
    limit = 2000
    query = urllib.parse.urlencode(dict(bbox=f'{west:.6f},{south:.6f},{east:.6f},{north:.6f}', limit=limit,
                                        fields='id,computed_geometry,computed_compass_angle,is_pano,captured_at'))
    ask = urllib.request.Request('https://graph.mapillary.com/images?' + query, headers={'Authorization': 'OAuth ' + token})
    with urllib.request.urlopen(ask, timeout=60) as answer:
        rows = json.load(answer).get('data', [])
    time.sleep(0.2)
    if len(rows) >= limit and east - west > 0.0003:
        x, y = (west + east) / 2, (south + north) / 2
        return [i for part in ((west, south, x, y), (x, south, east, y), (west, y, x, north), (x, y, east, north)) for i in fetch_images(*part, token)]
    images = []
    for r in rows:
        if r.get('computed_geometry'):
            lon, lat = r['computed_geometry']['coordinates']
            images.append(dict(id=r['id'], at=((lon - LON) * KX - ORIGIN[0], (LAT - lat) * KY - ORIGIN[1]), pano=bool(r.get('is_pano')),
                               angle=r.get('computed_compass_angle'), time=r.get('captured_at') or 0))
    return images


def add_photos(entries, token):
    step, grid, got = 0.004, defaultdict(list), set()
    west, east = LON + CLIP[0] / KX, LON + CLIP[2] / KX
    north, south = LAT - CLIP[1] / KY, LAT - CLIP[3] / KY
    for i in range(math.ceil((east - west) / step)):
        for j in range(math.ceil((north - south) / step)):
            x, y = west + i * step, south + j * step
            for m in fetch_images(x, y, x + step, y + step, token):
                if m['id'] not in got:
                    got.add(m['id'])
                    grid[int(m['at'][0] // CELL), int(m['at'][1] // CELL)].append(m)
    for e in entries:
        for f in e['fronts']:
            f.pop('photos', None)
            best = choose_photos(f, [m for c in cells(box([f['from'], f['to']], 40)) for m in grid.get(c, ())])
            if best:
                f['photos'] = best


# ---------------------------------------------------------------- the study
def level_group(n):
    return 'unknown' if not n else '1' if n == 1 else '2-3' if n < 4 else '4-5' if n < 6 else '6-7' if n < 8 else '8-9' if n < 10 else '10 or more'


def table(head, rows):
    return ['| ' + ' | '.join(head) + ' |', '|---' + '|---:' * (len(head) - 1) + '|'] + ['| ' + ' | '.join(map(str, r)) + ' |' for r in rows] + ['']


def study(entries, compare, seen_report):
    main = [e for e in entries if not e.get('minor')]
    lines = ['# The facades of Santa Rita: catalogue of the buildings', '',
             'Written by `art/tools/study_facades.py` together with `catalog.json`: do not edit by hand, run it again.', '',
             '```', 'python tools/fetch_osm.py                         # OSM tiles into .osm-cache/, if they are not there',
             'python art/tools/study_facades.py .osm-cache', '```', '',
             'New observations go in a `seen_<name>.json` in this folder; the script merges all of them at every run.',
             '`--photos` adds picture IDs of Mapillary to the fronts (needs a token in `MAPILLARY_TOKEN`; not tried yet).', '',
             '## Attribution', '',
             '- Buildings, outlines, streets, addresses, tags: © OpenStreetMap contributors, ODbL 1.0.',
             '- Levels marked `arpa`: computed by `tools/build_map.py` from the building heights of Arpa Piemonte, CC BY 2.5.',
             '- `seen`: the sources and licence are in each record.', '',
             '## What an entry holds', '',
             '- `osm`, `name`, `centre`, `outline` (outer ring only), `area` m²: metres [east, south] from the export\'s origin.',
             '- `use`: the OSM `building` tag; `kind`: the use the game reads in the data (OSM, else Arpa Piemonte).',
             '- `levels` with `levels_from`: `osm` (tag `building:levels`) or `arpa` (from a measured height, can be one off). No `levels`: unknown, '
             'the game invents them.',
             '- `colour`, `material`, `roof`, `roof_colour`, `roof_material`, `roof_levels`, `height`, `year`: OSM tags, only where mapped.',
             '- `addresses`: street and numbers of the address nodes inside or within 6 m, each given to the nearest building only.',
             f'- `fronts`: the parts of the outline that look at a street (axis within {REACH} m, or {REACH_ADDRESS} m for the street of its own address, no building in between): `from`, `to`, `length` m, '
             '`faces` (degrees clockwise from north), `street` (null: the street has no name in OSM), `distance` m to its axis.',
             '- `facade_guess`: the material the game gives the building now. **A guess of `tools/facades.mjs`, not what stands there.** Modelled buildings have none.',
             '- `status`: `modelled` (a model of `art/placements.json`, in `models`, stands for it), `seen` (at least one record in `seen`), `to_see`.',
             '- `minor`: garages, sheds, canopies, kiosks, and buildings without a stated use (`yes`, `service`) under 30 m².', '',
             '## Totals', '']
    both = lambda f: (sum(map(f, main)), sum(map(f, entries)))  # noqa: E731
    lines += table(['', 'Without minor', 'All'], [
        ('Buildings', *both(lambda e: 1)), ('With an address', *both(lambda e: bool(e.get('addresses')))),
        ('With a front on a street', *both(lambda e: bool(e['fronts']))), ('Levels from OSM', *both(lambda e: e.get('levels_from') == 'osm')),
        ('Levels from Arpa Piemonte', *both(lambda e: e.get('levels_from') == 'arpa')), ('Levels unknown', *both(lambda e: 'levels' not in e)),
        ('With a mapped colour', *both(lambda e: 'colour' in e)), ('With a mapped wall material', *both(lambda e: 'material' in e)),
        ('With a mapped roof shape', *both(lambda e: 'roof' in e))])
    for title, key, order in (
            ('status', lambda e: e['status'], ['modelled', 'seen', 'to_see']), ('use (OSM tag)', lambda e: e['use'], None),
            ('levels', lambda e: level_group(e.get('levels')), ['1', '2-3', '4-5', '6-7', '8-9', '10 or more', 'unknown'])):
        every, few = Counter(map(key, entries)), Counter(map(key, main))
        lines += [f'By {title}:', ''] + table([title, 'Without minor', 'All'], [(k, few[k], every[k]) for k in order or [k for k, _ in every.most_common()]])
    lines += ['## Against data/torino.json', ''] + compare + ['', '## Observations merged', ''] + seen_report
    per = defaultdict(lambda: [set(), 0.0, set()])
    for e in main:
        for f in e['fronts']:
            s = per[f['street'] or '(no name)']
            s[0].add(e['osm'])
            s[1] += f['length']
            if e['status'] == 'to_see':
                s[2].add(e['osm'])
    lines += ['', '## Streets', '', 'Buildings with a front on each street and total length of those fronts, both sides together, minor buildings left out. '
              'A corner building counts on each of its streets.', '']
    lines += table(['Street', 'Buildings', 'Still to see', 'Front length (m)'],
                   [(k, len(s[0]), len(s[2]), round(s[1])) for k, s in sorted(per.items(), key=lambda x: -x[1][1])])
    (OUT / 'STUDY.md').write_text('\n'.join(lines).rstrip() + '\n', encoding='utf-8', newline='\n')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    token = os.environ.get('MAPILLARY_TOKEN')
    if '--photos' in sys.argv and not token:
        sys.exit('--photos needs a token of the Mapillary API in the environment variable MAPILLARY_TOKEN')
    load = lambda p: json.loads((ROOT / p).read_text(encoding='utf-8'))  # noqa: E731
    data, placements = load('data/torino.json'), load('art/placements.json')
    kit = {b['building']: b['material'] for b in load('unreal/import/santa_rita_facades.json')['buildings']}
    nodes, ways, rels = read(args[0])
    buildings, doubles = buildings_of(nodes, ways, rels)
    inner = [b for b in buildings if b['in']]
    used, loose = game_match(inner, data)
    gone = [b for b in inner for r in load('data/removed_buildings.json')['buildings'] if str(r['osmWay']) in b['ids'] or inside(r['at'], b['ring'])]
    lost = mark_modelled(inner, data, placements)
    homeless = give_addresses(buildings, nodes)
    solid, streets = defaultdict(list), street_lines(nodes, ways)
    for b in buildings:
        if not any(b is g for g in gone):
            for a, c in zip(b['ring'], b['ring'][1:] + b['ring'][:1]):
                for k in cells(box([a, c])):
                    solid[k].append((a, c, b['osm']))
    inner = [b for b in inner if not any(b is g for g in gone)]
    records, missing, notes = merge_seen(inner)
    minor = {b['osm'] for b in buildings if b['minor']}
    old = {}
    if (OUT / 'catalog.json').exists():
        for e in load(OUT / 'catalog.json')['buildings']:
            old.update({(e['osm'], *f['from'], *f['to']): f['photos'] for f in e['fronts'] if 'photos' in f})
    entries = []
    for b in inner:
        t, i = b['tags'], b['row']
        e = dict(osm=b['osm'], centre=[round(v, 1) for v in b['centre']], area=round(b['area']), use=t['building'])
        e['status'] = 'modelled' if 'models' in b else 'seen' if 'seen' in b else 'to_see'
        if b['minor']:
            e['minor'] = True
        if 'models' in b:
            e['models'] = sorted(set(b['models']))
        if i is not None:
            e['kind'] = KINDS[data['BF'][i].lower()]
        if levels_of(t):
            e['levels'], e['levels_from'] = levels_of(t), 'osm'
        elif i is not None and data['B'][i][0]:
            e['levels'], e['levels_from'] = data['B'][i][0], 'arpa'
        e.update({k: t[tag] for k, tag in TAGS.items() if t.get(tag)})
        if b['doors']:
            e['addresses'] = {s: sorted(n, key=number_order) for s, n in sorted(b['doors'].items())}
        e['fronts'] = fronts_of(b, solid, streets, minor)
        for s in e.get('addresses', {}):  # set back behind trees or a side carriage: its own address says which street it faces
            if all(f['street'] != s for f in e['fronts']):
                wide = fronts_of(b, solid, streets, minor, REACH_ADDRESS, s)
                e['fronts'] += [f for f in wide if all([f['from'], f['to']] != [o['from'], o['to']] for o in e['fronts'])]
        for f in e['fronts']:
            if (b['osm'], *f['from'], *f['to']) in old:
                f['photos'] = old[(b['osm'], *f['from'], *f['to'])]
        if i is not None and 'models' not in b:
            e['facade_guess'] = rule_material(data, i, kit)
        e['outline'] = [[round(v, 1) for v in p] for p in b['ring']]
        if 'seen' in b:
            e['seen'] = b['seen']
        entries.append(e)
    entries.sort(key=lambda e: (e['osm'].split()[0] != 'way', int(re.search(r'\d+', e['osm'])[0]), e['osm']))
    if '--photos' in sys.argv:
        add_photos(entries, token)
    OUT.mkdir(parents=True, exist_ok=True)
    head = dict(version=1, attribution='© OpenStreetMap contributors (ODbL); levels marked arpa: building heights of Arpa Piemonte (CC BY 2.5)',
                units='metres [east, south] from the origin of the export', fields='see STUDY.md', facade_guess='a guess of the game, not a fact')
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    text = dump(head)[:-1] + ',"buildings":[\n' + ',\n'.join(map(dump, entries)) + '\n]}\n'
    (OUT / 'catalog.json').write_text(text, encoding='utf-8', newline='\n')
    extra = [b for b in inner if b['row'] is None]
    unused = [i for i in range(len(data['B'])) if i not in used]
    compare = [f'`data/torino.json` has {len(data["B"])} buildings, the catalogue {len(entries)}:', '',
               f'- {len(used)} are in both ({len(used) - loose} with the same outline, {loose} redrawn in OSM since);',
               f'- {len(extra)} are only here, {sum("models" in b for b in extra)} of them modelled landmarks that the game keeps apart (`L`);',
               f'- {len(unused)} are only there: duplicates of another building or changed in OSM since;',
               f'- {len(gone)} no longer stands (`data/removed_buildings.json`) and is left out here.']
    report = [f'{records} records from {len(list(OUT.glob("seen_*.json")))} files, {len(missing)} without a building.', '']
    report += ['- no match: ' + m for m in missing] + ['- ' + n for n in notes]
    study(entries, compare, report)
    print('\n'.join(compare + report[:1]))
    print(f'{len(doubles)} footprints mapped twice; {homeless} address nodes of the area far from any building; {len(text) / 1e6:.2f} MB')
    for title, rows in (('only here', [f'{b["osm"]} {b["tags"]["building"]} {b["tags"].get("name", "")}' for b in extra if 'models' not in b]),
                        ('only in torino.json, at', [[round(v - o) for v, o in zip(mean(decode(data['B'][i][2], data['qb'])), ORIGIN)] for i in unused]),
                        ('model without a building', lost), ('seen, no match', missing), ('seen, doubtful', notes)):
        for r in rows:
            print(f'  {title}: {r}')
    wrong = sum(pick(decode(data['B'][i][2], data['qb']), ('Block_Ochre', 'Block_Yellow', 'Block_Cream', 'Block_Grey', 'Block_Brick')) != m
                for i, m in kit.items() if data['BF'][i].islower())
    print(f'colour rule against the facade layout: {wrong} different of {len(kit)}')


if __name__ == '__main__':
    main()
