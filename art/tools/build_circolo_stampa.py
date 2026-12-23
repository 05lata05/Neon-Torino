"""Circolo della Stampa Sporting, corso Agnelli 45 (ROADMAP-ART.md, box A7): club house, indoor courts, brick tennis
stadium, clay courts, outdoor pool, changing rooms, pitches, trees. Run from the repository root:
    blender --background --python art/tools/build_circolo_stampa.py       (-- View [View]: only those pictures)
    node tools/export_gltf.mjs                          (afterwards: hides the generated volumes, opens the ground)

What is real (sources in art/refs/README.md): the grounds, the footprints of all the buildings, the pitches, the padel
court, the paths and the two gates are OpenStreetMap ways; the clay courts, the pool, the trees, the car park, the roofs
come from the aerial photos of Regione Piemonte (2010) and Geoportale Nazionale (2012); the look comes from photos,
looked at and never copied: the white club house of Domenico Morelli with its tiled hip roofs, the steel canopy, steps,
glazed doors, round windows and palms of the entrance, the glazed restaurant with round columns, the indoor courts with
steel trusses and translucent roof, the brick stadium with grass on its tiers, retaining walls and radial stairs, the
pool with its lanes and light blue diving tower, the row of copper beeches, the horseshoe of changing rooms, the poplars.

Invented, because no source gives it: all heights (counted on photos), how deep the stadium lies (floor 2.9 m below the
street, rim 2.7 m above), the depth of the pool (1.25 m everywhere, so one can walk through it), the inside of the club
house (one hall with desk, bar and tables; the wings are closed), the doors between the two indoor halls and that all
doors and gates stand open, the inside of the air dome, the summer layout (in winter three more domes cover the courts),
the position of gates, benches, umbrellas, floodlights, lamps and hedges, the walls along the other sides. The rim path
of the stadium and its banks are regular; the real ones are cut by the paths. No sponsors, no advertising, no people.
It is a real private club: scenery only, never the target of a crime.

Frame: x along corso Agnelli towards the south-west, y away from the corso, z = 0 the street; the pivot is an arbitrary
point of the grounds. Trees, hedges, lamps, benches and cars are not in the meshes: art/placements.json (`props`).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
from mathutils.geometry import tessellate_polygon  # noqa: E402

import build_props  # noqa: E402
import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

CLUB, GROUNDS, STADIUM = 'SM_Circolo_Stampa_Club', 'SM_Circolo_Stampa_Grounds', 'SM_Circolo_Stampa_Stadium'
C = (40.0, 800.0)  # pivot [east, south]
A0 = math.radians(26.4)  # corso Agnelli
FRONT = (-math.cos(A0), -math.sin(A0))
ALONG = (FRONT[1], -FRONT[0])  # the model's +X

WHITE, GREY, BLACK, GREEN = 'M_Paint_White', 'M_Metal_Grey', 'M_Metal_Black', 'M_Metal_DarkGreen'
PLASTER, GLASS, TILES, FLAT = 'M_Plaster_White', 'M_Glass_Dark', 'M_RoofTiles_Coppi', 'M_Roof_Flat'
STONE, CONCRETE, BRICK, WOOD = 'M_Luserna_Stone', 'M_Concrete_Stadium', 'M_Brick_Turin', 'M_Wood_Bench'
GRASS, PATH, CUBES, SAND = 'M_Grass_Park', 'M_Asphalt_Sidewalk', 'M_Porphyry_Cobbles', 'M_Gravel_Park'
CLAY, TURF, HARD, HARD_IN = 'M_Clay_Court', 'M_Turf_Sport', 'M_Hard_Court_Blue', 'M_Hard_Court_Grey'
WIRE, SCREEN, POLY, LINE = 'M_Chain_Link', 'M_Windscreen_Green', 'M_Polycarbonate', 'M_Road_Paint_White'
SKY, LIGHT, BLUE, CREAM = 'M_Paint_Sky', 'M_Light_White', 'M_GTT_Blue', 'M_Plaster_Cream'

G, P, K = 0.06, 0.075, 0.09     # height of lawns, paths, courts (the city's areas and sidewalks lie below)
WALK = 0.08                     # the collision of the grounds
F0 = 0.65                       # floor of the club house
RING = [(229.4, -48.2), (248.9, 43.2), (-38.0, 104.0), (-39.0, 99.5), (-59.5, 104.7), (-62.8, 90.3), (-94.6, 97.9), (-175.5, 113.7),
        (-174.5, -48.7), (-39.1, -48.9), (-36.7, -45.0), (-30.5, -44.8), (-28.3, -48.5), (138.1, -48.7), (141.9, -45.1), (153.2, -45.1),
        (156.9, -48.9)]
POOL = (-55.7, -16.4, 22.2, 73.6)
# a point in each generated building the club takes the place of
REPLACES = [(-79, -15), (-148, -14), (19.3, 65), (-107, -14.7), (-79.1, 81), (-153, 50), (-146.4, 98), (-111.8, 91.3), (-108.8, 61.8), (192, -5.7)]


def world(x, y):
    """The model's x, y -> [east, south]."""
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def heading(x, y):
    """Direction (x, y) of the model -> degrees from east towards south."""
    e, s = ALONG[0] * x - FRONT[0] * y, ALONG[1] * x - FRONT[1] * y
    return round(math.degrees(math.atan2(s, e)) % 360, 1)


class Frame:
    """A rectangle's own axes: u along it, v across, `turn` degrees from the model's x."""

    def __init__(self, x, y, turn=0.0):
        self.o, self.turn = (x, y), turn
        self.c, self.s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def p(self, u, v):
        return self.o[0] + u * self.c - v * self.s, self.o[1] + u * self.s + v * self.c

    def rect(self, u0, u1, v0, v1):
        return [self.p(u0, v0), self.p(u1, v0), self.p(u1, v1), self.p(u0, v1)]


ST = Frame(191.9, -5.4, 38.1)                       # stadium
FIVE = Frame(199.1, 40.5, -12.65)                   # five-a-side pitch
EAST = [Frame(-146.7, 98.5, -10.6), Frame(-110.15, 91.7, -10.4)]
BASKET = Frame(-18.4, 89.8, -11.5)
PADEL = Frame(144.2, 48.0, -1.0)
DOME = (-125.5, -91.0, 42.6, 78.6)
HALL1, HALL2 = (-165.7, -131.5, -41.8, 7.5), (-131.5, -90.5, -41.8, 7.5)
# clay courts: (x0, x1, y0, y1), the axis of the courts, their centres, the gates
CLAYS = [
    ((-171.4, -135.4, 20.0, 81.0), 'x', [(-153.3, 29.5), (-153.3, 50.7), (-153.3, 71.6)], [(-155.0, 20.0), (-135.4, 60.8)]),
    ((-125.0, -88.4, 22.9, 40.4), 'x', [(-106.7, 31.6)], [(-107.4, 22.9)]),
    ((29.2, 47.5, -23.0, 14.5), 'y', [(38.3, -4.2)], [(38.3, 14.5)]),
    ((51.3, 88.0, -43.3, 14.5), 'x', [(69.6, 4.2), (69.6, -14.2), (69.6, -32.5)], [(58.0, 14.5), (51.3, -23.4)]),
    ((91.7, 131.7, -9.2, 12.5), 'x', [(111.7, 1.6)], [(100.0, 12.5)]),
    ((91.7, 131.7, -38.0, -17.2), 'x', [(111.7, -27.6)], [(91.7, -20.0)]),
    ((92.5, 131.7, 20.4, 58.3), 'x', [(112.0, 48.9), (112.0, 30.2)], [(100.0, 20.4)]),
]
PATHS = [
    (3.0, [(-36, 13.2), (-19.9, 13.2), (-10.9, 14.6), (0.8, 17.2), (11.7, 19.6), (21.5, 19.0), (49, 17.6), (135, 17.2), (146, 17.7), (158, 18.6)]),
    (4.0, [(-36, 13.4), (-55, 13.4), (-64, 10.6), (-86, 10.8), (-131, 12.2), (-173, 12.4)]),
    (2.0, [(49.4, 17.6), (49.4, -45.5)]),
    (2.0, [(89.8, 17.2), (89.8, -45)]),
    (3.4, [(147.6, -46.0), (149, -38), (152.5, -26), (152.2, -8), (152.5, 4), (150, 17.5)]),   # from the second gate
    (2.4, [(158, 18.6), (168, 25.0), (173.5, 32.5), (174.6, 52), (178, 56.5)]),
    (2.4, [(152.4, -18), (163, -31.5), (176, -41.5), (192, -43.6), (206, -39.6), (222, -27), (229, -14)]),  # round the stadium
    (2.4, [(-130.2, 12.2), (-130.2, 84.5), (-128.4, 88)]),   # between the copper beeches
    (2.2, [(-155, 12.4), (-155, 20)]),
    (2.2, [(-107.4, 12.0), (-107.4, 23)]),
    (3.0, [(-87.5, 11), (-87.0, 40), (-89.0, 62), (-80.0, 64.5), (-71, 62)]),
    (2.2, [(-9.5, 62), (4, 64.5), (9, 64.5)]),
    (2.4, [(-9.5, 79.5), (12, 86.5), (20, 80), (24.4, 66), (22.4, 19)]),
    (2.4, [(-14, 13.8), (-10.3, 30)]),
    (2.4, [(-98, -48), (-98, -42)]),
    (2.0, [(163, 15.0), (165.3, 16.1)]),
]
POLES = [(-134.9, 40.2), (-134.9, 61.2), (-172.0, 40.2), (-172.0, 61.2), (-126.0, 21.9), (-87.9, 41.4), (48.5, 13.0), (48.5, -21.5),
         (50.4, -6.0), (88.9, -6.0), (88.9, -24.5), (90.8, 14.0), (132.7, 13.4), (132.7, -16.4), (132.5, 39.6), (91.6, 39.6), (22.7, 45.0),
         (89.2, 64.0), (155.5, 41.5), (155.5, 55.0), (170.5, 57.5), (-16.5, 81.5)]


# ---- pieces ----

def face(a, pts, out, mat, uvs=None):
    """Flat polygon that looks towards `out`."""
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[1]))
    good = n.dot(Vector(out)) > 0
    a.quad(pts if good else pts[::-1], mat, uvs=(uvs if good else uvs[::-1]) if uvs else None)


def flat(a, ring, z, mat, down=False):
    face(a, [(*p, z) for p in ring], (0, 0, -1 if down else 1), mat)


def sheet(a, rings, z, mat):
    """Horizontal area with holes, facing up."""
    pts = [p for r in rings for p in r]
    for t in tessellate_polygon([[Vector((*p, 0)) for p in r] for r in rings]):
        flat(a, [pts[i] for i in t], z, mat)


def skirt(a, ring, z, mat):
    """The low sides of an area that lies on the lawn."""
    for p, q in zip(ring, ring[1:] + ring[:1]):
        a.quad([(*p, 0.03), (*q, 0.03), (*q, z), (*p, z)], mat, both=True)


def span(a, x, y, z, mat, solid=False, bevel=0.0):
    """Box from its limits."""
    size = [abs(v[1] - v[0]) for v in (x, y, z)]
    at = [(v[0] + v[1]) / 2 for v in (x, y, z)]
    if mat:
        a.box(size, at, mat, bevel=bevel)
    if solid:
        a.collide(size, at)


def bar(a, p, q, z0, z1, w, mat, solid=False):
    """Upright board from p to q, w thick."""
    d = math.dist(p, q)
    if d < 1e-3:
        return
    if mat:
        a.box((d, w, z1 - z0), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (z0 + z1) / 2), mat, rot=(0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))))
    if solid:
        n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
        a.collide_hull([(r[0] + s * n[0], r[1] + s * n[1], z) for r in (p, q) for s in (1, -1) for z in (z0, z1)])


