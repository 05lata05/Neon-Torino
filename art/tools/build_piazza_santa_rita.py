"""Piazza Santa Rita da Cascia (A7), the crossroads in front of the Santuario, where the game begins.

    blender --background --python art/tools/build_piazza_santa_rita.py      (or plain Python with bpy)
    python tools/street_scene.py --layout                                    (afterwards: trees, lamps, parked cars)

Real data, OpenStreetMap (metres [east, south] from the export's origin): the four paved islands (ways 482460580-3), the two
painted traffic islands (1219384285-6), the three lawns (288835312, 288835317, 288835318), every tree of the four curved
rows (288835313-6: one node, one tree), the wall of the churchyard with its gate (191485944, 191485945).
From the aerial photos of Regione Piemonte (2010) and Geoportale Nazionale (2012), looked at and never copied: beige paving
with a paler border along the kerb, low concrete kerbs around the lawns, bushes on the long middle lawn, white lines around
the traffic islands. OpenStreetMap says the northern island is asphalt; in the photos it is paved like the others, so it is here.
Invented details: height of kerbs and wall, the railing on the wall, the churchyard with its slabs, steps and lawns, the
flowers and where they stand, the four planters, lamps and bins, the two poles with the floodlights of the Santuario.
The trees in front of the main door of the church are left out, as asked by the owner of the project.

Frame: x = east, y = north, pivot = the export's origin plus C. Benches, tap and traffic lights come from OpenStreetMap
through the game; trees, lamps and bins from art/placements.json, written by this script.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401 (first: it makes bmesh importable)
from mathutils.geometry import tessellate_polygon  # noqa: E402

import nt_art as nt  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Piazza_Santa_Rita'
C = (-20.0, -15.0)
WEST = [(-67.9, -29.4), (-67.7, -27.0), (-65.7, -4.5), (-64.7, 5.6), (-58.6, 2.8), (-53.4, -5.5), (-52.2, -12.3), (-54.6, -20.7),
        (-61.2, -27.8), (-65.9, -30.1)]
SOUTH = [(-38.6, 43.8), (-32.3, 24.9), (-25.4, 14.7), (-16.4, 8.0), (-4.8, 5.5), (8.3, 7.3), (22.5, 13.7), (29.3, 17.9), (28.3, 19.8),
         (-37.2, 44.4)]
EAST = [(24.9, -52.4), (10.5, -38.4), (7.0, -31.6), (5.9, -24.5), (7.7, -16.0), (12.0, -7.8), (20.7, -0.4), (30.8, 4.3), (35.6, 3.8),
        (30.5, -50.4), (28.1, -50.1)]
NORTH = [(-73.8, -46.6), (-64.1, -41.0), (-49.2, -37.9), (-36.4, -37.7), (-24.7, -41.1), (-15.0, -47.6), (-6.2, -56.5), (-2.3, -64.6),
         (-3.0, -72.1), (-5.6, -74.5), (-9.2, -71.3)]
ISLANDS = [WEST, SOUTH, EAST, NORTH]
PAINTED = [[(0.7, -13.4), (2.8, -10.0), (6.0, -6.3), (9.7, -2.1), (9.0, -0.8), (4.2, -2.0), (-2.0, -2.5), (-6.1, -2.6), (-3.5, -5.4), (-1.3, -8.8)],
           [(-52.6, -29.6), (-52.0, -31.0), (-36.2, -30.1), (-40.5, -25.5), (-43.6, -20.6)]]
MIDDLE = [(-21.4, -4.0), (-18.5, -5.7), (-15.9, -7.9), (-13.4, -10.3), (-11.4, -13.0), (-9.5, -16.5), (-8.4, -19.4), (-8.0, -22.6), (-8.6, -25.2),
          (-9.6, -26.4), (-10.7, -27.0), (-12.2, -26.7), (-25.4, -7.4), (-26.2, -5.8), (-25.9, -4.4), (-25.0, -3.7), (-23.8, -3.5)]
LAWNS = [MIDDLE,
         [(-61.4, 23.4), (-61.3, 25.8), (-52.0, 32.2), (-49.8, 31.9), (-47.3, 19.6), (-48.0, 17.8), (-49.7, 17.4)],
         [(14.7, -69.4), (16.2, -69.8), (20.5, -67.7), (21.1, -66.7), (21.1, -65.8), (20.6, -64.4), (12.4, -56.9), (11.5, -56.5), (10.4, -56.8),
          (9.9, -57.5), (9.8, -58.6)]]
TREES = [(-54.5, -43.7), (-47.8, -43.3), (-42.2, -43.2), (-37.4, -43.6), (-32.5, -44.6), (-26.4, -46.5), (-22.3, -48.5), (-18.8, -51.0),
         (-14.2, -54.9), (-10.8, -58.0), (25.8, -44.2), (21.5, -41.2), (18.0, -37.6), (14.6, -32.4), (13.2, -27.9), (12.6, -22.2), (13.8, -15.8),
         (16.3, -11.4), (19.9, -7.0), (24.8, -3.9), (8.4, 13.9), (3.7, 12.1), (-3.4, 11.5), (-8.3, 12.3), (-15.2, 14.8), (-20.0, 18.7),
         (-23.6, 23.1), (-26.7, 27.7), (-65.3, -24.8), (-61.3, -21.8), (-59.1, -18.4), (-58.1, -14.4), (-57.8, -9.8), (-59.1, -5.2), (-62.1, -0.5)]
CHURCH, CHURCH_FRONT = (-2.4, 41.0), (-0.362, -0.932)  # art/placements.json: middle of the front, where it looks
WALLS = [[(-7.7, 35.0), (-35.7, 45.5), (-37.5, 50.5), (-39.4, 55.6)], [(-1.6, 33.3), (27.5, 22.0), (29.6, 23.1), (53.2, 34.6)]]
FLOODS = [(-27.5, 30.5), (17.0, 14.5)]  # also in City/CityWeather.cpp, which puts the light there
FLOOD_H = 8.0
KERB, PAVED, ROAD = 0.20, 0.195, 0.084  # the road of the map is at 0.08, its generic sidewalks at 0.05: both are covered
PAVING, BORDER, CONCRETE, GRASS = 'M_Paving_Blocks', 'M_Luserna_Stone', 'M_Concrete_Stadium', 'M_Grass_Park'
ASPHALT, WHITE, IRON, STONE = 'M_Asphalt_City', 'M_Road_Paint_White', 'M_Metal_DarkGreen', 'M_Stone_Light'


def xy(p):
    return p[0] - C[0], -(p[1] - C[1])


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def edge_dist(p, ring):
    return min(seg_dist(p, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))


def inside(p, ring):
    hit = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def ccw(ring):
    """The ring in the model's x, y, counterclockwise."""
    pts = [xy(p) for p in ring]
    return pts if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]


