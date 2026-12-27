"""Parco Rignon: Villa Amoretti (public library), Arancera, Sala dei Centomila, Centro d'incontro, gates, paths (A7).

    blender --background --python art/tools/build_parco_rignon.py      (or plain Python with bpy)
    node tools/export_gltf.mjs                                           (afterwards: puts the generated park in a mesh to hide)
    python tools/street_scene.py --layout                                (puts its trees and hedges in the game)

Real data, OpenStreetMap through data/torino.json: the outline of the park (way 48135024), the paths and their paving, the
outlines of the villa, Arancera, Sala dei Centomila, Centro d'incontro, garage, kiosks and carousel, playground, dog area,
skating rink, the rows of limes along the avenue. Single trees, benches, bins and lamps of the map are already placed by
City/CityProps: this script adds only what the map does not have.
From the aerial photos (Regione Piemonte 2010, Geoportale Nazionale 2012; looked at, not copied): the wall between avenue
and villa and the hedge in front of it, the gravel square, the round bed in the court of the Arancera, the shape of the
roofs, the curved roof edge of the modern library, where the other big trees stand (2-3 m of error: crowns hide the trunks).
From the photos of Wikimedia Commons (list in art/refs/README.md): the front of the villa (three bodies, quoins, wine-red
shutters, three rows of windows over a basement, arched glass door between columns, balcony, double stairs with
balusters, raised roof of the hall), the wall with oval windows and its wrought-iron gate, the gate of corso Orbassano
200, eight arched bays and two pavilions of the Arancera, the porch of the Centro d'incontro, railings on stone piers, the
glass passage to the modern library. From "Atti e Rassegna Tecnica" (Torino, April 1980): the avenue has four rows of
limes (the map has three: the fourth is placed by symmetry), the hall is 12.75 x 11.95 m.
Invented details: heights, measured on the photos against the width of the outline (the map says 9 m for the villa, the
photos about 13); which shutters are closed; the back of the villa; walls and windows of the library, of the Sala dei
Centomila, the garage and the kiosks; the play equipment, carousel horses and dog fence; plain walls towards the
neighbours; the patterns of the ironwork; the width of the paths. The copper beeches of the photos are drawn with the
plane tree, whose leaves are green: the project has no purple foliage. The buildings are hollow: what is inside is in
rignon_inside.py, with its own sources.

Frame: x along the front of the villa (towards the Arancera), y away from corso Orbassano, z = 0 the street; pivot in the
middle of the villa's front. All the models of the park share pivot and direction.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from build_san_marino_11 import Side, face, hip, rail, span, text  # noqa: E402
from build_santuario import Church, arc  # noqa: E402
from build_tina_anselmi import away, edge_dist, inside, playground, seg_dist  # noqa: E402
from nt_art import Vector  # noqa: E402

MAP = json.loads((nt.ROOT / 'data' / 'torino.json').read_text(encoding='utf-8'))['L']
GAME = json.loads((nt.ROOT / 'unreal' / 'import' / 'santa_rita_data.json').read_text(encoding='utf-8'))
O = GAME['coordinates']['originMapMetres']
RIGNON = MAP['rignon']
C = (702.75, 1505.25)  # pivot, in the metres of data/torino.json
FRONT = (0.838, 0.5457)
ALONG = (FRONT[1], -FRONT[0])

CREAM, WHITE, YELLOW, PALE = 'M_Plaster_Cream', 'M_Plaster_White', 'M_Plaster_Yellow', 'M_Stone_Light'
WINE, GLASS, FRAME, GREY = 'M_Paint_Maroon', 'M_Glass_Dark', 'M_Paint_White', 'M_Metal_Grey'
IRON, GREEN, STONE, TILES = 'M_Metal_Black', 'M_Metal_DarkGreen', 'M_Stone_Ashlar', 'M_RoofTiles_Coppi'
FLAT, CONCRETE, WOOD = 'M_Roof_Flat', 'M_Concrete_Stadium', 'M_Wood_Bench'
GRASS, GRAVEL, ASPHALT, EARTH = 'M_Grass_Park', 'M_Gravel_Park', 'M_Asphalt_Sidewalk', 'M_Ground_Planes'
GROUND, PATH_Z = 0.09, 0.105  # above the avenue that the exporter draws here as a road (0.08)


def loc(p):
    """data/torino.json metres -> the model's x, y."""
    d = (p[0] - C[0], p[1] - C[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


def world(x, y):
    """The model's x, y -> [east, south] of the game."""
    return C[0] - O[0] + ALONG[0] * x - FRONT[0] * y, C[1] - O[1] + ALONG[1] * x - FRONT[1] * y


def air(px, py):
    """A point read on the aerial photo (4 pixels per metre from 550, 1350)."""
    return loc((550 + px / 4, 1350 + py / 4))


PARK = [loc(p) for p in RIGNON['outer']]
HOUSES = {b['id']: [loc(p) for p in b['outer']] for b in RIGNON['buildings']}
VILLA = [loc(p) for p in MAP['villaAmoretti']['outer']]
CENTOMILA, INCONTRO = HOUSES['w182810271'], HOUSES['w182810270']
PATHS = []  # width, points, material
for _p in RIGNON['paths']:
    _t = _p['tags']
    if _t['highway'] == 'steps' or (_t.get('surface') == 'concrete' and len(_p['pts']) == 2):
        continue  # the stairs of the villa and what leads to them
    _wide = _t['highway'] == 'pedestrian'
    PATHS.append((7.0 if _wide else 2.8, [loc(q) for q in _p['pts']],
                  ASPHALT if _wide and loc(_p['pts'][0])[1] < -48 else GRAVEL if _wide else 'M_Paving_Blocks' if _t.get('surface') == 'paving_stones' else GRAVEL))
    _q = PATHS[-1][1]
    if _t.get('surface') == 'concrete':  # round the library: the map has it on the walls, here it runs 2 m from them
        _q[:] = [(x + math.copysign(2.0, x), y + math.copysign(2.0, y - 53.5)) for x, y in _q]
    elif _t.get('surface') == 'paving_stones' and abs(_q[0][1] + 50.6) < 0.5:  # beside the wall of the court: outside it
        _q[:] = [(_q[0][0], -52.0), (-55.5, -51.2)] + _q[1:]
WALL_Y, GATE = -49.0, (-0.4, 3.3)  # the wall of the villa's court; middle and half width of its gate
MAIN = (-1.1, -174.7)  # gate of corso Orbassano 200
SQUARE = [(-30, -0.8), (-27, -38), (-9, WALL_Y), (8.5, WALL_Y), (9.5, -36), (16, -24), (18, -8), (18, 0.5), (18, 8.6), (-30, 8.6)]
FENCES = [  # kind, points
    ('rail', [(21.4, -184.5), (-1.1, -174.7), (-21.6, -167.1)]),
    ('rail', [(-26.8, -164.5), (-76.9, -143.5), (-75.4, -42.2), (-71.9, 27.5), (-68.5, 122.2), (65.0, 170.9)]),
    ('wall', [(65.0, 170.9), (69.0, 27.3), (69.9, 3.2)]),
    ('wall', [(73.9, -33.3), (74.7, -48.3), (80.9, -155.9), (81.4, -163.9)])]
# holes in the fences: where a path crosses them, and the main gate (point, half width)
GATES = [(MAIN, 4.6), (loc((640.5, 1550.5)), 2.0), (loc((736.0, 1443.5)), 1.9)]


# ---------------------------------------------------------------- shapes

def flat(a, ring, z, mat):
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1]))
    a.quad([(*p, z) for p in (ring if area > 0 else ring[::-1])], mat)


