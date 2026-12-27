"""Study of Piazza d'Armi (parco Cavalieri di Vittorio Veneto), step 1 of the A7 box: what stands in the park and where.

    python art/tools/study_piazza_armi.py [cache folder]        (needs numpy and Pillow, and the net the first time)

Writes art/refs/Piazza_Armi/park.json, read by build_piazza_armi.py; what was found and what is missing is told in
art/refs/Piazza_Armi/STUDY.md. All the points are [east, south] in metres from the export's origin, as in the game.

- `features`: OpenStreetMap (ODbL), everything with a tag inside the park and the sports ground between its two halves;
- `trees`: [east, south, radius of the crown, kind]. Kinds `map` and `tilia`: a tree of OpenStreetMap, the second with its genus. The others are read on the aerial
  photo of Regione Piemonte of 2010 (looked at by this script, never copied): green lit crowns, the middle of each one.
  Error 1-2 m; in the woods the crowns touch, so the number of the trees is right but not every single trunk.

Kinds and where they come from: `platanus` along the west, north and east sides and `celtis` on the south side (page of the
City); `salix` round the pond (city council paper 2017 01591); `conifer` where the crowns of the photo are stars; `dome`,
the few very wide crowns; `dark`, crowns read by eye; `wood`, all the others, whose species no source gives.
"""
import json
import math
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'art' / 'refs' / 'Piazza_Armi' / 'park.json'
ORIGIN, SCALE = (45.0571, 7.6282), (78653.96734960107, 111132)  # as in data/torino.json
O = (1468, 1174)
BOX = (1660, 830, 2420, 1720)  # metres of data/torino.json: the area of the photo
K = 2  # pixels per metre
KEYS = 'leisure|landuse|natural|amenity|barrier|historic|tourism|sport|building|highway|playground|information'
PARK, ARMY = 15525019, 50170964
# read by eye on the photo, in the metres of data/torino.json
CONIFERS = [(2095, 880, 2146, 938), (2222, 950, 2276, 1008), (2198, 1012, 2246, 1142), (2058, 1390, 2090, 1436), (1936, 1034, 1954, 1056)]
# big dark round crowns that the colour of the script misses
DARK = [(1937, 1368), (1944, 1376), (1950, 1382), (1957, 1375), (1965, 1383), (1973, 1380), (1980, 1387), (2010, 1406), (2016, 1412), (2045, 1428), (2053, 1432),
        (1752, 1445), (1760, 1448), (1768, 1460), (1718, 1468), (1727, 1472), (1763, 1466)]
DOMES = [(2040, 890, 2096, 926), (2038, 953, 2071, 973), (2250, 1000, 2312, 1068), (1976, 1042, 2012, 1078), (1800, 1418, 1828, 1442), (1760, 1478, 1798, 1500)]


def xy(lon, lat):
    return (lon - ORIGIN[1]) * SCALE[0], (ORIGIN[0] - lat) * SCALE[1]


def fetch(name, url, folder, data=None):
    path = folder / name
    if not path.exists():
        with urllib.request.urlopen(urllib.request.Request(url, data, {'User-Agent': 'map-tools'}), timeout=90) as r:
            path.write_bytes(r.read())
    return path


def inside(p, ring):
    hit = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def edge(p, line, closed=True):
    return min(seg(p, a, b) for a, b in zip(line, line[1:] + (line[:1] if closed else [])))


def rings(members):
    """The closed outlines of a relation, from its ways in any order."""
    left, out = [[xy(p['lon'], p['lat']) for p in m['geometry']] for m in members], []
    while left:
        r = left.pop(0)
        while r[0] != r[-1]:
            for i, s in enumerate(left):
                if r[-1] in (s[0], s[-1]):
                    r += (s if s[0] == r[-1] else s[::-1])[1:]
                    left.pop(i)
                    break
            else:
                break
        out.append(r[:-1])
    return out


