#!/usr/bin/env python3
"""Real bus lines of the map: the GTT route relations of OpenStreetMap laid on the game's road graph, for the traffic in Unreal.

    python3 tools/bus_lines.py            # reads .osm-cache/bus_lines.json, downloaded the first time (one Overpass query)
    python3 tools/bus_lines.py --force    # downloads it again

Writes unreal/import/santa_rita_bus_lines.json, read by Transit/CityTraffic. Run it again after every `npm run unreal` that
changes the road graph: the paths are lists of its nodes (tests/test_bus_lines.py says when they no longer fit).

    lines: ref, from, to     as in OpenStreetMap
           sign              what the front of the bus shows after the number: one or two rows
           hours             weekday, saturday, sunday (and holidays): [[from, to], ...], past 24 is after midnight
           assumedHours      true: OpenStreetMap does not say them, or not for all the days, and ours fill the gap
           nodes             the path, nodes of roadGraph in santa_rita_data.json
           stops             [step, metres, name]: on the stretch nodes[step] -> nodes[step + 1], metres from its beginning

Real data: paths, termini, stops, hours of service (the opening_hours of the relations: first and last bus, not a timetable).
Left out: the lines for the workers of the factories (a few runs a day), the replacement services, what crosses the map for
less than MIN_LENGTH, coaches and sightseeing buses. Invented details: the hours where the tag is missing (HOURS), the
abbreviations on the sign. Where a bus uses a lane that is not in the road graph, the path takes the road beside it.
"""
import argparse, heapq, json, math, os, re, sys, urllib.parse, urllib.request
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_map import ROOT, to_ll, to_xy

GAME = os.path.join(ROOT, 'unreal', 'import', 'santa_rita_data.json')
OUT = os.path.join(ROOT, 'unreal', 'import', 'santa_rita_bus_lines.json')
CACHE = os.path.join(ROOT, '.osm-cache', 'bus_lines.json')
HOURS = [[5.0, 24.0]]
MIN_LENGTH = 600   # metres on the map
STOP_SIDE = 22     # metres from the axis of the road to the pole, at most
GAP = 60           # metres between two stretches of the relation that are one way
DAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']


def fetch(box):
    b = '({:.5f},{:.5f},{:.5f},{:.5f})'.format(*box)
    query = f'[out:json][timeout:120];relation["type"="route"]["route"="bus"]["operator"="Gruppo Torinese Trasporti"]{b}->.r;' \
            f'.r out body;way(r.r){b};out body geom;node(r.r){b};out body;'
    request = urllib.request.Request('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': query}).encode(),
                                     {'User-Agent': 'map-tools'})
    with urllib.request.urlopen(request, timeout=180) as r:
        text = r.read()
    json.loads(text)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, 'wb') as f:
        f.write(text)


def service(text):
    """Hours of the three kinds of day from an opening_hours tag; None if it has none."""
    days = {}
    for rule in re.split(r';\s*', (text or '').strip()):
        m = re.fullmatch(r'((?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)[-, ]*)*)((?:\d\d:\d\d-\d\d:\d\d,?)+|off)', rule)
        if not m:
            continue
        kinds = set()
        for part in re.split(r'[, ]+', m[1].strip(' ,')) if m[1].strip() else ['Mo-Su', 'PH']:
            a, _, b = part.partition('-')
            kinds |= {'PH'} if a == 'PH' else set(DAYS[DAYS.index(a):DAYS.index(b or a) + 1])
        spans = []
        for span in m[2].split(',') if m[2] != 'off' else []:
            a, b = (round(int(h[:2]) + int(h[3:]) / 60, 2) for h in span.split('-'))
            spans.append([a, b if b > a else b + 24])
        for k in kinds:
            days[k] = spans
    if not any(days.values()):
        return None
    # on holidays the buses run as on Sunday
    return {'weekday': days.get('We', []), 'saturday': days.get('Sa', []), 'sunday': days.get('Su') or days.get('PH', [])}


def join(a, b):
    """Spans of a and b together."""
    out = []
    for x, y in sorted(a + b):
        if out and x <= out[-1][1] + 0.5:
            out[-1] = [out[-1][0], max(out[-1][1], y)]
        else:
            out.append([x, y])
    return out


def sign(to):
    """Terminus as written on the front: capitals, no commas and brackets, two rows when long."""
    words = re.sub(r'\s*\(.*?\)|,.*', '', to).replace(': ', ' ').replace(' - ', ' ').upper().split()
    if len(' '.join(words)) <= 16:
        return [' '.join(words)]
    cut = min(range(1, len(words)), key=lambda k: max(len(' '.join(words[:k])), len(' '.join(words[k:]))))
    return [' '.join(words[:cut]), ' '.join(words[cut:])]