def block(a, ring, z0, z1, wall, roof=None, solid=True):
    """Convex or curved volume: walls, flat top."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1]))
    for p, q in zip(ring, ring[1:] + ring[:1]):
        out = ((q[1] - p[1]) * area, -(q[0] - p[0]) * area, 0)
        face(a, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)], out, wall)
    sheet(a, [ring], z1, roof or wall)
    if solid:
        a.collide_hull([(*p, z) for p in ring for z in (z0, z1)])


def stroke(a, fr, p, q, z, w=0.05, mat=LINE):
    """Painted line between two points of a frame."""
    d = math.dist(p, q)
    n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
    flat(a, [fr.p(p[0] + n[0], p[1] + n[1]), fr.p(q[0] + n[0], q[1] + n[1]), fr.p(q[0] - n[0], q[1] - n[1]), fr.p(p[0] - n[0], p[1] - n[1])], z, mat)


def arc(a, fr, o, r, a0, a1, z, w=0.05, n=16):
    pts = [(o[0] + r * math.cos(a0 + (a1 - a0) * i / n), o[1] + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        stroke(a, fr, p, q, z, w)


def outline(a, fr, hu, hv, z, w=0.05):
    for s in (-1, 1):
        stroke(a, fr, (-hu - w / 2, s * hv), (hu + w / 2, s * hv), z, w)
        stroke(a, fr, (s * hu, -hv), (s * hu, hv), z, w)


def wire(a, p, q, z0, z1):
    """Panel of wire mesh (one quad; the texture cuts it)."""
    d = math.dist(p, q)
    a.quad([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], WIRE, uvs=[(0, z0), (d, z0), (d, z1), (0, z1)])


def fence(a, pts, gates=(), h=3.2, screen=2.0, closed=True, gap=1.5, screened=None):
    """Green posts, rails and wire mesh; windscreen cloth up to `screen` on the sides in `screened` (all when None).
    A gate is a gap with its leaf open."""
    for k, (p, q) in enumerate(zip(pts, pts[1:] + pts[:1]) if closed else zip(pts, pts[1:])):
        d = math.dist(p, q)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)

        def at(t):
            return p[0] + u[0] * t, p[1] + u[1] * t
        cuts = []
        for g in gates:
            t = (g[0] - p[0]) * u[0] + (g[1] - p[1]) * u[1]
            if 0 < t < d and math.dist(at(t), g) < 0.6:
                cuts.append((t - gap / 2, t + gap / 2))
        runs, t0 = [], 0.0
        for c in sorted(cuts) + [(d, d)]:
            runs.append((t0, c[0]))
            t0 = c[1]
        for t0, t1 in runs:
            if t1 - t0 < 0.05:
                continue
            n = max(1, round((t1 - t0) / 3.0))
            for i in range(n + 1):
                x, y = at(t0 + (t1 - t0) * i / n)
                a.cyl(0.03, h, (x, y, h / 2), GREEN, seg=6)
            for z in (0.12, h - 0.03):
                bar(a, at(t0), at(t1), z - 0.02, z + 0.02, 0.04, GREEN)
            wire(a, at(t0), at(t1), 0.1, h)
            if screen and (screened is None or k in screened):
                bar(a, at(t0 + 0.05), at(t1 - 0.05), 0.15, screen, 0.02, SCREEN)
            bar(a, at(t0), at(t1), 0, h, 0.12, None, True)
        for t0, t1 in cuts:
            bar(a, at(t0), at(t1), 2.2, 2.26, 0.05, GREEN)
            wire(a, at(t0), at(t1), 2.2, h)
            bar(a, at(t0), at(t1), h - 0.05, h - 0.01, 0.04, GREEN)
            m = at(t1 + 0.08)  # the leaf, folded back against the fence
            e = at(t1 + 0.08 + gap * 0.9)
            o = (-u[1] * 0.12, u[0] * 0.12)
            m, e = (m[0] + o[0], m[1] + o[1]), (e[0] + o[0], e[1] + o[1])
            wire(a, m, e, 0.15, 2.1)
            for z in (0.15, 1.1, 2.1):
                bar(a, m, e, z - 0.02, z + 0.02, 0.03, GREEN)


def tennis(a, fr, z, net=True, chair=True):
    """Lines, net, umpire's chair. u along the court."""
    hu, hd, hs = 11.885, 5.485, 4.115
    outline(a, fr, hu, hd, z)
    for s in (-1, 1):
        stroke(a, fr, (-hu, s * hs), (hu, s * hs), z + 0.0005)
        stroke(a, fr, (s * 6.4, -hs), (s * 6.4, hs), z + 0.001)
        stroke(a, fr, (s * hu, 0), (s * (hu - 0.15), 0), z + 0.001)
    stroke(a, fr, (-6.4, 0), (6.4, 0), z + 0.0015)
    if net:
        for s in (-1, 1):
            a.cyl(0.04, 1.1, (*fr.p(0, s * 6.4), z + 0.55), GREEN, seg=8)
        wire(a, fr.p(0, -6.4), fr.p(0, 6.4), z + 0.05, z + 0.93)
        bar(a, fr.p(0, -6.4), fr.p(0, 6.4), z + 0.91, z + 0.99, 0.03, WHITE)
        bar(a, fr.p(0.0, -0.03), fr.p(0.0, 0.03), z, z + 0.92, 0.012, WHITE)
        bar(a, fr.p(0, -6.45), fr.p(0, 6.45), z, z + 1.0, 0.08, None, True)
    if chair:
        for du in (-0.3, 0.3):
            for dv in (-0.35, 0.35):
                a.tube([(*fr.p(du, 7.5 + dv * 1.5), z), (*fr.p(du * 0.8, 7.5 + dv * 0.7), z + 1.8)], 0.02, GREEN, seg=5)
        for i in range(1, 5):
            bar(a, fr.p(-0.27, 7.5 - 0.35 * (1.5 - 0.17 * i)), fr.p(0.27, 7.5 - 0.35 * (1.5 - 0.17 * i)), z + 0.36 * i, z + 0.36 * i + 0.03, 0.05, GREEN)
        flat(a, fr.rect(-0.3, 0.3, 7.25, 7.8), z + 1.82, WOOD)
        bar(a, fr.p(-0.3, 7.8), fr.p(0.3, 7.8), z + 1.8, z + 2.35, 0.03, WOOD)
        bar(a, fr.p(-0.3, 7.5), fr.p(0.3, 7.5), z, z + 1.8, 0.7, None, True)
        for s in (-1, 1):  # the players' benches
            bench(a, fr, s * 2.2, 7.6, z)


def bench(a, fr, u, v, z, w=1.5):
    for dv in (-0.12, 0.0, 0.12):
        bar(a, fr.p(u - w / 2, v + dv), fr.p(u + w / 2, v + dv), z + 0.42, z + 0.45, 0.1, GREEN)
    for k in (0.62, 0.78):
        bar(a, fr.p(u - w / 2, v + 0.22), fr.p(u + w / 2, v + 0.22), z + k, z + k + 0.1, 0.03, GREEN)
    for s in (-1, 1):
        bar(a, fr.p(u + s * w * 0.4, v - 0.18), fr.p(u + s * w * 0.4, v + 0.22), z, z + 0.42, 0.04, BLACK)
        bar(a, fr.p(u + s * w * 0.4, v + 0.2), fr.p(u + s * w * 0.4, v + 0.24), z + 0.42, z + 0.88, 0.04, BLACK)
    bar(a, fr.p(u - w / 2, v), fr.p(u + w / 2, v), z, z + 0.85, 0.44, None, True)


def umbrella(a, x, y, z, r=1.5, h=2.4, cloth=WHITE):
    a.cyl(0.03, h, (x, y, z + h / 2), GREY, seg=6)
    a.lathe([(r, h - 0.45), (r * 0.5, h - 0.15), (0, h + 0.05)], (x, y, z), cloth, seg=8)
    a.lathe([(0, h + 0.03), (r * 0.5, h - 0.17), (r, h - 0.47)], (x, y, z), cloth, seg=8)
    a.cyl(0.25, 0.08, (x, y, z + 0.04), CONCRETE, seg=10)


def table(a, x, y, z, turn=0.0, chairs=4, top=WOOD):
    a.cyl(0.4, 0.04, (x, y, z + 0.74), top, seg=14)
    a.cyl(0.03, 0.72, (x, y, z + 0.36), BLACK, seg=6)
    a.cyl(0.22, 0.02, (x, y, z + 0.01), BLACK, seg=10)
    a.collide((0.7, 0.7, 0.76), (x, y, z + 0.38))
    for k in range(chairs):
        t = turn + k * 2 * math.pi / chairs
        f = Frame(x + 0.72 * math.cos(t), y + 0.72 * math.sin(t), math.degrees(t))
        bar(a, f.p(-0.2, 0), f.p(0.2, 0), z + 0.44, z + 0.47, 0.42, BLACK)
        bar(a, f.p(0.2, -0.2), f.p(0.2, 0.2), z + 0.47, z + 0.82, 0.025, BLACK)
        for du in (-0.17, 0.17):
            for dv in (-0.17, 0.17):
                a.cyl(0.012, 0.44, (*f.p(du, dv), z + 0.22), BLACK, seg=4, cap=False)


def lounger(a, x, y, z, turn):
    f = Frame(x, y, turn)
    bar(a, f.p(-0.95, 0), f.p(0.35, 0), z + 0.28, z + 0.33, 0.62, WHITE)
    b = [(*f.p(0.35, s), z + 0.3) for s in (-0.31, 0.31)] + [(*f.p(0.9, s), z + 0.72) for s in (0.31, -0.31)]
    a.quad(b, WHITE, both=True)
    for u in (-0.8, 0.25):
        bar(a, f.p(u, -0.28), f.p(u, 0.28), z, z + 0.28, 0.04, WHITE)


def pole(a, x, y, look, h=9.0):
    """Floodlight: `look` is where its two lamps aim."""
    a.lathe([(0.16, 0), (0.16, 0.05), (0.10, 0.08), (0.06, h), (0, h + 0.02)], (x, y, 0), GREY, seg=10)
    f = Frame(x, y, math.degrees(math.atan2(look[1] - y, look[0] - x)))
    bar(a, f.p(0, -0.7), f.p(0, 0.7), h - 0.15, h - 0.07, 0.08, GREY)
    for v in (-0.5, 0.5):
        bar(a, f.p(0.05, v), f.p(0.3, v), h - 0.42, h - 0.12, 0.5, BLACK)
        bar(a, f.p(0.3, v), f.p(0.315, v), h - 0.39, h - 0.15, 0.44, LIGHT)
    a.collide((0.24, 0.24, h), (x, y, h / 2))


def hip(a, x0, x1, y0, y1, z, pitch=20.0, over=0.5, drop=0.0):
    """Hipped roof of tiles over a rectangle, with its eaves."""
    x0, x1, y0, y1 = x0 - over, x1 + over, y0 - over, y1 + over
    half = min(x1 - x0, y1 - y0) / 2
    top = z + half * math.tan(math.radians(pitch)) - drop
    z -= drop
    if x1 - x0 >= y1 - y0:
        r0, r1 = (x0 + half, (y0 + y1) / 2, top), (x1 - half, (y0 + y1) / 2, top)
    else:
        r0, r1 = ((x0 + x1) / 2, y0 + half, top), ((x0 + x1) / 2, y1 - half, top)
    a0, b0, c0, d0 = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    slope = half / math.cos(math.radians(pitch))
    sides = ([a0, b0, r1, r0], [c0, d0, r0, r1], [b0, c0, r1], [d0, a0, r0]) if x1 - x0 >= y1 - y0 else \
            ([b0, c0, r1, r0], [d0, a0, r0, r1], [a0, b0, r0], [c0, d0, r1])
    for s in sides:
        p, q = Vector(s[0]), Vector(s[1])
        u = (q - p).normalized()
        uvs = [((Vector(v) - p).dot(u), 0 if i < 2 else slope) for i, v in enumerate(s)]
        face(a, s, (0, 0, 1), TILES, uvs)
    flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z - 0.16, PLASTER, down=True)
    for p, q in ((a0, b0), (b0, c0), (c0, d0), (d0, a0)):
        out = (q[1] - p[1], p[0] - q[0], 0)
        face(a, [(p[0], p[1], z - 0.16), (q[0], q[1], z - 0.16), q, p], out, PLASTER)
    a.tube([r0, r1], 0.11, TILES, seg=6)


def wall(a, p, q, z0, z1, holes=(), out=PLASTER, inner=None, t=0.3, solid=True):
    """Wall from p to q, outside on the right hand. holes: (s0, s1, bottom, top, kind, panes across, panes up); kinds:
    'window' dark glass, 'glazed' only the frame (one sees through), 'door' open."""
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    n = (u[1], -u[0])

    def at(s, z, o=0.0):
        return p[0] + u[0] * s + n[0] * o, p[1] + u[1] * s + n[1] * o, z
    zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
    for lo, hi in zip(zs, zs[1:]):
        row = sorted((h[0], h[1]) for h in holes if h[2] < hi - 1e-6 and h[3] > lo + 1e-6)
        s = 0.0
        for b, e in row + [(d, d)]:
            if b - s > 1e-6:
                face(a, [at(s, lo), at(b, lo), at(b, hi), at(s, hi)], (*n, 0), out)
                if inner:
                    face(a, [at(s, lo, -t), at(b, lo, -t), at(b, hi, -t), at(s, hi, -t)], (-n[0], -n[1], 0), inner)
            s = e
    for s0, s1, b, e, kind, nx, nz in holes:
        deep = t if inner else 0.2
        side = CREAM if kind != 'window' else out
        for s, o in ((s0, 1), (s1, -1)):
            face(a, [at(s, b), at(s, e), at(s, e, -deep), at(s, b, -deep)], (u[0] * o, u[1] * o, 0), side)
        face(a, [at(s0, e), at(s1, e), at(s1, e, -deep), at(s0, e, -deep)], (0, 0, -1), side)
        face(a, [at(s0, b), at(s1, b), at(s1, b, -deep), at(s0, b, -deep)], (0, 0, 1), STONE)
        o = -deep * 0.55
        frame = BLACK if kind == 'glazed' and nz > 2 else WHITE
        if kind == 'window':
            face(a, [at(s0, b, o), at(s1, b, o), at(s1, e, o), at(s0, e, o)], (*n, 0), GLASS)
            bar(a, at(s0 - 0.08, 0, 0.03)[:2], at(s1 + 0.08, 0, 0.03)[:2], b - 0.06, b, 0.12, STONE)
        for i in range(nx + 1):
            if kind == 'door' and 0 < i < nx:
                continue
            s = s0 + 0.03 + (s1 - s0 - 0.06) * i / nx
            bar(a, at(s - 0.03, 0, o)[:2], at(s + 0.03, 0, o)[:2], b, e, 0.07, frame)
        for i in range(nz + 1):
            if kind == 'door' and i < nz:
                continue
            z = b + 0.03 + (e - b - 0.06) * i / nz
            bar(a, at(s0, 0, o)[:2], at(s1, 0, o)[:2], z - 0.03, z + 0.03, 0.06, frame)
        if kind == 'door':  # the two leaves, open outwards
            w = (s1 - s0) / 2 - 0.04
            for s in (s0 + 0.04, s1 - 0.04):
                for k in (0.0, w):
                    bar(a, at(s - 0.03, 0, k + 0.03)[:2], at(s + 0.03, 0, k + 0.03)[:2], b + 0.02, e - 0.08, 0.06, frame)
                for z in (b + 0.05, b + 0.95, e - 0.12):
                    bar(a, at(s, 0, 0.0)[:2], at(s, 0, w)[:2], z - 0.04, z + 0.04, 0.05, frame)
    if solid:
        s, half = 0.0, -t / 2
        for h in sorted(h for h in holes if h[4] == 'door') + [(d, d, 0, 0)]:
            bar(a, at(s, 0, half)[:2], at(h[0], 0, half)[:2], z0, z1, t, None, True)
            if h[0] < d:
                bar(a, at(h[0], 0, half)[:2], at(h[1], 0, half)[:2], h[3], z1, t, None, True)
            s = h[1]


# ---- the club house ----

def windows(length, count, w, b, e, kind='window', nx=2, nz=2, start=0.0):
    """`count` equal windows spread over a wall."""
    step = length / count
    return [(start + step * (i + 0.5) - w / 2, start + step * (i + 0.5) + w / 2, b, e, kind, nx, nz) for i in range(count)]