def disc(o, r, n=24, a0=0.0, a1=2 * math.pi):
    return [(o[0] + r * math.cos(a0 + (a1 - a0) * i / n), o[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n)]


def upright(a, p, q, z0, z1, thick, mat=None, solid=True):
    """Wall standing on the line p-q; without a material it only stops people and cars."""
    d = math.dist(p, q)
    if d < 0.02:
        return
    if mat:
        a.box((d, thick, z1 - z0), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2), mat,
              rot=(0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    if solid:
        n = (-(q[1] - p[1]) / d * thick / 2, (q[0] - p[0]) / d * thick / 2)
        a.collide_hull([(e[0] + s * n[0], e[1] + s * n[1], z) for e in (p, q) for s in (1, -1) for z in (z0, z1)])


def scroll(a, c, r, mat=IRON, turn=1, plane=(1, 0), thick=0.014, start=0.0, laps=1.4):
    """Wrought-iron spiral in the upright plane that contains the direction `plane`."""
    n = 14
    pts = []
    for i in range(n + 1):
        k = r * (1 - 0.8 * i / n)
        t = start + turn * laps * 2 * math.pi * i / n
        pts.append((c[0] + plane[0] * k * math.cos(t), c[1] + plane[1] * k * math.cos(t), c[2] + k * math.sin(t)))
    a.tube(pts, thick, mat, seg=4)


def balustrade(a, p, q, mat=PALE, high=0.95):
    """Turned balusters between two points of the floor (it can climb)."""
    d = math.dist(p[:2], q[:2])
    n = max(1, round(d / 0.27))
    for i in range(n):
        t = (i + 0.5) / n
        at = tuple(p[k] + (q[k] - p[k]) * t for k in range(3))
        a.lathe([(0.075, 0.12), (0.045, 0.2), (0.085, 0.38), (0.04, 0.62), (0.07, high - 0.14)], at, mat, seg=6)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    s = (-u[1], u[0])
    for lo, hi, w in ((0, 0.13, 0.13), (high - 0.15, high, 0.13)):
        c = [(e[0] + s[0] * k * w, e[1] + s[1] * k * w, e[2] + z) for e in (p, q) for z in (lo, hi) for k in (-1, 1)]
        for f in ((0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6)):
            pts = [c[i] for i in f]
            mid = Vector([sum(v[k] for v in pts) / 4 - (p[k] + q[k]) / 2 for k in range(3)]) - Vector((0, 0, (lo + hi) / 2))
            face(a, pts, mid, mat)
    a.collide_hull([(e[0] + s[0] * k * 0.12, e[1] + s[1] * k * 0.12, e[2] + z) for e in (p, q) for z in (0, high) for k in (-1, 1)])


def shutter(a, side, u0, u1, z0, z1):
    """Closed or folded leaf with slats, 5 cm in front of the wall."""
    side.box(a, (u0, u1), (z0, z1), (0.01, 0.045), WINE)
    n = max(3, int((z1 - z0) / 0.24))
    for i in range(n):
        z = z0 + 0.06 + (z1 - z0 - 0.12) * i / n
        side.box(a, (u0 + 0.06, u1 - 0.06), (z, z + 0.1), (0.045, 0.062), WINE)


def window(a, side, c, w, z0, z1, state, wall=CREAM, arched=False, shutters=True):
    """state: closed or open shutters. The hole is 18 cm deep."""
    u0, u1, s = c - w / 2, c + w / 2, 0.18
    if arched:  # the pale frame of the tall windows, a flat arch over them
        t = 0.2
        for b in ((u0 - t, u0, z0, z1), (u1, u1 + t, z0, z1)):
            side.box(a, b[:2], b[2:], (0, 0.03), WHITE)
        side.box(a, (u0 - t, u1 + t), (z1, z1 + 0.2), (0, 0.03), WHITE)
        side.box(a, (u0 + 0.05, u1 - 0.05), (z1 + 0.2, z1 + 0.32), (0, 0.03), WHITE)
    side.box(a, (u0 - 0.12, u1 + 0.12), (z0 - 0.1, z0), (-0.02, 0.1), PALE)
    if state == 'closed' and shutters:
        shutter(a, side, u0, c - 0.01, z0, z1)
        shutter(a, side, c + 0.01, u1, z0, z1)
        return
    for u, n in ((u0, 1), (u1, -1)):
        out = (n, 0, 0) if side.axis == 'x' else (0, n, 0)
        face(a, [side.p(u, z0, 0), side.p(u, z1, 0), side.p(u, z1, -s), side.p(u, z0, -s)], out, wall)
    face(a, [side.p(u0, z1, 0), side.p(u1, z1, 0), side.p(u1, z1, -s), side.p(u0, z1, -s)], (0, 0, -1), wall)
    face(a, [side.p(u0, z0, -s), side.p(u1, z0, -s), side.p(u1, z1, -s), side.p(u0, z1, -s)], side.normal, GLASS)
    t = 0.07
    bars = [(u0, u0 + t, z0, z1), (u1 - t, u1, z0, z1), (u0, u1, z1 - t, z1), (u0, u1, z0, z0 + t), (c - 0.04, c + 0.04, z0, z1)]
    bars += [(u0, u1, z0 + (z1 - z0) * k, z0 + (z1 - z0) * k + 0.04) for k in ((0.33, 0.66) if z1 - z0 > 2 else (0.5,))]
    for b in bars:
        side.box(a, b[:2], b[2:], (-s, -s + 0.05), FRAME)
    if shutters:
        shutter(a, side, u0 - w / 2 - 0.02, u0 - 0.02, z0, z1)
        shutter(a, side, u1 + 0.02, u1 + w / 2 + 0.02, z0, z1)


def dress(a, side, u0, u1, z0, z1, windows, wall=CREAM):
    """Wall with its windows: (centre, width, bottom, top, state, arched)."""
    side.wall(a, u0, u1, z0, z1, [(c - w / 2, c + w / 2, b, t) for c, w, b, t, state, _f in windows if state != 'closed'], wall)
    for c, w, b, t, state, arched in windows:
        if state == 'hole':
            continue
        window(a, side, c, w, b, t, state, wall, arched)


def quoins(a, x, y, sx, sy, z0, z1, wide=0.95):
    """Pale corner blocks with grooves; sx, sy: the outward directions of the corner."""
    n = round((z1 - z0) / 0.5)
    for i in range(n):
        lo, hi = z0 + (z1 - z0) * i / n + 0.03, z0 + (z1 - z0) * (i + 1) / n
        xs, ys = sorted((x + sx * 0.06, x - sx * wide)), sorted((y + sy * 0.06, y - sy * wide))
        span(a, (xs[0], xs[1]), sorted((y + sy * 0.06, y - sy * 0.05)), (lo, hi), WHITE)
        span(a, sorted((x + sx * 0.06, x - sx * 0.05)), sorted((y - sy * 0.05, y - sy * wide)), (lo, hi), WHITE)


def quad_roof(a, c, z, h, mat=TILES, over=0.45):
    """Hipped roof on any four corners."""
    m = (sum(p[0] for p in c) / 4, sum(p[1] for p in c) / 4)
    c = [(p[0] + (p[0] - m[0]) / math.dist(p, m) * over, p[1] + (p[1] - m[1]) / math.dist(p, m) * over) for p in c]
    if math.dist(c[0], c[1]) + math.dist(c[2], c[3]) < math.dist(c[1], c[2]) + math.dist(c[3], c[0]):
        c = c[1:] + c[:1]  # the long sides first

    def mid(p, q):
        return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    e0, e1 = mid(c[3], c[0]), mid(c[1], c[2])
    length, w = math.dist(e0, e1), (math.dist(c[1], c[2]) + math.dist(c[3], c[0])) / 2
    k = min(0.49, w / 2 / length)
    r0, r1 = [(e0[0] + (e1[0] - e0[0]) * t, e0[1] + (e1[1] - e0[1]) * t, z + h) for t in (k, 1 - k)]
    for s in ([(*c[0], z), (*c[1], z), r1, r0], [(*c[2], z), (*c[3], z), r0, r1], [(*c[1], z), (*c[2], z), r1], [(*c[3], z), (*c[0], z), r0]):
        face(a, s, (0, 0, 1), mat)
    b = [(*p, z - 0.01) for p in c]
    face(a, b, (0, 0, -1), WOOD)
    for p, q in zip(c, c[1:] + c[:1]):
        upright(a, p, q, z - 0.16, z + 0.02, 0.06, PALE, solid=False)


# ---------------------------------------------------------------- Villa Amoretti

FLOOR, BAND1, BAND2, EAVES = 2.2, 6.75, 9.55, 13.1
WC, WM, WE = 7.6, 15.8, 26.0       # half widths: middle body, the bodies beside it, the ends
YM, YE, YB = 1.95, 8.55, 19.8      # their fronts, the back
BACK_DOOR = (5.65, 1.1)  # from the villa to the glass passage: middle, width
TALL, LOW, TOP = (2.75, 5.95), (7.35, 8.65), (10.25, 11.85)


def column(rnd, c, w=1.15, arched=True, open_=0.45, top=TOP):
    """The three windows over each other."""
    return [(c, w, *TALL, 'open' if rnd.random() < open_ * 0.8 else 'closed', arched), (c, w, *LOW, 'open' if rnd.random() < open_ * 0.6 else 'closed', False),
            (c, w, *top, 'open' if rnd.random() < open_ else 'closed', False)]


def villa_walls(a):
    rnd = random.Random(1735)
    front = Side('x', 0.0, -1)
    high = (9.95, 12.2)
    ws = [w for c in (-5.2, 5.2) for w in column(rnd, c, 1.25, open_=0.1, top=high)] + [(0.0, 1.2, high[0], high[1], 'closed', False)]
    front.wall(a, -WC, WC, FLOOR - 0.6, EAVES, [(-3.2, 3.2, FLOOR, 9.4)] + [(w[0] - w[1] / 2, w[0] + w[1] / 2, w[2], w[3]) for w in ws if w[4] != 'closed'], CREAM)
    for c, w, b, t, state, arched in ws:
        window(a, front, c, w, b, t, state, arched=arched)
    parts = [(front, -WC, WC, None)]
    for s in (-1, 1):
        def both(u0, u1, s=s):
            return sorted((s * u0, s * u1))
        side = Side('y', s * WC, s)
        side.wall(a, 0, YM, FLOOR - 0.6, EAVES, [], CREAM)
        parts.append((side, 0, YM, None))
        side = Side('x', YM, -1)
        dress(a, side, *both(WC, WM), FLOOR - 0.6, EAVES, [w for c in (10.2, 13.5) for w in column(rnd, s * c)])
        parts.append((side, *both(WC, WM), (10.2 * s, 13.5 * s)))
        side = Side('y', s * WM, s)
        dress(a, side, YM, YE, FLOOR - 0.6, EAVES, [w for c in (3.9, 6.6) for w in column(rnd, c, 1.05)])
        parts.append((side, YM, YE, (3.9, 6.6)))
        side = Side('x', YE, -1)
        dress(a, side, *both(WM, WE), FLOOR - 0.6, EAVES, [w for c in (18.0, 21.0, 23.9) for w in column(rnd, s * c)])
        parts.append((side, *both(WM, WE), (18.0 * s, 21.0 * s, 23.9 * s)))
        side = Side('y', s * WE, s)
        ends = [(11.6, 1.15, *TALL, 'closed', True), (11.6, 1.15, *TOP, 'closed', False), (16.2, 1.15, *TOP, 'open', False)]
        if s < 0:
            ends.append((16.2, 1.15, *TALL, 'closed', True))
        dress(a, side, YE, YB, FLOOR - 0.6, EAVES, ends)
        parts.append((side, YE, YB, (11.6,)))
    back = Side('x', YB, 1)
    dress(a, back, -WE, WE, FLOOR - 0.6, EAVES,
          [w for c in (-23.5, -20.5, -17.5, -14, -11.4, 11.4, 14, 17.5, 20.5, 23.5) for w in column(rnd, c)]
          + [w for c in (-8, -4.6, -1.5, 1.5, 4.6, 8) for w in column(rnd, c)[1:]] + [(*BACK_DOOR, FLOOR - 0.6, 2.35, 'hole', False)])
    parts.append((back, -WE, WE, (-20.5, -14, 14, 20.5)))
    # basement, string courses, cornice
    for side, u0, u1, cellars in parts:
        cut = (BACK_DOOR[0] - BACK_DOOR[1] / 2, BACK_DOOR[0] + BACK_DOOR[1] / 2)
        for b0, b1 in ((u0, cut[0]), (cut[1], u1)) if side is back else ((u0, u1),):
            side.box(a, (b0, b1), (0, FLOOR - 0.6), (-0.3, 0.07), 'M_Plaster_Grey')
            side.box(a, (b0, b1), (FLOOR - 0.6, FLOOR - 0.45), (-0.05, 0.12), PALE)
        for z in (BAND1, BAND2):
            side.box(a, (u0, u1), (z, z + 0.16), (-0.05, 0.05), WHITE)
        for lo, hi, d in ((EAVES - 0.75, EAVES - 0.62, 0.06), (EAVES - 0.45, EAVES - 0.2, 0.16), (EAVES - 0.2, EAVES, 0.34)):
            e = 0.002 if side.axis == 'y' else 0.0  # they cross at the corners
            side.box(a, (u0 - d, u1 + d), (lo + e, hi - e), (-0.05, d - e), WHITE)
        for c in cellars or ():
            side.box(a, (c - 0.62, c + 0.62), (0.35, 1.35), (0.03, 0.1), PALE)
            side.box(a, (c - 0.45, c + 0.45), (0.5, 1.2), (0.05, 0.11), GLASS)
            for k in range(5):
                side.box(a, (c - 0.37 + 0.18 * k, c - 0.35 + 0.18 * k), (0.5, 1.2), (0.11, 0.13), IRON)
    for s in (-1, 1):
        for x, y, sy in ((WC, 0, -1), (WM, YM, -1), (WE, YE, -1), (WE, YB, 1)):
            quoins(a, s * x, y, s, sy, 0.05, EAVES - 0.78)
        x = s * (WC - 0.02)
        a.cyl(0.05, EAVES - 0.4, (x + s * 0.14, YM - 0.12, EAVES / 2), IRON, seg=6)
        a.cyl(0.05, EAVES - 0.4, (s * (WM + 0.12), YE - 0.12, EAVES / 2), IRON, seg=6)


def villa_roofs(a):
    hip(a, -WE, WE, YE, YB, EAVES, 2.0)
    hip(a, -WM, WM, YM, YB, EAVES, 2.6)
    hip(a, -WC, WC, 0, 9.0, EAVES + 0.02, 1.9)
    x, y0, y1, z = 6.7, 5.0, 17.4, 16.1  # the hall, two storeys high, comes out of the roof
    for side, u0, u1 in ((Side('x', y0, -1), -x, x), (Side('x', y1, 1), -x, x), (Side('y', -x, -1), y0, y1), (Side('y', x, 1), y0, y1)):
        side.wall(a, u0, u1, EAVES, z, [], CREAM)
        side.box(a, (u0, u1), (z - 0.4, z), (-0.05, 0.22), WHITE)
    for sx in (-1, 1):
        for y, sy in ((y0, -1), (y1, 1)):
            quoins(a, sx * x, y, sx, sy, EAVES + 0.6, z - 0.4, 0.8)
        window(a, Side('y', sx * x, sx), 7.4, 0.9, z - 1.05, z - 0.45, 'closed')
    hip(a, -x, x, y0, y1, z, 1.7)
    for cx, cy, h in ((-20, 15.5, 15.6), (22.5, 12.0, 15.4), (13.0, 8.0, 15.9), (-13.0, 8.0, 15.9), (10.5, 13.5, 16.6), (-17.5, 12, 15.6)):
        a.box((0.95, 0.65, 1.7), (cx, cy, h - 0.85), 'M_Brick_Turin')
        a.box((1.15, 0.85, 0.1), (cx, cy, h), CONCRETE)
        a.box((0.7, 0.45, 0.25), (cx, cy, h + 0.17), IRON)


def villa_door(a):
    """Arched glass door between two lower lights, on columns; the balcony over it."""
    r, spring = 1.6, 7.35
    outline = [(-3.2, FLOOR), (-3.0, FLOOR), (-3.0, 7.05), (-2.25, 7.05), (-2.25, FLOOR), (-r, FLOOR)]
    outline += list(reversed(arc(0, r, spring, 14)))
    outline += [(r, FLOOR), (2.25, FLOOR), (2.25, 7.05), (3.0, 7.05), (3.0, FLOOR), (3.2, FLOOR), (3.2, 9.4), (-3.2, 9.4)]
    a.prism(outline, 0.3, CREAM, axis='y', at=(0, 0.15, 0))
    for u0, u1, z in ((-3.2, -1.0, FLOOR), (1.0, 3.2, FLOOR), (-1.0, 1.0, 4.6)):
        face(a, [(u0, 0.42, z), (u1, 0.42, z), (u1, 0.42, 9.4), (u0, 0.42, 9.4)], (0, -1, 0), GLASS)
    for x in (-1.92, 1.92, -3.2, 3.2):
        a.lathe([(0.25, FLOOR), (0.25, FLOOR + 0.2), (0.2, FLOOR + 0.28), (0.165, 6.7), (0.24, 6.85), (0.26, 7.05)], (x, -0.14, 0), PALE, seg=14)
        a.box((0.62, 0.5, 0.3), (x, -0.08, 7.2), PALE)
    inner, outer = arc(0, r, spring, 14), arc(0, r + 0.32, spring, 14)
    for i in range(14):
        a.prism([outer[i], outer[i + 1], inner[i + 1], inner[i]], 0.14, PALE, axis='y', at=(0, -0.05, 0))
    a.prism([(-0.22, 8.85), (0.22, 8.85), (0.34, 9.5), (-0.34, 9.5)], 0.3, PALE, axis='y', at=(0, -0.12, 0))
    for x in (-1.0, -0.33, 0.33, 1.0):
        z = 4.6 if abs(x) < 0.5 else FLOOR  # the door is open
        a.box((0.05, 0.05, spring + 1.15 - z), (x, 0.36, (z + spring + 1.15) / 2), GREY)
    for z in (4.6, 5.9, spring):
        a.box((2 * r, 0.05, 0.06), (0, 0.36, z), GREY)
    a.box((2.4, 0.85, 0.16), (0, -0.4, 9.62), PALE, bevel=0.03)
    rail(a, (-1.15, -0.78), (1.15, -0.78), 9.7, 10.65, IRON, 0.12, bar=0.012)
    for x in (-1.15, 1.15):
        rail(a, (x, -0.78), (x, 0.0), 9.7, 10.65, IRON, 0.12, bar=0.012)
        for z in (9.95, 10.35):
            scroll(a, (x * 0.5, -0.8, z), 0.17, plane=(1, 0), turn=1 if x > 0 else -1)
    for s in (-1, 1):  # wall lanterns
        x = s * (WC - 1.2)
        a.tube([(x, 0, 6.2), (x, -0.35, 6.5), (x, -0.62, 6.4), (x, -0.62, 6.15)], 0.018, IRON, seg=6)
        scroll(a, (x, -0.28, 6.15), 0.18, plane=(0, 1))
        a.cyl(0.11, 0.38, (x, -0.62, 5.88), 'M_Light_White', seg=6, r2=0.17)
        a.cyl(0.2, 0.14, (x, -0.62, 6.14), IRON, seg=6, r2=0.03)


STAIR = dict(terrace=2.7, deep=2.9, land=6.0, wide=2.3, mid=1.05)


def villa_stairs(a):
    """From the terrace a flight goes down on each side along the front, then turns towards the square."""
    t, deep, land, wide, mid = (STAIR[k] for k in ('terrace', 'deep', 'land', 'wide', 'mid'))
    y0 = -deep
    span(a, (-t, t), (y0, 0), (0, FLOOR), CREAM, solid=True)
    span(a, (-t - 0.05, t + 0.05), (y0 - 0.1, 0), (FLOOR - 0.14, FLOOR), PALE)
    a.prism([(-1.0, 0.1)] + list(reversed(arc(0, 1.0, 0.8, 8))) + [(1.0, 0.1)], 0.05, IRON, axis='y', at=(0, y0 - 0.01, 0))
    for s in (-1, 1):
        n = 8
        for i in range(n):
            x = sorted((s * (t + (land - t) * i / n), s * (t + (land - t) * (i + 1) / n)))
            span(a, x, (y0, 0), (0, FLOOR - (FLOOR - mid) * (i + 1) / n), PALE)
        a.collide_hull([(x, y, z) for y in (y0, 0) for x, z in ((s * t, FLOOR), (s * land, mid), (s * t, 0), (s * land, 0))])
        x = sorted((s * land, s * (land + wide)))
        span(a, x, (y0, 0), (0, mid), PALE, solid=True)
        m, y1 = 6, y0 - 1.95
        for i in range(m):
            span(a, x, (y1 + 1.95 * i / m, y1 + 1.95 * (i + 1) / m), (0, mid * (i + 1) / m), PALE)
        a.collide_hull([(u, y, z) for u in x for y, z in ((y1, 0.02), (y0, mid), (y1, -0.1), (y0, -0.1))])
        balustrade(a, (s * t, y0 + 0.12, FLOOR), (s * land, y0 + 0.12, mid))
        for u in x:
            balustrade(a, (u, y1 + 0.1, 0.08), (u, y0, mid))
        balustrade(a, (x[1] if s > 0 else x[0], y0, mid), (x[1] if s > 0 else x[0], -0.1, mid))
        for u, y, z in ((s * t, y0 + 0.12, FLOOR), (s * land, y0 + 0.12, mid), (x[0], y1, 0.05), (x[1], y1, 0.05), (x[1] if s > 0 else x[0], y0 + 0.12, mid)):
            a.box((0.32, 0.32, 1.1), (u, y, z + 0.55), PALE, bevel=0.03)
            a.box((0.42, 0.42, 0.1), (u, y, z + 1.12), PALE, bevel=0.03)
    balustrade(a, (-t, y0 + 0.12, FLOOR), (t, y0 + 0.12, FLOOR))
    # iron stair at the end towards the Arancera
    side = Side('y', WE, 1)
    y0, y1 = 16.0, 11.6
    side.box(a, (16.4, 17.6), (FLOOR, 5.3), (0.0, 0.05), WINE)
    side.box(a, (16.2, 17.8), (5.3, 5.5), (0.0, 0.08), WHITE)
    span(a, (WE, WE + 1.6), (y0, 19.2), (0, FLOOR), 'M_Plaster_Grey', solid=True)
    n = 12
    for i in range(n):
        span(a, (WE, WE + 1.4), (y0 - (y0 - y1) * (i + 1) / n, y0 - (y0 - y1) * i / n), (0, FLOOR * (1 - (i + 1) / n) + 0.02), PALE)
    a.collide_hull([(x, y, z) for x in (WE, WE + 1.4) for y, z in ((y0, FLOOR), (y0, 0), (y1, 0.02), (y1, -0.1))])
    for k in range(12):
        t_ = k / 11
        a.cyl(0.012, 0.95, (WE + 1.35, y0 + (y1 - y0) * t_, FLOOR * (1 - t_) + 0.5), IRON, seg=4, cap=False)
    a.tube([(WE + 1.35, y1, 0.98), (WE + 1.35, y0, FLOOR + 0.98), (WE + 1.55, 19.2, FLOOR + 0.98), (WE, 19.2, FLOOR + 0.98)], 0.025, IRON, seg=6)


COURT = (-4.0, 1.6, 22.6, 27.8)  # the little court inside the glass passage
LINK = (-3.03, 2.23)  # opening from the white body to the reading room


def library(a):
    """The modern part behind the villa: glass passage, low white body with louvres on it, reading room."""
    # passage
    x0, x1, y0, y1, h = -10.0, 9.6, YB, 30.0, 3.7
    u0, u1, v0, v1 = COURT
    for r in ((x0, x1, y0, v0), (x0, x1, v1, y1), (x0, u0, v0, v1), (u1, x1, v0, v1)):
        span(a, r[:2], r[2:], (h - 0.12, h), FLAT)
    for x, o in ((x0, -1), (x1, 1)):
        side = Side('y', x, o)
        side.box(a, (y0, y1), (0, 0.45), (-0.15, 0.03), CONCRETE)
        face(a, [side.p(y0, 0.45), side.p(y1, 0.45), side.p(y1, h), side.p(y0, h)], side.normal, GLASS)
        side.box(a, (y0, y1), (h - 0.18, h + 0.12), (-0.1, 0.08), GREY)
        for i in range(8):
            u = y0 + (y1 - y0) * i / 7
            side.box(a, (u - 0.04, u + 0.04), (0.45, h), (-0.05, 0.06), GREY)
        side.box(a, (y1 - 1.45, y1), (2.35, 2.43), (0, 0.06), GREY)
    for x in (x0, x1):
        a.collide((0.2, y1 - y0, h), (x, (y0 + y1) / 2, h / 2))
    # white body: a shell, open in the middle towards the passage and the reading room
    x0, x1, y0, y1, h = -10.6, 9.8, 30.0, 42.0, 3.9
    span(a, (x0, x1), (y0, y1), (h - 0.25, h), WHITE)
    for x in (x0, x1 - 0.25):
        span(a, (x, x + 0.25), (y0, y1), (0, h - 0.25), WHITE, solid=True)
    for y in (y0, y1 - 0.25):
        for u in ((x0 + 0.25, LINK[0]), (LINK[1], x1 - 0.25)):
            span(a, u, (y, y + 0.25), (0, h - 0.25), WHITE, solid=True)
        span(a, LINK, (y, y + 0.25), (2.7, h - 0.25), WHITE)
    for x, o in ((x0, -1), (x1, 1)):
        side = Side('y', x, o)
        for c in (32.0, 34.0, 37.0, 39.0):
            side.box(a, (c - 0.4, c + 0.4), (1.5, 2.9), (0.0, 0.02), GLASS)
            side.box(a, (c - 0.46, c + 0.46), (1.42, 1.5), (0.0, 0.06), GREY)
    for side, u0, u1 in ((Side('x', y0 + 1.5, -1), x0 + 1, x1 - 1), (Side('y', x0 + 1, -1), y0 + 1.5, y1), (Side('y', x1 - 1, 1), y0 + 1.5, y1)):
        for k in range(9):
            side.box(a, (u0, u1), (h + 0.1 + 0.22 * k, h + 0.24 + 0.22 * k), (-0.06, 0.0), GREY)
        m = max(1, round((u1 - u0) / 3))
        for i in range(m + 1):
            u = u0 + (u1 - u0) * i / m
            side.box(a, (u - 0.05, u + 0.05), (h, h + 2.1), (-0.08, 0.04), GREY)
    # reading room: glass between white bands; the edge of the roof towards the villa is an arc
    x0, x1, y1, h = -16.2, 15.4, 65.0, 5.6
    bow = [(x0 + (x1 - x0) * i / 12, 42.0 + 2.6 * math.sin(math.pi * i / 12)) for i in range(13)]
    ring = bow + [(x1, y1), (x0, y1)]
    a.prism(ring, 0.55, WHITE, axis='z', at=(0, 0, h - 0.27))
    a.quad([(p[0] * 0.985, 53.5 + (p[1] - 53.5) * 0.975, h + 0.012) for p in ring], FLAT)
    edges = list(zip(ring, ring[1:] + ring[:1]))
    for p, q in edges:
        d = math.dist(p, q)
        if d < 0.5:
            continue
        if p in bow and q in bow and LINK[0] - 0.1 < min(p[0], q[0]) and max(p[0], q[0]) < LINK[1] + 0.1:  # the way in
            upright(a, p, q, 2.7, h - 0.5, 0.05, GLASS, solid=False)
            continue
        upright(a, p, q, 0, h, 0.2)
        upright(a, p, q, 0, 1.15, 0.22, WHITE, solid=False)
        upright(a, p, q, 1.15, h - 0.5, 0.05, GLASS, solid=False)
        m = max(1, round(d / 2.6))
        for i in range(m + 1):
            a.cyl(0.13 if i % 2 == 0 else 0.05, h - 0.5, (p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m, (h - 0.5) / 2), GREY, seg=8, cap=False)
        upright(a, p, q, 3.35, 3.42, 0.09, GREY, solid=False)
    y = 42 + 2.6 * math.sin(math.pi * 5 / 12)  # the short link between the two
    span(a, (LINK[0], LINK[1]), (42, 44.6), (2.95, 3.15), WHITE)
    for x in LINK:
        span(a, (x - 0.06, x + 0.06), (42, y), (0.0, 2.95), GLASS, solid=True)


def villa():
    a = Church('SM_Villa_Amoretti', 'Landmarks', 150000)
    for part in (villa_walls, villa_roofs, villa_door, villa_stairs, library):
        part(a)
    w, h = 0.35, EAVES
    for s in (-1, 1):
        def hard(x, y, z0=0.0, z1=h, s=s):
            x = sorted((s * x[0], s * x[1]))
            a.collide((x[1] - x[0], y[1] - y[0], z1 - z0), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z0 + z1) / 2))
        hard((1.0, WC), (0, w + 0.1))
        hard((WC - w, WC), (0, YM + w))
        hard((WC - w, WM), (YM, YM + w))
        hard((WM - w, WM), (YM, YE + w))
        hard((WM - w, WE), (YE, YE + w))
        hard((WE - w, WE), (YE, YB))
    a.collide((2.2, w, h - 4.6), (0, w / 2, (h + 4.6) / 2))
    u0, u1 = BACK_DOOR[0] - BACK_DOOR[1] / 2, BACK_DOOR[0] + BACK_DOOR[1] / 2
    for x0, x1, z0 in ((-WE, u0, 0), (u1, WE, 0), (u0, u1, 2.35)):
        a.collide((x1 - x0, w, h - z0), ((x0 + x1) / 2, YB - w / 2, (z0 + h) / 2))
    a.collide((13.4, 12.4, 4.5), (0, 11.2, EAVES + 2.2))
    return a