def crowns(folder):
    """[x, y, radius] of the green crowns of the photo."""
    x0, y0, x1, y1 = BOX

    def lat(y):
        return ORIGIN[0] - y / SCALE[1]

    def lon(x):
        return ORIGIN[1] + x / SCALE[0]
    q = dict(LAYERS='Ortofoto2010', SERVICE='WMS', VERSION='1.3.0', REQUEST='GetMap', STYLES='', CRS='EPSG:4326', FORMAT='image/jpeg',
             BBOX='{:.8f},{:.8f},{:.8f},{:.8f}'.format(lat(y1), lon(x0), lat(y0), lon(x1)), WIDTH=(x1 - x0) * K, HEIGHT=(y1 - y0) * K)
    im = Image.open(fetch('photo_2010.jpg', 'https://geomap.reteunitaria.piemonte.it/ws/taims/rp-01/taimsortoregp/wms_ortoregp2010?'
                          + urllib.parse.urlencode(q), folder)).convert('RGB')
    r, g, b = np.moveaxis(np.asarray(im.filter(ImageFilter.GaussianBlur(0.8))).astype(float), 2, 0)
    d = np.where((g - r > 14) & (g > 42) & (g < 150) & (b - r > -8), 1e3, 0.0)
    for _ in range(16):  # distance from the edge of the green
        p = np.pad(d, 1)
        near = np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]) + 1
        far = np.minimum.reduce([p[:-2, :-2], p[2:, 2:], p[2:, :-2], p[:-2, 2:]]) + 1.414
        d = np.minimum(d, np.minimum(near, far))
    light = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(2.2))).astype(float)
    ys, xs = np.where(d >= 2.4)
    order = np.argsort(-(d + light / 60)[ys, xs])
    out, cells = [], {}
    for i in order:
        x, y = int(xs[i]), int(ys[i])
        rad = min(float(d[y, x]), 11)
        need = max(11.0, 1.25 * rad + 6)
        c = (x // 24, y // 24)
        if all(math.hypot(x - u, y - v) >= max(need, n) for i_ in (-1, 0, 1) for j in (-1, 0, 1) for u, v, n in cells.get((c[0] + i_, c[1] + j), ())):
            cells.setdefault(c, []).append((x, y, need))
            out.append((x0 + x / K, y0 + y / K, max(2.0, rad / K + 0.8)))
    return out


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '.osm-cache'
    folder.mkdir(exist_ok=True)
    la0, lo0 = 45.0395, 7.6435
    query = '[out:json][timeout:60];nwr({},{},45.0520,7.6580)[~"^({})$"~"."];out body geom;'.format(la0, lo0, KEYS)
    osm = json.loads(fetch('piazza_armi.json', 'https://overpass-api.de/api/interpreter', folder,
                           urllib.parse.urlencode({'data': query}).encode()).read_text(encoding='utf-8'))
    items = osm['elements']
    park = rings(next(e for e in items if e['id'] == PARK)['members'])
    army = [xy(p['lon'], p['lat']) for p in next(e for e in items if e['id'] == ARMY)['geometry']][:-1]
    zones = park + [army]
    features = []
    for e in items:
        t = e.get('tags', {})
        pts = [(e['lon'], e['lat'])] if e['type'] == 'node' else [(p['lon'], p['lat']) for p in e['geometry']] if e['type'] == 'way' else None
        if not t or not pts or e['id'] == ARMY:
            continue
        pts = [xy(*p) for p in pts]
        mid = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        work = t.get('historic') == 'monument' or t.get('tourism') == 'artwork'
        if not any(inside(p, z) for p in [mid] + pts for z in zones) and not (work and BOX[0] < mid[0] < BOX[2] and BOX[1] < mid[1] < BOX[3]):
            continue
        features.append((e['type'][0] + str(e['id']), {k: v for k, v in sorted(t.items()) if not k.startswith(('check_date', 'model:', 'source', 'wiki'))}, pts))

    def tagged(key, *values):
        return [p for _i, t, p in features if t.get(key) in values or (not values and key in t)]
    water, pitches = tagged('natural', 'water'), tagged('leisure', 'pitch', 'track', 'playground', 'fitness_station') + tagged('area')
    ways, houses = [p for p in tagged('highway') if len(p) > 1], tagged('building')
    pond = max(water, key=len)
    lawns = [p for i, t, p in features if i in ('w1132207950', 'w1132207951', 'w1132207952', 'w1132207953', 'w1132207954', 'w1132207955')]
    big = [(1965, 1415), (2093, 1476), (1997, 1634), (1869, 1560)]  # the great lawn and the avenues round the pools, from the map's paths
    formal = [(1899, 1331), (2093, 1424), (2056, 1500), (1997, 1634), (1796, 1505)]
    lime = {i for i, t, _p in features if 'tilia' in (t.get('genus', '') + t.get('species', '') + t.get('taxon', '')).lower()}
    trees = [(*p[0], 2.6, 'tilia' if i in lime else 'map') for i, t, p in features if t.get('natural') == 'tree']
    trees += [(x, y, 4.5, 'dark') for x, y in DARK]
    kept = 0
    for x, y, r in crowns(folder):
        p = (x, y)
        if not any(inside(p, z) for z in zones) or any(inside(p, f) for f in lawns + [big, formal]):
            continue
        if any(inside(p, w) for w in water + houses) or any(len(q) > 2 and inside(p, q) for q in pitches if len(q) < 60):
            continue
        if any(edge(p, w, False) < 1.9 for w in ways) or any(edge(p, h) < 1.8 for h in houses) or any(math.dist(p, t[:2]) < 5.0 for t in trees):
            continue
        near = edge(p, pond)
        home = next(z for z in zones if inside(p, z))
        side = edge(p, home)
        if near < 13:
            kind, r = 'salix', min(r, 3.2)
        elif any(a <= x <= c and b <= y <= d for a, b, c, d in CONIFERS):
            kind = 'conifer'
        elif any(a <= x <= c and b <= y <= d for a, b, c, d in DOMES):
            kind = 'dome'
        elif edge(p, [(1713, 1496), (1784, 1531)], False) < 14 or edge(p, [(1997, 1635), (2051, 1661)], False) < 14:
            kind = 'celtis'
        elif min(edge(p, s, False) for s in ([(1713, 1496), (1827, 1267)], [(1931, 1065), (2035, 851)], [(2051, 1661), (2163, 1427)],
                                            [(2262, 1226), (2368, 1011)], [(2035, 851), (2143, 904)], [(2250, 950), (2365, 1006)])) < 34 and side < 40:
            kind = 'platanus'
        else:
            kind = 'wood'
        trees.append((x, y, r, kind))
        kept += 1

    def game(p):
        return [round(p[0] - O[0], 1), round(p[1] - O[1], 1)]
    data = dict(attribution='© OpenStreetMap contributors (ODbL)', date=osm['osm3s']['timestamp_osm_base'][:10],
                zones=dict(north=[game(p) for p in park[0]], south=[game(p) for p in park[1]], middle=[game(p) for p in army]),
                features=[dict(id=i, tags=t, points=[game(p) for p in q]) for i, t, q in features if t.get('natural') != 'tree'],
                trees=[[*game(t), round(t[2], 1), t[3]] for t in trees])
    lines = ['{']
    for k, v in data.items():
        if k in ('features', 'trees'):
            rows = [json.dumps(r, ensure_ascii=False) for r in v]
            lines.append(' "{}": [\n  {}\n ],'.format(k, ',\n  '.join(rows)))
        else:
            lines.append(' "{}": {},'.format(k, json.dumps(v, ensure_ascii=False)))
    OUT.write_text('\n'.join(lines).rstrip(',') + '\n}\n', encoding='utf-8')
    kinds = {}
    for t in trees:
        kinds[t[3]] = kinds.get(t[3], 0) + 1
    print(len(features), 'features,', len(trees), 'trees:', kinds)


if __name__ == '__main__':
    main()