def club_house(a):
    X = (-56.7, -43.6, -24.9, -12.6)
    F1, EAVES = 4.25, 7.4
    # ground floor, anticlockwise from the north wing
    wall(a, (X[0], -18.2), (X[1], -18.2), 0, F1, windows(13.1, 3, 1.7, 1.6, 3.0))
    wall(a, (X[1], -18.2), (X[1], -12.9), 0, F1, windows(5.3, 1, 1.6, 1.6, 3.0))
    m = -34.25 - X[1]  # the entrance: glazed screen 7 m wide with two open doors in the middle
    screen = [(m - 3.6, m - 1.25, F0, 3.35, 'glazed', 2, 2), (m - 1.05, m + 1.05, F0, 3.35, 'door', 2, 1), (m + 1.25, m + 3.6, F0, 3.35, 'glazed', 2, 2)]
    wall(a, (X[1], -12.9), (X[2], -12.9), 0, F1, screen, inner=CREAM)
    wall(a, (X[2], -12.9), (X[2], -24.4), 0, F1, windows(11.5, 2, 1.6, 1.6, 3.0))
    wall(a, (X[2], -24.4), (X[3], -24.4), 0, F1, windows(12.3, 3, 1.7, 1.6, 3.0))
    wall(a, (X[3], -24.4), (X[3], 7.5), 0, F1, windows(23.0, 5, 1.8, 1.6, 3.0) + windows(8.9, 2, 2.6, 1.4, 3.3, 'glazed', 3, 2, 23.0), inner=CREAM)
    # the restaurant towards the pool: dark frames from floor to ceiling, doors in two bays
    big = []
    for i in range(10):
        s0 = 0.5 + 4.33 * i
        if i in (3, 6):
            big += [(s0, s0 + 1.0, F0, 3.6, 'glazed', 1, 3), (s0 + 1.1, s0 + 2.9, F0, 3.6, 'door', 2, 1), (s0 + 3.0, s0 + 4.0, F0, 3.6, 'glazed', 1, 3)]
        else:
            big.append((s0, s0 + 4.0, F0, 3.6, 'glazed', 4, 3))
    wall(a, (X[3], 7.5), (X[0], 7.5), 0, F1, big, inner=CREAM)
    wall(a, (X[0], 7.5), (X[0], 1.1), 0, F1, windows(6.4, 1, 3.6, 1.4, 3.3, 'glazed', 3, 2), inner=CREAM)
    # closed rooms; the walls of the hall towards them
    span(a, (X[0], X[1]), (-18.2, -1.4), (0, F1), None, True)
    span(a, (X[2], X[3]), (-24.4, -1.4), (0, F1), None, True)
    for p, q, out in (((X[1], -12.6), (X[1], -1.4), (1, 0, 0)), ((X[2], -12.6), (X[2], -1.4), (-1, 0, 0)),
                      ((X[0], -1.4), (X[1], -1.4), (0, 1, 0)), ((X[2], -1.4), (X[3], -1.4), (0, 1, 0)), ((X[0] + 0.3, -1.4), (X[0] + 0.3, 1.1), (1, 0, 0))):
        face(a, [(*p, F0), (*q, F0), (*q, 3.95), (*p, 3.95)], out, CREAM)
    span(a, (X[0], X[0] + 0.3), (-1.4, 1.1), (0, F1), None, True)
    # floor, ceiling
    for x, y in (((X[1], X[2]), (-12.6, -1.4)), ((X[0] + 0.3, X[3] - 0.3), (-1.4, 7.2))):
        flat(a, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], F0, STONE if y[0] < -2 else WOOD)
        flat(a, [(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], 3.95, PLASTER, down=True)
        span(a, x, (y[0] - 0.3 if y[0] < -2 else y[0], y[1] if y[0] < -2 else 7.5), (0, F0), None, True)  # with the thresholds
        for i in range(max(2, int((x[1] - x[0]) / 4.4))):
            for yy in ((-9.5, -4.5) if y[0] < -2 else (0.8, 5.0)):
                n = max(2, int((x[1] - x[0]) / 4.4))
                a.cyl(0.16, 0.03, (x[0] + (x[1] - x[0]) * (i + 0.5) / n, yy, 3.935), LIGHT, seg=12)
    for x in (-40.5, -34.25, -28.0):  # columns between hall and restaurant
        a.cyl(0.24, 3.3, (x, -1.4, F0 + 1.65), CONCRETE, seg=18)
        a.collide((0.42, 0.42, 3.3), (x, -1.4, F0 + 1.65))
    # reception desk, bar counter with shelves, sofas, tables
    span(a, (-42.6, -41.6), (-10.5, -5.0), (F0, F0 + 1.08), WOOD, True)
    span(a, (-42.7, -41.5), (-10.6, -4.9), (F0 + 1.08, F0 + 1.12), BLACK)
    span(a, (X[1], X[1] + 0.35), (-10.5, -5.0), (F0 + 1.2, F0 + 2.6), WOOD)
    text(a, 'SPORTING', 0.42, (X[1] + 0.37, -7.75, F0 + 2.85), (1, 0, 0), BLACK)
    span(a, (-26.6, -25.9), (-10.8, -3.2), (F0, F0 + 1.05), WOOD, True)
    span(a, (-26.7, -25.8), (-10.9, -3.1), (F0 + 1.05, F0 + 1.1), BLACK)
    for z in (1.0, 1.45, 1.9, 2.35):
        span(a, (X[2] - 0.32, X[2]), (-10.6, -3.4), (F0 + z, F0 + z + 0.04), WOOD)
        rnd = random.Random(int(z * 100))
        for i in range(24):
            h = rnd.uniform(0.2, 0.32)
            a.cyl(0.036, h, (X[2] - 0.16, -10.4 + 0.29 * i, F0 + z + 0.04 + h / 2), rnd.choice((GREEN, 'M_Paint_Red', GLASS, WHITE)), seg=6)
    for y in (-9.4, -7.6, -5.8, -4.2):
        a.cyl(0.17, 0.05, (-27.4, y, F0 + 0.75), BLACK, seg=10)
        a.cyl(0.025, 0.74, (-27.4, y, F0 + 0.37), GREY, seg=6)
    for x in (-39.6, -36.4):
        span(a, (x, x + 0.85), (-6.8, -4.6), (F0, F0 + 0.42), 'M_Cloth_Grey', True, 0.06)
        span(a, (x if x < -38 else x + 0.65, x + 0.2 if x < -38 else x + 0.85), (-6.8, -4.6), (F0 + 0.3, F0 + 0.82), 'M_Cloth_Grey', False, 0.05)
    rnd = random.Random(45)
    for i in range(9):
        x = -54.0 + 4.75 * i
        if min(abs(x - v) for v in (-34.3, -41.3, -28.3)) < 1.8:
            continue
        for y in (1.0, 4.4):
            table(a, x, y, F0, rnd.uniform(0, 1.5))
    # upper floor: long low windows, tiled hip roofs; flat roof over the restaurant
    up = [(-56.7, -18.2, windows(13.1, 4, 1.7, 5.3, 6.7)), (-43.6, -18.2, windows(5.3, 1, 2.6, 5.3, 6.5)), (-43.6, -12.9, windows(18.7, 5, 3.3, 5.35, 6.5, nx=3)),
          (-24.9, -12.9, windows(11.5, 3, 1.7, 5.3, 6.7)), (-24.9, -24.4, windows(12.3, 4, 1.7, 5.3, 6.7)), (-12.6, -24.4, windows(23.0, 7, 1.7, 5.3, 6.7)),
          (-12.6, -1.4, windows(44.1, 11, 2.1, 5.1, 6.7)), (-56.7, -1.4, windows(16.8, 5, 1.7, 5.3, 6.7))]
    for (x, y, h), (x1, y1, _h) in zip(up, up[1:] + up[:1]):
        wall(a, (x, y), (x1, y1), F1, EAVES, h, solid=False)
    span(a, (X[0], X[3]), (-12.9, -1.4), (F1, EAVES), None, True)
    for x0, x1, y in ((X[0], X[1], -18.2), (X[2], X[3], -24.4)):
        span(a, (x0, x1), (y, -12.9), (F1, EAVES), None, True)
        hip(a, x0, x1, y, -1.4, EAVES + 0.16)
    hip(a, -50.0, -18.7, -12.84, -1.46, EAVES + 0.16, drop=0.04)
    flat(a, [(X[0], -1.4), (X[3], -1.4), (X[3], 7.5), (X[0], 7.5)], F1, FLAT)
    span(a, (X[0], X[3]), (-12.9, 7.5), (3.95, F1), None, True)
    for p, q in (((X[3], -1.4), (X[3], 7.5)), ((X[3], 7.5), (X[0], 7.5)), ((X[0], 7.5), (X[0], -1.4))):
        bar(a, p, q, F1 - 0.05, F1 + 0.3, 0.32, PLASTER)
    # portico on round columns, terrace, steps to the garden
    span(a, (-48.0, -22.0), (7.5, 10.4), (3.75, 4.0), PLASTER, True)
    for i in range(7):
        a.cyl(0.21, 3.1, (-47.4 + 24.8 * i / 6, 10.0, F0 + 1.55), CONCRETE, seg=18)
        a.collide((0.36, 0.36, 3.1), (-47.4 + 24.8 * i / 6, 10.0, F0 + 1.55))
    span(a, (X[0], X[3]), (7.5, 11.0), (0, F0), STONE, True)
    stairs(a, (-42.0, -28.0), 11.0, 1, 4)
    stairs(a, (-52.5, -49.5), 11.0, 1, 4)
    for x0, x1 in ((X[0], -52.5), (-49.5, -42.0), (-28.0, X[3])):
        railing(a, (x0, 10.92), (x1, 10.92), F0)
    for x in (-54.6, -51.0, -20.0, -16.2):
        table(a, x, 9.2, F0, 0.6)
        umbrella(a, x, 9.2, F0, 1.4, 2.5)
    # entrance: landing, steps, canopy, round windows, palms, number
    span(a, (-39.4, -29.1), (-15.4, -12.9), (0, F0), STONE, True)
    stairs(a, (-39.4, -29.1), -15.4, -1, 4)
    for x in (-40.9, -27.6):
        porthole(a, x, -12.9, 2.35)
    canopy(a)
    for x in (-41.9, -26.6):
        span(a, (x - 0.8, x + 0.8), (-15.6, -13.6), (0, 0.4), STONE, True)
        palm(a, x, -14.6, 0.35, 4.6, int(-x))
    text(a, 'CIRCOLO DELLA STAMPA', 0.42, (-34.25, -12.88, 4.72), (0, -1, 0), BLACK)
    # the older north wing with its own tiled roof, and the low link
    X2 = (-83.4, -69.5)
    ring = [(X2[0], -36.8), (X2[1], -36.8), (X2[1], -6.0), (X2[0], -6.0)]
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        n = max(2, round(math.dist(p, q) / 3.4))
        wall(a, p, q, 0, 5.6, windows(math.dist(p, q), n, 1.5, 1.2, 2.7) + windows(math.dist(p, q), n, 1.5, 3.9, 5.1) if i != 2 else (), solid=False)
    span(a, X2, (-36.8, -6.0), (0, 5.6), None, True)
    hip(a, *X2, -36.8, -6.0, 5.76)
    link = [(-90.4, -6.0), (-56.7, -6.0), (-56.7, 1.1), (-90.4, 1.1)]
    wall(a, link[0], link[1], 0, 3.9, windows(7.0, 1, 2.4, 1.2, 2.7) + windows(12.8, 3, 2.2, 1.2, 2.7, start=20.9), solid=False)
    wall(a, link[2], link[3], 0, 3.9, windows(33.7, 9, 2.4, 1.1, 2.8), solid=False)
    flat(a, link, 3.7, FLAT)
    for p, q in zip(link, link[1:]):
        bar(a, p, q, 3.7, 3.95, 0.3, PLASTER)
    span(a, (-90.4, -56.7), (-6.0, 1.1), (0, 3.9), None, True)


def stairs(a, x, y, out, n, z=F0, low=0.06, tread=0.33):
    """Steps going down from height z at y towards `out` (+1 or -1)."""
    rise = (z - low) / (n + 1)
    for i in range(n):
        span(a, x, (y + out * tread * i, y + out * tread * (i + 1)), (0, z - rise * (i + 1)), STONE)
    end = y + out * (tread * n + 0.15)
    a.collide_hull([(v, w, h) for v in x for w, h in ((y, 0), (y, z), (end, 0), (end, low))])


def railing(a, p, q, z, h=1.0, mat=BLACK, step=0.13, solid=True):
    """Handrail, lower rail and upright bars."""
    d = math.dist(p, q)
    bar(a, p, q, z + h - 0.04, z + h, 0.05, mat)
    bar(a, p, q, z + 0.08, z + 0.11, 0.03, mat)
    n = max(1, int(d / step))
    for i in range(n + 1):
        t = i / n
        a.cyl(0.02 if i % 12 == 0 or i == n else 0.008, h, (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h / 2), mat, seg=4, cap=False)
    if solid:
        bar(a, p, q, z, z + h, 0.1, None, True)


def porthole(a, x, y, z):
    """Round window with its grid, in a wall that looks at the street."""
    a.cyl(0.66, 0.02, (x, y - 0.01, z), GLASS, axis='y', seg=28)
    ring = [(x + 0.68 * math.cos(k * math.pi / 14), y - 0.03, z + 0.68 * math.sin(k * math.pi / 14)) for k in range(28)]
    a.tube(ring, 0.05, CREAM, seg=6, closed=True)
    for k in (-0.4, -0.13, 0.13, 0.4):
        r = math.sqrt(0.66 ** 2 - k * k)
        span(a, (x + k - 0.012, x + k + 0.012), (y - 0.05, y - 0.025), (z - r, z + r), BLACK)
        span(a, (x - r, x + r), (y - 0.05, y - 0.025), (z + k - 0.012, z + k + 0.012), BLACK)


def canopy(a):
    """Light steel canopy of 2021: slim posts, a sloping grid that rises towards the drive, translucent panels."""
    x0, x1, y0, y1 = -38.6, -29.9, -22.2, -13.0

    def z(y):
        return 4.05 + (y1 - y) * 0.09
    for x in (x0, x1):
        a.tube([(x, y0, z(y0)), (x, y1, z(y1))], 0.09, WHITE, seg=4)
    for i in range(5):
        y = y0 + (y1 - y0) * i / 4
        span(a, (x0, x1), (y - 0.05, y + 0.05), (z(y) - 0.12, z(y) + 0.02), WHITE)
    for i in range(1, 4):
        x = x0 + (x1 - x0) * i / 4
        a.tube([(x, y0, z(y0) - 0.03), (x, y1, z(y1) - 0.03)], 0.04, WHITE, seg=4)
    for s in (0.06, 0.075):
        face(a, [(x0, y0, z(y0) + s), (x1, y0, z(y0) + s), (x1, y1, z(y1) + s), (x0, y1, z(y1) + s)], (0, 0, 1 if s > 0.07 else -1), POLY)
    for x in (x0 + 0.5, x1 - 0.5):
        for y in (-20.6, -16.2):
            span(a, (x - 0.06, x + 0.06), (y - 0.06, y + 0.06), (0, z(y) - 0.05), WHITE)
            a.collide((0.14, 0.14, 4.2), (x, y, 2.1))
    span(a, (-34.6, -33.9), (-17.2, -16.9), (4.12, 4.2), LIGHT)


def palm(a, x, y, z, h, seed):
    """Windmill palm: hairy trunk, round fans of narrow blades."""
    rnd = random.Random(seed)
    a.tube([(x, y, z), (x + 0.05, y, z + h * 0.5), (x, y + 0.05, z + h)], [0.15, 0.17, 0.12], 'M_Bark_Tilia', seg=9)
    a.collide((0.3, 0.3, h), (x, y, z + h / 2))
    for k in range(34):
        t, lift = k * 2.399, rnd.uniform(-0.9, 1.1)
        d = Vector((math.cos(t) * math.cos(lift), math.sin(t) * math.cos(lift), math.sin(lift)))
        o = Vector((x, y, z + h))
        e = o + d * rnd.uniform(0.6, 0.85) + Vector((0, 0, -0.05))
        a.tube([tuple(o), tuple(e)], 0.012, GREEN, seg=3)
        side = d.cross(Vector((0, 0, 1))).normalized()
        n = side.cross(d).normalized()
        for i in range(15):
            w = math.radians(-105 + 15 * i)
            f = d * math.cos(w) + side * math.sin(w)
            tip = e + f * 0.62 + n * 0.10 * math.cos(w) - Vector((0, 0, 0.16))
            m = e + f * 0.36 + n * 0.07
            b = f.cross(n).normalized() * 0.032
            a.quad([tuple(e), tuple(m - b), tuple(tip), tuple(m + b)], 'M_Metal_DarkGreen', both=True)


# ---- indoor courts ----

def hall(a, lim, naves, eaves, ridge, roof, doors, party=False):
    """Steel hall with one or two gables, ridges along y. doors: (side, position)."""
    x0, x1, y0, y1 = lim
    frames = [y0 + 0.25 + (y1 - y0 - 0.5) * i / 7 for i in range(8)]

    def z(x):
        for n0, n1 in naves:
            if n0 - 1e-6 <= x <= n1 + 1e-6:
                m = (n0 + n1) / 2
                return ridge - (ridge - eaves) * abs(x - m) / ((n1 - n0) / 2)
    # long walls: grey panels, blue padding inside
    for x, out in ((x0, -1), (x1, 1)):
        if party and out == -1:  # the neighbour's wall
            continue
        gaps = sorted(d[1] for d in doors if d[0] == ('w' if out < 0 else 'e'))
        y = y0
        for g in gaps + [None]:
            e = y1 if g is None else g - 1.1
            for lo, hi, mat in ((0, 0.5, CONCRETE), (0.5, eaves, 'M_Plaster_Grey')):
                span(a, (x - 0.1, x + 0.1), (y, e), (lo, hi), mat)
            span(a, (x - 0.1, x + 0.1), (y, e), (0, eaves), None, True)
            for s in ((-1, 1) if x == HALL1[1] else (-out,)):
                span(a, (x + s * 0.11, x + s * 0.17), (y + 0.2, e - 0.2), (0.1, 2.4), BLUE)
            if g is not None:
                span(a, (x - 0.1, x + 0.1), (e, g + 1.1), (2.5, eaves), 'M_Plaster_Grey', True)
                y = g + 1.1
        for i in range(int((y1 - y0) / 2.4)):  # joints of the panels
            yy = y0 + 2.4 * (i + 0.5)
            if all(abs(yy - g) > 1.3 for g in gaps):
                span(a, (x - 0.12, x + 0.12), (yy - 0.02, yy + 0.02), (0.5, eaves), GREY)
    # end walls: base, translucent sheets between mullions
    for y, out in ((y0, -1), (y1, 1)):
        gaps = [d[1] for d in doors if d[0] == ('s' if out < 0 else 'n')]
        for n0, n1 in naves:
            cuts = sorted(g for g in gaps if n0 < g < n1)
            x = n0
            for g in cuts + [None]:
                e = n1 if g is None else g - 1.1
                span(a, (x, e), (y - 0.1, y + 0.1), (0, 1.1), CONCRETE)
                span(a, (x + 0.2, e - 0.2), (y - out * 0.11, y - out * 0.17), (0.1, 2.4), BLUE)
                span(a, (x, e), (y - 0.1, y + 0.1), (0, eaves), None, True)
                if g is not None:
                    span(a, (e, g + 1.1), (y - 0.1, y + 0.1), (2.5, eaves), None, True)
                    for v in (g - 1.1, g + 1.1):
                        span(a, (v - 0.06, v + 0.06), (y - 0.12, y + 0.12), (0, 2.55), BLUE)
                    span(a, (g - 1.1, g + 1.1), (y - 0.12, y + 0.12), (2.45, 2.57), BLUE)
                    x = g + 1.1
            m = (n0 + n1) / 2
            top = [(n0, 2.57), (n1, 2.57), (n1, eaves), (m, ridge), (n0, eaves)]
            for o in (0.03, -0.03):
                face(a, [(px, y + o, pz) for px, pz in top], (0, 1 if o > 0 else -1, 0), POLY, [(px, pz) for px, pz in top])
            x = n0
            for g in cuts + [None]:
                e = n1 if g is None else g - 1.1
                for o in (0.03, -0.03):
                    face(a, [(x, y + o, 1.1), (e, y + o, 1.1), (e, y + o, 2.57), (x, y + o, 2.57)], (0, 1 if o > 0 else -1, 0), POLY)
                x = 0 if g is None else g + 1.1
            k = round((n1 - n0) / 1.7)
            for i in range(k + 1):
                xx = n0 + (n1 - n0) * i / k
                low = 2.5 if any(abs(xx - g) < 1.15 for g in cuts) else 0
                span(a, (xx - 0.035, xx + 0.035), (y - 0.08, y + 0.08), (low, z(xx)), GREY)
            for zz in (2.57, 4.0, eaves):
                span(a, (n0, n1), (y - 0.07, y + 0.07), (zz - 0.03, zz + 0.03), GREY)
    # roof: sheets, purlins, trusses, columns
    for n0, n1 in naves:
        m = (n0 + n1) / 2
        for s0, s1 in ((n0, m), (n1, m)):
            for f0, f1, mat in roof:
                p, q = s0 + (s1 - s0) * f0, s0 + (s1 - s0) * f1
                over = 0.35
                for o in (0.0, 0.05):
                    pts = [(p, y0 - over, z(p) + o), (p, y1 + over, z(p) + o), (q, y1 + over, z(q) + o), (q, y0 - over, z(q) + o)]
                    face(a, pts, (0, 0, 1 if o else -1), mat, [(v[1], v[0]) for v in pts])
            a.collide_hull([(v, y, z(v) + o) for v in (s0, s1) for y in (y0, y1) for o in (0.0, 0.15)])
            for i in range(8):
                v = s0 + (s1 - s0) * (i + 0.5) / 8
                span(a, (v - 0.04, v + 0.04), (y0, y1), (z(v) - 0.13, z(v) - 0.03), GREY)
        gutter = (n0 - 0.12, n0 + 0.12)
        span(a, gutter, (y0 - 0.35, y1 + 0.35), (eaves - 0.12, eaves + 0.08), GREY)
        for y in frames:
            def low(v, m=m, half=(n1 - n0) / 2):  # the lower chord is an arch
                return z(v) - 0.75 - 0.75 * (abs(v - m) / half) ** 3
            n = 14
            vs = [n0 + 0.15 + (n1 - n0 - 0.3) * i / n for i in range(n + 1)]
            a.tube([(vs[0], y, z(vs[0]) - 0.18), (m, y, z(m) - 0.18), (vs[-1], y, z(vs[-1]) - 0.18)], 0.06, GREY, seg=4)
            a.tube([(v, y, low(v)) for v in vs], 0.05, GREY, seg=4)
            for i in range(n):
                p, q = ((vs[i], y, low(vs[i])), (vs[i + 1], y, z(vs[i + 1]) - 0.18)) if i % 2 else ((vs[i], y, z(vs[i]) - 0.18), (vs[i + 1], y, low(vs[i + 1])))
                a.tube([p, q], 0.028, GREY, seg=4)
        a.tube([(m, y0 + 0.4, ridge - 1.35), (m, y1 - 0.4, ridge - 1.35)], 0.32, GREY, seg=12)  # air duct
        for y in frames[1::2]:
            for v in (n0 + (n1 - n0) * 0.27, n0 + (n1 - n0) * 0.73):
                span(a, (v - 0.22, v + 0.22), (y - 0.22, y + 0.22), (low(v) - 0.25, low(v) - 0.05), BLACK)
                span(a, (v - 0.19, v + 0.19), (y - 0.19, y + 0.19), (low(v) - 0.27, low(v) - 0.25), LIGHT)
    for x in sorted({v for n in naves for v in n}):
        for y in frames:
            inside = x0 + 1 < x < x1 - 1
            xx = x if inside else x + (0.25 if x < (x0 + x1) / 2 else -0.25)
            if any(d[0] in 'we' and abs(d[1] - y) < 1.3 for d in doors) and not inside:
                continue
            a.tube([(xx, y, 0), (xx, y, eaves - 0.2)], 0.1, GREY, seg=8)
            for s in (-1, 1):
                if x0 < xx + s * 1.6 < x1:
                    a.tube([(xx, y, 3.4), (xx + s * 1.6, y, z(xx + s * 1.6) - 0.9)], 0.05, GREY, seg=5)
            a.collide((0.24, 0.24, eaves), (xx, y, eaves / 2))


def training_centre(a):
    x0, x1, y0, y1 = HALL2
    m = (x0 + x1) / 2
    for lim in (HALL1, HALL2):
        flat(a, [(lim[0], y0), (lim[1], y0), (lim[1], y1), (lim[0], y1)], K, HARD)
    hall(a, HALL1, [(HALL1[0], HALL1[1])], 6.0, 10.4, ((0, 0.3, WHITE), (0.3, 0.75, POLY), (0.75, 1, WHITE)), [('n', -148.6), ('e', -27.0), ('e', -7.0)])
    hall(a, (x0 + 1e-3, x1, y0, y1), [(x0, m), (m, x1)], 6.0, 9.6, ((0, 1, POLY),), [('n', (x0 + m) / 2), ('n', (m + x1) / 2), ('s', -98.0), ('w', -27.0), ('w', -7.0)], True)
    for y in (-32.6, -16.9, -0.9 - 0.4):
        court = Frame(-148.6, y)
        flat(a, court.rect(-12.9, 12.9, -6.2, 6.2), K + 0.002, HARD_IN)
        tennis(a, court, K + 0.006, chair=False)
    for x in ((x0 + m) / 2, (m + x1) / 2):
        court = Frame(x, -13.2, 90)
        flat(a, court.rect(-13.2, 13.2, -6.4, 6.4), K + 0.002, HARD_IN)
        tennis(a, court, K + 0.006, chair=True)
    # low padded boards between the courts, stand of five rows at the end towards the corso
    for y0_, y1_ in ((-29, -20), (-17, -8), (-5, 2)):
        span(a, (m - 0.04, m + 0.04), (y0_, y1_), (0.05, 1.0), BLUE, True)
    for k in range(5):
        span(a, (x0 + 1.0, m - 2.0), (-41.4, -36.4 - 0.0 - 0.95 * k), (0.42 * k, 0.42 * (k + 1)), CONCRETE)
        for i in range(24):
            x = x0 + 1.4 + 0.69 * i
            if 10 <= i <= 11:
                continue
            y = -36.4 - 0.95 * k - 0.55
            span(a, (x - 0.22, x + 0.22), (y - 0.2, y + 0.2), (0.42 * (k + 1) + 0.38, 0.42 * (k + 1) + 0.42), BLUE)
            span(a, (x - 0.22, x + 0.22), (y - 0.24, y - 0.2), (0.42 * (k + 1) + 0.38, 0.42 * (k + 1) + 0.78), BLUE)
            span(a, (x - 0.03, x + 0.03), (y - 0.1, y + 0.1), (0.42 * (k + 1), 0.42 * (k + 1) + 0.38), GREY)
    a.collide_hull([(x, y, z) for x in (x0 + 1.0, m - 2.0) for y, z in ((-36.2, 0), (-36.2, 0.15), (-41.4, 0), (-41.4, 2.1))])
    # low annex towards via Filadelfia's side: plant rooms
    ring = [(-171.4, -18.6), (-165.8, -18.6), (-165.8, 1.4), (-171.4, 1.4)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        wall(a, p, q, 0, 3.0, windows(math.dist(p, q), 4, 1.6, 1.7, 2.5) if math.dist(p, q) > 10 else (), out='M_Plaster_Grey', solid=False)
    flat(a, ring, 3.0, FLAT)
    span(a, (-171.4, -165.8), (-18.6, 1.4), (0, 3.0), None, True)
    text(a, 'SPORTING', 1.1, (-120.5, -41.95, 7.2), (0, -1, 0), BLUE)


def club():
    a = Asset(CLUB, 'Landmarks', 150000)
    club_house(a)
    training_centre(a)
    return a


# ---- the stadium ----

RISE, TREAD = 0.4, 0.96
RIM, FLOOR = 2.7, -2.9
BANK, WALKWAY = 5.0, 1.3        # out of the rim


def rim(d, n=8):
    """Rounded square d metres inside the rim, anticlockwise in the stadium's axes; always the same number of points."""
    hu, hv, r = 27.0 - d, 26.5 - d, 15.0 - d
    out = []
    for cu, cv, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(n + 1):
            t = math.radians(a0 + 90 * i / n)
            out.append((cu * (hu - r) + r * math.cos(t), cv * (hv - r) + r * math.sin(t)))
    return out


def belt(a, d0, z0, d1, z1, mat, up):
    """Ring surface between two offsets; up: it looks at the sky (otherwise towards the court)."""
    p, q = rim(d0), rim(d1)
    for i in range(len(p)):
        j = (i + 1) % len(p)
        pts = [(*ST.p(*p[i]), z0), (*ST.p(*p[j]), z0), (*ST.p(*q[j]), z1), (*ST.p(*q[i]), z1)]
        c = ST.p((p[i][0] + p[j][0]) / 2, (p[i][1] + p[j][1]) / 2)
        run = [0.8 * 1.0 * i, 0.8 * (i + 1.0)]
        d = math.dist(p[i], p[j])
        h = abs(z1 - z0) + abs(d1 - d0)
        face(a, pts, (0, 0, 1) if up else (ST.o[0] - c[0], ST.o[1] - c[1], 0), mat, [(run[0], 0), (run[0] + d, 0), (run[0] + d, h), (run[0], h)])


STAIR = 5.5  # the radial stairs, either side of the middle


def stadium():
    a = Asset(STADIUM, 'Landmarks', 60000)
    inner = 7 * TREAD
    # upper tiers, all the way round: a brick edge, then the grass that has taken the treads
    for k in range(7):
        z = RIM - RISE * (k + 1)
        belt(a, k * TREAD, z + RISE, k * TREAD, z, BRICK, False)
        belt(a, k * TREAD, z, (k + 1) * TREAD - 0.32, z, GRASS, True)
        belt(a, (k + 1) * TREAD - 0.32, z + 0.012, (k + 1) * TREAD, z + 0.012, BRICK, True)
        belt(a, (k + 1) * TREAD - 0.32, z, (k + 1) * TREAD - 0.32, z + 0.012, BRICK, True)
    zi = RIM - RISE * 7
    belt(a, inner, zi + 0.012, inner, FLOOR, BRICK, False)
    ring = [ST.p(*p) for p in rim(inner)]
    flat_ring = [(*p, FLOOR) for p in ring]
    for i in range(1, len(ring) - 1):
        face(a, [flat_ring[0], flat_ring[i], flat_ring[i + 1]], (0, 0, 1), GRASS)
    a.collide_hull([(*p, z) for p in ring for z in (FLOOR - 0.5, FLOOR + 0.02)])
    # collision: a slope under the tiers, the walkway on the rim, the bank outside
    r0, r1, r2, r3 = rim(0), rim(inner), rim(-WALKWAY), rim(-BANK)
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        for lo, hi, zlo, zhi in ((r0, r1, RIM - 0.15, zi + 0.15), (r0, r2, RIM, RIM), (r2, r3, RIM, G)):
            if math.dist(lo[i], lo[j]) < 0.05:
                continue
            base = FLOOR - 0.3 if hi is r1 else -0.2
            a.collide_hull([(*ST.p(*lo[i]), base), (*ST.p(*lo[j]), base), (*ST.p(*hi[i]), base), (*ST.p(*hi[j]), base),
                            (*ST.p(*lo[i]), zlo), (*ST.p(*lo[j]), zlo), (*ST.p(*hi[i]), zhi), (*ST.p(*hi[j]), zhi)])
    belt(a, -WALKWAY, RIM, 0, RIM, PATH, True)
    belt(a, -0.02, RIM + 0.02, 0.30, RIM + 0.02, BRICK, True)
    belt(a, -0.02, RIM, -0.02, RIM + 0.02, BRICK, True)
    belt(a, -BANK, G, -WALKWAY, RIM, GRASS, True)
    # lower tiers on the two long sides, a little longer row after row, between the retaining walls
    v0 = 26.5 - inner
    for s in (-1, 1):
        for k in range(6):
            z, w = zi - RISE * (k + 1), 12.4 + 0.9 * k
            for v, e, top, mat in ((v0 + 0.3, v0 - (k + 1) * TREAD + 0.32, z, GRASS), (v0 - (k + 1) * TREAD + 0.32, v0 - (k + 1) * TREAD, z + 0.012, BRICK)):
                pts = ST.rect(-w, w, *sorted((s * v, s * e)))
                flat(a, pts, top, mat)
            edge = s * (v0 - (k + 1) * TREAD)
            p, q = ST.p(-w, edge), ST.p(w, edge)
            face(a, [(*p, z - RISE), (*q, z - RISE), (*q, z + 0.012), (*p, z + 0.012)], (ST.o[0] - ST.p(0, edge)[0], ST.o[1] - ST.p(0, edge)[1], 0), BRICK)
            for u in (-w, w):  # the side walls step down with the tiers
                p, q = ST.p(u, edge), ST.p(u, s * (v0 + 0.8))
                o = ST.p(u * 2, edge)
                face(a, [(*p, FLOOR), (*q, FLOOR), (*q, z + 0.012), (*p, z + 0.012)], (o[0] - p[0], o[1] - p[1], 0), BRICK)
        v1 = v0 - 6 * TREAD
        a.collide_hull([(*ST.p(u, s * v), z) for u, v, z in ((-12.4, v0, zi + 0.12), (12.4, v0, zi + 0.12), (-17, v1 - 0.6, FLOOR), (17, v1 - 0.6, FLOOR),
                                                            (-12.4, v0, FLOOR), (12.4, v0, FLOOR))])
        # radial stairs: a half step on every tier, and up the bank outside
        for u in (-STAIR, STAIR):
            for k in range(13):
                z = RIM - RISE * (k + 1)
                v = 26.5 - k * TREAD
                bar(a, ST.p(u - 0.8, s * (v - 0.24)), ST.p(u + 0.8, s * (v - 0.24)), z - 0.05, z + RISE / 2, 0.48, CONCRETE)
                bar(a, ST.p(u - 0.8, s * (v - 0.72)), ST.p(u + 0.8, s * (v - 0.72)), z - 0.05, z + 0.02, 0.48, CONCRETE)
            m = 16
            for i in range(m):
                v = 26.5 + BANK - (BANK - WALKWAY) * (i + 0.5) / m
                z = G + (RIM - G) * (i + 1) / m
                bar(a, ST.p(u - 0.9, s * v), ST.p(u + 0.9, s * v), max(-0.1, z - 0.6), z, (BANK - WALKWAY) / m, CONCRETE)
            for e in (-1.0, 1.0):
                pts = [(*ST.p(u + e, s * (26.5 + BANK)), G + 0.9), (*ST.p(u + e, s * (26.5 + WALKWAY)), RIM + 0.9)]
                a.tube(pts, 0.025, BLACK, seg=6)
                for x, y, z in pts:
                    a.cyl(0.022, 0.95, (x, y, z - 0.47), BLACK, seg=6)
    # green doors in the retaining walls, at the four corners
    for su in (-1, 1):
        for sv in (-1, 1):
            r = 15.0 - inner
            t = math.radians(38)
            c = (su * (27.0 - 15.0 + (r - 0.03) * math.cos(t)), sv * (26.5 - 15.0 + (r - 0.03) * math.sin(t)))
            d = (-su * math.sin(t), sv * math.cos(t))
            p, q = ST.p(c[0] - d[0] * 0.65, c[1] - d[1] * 0.65), ST.p(c[0] + d[0] * 0.65, c[1] + d[1] * 0.65)
            bar(a, p, q, FLOOR, FLOOR + 2.15, 0.3, GREEN)
    # brick paving along the tiers, court, low railing round it with gates, benches
    for s in (-1, 1):
        flat(a, ST.rect(-18.6, 18.6, *sorted((s * 10.9, s * (v0 - 6 * TREAD)))), FLOOR + 0.01, BRICK)
    flat(a, ST.rect(-18.5, 18.5, -10.2, 10.2), FLOOR + 0.02, CLAY)
    tennis(a, ST, FLOOR + 0.025, chair=True)
    h = 0.95
    for s in (-1, 1):
        for u0, u1 in ((-18.7, -8.0), (-6.4, -0.8), (0.8, 6.4), (8.0, 18.7)):
            railing(a, ST.p(u0, s * 10.4), ST.p(u1, s * 10.4), FLOOR, h, BLACK, 0.75)
        railing(a, ST.p(s * 18.7, -10.4), ST.p(s * 18.7, 10.4), FLOOR, h, BLACK, 0.75)
        for u in (-3.5, 3.5):
            bench(a, Frame(*ST.p(0, 0), ST.turn + (0 if s > 0 else 180)), u, 9.6, FLOOR + 0.02, 1.8)
    return a


# ---- the grounds ----

def interval(ring, x):
    ys = [p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(ring, ring[1:] + ring[:1]) if (p[0] > x) != (q[0] > x)]
    return (min(ys), max(ys)) if ys else None


def ground(a):
    x0, x1, y0, y1 = POOL
    pool = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    bank = [ST.p(*p) for p in rim(-BANK + 0.1)]
    sheet(a, [RING, pool, bank], G, GRASS)
    for p, q in zip(RING, RING[1:] + RING[:1]):
        a.quad([(*p, 0), (*q, 0), (*q, G), (*p, G)], GRASS, both=True)
    cuts = sorted({x0, x1, *[p[0] for p in RING], *[-175.0 + 4 * i for i in range(107)]})
    hole = [ST.p(*p) for p in rim(-BANK + 0.5)]
    for u, v in zip(cuts, cuts[1:]):
        if v - u < 0.05:
            continue
        xs = [u + 0.01, (u + v) / 2, v - 0.01]
        spans = [interval(RING, x) for x in xs]
        if None in spans:
            continue
        lo, hi = max(s[0] for s in spans), min(s[1] for s in spans)
        parts = [(lo, hi)]
        gone = [interval(hole, x) for x in xs]
        if x0 <= u and v <= x1:
            parts = [(lo, y0), (y1, hi)]
        elif any(gone):
            gone = [g for g in gone if g]
            parts = [(lo, max(g[0] for g in gone) if len(gone) == 3 else min(g[0] for g in gone)), (min(g[1] for g in gone) if len(gone) == 3 else max(g[1] for g in gone), hi)]
        for p, q in parts:
            if q - p > 0.3:
                a.collide((v - u, q - p, 0.2), ((u + v) / 2, (p + q) / 2, WALK - 0.1))


def paths(a):
    for k, (w, pts) in enumerate(PATHS):
        z = P + 0.0008 * k
        for p, q in zip(pts, pts[1:]):
            d = math.dist(p, q)
            n = (-(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2)
            flat(a, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])], z, PATH)
        for j, p in enumerate(pts[1:-1]):
            flat(a, [(p[0] + w / 2 * math.cos(t * math.pi / 8), p[1] + w / 2 * math.sin(t * math.pi / 8)) for t in range(16)], z + 0.0003 * (1 + j % 2), PATH)
    # the drive of porphyry cubes with its parking bays, the car park inside, the court of the south gate
    flat(a, [(-42.4, -45), (-25.5, -45), (-25.5, -24.9), (-27.0, -17.0), (-42.4, -17.0)], P + 0.0135, CUBES)
    flat(a, [(-36.7, -48.9), (-30.5, -48.9), (-30.5, -45), (-36.7, -45)], P + 0.0135, CUBES)
    flat(a, [(132.6, 20.0), (164.5, 20.0), (169.5, 29.0), (169.5, 56.0), (132.6, 56.0)], P + 0.0135, 'M_Asphalt_City')
    flat(a, [(141.9, -48.9), (153.2, -48.9), (154.5, -40), (141.0, -40)], P + 0.0135, 'M_Asphalt_City')
    one = Frame(0, 0)
    for i in range(8):
        stroke(a, one, (-28.0, -42.5 + 2.4 * i), (-25.6, -42.5 + 2.4 * i), P + 0.018, 0.08)
        stroke(a, one, (134.5 + 2.6 * i, 20.4), (134.5 + 2.6 * i, 25.2), P + 0.018, 0.1)


