#!/usr/bin/env python3
"""Turns the zones of the expansion (data/zones/plan.json) into outlines on the real streets, and draws them over an aerial photo.

    python tools/zone_map.py --streets  # -> data/zones/borders.json, from OpenStreetMap; run it again after a change of the plan
    python tools/zone_map.py            # -> docs/images/zones.jpg
    python tools/zone_map.py --it FILE  # the same picture with an Italian legend

A border is the axis of a street (of one carriageway, where there are two), so no block is cut: a building is of the zone that holds its
centre, the street of the border is of the zone made first. Streets that do not meet (a river between them) are joined by a straight line.
Downloads, once, into .osm-cache/: the streets (© OpenStreetMap contributors, ODbL) and the photo (Geoportale Nazionale, colour orthophoto
of 2012). The photo is only to plan on: nothing of it goes into the game, and what was built after 2012 is not in it. Needs Pillow.
"""
import heapq
import io
import json
import math
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_map import CLIP, to_ll, to_xy  # noqa: E402

PLAN = ROOT / 'data' / 'zones' / 'plan.json'
BORDERS = ROOT / 'data' / 'zones' / 'borders.json'
STREETS = ROOT / '.osm-cache' / 'zone_streets.json'
PHOTO = ROOT / '.osm-cache' / 'zone_photo_2012.jpg'
WMS = 'http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/WMS_v1.3/raster/ortofoto_colore_12.map&'
VIEW = (-900, -3700, 6700, 4700)  # map metres: west, north, east, south
METRES = 2.5  # per pixel
GRID = 20  # metres between the points that compare two zones
COLOURS = {0: (255, 45, 45), 1: (255, 176, 0), 2: (0, 200, 255), 3: (205, 150, 255)}
TEXT = {
    'en': ('Neon Torino: zones of the expansion', ['Santa Rita', '1st wave: centre and Po', '2nd wave: round the centre', '3rd wave: the rest'],
           'Dashed: what is built today', 'Streets © OpenStreetMap contributors · Photo: Geoportale Nazionale, 2012'),
    'it': ('Neon Torino: zone di espansione', ['Santa Rita', '1ª ondata: centro e Po', '2ª ondata: intorno al centro', '3ª ondata: il resto'],
           'Tratteggio: costruito oggi', 'Vie © OpenStreetMap contributors · Foto: Geoportale Nazionale, 2012')}


# ---------------------------------------------------------------- streets -> outlines
def streets():
    """[(name, [(x, y), ...])] in map metres."""
    if not STREETS.exists():
        (south, west), (north, east) = to_ll(VIEW[0], VIEW[3]), to_ll(VIEW[2], VIEW[1])
        box = f'({south:.5f},{west:.5f},{north:.5f},{east:.5f})'
        kinds = 'trunk|primary|secondary|tertiary|unclassified|residential|living_street|pedestrian'
        query = f'[out:json][timeout:90];(way["highway"~"^({kinds})(_link)?$"]{box};way["waterway"="river"]{box};);out tags geom;'
        request = urllib.request.Request('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': query}).encode(),
                                         {'User-Agent': 'map-tools'})
        with urllib.request.urlopen(request, timeout=100) as r:
            text = r.read()
        json.loads(text)
        STREETS.parent.mkdir(exist_ok=True)
        STREETS.write_bytes(text)
    ways = json.loads(STREETS.read_text(encoding='utf-8'))['elements']
    return [(w['tags'].get('name', ''), [to_xy(p['lat'], p['lon']) for p in w['geometry']]) for w in ways]


def line(graph, names):
    """One path along all the streets of a line, from end to end; other streets are used only where the named ones do not touch."""
    own = [p for p, near in graph.items() if any(n in names for _q, _d, n in near)]
    if not own:
        raise ValueError(f'no such streets: {names}')
    start = max(own, key=lambda p: math.dist(p, own[0]))
    end = max(own, key=lambda p: math.dist(p, start))
    best, back, todo = {start: 0.0}, {}, [(0.0, start)]
    while todo:
        far, p = heapq.heappop(todo)
        if p == end:
            break
        if far > best[p]:
            continue
        for q, d, name in graph[p]:
            new = far + d * (1 if name in names else 12)
            if new < best.get(q, math.inf):
                best[q], back[q] = new, p
                heapq.heappush(todo, (new, q))
    path = [end]
    while path[-1] != start:
        path.append(back[path[-1]])
    return path