# ---------------------------------------------------------------- Arancera

ARC = (61.2, -15.0)
R0, R1 = 11.4, 16.9


def arancera():
    """Half circle of eight glazed arches between two pavilions, open towards the villa."""
    a = Church('SM_Arancera_Rignon', 'Landmarks', 60000)
    eave = 4.9

    def glazed(half, r, spring, depth=0.35, door=False):
        a.arcade(-half, half, 0.35, eave, depth / 2, depth, [(0, r, spring)], WHITE)
        d = 0.75 if door else 0.0
        for u0, u1 in ((-half, -d), (d, half)):
            a.block(u0, u1, -0.06, depth, 0, 0.36, 'M_Plaster_Grey')
        pane = [(-r, 0.35)] + ([(-d, 0.35), (-d, 2.5), (d, 2.5), (d, 0.35)] if door else []) + [(r, 0.35)] + arc(0, r, spring, 10)
        a.prism(pane, 0.03, GLASS, axis='y', at=(0, depth - 0.05, 0))
        for x in (-d, d) if door else (-r / 3, r / 3):
            a.block(x - 0.025, x + 0.025, depth - 0.12, depth - 0.06, 0.35, spring + r * 0.78, GREY)
        for z in (1.4, 2.5, spring):
            for u0, u1 in ((-r, -d), (d, r)) if door and z < 2 else ((-r, r),):
                a.block(u0, u1, depth - 0.12, depth - 0.06, z, z + 0.05, GREY)
        o, i_ = arc(0, r + 0.16, spring, 10), arc(0, r, spring, 10)
        for i in range(10):
            a.prism([o[i], o[i + 1], i_[i + 1], i_[i]], 0.1, PALE, axis='y', at=(0, -0.03, 0))
        a.block(-half, half, -0.12, 0.05, eave - 0.3, eave, PALE)
    n = 8
    for i in range(n):
        th = -math.pi / 2 + math.pi * (i + 0.5) / n
        flat_r = R0 * math.cos(math.pi / n / 2)
        a.on(ARC[0] + flat_r * math.cos(th), ARC[1] + flat_r * math.sin(th), 0, math.degrees(th) - 90)
        glazed(R0 * math.sin(math.pi / n / 2) + 0.02, 1.25, 3.0, door=i == 3)
    for i in range(1, n):
        th = -math.pi / 2 + math.pi * i / n
        a.on(ARC[0] + R0 * math.cos(th), ARC[1] + R0 * math.sin(th), 0, math.degrees(th) - 90)
        a.block(-0.32, 0.32, -0.14, 0.2, 0, eave, WHITE)
    a.on()

    def polar(r, th, z):
        return ARC[0] + r * math.cos(th), ARC[1] + r * math.sin(th), z
    turns = [-math.pi / 2 + math.pi * i / 32 for i in range(33)]
    rows = [[polar(r, t, z) for t in turns] for r, z in ((R0 - 0.4, eave), ((R0 + R1) / 2, eave + 1.25), (R1 + 0.3, eave))]
    along = [0.0] + [math.pi / 32 * 14 * i for i in range(1, 33)]
    a.grid(rows, TILES, smooth=False, uvs=[[(u, 3.0 * k) for u in along] for k in range(3)], flip=True)
    a.grid([[polar(R1, t, z) for t in turns] for z in (0, eave)], WHITE, smooth=False)
    a.grid([[polar(r, t, eave - 0.01) for t in turns] for r in (R0 - 0.4, R1 + 0.3)], PALE, smooth=False)
    for i in range(n):
        t0, t1 = -math.pi / 2 + math.pi * i / n, -math.pi / 2 + math.pi * (i + 1) / n
        mid = (t0 + t1) / 2
        k = (t1 - t0) * 0.42
        for u0, u1, z0 in ((t0, mid - k / 2.4, 0), (mid + k / 2.4, t1, 0), (mid - k / 2.4, mid + k / 2.4, 2.5)) if i == 3 else ((t0, t1, 0),):
            a.collide_hull([polar(r, t, z) for z in (z0, eave) for r in (R0, R0 + 0.32) for t in (u0, u1)])
        a.collide_hull([polar(r, t, z) for z in (0, eave) for r, t in ((R1 - 0.12, t0), (R1 - 0.12, t1), (R1 + 0.1, t0), (R1 + 0.1, t1), (R1 + 0.45, mid))])
    x0, x1 = 58.9, 65.2
    for yc in (ARC[1] - 14.6, ARC[1] + 14.6):  # pavilions
        half = 3.2
        a.on(x0, yc, 0, -90)
        glazed(half, 1.6, 3.0)
        a.on()
        for s in (-1, 1):
            side = Side('x', yc + s * half, s)
            side.wall(a, x0, x1, 0, eave + 0.5, [], WHITE)
            side.box(a, (x0, x1), (eave + 0.2, eave + 0.5), (-0.05, 0.12), PALE)
            for c in (x0, x1):
                quoins(a, c, yc + s * half, -1 if c == x0 else 1, s, 0.36, eave + 0.2, 0.6)
        Side('y', x1, 1).wall(a, yc - half, yc + half, 0, eave + 0.5, [], WHITE)
        span(a, (x0 - 0.12, x0 + 0.3), (yc - half, yc + half), (eave, eave + 0.5), PALE)
        quad_roof(a, [(x0, yc - half), (x1, yc - half), (x1, yc + half), (x0, yc + half)], eave + 0.5, 1.6)
        a.collide((x1 - x0, 2 * half, eave + 1), ((x0 + x1) / 2, yc, eave / 2))
    # court: pale slabs, a round stone bed with four planted quarters
    flat(a, disc(ARC, R0 + 0.1, 28, -math.pi / 2, math.pi / 2 * 1.0001) + [(ARC[0], ARC[1] + R0 + 0.1), (58.0, ARC[1] + R0 + 0.1), (58.0, ARC[1] - R0 - 0.1)], 0.13, STONE)
    bed = (ARC[0] + 1.0, ARC[1])
    a.lathe([(3.5, 0.12), (3.5, 0.5), (3.15, 0.5), (3.15, 0.3)], (*bed, 0), PALE, seg=32, smooth=False)
    flat(a, disc(bed, 3.16, 32), 0.32, GRAVEL)
    for k in range(4):
        t0 = math.pi / 2 * k + 0.16
        flat(a, [(bed[0] + 0.5 * math.cos(t0 + 0.63), bed[1] + 0.5 * math.sin(t0 + 0.63))] + disc(bed, 2.95, 9, t0, t0 + 1.4), 0.36, GRASS)
    a.collide_hull([(*p, z) for p in disc(bed, 3.5, 12) for z in (0, 0.5)])
    return a