class Graph:
    def __init__(self, game):
        self.P = game['roadGraph']['nodes']
        self.out = defaultdict(dict)
        for a, b, s in game['roadGraph']['edges']:
            if a != b:
                self.out[a].setdefault(b, math.dist(self.P[a], self.P[b]))
        self.at = {tuple(p): i for i, p in enumerate(self.P)}

    def node(self, p):
        """The node of the graph that is this OSM node (rounded to a metre, like build_map.py), if any."""
        x, y = round(p[0]), round(p[1])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) in self.at:
                return self.at[x + dx, y + dy]
        return None

    def way(self, a, b, before, most, line):
        """Shortest way a -> b no longer than `most`, never turning round; roads away from `line` cost more."""
        heap, done = [(0.0, 0.0, a, before, ())], set()
        while heap:
            cost, length, n, prev, path = heapq.heappop(heap)
            if n == b and path:
                return [a, *path]
            if (n, prev) in done:
                continue
            done.add((n, prev))
            for m, d in self.out[n].items():
                if m != prev and length + d <= most:
                    mid = [(self.P[n][k] + self.P[m][k]) / 2 for k in (0, 1)]
                    heapq.heappush(heap, (cost + d * (1 + min(5.0, off(mid, line) / 10)), length + d, m, n, path + (m,)))
        return None


