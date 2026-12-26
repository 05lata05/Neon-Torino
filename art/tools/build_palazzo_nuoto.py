"""Palazzo del Nuoto, via Filadelfia (A7; "Nuova Piscina Olimpica" on the map): the swimming palace by Arata Isozaki, outside and inside.

    blender --background --python art/tools/build_palazzo_nuoto.py -- [draft] [none | views...]
    python tools/street_scene.py --layout                                    (afterwards: nothing left standing in the building)

Real data: outline from OpenStreetMap (way 106357922, 66 x 53 m, metres [east, south] from the export's origin; the roof with its
canopy). Look, plan and numbers from the project's page on Archilovers (photographs by A. Luisi Montenegro, 2019: only
looked at, nothing copied): roof of steel plates that juts out 16 m over the street side with a polished underside; that
side all glass with slanted steel columns behind; side walls where the glass follows the slope of the stand; outside
stairs to the stand between the side wall and a low steel wing; back wall of horizontal louvres with a low entrance under a flared
canopy; terrace behind with the round skylights of the smaller pool; pool of 50 x 20 m, 8 lanes, standing above
the floor, with a bridge across the middle and starting blocks; one stand (about 1200 seats) opposite the glass.
Invented details: all heights and thicknesses (read off the photographs), sizes of hall, stairs and wings, rows of seats,
furniture, lamps, where the doors are in the glass, the lettering's place. The pool downstairs (4 lanes) is not there: only its skylights.
The water is 1.2 m deep, so that who falls in can walk out by the steps in the corner.

Frame: x along the glass front, y inwards (the street and the Inalpi Arena are at -y), pivot = middle of the outline.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import build_pala_inalpi as pala  # noqa: E402
import nt_art as nt  # noqa: E402
from build_piscina_monumentale import block, flight, plate  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset  # noqa: E402

NAME = 'SM_Palazzo_Nuoto'
C, FRONT, ALONG = (255.63, 768.38), (0.61714, -0.78685), (-0.78685, -0.61714)
HX, G, HY = 32.9, -10.65, 26.65  # half width, the glass front, the back
TIP = -26.65
F, S = 0.12, 4.3  # floor of hall and pool, floor of the stand
PX, PY0, PY1 = 25.0, -6.0, 14.0
RIM, WATER, BED = 0.72, 0.66, -0.55
SY, SX, ROW, RISE, ROWS = 17.8, 29.5, 0.82, 0.42, 9
Y0 = SY + 1.2  # first row
HALL = 6.0
DOOR = (20.5, 22.5, 6.6)  # from the outside stairs to the stand
WX = 36.9  # outer edge of the outside stairs
SHELL, SOFFIT, INNER, DARK = 'M_Steel_Embossed', 'M_Paint_Silver', 'M_Plaster_White', 'M_Panel_Dark'
STEEL, FRAME, GLASS, LIGHT, WHITE = 'M_Metal_Grey', 'M_Metal_Black', 'M_Glass_Dark', 'M_Light_White', 'M_Paint_White'
TILE, MARBLE, DEEP, STONE = 'M_Stone_Light', 'M_Marble_White', 'M_Water_Deep', 'M_Luserna_Stone'
AISLES = (-20.0, -10.0, 0.0, 10.0, 20.0)
DOORS = (-22.0, 22.0)  # in the glass front
LAMPS = []


def world(x, y):
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def lamp(x, y, z, cd, reach):
    LAMPS.append((x, y, z, cd, reach))


def top(y):
    """The roof, from the edge of the canopy to the back."""
    return 7.5 + (y - TIP) * 3.5 / (G - TIP) if y < G else 11.0 + (y - G) * 2.0 / (HY - G)


def under(y):
    """The lower chords of the trusses."""
    return 6.6 + (y - G) * 4.3 / (HY - G)


SLOPE = [(G, 0.35), (10.0, 2.7), (17.0, 4.7), (25.2, 10.7)]  # lower edge of the side glass


def sill(y):
    for (y0, z0), (y1, z1) in zip(SLOPE, SLOPE[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return SLOPE[-1][1]


def head(y):
    return 6.5 + (y - G) * 4.2 / (25.2 - G)


def across(a, pts, x0, x1, mat):
    """An outline in (y, z) from x0 to x1."""
    a.prism(pts, x1 - x0, mat, axis='x', at=((x0 + x1) / 2, 0, 0))


def shell(a):
    # canopy and roof
    across(a, [(TIP, 7.3), (TIP, 7.5), (G, 11.0), (G, 10.6), (TIP + 1.2, 7.5)], -HX, HX, SHELL)
    a.quad([(-HX, G, 6.5), (-HX, TIP, 7.3), (HX, TIP, 7.3), (HX, G, 6.5)][::-1], SOFFIT)
    for x in range(-30, 31, 3):  # joints of the polished plates
        a.quad([(x + 0.02, G, 6.494), (x + 0.02, TIP, 7.294), (x - 0.02, TIP, 7.294), (x - 0.02, G, 6.494)], DARK)
    for s in (-1, 1):
        across(a, [(TIP, 7.3), (TIP, 7.5), (G, 11.0), (G, 6.5)], s * HX - 0.02, s * HX + 0.02, SHELL)
    across(a, [(G, 10.7), (G, 11.0), (HY, 13.0), (HY, 12.7)], -HX, HX, SHELL)
    a.collide_hull([(x, y, z) for x in (-HX, HX) for y, z in ((TIP, 7.3), (TIP, 7.5), (G, 11.0), (G, 6.5))])
    a.collide_hull([(x, y, z) for x in (-HX, HX) for y, z in ((G, 10.6), (G, 11.0), (HY, 13.0), (HY, 12.6))])
    a.quad([(-HX, G, 10.45), (HX, G, 10.45), (HX, HY - 0.3, 12.45), (-HX, HY - 0.3, 12.45)][::-1], DARK)
    a.box((2 * HX - 0.8, 0.2, 4.2), (0, G + 0.1, 8.55), DARK)
    for x in (-24, -8, 8, 24):
        a.cyl(0.35, 0.06, (x, -18.5, 6.86), LIGHT, seg=16)
        lamp(x, -18.5, 6.6, 90, 16)
    # side walls: steel below the slope of the stand, glass above it
    d0, d1, dz = DOOR
    for s in (-1, 1):
        x0, x1 = sorted((s * (HX - 0.35), s * HX))
        low = [(G, 0), (d0, 0), (d0, sill(d0)), (17.0, 4.7), (10.0, 2.7), (G, 0.35)]
        for pts in (low, [(d0, 0), (d1, 0), (d1, S), (d0, S)], [(d0, dz), (d1, dz), (d1, sill(d1)), (d0, sill(d0))],
                    [(d1, 0), (HY, 0), (HY, 12.7), (25.2, 10.7), (d1, sill(d1))], [(G, 6.5), (25.2, 10.7), (HY, 12.7), (HY, 12.9), (G, 10.9)]):
            across(a, pts, x0, x1, SHELL)
        m = s * (HX - 0.17)
        for y0, y1, z0, z1 in ((G, d0, 0, 12), (d0, d1, 0, S), (d0, d1, dz, 12), (d1, HY, 0, 12.6)):
            a.collide((0.35, y1 - y0, z1 - z0), (m, (y0 + y1) / 2, (z0 + z1) / 2))
        n = 22
        for i in range(n + 1):
            y = G + 0.05 + (25.0 - G) * i / n
            if head(y) - sill(y) > 0.1:
                a.box((0.12, 0.05, head(y) - sill(y)), (m, y, (head(y) + sill(y)) / 2), FRAME)
        for (y0, z0), (y1, z1) in [*zip(SLOPE, SLOPE[1:]), ((G, 6.5), (25.2, 10.7))]:
            a.tube([(m, y0, z0), (m, y1, z1)], 0.07, FRAME, seg=4)
        # plaster inside, behind the steel, up to the stand
        a.box((0.03, SY - G - 0.2, 0.3), (s * (HX - 0.37), (SY + G) / 2, 0.27), INNER)
        a.quad([(s * (HX - 0.36), y, z) for y, z in (low[1], low[2], low[3], low[4], low[5], low[0])][::s], INNER)
        a.quad([(s * (HX - 0.36), y, z) for y, z in ((d1, S), (HY, S), (HY, 12.4), (25.2, 10.7), (d1, sill(d1)))][::s], INNER)
        for x in ((s * (HX - 0.05), s * (HX - 0.3))):  # frame of the door
            for y in (d0 + 0.04, d1 - 0.04):
                a.box((0.06, 0.08, dz - S), (x, y, (dz + S) / 2), FRAME)


def louvres(a):
    y = HY
    for x0, x1, z0, z1 in ((-HX + 0.1, -7.2, 0, 12.7), (7.2, HX - 0.1, 0, 12.7), (-7.2, 7.2, 3.9, 12.7)):
        block(a, x0, x1, y - 0.35, y, z0, z1, DARK)
    n = 60
    for k in range(n):
        z = 0.25 + k * 0.208
        for x0, x1 in ([(-HX + 0.4, -7.2), (7.2, HX - 0.4)] if z < 4.0 else [(-HX + 0.4, HX - 0.4)]):
            a.box((x1 - x0, 0.09, 0.11), ((x0 + x1) / 2, y + 0.09, z), 'M_Paint_Silver', rot=(24, 0, 0))
    for s in (-1, 1):
        a.box((0.4, 0.6, 12.95), (s * (HX - 0.18), y - 0.1, 6.48), SHELL)
        for k in range(11):
            x = s * (1.45 + 2.9 * k)
            low = 4.0 if abs(x) < 7.2 else 0.1
            a.box((0.07, 0.05, 12.7 - low), (x, y + 0.17, (12.7 + low) / 2), STEEL)
            if k % 3 == 1:
                a.box((0.3, 0.35, 0.16), (x, y + 0.32, 5.3), FRAME)
                a.box((0.2, 0.02, 0.1), (x, y + 0.5, 5.3), LIGHT)
                lamp(x, y + 0.9, 5.1, 40, 10)
    a.box((2 * HX, 0.5, 0.2), (0, y, 12.85), SHELL)
    # the entrance: a flared canopy, glass set back
    a.prism([(-7.0, 0), (7.0, 0), (8.6, 2.4), (-8.6, 2.4)], 0.14, SHELL, axis='z', at=(0, y + 0.1, 3.72))
    a.collide((15.6, 2.4, 0.2), (0, y + 1.3, 3.72))
    for s in (-1, 1):
        a.box((0.25, 0.9, 3.8), (s * 7.1, y - 0.1, 1.9), SHELL)
        a.collide((1.2, 0.5, 3.9), (s * 6.6, y - 0.2, 1.95))
        a.box((1.1, 0.3, 3.8), (s * 6.6, y - 0.2, 1.9), DARK)
    a.box((12.4, 0.3, 0.7), (0, y - 0.3, 3.6), DARK)
    text(a, 'PALAZZO DEL NUOTO', 0.34, (0, y + 2.53, 3.62), (0, 1, 0), DARK)
    glazing(a, (-HALL, y - 0.4), (HALL, y - 0.4), F, 3.3, 8, [(-1.5, 1.5)])


def glazing(a, p, q, z0, z1, n, doors=(), transom=None):
    """Steel frames with clear glass along x; doors: stretches of x left open."""
    y = p[1]
    s0 = p[0]
    for d0, d1 in [*sorted(doors), (q[0], q[0])]:
        if d0 - s0 > 0.05:
            a.collide((d0 - s0, 0.12, z1 - z0), ((s0 + d0) / 2, y, (z0 + z1) / 2))
            m = max(1, round(n * (d0 - s0) / (q[0] - p[0])))
            for i in range(m + 1):
                a.box((0.06, 0.12, z1 - z0), (s0 + (d0 - s0) * i / m, y, (z0 + z1) / 2), FRAME)
            for z in (z0 + 0.04, z1 - 0.04, *([transom] if transom else [])):
                a.box((d0 - s0, 0.1, 0.07), ((s0 + d0) / 2, y, z), FRAME)
        s0 = d1
    for d0, d1 in doors:
        h = z0 + 2.7
        if z1 - h > 0.2:
            a.collide((d1 - d0, 0.12, z1 - h), ((d0 + d1) / 2, y, (z1 + h) / 2))
            a.box((d1 - d0, 0.12, 0.1), ((d0 + d1) / 2, y, h), FRAME)
            a.box((0.06, 0.12, z1 - h), ((d0 + d1) / 2, y, (z1 + h) / 2), FRAME)
            a.box((d1 - d0, 0.1, 0.07), ((d0 + d1) / 2, y, z1 - 0.04), FRAME)
        for x in (d0 + 0.04, d1 - 0.04):  # the doors stand open
            a.box((0.05, 1.2, 2.6), (x, y + 0.65, z0 + 1.32), FRAME)
            a.box((0.055, 1.0, 2.3), (x, y + 0.65, z0 + 1.34), GLASS)


def inside(a):
    # floor round the pool, the glass front with its slanted columns
    out = PX + 1.0
    for x0, x1, y0, y1 in ((-HX + 0.35, HX - 0.35, G - 0.1, PY0 - 1), (-HX + 0.35, HX - 0.35, PY1 + 1, SY), (-HX + 0.35, -out, PY0 - 1, PY1 + 1), (out, HX - 0.35, PY0 - 1, PY1 + 1),
                           (-HALL, HALL, SY, HY + 0.05)):
        block(a, x0, x1, y0, y1, -0.1, F, TILE)
    glazing(a, (-HX + 0.35, G), (HX - 0.35, G), F, 6.5, 33, [(x - 1.6, x + 1.6) for x in DOORS], 3.2)
    for k in range(17):
        x = -30.4 + 3.8 * k
        if min(abs(x + side * 0.9 - d) for d in DOORS for side in (-1, 1)) < 1.9:
            continue
        lean = 1.5 if k % 2 else -1.5
        a.tube([(x - lean, G + 0.75, F), (x + lean, G + 0.75, 7.2)], 0.14, STEEL, seg=8)
        a.collide_hull([(x - lean * (1 - 2 * t) + dx, G + 0.75 + dy, z) for t, z in ((0, F), (0.36, 2.6)) for dx in (-0.14, 0.14) for dy in (-0.14, 0.14)])
    text(a, 'PALAZZO DEL NUOTO', 0.55, (0, G - 0.08, 5.6), (0, -1, 0), WHITE)
    # trusses
    for x in (-28, -20, -12, -4, 4, 12, 20, 28):
        n = 11
        ys = [G + 0.4 + (HY - G - 1.0) * i / n for i in range(n + 1)]
        a.tube([(x, y, under(y)) for y in (ys[0], ys[-1])], 0.1, FRAME, seg=6)
        for side in (-1, 1):
            a.tube([(x + side * 1.1, y, top(y) - 0.7) for y in (ys[0], ys[-1])], 0.08, FRAME, seg=6)
            for i in range(n):
                y0, y1 = ys[i], ys[i + 1]
                a.tube([(x, y0, under(y0)), (x + side * 1.1, (y0 + y1) / 2, top((y0 + y1) / 2) - 0.7), (x, y1, under(y1))], 0.045, FRAME, seg=4)
    for y in (-4.0, 4.0, 12.0, 20.0):
        a.tube([(-HX + 0.4, y, top(y) - 0.75), (HX - 0.4, y, top(y) - 0.75)], 0.07, FRAME, seg=6)
    for y in (-7.5, 4.0, 15.8):
        for x in (-24, -8, 8, 24):
            z = under(y) - 0.12
            a.box((0.5, 0.35, 0.12), (x, y, z), FRAME)
            a.box((0.42, 0.28, 0.02), (x, y, z - 0.07), LIGHT)
            lamp(x, y, z - 0.35, 260, 24)
    # scoreboard, clock side
    a.box((0.2, 5.0, 2.8), (-HX + 1.2, 9.0, 6.6), FRAME)
    a.box((0.02, 4.7, 2.5), (-HX + 1.31, 9.0, 6.6), 'M_Display')
    for y in (7.0, 11.0):
        a.tube([(-HX + 1.2, y, 8.0), (-HX + 1.2, y, top(y) - 0.7)], 0.03, FRAME, seg=6)


def pool(a):
    out = 1.0
    ox, y0, y1 = PX + out, PY0 - out, PY1 + out
    for x0, x1, q0, q1 in ((-ox, ox, y0, PY0), (-ox, ox, PY1, y1), (-ox, -PX, PY0, PY1), (PX, ox, PY0, PY1)):  # the rim one can walk on
        block(a, x0, x1, q0, q1, BED - 0.3, RIM, None)
        a.box((x1 - x0, q1 - q0, 0.1), ((x0 + x1) / 2, (q0 + q1) / 2, RIM - 0.05), WHITE)
    for s in (-1, 1):
        a.box((2 * ox + 0.02, 0.06, RIM - 0.1 - F), (0, (y0 + 0.02) if s < 0 else (y1 - 0.02), (RIM - 0.1 + F) / 2), TILE)
        a.box((0.06, y1 - y0 - 0.1, RIM - 0.1 - F), (s * (ox - 0.02), (y0 + y1) / 2, (RIM - 0.1 + F) / 2), TILE)
        a.box((2 * PX + 0.5, 0.25, 0.012), (0, PY0 - 0.2 if s < 0 else PY1 + 0.2, RIM + 0.005), DARK)  # overflow grating
        a.box((0.25, PY1 - PY0, 0.012), (s * (PX + 0.2), (PY0 + PY1) / 2, RIM + 0.005), DARK)
        a.box((2 * PX, 0.04, RIM - BED), (0, PY0 - 0.02 if s < 0 else PY1 + 0.02, (RIM + BED) / 2), 'M_Water_Pool')
        a.box((0.04, PY1 - PY0, RIM - BED), (s * (PX + 0.02), (PY0 + PY1) / 2, (RIM + BED) / 2), 'M_Water_Pool')
        for y in (-3.0, 11.0):  # steps up to the rim
            for k in (1, 2):
                block(a, s * ox, s * (ox + 0.9 - 0.3 * k), y - 1.03 + 0.03 * k, y + 1.03 - 0.03 * k, F, F + 0.2 * k, TILE)
        for x in (-12.5, 12.5):
            for k in (1, 2):
                q = y1 if s > 0 else y0
                p = sorted((q, q + s * (0.9 - 0.3 * k)))
                block(a, x - 1.03 + 0.03 * k, x + 1.03 - 0.03 * k, p[0], p[1], F, F + 0.2 * k, TILE)
    a.box((2 * PX, PY1 - PY0, 0.1), (0, (PY0 + PY1) / 2, WATER - 0.05), 'M_Water_Pool')
    a.collide((2 * PX, PY1 - PY0, 0.3), (0, (PY0 + PY1) / 2, BED - 0.15))
    # out of the water, in the corner
    a.collide_hull([(x, y, z) for y in (PY1 - 2.4, PY1) for x, z in ((-PX, BED - 0.1), (-PX + 3.6, BED - 0.1), (-PX, RIM), (-PX + 3.6, BED))])
    for k in range(4):
        a.tube([(-PX + 0.2, PY1 - 2.4 - 0.05 * 0, RIM + 0.8), (-PX + 1.4, PY1 - 2.4, RIM + 0.5), (-PX + 1.4, PY1 - 2.4, WATER)], 0.025, STEEL, seg=6) if k == 0 else None
    lane = (PY1 - PY0) / 8
    for i in range(8):
        c = PY0 + lane * (i + 0.5)
        for s in (-1, 1):
            a.box((20.4, 0.24, 0.004), (s * 12.7, c, WATER + 0.004), DEEP)
            for x in (2.6, 22.9):
                a.box((0.24, 0.9, 0.004), (s * x, c, WATER + 0.005), DEEP)
            for x in (PX + 0.45,) if s > 0 else (0.0,):
                block(a, x - 0.28, x + 0.28, c - 0.27, c + 0.27, RIM, RIM + 0.55, WHITE)
                a.box((0.7, 0.54, 0.05), (x, c, RIM + 0.6), TILE, rot=(0, 6 if x > 0 else -6, 0))
                text(a, str(i + 1), 0.3, (x + (0.29 if x >= 0 else -0.29), c, RIM + 0.12), (1 if x >= 0 else -1, 0, 0), FRAME)
            if i:
                y = PY0 + lane * i
                for k in range(9):
                    a.cyl(0.055, 2.55, (s * (2.2 + 2.6 * k + 0.0), y, WATER + 0.02), ('M_Paint_Red', WHITE)[k % 2], axis='x', seg=6)
    # the bridge across the middle
    block(a, -0.75, 0.75, PY0 - 0.05, PY1 + 0.05, WATER - 0.35, RIM, WHITE)
    for k in range(5):
        a.box((0.16, PY1 - PY0, 0.012), (-0.5 + 0.25 * k, (PY0 + PY1) / 2, RIM + 0.006), TILE)
    for x in (-15.0, 15.0):  # flags for the backstroke
        for y in (PY0 - 0.7, PY1 + 0.7):
            a.cyl(0.03, 1.9, (x, y, RIM + 0.95), STEEL, seg=8)
        a.tube([(x, PY0 - 0.7, RIM + 1.88), (x, 4, RIM + 1.75), (x, PY1 + 0.7, RIM + 1.88)], 0.008, WHITE, seg=4)
        for k in range(30):
            y = PY0 + 0.4 + 0.66 * k
            z = RIM + 1.75 + 0.13 * abs(y - 4) / 10.7
            for f in (1, -1):
                a.quad([(x, y - 0.12, z), (x, y + 0.12, z), (x, y, z - 0.3)][::f], ('M_Paint_Blue', WHITE)[k % 2])
    for x in (-29.5, 29.5):
        block(a, x - 0.25, x + 0.25, -4, 0, F, F + 0.45, 'M_Wood_Bench')


def stand(a):
    x1 = HX - 0.35
    # the wall under it, with the way to the hall
    for s in (-1, 1):
        block(a, s * HALL, s * x1, SY, SY + 0.3, F, S - 0.3, INNER)
        block(a, s * HALL, s * (HALL + 0.3), SY + 0.3, HY - 0.35, F, S - 0.3, MARBLE)
        for k in range(8):  # pictures, doors of the changing rooms
            x = s * (8.6 + 2.8 * k)
            if k in (2, 5):
                a.box((1.0, 0.06, 2.1), (x, SY - 0.02, F + 1.05), 'M_Paint_Blue')
                a.box((0.03, 0.08, 0.14), (x + 0.38, SY - 0.05, F + 1.05), STEEL)
            else:
                a.box((1.5, 0.04, 0.95), (x, SY - 0.01, 2.25), WHITE)
                a.box((1.36, 0.02, 0.8), (x, SY - 0.03, 2.25), ('M_Paint_Sky', 'M_Paint_Blue', 'M_Paint_Teal')[k % 3])
    a.box((2 * HALL, 0.3, S - 3.7), (0, SY + 0.15, (S + 3.1) / 2), INNER)
    glazing(a, (-HALL, SY + 0.15), (HALL, SY + 0.15), F, 3.4, 8, [(-1.6, 1.6)])
    block(a, -x1, x1, SY, HY - 0.35, S - 0.3, S, 'M_Concrete_Stadium')
    a.box((2 * x1, 0.05, 0.5), (0, SY - 0.01, S - 0.2), INNER)
    pala.rail(a, (-x1, SY + 0.1), (x1, SY + 0.1), S)
    for r in range(ROWS):
        y0, z = Y0 + ROW * r, S + RISE * (r + 1)
        block(a, -SX, SX, y0, HY - 0.35 if r == ROWS - 1 else y0 + ROW, S if r == ROWS - 1 else z - RISE - 0.1, z, 'M_Concrete_Stadium')
        for x in AISLES:
            a.box((1.2, 0.36, RISE / 2), (x, y0 - 0.18, z - RISE * 0.75), STONE)
        n = 0
        x = -SX + 0.45
        while x < SX - 0.3:
            if min(abs(x - v) for v in AISLES) > 0.88:
                a.box((0.44, 0.42, 0.05), (x, y0 + 0.5, z + 0.42), WHITE)
                a.box((0.44, 0.05, 0.38), (x, y0 + 0.73, z + 0.62), WHITE, rot=(-10, 0, 0))
                if n % 2:
                    a.box((0.06, 0.06, 0.4), (x - 0.25, y0 + 0.5, z + 0.2), STEEL)
                n += 1
            x += 0.5
    for r in range(ROWS):  # who sits there is in the way
        for u0, u1 in zip((-SX, *(v + 0.65 for v in AISLES)), (*(v - 0.65 for v in AISLES), SX)):
            y0, z = Y0 + ROW * r, S + RISE * (r + 1)
            a.collide((u1 - u0, 0.42, 0.75), ((u0 + u1) / 2, y0 + 0.56, z + 0.37))
    for x in AISLES:
        a.collide_hull([(x + d, y, z) for d in (-0.6, 0.6) for y, z in ((Y0 - 0.41, S - 0.05), (Y0 - 0.41, S), (HY - 0.4 - ROW, S + RISE * ROWS), (HY - 0.4 - ROW, S))])
    for s in (-1, 1):
        a.quad([(s * SX, Y0, S), (s * SX, HY - 0.4, S), (s * SX, HY - 0.4, S + RISE * ROWS), (s * SX, Y0, S + RISE)][::s], INNER)
        pala.rail(a, (s * (SX + 0.05), HY - 1.6), (s * (SX + 0.05), HY - 0.4), S + RISE * ROWS)
    a.box((2 * x1, 0.04, 8.0), (0, HY - 0.37, S + 4), INNER)
    for x in (-24, -8, 8, 24):  # way out
        a.box((0.6, 0.05, 0.22), (x, SY - 0.05, S - 0.55), 'M_Light_Green')


def hall(a):
    a.box((2 * HALL, HY - SY, 0.05), (0, (HY + SY) / 2, S - 0.33), INNER)
    for x in (-3.6, 0.0, 3.6):
        for y in (19.8, 22.3, 24.8):
            a.cyl(0.16, 0.04, (x, y, S - 0.37), LIGHT, seg=14)
    for y in (19.8, 24.0):
        lamp(0, y, S - 0.7, 80, 12)
    block(a, 2.6, 5.2, 21.6, 22.3, F, F + 1.0, 'M_Glass_Bronze')
    block(a, 2.5, 5.3, 21.5, 22.4, F + 1.0, F + 1.05, MARBLE)
    text(a, 'BIGLIETTERIA', 0.2, (3.9, 22.32, F + 0.6), (0, 1, 0), WHITE)
    for s in (-1, 1):
        block(a, s * 5.4, s * 5.9, 18.8, 20.8, F, F + 0.45, 'M_Wood_Bench')
        for y in (22.0, 24.0):
            a.box((0.04, 1.4, 1.0), (s * 5.98, y, 2.2), ('M_Paint_Sky', 'M_Paint_Teal')[s > 0])
    text(a, 'PISCINA', 0.3, (0, SY + 0.32, 3.62), (0, 1, 0), 'M_Paint_Blue')


def outside(a):
    n = 26
    for s in (-1, 1):
        x0, x1 = s * HX, s * WX
        lo, hi = min(x0, x1), max(x0, x1)
        flight(a, lo, hi, 9.4, 17.7, 0.02, S, n, 'y', STONE)
        block(a, x0, x1, 17.7, 23.0, 0, S, STONE)
        # the steel wing: a parapet that climbs with the stairs, the closed room behind
        p0, p1 = sorted((s * WX, s * (WX + 0.35)))
        across(a, [(8.6, 0), (HY, 0), (HY, 5.4), (17.7, 5.4), (8.6, 0.95)], p0, p1, SHELL)
        a.collide_hull([(x, y, z) for x in (p0, p1) for y, z in ((8.6, 0), (HY, 0), (HY, 5.4), (17.7, 5.4), (8.6, 0.95))])
        block(a, x0, x1, 23.0, HY, 0, 5.4, SHELL)
        a.box((1.3, 0.05, 2.5), (s * 35.4, HY + 0.01, 1.3), DARK)
        a.box((1.5, 0.08, 0.1), (s * 35.4, HY + 0.02, 2.6), STEEL)
        for x in (s * 34.2, s * 35.6):
            a.tube([(x, 9.3, 0.95), (x, 17.6, S + 0.95), (x, 18.6, S + 0.95)], 0.025, STEEL, seg=6)
            for k in range(5):
                a.box((0.04, 0.04, 0.95), (x, 9.5 + 2.0 * k, S * k / 4.15 + 0.5), STEEL)
        text(a, 'TRIBUNA', 0.3, (s * (HX + 0.03), 21.5, 6.9), (s, 0, 0), DARK)
        lamp(s * 35, 20.5, 6.4, 50, 11)
        a.box((0.2, 0.5, 0.12), (s * (HX + 0.1), 21.5, 6.75), LIGHT)
        for y in (-22.0, 33.5):  # tall white lamps of the square
            a.cyl(0.13, 8.0, (s * 38.5, y, 4.0), WHITE, seg=12)
            a.cyl(0.15, 1.2, (s * 38.5, y, 8.4), LIGHT, seg=12)
            a.collide((0.3, 0.3, 4.0), (s * 38.5, y, 2.0))
            lamp(s * 38.5, y, 8.6, 160, 20)
    # terrace behind with the skylights of the pool downstairs
    plate(a, [(-HX, HY), (HX, HY), (HX, 38.0), (-HX, 38.0)], -0.05, 0.06, 'M_Concrete_Stadium')
    a.collide((2 * HX, 38.0 - HY, 0.11), (0, (38.0 + HY) / 2, 0.005))
    for j in range(3):
        for i in range(-6, 7):
            a.cyl(0.62, 0.02, (4.6 * i + (2.3 if j % 2 else 0), 29.8 + 2.9 * j, 0.062), STEEL, seg=20)
            a.cyl(0.54, 0.02, (4.6 * i + (2.3 if j % 2 else 0), 29.8 + 2.9 * j, 0.07), 'M_Paint_Teal', seg=20)


def build():
    a = Asset(NAME, 'Landmarks', 140000)
    for part in (shell, louvres, inside, pool, stand, hall, outside):
        part(a)
    return a


def ways():
    out = {'street, glass door, round the pool': (0.36, 1.8, 0.0, [
        (-22, -28), (-22, -13), (-22, -8.2), (-29, -8.2), (-29, 15.9), (0, 16.3), (28.5, 15.9), (28.5, -8.2), (22, -8.2), (22, -13)]),
        'terrace, hall, pool': (0.36, 1.8, 0.06, [(0, 36), (0, 28), (0, 24), (0, 19), (0, 16.4)]),
        'on the rim, over the bridge': (0.36, 1.8, F, [(-12.5, 16.6), (-12.5, 14.45), (-0.0, 14.6), (0.52, 14.4)]),
        'the way out of the water': (0.36, 1.8, BED, [(-12, 12.8), (-22, 12.8), (-25.6, 12.8)])}
    for s in (-1, 1):
        out['outside stairs, stand, ' + ('left' if s < 0 else 'right')] = (0.36, 1.8, 0.0, [
            (s * 34.9, 6), (s * 34.9, 18.5), (s * 34.9, 21.5), (s * 31, 21.5), (s * 31, 18.45), (s * 20, 18.45), (s * 20, 24.6)])
    return out


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][NAME] = dict(at=list(C), front=list(FRONT), hides='Piscina_Olimpica', replacesLandmarks=['piscinaOlimpica'],
                                  opening=out([(-PX, PY0), (PX, PY0), (PX, PY1), (-PX, PY1)]))
    lights = [[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS]
    old['props'][NAME] = dict(instead=out([(-39, TIP - 0.5), (39, TIP - 0.5), (39, 38.2), (-39, 38.2)]), lights=lights, instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Front': ((4, -10, 4), (-46, -58, 1.8), 24),
    'Canopy': ((20, -14, 4), (-28, -21, 1.8), 18),
    'Side': ((33, 6, 5), (66, -20, 1.8), 22),
    'Back': ((4, 26, 6), (44, 56, 1.8), 22),
    'Stairs': ((34, 20, 5), (39, -2, 1.8), 20),
    'Hall': ((0, 10, 1.6), (-2.6, 25.6, 1.8), 17),
    'Pool': ((4, 8, 2.6), (-29.5, -8.6, 1.9), 17),
    'Lanes': ((3, 10, 1), (30.5, 16, 2.4), 18),
    'Stand': ((6, -8, 2), (-22, 24.5, 9.2), 17),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    a = build()
    print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes,', len(LAMPS), 'lamps')
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    grounds = [((200, 60, 0.2), (0, TIP + 16 - 30, -0.1)), ((60, 200, 0.2), (HX + 30, 0, -0.1)), ((60, 200, 0.2), (-HX - 30, 0, -0.1))]
    a.ucx += grounds  # the city's own ground, only for the walk
    bad = pala.check_routes([a])
    del a.ucx[-len(grounds):]
    assert not bad or 'draft' in args, bad
    wanted, draft = [v for v in args if v not in ('draft', 'none')], 'draft' in args
    if not draft and not wanted:  # with a list of views nothing is written but the pictures
        a.export()
        placement()
        nt.write_qa('A7_Palazzo_Nuoto', [a])
    a.place()
    if not draft and not wanted:
        nt.save('Palazzo_Nuoto')
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.7))
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Palazzo_Nuoto_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 8 if draft else 16)


if __name__ == '__main__':
    main()