def nearest(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return (a[0] + t * dx, a[1] + t * dy), t


def corner(one, two):
    """Where two lines meet: (gap in metres, place on the first, place on the second); place = index + share of the stretch."""
    best = (math.inf, 0, 0)
    for i, (a, b) in enumerate(zip(one, one[1:])):
        for j, (c, d) in enumerate(zip(two, two[1:])):
            if best[0] < math.inf and max(min(a[0], b[0]) - max(c[0], d[0]), min(c[0], d[0]) - max(a[0], b[0]),
                                          min(a[1], b[1]) - max(c[1], d[1]), min(c[1], d[1]) - max(a[1], b[1])) > best[0]:
                continue
            r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1])
            cross = r[0] * s[1] - r[1] * s[0]
            if cross:
                t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / cross
                u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / cross
                if 0 <= t <= 1 and 0 <= u <= 1:
                    return 0.0, i + t, j + u
            for p, x, y, mine in ((a, c, d, 0), (b, c, d, 1), (c, a, b, None), (d, a, b, None)):
                q, t = nearest(p, x, y)
                gap = math.dist(p, q)
                if gap < best[0]:
                    best = (gap, i + mine, j + t) if mine is not None else (gap, i + t, j + (p is d))
    return best


def place(path, k):
    i = min(int(k), len(path) - 2)
    a, b, t = path[i], path[i + 1], k - i
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def stretch(path, k, m):
    between = [path[i] for i in range(len(path)) if min(k, m) < i < max(k, m)]
    return [place(path, k), *(between if k <= m else between[::-1]), place(path, m)]


def outlines(plan):
    graph = defaultdict(list)
    for name, points in streets():
        for p, q in zip(points, points[1:]):
            d = math.dist(p, q)
            graph[p].append((q, d, name))
            graph[q].append((p, d, name))
    used = {n for z in plan['zones'] for n in z['borders']}
    lines = {k: line(graph, set(plan['lines'][k])) for k in sorted(used)}
    out = {}
    for zone in plan['zones']:
        names = zone['borders']
        corners = [corner(lines[a], lines[b]) for a, b in zip(names, names[1:] + names[:1])]
        for (gap, _k, _m), a, b in zip(corners, names, names[1:] + names[:1]):
            if gap > 60:
                print(f"{zone['id']}: {a} and {b} do not meet, {gap:.0f} m joined straight")
        ring = []
        for n, name in enumerate(names):
            ring += stretch(lines[name], corners[n - 1][2], corners[n][1])
        ring = [(round(x, 1), round(y, 1)) for x, y in ring]
        out[zone['id']] = [p for i, p in enumerate(ring) if p != ring[i - 1]]
    return out


# ---------------------------------------------------------------- checks
def area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))) / 2


def inside(p, ring):
    odd = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def points(ring):
    """The points of a fixed grid inside an outline, row by row."""
    out = set()
    top, bottom = min(y for _x, y in ring), max(y for _x, y in ring)
    for j in range(math.ceil(top / GRID), math.floor(bottom / GRID) + 1):
        y = j * GRID + 0.01
        cuts = sorted((bx - ax) * (y - ay) / (by - ay) + ax for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]) if (ay > y) != (by > y))
        for a, b in zip(cuts[::2], cuts[1::2]):
            out.update((i, j) for i in range(math.ceil(a / GRID), math.floor(b / GRID) + 1))
    return out


def problems(rings):
    """What is wrong with {zone: outline}, in the order of work: zones one over the other, zones away from the map made before."""
    out, made = [], {}
    for name, ring in rings.items():
        mine = points(ring)
        for other, theirs in made.items():
            both = len(mine & theirs) * GRID * GRID
            if both > 8000:  # the two carriageways of an avenue
                out.append(f'{name} and {other} share {both} m²')
        near = {(i + a, j + b) for i, j in mine for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2))}
        if made and not any(len(near & theirs) >= 5 for theirs in made.values()):
            out.append(f'{name} does not touch the map made before it')
        made[name] = mine
    return out


# ---------------------------------------------------------------- picture
def photo():
    from PIL import Image
    if PHOTO.exists():
        return Image.open(PHOTO).convert('RGB')
    west, north, east, south = VIEW
    image = Image.new('RGB', (int((east - west) / METRES), int((south - north) / METRES)))
    side = 1000

    def get(at):
        px, py = at
        w, h = min(side, image.width - px), min(side, image.height - py)
        top, left = to_ll(west + px * METRES, north + py * METRES)
        bottom, right = to_ll(west + (px + w) * METRES, north + (py + h) * METRES)
        query = urllib.parse.urlencode({
            'service': 'WMS', 'version': '1.3.0', 'request': 'GetMap', 'layers': 'OI.ORTOIMMAGINI.2012.32', 'styles': '', 'crs': 'EPSG:4326',
            'bbox': f'{bottom},{left},{top},{right}', 'width': w, 'height': h, 'format': 'image/jpeg'})
        request = urllib.request.Request(WMS + query, headers={'User-Agent': 'map-tools'})
        with urllib.request.urlopen(request, timeout=60) as r:
            return at, Image.open(io.BytesIO(r.read())).convert('RGB')

    with ThreadPoolExecutor(3) as pool:
        for at, tile in pool.map(get, [(x, y) for y in range(0, image.height, side) for x in range(0, image.width, side)]):
            image.paste(tile, at)
    PHOTO.parent.mkdir(exist_ok=True)
    image.save(PHOTO, quality=92)
    return image


