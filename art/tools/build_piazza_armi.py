"""Piazza d'Armi, parco Cavalieri di Vittorio Veneto (ROADMAP-ART.md, box A7): the two halves of the park, the pools, the pond, the
playgrounds, and the military sports ground between them. Run from the repository root:
    blender --background --python art/tools/build_piazza_armi.py       (-- View [View]: only those pictures; -- none: only the files)
    npm run unreal                                                             (afterwards: hides the generated volumes, opens the pond)
    python tools/street_scene.py --layout

What is real: read art/refs/Piazza_Armi/STUDY.md, the study made first (sources, position of every thing, gaps). Outlines, paths with
their width and surface, the three pools, the pond, pitches, playgrounds, buildings, gates and the 239 mapped trees come from
OpenStreetMap; about 870 more trees from the aerial photo of Regione Piemonte (2010); what the things look like, from photos that were
looked at and never copied, and from the pages of the City of Turin.

Invented, because no source gives it: THE MILITARY SPORTS GROUND IS CLOSED TO THE PUBLIC; here its gates stand open and one can walk in
all of it, also into its buildings. All heights of the buildings, their insides, windows and doors; the depth of the pools (one can wade)
and of the pond (0.9 m); the shape of every toy, obstacle, kiosk and machine; the run of the fences between known gates; where the three
dog areas are divided; lamps and bins; the species of the trees where the study says so; the closed fence of the pond is broken in more
places than the real one, to reach the water. The statues are shapes after photos, not copies: the group for the fallen of Nassiriya
(Osvaldo Moi) is simplified figures, "Punti di vista" (Tony Cragg) three turned columns. The ground is flat. No sponsors, no emblems, no
people, no horses. The Carabinieri station and the clubs are scenery, never the place of a crime.

Frame: x east, y north, z = 0 the street. Trees, reeds, benches, lamps, bins are not in the meshes: art/placements.json (`props`).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
from mathutils.geometry import tessellate_polygon  # noqa: E402

import build_circolo_stampa as cs  # noqa: E402
import build_parco_rignon as pr  # noqa: E402
import build_tina_anselmi as ta  # noqa: E402
import nt_art as nt  # noqa: E402
from build_circolo_stampa import Frame, bar, bench, face, fence, flat, outline, sheet, stroke, table, tennis, umbrella, wall  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from build_santuario import Church  # noqa: E402
from nt_art import Vector  # noqa: E402

STUDY = json.loads((nt.ART / 'refs' / 'Piazza_Armi' / 'park.json').read_text(encoding='utf-8'))
C = (560.0, 110.0)  # pivot [east, south]
G, P, K, WALK = 0.06, 0.075, 0.095, 0.08  # lawns, paths, courts, the collision
GREEN, GREY, BLACK, WHITE, WOOD = 'M_Metal_DarkGreen', 'M_Metal_Grey', 'M_Metal_Black', 'M_Paint_White', 'M_Wood_Bench'
CONCRETE, STONE, LUSERNA, GRAVEL, GRASS = 'M_Concrete_Stadium', 'M_Stone_Light', 'M_Luserna_Stone', 'M_Gravel_Park', 'M_Grass_Park'
EARTH, ASPHALT, CLAY, TURF, BRONZE = 'M_Ground_Planes', 'M_Asphalt_Sidewalk', 'M_Clay_Court', 'M_Turf_Sport', 'M_Metal_Bronze'
CREAM, YELLOW, TILES, ROOF, LIGHT, PLAY = 'M_Plaster_Cream', 'M_Plaster_Yellow', 'M_RoofTiles_Coppi', 'M_Roof_Flat', 'M_Light_White', 'M_Rubber_Play'
PAINTS = ['M_Paint_Red', 'M_Paint_Blue', 'M_GTT_Yellow', 'M_Paint_Teal']


def loc(p):
    return p[0] - C[0], C[1] - p[1]


def world(x, y):
    return x + C[0], C[1] - y


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def inside(p, ring):
    hit = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def edge_dist(p, ring):
    return min(seg_dist(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def middle(ring):
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


FEATURES = {f['id']: (f['tags'], [loc(p) for p in f['points']]) for f in STUDY['features']}
FEATURES['w50172993'][1][:1] = [loc((575.4, 439.3)), loc((572.4, 437.9))]  # to the gate of the basketball court
ZONES = {k: [loc(p) for p in v] for k, v in STUDY['zones'].items()}


def ring(i):
    r = FEATURES[i][1]
    return r[:-1] if r[0] == r[-1] else r


def ccw(r):
    return r if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, r[1:] + r[:1])) > 0 else r[::-1]


def rect(i, corners=None):
    """Frame and half sides of a rectangle of the map, u along its long side."""
    r = [loc(p) for p in corners] if corners else ring(i)
    a, b = max(zip(r, r[1:] + r[:1]), key=lambda s: math.dist(*s))
    turn = math.atan2(b[1] - a[1], b[0] - a[0])
    f = Frame(0, 0, math.degrees(turn))
    u = [p[0] * f.c + p[1] * f.s for p in r]
    v = [-p[0] * f.s + p[1] * f.c for p in r]
    o = f.p((min(u) + max(u)) / 2, (min(v) + max(v)) / 2)
    return Frame(*o, f.turn), (max(u) - min(u)) / 2, (max(v) - min(v)) / 2


POND = ccw(ring('w50258661'))
POOLS = ['w55527734', 'w55527735', 'w55527737']
WATCH = 'w425484929'
HALL = [(628.1, 213.6), (644.0, 181.5), (693.7, 206.0), (677.8, 238.1)]
# buildings: id -> (wall height, floors, walls, roof, what is inside)
HOUSES = {
    'w425484930': (2.9, 1, CREAM, 'flat', 'store'), 'w425484935': (3.0, 1, CREAM, 'tiles', 'lockers'), 'w425484932': (2.8, 1, CREAM, 'flat', 'store'),
    'w425484938': (3.2, 1, 'M_Plaster_White', 'flat', 'lockers'), 'w241336678': (3.3, 1, YELLOW, 'tiles', 'bar'), 'w425484942': (3.0, 1, CREAM, 'tiles', 'lockers'),
    'w425484939': (3.0, 1, YELLOW, 'tiles', 'office'), 'w425484945': (3.2, 1, YELLOW, 'tiles', 'office'), 'w328853686': (3.0, 1, YELLOW, 'tiles', 'office'),
    'w425484936': (3.4, 1, YELLOW, 'tiles', 'stable'), 'w425484933': (2.9, 1, WOOD, 'flat', 'bar'), 'w425484943': (3.3, 1, 'M_Plaster_White', 'flat', 'bar'),
    'w241336647': (3.4, 2, YELLOW, 'tiles', 'office'),
}
ROUND = 'w425484925'
SURFACE = {'concrete': STONE, 'concrete:plates': STONE, 'paving_stones': 'M_Paving_Blocks', 'asphalt': ASPHALT}
WIDTH = {'cycleway': 2.5, 'service': 5.0, 'path': 1.4, 'track': 2.4}
FENCES = []  # (p, q) of everything one cannot walk through, for the trees and the check


def zone(p):
    return next((k for k, z in ZONES.items() if inside(p, z)), None)


def runs(pts):
    """The parts of a way that lie in the park, in steps of at most 5 m."""
    fine = [pts[0]]
    for p, q in zip(pts, pts[1:]):
        n = max(1, math.ceil(math.dist(p, q) / 5))
        fine += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(1, n + 1)]
    out = [[]]
    for p, q in zip(fine, fine[1:]):
        if math.dist(p, q) < 0.05:
            continue
        if zone(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)):
            out[-1] += [q] if out[-1] else [p, q]
        elif out[-1]:
            out.append([])
    return [r for r in out if len(r) > 1]


PATHS = []  # (width, points, material)
for _i, (_t, _pts) in FEATURES.items():
    if 'highway' in _t and len(_pts) > 1 and _t.get('area') != 'yes':
        _m = SURFACE.get(_t.get('surface'), GRAVEL)
        _w = float(_t.get('width', 0)) or WIDTH.get(_t['highway']) or (5.0 if _m == STONE else 2.6 if _t.get('surface') in ('compacted', 'fine_gravel') else 2.0)
        PATHS += [(_w, r, _m) for r in runs(_pts)]
PATHS.sort(key=lambda p: (p[2] == STONE, p[2] == ASPHALT, p[0]))


def path_gap(p, wide=0.0):
    return min(seg_dist(p, a, b) - w / 2 for w, pts, _m in PATHS if w >= wide for a, b in zip(pts, pts[1:]))


def crossings(p, q):
    """Where the paths cut a fence: a gate for each, close ones together."""
    out = []
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    for _w, pts, _m in PATHS:
        for a, b in zip(pts, pts[1:]):
            den = (b[0] - a[0]) * u[1] - (b[1] - a[1]) * u[0]
            if abs(den) < 1e-6:
                continue
            s = ((p[0] - a[0]) * u[1] - (p[1] - a[1]) * u[0]) / den
            c = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)
            t = (c[0] - p[0]) * u[0] + (c[1] - p[1]) * u[1]
            if -0.02 <= s <= 1.02 and -1.5 < t < d + 1.5 and all(abs(t - v) > 3.6 for v in out):
                out.append(max(0.05, min(d - 0.05, t)))
    return [(p[0] + u[0] * t, p[1] + u[1] * t) for t in out]


def closed_by(a, pts, gates=(), h=2.0, closed=True, gap=3.2, extra=True):
    """Wire fence with a gate where a path goes through, and at `gates`."""
    for p, q in zip(pts, pts[1:] + (pts[:1] if closed else [])):
        g = (crossings(p, q) if extra else []) + list(gates)
        fence(a, [p, q], g, h=h, screen=0, closed=False, gap=gap)
        FENCES.append((p, q, [c for c in g if seg_dist(c, p, q) < 0.6], gap))


# ---- the ground ----

def ribbon(a, pts, w, z, mat):
    side = []
    for i, p in enumerate(pts):
        d0 = Vector((p[0] - pts[i - 1][0], p[1] - pts[i - 1][1])).normalized() if i else None
        d1 = Vector((pts[i + 1][0] - p[0], pts[i + 1][1] - p[1])).normalized() if i + 1 < len(pts) else d0
        d0 = d0 or d1
        m = (d0 + d1).normalized() if (d0 + d1).length > 0.2 else d1
        k = w / 2 / max(0.5, m.dot(d1))
        side.append(((p[0] - m.y * k, p[1] + m.x * k), (p[0] + m.y * k, p[1] - m.x * k)))
    for (l0, r0), (l1, r1) in zip(side, side[1:]):
        flat(a, [r0, r1, l1, l0], z, mat)


def paths(a):
    count = {}
    for w, pts, m in PATHS:
        n = count[m] = count.get(m, 0) + 1
        z = {GRAVEL: P, ASPHALT: P + 0.012, STONE: P + 0.016}.get(m, P + 0.014) + 0.0006 * (n % 16)
        ribbon(a, pts, w, z, m)
        for e in (pts[0], pts[-1]):
            flat(a, pr.disc(e, w / 2, 12), z + 0.0003, m)


def floors(a):
    """What one walks on, everywhere but in the pond."""
    for k, z in ZONES.items():
        rings = [z, POND] if k == 'south' else [z]
        pts = [p for r in rings for p in r]
        for t in tessellate_polygon([[Vector((*p, 0)) for p in r] for r in rings]):
            c = [pts[i] for i in t]
            if abs((c[1][0] - c[0][0]) * (c[2][1] - c[0][1]) - (c[2][0] - c[0][0]) * (c[1][1] - c[0][1])) > 0.05:
                a.collide_hull([(*p, z_) for p in c for z_ in (-0.2, WALK)])


def pools(a):
    """The three basins on the axis of the Maratona tower: pale stone rim, still water, a line of nozzles."""
    for i in POOLS:
        f, u, v = rect(i)
        top, t = 0.38, 0.45
        for v0, v1 in ((-v, -v + t), (v - t, v)):
            bar(a, f.p(-u, (v0 + v1) / 2), f.p(u, (v0 + v1) / 2), 0, top, t, STONE, True)
        for u0 in (-u + t / 2, u - t / 2):
            bar(a, f.p(u0, -v + t), f.p(u0, v - t), 0, top - 0.002, t, STONE, True)
        flat(a, f.rect(-u + t, u - t, -v + t, v - t), 0.29, 'M_Water_Pond')
        for k in range(int(u * 2 / 3)):  # the pipes of the blades of water, off
            x, y = f.p(-u + 1.5 + 3 * k, 0)
            a.cyl(0.05, 0.16, (x, y, 0.33), GREY, seg=8)
        for s in (-1, 1):
            flat(a, f.rect(-u, u, s * v - 0.75 + s * 0.4, s * v + 0.75 + s * 0.4), P + 0.03, LUSERNA)


def lawns(a):
    sheet(a, [ZONES['north']], G, GRASS)
    sheet(a, [ZONES['middle']], G, GRASS)
    sheet(a, [ZONES['south'], POND], G, GRASS)
    for i, m in (('w54740253', GRAVEL), ('w50258285', GRAVEL), ('w50174964', GRAVEL), ('w330962020', EARTH), ('w54740249', EARTH), ('w1132205221', GRAVEL)):
        sheet(a, [ring(i)], G + 0.006, m)
    camp = [loc(p) for p in ((640, -246), (757, -187), (697, -27), (572, -88))]  # the heliport of 1958-71, then the camper area
    sheet(a, [camp], G + 0.005, GRAVEL)
    north = [loc(p) for p in ((594, -298), (640, -276), (636, -262), (584, -284))]
    sheet(a, [north], G + 0.007, GRAVEL)
    # shade kills the grass under the avenues along the streets
    for p, q in (((254, 326), (361, 100)), ((468, -106), (570, -315)), ((583, 478), (690, 262)), ((796, 42), (895, -160))):
        p, q = loc(p), loc(q)
        ribbon(a, [p, q], 13, G + 0.004, EARTH)


def ground():
    a = Church('SM_Armi_Park', 'Landmarks', 60000)
    for part in (lawns, paths, pools, floors):
        part(a)
    return a


def shore(p):
    """Height of the pond's bed: lawn level at its edge, 0.9 m under it in the middle."""
    d = edge_dist(p, POND)
    if not inside(p, POND):
        return 0.05
    return 0.05 - 0.95 * min(1.0, d / 5.0) ** 0.8