def pool(a):
    x0, x1, y0, y1 = POOL
    deck, top, low = 0.085, -0.10, -1.25
    outer = [(-71.0, 20.6), (-56.5, 20.6), (-10.2, 20.6), (-10.2, 79.2), (-57, 79.2), (-69.0, 76.0)]
    hole = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    sheet(a, [outer, hole], deck, STONE)
    skirt(a, outer, deck, STONE)
    c = 0.35  # coping
    for x, y in (((x0 - c, x1 + c), (y0 - c, y0)), ((x0 - c, x1 + c), (y1, y1 + c)), ((x0 - c, x0), (y0, y1)), ((x1, x1 + c), (y0, y1))):
        span(a, x, y, (0.0, 0.12), 'M_Travertine', False, 0.02)
        span(a, x, y, (-1.6, WALK), None, True)
    # the water is an opaque sheet: the colour of the bottom, the darker deep end and the lane lines are on it
    deep = [(-36.0, 61.5), (x1, 61.5), (x1, y1), (-36.0, y1)]
    flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], top, 'M_Water_Pool')
    flat(a, deep, top + 0.004, 'M_Water_Deep')
    for x, y, out in ((x0, (y0, y1), (1, 0, 0)), (x1, (y0, y1), (-1, 0, 0))):
        face(a, [(x, y[0], top - 0.1), (x, y[1], top - 0.1), (x, y[1], 0.0), (x, y[0], 0.0)], out, SKY)
    for y, out in ((y0, (0, 1, 0)), (y1, (0, -1, 0))):
        face(a, [(x0, y, top - 0.1), (x1, y, top - 0.1), (x1, y, 0.0), (x0, y, 0.0)], out, SKY)
    one = Frame(0, 0)
    for i in range(9):
        x = -38.0 + 2.5 * i
        stroke(a, one, (x, y0 + 2), (x, 60.0), top + 0.006, 0.22, 'M_Water_Deep')
        stroke(a, one, (x - 0.5, y0 + 2), (x + 0.5, y0 + 2), top + 0.0065, 0.22, 'M_Water_Deep')
    stroke(a, one, (-40.0, y0), (-40.0, y1), top + 0.007, 0.35, 'M_Water_Deep')
    for i in range(int((y1 - y0) / 0.6)):  # floating rope between bathers and lanes
        a.cyl(0.06, 0.32, (-41.5, y0 + 0.3 + 0.6 * i, top + 0.02), WHITE if i % 4 else 'M_Paint_Red', axis='y', seg=6)
    # the bottom one walks on, the corner steps to get in and out
    a.collide((x1 - x0, y1 - y0, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, low - 0.15))
    for i in range(7):
        span(a, (x0 + 0.42 * i, x0 + 0.42 * (i + 1)), (24.0, 30.0), (low, 0.05 - 0.17 * (i + 1)), 'M_Travertine')
    a.collide_hull([(x, y, z) for y in (24.0, 30.0) for x, z in ((x0, low), (x0, WALK), (x0 + 3.2, low))])
    for y in (24.0, 27.0, 30.0):
        a.tube([(x0 - 0.5, y, 0.1), (x0 - 0.5, y, 0.95), (x0 + 1.0, y, 0.75), (x0 + 1.0, y, -0.2)], 0.022, GREY, seg=7)
    for x, y, d in ((x1, 34.0, 1), (x1, 52.0, 1), (x0, 44.0, -1), (x0, 66.0, -1)):  # ladders
        for v in (-0.25, 0.25):
            a.tube([(x + d * 0.7, y + v, 0.1), (x + d * 0.6, y + v, 0.85), (x + d * 0.1, y + v, 0.95), (x - d * 0.12, y + v, 0.6), (x - d * 0.12, y + v, -0.3)], 0.02, GREY, seg=7)
    tower(a, -14.6, 65.5)
    rnd = random.Random(50)
    for i in range(12):  # deck chairs and closed umbrellas
        y = 27.0 + 3.9 * i
        lounger(a, -59.6 + rnd.uniform(-0.2, 0.2), y, deck, 180 + rnd.uniform(-8, 8))
        lounger(a, -59.6 + rnd.uniform(-0.2, 0.2), y + 1.1, deck, 180 + rnd.uniform(-8, 8))
        if i % 2 == 0:
            umbrella(a, -61.6, y + 0.5, deck, 1.5, 2.5, WHITE if i % 4 else BLUE)
    for i in range(9):
        x = -53.0 + 3.6 * i
        lounger(a, x, 77.0, deck, 90 + rnd.uniform(-6, 6))
        if i % 3 == 1:
            umbrella(a, x + 1.6, 77.6, deck, 1.4, 2.5, BLUE)
    for i in range(6):
        lounger(a, -12.4, 27.0 + 4.6 * i, deck, rnd.uniform(-6, 6))
    for x, y in ((-57.2, 33.0), (-15.0, 44.0)):  # lifeguards' chairs, showers
        f = Frame(x, y, 0)
        for du in (-0.35, 0.35):
            for dv in (-0.35, 0.35):
                a.tube([(*f.p(du * 1.3, dv * 1.3), deck), (*f.p(du * 0.8, dv * 0.8), 1.9)], 0.025, WHITE, seg=5)
        span(a, (x - 0.35, x + 0.35), (y - 0.35, y + 0.35), (1.85, 1.9), WHITE)
        a.collide((0.8, 0.8, 1.9), (x, y, 0.95))
    for x, y in ((-66.0, 70.0), (-13.0, 74.5)):
        a.tube([(x, y, deck), (x, y, 2.2), (x + 0.35, y, 2.3)], 0.03, SKY, seg=8)
        a.cyl(0.6, 0.03, (x + 0.3, y, deck + 0.02), CONCRETE, seg=16)