# ---------------------------------------------------------------- Sala dei Centomila, Centro d'incontro, garage

def on_edge(a, p, q, centre):
    """Frame of a wall p-q: x along it, outside -y. Returns half its length."""
    d = math.dist(p, q)
    turn = math.atan2(q[1] - p[1], q[0] - p[0])
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    out = (math.sin(turn), -math.cos(turn))
    probe = (m[0] + out[0] * 0.2, m[1] + out[1] * 0.2)
    if inside(probe, centre):
        turn += math.pi
    a.on(*m, 0, math.degrees(turn))
    return d / 2


WAYS_IN = []  # open doors of the houses: middle, direction outwards


def house(a, ring, eaves, wall, rnd, floors=2, door=None):
    """Plain plastered house on an outline: grey base, shuttered windows, pale corners."""
    for k, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        half = on_edge(a, p, q, ring)
        side = Side('x', 0.0, -1)
        n = int((2 * half - 0.8) / 2.9)
        ws, way = [], None
        for i in range(n):
            c = (i + 0.5 - n / 2) * 2 * half / max(n, 1) * 0.94
            for f in range(floors):
                z = 1.1 + 3.2 * f
                if f == 0 and door == (k, i):
                    ws.append((c, 1.4, 0.0, 2.5, 'hole', False))
                    way = c
                    side.box(a, (c - 0.85, c + 0.85), (2.5, 2.65), (0.0, 0.09), PALE)
                    for s in (-1, 1):  # both leaves open against the wall
                        side.box(a, sorted((c + s * 0.7, c + s * 1.38)), (0.12, 2.5), (0.05, 0.1), WINE)
                else:
                    ws.append((c, 1.0, z, z + 1.55, 'open' if rnd.random() < 0.4 else 'closed', False))
        dress(a, side, -half, half, 0, eaves, ws, wall)
        for u0, u1 in ((-half, half),) if way is None else ((-half, way - 0.7), (way + 0.7, half)):
            side.box(a, (u0, u1), (0, 0.8), (-0.05, 0.05), 'M_Plaster_Grey')
        side.box(a, (-half, half), (eaves - 0.3, eaves), (-0.05, 0.14), PALE)
        for s in (-1, 1):
            side.box(a, sorted((s * half, s * (half - 0.45))), (0.8, eaves - 0.3), (-0.02, 0.03), WHITE)
        turned = a.T.col[0][:2]
        a.on()
        inward = Vector((q[1] - p[1], p[0] - q[0], 0)).normalized() * 0.3
        if not inside(((p[0] + q[0]) / 2 + inward.x, (p[1] + q[1]) / 2 + inward.y), ring):
            inward = -inward
        parts = [(p, q, 0)]
        if way is not None:
            m, u = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)), Vector((-inward.y, inward.x)).normalized()
            u = -u if u.dot(Vector((turned[0], turned[1]))) < 0 else u
            ends = [m + u * v for v in (-half, way - 0.7, way + 0.7, half)]
            parts = [(ends[0], ends[1], 0), (ends[2], ends[3], 0), (ends[1], ends[2], 2.5)]
            WAYS_IN.append((tuple(m + u * way), tuple(-inward.normalized())))
        for e0, e1, low in parts:
            a.collide_hull([(e[0] + i * inward.x, e[1] + i * inward.y, z) for e in (e0, e1) for i in (0, 1) for z in (low, eaves)])