def pond():
    a = Church('SM_Armi_Pond', 'Landmarks', 60000)
    xs, ys = [p[0] for p in POND], [p[1] for p in POND]

    def cells(step, room):
        for i in range(int((max(xs) - min(xs)) / step) + 3):
            for j in range(int((max(ys) - min(ys)) / step) + 3):
                x, y = min(xs) - step + i * step, min(ys) - step + j * step
                c = [(x, y), (x + step, y), (x + step, y + step), (x, y + step)]
                if any(inside(p, POND) for p in c + [middle(c)]) or edge_dist(middle(c), POND) < step * room:
                    yield c
    for c in cells(1.0, 0.75):
        z = [shore(p) for p in c]
        m = middle(c)
        for k in range(4):
            a.quad([(*c[k], z[k]), (*c[(k + 1) % 4], z[(k + 1) % 4]), (*m, shore(m))], EARTH)
    for c in cells(3.0, 0.75):
        a.collide_hull([(*p, z) for p in c for z in (-1.4, min(shore(p) + 0.02, 0.05))])
    sheet(a, [POND], -0.14, 'M_Water_Pond')
    # the wooden fence round it, broken here and there
    rnd = random.Random(5)
    line = []
    for p, q, r in zip(POND, POND[1:] + POND[:1], POND[2:] + POND[:2]):
        n = Vector((r[1] - p[1], p[0] - r[0])).normalized() * 2.3
        line.append((q[0] + n.x, q[1] + n.y))
    fine = [line[0]]
    for q in line[1:] + line[:1]:
        while math.dist(fine[-1], q) > 2.0:
            d = math.dist(fine[-1], q)
            fine.append((fine[-1][0] + (q[0] - fine[-1][0]) * 2 / d, fine[-1][1] + (q[1] - fine[-1][1]) * 2 / d))
    hut = ring(WATCH)
    good = [edge_dist(p, POND) > 1.7 and not inside(p, POND) and path_gap(p) > 0.5 and not inside(p, hut) and edge_dist(p, hut) > 1.6 for p in fine]
    for k, (p, q) in enumerate(zip(fine, fine[1:])):
        if good[k]:
            a.cyl(0.05, 1.05, (*p, 0.52), WOOD, seg=7)
        if good[k] and good[k + 1] and k % 13 not in (4, 5) and path_gap(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) > 0.5:
            low = rnd.random() < 0.12
            a.tube([(*p, 0.95), (*q, 0.95)], 0.035, WOOD, seg=6)
            a.tube([(*p, 0.5), (*q, 0.12 if low else 0.5)], 0.035, WOOD, seg=6)
            bar(a, p, q, 0, 1.0, 0.1, None, True)
            FENCES.append((p, q, [], 0))
    # the hide: planks, long slits towards the water, open doorway
    f, u, v = rect(WATCH)
    r = ccw(f.rect(-u, u, -v, v))
    door = min(range(4), key=lambda i: path_gap(((r[i][0] + r[(i + 1) % 4][0]) / 2, (r[i][1] + r[(i + 1) % 4][1]) / 2)) + 100 * (math.dist(r[i], r[(i + 1) % 4]) < u))
    for i in range(4):
        d = math.dist(r[i], r[(i + 1) % 4])
        if i == door:
            holes = [(d / 2 - 0.7, d / 2 + 0.7, 0.09, 2.2, 'door', 2, 1)]
        else:
            n = max(1, int(d / 3))
            holes = cs.windows(d, n, 2.0, 1.15, 1.6, 'glazed', 1, 1)
        wall(a, r[i], r[(i + 1) % 4], 0, 2.7, holes, out=WOOD, inner=WOOD, t=0.12)
    big = f.rect(-u - 0.5, u + 0.5, -v - 0.5, v + 0.5)
    cs.block(a, big, 2.7, 2.86, WOOD, ROOF)
    flat(a, big, 2.7, WOOD, down=True)
    flat(a, r, 0.09, WOOD)
    a.collide_hull([(*p, z) for p in r for z in (0, 0.09)])
    for s in (-0.55, 0.55):
        bench(a, f, s * u, 0, 0.09, 2.2)
    x, y = f.p(0, 0)  # panel with the plants
    a.on(x, y, 0, f.turn)
    a.box((1.6, 0.05, 1.0), (0, 0, 1.4), GREEN)
    for s in (-0.7, 0.7):
        a.box((0.06, 0.06, 1.4), (s, 0, 0.7), WOOD)
    a.on()
    bar(a, f.p(-0.8, 0), f.p(0.8, 0), 0, 1.9, 0.1, None, True)
    return a


# ---- buildings ----

def roof(a, f, u, v, z, kind, over=0.45):
    """Hipped tiles or a flat roof with its edge, over a rectangle."""
    r = f.rect(-u - over, u + over, -v - over, v + over)
    if kind == 'flat':
        cs.block(a, r, z, z + 0.25, CONCRETE, ROOF)
        flat(a, r, z, 'M_Plaster_White', down=True)
        return
    mat = {'tiles': TILES, 'metal': GREY}[kind]
    u, v = u + over, v + over
    h = v * (0.42 if kind == 'tiles' else 0.25)
    ends = [(*f.p(s * (u - v), 0), z + h) for s in (-1, 1)]
    c = [(*p, z) for p in f.rect(-u, u, -v, v)]
    slope = math.hypot(v, h)
    for q in ([c[0], c[1], ends[1], ends[0]], [c[2], c[3], ends[0], ends[1]], [c[1], c[2], ends[1]], [c[3], c[0], ends[0]]):
        a0, d = Vector(q[0]), (Vector(q[1]) - Vector(q[0])).normalized()
        face(a, q, (0, 0, 1), mat, [((Vector(p) - a0).dot(d), 0 if i < 2 else slope) for i, p in enumerate(q)])
    flat(a, r, z, 'M_Plaster_White', down=True)
    a.collide_hull(c + ends)