def rounded(pts, cut=0.28, times=2):
    """Corner cutting: the kerbs of the square are curves, the data has a point every few metres."""
    for _ in range(times):
        out = []
        for a, b in zip(pts, pts[1:] + pts[:1]):
            k = min(cut, 1.2 / (math.dist(a, b) or 1))
            out += [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k), (b[0] + (a[0] - b[0]) * k, b[1] + (a[1] - b[1]) * k)]
        pts = out
    return pts


def inset(pts, d):
    out, n = [], len(pts)
    for i in range(n):
        a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
        u, v = Vector((p[0] - a[0], p[1] - a[1])).normalized(), Vector((b[0] - p[0], b[1] - p[1])).normalized()
        m = Vector((-u.y - v.y, u.x + v.x)).normalized()
        k = d / max(0.5, m.dot(Vector((-u.y, u.x))))
        out.append((p[0] + m.x * k, p[1] + m.y * k))
    return out


def fill(a, pts, z, mat):
    v = [Vector((*p, z)) for p in pts]
    for t in tessellate_polygon([v]):
        p, q, r = (v[i] for i in t)
        up = (q - p).cross(r - p).z
        if abs(up) > 1e-6:
            a.quad([tuple(p), tuple(q), tuple(r)] if up > 0 else [tuple(p), tuple(r), tuple(q)], mat)


def band(a, outer, inner, z, mat):
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        a.quad([(*outer[i], z), (*outer[j], z), (*inner[j], z), (*inner[i], z)], mat)