def tower(a, x, y):
    """The light blue diving tower: a leaning blade of concrete with platforms at 5 and 3 m, a 1 m springboard."""
    for s in (-1.1, 1.1):
        a.prism([(-0.6, 0.0), (1.5, 0.0), (0.75, 5.0), (0.45, 6.0), (0.0, 6.0)], 0.22, SKY, axis='y', at=(x, y + s, 0.08))
        a.collide_hull([(x + u, y + s + v, z) for v in (-0.11, 0.11) for u, z in ((-0.6, 0), (1.5, 0), (0.75, 5.0), (0.45, 6), (0, 6))])
    for z, reach, w in ((5.0, 3.6, 2.3), (3.0, 3.0, 2.0)):
        span(a, (x - reach, x + 0.8), (y - w / 2, y + w / 2), (z - 0.2, z), SKY, True, 0.02)
        for s in (-1, 1):
            railing(a, (x - reach * 0.55, y + s * (w / 2 - 0.05)), (x + 0.7, y + s * (w / 2 - 0.05)), z, 1.0, WHITE, 0.6, False)
    for i in range(18):
        span(a, (x + 0.95, x + 1.0), (y - 0.3, y + 0.3), (0.3 + 0.27 * i, 0.33 + 0.27 * i), WHITE)
    for s in (-0.32, 0.32):
        a.tube([(x + 0.98, y + s, 0.08), (x + 0.98, y + s, 6.0)], 0.025, WHITE, seg=6)
    span(a, (x - 3.4, x + 0.9), (y - 4.3, y - 3.8), (0.98, 1.03), SKY)
    span(a, (x - 0.4, x + 0.8), (y - 4.35, y - 3.75), (0.08, 0.98), CONCRETE, True)