def fit(a, f, u, v, z, kind, side, door):
    """Furniture against the wall away from the door; `side`: +1 or -1, the v side where the door is (0: on a short side)."""
    s = -side or 1

    def thing(u0, u1, v0, v1, z0, z1, mat, solid=True):
        p, q = f.p(u0, s * (v0 + v1) / 2), f.p(u1, s * (v0 + v1) / 2)
        bar(a, p, q, z + z0, z + z1, abs(v1 - v0), mat, solid)
    back, long = v - 0.35, u - 0.6
    if kind == 'lockers':
        for k in range(int(long * 2 / 0.62)):
            x = -long + 0.62 * k
            thing(x, x + 0.58, back - 0.5, back, 0.05, 1.85, 'M_Paint_Blue' if k % 4 else GREY)
        thing(-long, long, back - 1.35, back - 1.0, 0.4, 0.46, WOOD)
        for x in (-long + 0.3, long - 0.3):
            thing(x - 0.04, x + 0.04, back - 1.3, back - 1.05, 0, 0.4, BLACK, False)
    elif kind == 'bar':
        w = min(long, 3.2)
        thing(-w, w, back - 1.55, back - 0.95, 0, 1.05, WOOD)
        thing(-w - 0.05, w + 0.05, back - 1.62, back - 0.9, 1.05, 1.1, STONE, False)
        for h in (0.9, 1.35, 1.8):
            thing(-w, w, back - 0.28, back, h, h + 0.03, WOOD, False)
            for k in range(int(w * 5)):
                x, y = f.p(-w + 0.2 + 0.4 * k, s * (back - 0.14))
                a.cyl(0.035, 0.22, (x, y, z + h + 0.14), PAINTS[k % 4], seg=7)
        if long > 4:
            for x in (-long + 0.9, long - 0.9):
                if math.dist(f.p(x, 0.2 * s), door) > 3:
                    table(a, *f.p(x, 0.2 * s), z)
    elif kind == 'office':
        thing(-1.0, 0.8, back - 1.7, back - 0.95, 0.72, 0.76, WOOD)
        thing(-0.95, 0.75, back - 1.65, back - 1.0, 0, 0.72, GREY)
        thing(-0.3, 0.2, back - 0.75, back - 0.3, 0.42, 0.5, BLACK, False)
        thing(-0.3, 0.2, back - 0.36, back - 0.3, 0.5, 1.0, BLACK, False)
        thing(-0.45, 0.05, back - 1.22, back - 1.18, 0.85, 1.2, 'M_Display', False)
        thing(max(-long, -2.6), max(-long, -2.6) + 0.9, back - 0.42, back, 0, 1.9, GREY)
        if long > 4:
            for k in range(4):
                thing(long - 0.6 * k - 0.5, long - 0.6 * k, back - 0.5, back, 0.4, 0.46, 'M_Paint_Blue')
    elif kind == 'stable':
        for k in range(int(long * 2 / 3) + 1):
            thing(-long + 3 * k - 0.05, -long + 3 * k + 0.05, back - 3.0, back, 0, 1.5, WOOD)
        for k in range(int(long * 2 / 3)):
            thing(-long + 3 * k + 0.05, -long + 3 * k + 1.7, back - 3.05, back - 2.95, 0, 1.3, WOOD)
            thing(-long + 3 * k + 0.1, -long + 3 * k + 2.9, back - 2.8, back, 0, 0.03, 'M_Cloth_Beige', False)
    else:
        for x in range(int(long * 2 / 1.3)):
            thing(-long + 1.3 * x, -long + 1.3 * x + 1.2, back - 0.45, back, 0.4 + 0.1 * (x % 2), 1.5, WOOD)


def house(a, i, spots):
    high, storeys, mat, top, kind = HOUSES[i]
    f, u, v = rect(i)
    r = ccw(f.rect(-u, u, -v, v))
    mids = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(r, r[1:] + r[:1])]
    blocked = [ring(j) for j in HOUSES if j != i] + [[loc(p) for p in HALL], ring('w425484914'), ring('w425484919')]
    if i == 'w425484943':
        v -= 0.8  # the map's path cuts its corner
        r = ccw(f.rect(-u, u, -v, v))
        mids = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(r, r[1:] + r[:1])]

    def cost(k):
        n = Vector((mids[k][0] - f.o[0], mids[k][1] - f.o[1])).normalized()
        out = (mids[k][0] + n.x * 2.2, mids[k][1] + n.y * 2.2)
        home = ZONES[zone(f.o)]
        return (path_gap(mids[k]) + 1000 * (not inside(out, home) or edge_dist(out, home) < 0.8) + 1000 * any(inside(out, b) or edge_dist(out, b) < 1.0 for b in blocked), k)
    door = min(range(4), key=cost)
    z = 0.1
    for k in range(4):
        p, q = r[k], r[(k + 1) % 4]
        d = math.dist(p, q)
        n = max(1, int(d / 3.0)) | 1  # odd: one in the middle
        holes = []
        for m in range(n):
            c = d * (m + 0.5) / n
            if k == door and m == n // 2:
                w = 1.2 if kind == 'stable' else 0.75
                holes.append((c - w, c + w, z, 2.35, 'door', 2, 1))
            elif d / n > 1.7:
                holes.append((c - 0.6, c + 0.6, 1.05, 2.3, 'glazed', 2, 2))
        for s in range(1, storeys):
            holes += [(d * (m + 0.5) / n - 0.55, d * (m + 0.5) / n + 0.55, high * s + 0.95, high * s + 2.4, 'window', 2, 2) for m in range(n)]
        wall(a, p, q, 0, high * storeys, holes, out=mat, inner=CREAM, t=0.25)
        if mat != WOOD:
            for (s0, s1) in ((0, d * 0.5 - 1.3), (d * 0.5 + 1.3, d)) if k == door else ((0, d),):  # stone foot
                e = [(p[0] + (q[0] - p[0]) * s / d, p[1] + (q[1] - p[1]) * s / d) for s in (s0, s1)]
                bar(a, *e, 0, 0.5, 0.06, LUSERNA)
    flat(a, r, z, 'M_Floor_Resin' if kind != 'stable' else EARTH)
    a.collide_hull([(*p, h) for p in r for h in (0, z)])
    flat(a, r, high - 0.15, 'M_Plaster_White', down=True)
    if storeys > 1:
        a.collide_hull([(*p, h) for p in r for h in (high - 0.15, high)])
    roof(a, f, u, v, high * storeys, top)
    dv = (mids[door][0] - f.o[0]) * -f.s + (mids[door][1] - f.o[1]) * f.c
    side = 0 if abs(dv) < v * 0.5 else 1 if dv > 0 else -1
    fit(a, f, u, v, z, kind, side, mids[door])
    n = max(1, round(u / 4))
    for k in range(n):
        x, y = f.p(-u + 2 * u * (k + 0.5) / n, 0)
        a.cyl(0.16, 0.03, (x, y, high - 0.17), LIGHT, seg=12)
        spots.append((x, y, high - 0.5, 9, 9))
    return door, mids[door]


def riding_hall(a, spots):
    f, u, v = rect(None, HALL)
    r = ccw(f.rect(-u, u, -v, v))
    for k in range(4):
        p, q = r[k], r[(k + 1) % 4]
        d = math.dist(p, q)
        n = 11 if d > v * 2.2 else 5
        holes = cs.windows(d, n, 2.6, 3.4, 4.6, 'glazed', 3, 1)
        if d < v * 2.2 or k in (0, 2):  # a wide door in the middle of every side it can be reached from
            holes.append((d / 2 - 1.6, d / 2 + 1.6, 0.09, 3.0, 'door', 2, 1))
        wall(a, p, q, 0, 5.4, holes, out='M_Brick_Turin', inner=CREAM, t=0.35)
    flat(a, r, 0.09, GRAVEL)
    a.collide_hull([(*p, z) for p in r for z in (0, 0.09)])
    roof(a, f, u, v, 5.4, 'metal')
    arena = (u - 9, v - 7)
    flat(a, f.rect(-arena[0], arena[0], -arena[1], arena[1]), 0.1, 'M_Cloth_Beige')
    for s in (-1, 1):  # kicking boards, open in the middle of the long sides and at the ends
        for t in (-1, 1):
            bar(a, f.p(t * 1.8, s * arena[1]), f.p(t * arena[0], s * arena[1]), 0.09, 1.3, 0.08, WOOD, True)
            bar(a, f.p(t * arena[0], s * 1.8), f.p(t * arena[0], s * arena[1]), 0.09, 1.3, 0.08, WOOD, True)
    for k in range(8):  # steel frames, none in front of the doors
        x = -u + 2 * u * (k + 0.5) / 8
        bar(a, f.p(x, -v + 0.3), f.p(x, v - 0.3), 5.0, 5.3, 0.16, GREY)
        for s in (-1, 1):
            bar(a, f.p(x - 0.1, s * (v - 0.45)), f.p(x + 0.1, s * (v - 0.45)), 0.09, 5.0, 0.2, GREY, True)
        spots.append((*f.p(x, 0), 4.6, 22, 17))
        bar(a, f.p(x - 0.6, 0), f.p(x + 0.6, 0), 4.92, 4.99, 0.2, LIGHT)
    for k in range(5):
        jump(a, Frame(*f.p(-arena[0] + 6 + k * (arena[0] - 6) / 2, (-1) ** k * 4), f.turn + 90 + 20 * (-1) ** k), k)
    for s in (-1, 1):  # stands of three steps along one side
        for k in range(3):
            bar(a, f.p(s * 4, -v + 1.2 + 0.9 * k), f.p(s * (u - 4), -v + 1.2 + 0.9 * k), 0.09, 0.09 + 0.4 * (3 - k), 0.9, WOOD, True)