def skirt(a, pts, z0, z1, mat):
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        a.quad([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], mat)


def hull(a, pts, z0, z1):
    pts, out = sorted(set(pts)), []
    for run in (pts, pts[::-1]):  # the convex outline: a UCX_ shape has no points inside
        side = []
        for p in run:
            while len(side) > 1 and (side[-1][0] - side[-2][0]) * (p[1] - side[-2][1]) - (side[-1][1] - side[-2][1]) * (p[0] - side[-2][0]) < 1e-3:
                side.pop()
            side.append(p)
        out += side[:-1]
    a.collide_hull([(*p, z) for p in out for z in (z0, z1)])


def spans(ring, step=6.0):
    """(middle, length, degrees) of short straight pieces along an open line."""
    for p, q in zip(ring, ring[1:]):
        d = math.dist(p, q)
        n = max(1, round(d / step))
        for i in range(n):
            s, t = i / n, (i + 1) / n
            m = ((p[0] + (q[0] - p[0]) * (s + t) / 2), (p[1] + (q[1] - p[1]) * (s + t) / 2))
            yield m, d / n, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


# ---- the mesh ----

def road(a):
    """The carriageway in one piece, over the strips of road and sidewalk that the map generates."""
    ring = [NORTH[0], NORTH[10], NORTH[8], (10.0, -66.0), (24.9, -57.0), EAST[9], EAST[8], SOUTH[7], SOUTH[0], (-52.0, 33.0), (-62.0, 25.0), WEST[3], WEST[0]]
    pts = ccw(ring)
    fill(a, pts, ROAD, ASPHALT)
    hull(a, pts, -0.3, ROAD)
    for ring in PAINTED:
        pts = inset(rounded(ccw(ring), times=1), 0.15)
        band(a, pts, inset(pts, 0.14), ROAD + 0.005, WHITE)


def islands(a):
    for ring in ISLANDS:
        edge = rounded(ccw(ring))
        kerb, border = inset(edge, 0.16), inset(edge, 1.3)
        skirt(a, edge, 0.0, KERB, BORDER)
        band(a, edge, kerb, KERB, BORDER)
        skirt(a, kerb[::-1], PAVED, KERB, BORDER)
        band(a, kerb, border, PAVED, CONCRETE)
        fill(a, border, PAVED, PAVING)
        hull(a, edge, -0.3, PAVED)


def lawns(a, rnd):
    for k, ring in enumerate(LAWNS):
        edge = rounded(ccw(ring))
        kerb = inset(edge, 0.22)
        skirt(a, edge, 0.0, 0.24, CONCRETE)
        band(a, edge, kerb, 0.24, CONCRETE)
        skirt(a, kerb[::-1], 0.18, 0.24, CONCRETE)
        fill(a, kerb, 0.20, GRASS)
        hull(a, edge, -0.3, 0.21)
        # flowers in a ring behind the kerb, and thicker at one end of the middle lawn
        beds = [p for p in scatter(kerb, 0.27, rnd) if 0.35 < edge_dist(p, kerb) < 0.95]
        for p in beds:
            flower(a, p, 0.20, rnd, k)
    x, y = xy((-14.5, -17.5))
    for i in range(7):  # low round bushes along the middle lawn
        t = (i - 3) * 2.6
        bush(a, (x + t * 0.52 + rnd.uniform(-0.3, 0.3), y + t * 0.85 + rnd.uniform(-0.3, 0.3)), 0.20, rnd)


def scatter(ring, step, rnd):
    x0, x1 = min(p[0] for p in ring), max(p[0] for p in ring)
    y0, y1 = min(p[1] for p in ring), max(p[1] for p in ring)
    for i in range(int((x1 - x0) / step)):
        for j in range(int((y1 - y0) / step)):
            p = (x0 + (i + rnd.random()) * step, y0 + (j + rnd.random()) * step)
            if inside(p, ring):
                yield p