def houses():
    a = Church('SM_Centomila_Rignon', 'Landmarks', 60000)
    rnd = random.Random(100000)
    house(a, CENTOMILA, 6.9, CREAM, rnd, door=(2, 1))
    p = CENTOMILA
    quad_roof(a, [p[0], p[11], p[10], (73.6, -163.8)], 6.9, 2.3)
    quad_roof(a, [p[6], p[7], (45.7, -183.9), (66.6, -192.6)], 6.9, 2.3)
    quad_roof(a, [(48.6, -177.3), (67.0, -163.7), (73.9, -174.6), (57.2, -187.4)], 6.9, 2.7)
    # Centro d'incontro: the house of the keeper, with its porch towards the avenue
    q = INCONTRO
    body = [q[2], q[3], q[4], q[5], q[6]]
    body = [q[2], q[3], q[4], q[5]]
    house(a, body, 6.3, YELLOW, rnd, door=(3, 1))
    quad_roof(a, body, 6.3, 2.0)
    porch = [q[7], q[0], q[1], q[6]]
    quad_roof(a, porch, 3.1, 1.3)
    for x, y in porch[:2]:
        a.lathe([(0.28, 0), (0.28, 0.5), (0.2, 0.55), (0.17, 2.6), (0.26, 2.8), (0.26, 3.0)], (x, y, 0), PALE, seg=12)
        a.collide((0.45, 0.45, 3), (x, y, 1.5))
    flat(a, porch, 0.12, STONE)
    # garage: low, one slope
    g = HOUSES['w250911749']
    house(a, g, 3.0, CREAM, rnd, floors=0)
    z = [3.0, 3.0, 3.7, 3.7]
    a.quad([(*v, h) for v, h in zip(g, z)], TILES, both=True)
    for v, w in ((1, 2), (3, 0)):
        a.quad([(*g[v], 3.0), (*g[w], 3.0), (*g[w], z[w]), (*g[v], z[v])], CREAM, both=True)
    a.quad([(*g[2], 3.0), (*g[3], 3.0), (*g[3], 3.7), (*g[2], 3.7)], CREAM, both=True)
    return a


# ---------------------------------------------------------------- the park

def path_gap(p, skip=None):
    return min(seg_dist(p, u, v) - w / 2 for k, (w, pts, _m) in enumerate(PATHS) if k != skip for u, v in zip(pts, pts[1:]))


def built(p, room=0.0):
    rings = [VILLA, CENTOMILA, INCONTRO, HOUSES['w242926785'], HOUSES['w422966802'], HOUSES['w250911749'], HOUSES['w1115555715'], HOUSES['w174858011']]
    return any(inside(p, r) or edge_dist(p, r) < room for r in rings)


def paths(a):
    lift = 0.0  # every piece a hair above the one before: they overlap at the junctions
    for w, pts, mat in PATHS:
        z = PATH_Z + (0.015 if mat == ASPHALT else 0)
        for p, q in zip(pts, pts[1:]):
            lift += 0.00006
            d = math.dist(p, q)
            n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
            flat(a, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], z + lift, mat)
        for p in pts if w < 4 else pts[1:-1]:
            lift += 0.00006
            flat(a, disc(p, w / 2, 12), z + lift, mat)


def kerbs(a):
    """Low stone edges beside the paths, where no other path, building or square is."""
    for k, (w, pts, _mat) in enumerate(PATHS):
        for p, q in zip(pts, pts[1:]):
            d = math.dist(p, q)
            u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
            for s in (1, -1):
                off, run, step = w / 2 + 0.05, None, 0.4
                for i in range(int(d / step) + 2):
                    t = min(i * step, d)
                    e = (p[0] + u[0] * t - u[1] * s * off, p[1] + u[1] * t + u[0] * s * off)
                    good = (i * step < d and path_gap(e, k) > 0.05 and min(seg_dist(e, m, n) for m, n in zip(pts, pts[1:])) > w / 2 + 0.01
                            and inside(e, PARK) and not inside(e, SQUARE) and not built(e, 0.3) and abs(e[1] - WALL_Y) > 0.6)
                    if good and run is None:
                        run = e
                    elif not good and run is not None:
                        if math.dist(run, e) > 0.6:
                            upright(a, run, e, 0.02, 0.18 - 0.0012 * (k % 9) - 0.0005 * (s > 0), 0.1, STONE, solid=False)
                        run = None