def draw(plan, rings, language):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps
    font = lambda size: ImageFont.truetype('arialbd.ttf' if sys.platform == 'win32' else 'DejaVuSans-Bold.ttf', size)  # noqa: E731
    at = lambda p: ((p[0] - VIEW[0]) / METRES, (p[1] - VIEW[1]) / METRES)  # noqa: E731
    base = ImageEnhance.Brightness(ImageOps.autocontrast(photo(), cutoff=1)).enhance(1.25)
    veil = Image.new('RGBA', base.size, (0, 0, 0, 130))
    d = ImageDraw.Draw(veil)
    for zone in plan['zones']:
        d.polygon([at(p) for p in rings[zone['id']]], fill=(*COLOURS[zone['wave']], 55))
    image = Image.alpha_composite(base.convert('RGBA'), veil).convert('RGB')
    d = ImageDraw.Draw(image)
    for zone in sorted(plan['zones'], key=lambda z: -z['wave']):
        ring = [at(p) for p in rings[zone['id']]]
        d.line(ring + ring[:2], fill=COLOURS[zone['wave']], width=12 if zone['wave'] == 0 else 8, joint='curve')
    (x0, y0), (x1, y1) = at(CLIP[:2]), at(CLIP[2:])
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        steps = int(math.dist(a, b) // 20)
        for k in range(0, steps, 2):
            d.line([(a[0] + (b[0] - a[0]) * s / steps, a[1] + (b[1] - a[1]) * s / steps) for s in (k, k + 1)], fill='white', width=5)
    for number, zone in enumerate(plan['zones']):
        ring = rings[zone['id']]
        mine = points(ring)
        # the label goes where the zone is wide: the point farthest from its border, near the middle
        x, y = max(((i * GRID, j * GRID) for i, j in mine if i % 3 == 0 and j % 3 == 0),
                   key=lambda p: min(math.dist(p, nearest(p, a, b)[0]) for a, b in zip(ring, ring[1:] + ring[:1])))
        x, y = at((x, y))
        rows = [(str(number), 80)] if number else []
        rows += [(part, 42 if number == 0 else 28) for part in zone['name'].split(' – ')] + [(f'{area(ring) / 1e6:.1f} km²', 23)]
        y -= sum(h * 1.12 for _t, h in rows) / 2
        for text, h in rows:
            d.text((x, y), text, font=font(h), fill='white', anchor='ma', stroke_width=5, stroke_fill='black')
            y += h * 1.12
    title, waves, dashed, note = TEXT[language]
    sheet = Image.new('RGB', (image.width, image.height + 240), (18, 20, 26))
    sheet.paste(image, (0, 190))
    d = ImageDraw.Draw(sheet)
    d.text((40, 24), title, font=font(64), fill='white')
    d.text((image.width - 40, 48), dashed, font=font(34), fill='white', anchor='ra')
    d.text((40, sheet.height - 38), note, font=font(24), fill=(170, 175, 185))
    for k, text in enumerate(waves):
        x = 40 + k * (image.width - 60) // 4
        d.rectangle([x, 124, x + 40, 164], fill=COLOURS[k])
        d.text((x + 56, 124), text, font=font(35), fill='white')
    return sheet


def main():
    plan = json.loads(PLAN.read_text(encoding='utf-8'))
    if '--streets' in sys.argv:
        rings = outlines(plan)
        text = ',\n'.join(f'    {json.dumps(k)}: {json.dumps(v)}' for k, v in rings.items())
        BORDERS.write_text('{\n  "comment": "Generated by tools/zone_map.py --streets from plan.json: outlines in map metres (x east, y south). '
                           '© OpenStreetMap contributors, ODbL.",\n  "zones": {\n' + text + '\n  }\n}\n', encoding='utf-8', newline='\n')
    rings = json.loads(BORDERS.read_text(encoding='utf-8'))['zones']
    wrong = problems(rings)
    for k, (name, ring) in enumerate(rings.items()):
        print(k, name, f'{area(ring) / 1e6:.2f} km²')
    if wrong:
        sys.exit('\n'.join(wrong))
    if '--streets' in sys.argv:
        return
    italian = '--it' in sys.argv
    out = Path(sys.argv[sys.argv.index('--it') + 1]) if italian else ROOT / 'docs' / 'images' / 'zones.jpg'
    sheet = draw(plan, rings, 'it' if italian else 'en')
    sheet.resize((2000, sheet.height * 2000 // sheet.width)).save(out, quality=82)
    print('wrote', out, out.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
