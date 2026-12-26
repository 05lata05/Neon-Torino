"""Centrale del Latte di Torino, via Filadelfia 220 (A7): the milk plant of 1949-52 by Luigi Buffa, outside and in the great hall.

    blender --background --python art/tools/build_centrale_latte.py -- [draft] [none | views...]
    python tools/street_scene.py --layout                                    (afterwards: lamps, no cars in front of the gate)

Real data: outlines of site, buildings and water tower from OpenStreetMap (ways 242182366, 253573851-857; hall 18 m high, tower
22 m). Look from the entry of the Atlante dell'architettura contemporanea (Ministero della Cultura; photographs of 2018 only looked
at, nothing copied): the roof of the hall hangs from parabolic arches of concrete, daylight comes through round skylights, two low
triangular canopies stand beside its front, entrance under a long roof on via Filadelfia between brick walls, two long
white wings, water tower on concrete legs, chimney, steel silos and blue sheds behind.
Invented details: number of arches (ten, counted on photographs taken aslant), all heights but the two above, position and
height of the chimney (35 m, worked out from two photographs), everything inside the hall (tanks, filling line, stairs), what stands in
the rear yard, lamps. The flags are plain: no trademarks but the name over the gate. A real company: scenery only, never the
target of a mission (docs/REALISM.md).

Frame: x along via Filadelfia, y inwards (the street is at -y), pivot = middle of the hall.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import build_pala_inalpi as pala  # noqa: E402
import nt_art as nt  # noqa: E402
from build_piscina_monumentale import Wall, block, plate  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Centrale_Latte'
C, FRONT, ALONG = (-760.0, 94.75), (-0.4387, 0.89863), (0.89863, 0.4387)
X, Y0, Y1 = 14.5, -35.4, 35.3  # the hall
ARCH, TOP, EAVES, RIDGE = 15.6, 18.0, 5.6, 8.6
BAYS = [-33.6 + 7.45 * k for k in range(10)]
GROUND = 0.085
WHITE, INNER, BRICK, CONCRETE = 'M_Plaster_White', 'M_Plaster_White', 'M_Brick_Turin', 'M_Concrete_Stadium'
STEEL, SILVER, BLACK, BLUE, SHEET = 'M_Metal_Grey', 'M_Paint_Silver', 'M_Metal_Black', 'M_Paint_Blue', 'M_Paint_Sky'
GLASS, LIGHT, ROOF, PAINT, FLOOR = 'M_Glass_Dark', 'M_Light_White', 'M_Roof_Flat', 'M_Paint_White', 'M_Floor_Resin'
PLAIN = (WHITE, INNER)
LAMPS = []


def world(x, y):
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def lamp(x, y, z, cd, reach):
    LAMPS.append((x, y, z, cd, reach))


def arch_z(x):
    return TOP * (1 - (x / ARCH) ** 2)


def roof_z(x):
    return EAVES + (RIDGE - EAVES) * (1 - (x / X) ** 2)


def ribbon(a, line, y, w, mat):
    """A beam bent along line = [(x, z above, z below)], w thick along y: one closed skin."""
    rows = [[(x, y - w / 2, hi), (x, y + w / 2, hi), (x, y + w / 2, lo), (x, y - w / 2, lo)] for x, hi, lo in line]
    for k in range(4):
        q = (k + 1) % 4
        a.grid([[row[k], row[q]] for row in rows], mat, smooth=False, flip=line[0][0] < line[-1][0])
    for row in (rows[0], rows[-1]):
        x = 1 if row is rows[-1] else -1
        a.quad(row[::-1 if (row[0][0] > 0) == (x > 0) else 1], mat)


def sheet(a, pts, mat):
    """A thin slab seen from both sides."""
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0])).normalized() * 0.02
    a.quad([Vector(p) + n for p in pts], mat)
    a.quad([Vector(p) - n for p in reversed(pts)], mat)


def hall(a):
    n = 28
    xs = [-ARCH + 2 * ARCH * k / n for k in range(n + 1)]
    for y in BAYS:
        line = []
        for x in xs:  # 0.7 m thick, square to the curve
            slope = -2 * TOP * x / ARCH ** 2
            line.append((x, arch_z(x), max(-0.4, arch_z(x) - 0.7 * math.hypot(1, slope))))
        ribbon(a, line, y, 0.55, CONCRETE)
        for k in range(-4, 5):  # hangers
            x = k * 2.7
            if arch_z(x) - 0.7 > roof_z(x) + 0.3:
                a.box((0.16, 0.22, arch_z(x) - 0.6 - roof_z(x)), (x, y, (arch_z(x) - 0.6 + roof_z(x)) / 2), CONCRETE)
        for s in (-1, 1):
            a.collide_hull([(s * x, y + d, z) for d in (-0.28, 0.28) for x, z in ((15.6, 0), (14.7, 0), (14.4, 2.6), (13.5, 2.6))])
    # the hanging roof with its round skylights: outside above, white below
    m = 16
    rs = [-X - 0.6 + (2 * X + 1.2) * k / m for k in range(m + 1)]
    for z, mat, flip in ((0.18, ROOF, False), (0.0, INNER, True)):
        a.grid([[(x, y, roof_z(x) + z) for x in (rs[::-1] if flip else rs)] for y in (Y0 - 0.8, 0.0, Y1 + 0.8)], mat)
    for s in (-1, 1):
        y = Y0 - 0.8 if s < 0 else Y1 + 0.8
        ribbon(a, [(x, roof_z(x) + 0.3, roof_z(x) - 0.1) for x in rs], y, 0.25, CONCRETE)
        a.box((0.25, Y1 - Y0 + 1.6, 0.4), (s * (X + 0.6), 0, roof_z(X + 0.6) + 0.1), CONCRETE)
    for i, (y0, y1) in enumerate(zip(BAYS, BAYS[1:])):
        for k in range(-3, 4):
            x, y = k * 3.6 + (0.9 if i % 2 else -0.9), (y0 + y1) / 2
            if abs(x) < 12.5:
                tilt = math.degrees(math.atan2(2 * (RIDGE - EAVES) * x / X ** 2, 1))
                a.cyl(0.62, 0.36, (x, y, roof_z(x) + 0.14), LIGHT, seg=16, rot=(0, tilt, 0))
        if i % 2 == 0:
            for x in (-7.0, 7.0):
                lamp(x, (y0 + y1) / 2, roof_z(x) - 0.5, 170, 20)
    # side walls: a low wall and a long strip of windows; gate-like doors
    for s in (-1, 1):
        p, q = (s * X, Y0), (s * X, Y1)
        cuts = [(y0 + 0.5 - Y0, y1 - 0.5 - Y0, 3.0, 5.1, 'dark') for y0, y1 in zip(BAYS, BAYS[1:])]
        if s < 0:
            p, q = q, p
            cuts = [(Y1 - Y0 - h[1], Y1 - Y0 - h[0], *h[2:]) for h in cuts]
        Wall(a, p, q, 0, roof_z(X), cuts, t=0.3, mats=PLAIN, hard=False).box(0, Y1 - Y0, -0.15, 0.15, 0, roof_z(X), None, True)
    # the two ends: doors, strip of windows, glazed arc under the roof
    for s in (-1, 1):
        y = Y0 if s < 0 else Y1
        p, q = (s * X, y), (-s * X, y)
        holes = [(c - 2.0 + X, c + 2.0 + X, 0, 3.4, 'open') for c in (-7.0, 7.0)] + [(c - 1.9 + X, c + 1.9 + X, 1.1, 3.4, 'grid') for c in (-1.9, 1.9)]
        Wall(a, p, q, 0, 3.9, holes, t=0.3, mats=PLAIN)
        steps = [-X + 2 * X * k / 20 for k in range(21)]
        for u, v in zip(steps, steps[1:]):
            low = min(roof_z(u), roof_z(v))
            a.box((0.07, 0.12, low - 3.9), (u, y, (low + 3.9) / 2), BLACK)
            for z in (4.6, 5.4, 6.4, 7.4):
                if z < low:
                    a.box((v - u, 0.1, 0.05), ((u + v) / 2, y, z), BLACK)
        a.collide((2 * X, 0.3, 4.6), (0, y, 6.2))
        for c in (-7.0, 7.0):  # sliding doors, open
            a.box((2.0, 0.08, 3.3), (c + 3.1, y + s * 0.22, 1.7), BLUE)
            a.box((2.0, 0.08, 3.3), (c - 3.1, y + s * 0.22, 1.7), BLUE)
            a.box((8.4, 0.12, 0.12), (c, y + s * 0.24, 3.42), STEEL)
    block(a, -X, X, Y0, Y1, -0.1, 0.12, FLOOR)
    # the triangular canopies beside the front, beams above the slab
    for s in (-1, 1):
        shape = [(s * 14.8, -36.0), (s * 33.0, -36.0), (s * 14.8, -21.0)][::s]
        plate(a, shape, 4.3, 4.5, CONCRETE)
        for k in range(4):
            x = 16.5 + 4.0 * k
            y = -21.0 - 15.0 * (x - 14.8) / 18.2
            a.box((0.3, y + 36.0, 0.35), (s * x, (y - 36.0) / 2, 4.66), CONCRETE)
        for x, y in ((16.0, -35.2), (23.0, -35.2), (30.0, -35.2), (22.0, -28.0)):
            a.cyl(0.16, 4.3, (s * x, y, 2.15), CONCRETE, seg=12)
            a.collide((0.3, 0.3, 4.3), (s * x, y, 2.15))
        lamp(s * 21.0, -32.0, 4.1, 60, 14)


def tank(a, x, y, r, z0, z1, mat=SILVER, seg=24, hard=True):
    a.lathe([(0.0, z0), (r * 0.6, z0), (r, z0 + r * 0.25), (r, z1 - r * 0.3), (r * 0.7, z1 - r * 0.08), (0.0, z1)], (x, y, 0), mat, seg=seg)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        a.box((0.12, 0.12, z0 + 0.4), (x + r * 0.75 * math.cos(t), y + r * 0.75 * math.sin(t), (z0 + 0.4) / 2), STEEL)
    for z in (z0 + (z1 - z0) * 0.35, z0 + (z1 - z0) * 0.65):
        a.cyl(r + 0.02, 0.05, (x, y, z), STEEL, seg=seg, cap=False)
    if hard:
        a.collide((r * 1.7, r * 1.7, z1), (x, y, z1 / 2))


def machines(a):
    """Inside the hall: tanks on the left, a filling line with its bottles on the right, a clear way down the middle and through both doors."""
    f = 0.12
    for k in range(6):
        y = -24.0 + 7.45 * k
        tank(a, -11.6, y, 1.3, 0.7, 4.4)
        a.tube([(-11.6, y, 4.35), (-11.6, y, 4.75), (-9.7, y, 4.75), (-9.7, y, 1.3)], 0.05, SILVER)
    a.tube([(-9.7, -25.0, 1.3), (-9.7, 14.5, 1.3)], 0.06, SILVER)
    a.collide((0.15, 39.5, 1.4), (-9.7, -5.2, 0.7))
    # conveyor in a loop between the machines
    way = [(10.9, -26.0), (10.9, 24.0)]
    a.box((0.5, 50.0, 0.08), (10.9, -1.0, f + 0.92), STEEL)
    for s in (-1, 1):
        a.box((0.04, 50.0, 0.1), (10.9 + s * 0.27, -1.0, f + 1.05), SILVER)
    for k in range(18):
        for s in (-1, 1):
            a.box((0.06, 0.06, 0.9), (10.9 + s * 0.2, way[0][1] + 2.9 * k, f + 0.45), STEEL)
    a.collide((0.6, 50.0, 1.1), (10.9, -1.0, f + 0.55))
    for k in range(150):
        y = -25.6 + 0.33 * k
        if not any(abs(y - c) < 2.0 for c in (-17.0, -4.0, 9.0)):
            a.cyl(0.045, 0.22, (10.9, y, f + 1.07), PAINT, seg=8)
            a.cyl(0.022, 0.05, (10.9, y, f + 1.2), 'M_Paint_Green' if k % 9 else 'M_Paint_Red', seg=6)
    for y, h in ((-17.0, 2.6), (-4.0, 2.2), (9.0, 2.9)):
        for z0, z1, mat in ((0, 0.8, SILVER), (1.5, h, SILVER)):
            a.box((2.2, 3.6, z1 - z0), (11.2, y, f + (z0 + z1) / 2), mat, bevel=0.05)
        a.box((2.1, 3.5, 0.7), (11.2, y, f + 1.15), GLASS)
        a.box((0.06, 0.7, 0.5), (10.05, y + 0.9, f + 1.9), BLACK)
        a.box((0.07, 0.08, 0.08), (10.05, y - 0.9, f + 2.0), 'M_Light_Green')
        a.collide((2.2, 3.6, h), (11.2, y, f + h / 2))
    for y in (17.0, 20.5, 24.0):  # pallets of cartons
        pallet(a, 6.2, y, f)
    # yellow lines of the passage
    for x in (-4.4, 4.4):
        a.box((0.12, 60.0, 0.006), (x, 0, f + 0.004), 'M_GTT_Yellow')


def pallet(a, x, y, z, layers=3):
    a.box((1.2, 0.8, 0.14), (x, y, z + 0.07), 'M_Wood_Bench')
    for k in range(layers):
        for i in range(3):
            a.box((0.38, 0.76, 0.32), (x - 0.4 + 0.4 * i, y, z + 0.31 + 0.34 * k), (SHEET, PAINT, SHEET)[(i + k) % 3])
    a.collide((1.2, 0.8, 0.2 + 0.34 * layers), (x, y, z + 0.1 + 0.17 * layers))


def low(a, ring, h, windows=None, band=None, mat=WHITE):
    """A flat-roofed building over an outline (counterclockwise): walls with strips of dark windows, white edge of the roof."""
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        d = math.dist(p, q)
        cuts = []
        if d > 4 and windows:
            k = max(1, int((d - 1.0) / 2.6))
            for z0, z1 in windows:
                cuts += [(0.5 + (d - 1.0) * j / k + 0.2, 0.5 + (d - 1.0) * (j + 1) / k - 0.2, z0, z1, 'dark') for j in range(k)]
        Wall(a, p, q, 0, h, cuts, t=0.3, mats=(mat, INNER), hard=False).box(0, d, -0.15, 0.15, 0, h, None, True)
        Wall(a, p, q, h, h + 0.35, t=0.8, mats=(CONCRETE, CONCRETE), hard=False)
        if band:
            Wall(a, p, q, band[0], band[1], t=0.42, mats=(BLUE, BLUE), hard=False)
    plate(a, ring, h - 0.15, h + 0.1, ROOF)


def buildings(a):
    two = [(1.2, 2.8), (4.6, 6.2)]
    low(a, [(12.4, -73.2), (74.3, -73.6), (74.4, -62.4), (57.7, -62.3), (57.7, -18.8), (48.0, -18.8), (48.0, -62.0), (12.4, -62.0)], 7.4, two, (3.5, 4.0))
    low(a, [(14.9, -18.8), (56.8, -18.8), (56.8, -8.1), (14.9, -8.1)], 7.4, two)
    low(a, [(-62.0, -72.3), (-17.8, -73.0), (-17.5, -61.1), (-47.4, -61.1), (-47.8, -48.1), (-61.6, -48.2)], 7.4, two, (3.5, 4.0))
    low(a, [(-61.4, 50.4), (-43.2, 50.0), (-42.5, 56.0), (54.7, 56.0), (54.9, 67.7), (-61.4, 67.7)], 4.6, [(2.6, 3.8)])
    low(a, [(55.0, 59.4), (62.8, 59.3), (62.1, 47.3), (66.7, 41.2), (66.8, 29.6), (74.2, 29.4), (74.8, 67.9), (55.0, 67.7)], 6.8, two)
    # the white store with its pitched roof
    x0, x1, y0, y1 = 64.2, 74.6, -34.8, 29.4
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        Wall(a, p, q, 0, 5.0, t=0.3, mats=PLAIN)
    m = (x0 + x1) / 2
    for s in (-1, 1):
        e = x0 - 0.4 if s < 0 else x1 + 0.4
        sheet(a, [(m, y0 - 0.4, 6.8), (e, y0 - 0.4, 4.9), (e, y1 + 0.4, 4.9), (m, y1 + 0.4, 6.8)], PAINT)
    for y in (y0, y1):
        sheet(a, [(x0, y, 5.0), (x1, y, 5.0), (m, y, 6.75)], WHITE)
    for k in range(6):
        block(a, x0 - 0.22, x0 - 0.1, y0 + 4 + 10 * k, y0 + 8 + 10 * k, 0, 3.8, BLUE, False)


def gate(a):
    """The entrance: a long low roof between two brick lodges, the name on its sloping edge, four flags."""
    x0, x1, y0, y1 = -17.5, 12.2, -74.6, -62.5
    for p, q in ((-17.4, -10.6), (6.2, 12.2)):
        for wall in (((p, y0 + 1.2), (q, y0 + 1.2)), ((q, y0 + 1.2), (q, y1)), ((q, y1), (p, y1)), ((p, y1), (p, y0 + 1.2))):
            d = math.dist(*wall)
            front = wall[0][1] == wall[1][1] == y0 + 1.2
            Wall(a, *wall, 0, 3.9, [(d / 2 - 0.9, d / 2 + 0.9, 0.1, 2.6, 'dark')] if front else [(d / 2 - 1.0, d / 2 + 1.0, 1.2, 2.5, 'dark')], t=0.3, mats=(BRICK, INNER))
    block(a, -3.4, -1.0, y0 + 4.0, y1 - 0.5, 0, 3.9, BLUE)  # the porter's box between the two lanes
    for s, x in ((-1, -3.42), (1, -0.98)):
        a.box((0.04, 3.4, 1.4), (x, (y0 + y1) / 2 + 1.7, 1.9), GLASS)
    block(a, -3.4, -1.0, y0 + 0.9, y0 + 3.2, 0, 0.55, CONCRETE)
    for k in range(3):
        a.lathe([(0.0, 0.5), (0.5, 0.6), (0.62, 1.0), (0.45, 1.45), (0.0, 1.6)], (-2.9 + 0.7 * k, y0 + 2.0, 0), 'M_Cloth_Green', seg=12)
    plate(a, [(x0 - 0.6, y0), (x1 + 0.6, y0), (x1 + 0.6, y1 + 1), (x0 - 0.6, y1 + 1)], 3.9, 4.15, CONCRETE)
    a.collide((x1 - x0 + 1.2, y1 - y0 + 1, 0.3), ((x0 + x1) / 2, (y0 + y1 + 1) / 2, 4.05))
    sheet(a, [(x0 - 0.6, y0, 4.15), (x1 + 0.6, y0, 4.15), (x1 + 0.6, y0 + 1.0, 5.1), (x0 - 0.6, y0 + 1.0, 5.1)], CONCRETE)
    text(a, 'Centrale del Latte di Torino', 1.75, ((x0 + x1) / 2, y0 + 0.1, 5.5), (0, -1, 0), 'M_Panel_Dark')
    a.box((21.0, 0.08, 0.08), ((x0 + x1) / 2, y0 + 0.2, 5.1), STEEL)
    for k in range(4):
        x = -14.6 + 7.4 * k
        a.cyl(0.05, 6.5, (x, y0 + 1.6, 7.4), PAINT, seg=8)
        a.grid([[(x + 0.05 + 0.55 * (z / 3.4) ** 0.5 * u + 0.08 * math.sin(z * 2 + k), y0 + 1.6 + 0.12 * math.sin(3 * u + z), 7.0 + z) for u in (0.0, 0.5, 1.0)] for z in (0.0, 0.8, 1.6, 2.4, 3.4)], SHEET, uvs=None)
    for x in (-7.0, 2.6):
        a.box((1.6, 0.25, 0.06), (x, (y0 + y1) / 2, 3.87), LIGHT)
        lamp(x, (y0 + y1) / 2, 3.6, 70, 14)
        for y in (y0,):
            a.box((3.4, 0.09, 0.1), (x + 1.2, y + 3.4, 1.0), 'M_Paint_Red')  # raised barriers would hide the lane: half length, to be driven round
    for x in (-14.0, 9.2):
        lamp(x, y0 - 0.6, 3.6, 40, 11)
    # the blue shelter over the parking places, in the front yard
    for k in range(6):
        a.cyl(0.08, 3.6, (-15.0 + 5.4 * k, -55.0, 1.8), PAINT, seg=10)
        a.collide((0.2, 0.2, 3.6), (-15.0 + 5.4 * k, -55.0, 1.8))
    a.box((29.0, 5.0, 0.14), (-1.5, -55.0, 3.7), SHEET, rot=(4, 0, 0))
    a.collide((29.0, 5.0, 0.2), (-1.5, -55.0, 3.7))


def tower(a):
    x0, x1, y0, y1 = 50.2, 57.2, -5.0, 9.2
    for x in (x0 + 0.9, (x0 + x1) / 2, x1 - 0.9):
        for k in range(4):
            y = y0 + 0.9 + (y1 - y0 - 1.8) * k / 3
            a.box((0.6, 0.6, 16.6), (x, y, 8.3), CONCRETE)
            a.collide((0.6, 0.6, 5.0), (x, y, 2.5))
    for z in (5.2, 10.6):
        for x in (x0 + 0.9, x1 - 0.9):
            a.box((0.35, y1 - y0 - 1.8, 0.5), (x, (y0 + y1) / 2, z), CONCRETE)
        for y in (y0 + 0.9, y1 - 0.9):
            a.box((x1 - x0 - 1.8, 0.35, 0.5), ((x0 + x1) / 2, y, z), CONCRETE)
    a.box((x1 - x0, y1 - y0, 4.4), ((x0 + x1) / 2, (y0 + y1) / 2, 18.8), CONCRETE)
    a.box((x1 - x0 + 0.5, y1 - y0 + 0.5, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, 21.1), CONCRETE)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        pala.rail(a, p, q, 21.2, 0.9, False)
    a.collide((x1 - x0, y1 - y0, 4.8), ((x0 + x1) / 2, (y0 + y1) / 2, 18.8))
    for s in (-0.22, 0.22):
        a.box((0.04, 0.04, 20.0), ((x0 + x1) / 2 + s, y0 - 0.25, 11.6), STEEL)
    for k in range(48):
        a.box((0.44, 0.03, 0.03), ((x0 + x1) / 2, y0 - 0.25, 2.2 + 0.4 * k), STEEL)
    # the chimney
    a.cyl(1.35, 35.0, (60.0, 34.0, 17.5), BRICK, seg=24, r2=0.85)
    for z, r in ((33.6, 1.0), (34.3, 1.06), (34.9, 1.0)):
        a.cyl(r, 0.3, (60.0, 34.0, z), BRICK, seg=24)
    a.collide((2.3, 2.3, 35.0), (60.0, 34.0, 17.5))
    for x, y in ((49.0, -7.5), (59.0, -7.5)):
        lamp(x, y, 2.0, 200, 24)


def yard(a):
    site = [(-61.6, -73.2), (76.0, -76.0), (78.7, -40.3), (75.2, -34.0), (75.0, 67.9), (-61.5, 67.7)]
    plate(a, site, -0.1, GROUND, 'M_Asphalt_City')
    a.collide((140.0, 144.0, GROUND + 0.1), (7.0, -4.0, (GROUND - 0.1) / 2))
    a.collide((31.1, 3.2, GROUND + 0.1), (-2.55, -77.4, (GROUND - 0.1) / 2))
    plate(a, [(-18.1, -79.0), (13.0, -79.0), (13.0, -73.0), (-18.1, -73.0)], -0.1, GROUND + 0.005, 'M_Asphalt_City')
    # closed sides: blue sheets on concrete, as towards via Baltimora
    for p, q in (((-61.6, 50.4), (-61.6, -48.2)), ((74.4, -62.4), (78.7, -40.3)), ((78.7, -40.3), (74.7, -34.8))):
        Wall(a, p, q, 0, 0.8, t=0.35, mats=(CONCRETE, CONCRETE))
        Wall(a, p, q, 0.8, 3.0, t=0.1, mats=(BLUE, BLUE))
    # behind the hall: blue rooms, silos, dome, loading roof with pallets
    low(a, [(-3.0, 38.0), (13.8, 38.0), (13.8, 45.0), (-3.0, 45.0)], 4.2, None, None, BLUE)
    tank(a, -8.5, 40.2, 1.5, 0.8, 7.6)
    tank(a, -12.4, 40.2, 1.5, 0.8, 7.6)
    tank(a, -18.6, 38.5, 1.7, 0.8, 12.0)
    a.lathe([(1.7, 4.2), (1.7, 4.9), (1.45, 5.7), (0.9, 6.3), (0.0, 6.5)], (10.5, 41.5, 0), PAINT, seg=20)
    tank(a, 22.0, -44.0, 1.4, 0.8, 5.4)
    a.cyl(1.3, 12.0, (-27.0, -44.0, 2.6), PAINT, axis='x', seg=24)  # the long lying tank of the front yard
    for x in (-31.0, -23.0):
        a.box((0.5, 2.2, 1.6), (x, -44.0, 0.8), CONCRETE)
    a.collide((12.0, 2.6, 3.9), (-27.0, -44.0, 1.95))
    a.box((34.0, 9.0, 0.25), (-38.0, 45.4, 4.6), CONCRETE)
    a.collide((34.0, 9.0, 0.3), (-38.0, 45.4, 4.6))
    for k in range(6):
        for y in (41.6, 49.2):
            a.cyl(0.14, 4.5, (-54.0 + 6.4 * k, y, 2.25), CONCRETE, seg=10)
            a.collide((0.3, 0.3, 4.5), (-54.0 + 6.4 * k, y, 2.25))
    for i in range(9):
        pallet(a, -52.0 + 3.1 * i, 46.6 + 0.4 * (i % 3), GROUND, 2 + i % 3)
    for x, y in ((-38.0, 44.0), (-10.0, 36.8), (30.0, 40.0), (-38.0, 0.0), (35.0, 8.0), (30.0, -46.0), (-34.0, -30.0)):
        if x in (-38.0, -10.0) and y > 1:
            lamp(x, y, 4.2, 110, 18)
            continue
        a.cyl(0.09, 7.0, (x, y, 3.5), STEEL, seg=10)
        a.box((0.9, 0.35, 0.12), (x, y, 7.05), STEEL)
        a.box((0.8, 0.3, 0.03), (x, y, 6.98), LIGHT)
        a.collide((0.25, 0.25, 7.0), (x, y, 3.5))
        lamp(x, y, 6.7, 260, 26)


def build():
    a = Asset(NAME, 'Landmarks', 140000)
    yard(a)
    hall(a)
    machines(a)
    buildings(a)
    gate(a)
    tower(a)
    return a


def ways():
    w, h, z = 0.4, 1.8, GROUND
    return {'gate, front yard, hall, rear yard': (w, h, z, [(-8.0, -78.0), (-8.0, -60.0), (-7.0, -50.0), (-7.0, 34.0), (-7.0, 36.8), (-15.4, 37.0), (-15.4, 50.0), (0.0, 50.0), (30.0, 50.0)]),
            'gate, right lane, hall': (w, h, z, [(1.8, -78.0), (1.8, -68.0), (1.8, -50.0), (7.0, -40.0), (7.0, 16.0)]),
            'right side, under the tower': (w, h, z, [(26.0, -40.0), (26.0, -24.0)]),
            'behind the wing': (w, h, z, [(30.0, 50.0), (45.0, 20.0), (45.0, 2.1), (62.0, 2.1)])}


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][NAME] = dict(at=list(C), front=list(FRONT), hides='Centrale_Latte', replacesLandmarks=['centraleLatte'])
    lights = [[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS]
    old['props'][NAME] = dict(instead=out([(-61.6, -79.0), (76.0, -79.0), (78.7, -40.0), (75.0, 68.0), (-61.5, 68.0)]),
                              keepClear=[[*(round(v, 2) for v in world(x, -78.0)), 6.0] for x in (-8.0, 2.0)], lights=lights, instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Above': ((5, -10, 4), (60, -150, 70), 32),
    'Gate': ((-2, -60, 5), (-14, -101, 1.8), 24),
    'Yard': ((2, -20, 7), (-24, -51, 1.8), 20),
    'Arches': ((0, 0, 10), (34, 62, 14), 26),
    'Hall': ((0, 10, 3.2), (-3.0, -33.0, 1.9), 18),
    'Tower': ((52, 6, 12), (22, 44, 1.8), 22),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    a = build()
    print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes,', len(LAMPS), 'lamps')
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    bad = pala.check_routes([a])
    assert not bad or 'draft' in args, bad
    wanted, draft = [v for v in args if v not in ('draft', 'none')], 'draft' in args
    if not draft and not wanted:  # with a list of views nothing is written but the pictures
        a.export()
        placement()
        nt.write_qa('A7_Centrale_Latte', [a])
    a.place()
    if not draft and not wanted:
        nt.save('Centrale_Latte')
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, -35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Centrale_Latte_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 8 if draft else 16)


if __name__ == '__main__':
    main()