HORSESHOE = ([(2.3, 47.6), (6.9, 47.6), (12.5, 49.3), (17.6, 52.7), (21.0, 59.2), (21.7, 65.9), (18.1, 73.0), (13.2, 78.6), (7.2, 80.6), (1.5, 80.9)],
             [(2.2, 52.9), (7.4, 53.1), (12.2, 55.5), (15.7, 58.9), (16.7, 64.9), (15.2, 69.8), (10.9, 74.0), (6.9, 75.5), (4.0, 75.7), (1.2, 75.8)])
CABINS = [(-84.3, 67.3), (-73.0, 67.8), (-73.5, 76.2), (-72.5, 81.2), (-70.3, 84.3), (-75.3, 86.2), (-74.1, 89.1), (-78.5, 92.9), (-84.8, 90.9),
          (-88.6, 88.8), (-88.6, 74.4), (-84.0, 74.4)]


def changing_rooms(a):
    """The horseshoe: white curved walls, light blue doors on the court side, thin dark roof that shades them."""
    out, inn = HORSESHOE
    h = 2.9
    for i in range(len(out) - 1):
        p, q, r, s = out[i], out[i + 1], inn[i + 1], inn[i]
        a.collide_hull([(*v, z) for v in (p, q, r, s) for z in (0, h)])
        d = math.dist(p, q)
        n = max(1, round(d / 1.8))
        wall(a, p, q, 0, h, windows(d, n, 0.9, 2.1, 2.55, nx=1, nz=1), solid=False)
        d = math.dist(s, r)
        face(a, [(*s, 0), (*r, 0), (*r, h), (*s, h)], (s[1] - r[1], r[0] - s[0], 0), PLASTER)
        f = Frame(*s, math.degrees(math.atan2(r[1] - s[1], r[0] - s[0])))
        m = max(1, int(d / 1.15))
        for k in range(m):
            u = d * (k + 0.5) / m
            bar(a, f.p(u - 0.4, 0.02), f.p(u + 0.4, 0.02), 0.12, 2.1, 0.06, SKY)
            bar(a, f.p(u + 0.27, 0.06), f.p(u + 0.33, 0.06), 1.05, 1.09, 0.06, GREY)
    for i in (0, -1):
        p, q = out[i], inn[i]
        face(a, [(*p, 0), (*q, 0), (*q, h), (*p, h)], (-1, 0, 0), PLASTER)
    c = (4.5, 64.2)

    def grow(p, k):
        d = math.dist(p, c)
        return p[0] + (p[0] - c[0]) / d * k, p[1] + (p[1] - c[1]) / d * k
    o2, i2 = [grow(p, 0.35) for p in out], [grow(p, -0.9) for p in inn]
    for i in range(len(out) - 1):
        q = [o2[i], o2[i + 1], i2[i + 1], i2[i]]
        flat(a, q, h + 0.2, FLAT)
        flat(a, q, h, PLASTER, down=True)
        for p, r, k in ((o2[i], o2[i + 1], 1), (i2[i], i2[i + 1], -1)):
            face(a, [(*p, h), (*r, h), (*r, h + 0.2), (*p, h + 0.2)], (k * (p[0] - c[0]), k * (p[1] - c[1]), 0), CONCRETE)
    for i in (0, -1):
        face(a, [(*o2[i], h), (*i2[i], h), (*i2[i], h + 0.2), (*o2[i], h + 0.2)], (-1, 0, 0), CONCRETE)
    yard = [grow(p, -0.05) for p in inn] + [(-2.0, 75.8), (-2.0, 52.9)]
    sheet(a, [yard], 0.083, STONE)
    skirt(a, yard, 0.083, STONE)
    # the smaller building on the other side of the pool: snack bar and cabins
    ring = CABINS
    for p, q in zip(ring, ring[1:] + ring[:1]):
        d = math.dist(p, q)
        wall(a, p, q, 0, 3.1, windows(d, max(1, int(d / 2.6)), 1.3, 1.1, 2.4) if d > 3 else (), solid=False)
    sheet(a, [ring], 3.05, FLAT)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        bar(a, p, q, 3.0, 3.25, 0.3, CONCRETE)
        bar(a, p, q, 0, 3.1, 0.3, None, True)


def courts(a):
    for (x0, x1, y0, y1), axis, centres, gates in CLAYS:
        many = len(centres) == 3 and x0 < -100  # three courts with lawn between them
        if many:
            for x, y in centres:
                flat(a, [(-171.0, y - 9.0), (-135.8, y - 9.0), (-135.8, y + 9.0), (-171.0, y + 9.0)], K, CLAY)
        else:
            flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], K, CLAY)
            skirt(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], K, CONCRETE)
        for x, y in centres:
            tennis(a, Frame(x, y, 0 if axis == 'x' else 90), K + 0.005)
        fence(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], gates, screened=(1, 3) if axis == 'x' else (0, 2))
        for x, y in centres:
            f = Frame(x, y, 0 if axis == 'x' else 90)
            umbrella(a, *f.p(3.6, 7.8), K, 1.1)
    # nets of cloth between the courts of the group of three
    for y in (-5.0, -23.4):
        for u0, u1 in ((51.6, 58.0), (81.5, 87.8)):
            fence(a, [(u0, y), (u1, y)], h=2.4, screen=2.0, closed=False)
    for k, f in enumerate(EAST):
        w, d = (17.0, 8.6) if k else (17.2, 8.6)
        flat(a, f.rect(-w, w, -d, d), K, CLAY)
        tennis(a, f, K + 0.005)
        fence(a, f.rect(-w, w, -d, d), [f.p(-13.5 if k else 13.5, -d)], screened=(1, 3))
    dome(a)


def dome(a):
    """Air dome over two clay courts: a white membrane, cables, an open airlock. One can go in."""
    x0, x1, y0, y1 = DOME
    cx, cy, hx, hy, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, 9.0
    flat(a, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], K, CLAY)
    for y in (y0 + 9.0, y1 - 9.0):
        tennis(a, Frame(cx, y), K + 0.005, chair=False)
    # columns of the membrane, anticlockwise from the south side: every 2.4 m, close together on the round corners, and
    # the two edges of the door
    door, r = -8.0, 6.0
    cols = []
    for (u, v), a0, (p, q) in (((hx - r, -hy + r), -90, ((-hx + r, -hy), (hx - r, -hy))), ((hx - r, hy - r), 0, ((hx, -hy + r), (hx, hy - r))),
                               ((-hx + r, hy - r), 90, ((hx - r, hy), (-hx + r, hy))), ((-hx + r, -hy + r), 180, ((-hx, hy - r), (-hx, -hy + r)))):
        m = round(math.dist(p, q) / 2.4)
        side = [(p[0] + (q[0] - p[0]) * i / m, p[1] + (q[1] - p[1]) * i / m) for i in range(m)]
        if a0 == -90:
            side = sorted([c for c in side if abs(c[0] - door) > 1.4] + [(door - 1.1, -hy), (door + 1.1, -hy)])
        cols += side + [(u + r * math.cos(math.radians(a0 + 15 * i)), v + r * math.sin(math.radians(a0 + 15 * i))) for i in range(6)]
    levels = [0.0, 2.4, 3.6, 5.0, 6.4, 7.6, 8.5, 8.95, 9.0]
    fall = [1.0, 0.995, 0.965, 0.895, 0.78, 0.61, 0.38, 0.13, 0.0]
    n = len(cols)
    for sign, off in ((1, 0.0), (-1, 0.06)):
        for k in range(len(levels) - 1):
            for i in range(n):
                p, q = cols[i], cols[(i + 1) % n]
                if k == 0 and abs(p[0] - (door - 1.1)) < 1e-6 and abs(q[0] - (door + 1.1)) < 1e-6 and p[1] < 0:
                    continue

                def at(v, j):
                    return cx + v[0] * fall[j] * (1 - off / 17), cy + v[1] * fall[j] * (1 - off / 17), levels[j] - off * (j > 1)
                pts = [at(p, k), at(q, k), at(q, k + 1), at(p, k + 1)]
                if k == len(levels) - 2:
                    pts = pts[:3]
                m = (pts[0][0] - cx, pts[0][1] - cy, 3.0)
                face(a, pts, [sign * v for v in m], POLY)
    for i in range(n):
        p, q = cols[i], cols[(i + 1) % n]
        p, q = (cx + p[0], cy + p[1]), (cx + q[0], cy + q[1])
        if abs(p[0] - cx - (door - 1.1)) < 1e-6 and p[1] < cy and abs(q[0] - cx - (door + 1.1)) < 1e-6:
            bar(a, p, q, 2.4, 5.0, 0.2, None, True)
            continue
        bar(a, p, q, 0, 5.0, 0.2, None, True)
        bar(a, p, q, 0, 0.35, 0.25, CONCRETE)
    # airlock
    d0, d1, yy = cx + door - 1.1, cx + door + 1.1, cy - hy
    for x in (d0, d1):
        span(a, (x - 0.05, x + 0.05), (yy - 0.7, yy + 0.2), (0.0, 2.45), WHITE, True)
    span(a, (d0, d1), (yy - 0.7, yy + 0.2), (2.4, 2.5), WHITE, True)


def pitches(a):
    # eleven-a-side cut down to eight, green carpet
    f = Frame(56.1, 45.2, -0.6)
    flat(a, f.rect(-32.2, 32.2, -24.0, 24.0), K, TURF)
    z, w = K + 0.005, 0.1
    outline(a, f, 30.5, 22.0, z, w)
    stroke(a, f, (0, -22), (0, 22), z + 0.001, w)
    arc(a, f, (0, 0), 4.4, 0, 2 * math.pi, z + 0.0015, w, 28)
    for s in (-1, 1):
        for u, v in ((8.5, 12.2), (3.0, 5.4)):
            stroke(a, f, (s * 30.5, -v), (s * (30.5 - u), -v), z + 0.001, w)
            stroke(a, f, (s * 30.5, v), (s * (30.5 - u), v), z + 0.001, w)
            stroke(a, f, (s * (30.5 - u), -v), (s * (30.5 - u), v), z + 0.0015, w)
        goal(a, f, s * 30.5, s, 6.0, 2.2)
    fence(a, f.rect(-33.0, 33.0, -24.6, 24.6), [f.p(-20, -24.6), f.p(20, -24.6)], h=4.0, screen=0, gap=2.4)
    # five-a-side
    f = FIVE
    flat(a, f.rect(-20.1, 20.1, -9.0, 9.0), K, TURF)
    outline(a, f, 19.2, 8.2, z, 0.08)
    stroke(a, f, (0, -8.2), (0, 8.2), z + 0.001, 0.08)
    arc(a, f, (0, 0), 3.0, 0, 2 * math.pi, z + 0.0015, 0.08, 24)
    for s in (-1, 1):
        t = math.pi if s > 0 else 0
        arc(a, f, (s * 19.2, 0), 6.0, t - math.pi / 2, t + math.pi / 2, z + 0.001, 0.08, 18)
        goal(a, f, s * 19.2, s, 3.0, 2.0)
    fence(a, f.rect(-20.2, 20.2, -9.1, 9.1), [f.p(-20.2, 5.0)], h=3.6, screen=0, gap=2.0)
    # basketball and volleyball, red
    f = BASKET
    flat(a, f.rect(-12.8, 12.8, -5.9, 5.9), K, 'M_Rubber_Play')
    outline(a, f, 12.0, 5.3, z)
    stroke(a, f, (0, -5.3), (0, 5.3), z + 0.001)
    arc(a, f, (0, 0), 1.6, 0, 2 * math.pi, z + 0.0015)
    for s in (-1, 1):
        for v in (-2.0, 2.0):
            stroke(a, f, (s * 12, v), (s * 7.2, v), z + 0.001)
        stroke(a, f, (s * 7.2, -2), (s * 7.2, 2), z + 0.0015)
        hoop(a, f, s)
    # a sand court beside it
    flat(a, [(-50.6, 93.6), (-35.2, 90.2), (-34.0, 97.0), (-36.5, 99.0), (-49.0, 102.0)], P + 0.01, SAND)
    padel(a)