def round_pen(a, spots):
    r = ccw(ring(ROUND))
    c = middle(r)
    n = len(r)
    for k, (p, q) in enumerate(zip(r, r[1:] + r[:1])):
        a.cyl(0.11, 3.3, (*p, 1.65), WOOD, seg=8)
        a.collide((0.22, 0.22, 3.3), (*p, 1.65))
        bar(a, p, q, 3.1, 3.3, 0.12, WOOD)
        if k % (n // 2):
            bar(a, p, q, 0.06, 1.3, 0.06, WOOD, True)
        e = [(c[0] + (s[0] - c[0]) * 1.07, c[1] + (s[1] - c[1]) * 1.07, 3.25) for s in (p, q)]
        a.quad([*e, (*c, 5.4)], TILES)
        a.quad([*e[::-1], (*c, 5.36)], WOOD)
    flat(a, r, G + 0.02, GRAVEL)
    spots.append((*c, 3.2, 12, 10))


# ---- sports ----

def jump(a, f, k):
    """A show jump: two wings, two poles."""
    m = PAINTS[k % 4]
    for s in (-1, 1):
        bar(a, f.p(s * 1.7, -0.25), f.p(s * 1.7, 0.25), K, 1.35, 0.06, WHITE)
        for z in (0.35, 0.7, 1.05):
            bar(a, f.p(s * 1.7, 0), f.p(s * 2.3, 0), z, z + 0.07, 0.05, m)
        bar(a, f.p(s * 2.3, -0.25), f.p(s * 2.3, 0.25), K, 1.1, 0.06, WHITE)
    for z in (0.5, 0.85):
        for i in range(6):
            p, q = f.p(-1.7 + 3.4 * i / 6, 0), f.p(-1.7 + 3.4 * (i + 1) / 6, 0)
            a.tube([(*p, z), (*q, z)], 0.05, m if i % 2 else WHITE, seg=8)
    bar(a, f.p(-2.3, 0), f.p(2.3, 0), K, 1.0, 0.12, None, True)


def track(a):
    """400 m in red clay round the rugby pitch: six lanes, radius 36.5 m, straights 84.39 m."""
    f, _u, _v = rect('w1385612307')
    half, r = 42.195, 36.5

    def oval(d, n=24):
        pts = []
        for s in (1, -1):
            pts += [f.p(s * half + s * (r + d) * math.sin(math.pi * k / n), s * (-(r + d) * math.cos(math.pi * k / n))) for k in range(n + 1)]
        return pts

    def band(d0, d1, z, mat):
        p, q = oval(d0), oval(d1)
        for i in range(len(p)):
            j = (i + 1) % len(p)
            flat(a, [p[i], q[i], q[j], p[j]], z, mat)
    band(0, 7.32, P + 0.02, CLAY)
    for k in range(7):
        band(1.22 * k - 0.025, 1.22 * k + 0.025, P + 0.024, 'M_Road_Paint_White')
    stroke(a, f, (half, -r), (half, -r - 7.32), P + 0.027, 0.08)
    for s in (-1, 1):  # half circles for jumps and javelin
        o = f.p(s * half, 0)
        a0 = math.radians(f.turn) + (0 if s > 0 else math.pi)
        flat(a, pr.disc(o, 14, 16, a0 - math.pi / 2, a0 + math.pi / 2), P + 0.01, CLAY)
    hu, hv = 40, 29  # rugby
    flat(a, f.rect(-hu - 1, hu + 1, -hv - 1, hv + 1), P + 0.004, GRASS)
    outline(a, f, hu, hv, P + 0.016, 0.08)
    for x in (-hu + 8, -18, 0, 18, hu - 8):
        stroke(a, f, (x, -hv), (x, hv), P + 0.018, 0.08)
    for s in (-1, 1):  # the tall goals
        for y in (-2.8, 2.8):
            x_, y_ = f.p(s * (hu - 8), y)
            a.cyl(0.055, 8, (x_, y_, 4), WHITE, seg=8)
            a.collide((0.16, 0.16, 8), (x_, y_, 4))
        a.tube([(*f.p(s * (hu - 8), -2.8), 3.0), (*f.p(s * (hu - 8), 2.8), 3.0)], 0.05, WHITE, seg=8)
    pit = Frame(*loc((459, 41)), f.turn)  # long jump
    flat(a, pit.rect(-26, 26, -0.61, 0.61), P + 0.03, CLAY)
    flat(a, pit.rect(26, 35, -1.4, 1.4), P + 0.03, 'M_Cloth_Beige')
    flat(a, pit.rect(-35, -26, -1.4, 1.4), P + 0.03, 'M_Cloth_Beige')
    for s in (-26, 24):
        stroke(a, pit, (s + 1, -0.61), (s + 1, 0.61), P + 0.035, 0.2)
    # steeplechase barrier and the high jump's bed
    b = Frame(*loc((486, -38)), f.turn + 90)
    bar(a, b.p(-2, 0), b.p(2, 0), 0.78, 0.914, 0.13, WHITE, True)
    for s in (-1.7, 1.7):
        bar(a, b.p(s, -0.6), b.p(s, 0.6), K, 0.8, 0.08, 'M_Paint_Red')
    h = Frame(*loc((518.5, 88)), f.turn + 90)
    bar(a, h.p(-2.5, 0), h.p(2.5, 0), K, 0.75, 3.0, 'M_Paint_Blue', True)
    for s in (-2.0, 2.0):
        a.cyl(0.03, 1.9, (*h.p(s, -1.8), 0.95), WHITE, seg=6)
    a.tube([(*h.p(-2.0, -1.8), 1.5), (*h.p(2.0, -1.8), 1.5)], 0.015, 'M_Paint_Red', seg=6)


def court_gates(f, u, v, o=0.9):
    """The middle of the long sides: behind the goals there is no room."""
    return [f.p(0, s * (v + o)) for s in (-1, 1)]


def pitches(a):
    for i, mat in (('w425484909', TURF), ('w425484913', TURF), ('w425484917', TURF), ('w425484906', CLAY), ('w425484908', CLAY), ('w425484911', CLAY)):
        f, u, v = rect(i)
        flat(a, f.rect(-u, u, -v, v), K, mat)
        tennis(a, f, K + 0.004, net=mat == TURF, chair=False)
    f, u, v = rect('w425484916')  # football
    flat(a, f.rect(-u, u, -v, v), K, TURF)
    outline(a, f, u - 1.5, v - 1.5, K + 0.005, 0.1)
    stroke(a, f, (0, -v + 1.5), (0, v - 1.5), K + 0.006, 0.1)
    cs.arc(a, f, (0, 0), 6, 0, 2 * math.pi, K + 0.006, 0.1, 32)
    for s in (-1, 1):
        for y in (-9, 9):
            stroke(a, f, (s * (u - 1.5), y), (s * (u - 11), y), K + 0.006, 0.1)
        stroke(a, f, (s * (u - 11), -9), (s * (u - 11), 9), K + 0.006, 0.1)
        cs.goal(a, f, s * (u - 1.5), s, 6, 2)
    for i, mat in (('w425484914', TURF), ('w425484919', TURF)):  # five-a-side
        f, u, v = rect(i)
        flat(a, f.rect(-u, u, -v, v), K, mat)
        outline(a, f, u - 1.2, v - 1.2, K + 0.005, 0.08)
        stroke(a, f, (0, -v + 1.2), (0, v - 1.2), K + 0.006, 0.08)
        cs.arc(a, f, (0, 0), 3, 0, 2 * math.pi, K + 0.006, 0.08, 24)
        for s in (-1, 1):
            cs.arc(a, f, (s * (u - 1.2), 0), 6, math.pi / 2 if s > 0 else -math.pi / 2, 3 * math.pi / 2 if s > 0 else math.pi / 2, K + 0.006, 0.08)
            cs.goal(a, f, s * (u - 1.2), s, 3, 2)
        e = 0.5
        fence(a, f.rect(-u - e, u + e, -v - e, v + e), court_gates(f, u, v, e), h=4.0, screen=0)
        FENCES.extend((p, q, court_gates(f, u, v, e), 1.5) for p, q in zip(*(lambda r: (r, r[1:] + r[:1]))(f.rect(-u - e, u + e, -v - e, v + e))))
    for i, gates in (('w425484924', 2),):  # the riding field: sand, white rail, jumps
        r = ring(i)
        sheet(a, [r], K - 0.01, 'M_Cloth_Beige')
        far = sorted(zip(r, r[1:] + r[:1]), key=lambda s: path_gap(((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2)))[:gates]
        for p, q in zip(r, r[1:] + r[:1]):
            d = math.dist(p, q)
            n = max(1, round(d / 3))
            pts = [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1)]
            for k, (s, e) in enumerate(zip(pts, pts[1:])):
                a.cyl(0.05, 1.2, (*s, 0.6), WHITE, seg=6)
                if (p, q) in far and k == n // 2 or path_gap(((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)) < 0.8:
                    continue
                for z in (0.6, 1.12):
                    bar(a, s, e, z, z + 0.1, 0.04, WHITE)
                bar(a, s, e, 0, 1.2, 0.1, None, True)
                FENCES.append((s, e, [], 0))
        f, u, v = rect(i)
        for k in range(8):
            jump(a, Frame(*f.p(-u * 0.68 + (k % 4) * u * 0.45, (-1) ** (k // 4) * v * 0.42 + 3 * (-1) ** k), f.turn + 35 * k), k)
    for x, y, look in ((602, 100, (604, 128)), (650, 168, (625, 140)), (570, 145, (590, 150)), (672, 80, (640, 80)), (604, 60, (640, 80)), (462, 100, (437, 96)),
                       (464, 110, (486, 130)), (664, 66, (700, 105)), (748, 108, (705, 105))):
        p = loc((x, y))
        if path_gap(p) > 0.6:
            cs.pole(a, *p, loc(look), 10)
            a.collide((0.3, 0.3, 3), (*p, 1.5))


def sport():
    a = Church('SM_Armi_Sport', 'Landmarks', 260000)
    spots = []
    track(a)
    pitches(a)
    riding_hall(a, spots)
    round_pen(a, spots)
    a.doors = {}
    for i in HOUSES:
        a.doors[i] = house(a, i, spots)
    # the fence of the military ground, open wherever a path crosses it
    z = ZONES['middle']
    gates = [loc((464, -99)), loc((763, 111)), loc((400, 9))]
    for k, (p, q) in enumerate(zip(z, z[1:] + z[:1])):
        for _ in range(20):  # no post in the middle of a path at the corners
            d = math.dist(p, q)
            u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
            if d > 4 and path_gap(p) < 0.6:
                p = (p[0] + u[0] * 0.3, p[1] + u[1] * 0.3)
            if d > 4 and path_gap(q) < 0.6:
                q = (q[0] - u[0] * 0.3, q[1] - u[1] * 0.3)
        d = math.dist(p, q)
        if d < 1:
            continue
        m = [g for g in gates if seg_dist(g, p, q) < 25 and 3 < math.dist(p, q)]
        on = []
        for g in m:
            t = max(4, min(d - 4, ((g[0] - p[0]) * (q[0] - p[0]) + (g[1] - p[1]) * (q[1] - p[1])) / d)) if d > 9 else None
            if t:
                on.append((p[0] + (q[0] - p[0]) * t / d, p[1] + (q[1] - p[1]) * t / d))
        on = [g for g in on if all(math.dist(g, c) > 4.5 for c in crossings(p, q))]
        closed_by(a, [p, q], on, closed=False)
    a.spots = spots
    return a


# ---- toys, kiosks, statues ----

def swing(a, x, y, turn=0.0):
    f = Frame(x, y, turn)
    for s in (-1.8, 1.8):
        for v in (-0.9, 0.9):
            a.tube([(*f.p(s, v), 0.05), (*f.p(s, 0), 2.3)], 0.045, WOOD, seg=8)
        bar(a, f.p(s, -0.8), f.p(s, 0.8), 0, 1.2, 0.1, None, True)
    a.tube([(*f.p(-1.8, 0), 2.3), (*f.p(1.8, 0), 2.3)], 0.05, GREY, seg=8)
    for c in (-0.8, 0.8):
        for s in (-0.22, 0.22):
            a.tube([(*f.p(c + s, 0), 2.3), (*f.p(c + s, 0), 0.5)], 0.008, GREY, seg=4)
        bar(a, f.p(c - 0.25, 0), f.p(c + 0.25, 0), 0.45, 0.49, 0.2, 'M_Rubber_Black')


def seesaw(a, x, y, turn):
    f = Frame(x, y, turn)
    a.tube([(*f.p(-1.5, 0), 0.35), (*f.p(1.5, 0), 0.8)], 0.06, 'M_GTT_Yellow', seg=8)
    a.cyl(0.12, 0.55, (x, y, 0.3), 'M_Paint_Blue', seg=10)
    for s, z in ((-1.4, 0.42), (1.4, 0.85)):
        bar(a, f.p(s - 0.15, 0), f.p(s + 0.15, 0), z, z + 0.04, 0.3, 'M_Paint_Red')
        a.tube([(*f.p(s * 0.8, -0.2), z + 0.25), (*f.p(s * 0.8, 0.2), z + 0.25)], 0.015, GREY, seg=5)
    bar(a, f.p(-1.4, 0), f.p(1.4, 0), 0, 0.7, 0.2, None, True)


def web(a, x, y):
    """The climbing pyramid of ropes."""
    a.cyl(0.07, 4.2, (x, y, 2.1), GREY, seg=10)
    feet = [(x + 3 * math.cos(math.pi / 3 * k), y + 3 * math.sin(math.pi / 3 * k), 0.1) for k in range(6)]
    for k in range(6):
        p, q = feet[k], feet[(k + 1) % 6]
        a.tube([p, (x, y, 4.1)], 0.018, 'M_Paint_Red', seg=5)
        for t in (0.12, 0.3, 0.48, 0.66, 0.82):
            a.tube([tuple(p[i] + ((x, y, 4.1)[i] - p[i]) * t for i in range(3)), tuple(q[i] + ((x, y, 4.1)[i] - q[i]) * t for i in range(3))], 0.012, 'M_Paint_Red', seg=4)
    a.collide((1.2, 1.2, 3), (x, y, 1.5))


def playgrounds(a):
    spots = [((563, 233), 9.5), ((580, 247), 6.5), ((549, -132.5), 7.0), ((268, 301), 7.5), ((288, 312), 7.0)]
    for (x, y), r in spots:  # blue and red rubber islands
        c = loc((x, y))
        flat(a, pr.disc(c, r, 28), P + 0.02, PLAY if r != 9.5 else 'M_Hard_Court_Blue')
    for (x, y) in ((560, 233), (549, -132.5), (268, 301)):
        ta.playground(a, loc((x, y)))
    for x, y, t in ((571, 230, 20), (290, 316, -60), (294, 270, 10), (557, -141, 25)):
        swing(a, *loc((x, y)), t)
    for x, y, t in ((577, 250, 40), (293, 308, 15), (555, 226, 70)):
        seesaw(a, *loc((x, y)), t)
    web(a, *loc((583, 244)))
    web(a, *loc((284, 311)))
    # the round carousel of the rides, next to the bar
    pr.HOUSES['w1115555715'] = [loc((x, y)) for x, y in ((318, 279), (326, 279), (326, 287), (318, 287))]
    pr.carousel(a)
    # a small covered dodgem floor
    f = Frame(*loc(DODGEM), 28)
    flat(a, f.rect(-7, 7, -4.5, 4.5), P + 0.03, GREY)
    for u in (-7, 7):
        for v in (-4.5, 4.5):
            a.cyl(0.08, 3.4, (*f.p(u, v), 1.7), 'M_Paint_Red', seg=8)
            a.collide((0.2, 0.2, 3.4), (*f.p(u, v), 1.7))
    cs.block(a, f.rect(-7.4, 7.4, -4.9, 4.9), 3.4, 3.75, 'M_GTT_Yellow', WHITE)
    flat(a, f.rect(-7.4, 7.4, -4.9, 4.9), 3.4, WHITE, down=True)
    for k, (u, v, t) in enumerate(((-4, 2, 30), (-1, -2, 100), (3, 1.5, -40), (5, -2, 200), (0.5, 2.4, 10))):
        c = f.p(u, v)
        a.on(*c, P + 0.03, f.turn + t)
        a.box((1.7, 1.05, 0.38), (0, 0, 0.3), PAINTS[k % 4], bevel=0.12, seg=2)
        a.box((1.85, 1.2, 0.14), (0, 0, 0.17), 'M_Rubber_Black', bevel=0.05)
        a.box((0.12, 0.8, 0.5), (-0.55, 0, 0.6), BLACK, bevel=0.04)
        a.cyl(0.02, 2.9, (-0.75, 0, 1.8), GREY, seg=5)
        a.on()
        a.collide((1.5, 1.5, 0.7), (*c, 0.4))


def bowls(a):
    for i in ('w425484921', 'w1311366022'):
        f, u, v = rect(i)
        flat(a, f.rect(-u, u, -v, v), P + 0.02, 'M_Cloth_Beige')
        n = max(2, round(v * 2 / 3.6))
        for k in range(n + 1):
            y = -v + 2 * v * k / n
            bar(a, f.p(-u, y), f.p(u, y), 0, 0.2, 0.06, WOOD, True)
        for s in (-1, 1):
            bar(a, f.p(s * u, -v), f.p(s * u, v), 0, 0.3, 0.08, WOOD, True)
        rnd = random.Random(i)
        for k in range(9):
            x, y = f.p(rnd.uniform(0, u - 0.6), rnd.uniform(-v + 0.4, v - 0.4))
            a.lathe([(0, 0), (0.038, 0.016), (0.053, 0.053), (0.038, 0.09), (0, 0.106)], (x, y, P + 0.02), BRONZE if k % 2 else BLACK, seg=9)
    for x, y in ((657, 300), (782, -209)):  # petanque
        f = Frame(*loc((x, y)), 62)
        flat(a, f.rect(-7, 7, -4, 4), P + 0.015, GRAVEL)
        for s in (-1, 1):
            bar(a, f.p(-7, 4 * s), f.p(7, 4 * s), 0, 0.18, 0.12, WOOD)
        bench(a, f, 0, 5.2, G)


def gym(a):
    c = loc((573.3, -269.2))
    flat(a, pr.disc(c, 8.6, 32), P + 0.02, PLAY)
    for k in range(6):  # bars of three heights
        f = Frame(c[0] + 4.6 * math.cos(k * 1.047), c[1] + 4.6 * math.sin(k * 1.047), 90 + k * 60)
        h = (2.4, 1.6, 2.1)[k % 3]
        for s in (-1.1, 1.1):
            a.cyl(0.045, h, (*f.p(s, 0), h / 2), 'M_Paint_Blue', seg=8)
            a.collide((0.14, 0.14, h), (*f.p(s, 0), h / 2))
        a.tube([(*f.p(-1.1, 0), h - 0.06), (*f.p(1.1, 0), h - 0.06)], 0.02, GREY, seg=8)
        if h == 1.6:  # parallel
            a.tube([(*f.p(-1.1, 0.5), 1.2), (*f.p(1.1, 0.5), 1.2)], 0.02, GREY, seg=8)
            for s in (-1.1, 1.1):
                a.cyl(0.03, 1.2, (*f.p(s, 0.5), 0.6), 'M_Paint_Blue', seg=8)
    r = ring('w1095579832')
    sheet(a, [r], P + 0.02, PLAY)
    m = middle(r)
    for k in range(5):  # machines
        f = Frame(m[0] + 4.2 * math.cos(k * 1.257), m[1] + 4.2 * math.sin(k * 1.257), k * 72)
        a.cyl(0.06, 1.7, (*f.p(0, 0), 0.85), 'M_Paint_Teal', seg=10)
        a.tube([(*f.p(0, 0), 1.5), (*f.p(0.45, 0), 1.35), (*f.p(0.5, 0), 0.5)], 0.03, 'M_GTT_Yellow', seg=8)
        bar(a, f.p(0.3, 0), f.p(0.7, 0), 0.46, 0.52, 0.34, BLACK)
        for s in (-0.3, 0.3):
            a.tube([(*f.p(0, 0), 1.6), (*f.p(-0.35, s), 1.2)], 0.02, 'M_GTT_Yellow', seg=6)
        a.collide((0.5, 0.5, 1.6), (*f.p(0.2, 0), 0.8))


def animals(a):
    """Dog areas (big, medium, small) and the cat colony."""
    r = ccw(ring('w54740249'))
    f, u, v = rect('w54740249')
    closed_by(a, [f.p(-u + 1, -v + 1), f.p(u - 1, -v + 1), f.p(u - 1, v - 1), f.p(-u + 1, v - 1)],
              [f.p(-u * 0.55, -v + 1), f.p(-u * 0.55, v - 1), f.p(u * 0.3, -v + 1), f.p(u * 0.3, v - 1), f.p(u * 0.8, -v + 1), f.p(u * 0.8, v - 1)], h=1.5, gap=1.8)
    assert r
    for s in (0.12, 0.6):
        closed_by(a, [f.p(u * s, -v + 1), f.p(u * s, v - 1)], [f.p(u * s, 0)], h=1.5, closed=False, gap=1.6)
    for s in (-0.5, 0.35, 0.8):  # a bench, a ramp, a hoop for every area
        bench(a, f, u * s, -v * 0.4, G)
        q = Frame(*f.p(u * s, v * 0.35), f.turn)
        for t in (-1, 1):
            a.quad([(*q.p(t * 1.8, -0.4), 0.08), (*q.p(t * 1.8, 0.4), 0.08), (*q.p(0, 0.4), 0.8), (*q.p(0, -0.4), 0.8)], 'M_Paint_Red' if t > 0 else 'M_GTT_Yellow', both=True)
        a.collide_hull([(*q.p(u_, v_), z) for u_, z in ((-1.8, 0.0), (1.8, 0.0), (0, 0.8)) for v_ in (-0.4, 0.4)])
    f, u, v = rect('w330962020')
    c = f.rect(-u + 0.5, u - 0.5, -v + 0.5, v - 0.5)
    gate = min(((c[i][0] + c[(i + 1) % 4][0]) / 2, (c[i][1] + c[(i + 1) % 4][1]) / 2) for i in range(4)) if False else min(
        [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(c, c[1:] + c[:1])], key=path_gap)
    closed_by(a, c, [gate], h=2.0, gap=1.5)
    for k in range(7):  # little wooden houses
        q = Frame(*f.p(-u + 3 + k * (2 * u - 6) / 6, v * 0.45 * (-1) ** k), f.turn + 15 * (-1) ** k)
        for w in (-0.45, 0.45):
            bar(a, q.p(w, -0.35), q.p(w, 0.35), 0.15, 0.75, 0.04, WOOD)
        bar(a, q.p(-0.45, 0.35), q.p(0.45, 0.35), 0.15, 0.75, 0.04, WOOD)
        bar(a, q.p(-0.45, 0), q.p(0.45, 0), 0.12, 0.17, 0.74, WOOD)
        a.quad([(*q.p(-0.6, -0.5), 0.72), (*q.p(0.6, -0.5), 0.72), (*q.p(0.6, 0.45), 0.92), (*q.p(-0.6, 0.45), 0.92)], GREEN, both=True)
        a.collide((0.8, 0.8, 0.9), (*q.o, 0.45))


def monument(a):
    """Ai Caduti di Nassiriya: nineteen slender figures on a stepped granite base, an inscribed block before them."""
    f = Frame(*loc((392, 34)), 64)
    flat(a, f.rect(-4, 4, -4, 4), P + 0.01, GRAVEL)
    for k, (u, v) in enumerate(((2.0, 1.5), (1.6, 1.15), (1.25, 0.85))):
        bar(a, f.p(-u, 0), f.p(u, 0), 0, 0.24 + 0.18 * k, v * 2, STONE if k < 2 else LUSERNA, k == 0)
    bar(a, f.p(-1.25, 0), f.p(1.25, 0), 0, 2.0, 1.7, None, True)
    rnd = random.Random(19)
    for k in range(19):
        u, v = ((k % 7) - 3) * 0.32 + rnd.uniform(-0.05, 0.05), (k // 7 - 1) * 0.42 + rnd.uniform(-0.05, 0.05)
        h = 1.2 + 0.25 * (k // 7) + rnd.uniform(-0.1, 0.1)
        x, y = f.p(u, v)
        a.lathe([(0.10, 0), (0.075, 0.12 * h), (0.09, 0.45 * h), (0.075, 0.58 * h), (0.135, 0.80 * h), (0.10, 0.85 * h), (0.035, 0.87 * h), (0.055, 0.92 * h),
                 (0.05, 0.97 * h), (0.0, h)], (x, y, 0.6), BRONZE, seg=9)
    n = (f.s, -f.c, 0)
    bar(a, f.p(-0.9, -1.4), f.p(0.9, -1.4), 0.2, 0.95, 0.22, STONE)
    text(a, 'AI CADUTI\nDI NASSIRIYA\n12 novembre 2003', 0.1, (*f.p(0, -1.515), 0.62), n, BLACK)
    posts = [f.p(u, v) for u, v in ((-3.4, -3.4), (0, -3.4), (3.4, -3.4), (3.4, 0), (3.4, 3.4), (0, 3.4), (-3.4, 3.4), (-3.4, 0))]
    for p in posts:
        a.cyl(0.05, 0.8, (*p, 0.4), BLACK, seg=8)
    for p, q in list(zip(posts, posts[1:] + posts[:1]))[2:]:  # the chain, open towards the plate
        a.tube([(*p, 0.72), ((p[0] * 2 + q[0]) / 3, (p[1] * 2 + q[1]) / 3, 0.52), ((p[0] + q[0] * 2) / 3, (p[1] + q[1] * 2) / 3, 0.52), (*q, 0.72)], 0.014, BLACK, seg=5)


def sculpture(a):
    """Punti di vista: three bronze columns of 12 m, their profile sliding out of line as they rise."""
    for j, (x, y) in enumerate(((326.5, 354.5), (333.5, 358.0), (340.0, 360.5))):
        c = loc((x, y))
        rows = []
        for k in range(49):
            z = 12.0 * k / 48
            r = 0.62 + 0.26 * math.sin(z * 1.9 + j * 2.1) + 0.12 * math.sin(z * 4.3 + j)
            ox, oy = 0.34 * math.sin(z * 0.95 + j * 1.7), 0.34 * math.cos(z * 1.25 + j * 0.9)
            k_ = 0.75 if k == 48 else 1
            rows.append([(c[0] + ox + r * k_ * (1 + 0.25 * math.cos(2 * t + z)) * math.cos(t), c[1] + oy + r * k_ * (1 + 0.25 * math.cos(2 * t + z)) * math.sin(t), z)
                         for t in [2 * math.pi * i / 20 for i in range(21)]])
        a.grid(rows, BRONZE)
        a.quad([p for p in rows[-1][:-1]], BRONZE)
        a.collide((1.5, 1.5, 12), (*c, 6))


def small_things(a):
    # kiosks at the northern corner and near the pools
    for n, (x, y, turn) in enumerate(((606, -291, 64), (352, 272, 64))):
        f = Frame(*loc((x, y)), turn)
        cs.block(a, f.rect(-2.2, 2.2, -1.5, 1.5), 0, 1.0, 'M_Paint_Green')
        bar(a, f.p(-2.2, 1.45), f.p(2.2, 1.45), 1.0, 2.6, 0.1, 'M_Paint_Green', True)
        for u in (-2.15, 2.15):
            bar(a, f.p(u, -1.45), f.p(u, 1.5), 1.0, 2.6, 0.08, GREEN)
        flat(a, f.rect(-2.3, 2.3, -1.75, 1.6), 1.03, STONE)
        cs.block(a, f.rect(-2.7, 2.7, -2.3, 1.9), 2.6, 2.75, GREEN, ROOF)
        flat(a, f.rect(-2.7, 2.7, -2.3, 1.9), 2.6, WHITE, down=True)
        for k in range(8):
            a.cyl(0.035, 0.24, (*f.p(-1.8 + 0.5 * k, 1.1), 1.16), PAINTS[k % 4], seg=7)
        for k in (-1, 1):
            c = f.p(3.2 * k, -4.0)
            if path_gap(c) > 1.0:
                table(a, *c, WALK)
                umbrella(a, *c, WALK, cloth=WHITE if k > 0 else 'M_Paint_Red')
    # tables outside the bar and the picnic area
    for x, y in ((318, 265), (314, 271), (322, 269)):
        c = loc((x, y))
        table(a, *c, WALK)
        umbrella(a, *c, WALK, cloth='M_Cloth_Beige')
    for x, y in ((470, 183), (478, 190), (500, 196), (508, 204), (850, -110), (842, -102), (612, -236), (604, -230)):
        c = loc((x, y))
        if path_gap(c) < 1.6:
            continue
        f = Frame(*c, 64)
        bar(a, f.p(-0.9, 0), f.p(0.9, 0), 0.72, 0.78, 0.75, WOOD)
        for s in (-0.7, 0.7):
            bar(a, f.p(-0.9, s), f.p(0.9, s), 0.42, 0.47, 0.28, WOOD)
        for s in (-0.65, 0.65):
            bar(a, f.p(s, -0.75), f.p(s, 0.75), 0.36, 0.42, 0.08, WOOD)
            bar(a, f.p(s, -0.12), f.p(s, 0.12), 0, 0.72, 0.08, WOOD)
        bar(a, f.p(-0.9, 0), f.p(0.9, 0), 0, 0.78, 1.6, None, True)
    # public toilets: three cabins, the middle one open
    f = Frame(*loc((349.5, 251)), 64)
    for k, (u0, u1) in enumerate(((-2.4, -0.8), (-0.8, 0.8), (0.8, 2.4))):
        bar(a, f.p(u0, 1.0), f.p(u1, 1.0), 0, 2.4, 0.1, GREEN, True)
        bar(a, f.p(u0, -1.0), f.p(u0, 1.0), 0, 2.4, 0.1, GREEN, True)
        if k != 1:
            bar(a, f.p(u0, -1.0), f.p(u1, -1.0), 0, 2.4, 0.1, GREY, True)
    bar(a, f.p(2.4, -1.0), f.p(2.4, 1.0), 0, 2.4, 0.1, GREEN, True)
    cs.block(a, f.rect(-2.6, 2.6, -1.2, 1.2), 2.4, 2.55, GREEN, ROOF)
    x, y = f.p(0, 0.55)
    a.lathe([(0.12, 0), (0.1, 0.3), (0.2, 0.42), (0.17, 0.42)], (x, y, WALK), WHITE, seg=12)
    # the plaque of the maples: white rounded sign in a steel arch
    f = Frame(*loc((580, 371)), -20)
    a.tube([(*f.p(-0.42, 0), 0), (*f.p(-0.42, 0), 1.25), (*f.p(-0.3, 0), 1.42), (*f.p(0.3, 0), 1.42), (*f.p(0.42, 0), 1.25), (*f.p(0.42, 0), 0)], 0.025, GREY, seg=8)
    bar(a, f.p(-0.36, 0), f.p(0.36, 0), 0.75, 1.32, 0.02, WHITE)
    text(a, "29 ACERI\ndonati alla Citta'\ndi Torino", 0.07, (*f.p(0, -0.015), 1.04), (f.s, -f.c, 0), 'M_Paint_Green')
    bar(a, f.p(-0.45, 0), f.p(0.45, 0), 0, 1.4, 0.1, None, True)
    # bicycle stands
    for x, y, turn, n in ((684, 257, -27, 5), (569, 430, 64, 3), (534, 228.5, -27, 7)):
        f = Frame(*loc((x, y)), turn)
        for k in range(n):
            u = (k - n / 2) * 0.8
            a.tube([(*f.p(u, -0.4), 0), (*f.p(u, -0.4), 0.7), (*f.p(u, -0.3), 0.8), (*f.p(u, 0.3), 0.8), (*f.p(u, 0.4), 0.7), (*f.p(u, 0.4), 0)], 0.024, GREY, seg=6)
    # the service point of the former camper area
    f = Frame(*loc((700, -20)), 64)
    flat(a, f.rect(-3, 3, -2, 2), P + 0.02, CONCRETE)
    bar(a, f.p(0, 1.6), f.p(0.5, 1.6), 0, 1.3, 0.4, 'M_Paint_Blue', True)
    # signs with the name of the park at the main ways in
    for x, y, turn in ((466, 372, -26), (690, 268, 64), (577, -300, 64), (880, -150, 64)):
        f = Frame(*loc((x, y)), turn)
        if path_gap(f.o) < 1.2:
            continue
        for s in (-0.8, 0.8):
            a.cyl(0.04, 2.0, (*f.p(s, 0), 1.0), GREEN, seg=8)
        bar(a, f.p(-0.95, 0), f.p(0.95, 0), 1.1, 1.95, 0.04, GREEN)
        text(a, 'Parco Cavalieri\ndi Vittorio Veneto', 0.14, (*f.p(0, -0.025), 1.52), (f.s, -f.c, 0), WHITE)
        bar(a, f.p(-0.95, 0), f.p(0.95, 0), 0, 1.95, 0.1, None, True)


def life():
    a = Church('SM_Armi_Play', 'Landmarks', 160000)
    for part in (playgrounds, bowls, gym, animals, monument, sculpture, small_things):
        part(a)
    # sign of the station, over its door
    return a


def basket():
    """The basketball court of corso Galileo Ferraris, repainted in 2021: green, with orange areas. Its own pivot."""
    r = STUDY_COURT
    p, q = r[3], r[0]  # the gate in the middle of a long side is the one of the path, to the west
    ta.C = (sum(v[0] for v in r) / 4, sum(v[1] for v in r) / 4)
    ta.A0 = math.atan2(q[1] - p[1], q[0] - p[0])
    ta.ALONG, ta.FRONT = (math.cos(ta.A0), math.sin(ta.A0)), (-math.sin(ta.A0), math.cos(ta.A0))
    m = [ta.xy(v) for v in r]
    x0, x1, y0, y1 = min(v[0] for v in m), max(v[0] for v in m), min(v[1] for v in m), max(v[1] for v in m)
    m = [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]
    ta.COURT = [(ta.C[0] + x * ta.ALONG[0] - y * ta.FRONT[0], ta.C[1] + x * ta.ALONG[1] - y * ta.FRONT[1]) for x, y in m]
    ta.CONCRETE = 'M_Hard_Court_Orange'
    a = Church('SM_Armi_Basket', 'Landmarks', 30000)
    ta.court(a)
    cs.flat(a, [(-14, -7.5), (14, -7.5), (14, 7.5), (-14, 7.5)], ta.COURT_Z + 0.0015, 'M_Hard_Court_Green')
    for s in (-1, 1):
        cs.flat(a, [(s * 14, -2.45), (s * 8.2, -2.45), (s * 8.2, 2.45), (s * 14, 2.45)], ta.COURT_Z + 0.0025, 'M_Hard_Court_Orange')
    return a


DODGEM = (288.0, 284.0)
STUDY_COURT = [(582.6, 420.3), (600.9, 429.0), (583.5, 465.5), (565.2, 456.8)]


# ---- trees and furniture ----

SPECIES = {  # kind of the study -> models, scale
    'platanus': (('SM_Tree_Platanus_A', 'SM_Tree_Platanus_B'), 0.8, 1.1), 'celtis': (('SM_Tree_Celtis_A', 'SM_Tree_Celtis_B'), 0.95, 1.2),
    'conifer': (('SM_Tree_Cedrus_A',), 0.6, 0.95), 'dome': (('SM_Tree_Platanus_B', 'SM_Tree_Aesculus_A'), 0.9, 1.1),
    'dark': (('SM_Tree_Aesculus_A', 'SM_Tree_Tilia_A'), 0.9, 1.1), 'salix': (('SM_Tree_Salix_A',), 0.6, 1.0), 'tilia': (('SM_Tree_Tilia_A', 'SM_Tree_Tilia_B'), 0.62, 0.78),
    'wood': (('SM_Tree_Tilia_A', 'SM_Tree_Celtis_A', 'SM_Tree_Acer_A', 'SM_Tree_Celtis_B', 'SM_Tree_Tilia_B'), 0.85, 1.15),
    'map': (('SM_Tree_Celtis_B', 'SM_Tree_Acer_A'), 0.6, 0.8),
}


def shapes(a):
    """[(corners, faces)] of the collision shapes. The objects are thrown away: left in the file, those of the export would get
    another name (`.001`) and Unreal would not see them as collision."""
    out = []
    for i, o in enumerate(a._objects(False)):
        if i:
            out.append(([v.co.copy() for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]))
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return out


def solids(models):
    """Outlines of the shapes one bumps into (from the collision, above the knee)."""
    out = []
    for a in models:
        for v, _f in shapes(a):
            v = [tuple(p) for p in v]
            if max(p[2] for p in v) > 0.5:
                xs, ys = [p[0] for p in v], [p[1] for p in v]
                out.append((v, min(xs), max(xs), min(ys), max(ys), min(p[2] for p in v)))
    return out


def props(models):
    rnd = random.Random(1974)
    out, taken, lost = {}, [], {}
    walls = [w for w in solids(models) if w[5] < 2.0]
    grid = {}
    for w in walls:
        for i in range(int(w[1] // 20) - 1, int(w[2] // 20) + 2):
            for j in range(int(w[3] // 20) - 1, int(w[4] // 20) + 2):
                grid.setdefault((i, j), []).append(w)
    from mathutils.geometry import convex_hull_2d
    hulls = {}

    def hit(p, room):
        for w in grid.get((int(p[0] // 20), int(p[1] // 20)), ()):
            if w[1] - room < p[0] < w[2] + room and w[3] - room < p[1] < w[4] + room:
                if id(w) not in hulls:
                    q = [Vector(v[:2]) for v in w[0]]
                    hulls[id(w)] = [tuple(q[i]) for i in convex_hull_2d(q)]
                h = hulls[id(w)]
                if len(h) > 2 and (inside(p, h) or edge_dist(p, h) < room):
                    return True
        return False
    courts = [ring(i) for i, (t, _p) in FEATURES.items() if t.get('leisure', t.get('disused:leisure')) in ('pitch', 'fitness_station') and len(_p) > 3]
    courts += [ring(i) for i in POOLS] + [[loc(p) for p in STUDY_COURT], POND]
    oval = ring('w1385612307')

    def put(name, p, turn, scale=1.0):
        e, s = world(*p)
        out.setdefault(name, []).append([round(e, 2), round(s, 2), round(turn % 360, 1), round(scale, 2)])
    maples = 0
    plaque = loc((580, 371))
    for e, s, r, kind in STUDY['trees']:
        p = loc((e, s))
        gap = 0.6 if kind in ('map', 'tilia') else 0.9
        for _ in range(40):  # off the paths
            push = [0.0, 0.0]
            for w, pts, _m in PATHS:
                for u, v in zip(pts, pts[1:]):
                    push = ta.away(p, u, v, w / 2 + gap, push)
            if push == [0.0, 0.0]:
                break
            p = (p[0] + push[0] * 0.5, p[1] + push[1] * 0.5)
        near = kind != 'salix' and any(inside(p, c) or edge_dist(p, c) < 0.7 for c in courts)
        shown = math.dist(p, loc((392, 34))) < 7 or math.dist(p, plaque) < 1.8  # room to look at the monument and the plaque
        if shown or path_gap(p) < gap - 0.15 or hit(p, 0.7) or near or edge_dist(p, oval) < 13 or (kind == 'salix' and inside(p, POND)) \
                or any(math.dist(p, q) < 2.2 for q in taken):
            lost[kind] = lost.get(kind, 0) + 1
            continue
        names, lo, hi = SPECIES[kind]
        if kind in ('map', 'wood') and math.dist(p, plaque) < 30 and maples < 29:
            maples += 1
            names, lo, hi = ('SM_Tree_Acer_Japan_A',), 0.85, 1.2
        elif kind == 'map' and min(edge_dist(p, ring(i)) for i in POOLS) < 9:
            names, lo, hi = SPECIES['tilia']
        elif kind == 'wood':  # clumps of one species
            names = (names[(int(p[0] // 45) * 7 + int(p[1] // 45) * 3) % len(names)],)
        elif kind == 'map':
            names = (names[0] if zone(p) == 'south' else names[1],)
        big = 0.88 + 0.045 * min(r, 5.5)
        put(rnd.choice(names), p, rnd.uniform(0, 360), rnd.uniform(lo, hi) * (big if kind not in ('map', 'tilia') else 1))
        taken.append(p)
    print('   trees left out:', lost, ' maples:', maples)
    # the belt of reeds at the water's edge, open in places
    n = 0
    for p, q in zip(POND, POND[1:] + POND[:1]):
        d = math.dist(p, q)
        for k in range(max(1, int(d / 1.3))):
            t = (k + 0.5) / max(1, int(d / 1.3))
            c = Vector((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            m = Vector((-(q[1] - p[1]), q[0] - p[0])).normalized()  # inwards
            n += 1
            if n % 17 in (3, 4, 5):
                continue
            for depth in (0.7, 1.7):
                if depth > 1 and rnd.random() < 0.45:
                    continue
                s = c + m * (depth + rnd.uniform(-0.2, 0.2))
                e = world(s.x, s.y)
                if inside((s.x, s.y), POND):
                    out.setdefault('SM_Reeds', []).append([round(e[0], 2), round(e[1], 2), round(rnd.uniform(0, 360), 1), round(rnd.uniform(0.75, 1.1), 2),
                                                           round(shore((s.x, s.y)), 2)])
    # lamps along the ways, bins by the benches of the map
    lamps = []
    for w, pts, m in PATHS:
        if m == ASPHALT and w < 3 or w < 2:
            continue
        run = 8.0
        for p, q in zip(pts, pts[1:]):
            d = math.dist(p, q)
            while run < d:
                nrm = (-(q[1] - p[1]) / d, (q[0] - p[0]) / d)
                c = (p[0] + (q[0] - p[0]) * run / d + nrm[0] * (w / 2 + 0.55), p[1] + (q[1] - p[1]) * run / d + nrm[1] * (w / 2 + 0.55))
                run += 26.0
                if path_gap(c) > 0.4 and not hit(c, 0.5) and all(math.dist(c, v) > 16 for v in lamps) and all(math.dist(c, v) > 1.2 for v in taken):
                    lamps.append(c)
                    put('SM_Lamp_Turin_B', c, math.degrees(math.atan2(nrm[1], -nrm[0])))
            run -= d
    benches = [loc(f['points'][0]) for f in STUDY['features'] if f['tags'].get('amenity') == 'bench']
    for k, b in enumerate(benches[::3]):
        for t in range(8):
            c = (b[0] + 1.7 * math.cos(t * 0.785), b[1] + 1.7 * math.sin(t * 0.785))
            if path_gap(c) > 0.3 and not hit(c, 0.4) and all(math.dist(c, v) > 1.0 for v in taken + lamps):
                put('SM_Bin_Street', c, t * 45)
                break
    # the hedge behind the monument
    f = Frame(*loc((392, 34)), 64)
    for k in range(4):
        put('SM_Hedge_Park', f.p(-2.7 + 1.8 * k, 5.2), -f.turn, 0.8)
    return out


def check(models, things):
    """Walks every path, and in and out of every building, through the UCX_ shapes and the trees."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for a in models:
        for v, f in shapes(a):
            n = len(verts)
            verts += v
            faces += [[n + k for k in c] for c in f]
    tree = BVHTree.FromPolygons(verts, faces)
    trunks = [loc(r) for k, rows in things.items() if 'Tree' in k for r in rows]
    ways = [('path {:.0f} {:.0f}'.format(*world(*pts[0])), pts) for _w, pts, _m in PATHS]
    for i, (_k, door) in models[2].doors.items():
        o = rect(i)[0].o
        d = Vector((door[0] - o[0], door[1] - o[1])).normalized()
        ways.append(('house ' + i, [(door[0] + d.x * 2, door[1] + d.y * 2), (door[0] - d.x * 0.9, door[1] - d.y * 0.9)]))
    bad = []
    for name, pts in ways:
        z = 0.05
        for p, q in zip(pts, pts[1:]):
            n = max(1, int(math.dist(p, q) / 0.3))
            u = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                hit = tree.ray_cast(at, Vector((0, 0, -1)), 1.6)[0]
                if hit is None and zone(at[:2]) and edge_dist(at[:2], ZONES[zone(at[:2])]) > 0.3:
                    bad.append((name, 'no floor', *(round(v) for v in world(*at[:2]))))
                    break
                z = hit.z if hit else 0.0
                block = [h for h in (0.5, 1.0, 1.7) for d in (Vector((-u.y, u.x, 0)), Vector((u.y, -u.x, 0)), u)
                         if tree.ray_cast(Vector((at.x, at.y, z + h)), d, 0.36)[0] is not None]
                if block or any(abs(at.x - t[0]) < 0.7 and math.dist(at[:2], t) < 0.7 for t in trunks):
                    bad.append((name, 'blocked', *(round(v, 1) for v in world(*at[:2]))))
                    break
    print('   {} ways, {} not open'.format(len(ways), len(bad)))
    for b in bad:
        print('     ', b)
    return bad


def placement(models, things):
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    for m in models:
        old['landmarks'][m.name] = dict(at=list(C), front=[0.0, 1.0])
    old['landmarks']['SM_Armi_Basket'] = dict(at=[round(v, 2) for v in ta.C], front=[round(v, 4) for v in ta.FRONT])

    def at(i):
        e, s = world(*middle(ring(i)))
        return [round(e, 1), round(s, 1)]
    old['landmarks']['SM_Armi_Sport'].update(hides='Piazza_Armi', replaces=[at(i) for i in [*HOUSES, ROUND, WATCH]] + [[655.0, 204.0]])
    old['landmarks']['SM_Armi_Pond']['opening'] = [[round(v, 2) for v in world(*p)] for p in POND]
    z = STUDY['zones']
    lights = [[*(round(v, 2) for v in world(x, y)), round(h, 2), cd, r] for x, y, h, cd, r in models[2].spots]
    # one outline round the three zones: north from its far corners, the sides, south
    around = [z['north'][i] for i in (0, 16, 15, 14, 13, 9, 6, 5, 4)] + z['south'][1:2] + z['south'][:1] + z['south'][-1:] + z['south'][7:9] + [z['south'][3]]
    old['props']['SM_Armi_Park'] = dict(instead=around, ownTrees=True, lights=lights, instances=things)
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye [east, south, up], lens
    'Above': ((560, 130, 0), (300, 700, 420), 30),
    'Pools': ((440, 270, 1), (408, 372, 4), 26),
    'Pond': ((366, 172, 0.5), (392, 206, 4), 24),
    'Play': ((562, 236, 1), (590, 262, 5), 26),
    'Rides': ((308, 278, 1.5), (336, 306, 6), 24),
    'Sport': ((610, 120, 0), (700, 250, 60), 26),
    'Monument': ((392, 34, 1), (397, 41, 1.7), 30),
    'Basket': ((583, 443, 0.5), (606, 474, 9), 26),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    models = [ground(), pond(), sport(), life()]
    court = basket()
    for m in models + [court]:
        print('  ', m.name, sum(len(f.verts) - 2 for f in m.bm.faces), 'triangles,', len(m.ucx), 'collision shapes')
    things = props(models)
    print('  ', {k: len(v) for k, v in things.items()})
    bad = check(models, things)
    if not args or 'none' in args:
        assert not bad, 'ways not open'
        for m in models + [court]:
            m.export()
        placement(models, things)
        nt.write_qa('A7_Piazza_Armi', models + [court])
    if 'none' in args:
        return
    for m in models:
        m.place()
    court.place((*loc(ta.C), 0))
    for o in bpy.context.scene.collection.objects:
        if 'Basket' in o.name:
            o.rotation_euler.z = -ta.A0
    if not args:
        nt.save('Piazza_Armi')
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, -30), ground=False)
    for name, (target, eye, lens) in VIEWS.items():
        if not args or name in args:
            nt.camera((*loc(target), target[2]), (*loc(eye), eye[2]), lens)
            nt.render(nt.ART / 'renders' / 'A7_Piazza_Armi_{}.jpg'.format(name), (1200, 800), 16)


if __name__ == '__main__':
    main()