def flower(a, p, z, rnd, kind):
    """Three leaves and a small open cup."""
    h, r = rnd.uniform(0.16, 0.28), rnd.uniform(0.045, 0.07)
    t0 = rnd.uniform(0, 6.283)
    x, y = p
    for k in range(3):
        t = t0 + k * 2.094
        c, s = math.cos(t), math.sin(t)
        a.quad([(x - s * 0.02, y + c * 0.02, z), (x + s * 0.02, y - c * 0.02, z), (x + c * 0.1, y + s * 0.1, z + h * 0.75)], 'M_Metal_DarkGreen', both=True)
    mat = ('M_Paint_Red', 'M_Paint_White', 'M_Paint_Red', 'M_Light_Amber')[rnd.randrange(3)] if kind == 0 else ('M_Paint_White', 'M_Paint_Red')[rnd.randrange(2)]
    ring = [(x + r * math.cos(t0 + k * 1.2566), y + r * math.sin(t0 + k * 1.2566), z + h + 0.02) for k in range(5)]
    for k in range(5):
        a.quad([(x, y, z + h - 0.01), ring[k], ring[(k + 1) % 5]], mat, both=True)


def bush(a, p, z, rnd):
    n, r = 130, rnd.uniform(0.55, 0.8)
    a.lathe([(0.0, 0.0), (r * 0.75, 0.05), (r * 0.8, r * 0.5), (r * 0.5, r * 0.85), (0.0, r * 0.95)], (*p, z), 'M_Metal_DarkGreen', seg=10)
    for _ in range(n):
        t, v = rnd.uniform(0, 6.283), rnd.uniform(0.05, 1)
        out = Vector((math.cos(t) * math.sqrt(1 - v * v), math.sin(t) * math.sqrt(1 - v * v), v))
        c = Vector((*p, z)) + out * r * rnd.uniform(0.82, 1.0)
        n_ = (out + Vector([rnd.uniform(-0.5, 0.5) for _ in range(3)])).normalized()
        side = n_.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.3))).normalized()
        up = n_.cross(side)
        q = rnd.uniform(0.12, 0.18)
        a.quad([tuple(c + side * i * q + up * j * q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'M_Leaves_Tilia', uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])


def churchyard(a):
    """Low wall with a railing and a gate that stands open, slabs up to the portal, two steps, a lawn on each side."""
    for line in WALLS:
        pts = [xy(p) for p in line]
        for m, d, turn in spans(pts):
            a.box((d + 0.02, 0.30, 0.75), (*m, 0.375), STONE, rot=(0, 0, turn))
            a.box((d + 0.02, 0.40, 0.08), (*m, 0.79), BORDER, rot=(0, 0, turn))
            t = math.radians(turn)
            for z in (0.98, 1.72):
                a.box((d, 0.03, 0.04), (*m, z), IRON, rot=(0, 0, turn))
            n = int(d / 0.13)
            for i in range(n):
                o = (i + 0.5) / n * d - d / 2
                a.cyl(0.008, 0.98, (m[0] + math.cos(t) * o, m[1] + math.sin(t) * o, 1.32), IRON, seg=4, cap=False)
            c, s = math.cos(t), math.sin(t)
            a.collide_hull([(m[0] + c * u - s * v, m[1] + s * u + c * v, z) for u in (-d / 2, d / 2) for v in (-0.17, 0.17) for z in (0, 1.85)])
    # the strip between the paving of the island and the wall
    strip = [SOUTH[9], SOUTH[8], WALLS[1][1], WALLS[1][0], WALLS[0][0], WALLS[0][1]]
    fill(a, ccw(strip), PAVED - 0.004, BORDER)
    for part in ([SOUTH[9], SOUTH[8], WALLS[1][1], WALLS[0][1]], [WALLS[1][1], WALLS[1][0], WALLS[0][0], WALLS[0][1]]):
        hull(a, ccw(part), -0.3, PAVED - 0.004)
    fx, fy = CHURCH_FRONT[0], -CHURCH_FRONT[1]  # the model's axes
    rx, ry = -fy, fx
    x, y = xy(CHURCH)
    gate = [xy(WALLS[0][0]), xy(WALLS[1][0])]
    for p in gate:  # gate posts with a ball
        a.box((0.5, 0.5, 2.1), (*p, 1.05), STONE, bevel=0.02, rot=(0, 0, math.degrees(math.atan2(ry, rx))))
        a.box((0.62, 0.62, 0.12), (*p, 2.16), BORDER, bevel=0.02, rot=(0, 0, math.degrees(math.atan2(ry, rx))))
        a.lathe([(0.0, 0), (0.1, 0.02), (0.2, 0.2), (0.1, 0.38), (0.0, 0.42)], (*p, 2.2), STONE, seg=12)
        a.collide((0.6, 0.6, 2.2), (*p, 1.1))

    def at(u, v):  # u metres to the side, v metres out of the front
        return x + rx * u + fx * v, y + ry * u + fy * v
    # slabs from the gate to the front, over the whole width of the church
    fill(a, order([at(-12, 0.0), at(12, 0.0), at(12, 2.6), at(3.6, 2.6), at(3.6, 7.6), at(-3.6, 7.6), at(-3.6, 2.6), at(-12, 2.6)]), 0.115, BORDER)
    hull(a, [at(-12, 0), at(12, 0), at(12, 2.6), at(-12, 2.6)], -0.3, 0.115)
    hull(a, [at(-3.6, 0), at(3.6, 0), at(3.6, 7.6), at(-3.6, 7.6)], -0.3, 0.115)
    for s in (-1, 1):
        ring = order([at(s * 3.75, 2.75), at(s * 12, 2.75), at(s * 12, 5.6), at(s * 3.75, 5.6)])
        fill(a, ring, 0.14, GRASS)
        skirt(a, ring, 0.0, 0.14, CONCRETE)
        hull(a, ring, -0.3, 0.14)


def order(pts):
    return pts if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])) > 0 else pts[::-1]