def goal(a, f, u, s, w, h):
    p = [(*f.p(u, v), z) for v, z in ((-w / 2, K), (-w / 2, h), (w / 2, h), (w / 2, K))]
    a.tube(p, 0.05, WHITE, seg=8)
    back = [f.p(u + s * 1.3, -w / 2), f.p(u + s * 1.3, w / 2)]
    for v, b in ((-w / 2, back[0]), (w / 2, back[1])):
        a.tube([(*f.p(u, v), h), (*f.p(u + s * 0.6, v), h), (*b, K)], 0.02, WHITE, seg=5)
        a.quad([(*f.p(u, v), K), (*b, K), (*f.p(u + s * 0.6, v), h), (*f.p(u, v), h)], WIRE, uvs=[(0, 0), (1.3, 0), (0.6, h), (0, h)])
        bar(a, f.p(u, v), b, 0, h, 0.08, None, True)
    a.quad([(*back[0], K), (*back[1], K), (*f.p(u + s * 0.6, w / 2), h), (*f.p(u + s * 0.6, -w / 2), h)], WIRE, uvs=[(0, 0), (w, 0), (w, h), (0, h)])
    bar(a, back[0], back[1], 0, h * 0.8, 0.08, None, True)


def hoop(a, f, s):
    x, y = f.p(s * 12.4, 0)
    a.cyl(0.07, 3.3, (x, y, 1.65), GREY, seg=10)
    a.tube([(x, y, 3.2), (*f.p(s * 11.0, 0), 3.35)], 0.045, GREY, seg=8)
    bar(a, f.p(s * 10.95, -0.9), f.p(s * 10.95, 0.9), 2.9, 3.95, 0.03, WHITE)
    c = f.p(s * 10.55, 0)
    a.tube([(c[0] + 0.225 * math.cos(k * math.pi / 8), c[1] + 0.225 * math.sin(k * math.pi / 8), 3.14) for k in range(16)], 0.011, 'M_Paint_Red', seg=6, closed=True)
    a.collide((0.24, 0.24, 3.3), (x, y, 1.65))


def padel(a):
    """20 x 10 m, white frame, green carpet; the glass is not drawn (only its edges), but one bumps into it."""
    f = PADEL
    flat(a, f.rect(-10.3, 10.3, -5.3, 5.3), K + 0.005, CONCRETE)
    flat(a, f.rect(-10, 10, -5, 5), K + 0.009, TURF)
    z = K + 0.013
    for s in (-1, 1):
        stroke(a, f, (s * 6.95, -5), (s * 6.95, 5), z)
    stroke(a, f, (-6.95, 0), (6.95, 0), z + 0.001)
    wire(a, f.p(0, -5), f.p(0, 5), 0.12, 0.98)
    bar(a, f.p(0, -5), f.p(0, 5), 0.95, 1.02, 0.03, WHITE)
    bar(a, f.p(0, -5), f.p(0, 5), 0, 1.0, 0.06, None, True)

    def post(u, v, h):
        a.box((0.1, 0.1, h), (*f.p(u, v), h / 2), WHITE, rot=(0, 0, f.turn))
    for s in (-1, 1):
        for i in range(6):
            post(s * 10, -5 + 2 * i, 4.0)
        for z in (3.0, 4.0):
            bar(a, f.p(s * 10, -5), f.p(s * 10, 5), z - 0.05, z, 0.06, WHITE)
        wire(a, f.p(s * 10, -5), f.p(s * 10, 5), 3.0, 4.0)
        bar(a, f.p(s * 10, -5), f.p(s * 10, 5), 0, 4.0, 0.1, None, True)
        for t in (-1, 1):
            for u in (2.0, 4.0, 6.0, 8.0):
                post(t * u, s * 5, 4.0 if u > 5 else 3.0)
            for u0, u1, h in ((6, 10, 4.0), (2, 6, 3.0)):
                bar(a, f.p(t * u0, s * 5), f.p(t * u1, s * 5), h - 0.05, h, 0.06, WHITE)
                bar(a, f.p(t * u0, s * 5), f.p(t * u1, s * 5), 0, h, 0.1, None, True)
            wire(a, f.p(t * 2, s * 5), f.p(t * 8, s * 5), 0.1, 3.0)
            wire(a, f.p(t * 6, s * 5), f.p(t * 10, s * 5), 3.0, 4.0)
            a.tube([(*f.p(t * 6, s * 5), 4.0), (*f.p(t * 6, s * 5), 6.2)], 0.05, WHITE, seg=6)
            bar(a, f.p(t * 6 - 0.3, s * 4.8), f.p(t * 6 + 0.3, s * 4.8), 5.9, 6.2, 0.12, BLACK)
            bar(a, f.p(t * 6 - 0.27, s * 4.73), f.p(t * 6 + 0.27, s * 4.73), 5.93, 6.17, 0.02, LIGHT)


def boundary(a):
    """Low wall and railings along corso Agnelli, plastered wall on the other sides, two open gates."""
    n = len(RING)
    for i in range(n):
        p, q = RING[i], RING[(i + 1) % n]
        d = math.dist(p, q)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        o = (-u[1] * 0.17, u[0] * 0.17)  # inside the outline
        p, q = (p[0] + o[0], p[1] + o[1]), (q[0] + o[0], q[1] + o[1])
        if i in (10, 14):
            gate(a, p, q, i)
            continue
        if i in (8, 12, 16):
            runs = [(p, q)] if i != 8 else [(p, (-99.4, p[1])), ((-96.6, q[1]), q)]
            for r0, r1 in runs:
                bar(a, r0, r1, 0, 0.55, 0.3, CONCRETE)
                bar(a, r0, r1, 0.55, 0.62, 0.36, STONE)
                railing(a, r0, r1, 0.6, 1.75, GREEN, 0.15, False)
                bar(a, r0, r1, 0, 2.35, 0.3, None, True)
                m = max(1, round(math.dist(r0, r1) / 12))
                for k in range(m + 1):
                    x, y = r0[0] + (r1[0] - r0[0]) * k / m, r0[1] + (r1[1] - r0[1]) * k / m
                    span(a, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (0, 2.45), PLASTER)
                    span(a, (x - 0.27, x + 0.27), (y - 0.27, y + 0.27), (2.45, 2.53), STONE)
        else:
            bar(a, p, q, 0, 2.3, 0.22, PLASTER, True)
            bar(a, p, q, 2.3, 2.36, 0.32, STONE)
    text(a, 'CIRCOLO DELLA STAMPA', 0.2, (-42.8, -48.98, 1.75), (0, -1, 0), BLACK)
    text(a, 'SPORTING', 0.2, (-42.8, -48.98, 1.45), (0, -1, 0), BLACK)
    text(a, '45', 0.2, (-41.0, -48.98, 1.12), (0, -1, 0), BLUE)
    span(a, (-44.6, -40.6), (-48.96, -48.6), (0.0, 2.2), PLASTER, True)


def gate(a, p, q, i):
    for x, y in (p, q):
        span(a, (x - 0.3, x + 0.3), (y - 0.3, y + 0.3), (0, 2.7), PLASTER, True)
        span(a, (x - 0.36, x + 0.36), (y - 0.36, y + 0.36), (2.7, 2.8), STONE)
        a.lathe([(0.05, 2.8), (0.16, 2.95), (0.16, 3.1), (0.0, 3.2)], (x, y, 0), LIGHT, seg=10)
    for x, s in ((p[0] + 0.35, 1), (q[0] - 0.35, -1)):  # leaves open inwards
        railing(a, (x, p[1] + 0.3), (x + s * 0.25, p[1] + 0.3 + (2.7 if i == 10 else 5.0)), 0.1, 2.1, GREEN, 0.14)


def grounds():
    a = Asset(GROUNDS, 'Landmarks', 260000)
    for part in (ground, paths, pool, changing_rooms, courts, pitches, boundary):
        part(a)
    targets = {}
    for x, y in POLES:
        mids = [c for _r, _x, cs, _g in CLAYS for c in cs] + [(56, 45), (144, 48), FIVE.o, BASKET.o, (-36, 48)]
        targets[(x, y)] = min(mids, key=lambda c: math.dist(c, (x, y)))
        pole(a, x, y, targets[(x, y)])
    return a


# ---- what stands in it ----

def solid_rings():
    """Where no tree may stand: buildings, courts, pitches, pool."""
    def box(x0, x1, y0, y1):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    out = [box(*HALL1), box(*HALL2), box(*DOME), box(*POOL), box(-56.7, -12.6, -24.4, 11), box(-83.4, -69.5, -36.8, 1.1), box(-90.4, -56.7, -6, 1.1),
           box(-171.4, -165.8, -18.6, 1.4), CABINS, HORSESHOE[0] + HORSESHOE[1][::-1], FIVE.rect(-20.2, 20.2, -9.1, 9.1), BASKET.rect(-12.8, 12.8, -5.9, 5.9),
           box(23.1, 89.1, 20.6, 69.8), PADEL.rect(-10.3, 10.3, -5.3, 5.3), [ST.p(*p) for p in rim(-0.6)], box(-42.4, -25.5, -45, -13)]
    return out + [box(*c[0]) for c in CLAYS] + [f.rect(-17.2, 17.2, -8.6, 8.6) for f in EAST]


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