def fence(a, kind, pts):
    for p, q in zip(pts, pts[1:]):
        d = math.dist(p, q)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        cuts = []
        for (gx, gy), half in GATES:
            t = (gx - p[0]) * u[0] + (gy - p[1]) * u[1]
            if seg_dist((gx, gy), p, q) < 1.5 and -half < t < d + half:
                cuts.append((max(0, t - half), min(d, t + half)))
        at, runs = 0.0, []
        for lo, hi in sorted(cuts) + [(d, d)]:
            if lo - at > 0.3:
                runs.append((at, lo))
            at = max(at, hi)
        for lo, hi in runs:
            s, e = [(p[0] + u[0] * t, p[1] + u[1] * t) for t in (lo, hi)]
            if kind == 'wall':
                upright(a, s, e, 0, 2.3, 0.3, CREAM)
                upright(a, s, e, 2.3, 2.42, 0.44, TILES, solid=False)
                continue
            length = hi - lo
            upright(a, s, e, 0, 0.5, 0.42, STONE, solid=False)
            upright(a, s, e, 0, 2.4, 0.3)
            for z in (0.62, 2.0):
                upright(a, s, e, z, z + 0.045, 0.035, IRON, solid=False)
            m = max(1, round(length / 5.2))
            for i in range(m + 1):
                x, y = s[0] + u[0] * length * i / m, s[1] + u[1] * length * i / m
                turn = (0, 0, math.degrees(math.atan2(u[1], u[0])))
                a.box((0.46, 0.46, 2.45), (x, y, 1.22), PALE, rot=turn)
                a.box((0.62, 0.62, 0.14), (x, y, 2.5), PALE, rot=turn)
                a.lathe([(0.2, 2.57), (0.1, 2.68), (0.17, 2.84), (0.05, 3.0), (0.0, 3.06)], (x, y, 0), PALE, seg=8)
            bars = int(length / 0.17)
            for i in range(1, bars):
                t = length * i / bars
                if min(abs(t - length * j / m) for j in range(m + 1)) > 0.25:
                    a.cyl(0.011, 1.75, (s[0] + u[0] * t, s[1] + u[1] * t, 1.36), IRON, seg=3, cap=False)


def leaf(a, hinge, direction, width, low, high):
    """Open leaf of a gate: bars, a band of scrolls, the top edge that climbs from `low` to `high`."""
    def p(t, z):
        return hinge[0] + direction[0] * t, hinge[1] + direction[1] * t, z

    def top(t):
        k = t / width
        return low + (high - low) * (3 * k * k - 2 * k ** 3)
    a.tube([p(0, 0.12), p(0, low)], 0.045, IRON, seg=6)
    a.tube([p(width, 0.12), p(width, high)], 0.035, IRON, seg=6)
    a.tube([p(width * i / 10, top(width * i / 10)) for i in range(11)], 0.028, IRON, seg=6)
    for z in (0.16, 1.15, low - 0.55):
        a.tube([p(0, z), p(width, z)], 0.022, IRON, seg=6)
    n = max(2, round(width / 0.19))
    for i in range(1, n):
        t = width * i / n
        a.tube([p(t, 1.15), p(t, top(t))], 0.011, IRON, seg=4)
    m = max(1, round(width / 0.62))
    for i in range(m):
        t = width * (i + 0.5) / m
        for s in (-1, 1):
            scroll(a, p(t + s * width / m * 0.24, 0.65), min(0.34, width / m * 0.24), turn=s, plane=direction, start=math.pi / 2)
            scroll(a, p(t + s * width / m * 0.24, low - 0.3), 0.14, turn=-s, plane=direction)
    a.collide_hull([(q[0] + s * direction[1] * 0.05, q[1] - s * direction[0] * 0.05, z) for q in (p(0, 0), p(width, 0)) for s in (-1, 1) for z in (0, low)])


def finial(a, x, y, z):
    for k in range(4):
        d = (math.cos(math.pi / 2 * k), math.sin(math.pi / 2 * k))
        scroll(a, (x + d[0] * 0.14, y + d[1] * 0.14, z + 0.18), 0.15, plane=d, start=math.pi)
    a.lathe([(0.03, 0), (0.03, 0.4), (0.07, 0.48), (0.03, 0.56), (0.0, 0.85)], (x, y, z), IRON, seg=6)


def court_wall(a):
    """The wall with a waving top and barred oval windows; the wrought-iron gate in the axis of the avenue."""
    step, thick = 8.6, 0.34
    x_gate = (GATE[0] - GATE[1] - 0.6, GATE[0] + GATE[1] + 0.6)

    def height(t):
        return 2.62 + 0.36 * math.cos(2 * math.pi * t)  # crest over the window
    for x0, x1, s in ((x_gate[1], 34.8, 1), (x_gate[0], -53.9, -1)):
        n = round(abs(x1 - x0) / step)
        w = (x1 - x0) / n
        crossings = [q[0] + (r[0] - q[0]) * (WALL_Y - q[1]) / (r[1] - q[1]) for _w, pts, _m in PATHS for q, r in zip(pts, pts[1:])
                     if (q[1] - WALL_Y) * (r[1] - WALL_Y) < 0]
        for i in range(n):
            lo, hi = x0 + w * i, x0 + w * (i + 1)
            c = (lo + hi) / 2
            hits = [x for x in crossings if min(lo, hi) - 0.5 < x < max(lo, hi) + 0.5]
            if hits:  # a path goes through: only the ends of this stretch
                a_, b_ = sorted((lo, hi))
                g0, g1 = min(hits) - 1.9, max(hits) + 1.9
                for u, v in ((a_, g0), (g1, b_)):
                    if v - u > 0.4:
                        upright(a, (u, WALL_Y), (v, WALL_Y), 0, 2.26, thick, CREAM)
                for g in (g0, g1):
                    if a_ - 0.3 < g < b_ + 0.3:
                        a.box((0.5, 0.5, 2.7), (g, WALL_Y, 1.35), PALE)
                continue
            rx, rz, zc = 0.62, 0.78, 1.72
            top = [(c + w * (k / 16 - 0.5), height(k / 16 - 0.5)) for k in range(17)]
            oval = [(c + rx * math.cos(t), zc + rz * math.sin(t)) for t in [2 * math.pi * k / 20 for k in range(21)]]
            sgn = 1 if w > 0 else -1
            upper = sorted(top)
            left = [(min(lo, hi), 0), (c, 0), (c, zc - rz)] + [p for p in oval[10:16]][::-1][1:] + [p for p in oval[5:10]][::-1] + [v for v in upper if v[0] <= c + 1e-6][::-1]
            right = [(2 * c - x, z) for x, z in left]
            for part in (left, right):
                a.prism(part, thick, CREAM, axis='y', at=(0, WALL_Y, 0))
            for u, v in zip(upper, upper[1:]):  # coping
                ang = math.degrees(math.atan2(v[1] - u[1], v[0] - u[0]))
                a.box((math.dist(u, v) + 0.02, thick + 0.16, 0.09), ((u[0] + v[0]) / 2, WALL_Y, (u[1] + v[1]) / 2 + 0.03), PALE, rot=(0, -ang, 0))
            for y in (-1, 1):
                ring = [(x, WALL_Y + y * (thick / 2 + 0.01), z) for x, z in oval[:-1]]
                a.tube(ring, 0.05, PALE, seg=5, closed=True)
            for k in (-0.36, -0.12, 0.12, 0.36):
                h = rz * math.sqrt(1 - (k / rx) ** 2)
                a.tube([(c + k, WALL_Y, zc - h), (c + k, WALL_Y, zc + h)], 0.012, IRON, seg=4)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    scroll(a, (c + sx * 0.24, WALL_Y, zc + sz * 0.42), 0.17, turn=sx * sz, thick=0.011)
            upright(a, (lo, WALL_Y), (hi, WALL_Y), 0, 2.3, thick)
            upright(a, (lo, WALL_Y), (hi, WALL_Y), 0, 0.35, thick + 0.1, 'M_Plaster_Grey', solid=False)
            assert sgn
    gx, half = GATE
    for s in (-1, 1):
        x = gx + s * (half + 0.3)
        span(a, (x - 0.32, x + 0.32), (WALL_Y - 0.32, WALL_Y + 0.32), (0, 3.0), STONE, solid=True)
        a.box((0.8, 0.8, 0.12), (x, WALL_Y, 3.05), PALE)
        finial(a, x, WALL_Y, 3.1)
        t = gx + s * 1.95  # square cage of bars that carries the overthrow
        for dx in (-0.24, 0.24):
            for dy in (-0.24, 0.24):
                a.box((0.05, 0.05, 4.2), (t + dx, WALL_Y + dy, 2.1), IRON)
        for z in (0.1, 1.1, 2.1, 3.1, 4.15):
            for dy in (-0.24, 0.24):
                a.box((0.5, 0.03, 0.05), (t, WALL_Y + dy, z), IRON)
            for dx in (-0.24, 0.24):
                a.box((0.03, 0.5, 0.05), (t + dx, WALL_Y, z), IRON)
        for z in (0.6, 1.6, 2.6, 3.6):
            for dy in (-0.24, 0.24):
                scroll(a, (t, WALL_Y + dy, z), 0.2, turn=s)
        a.collide((0.55, 0.55, 4.2), (t, WALL_Y, 2.1))
        finial(a, t, WALL_Y, 4.2)
        # the little gate beside it, open towards the villa, with scrolls over it
        o = gx + s * (half - 0.05)
        leaf(a, (o, WALL_Y + 0.25), (0, 1), 0.95, 2.3, 2.45)
        for k in range(2):
            scroll(a, (gx + s * (2.45 + 0.42 * k), WALL_Y, 2.95), 0.2, turn=s)
        a.tube([(gx + s * 2.2, WALL_Y, 2.7), (o, WALL_Y, 2.7)], 0.025, IRON, seg=6)
        leaf(a, (gx + s * 1.68, WALL_Y + 0.26), (0, 1), 1.6, 2.6, 3.4)
    for z in (3.75, 4.2):
        a.tube([(gx - 1.7, WALL_Y, z), (gx + 1.7, WALL_Y, z)], 0.03, IRON, seg=6)
    for k in range(8):
        scroll(a, (gx - 1.45 + 0.415 * k, WALL_Y, 3.97), 0.19, turn=1 if k % 2 else -1, start=math.pi / 2)


def main_gate(a):
    """Corso Orbassano 200: two tall leaves open inwards and a small one on each side."""
    u = Vector((-20.5, 7.6, 0)).normalized()
    v = (-u.y, u.x) if u.x < 0 and -u.y * 0 + u.x > 0 else (u.y, -u.x)
    if v[1] < 0:
        v = (-v[0], -v[1])
    for s in (-1, 1):
        def at(t, s=s):
            return MAIN[0] + u.x * s * t, MAIN[1] + u.y * s * t
        x, y = at(4.45)
        a.box((0.7, 0.7, 0.95), (x, y, 0.47), STONE, rot=(0, 0, math.degrees(math.atan2(u.y, u.x))))
        x, y = at(3.0)
        for dx in (-0.1, 0.1):
            a.box((0.07, 0.07, 3.3), (x + dx, y, 1.65), IRON)
        a.collide((0.3, 0.3, 3.3), (x, y, 1.65))
        finial(a, x, y, 3.3)
        leaf(a, (x, y), v, 2.7, 2.7, 3.8)
        leaf(a, at(4.2), (-u.x * s, -u.y * s), 1.1, 2.2, 2.7)