def planters(a, rnd):
    """Four round stone planters with flowers on the island of the church, two on each side of the way to the door."""
    for s in (-1, 1):
        for v in (13.0, 19.0):
            x, y = xy((CHURCH[0] + CHURCH_FRONT[0] * v - CHURCH_FRONT[1] * s * 5.0, CHURCH[1] + CHURCH_FRONT[1] * v + CHURCH_FRONT[0] * s * 5.0))
            a.lathe([(0.0, 0), (0.42, 0.0), (0.45, 0.06), (0.62, 0.5), (0.66, 0.52), (0.66, 0.6), (0.56, 0.6), (0.54, 0.52), (0.0, 0.54)], (x, y, PAVED), STONE, seg=24)
            for _ in range(34):
                t, r = rnd.uniform(0, 6.283), 0.5 * math.sqrt(rnd.random())
                flower(a, (x + math.cos(t) * r, y + math.sin(t) * r), PAVED + 0.52, rnd, 0)
            a.collide((1.15, 1.15, 0.8), (x, y, PAVED + 0.4))


def floodlights(a):
    aim = xy(CHURCH)
    for p in FLOODS:
        x, y = xy(p)
        turn = math.atan2(aim[1] - y, aim[0] - x)
        c, s = math.cos(turn), math.sin(turn)
        a.lathe([(0.16, 0), (0.16, 0.06), (0.1, 0.1), (0.055, FLOOD_H), (0.0, FLOOD_H + 0.02)], (x, y, PAVED), IRON, seg=14)
        a.box((0.06, 1.2, 0.06), (x, y, FLOOD_H - 0.1), IRON, rot=(0, 0, math.degrees(turn)))
        for o in (-0.42, 0.42):
            q = (x + c * 0.12 - s * o, y + s * 0.12 + c * o)
            a.box((0.16, 0.46, 0.34), (*q, FLOOD_H + 0.06), 'M_Metal_Black', bevel=0.015, rot=(0, -20, math.degrees(turn)))
            a.box((0.01, 0.40, 0.28), (q[0] + c * 0.083, q[1] + s * 0.083, FLOOD_H + 0.09), 'M_Light_White', rot=(0, -20, math.degrees(turn)))
        a.collide((0.25, 0.25, FLOOD_H), (x, y, FLOOD_H / 2))


def square():
    a, rnd = Asset(NAME, 'Landmarks', 90000), random.Random(1933)
    road(a)
    islands(a)
    lawns(a, rnd)
    churchyard(a)
    planters(a, rnd)
    floodlights(a)
    return a


# ---- what stands in it ----