def props():
    out, rnd, rings = {}, random.Random(1941), solid_rings()
    taken = [((x, y), 0.4) for x, y in POLES]

    def free(x, y, r):
        p = (x, y)
        if not inside(p, RING) or any(inside(p, g) or min(seg_dist(p, a, b) for a, b in zip(g, g[1:] + g[:1])) < r for g in rings):
            return False
        if any(seg_dist(p, a, b) < w / 2 + r * 0.6 for w, pts in PATHS for a, b in zip(pts, pts[1:])):
            return False
        return all(math.dist(p, q) > r + s for q, s in taken)

    def put(name, x, y, look, scale=1.0, up=0.0):
        e, s = world(x, y)
        out.setdefault(name, []).append([round(e, 2), round(s, 2), heading(*look), round(scale, 2), round(up, 3)])

    def tree(name, x, y, scale, r=0.55, up=0.0, must=True):
        """The crowns hide the trunks in the photos: the nearest free spot within 3 m."""
        for d in (0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
            for k in range(8):
                p = (x + d * math.cos(k * math.pi / 4), y + d * math.sin(k * math.pi / 4))
                if free(*p, r):
                    t = rnd.uniform(0, 6.283)
                    put(name, *p, (math.cos(t), math.sin(t)), scale * rnd.uniform(0.93, 1.07), up)
                    taken.append((p, r))
                    return
        assert not must, (name, x, y)
    low = G - 0.05
    for i in range(8):  # the big copper beeches between the club house and the pool
        tree('SM_Tree_Fagus_A', -57.5 + 6.3 * i, 17.4, 1.0, up=low)
    for i in range(10):  # and the double row between the courts
        for x in (-133.2, -127.2):
            tree('SM_Tree_Fagus_A', x, 22.5 + 6.2 * i, 0.62, 0.35, low, must=False)
    for x in (-168.7, -163, -157.6, -151.9, -145.6, -139.4, -134.1, -123.3, -118, -113, -103.3, -98, -93, -88):
        tree('SM_Tree_Tilia_B', x, 15.2, 0.5, 0.3, low, must=False)
    planes = [(-78, 14.6, 1.0), (-73, 14.2, 0.9), (-80, 27, 0.8), (-77, 35, 0.85), (-79, 47, 0.8), (-73, 43, 0.85), (-74, 53.6, 0.8), (-80, 59, 0.75),
              (-58, 93, 0.75), (-67, 86, 0.7), (-49, -30, 1.0), (-60, -24, 0.75), (-62.5, -10, 0.55), (-65, -31, 0.75), (-66, -21, 0.7), (-65, -40, 0.75),
              (-52, -40, 0.7), (-19, -33, 0.75), (-14, -41, 0.7), (-6, -30, 0.75), (4, -36, 0.8), (14, -40, 0.85), (22, -34, 0.8), (13, -22, 0.8), (3, -14, 0.75),
              (20, -6, 0.85), (15, 6, 0.8), (24, -18, 0.8), (-2, -2, 0.7), (6, 8, 0.65), (36, -35, 0.85), (43, -31, 0.8), (-6.5, 71, 0.75), (-4, 57, 0.7), (-5, 49, 0.75),
              (-4, 41, 0.7), (1, 34, 0.75), (-4, 26, 0.7), (12, 30, 0.75), (13, 41, 0.7), (4, 88.5, 0.75), (18, 86, 0.75), (76, 75, 0.9), (68, 77, 0.95),
              (62, 76, 0.85), (173, 62, 0.8), (157, 60.4, 0.75), (173.5, 28, 0.6), (141, -2, 0.7), (142, -11, 0.75), (143, 7, 0.65), (142, -25, 0.55), (141, -33, 0.55),
              (237, 30, 0.8), (237, 14, 0.8), (235, 0, 0.75), (232, -26, 0.8), (226, -41, 0.8), (229, 38, 0.7), (-101, 79.5, 0.6), (-86, 95, 0.6)]
    for x, y, k in planes:
        tree('SM_Tree_Platanus_A', x, y, k, up=low, must=False)
    for i in range(30):  # behind the railings of the corso
        x = 32 + 6.6 * i
        if not 138 < x < 158:
            tree('SM_Tree_Platanus_A' if i % 3 else 'SM_Tree_Tilia_A', x, -46.4, 0.72 if i % 3 else 0.95, 0.4, low, must=False)
    for x in (94, 103, 108.5, 114, 119.5, 129, 134.5, 140, 145.5, 151):
        tree('SM_Tree_Populus_A', x, 104 - (x + 38) * 0.2119 - 3.6, 1.0, up=low)
    for x, y, k in ((164, -33.5, 0.75), (-21, -41, 0.5), (-90, 20, 0.5)):
        tree('SM_Tree_Cedrus_A', x, y, k, up=low, must=False)
    u, v = 9.5, 29.0  # the tall conifer on the bank of the stadium
    put('SM_Tree_Cedrus_A', *ST.p(u, v), (1, 0), 0.8, G + (RIM - G) * (26.5 + BANK - v) / (BANK - WALKWAY) - 0.35)

    def hedge(p, q, k, up=low, skip=()):
        d = math.dist(p, q)
        n = max(1, int(d / (1.85 * k)))
        for i in range(n):
            x, y = p[0] + (q[0] - p[0]) * (i + 0.5) / n, p[1] + (q[1] - p[1]) * (i + 0.5) / n
            if all(math.dist((x, y), g[:2]) > g[2] for g in skip):
                s = rnd.choice((-1, 1))  # turned at random: the same bush in a row would show
                turn = math.atan2(s * (q[0] - p[0]), -s * (q[1] - p[1])) + rnd.uniform(-0.14, 0.14)
                put('SM_Hedge_Park', x, y, (math.cos(turn), math.sin(turn)), k * rnd.uniform(0.92, 1.1), up)
    hedge((-52, 80.6), (-12, 80.6), 0.8)                      # behind the pool
    hedge((-54, 21.2), (-17, 21.2), 0.42, skip=[(-49, 21.2, 1.5), (-34, 21.2, 1.5), (-20, 21.2, 1.5)])
    hedge((22.6, 21.5), (22.6, 67), 0.62, skip=[(22.6, 45, 1.0)])
    hedge((-60, -47.6), (-46, -47.6), 0.7)
    hedge((-26, -47.6), (24, -47.6), 0.7)
    hedge((-68.6, -38), (-61, -38), 0.6)
    top = rim(-WALKWAY + 0.35)
    for i in range(len(top)):  # the low hedge on the rim of the stadium, open at the stairs
        p, q = top[i], top[(i + 1) % len(top)]
        if math.dist(p, q) > 0.5:
            hedge(ST.p(*p), ST.p(*q), 0.42, RIM - 0.06, [(*ST.p(s * STAIR, t * (26.5 + WALKWAY - 0.35)), 1.6) for s in (-1, 1) for t in (-1, 1)])
    # lamps and benches beside the paths
    for name, step, off, r in (('SM_Lamp_Turin_A', 23.0, 0.5, 0.3), ('SM_Bench_Turin', 17.0, 0.6, 0.8)):
        side = 1
        for w, pts in PATHS[:7]:
            for a, b in zip(pts, pts[1:]):
                d = math.dist(a, b)
                n = ((a[1] - b[1]) / d, (b[0] - a[0]) / d)
                t = step * 0.45
                while t < d:
                    done = False
                    for s in (side, -side):
                        for shift in (0, 1.2, -1.2, 2.4, -2.4):
                            k = max(0.6, min(d - 0.6, t + shift)) / d
                            p = (a[0] + (b[0] - a[0]) * k + n[0] * s * (w / 2 + off), a[1] + (b[1] - a[1]) * k + n[1] * s * (w / 2 + off))
                            if not done and free(*p, r * 0.8):
                                put(name, *p, (-n[0] * s, -n[1] * s), 1.0, low)
                                taken.append((p, r))
                                done, side = True, -side
                    t += step
    for name, x, y, look in (  # the forecourt is a car park of the map: tools/street_scene.py fills it
                             ('SM_Car_Hatchback|Paint_Blue', 135.8, 22.9, (0, 1)),
                             ('SM_Car_City_Tall|Paint_Red', 141.0, 22.9, (0, -1)), ('SM_Car_SUV|Paint_Black', 148.8, 22.9, (0, 1)),
                             ('SM_Car_Hatchback|Paint_Silver', 160.5, 36.0, (1, 0))):
        put(name, x, y, look, 1.0, P + 0.0135 - 0.065 + 0.0)
    return out


def lights():
    """[east, south, height, candelas, reach]."""
    out = []

    def put(x, y, z, cd, reach):
        out.append([*(round(v, 2) for v in world(x, y)), z, cd, reach])
    for x in (-125.9, -115.8, -105.7, -96.0):
        for y in (-32, -13.5, 0.5):
            put(x, y, 6.4, 120, 22)
    for x in (-157.5, -139.8):
        for y in (-32, -16, 0):
            put(x, y, 6.8, 130, 24)
    for x, y, z, cd in ((-34.25, -8.0, 3.6, 30), (-40.0, 3.0, 3.6, 24), (-28.0, 3.0, 3.6, 24), (-51.0, 3.0, 3.6, 24), (-17.0, 3.0, 3.6, 24), (-34.25, -17.4, 4.0, 28)):
        put(x, y, z, cd, 13)
    for y in (51.6, 69.6):
        put((DOME[0] + DOME[1]) / 2, y, 7.0, 130, 24)
    for x, y in POLES[::2]:
        put(x, y, 8.4, 160, 26)
    for u in (-13, 13):
        put(*ST.p(u, 0), 5.0, 120, 30)
    return out


ROUTES = {  # half width, height, height at the start, points
    'main gate, hall, restaurant, terrace, pool': (0.36, 1.8, 0.08, [(-33.6, -47), (-34.25, -20), (-34.25, -4), (-37.3, 0.8), (-37.3, 2.7), (-41.1, 5.6), (-41.1, 10.5),
                                                                    (-40.0, 14.5), (-10.6, 17.5), (-10.9, 21), (-10.9, 60)]),
    'pool, down the steps': (0.36, 1.8, 0.08, [(-62.8, 21.5), (-57.6, 26), (-55.9, 27.8), (-50, 27.8), (-30, 40), (-22, 60)]),
    'avenue, both halls': (0.36, 1.8, 0.08, [(-34, 13.6), (-54, 13.6), (-64, 10.6), (-100.5, 11.4), (-100.7, 4.0), (-93.5, 2.0), (-93.5, -30.5), (-98, -34), (-98, -46), (-98, -50)]),
    'halls, door to door': (0.36, 1.8, 0.08, [(-121.2, 11.5), (-121.2, 2.0), (-128.5, 0.8), (-128.5, -7.0), (-139.5, -7.4), (-139.5, 6.0), (-148.6, 6.0), (-148.6, 11)]),
    'clay courts north': (0.36, 1.8, 0.08, [(-155, 12.4), (-155, 21.5), (-165, 22), (-169.5, 40), (-155, 40.3)]),
    'court 4': (0.36, 1.8, 0.08, [(-107.4, 12), (-107.8, 24.0), (-112, 28)]),
    'air dome': (0.36, 1.8, 0.08, [(-130.2, 14), (-130.2, 41.2), (-116.25, 41.2), (-116.25, 50)]),
    'east courts': (0.36, 1.8, 0.08, [(-130.2, 80), (-130.2, 83), (-135.25, 86.2), (-134.5, 90.2)]),
    'horseshoe': (0.36, 1.8, 0.08, [(-11, 62), (4, 64.5), (10, 60)]),
    'main path': (1.0, 2.2, 0.08, [(-12, 15.0), (0.8, 17.2), (11.7, 19.0), (21.5, 18.6), (49, 17.4), (135, 17.2), (146, 17.7)]),
    'single court': (0.36, 1.8, 0.08, [(38.3, 17.5), (38.3, 12.5), (31, 10)]),
    'three courts': (0.36, 1.8, 0.08, [(58, 17.5), (58, 12.0), (60, 9), (60, -8)]),
    'court 5': (0.36, 1.8, 0.08, [(100, 17), (100, 10), (95, 0)]),
    'court 6': (0.36, 1.8, 0.08, [(89.8, -8), (89.8, -20), (94, -20), (96, -27)]),
    'court 7': (0.36, 1.8, 0.08, [(100, 17), (100, 22), (95, 30)]),
    'football': (0.36, 1.8, 0.08, [(36.2, 17.8), (36.0, 23), (56, 45)]),
    'padel': (0.36, 1.8, 0.08, [(144, 36), (143.0, 41.5), (143.1, 45), (139, 46)]),
    'five-a-side': (0.36, 1.8, 0.08, [(174.6, 48), FIVE.p(-21.8, 5.0), FIVE.p(-17, 5.0), FIVE.p(0, 0)]),
    'stadium, over the rim to the court': (0.36, 1.8, 0.08, [ST.p(-STAIR, 34), ST.p(-STAIR, 13.0), ST.p(-7.2, 11.6), ST.p(-7.2, 9.0), ST.p(-8, 0), ST.p(-7.2, -9.0),
                                                            ST.p(-7.2, -11.6), ST.p(-STAIR, -13.0), ST.p(-STAIR, -34)]),
    'car: south gate, car park': (1.05, 1.9, 0.08, [(147.6, -52), (147.6, -46), (149, -38), (152.5, -26), (152.2, -8), (152.5, 4), (152, 18), (152, 30)]),
    'car: main gate': (1.05, 1.9, 0.08, [(-33.6, -52), (-33.6, -44), (-34, -24)]),
}


def check_routes(assets):
    """Walks and drives every way of ROUTES through the UCX_ shapes: a floor without holes or high steps, room around."""
    from mathutils.bvhtree import BVHTree
    verts, faces = [], []
    for a in assets:
        for i, o in enumerate(a._objects(False)):
            me, n = o.data, len(verts)
            if i:
                verts += [v.co.copy() for v in me.vertices]
                faces += [[n + k for k in f.vertices] for f in me.polygons]
            bpy.data.objects.remove(o)  # or the exported mesh would be called SM_....001
            bpy.data.meshes.remove(me)
    tree = BVHTree.FromPolygons(verts, faces)
    down, up, bad = Vector((0, 0, -1)), Vector((0, 0, 1)), []
    x0, x1, y0, y1 = POOL
    holes = ([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [ST.p(*p) for p in rim(0.4)])

    def walk(name, half, tall, z, points):
        for p, q in zip(points, points[1:]):
            n = max(1, int(math.dist(p, q) / 0.1))
            along = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n + 1):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                hit = tree.ray_cast(at, down, 0.9)[0]
                floor = hit.z if hit else None if any(inside(at, h) for h in holes) else 0.0  # the city's own ground
                if floor is None or abs(floor - z) > 0.2:
                    return '{}: no floor at {}'.format(name, tuple(round(v, 2) for v in at))
                z = floor
                over = tree.ray_cast(Vector((at.x, at.y, z + 0.3)), up, tall - 0.3)[0]
                if over:
                    return '{}: only {:.2f} m high at {}'.format(name, over.z - z, tuple(round(v, 2) for v in at))
                for h in (0.5, 1.0, tall - 0.1):
                    for side in (Vector((-along.y, along.x, 0)), Vector((along.y, -along.x, 0)), along):
                        wall_ = tree.ray_cast(Vector((at.x, at.y, z + h)), side, half if side is not along else 0.36)
                        if wall_[0]:
                            return '{}: {:.2f} m from a wall at {}, height {}'.format(name, wall_[3], tuple(round(v, 2) for v in at), h)
    for name, (half, tall, z, points) in ROUTES.items():
        wrong = walk(name, half, tall, z, points)
        print('   ' + (wrong or 'way open: ' + name))
        bad += [wrong] if wrong else []
    assert not bad, bad


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    at = dict(at=list(C), front=[round(v, 4) for v in FRONT])

    def ring(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    x0, x1, y0, y1 = POOL
    c = 0.3
    old['landmarks'][CLUB] = dict(at, hides='Sporting', replaces=ring(REPLACES))
    old['landmarks'][GROUNDS] = dict(at, opening=ring([(x0 - c, y0 - c), (x1 + c, y0 - c), (x1 + c, y1 + c), (x0 - c, y1 + c)]))
    old['landmarks'][STADIUM] = dict(at, opening=ring([ST.p(*p) for p in rim(0.4)]))
    clear = [[*ring([(x, y)])[0], r] for x, y, r in ((-33.6, -47.5, 3.4), (-33.6, -51, 3.4), (147.6, -47.5, 5.5), (147.6, -51, 5.5), (-98, -50, 1.6), (-39.8, -18.4, 3.0), (-28.6, -17.6, 3.4))]
    old['props'][CLUB] = dict(instead=ring(RING), keepClear=clear, lights=lights(), instances=props())
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    print('   props:', {k: len(v) for k, v in old['props'][CLUB]['instances'].items()})


def trees():
    beech = build_props.tree('SM_Tree_Fagus_A', 17, 14.5, 2.6, 0.34, (4.3, 4.3, 5.7), 8.4, 'M_Bark_Tilia', 'M_Leaves_Fagus', 2500, 1.25, 0.3)
    poplar = build_props.tree('SM_Tree_Populus_A', 23, 21.0, 1.4, 0.30, (1.75, 1.75, 9.6), 11.0, 'M_Bark_Tilia', 'M_Leaves_Tilia', 2400, 1.05, 0.3)
    return beech, poplar


VIEWS = {  # target, eye, lens
    'Above': ((25, 25, 0), (40, -190, 150), 30),
    'Entrance': ((-34.0, -13, 2.6), (-34.8, -33, 1.7), 24),
    'Hall': ((-35, 6, 1.9), (-33.6, -11.8, 2.4), 20),
    'Terrace': ((-34, 7, 2.5), (-24, 20.5, 2.2), 22),
    'Pool': ((-30, 50, 0), (-66, 18, 6), 24),
    'Tower': ((-16, 64, 2.5), (-34, 55, 1.6), 30),
    'Stadium': ((190, -7, -1), (172, -31, 6.5), 22),
    'Stadium_Court': ((*ST.p(0, 14), -0.8), (*ST.p(0, -12.4), -1.0), 22),
    'Training': ((-110, -20, 3), (-129, 5.5, 2.0), 20),
    'Clay': ((70, -5, 1), (47, 21, 7), 26),
    'Courts_South': ((140, 30, 0), (90, 66, 16), 26),
    'Horseshoe': ((13, 64, 1.5), (-8, 62, 2.4), 22),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    made = [club(), grounds(), stadium()]
    grown = list(trees())
    for a in made:
        print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes')
    check_routes(made)
    if not args or 'none' in args:  # with a list of views nothing is written but the pictures
        for o in made + grown:
            o.export()
        placement()
    for a in made:
        a.place()
    if not args or 'none' in args:
        for i, tree in enumerate(grown):  # beside the club, only in the .blend (preview_city.py takes them from there)
            tree.place((14 * i, -80, 0))
        nt.save('Circolo_Stampa')
        for o in [o for o in bpy.context.scene.objects if '_Tree_' in o.name]:
            bpy.data.objects.remove(o)
        nt.write_qa('A7_Circolo_Stampa', made + grown)
    if 'none' in args:
        return
    # the trees of the club, as the game has them (beeches and poplars; the others are drawn by preview_city.py)
    where = json.loads((nt.ART / 'placements.json').read_text(encoding='utf-8'))['props'].get(CLUB, {}).get('instances', {})
    for t in grown:
        parts = [o for o in t._objects(False) if not o.name.startswith('UCX_')]
        for e, s, _deg, k, up in where.get(t.name, []):
            d = (e - C[0], s - C[1])
            for o in parts:
                c = o.copy()
                c.location = (d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1]), up + 0.05)
                c.scale = (k, k, k)
                bpy.context.scene.collection.objects.link(c)
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 150), ground=False)
    for e, s, z, cd, _r in lights():
        light = bpy.data.lights.new('Lamp', 'POINT')
        light.energy, light.shadow_soft_size = cd * 8, 0.3
        o = bpy.data.objects.new('Lamp', light)
        d = (e - C[0], s - C[1])
        o.location = (d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1]), z - 0.2)
        if z < 8:
            bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not args or name in args:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Circolo_Stampa_{}.jpg'.format(name), (1200, 800), 16)


if __name__ == '__main__':
    main()