def equipment(a):
    playground(a, at=(loc((720.5, 1449.0))[0], loc((720.5, 1449.0))[1]))
    playground(a, at=loc((790.5, 1588.0)))
    # skating rink, with its painted ring
    rink = next(x for x in RIGNON['areas'] if x['tags'].get('sport') == 'roller_skating')
    ring = [loc(p) for p in rink['outer']]
    flat(a, ring, GROUND + 0.04, CONCRETE)
    o = (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))
    for p, q in zip(disc(o, 5.0, 28), disc(o, 5.0, 28)[1:] + disc(o, 5.0, 28)[:1]):
        upright(a, p, q, GROUND + 0.04, GROUND + 0.046, 0.08, 'M_Road_Paint_White', solid=False)
    # dog area
    dogs = next(x for x in RIGNON['areas'] if x['tags'].get('leisure') == 'dog_park')
    ring = [loc(p) for p in dogs['outer']]
    flat(a, ring, GROUND + 0.008, EARTH)
    k = max(range(4), key=lambda i: -min(seg_dist(((ring[i][0] + ring[(i + 1) % 4][0]) / 2, (ring[i][1] + ring[(i + 1) % 4][1]) / 2), u, v)
                                         for _w, pts, _m in PATHS for u, v in zip(pts, pts[1:])))
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        runs = [(p, q)]
        if i == k:  # its gate, on the side of the path
            m, d = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), math.dist(p, q)
            e = ((q[0] - p[0]) / d * 0.8, (q[1] - p[1]) / d * 0.8)
            runs = [(p, (m[0] - e[0], m[1] - e[1])), ((m[0] + e[0], m[1] + e[1]), q)]
        for s, e in runs:
            clear = [t for t in [j / 60 for j in range(61)] if path_gap((s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t)) > 0.35]
            groups = []
            for t in clear:
                if groups and t - groups[-1][1] < 0.02:
                    groups[-1][1] = t
                else:
                    groups.append([t, t])
            for t0, t1 in groups:
                g, h = [(s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t) for t in (t0, t1)]
                if math.dist(g, h) > 1:
                    rail(a, g, h, 0.08, 1.25, GREEN, 0.16, bar=0.012, posts=2.4)
                    upright(a, g, h, 0, 1.25, 0.12)


def carousel(a):
    ring = HOUSES['w1115555715']
    o = (sum(p[0] for p in ring) / 4, sum(p[1] for p in ring) / 4)
    r = 5.0
    a.lathe([(r, 0.06), (r, 0.42), (r - 0.1, 0.46), (0, 0.46)], (*o, 0), WOOD, seg=24, smooth=False)
    a.lathe([(0.9, 0.46), (0.9, 3.6)], (*o, 0), FRAME, seg=12, smooth=False)
    n = 16
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        mat = 'M_Paint_Red' if k % 2 else FRAME
        p, q = [(o[0] + (r + 0.3) * math.cos(t), o[1] + (r + 0.3) * math.sin(t)) for t in (t0, t1)]
        a.quad([(*p, 3.7), (*q, 3.7), (*o, 5.6)], mat, both=True)
        a.quad([(*p, 3.25), (*q, 3.25), (*q, 3.7), (*p, 3.7)], FRAME if k % 2 else 'M_Paint_Red', both=True)
        a.lathe([(0.0, 0), (0.05, 0.05), (0.0, 0.1)], (*p, 3.15), 'M_Light_Amber', seg=5)
    a.lathe([(0.05, 5.5), (0.16, 5.75), (0.0, 6.1)], (*o, 0), 'M_GTT_Yellow', seg=8)
    paints = [FRAME, 'M_Paint_Black', 'M_Paint_Teal', 'M_Paint_Silver']
    for k in range(10):
        t = 2 * math.pi * k / 10
        x, y = o[0] + 3.7 * math.cos(t), o[1] + 3.7 * math.sin(t)
        up = 0.15 * math.sin(k * 2.2)
        a.cyl(0.025, 3.0, (x, y, 1.95), 'M_GTT_Yellow', seg=6, cap=False)
        a.on(x, y, 0.75 + up, math.degrees(t) + 90)
        a.prism([(-0.62, 0.35), (-0.55, 0.0), (-0.38, 0.0), (-0.36, 0.38), (0.32, 0.38), (0.5, 0.02), (0.66, 0.1), (0.55, 0.52), (0.72, 0.98), (1.0, 0.9),
                 (1.02, 1.05), (0.72, 1.32), (0.56, 1.24), (0.3, 0.78), (-0.5, 0.8), (-0.78, 0.5)], 0.24, paints[k % 4], axis='y', bevel=0.03)
        a.box((0.36, 0.3, 0.07), (-0.05, 0, 0.82), 'M_Paint_Red', bevel=0.02)
        a.on()
    a.collide_hull([(*p, z) for p in disc(o, r, 12) for z in (0, 3.0)])
    flat(a, disc(o, r + 1.8, 24), GROUND + 0.01, GRAVEL)


def kiosks(a):
    """The two pavilions near the south-west side."""
    p, q = HOUSES['w242926785'], HOUSES['w422966802']
    for ring, wall in ((p, CREAM), (q, 'M_Plaster_Grey')):
        m = (sum(v[0] for v in ring) / 4, sum(v[1] for v in ring) / 4)
        ring = [(m[0] + (v[0] - m[0]) * 0.96, m[1] + (v[1] - m[1]) * 0.96) for v in ring]
        for u, v in zip(ring, ring[1:] + ring[:1]):
            half = on_edge(a, u, v, ring)
            a.block(-half, half, -0.02, 0.18, 0, 3.0, wall)
            for c in (-half * 0.45, half * 0.45):
                a.block(c - 0.7, c + 0.7, -0.05, 0.02, 1.0, 2.4, GLASS)
                a.block(c - 0.78, c + 0.78, -0.09, 0.0, 0.92, 1.0, PALE)
            a.on()
        a.collide_hull([(*v, z) for v in ring for z in (0, 3.0)])
    c = [(v[0], v[1]) for v in p]  # round roof across
    rows = []
    for i in range(9):
        t = i / 8
        s, e = [(c[j][0] + (c[k][0] - c[j][0]) * t, c[j][1] + (c[k][1] - c[j][1]) * t) for j, k in ((0, 1), (3, 2))]
        z = 3.0 + 1.3 * math.sin(math.pi * t)
        rows.append([(*s, z), (*e, z)])
    a.grid(rows, GREY)
    a.grid(rows, GREY, flip=True)
    for j in (0, 1):
        a.quad([r[j] for r in rows], CREAM, both=True)
    g = [(v[0], v[1]) for v in q]  # green gable
    r0, r1 = [((g[j][0] + g[k][0]) / 2, (g[j][1] + g[k][1]) / 2, 4.5) for j, k in ((0, 1), (3, 2))]
    a.quad([(*g[0], 3.0), (*g[3], 3.0), r1, r0], GREEN, both=True)
    a.quad([(*g[1], 3.0), (*g[2], 3.0), r1, r0], GREEN, both=True)
    a.quad([(*g[0], 3.0), (*g[1], 3.0), r0], 'M_Plaster_Grey', both=True)
    a.quad([(*g[3], 3.0), (*g[2], 3.0), r1], 'M_Plaster_Grey', both=True)


def floor(a):
    """What one walks on: slices of the park between the corners of its outline."""
    ys = sorted({p[1] for p in PARK})
    for y0, y1 in zip(ys, ys[1:]):
        if y1 - y0 < 0.05:
            continue
        c = []
        for y, at in ((y0 + 1e-6, y0), (y1 - 1e-6, y1)):
            xs = sorted(p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) for p, q in zip(PARK, PARK[1:] + PARK[:1]) if (p[1] > y) != (q[1] > y))
            c += [(xs[0], at), (xs[-1], at)]
        if math.dist(c[2], c[3]) < 0.01:
            c.pop()  # the last corner
        if math.dist(c[0], c[1]) < 0.01:
            c.pop(0)
        a.collide_hull([(*p, z) for p in c for z in (0, PATH_Z)])


def park():
    a = Church('SM_Parco_Rignon', 'Landmarks', 160000)
    flat(a, PARK, GROUND, GRASS)
    for p, q in zip(PARK, PARK[1:] + PARK[:1]):
        a.quad([(*p, 0), (*q, 0), (*q, GROUND), (*p, GROUND)], STONE, both=True)
    flat(a, [(-13.5, -165), (-13.5, WALL_Y), (12.6, WALL_Y), (12.6, -165)], GROUND + 0.006, EARTH)  # under the limes
    flat(a, SQUARE, PATH_Z + 0.0135, GRAVEL)  # over the gravel paths that cross it, under the asphalt
    x, y = loc((790.5, 1588.0))
    flat(a, [(x - 9, y - 6), (x + 9, y - 6), (x + 9, y + 6), (x - 9, y + 6)], GROUND + 0.01, GRAVEL)
    for part in (paths, kerbs, court_wall, main_gate, equipment, carousel, kiosks, floor):
        before = sum(len(f.verts) - 2 for f in a.bm.faces)
        part(a)
        print('   {:14s} {:6d} tris'.format(part.__name__, sum(len(f.verts) - 2 for f in a.bm.faces) - before))
    for kind, pts in FENCES:
        fence(a, kind, pts)
    # sign at the gate of the court
    x = GATE[0] + GATE[1] + 0.3
    a.box((0.5, 0.03, 0.62), (x, WALL_Y - 0.34, 1.75), GREEN, bevel=0.008)
    text(a, 'Biblioteca civica\nVilla Amoretti', 0.055, (x, WALL_Y - 0.358, 1.8), (0, -1, 0), 'M_Paint_White')
    return a


# ---------------------------------------------------------------- trees and hedges