def foot(p, a, b):
    """Distance of p from the segment, metres along it, and on which side (positive: right, with y to the south)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1e-9
    t = max(0.0, min(length, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length))
    return math.dist(p, (a[0] + dx * t / length, a[1] + dy * t / length)), t, (dx * (p[1] - a[1]) - dy * (p[0] - a[0])) / length


def off(p, line):
    return min((foot(p, a, b)[0] for a, b in zip(line, line[1:])), default=math.dist(p, line[0]))


def track(relation, ways, local):
    """The stretches of the route inside the map: lists of points in the direction of travel."""
    runs, scores, last, previous = [], [], None, False
    members = [m for m in relation['members'] if m['type'] == 'way' and m['role'] in ('', 'forward', 'backward')]
    for k, m in enumerate(members):
        w = ways.get(m['ref'])
        if not w or 'geometry' not in w:
            previous = False
            continue
        ids, pts = w['nodes'], [local(g) if g else None for g in w['geometry']]
        ahead = ways.get(members[k + 1]['ref']) if k + 1 < len(members) else None
        if previous and last in (ids[0], ids[-1]) and ids[0] != ids[-1]:
            back = ids[-1] == last
        elif ahead and ids[0] != ids[-1] and {ids[0], ids[-1]} & {ahead['nodes'][0], ahead['nodes'][-1]}:
            back = ids[-1] not in (ahead['nodes'][0], ahead['nodes'][-1])
        else:
            back = m['role'] == 'backward'
        oneway = w['tags'].get('oneway') == 'yes' or w['tags'].get('junction') == 'roundabout'
        size = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]) if a and b)
        if back:
            ids, pts = ids[::-1], pts[::-1]
        if not previous or last != ids[0]:
            runs.append([])
            scores.append(0.0)
        # many of these relations list their ways from the end to the beginning: one-way streets and roles tell
        scores[-1] += size * ((-1 if back else 1) if oneway else {'forward': 0.3, 'backward': -0.3}.get(m['role'], 0) * (-1 if back else 1))
        runs[-1] += pts if not runs[-1] else pts[1:]
        last, previous = ids[-1], True
    if sum(scores) < 0:
        runs, scores = runs[::-1], scores[::-1]
    runs = [r[::-1] if score < 0 or score == 0 and sum(scores) < 0 else r for r, score in zip(runs, scores)]
    runs = [q for q in ([p for p in r if p] for r in runs) if len(q) > 1]
    # the ways of a relation can be out of order: each stretch goes before the one that begins where it ends
    k = 0
    while k < len(runs):
        j = min((j for j in range(len(runs)) if j != k), key=lambda j: math.dist(runs[k][-1], runs[j][0]), default=None)
        if j is not None and math.dist(runs[k][-1], runs[j][0]) < GAP:
            runs[k] += runs[j]
            runs.pop(j)
            k = 0
        else:
            k += 1
    return runs


def lay(line, graph):
    """Paths on the road graph that follow a stretch of the route: [length, nodes]."""
    found, at, s = [], None, 0.0   # anchors: node of the graph and metres along the track
    for p in line:
        s += math.dist(at, p) if at else 0.0
        at = p
        n = graph.node(p)
        if n is not None and (not found or found[-1][0] != n):
            found.append((n, s, p))
    paths, path, k = [], [], 0
    while k < len(found) - 1:
        if not path:
            path = [found[k][0]]
        for j in range(k + 1, min(k + 9, len(found))):
            real = found[j][1] - found[k][1]
            if found[j][0] == path[-1] or real > 400 and j > k + 1:
                continue
            near = [p for p in line if min(found[k][2][0], found[j][2][0]) - 60 < p[0] < max(found[k][2][0], found[j][2][0]) + 60
                    and min(found[k][2][1], found[j][2][1]) - 60 < p[1] < max(found[k][2][1], found[j][2][1]) + 60]
            piece = graph.way(path[-1], found[j][0], path[-2] if len(path) > 1 else None, real * 1.35 + 25, near)
            if piece:
                path += piece[1:]
                k = j
                break
        else:
            paths.append(path)
            path, k = [], k + 1
    paths.append(path)
    size = lambda q: sum(graph.out[a][b] for a, b in zip(q, q[1:]))
    return [(size(q), q) for q in paths if len(q) > 1]


def halts(members, points, path, graph, poles):
    """The stops of the line on the path, in order. The places are those of the game's bus stops."""
    out, step, along = [], 0, -1.0
    for m in members:
        p = points.get(m['ref']) if m['type'] == 'node' else None
        if not p:
            continue
        pole = min(poles, key=lambda s: math.dist(s['position'], p[0]))
        far = math.dist(pole['position'], p[0])
        if far > 3:   # a stop_position in the middle of the road: its pole has the same name
            same = [s for s in poles if s['name'] == p[1] and math.dist(s['position'], p[0]) < 40]
            if not same:
                continue
            pole = min(same, key=lambda s: math.dist(s['position'], p[0]))
        best = None
        for k in range(step, len(path) - 1):
            d, t, side = foot(pole['position'], graph.P[path[k]], graph.P[path[k + 1]])
            if d < STOP_SIDE and side > -3 and (k > step or t > along + 5) and (best is None or d < best[0] - 0.5):
                best = (d, k, t)
            elif best and k > best[1] + 12:
                break   # further on the line passes here again
        if best:
            _, step, along = best
            out.append([step, round(along, 1), pole['name']])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    with open(GAME, encoding='utf-8') as f:
        game = json.load(f)
    graph, origin = Graph(game), game['coordinates']['originMapMetres']
    if a.force or not os.path.exists(CACHE):
        x, y = zip(*graph.P)
        n, w = to_ll(min(x) + origin[0], min(y) + origin[1])
        s, e = to_ll(max(x) + origin[0], max(y) + origin[1])
        fetch((s, w, n, e))
    with open(CACHE, encoding='utf-8') as f:
        osm = json.load(f)

    def local(g):
        x, y = to_xy(g['lat'], g['lon'])
        return x - origin[0], y - origin[1]
    ways = {e['id']: e for e in osm['elements'] if e['type'] == 'way'}
    points = {e['id']: (local(e), e.get('tags', {}).get('name', '')) for e in osm['elements'] if e['type'] == 'node'}
    lines = []
    for r in sorted((e for e in osm['elements'] if e['type'] == 'relation'), key=lambda e: e['id']):
        t = r['tags']
        if t.get('operator') != 'Gruppo Torinese Trasporti' or not t.get('to') or 'Special' in t.get('name', '') or 'Sostitutiv' in t.get('name', ''):
            continue
        paths = sorted((q for run in track(r, ways, local) for q in lay(run, graph)), key=lambda q: -q[0])
        for length, path in paths:
            if length < MIN_LENGTH:
                break
            stops = max((halts(nodes, points, path, graph, game['busStops']) for nodes in (r['members'], r['members'][::-1])), key=len)
            hours = service(t.get('opening_hours'))
            assumed = not hours
            if not hours:   # the name can say which days
                name = t.get('name', '')
                hours = {'weekday': HOURS, 'saturday': HOURS, 'sunday': HOURS}
                hours.update({'sunday': []} if 'Feriale' in name else {'weekday': [], 'saturday': []} if 'Festivo' in name else {})
            new = {'ref': t['ref'], 'from': t.get('from', ''), 'to': t['to'], 'sign': sign(t['to']), 'osmRelations': [r['id']],
                   'hours': hours, 'assumedHours': assumed,
                   'metres': round(length), 'nodes': path, 'stops': stops}
            # the same path on other days or hours is the same line
            twin = next((q for q in lines if q['ref'] == new['ref'] and q['nodes'] == path and [s[:2] for s in q['stops']] == [s[:2] for s in stops]), None)
            if twin:
                twin['osmRelations'].append(r['id'])
                twin['assumedHours'] |= assumed
                twin['hours'] = {d: join(twin['hours'][d], hours[d]) for d in hours}
            else:
                lines.append(new)
    lines.sort(key=lambda q: (int(re.match(r'\d+', q['ref'])[0]) if q['ref'][0].isdigit() else 999, q['ref'], q['osmRelations']))
    out = {'version': 1, 'attribution': game['attribution'], 'osmDate': osm['osm3s']['timestamp_osm_base'][:10],
           'roadGraph': {k: len(game['roadGraph'][k]) for k in ('nodes', 'edges')}, 'lines': lines}
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n')
    for q in lines:
        print(f"{q['ref']:>4} {q['metres']:5} m {len(q['stops']):3} stops  {q['from']} -> {q['to']}  {q['hours']}{' (assumed)' if q['assumedHours'] else ''}")


if __name__ == '__main__':
    main()