def door_way(p):
    """Distance from the line that leaves the main door of the church."""
    dx, dy = p[0] - CHURCH[0], p[1] - CHURCH[1]
    return abs(dx * CHURCH_FRONT[1] - dy * CHURCH_FRONT[0])


def props():
    rnd = random.Random(8)
    out = {'SM_Tree_Tilia_A': [], 'SM_Tree_Tilia_B': [], 'SM_Lamp_Turin_A': [], 'SM_Bin_Street': []}
    trees = [p for p in TREES if door_way(p) > 5.0]
    for p in trees:
        out['SM_Tree_Tilia_' + rnd.choice('AB')].append([*p, round(rnd.uniform(0, 360), 1), round(rnd.uniform(0.72, 0.92), 2), PAVED])
    for ring in ISLANDS:
        line = [p for p in ring]
        cx, cy = sum(p[0] for p in line) / len(line), sum(p[1] for p in line) / len(line)
        run, last = 5.0, None
        for p, q in zip(line, line[1:] + line[:1]):
            d = math.dist(p, q)
            while run < d:
                e = (p[0] + (q[0] - p[0]) * run / d, p[1] + (q[1] - p[1]) * run / d)
                k = 0.75 / (math.dist(e, (cx, cy)) or 1)
                e = (e[0] + (cx - e[0]) * k, e[1] + (cy - e[1]) * k)
                run += 3.0
                if all(math.dist(e, t) > 2.2 for t in TREES + FLOODS) and edge_dist(e, ring) > 0.4 and all(
                        math.dist(e, o[:2]) > 17 for o in out['SM_Lamp_Turin_A']) and door_way(e) > 3.5:
                    turn = math.degrees(math.atan2(e[1] - cy, e[0] - cx)) % 360  # the arm reaches over the road
                    out['SM_Lamp_Turin_A'].append([round(e[0], 2), round(e[1], 2), round(turn, 1), 1.0, PAVED])
                    last = (e, turn)
            run -= d
        if last:
            (e, turn), t = last, math.radians(last[1] + 90)
            out['SM_Bin_Street'].append([round(e[0] + math.cos(t) * 1.4, 2), round(e[1] + math.sin(t) * 1.4, 2), round(turn, 1), 1.0, PAVED])
    return out


def keep_clear():
    """Circles on the islands and lawns: the game parks no car on them."""
    out = []
    for ring in ISLANDS + LAWNS:
        x0, x1 = min(p[0] for p in ring), max(p[0] for p in ring)
        y0, y1 = min(p[1] for p in ring), max(p[1] for p in ring)
        for i in range(int((x1 - x0) / 1.5) + 1):
            for j in range(int((y1 - y0) / 1.5) + 1):
                p = (x0 + 1.5 * i, y0 + 1.5 * j)
                if inside(p, ring) and 1.0 < edge_dist(p, ring) < 2.8:
                    out.append([round(p[0], 1), round(p[1], 1), 1.0])
    return out


def main():
    nt.reset()
    a = square()
    a.export()
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['landmarks'][NAME] = dict(at=list(C), front=[0.0, 1.0])
    ring = [NORTH[0], NORTH[10], NORTH[8], (22.0, -69.0), EAST[9], EAST[8], SOUTH[7], SOUTH[8], SOUTH[0], (-52.0, 33.0), (-62.0, 26.0), WEST[3], WEST[0]]
    old.setdefault('props', {})[NAME] = dict(instead=[list(p) for p in ring], keepClear=keep_clear(), instances=props())
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')
    a.place()
    x, y = xy((-4, 28))
    nt.studio((x, y + 2, 1.0), (x + 9, y + 19, 3.2), 32, sun=(50, 0, 200))
    nt.render(nt.ART / 'renders' / 'A7_Piazza_Santa_Rita_Churchyard.jpg', (1100, 700), 20)
    x, y = xy((-16, -14))
    nt.camera((x, y, 0.3), (x + 9, y - 13, 5.0), 30)
    nt.render(nt.ART / 'renders' / 'A7_Piazza_Santa_Rita_Lawn.jpg', (1100, 700), 20)
    nt.save('Piazza_Santa_Rita')
    nt.write_qa('A7_Piazza_Santa_Rita', [a])


if __name__ == '__main__':
    main()