BIG = [  # read on the aerial photo, pixels: other big trees (P: plane shape, C: conifer, T: lime shape)
    (205, 70, 'P'), (240, 55, 'P'), (185, 125, 'P'), (225, 200, 'P'), (290, 185, 'P'), (345, 215, 'P'), (130, 330, 'T'), (195, 300, 'T'), (150, 365, 'P'),
    (240, 325, 'P'), (125, 450, 'T'), (165, 510, 'T'), (190, 512, 'T'), (60, 575, 'P'), (110, 580, 'P'), (185, 590, 'T'), (125, 625, 'P'), (250, 605, 'T'),
    (320, 628, 'T'), (215, 690, 'P'), (265, 715, 'P'), (345, 745, 'P'), (380, 790, 'P'), (320, 755, 'T'), (430, 830, 'P'), (530, 760, 'P'), (600, 710, 'P'),
    (655, 745, 'P'), (700, 790, 'T'), (560, 830, 'T'), (520, 830, 'T'), (560, 905, 'P'), (610, 915, 'P'), (640, 975, 'P'), (700, 1015, 'P'), (770, 870, 'P'),
    (865, 890, 'C'), (715, 940, 'T'), (885, 1015, 'P'), (800, 990, 'C'), (1010, 985, 'C'), (850, 1130, 'P'), (900, 1165, 'P'), (1000, 1135, 'P'), (1075, 1095, 'T'),
    (960, 850, 'T'), (1030, 930, 'P'), (1080, 950, 'T'), (1140, 945, 'P'), (1200, 965, 'P'), (1180, 850, 'P'), (1130, 745, 'P'), (1270, 800, 'P'),
    (1270, 875, 'P'), (1290, 715, 'P'), (1215, 660, 'T'), (1080, 560, 'P'), (1130, 590, 'P'), (1060, 660, 'P'), (1000, 565, 'C'), (930, 565, 'C'), (960, 490, 'P'),
    (905, 440, 'P'), (870, 680, 'C'), (800, 650, 'T'), (705, 400, 'P'), (590, 335, 'P'), (555, 310, 'T'), (650, 290, 'T'), (570, 245, 'T'), (440, 215, 'T'),
    (480, 375, 'T'), (590, 440, 'P'), (500, 440, 'P'), (1010, 700, 'T'), (1180, 640, 'P'), (1235, 760, 'T')]


def props():
    """{asset: [[east, south, degrees of the front, scale]]}; nothing the map already puts in the game."""
    rnd = random.Random(1840)
    out = {}
    taken = []
    for kind, room in (('trees', 1.0), ('benches', 1.0), ('streetLamps', 0.4), ('wasteBins', 0.4)):
        for t in GAME['streetFurniture'][kind]:
            p = loc((t['position'][0] + O[0], t['position'][1] + O[1]))
            if inside(p, PARK):
                taken.append((p, room))

    def put(name, p, look, scale):
        e, s = world(*p)
        d = (ALONG[0] * look[0] - FRONT[0] * look[1], ALONG[1] * look[0] - FRONT[1] * look[1])
        out.setdefault(name, []).append([round(e, 2), round(s, 2), round(math.degrees(math.atan2(d[1], d[0])) % 360, 1), round(scale, 2)])

    def any_way():
        t = rnd.uniform(0, 2 * math.pi)
        return math.cos(t), math.sin(t)

    def free(p, gap, room):
        return (inside(p, PARK) and edge_dist(p, PARK) > gap and path_gap(p) > gap * 0.6 and not built(p, 1.2 + gap) and not inside(p, SQUARE) and abs(p[1] - WALL_Y) > 1.2
                and math.dist(p, ARC) > R1 + 1.5 and all(math.dist(p, q) > room + r for q, r in taken) and all(not inside(p, s) for s in PLAYS))
    rows = [[loc(q) for q in r['pts']] for r in RIGNON['treeRows']]
    rows.append([(11.2, -159.0), (11.2, -57.0)])  # the fourth row, see above
    lost = 0
    for (x0, y0), (x1, y1) in rows:
        d = math.dist((x0, y0), (x1, y1))
        n = round(d / 8.0)
        for i in range(n + 1):
            p = (x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)
            for shift in (0, 1, -1, 2, -2):
                q = (p[0], p[1] + shift)
                if free(q, 0.5, 0.6):
                    put(rnd.choice(('SM_Tree_Tilia_A', 'SM_Tree_Tilia_B')), q, any_way(), rnd.uniform(1.0, 1.2))
                    taken.append((q, 1.2))
                    break
            else:
                lost += 1
    kinds = {'P': ('SM_Tree_Platanus_A', 0.75, 1.0), 'C': ('SM_Tree_Cedrus_A', 0.75, 1.0), 'T': ('SM_Tree_Tilia_A', 0.8, 1.1)}
    for px, py, kind in BIG:
        p = list(air(px, py))
        for _ in range(60):  # off the paths and the buildings
            push = [0.0, 0.0]
            for w, pts, _m in PATHS:
                for u, v in zip(pts, pts[1:]):
                    push = away(p, u, v, w / 2 + 0.9, push)
            if push == [0.0, 0.0]:
                break
            p = [p[0] + push[0] * 0.5, p[1] + push[1] * 0.5]
        name, lo, hi = kinds[kind]
        if free(p, 1.0, 2.2):
            put(name, p, any_way(), rnd.uniform(lo, hi))
            taken.append((p, 1.5))
        else:
            lost += 1
    print('   trees without room:', lost)
    # the clipped hedge between the lawns of the villa and the strip along the wall
    for x0, x1, y0, y1 in ((14.5, 55.5, -38.7, -37.9), (-53.5, -28.5, -37.5, -39.5)):
        n = int((x1 - x0) / 1.75)
        for i in range(n):
            t = (i + 0.5) / n
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            if free(p, 0.9, 0.5):
                put('SM_Hedge_Park', p, (0, -1), rnd.uniform(0.78, 0.86))
    # flowering bushes: at the foot of the villa, between the two stairs
    for x, y in [(-2.0, -4.3), (0.0, -4.4), (2.0, -4.3)] + [(s * u, v) for s in (-1, 1) for u, v in ((10.5, 0.9), (12.4, 0.9), (14.2, 0.9), (18.5, 7.5), (20.6, 7.5), (22.7, 7.5), (24.6, 7.5))]:
        put('SM_Hedge_Park', (x, y), (0, -1), rnd.uniform(0.4, 0.52))
    return out


PLAYS = [[(x - 5, y - 4), (x + 5, y - 4), (x + 5, y + 4), (x - 5, y + 4)] for x, y in (loc((720.5, 1449.0)), loc((790.5, 1588.0)))]


# ---------------------------------------------------------------- checks

def check(models, things):
    """Walks every path of the map through the UCX_ shapes and the trees; climbs the stairs of the villa."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for a in models:
        for i, o in enumerate(a._objects(False)):
            me, n = o.data, len(verts)
            if i:
                verts += [v.co.copy() for v in me.vertices]
                faces += [[n + k for k in f.vertices] for f in me.polygons]
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
    tree = BVHTree.FromPolygons(verts, faces)
    trunks = [loc((r[0] + O[0], r[1] + O[1])) for k, rows in things.items() if 'Tree' in k for r in rows]
    s = STAIR
    x = s['land'] + s['wide'] / 2
    ways = [('path %d' % k, pts) for k, (_w, pts, _m) in enumerate(PATHS)]
    ways += [('stairs %+d' % k, [(k * x, -7.0), (k * x, -s['deep'] / 2), (0, -s['deep'] / 2)]) for k in (-1, 1)]
    ways += [('from the street', [(MAIN[0] - 1.5, MAIN[1] - 5), (MAIN[0], MAIN[1] + 6)])]
    bad = []
    for name, pts in ways:
        z = 0.05
        for p, q in zip(pts, pts[1:]):
            n = max(1, int(math.dist(p, q) / 0.15))
            u = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n + 1):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                hit = tree.ray_cast(at, Vector((0, 0, -1)), 0.9)[0]
                if edge_dist(at[:2], VILLA) < 1.6:
                    continue  # it ends at a door
                if hit is None and inside(at[:2], PARK) and edge_dist(at[:2], PARK) > 2.5:  # nearer: the city's own ground
                    bad.append((name, 'no floor', at[:2]))
                    break
                z = hit.z if hit else 0.0
                block = [h for h in (0.5, 1.0, 1.7) for d in (Vector((-u.y, u.x, 0)), Vector((u.y, -u.x, 0)), u)
                         if tree.ray_cast(Vector((at.x, at.y, z + h)), d, 0.36)[0] is not None]
                if block or any(math.dist(at[:2], t) < 0.75 for t in trunks):
                    bad.append((name, 'blocked', tuple(round(v, 1) for v in at[:2])))
                    break
    assert not bad, '\n'.join(str(b) for b in bad)
    print('   {} ways open'.format(len(ways)))


def placement(names, things):
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    at = [round(C[0] - O[0], 2), round(C[1] - O[1], 2)]
    for name in names:
        old['landmarks'][name] = dict(at=at, front=[round(v, 4) for v in FRONT])
    old['landmarks']['SM_Parco_Rignon'].update(hides='Landmarks_Rignon', replacesLandmarks=['rignon', 'villaAmoretti'])
    ring = [[round(p[0] - O[0], 1), round(p[1] - O[1], 1)] for p in RIGNON['outer']]
    old['props']['SM_Parco_Rignon'] = dict(instead=ring, instances=things)
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Villa': ((0, 4, 7.0), (-3, -42, 2.6), 26),
    'Villa_Side': ((14, 8, 6), (46, -20, 2.2), 26),
    'Stairs': ((0, -1, 3.2), (-11, -15, 2.4), 28),
    'Gate': ((GATE[0], WALL_Y, 2.2), (-1.2, -63, 1.7), 24),
    'Arancera': ((66, -15, 2.4), (36, -13, 1.9), 24),
    'Entrance': ((-1.0, -166, 1.8), (-3.0, -187, 1.8), 24),
    'Incontro': ((-23, -160, 2.6), (-6, -170, 1.8), 24),
    'Centomila': ((60, -180, 3), (38, -158, 6), 24),
    'Carousel': ((-29, -58, 2.2), (-15, -73, 1.8), 28),
    'Library': ((-6, 42, 3), (-44, 30, 5), 24),
    'Above': ((0, -12, 0), (-95, -150, 120), 26),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    models = [park(), villa(), arancera(), houses()]
    import rignon_inside
    models.append(rignon_inside.build(sys.modules[__name__]))
    things = props()
    draft = 'draft' in args  # small pictures of the rooms, nothing written
    if not draft:
        check(models, things)
    rignon_inside.check(models)
    print('  ', models[-1].name, sum(len(f.verts) - 2 for f in models[-1].bm.faces), 'triangles,', len(models[-1].ucx), 'collision shapes')
    if draft:
        for m in models:
            m.place()
        rignon_inside.pictures([v for v in args if v != 'draft'], True)
        return
    if not args or 'none' in args:
        for m in models:
            m.export()
        placement([m.name for m in models], things)
        rignon_inside.placement()
    for m in models:
        m.place()
    if not args or 'none' in args:
        nt.save('Parco_Rignon')
        nt.write_qa('A7_Parco_Rignon', models)
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, -30), ground=False)
    for name, (target, eye, lens) in VIEWS.items():
        if (not args or name in args) and 'none' not in args:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Parco_Rignon_{}.jpg'.format(name), (1200, 800), 20)


if __name__ == '__main__':
    main()
