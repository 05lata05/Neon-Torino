"""Inside of the buildings of Parco Rignon (A7): SM_Rignon_Inside, built by build_parco_rignon.py.

Sources, only looked at: four photographs of Wikimedia Commons ("Villa Amoretti - sala interna", "Villa amoretti - sala
interna", "Villa Amoretti Dettaglio Salone delle Feste", "Villa Amoretti Soffitto e Vetrata entrata"): ceiling of the hall with four
cream lobes full of blue quatrefoils and gold stars, garlands, a lamp of many bulbs on a chain; painted architecture on
the walls with green fluted columns, gold capitals and medallions, a dark cornice, a row of windows with yellow frames under the
ceiling; entrance with a cross vault in faded plaster, an iron lantern, the great window. Civic libraries of Torino
("Storia della Villa Amoretti" and its booklet), MuseoTorino, Art Bonus: hall about 12 m a side on the raised ground floor
with two apartments at its sides, vaulted vestibule that leads to the monumental staircase; on that floor reception,
children's rooms, lending, music and films; the pavilion of 2005: a large reading room at street level, a block with atrium, offices and
toilets, a glazed walk around a small court; the Arancera (Chevalley, early 1900s), without its inner partitions,
is the reading room of newspapers and periodicals with a corner for coffee; the Sala dei Centomila, once the shed
of the carriages, is a hall for meetings. Size of the hall from "Atti e Rassegna Tecnica" (12.75 x 11.95 m).
Invented details: how the apartments are divided, doors between rooms, shape of the staircase, all furniture and colours outside
the hall, heights, the inside of the Centro d'incontro (tables for cards); the paintings are new drawings, simplified. Left out: first
floor, chapel, cellars, offices.

Frame and pivot of build_parco_rignon.py.
"""
import math

import bpy
from mathutils.geometry import tessellate_polygon

import build_pala_inalpi as pala
import build_sme as sme
import nt_art as nt
from build_san_marino_11 import face, span, text
from build_santuario import Church
from nt_art import Vector

NAME = 'SM_Rignon_Inside'
CREAM, WHITE, GREY, WOOD, PALE = 'M_Plaster_Cream', 'M_Plaster_White', 'M_Metal_Grey', 'M_Wood_Bench', 'M_Stone_Light'
FRAME, IRON, LIGHT, MARBLE, RESIN = 'M_Paint_White', 'M_Metal_Black', 'M_Light_White', 'M_Mosaic_Marble', 'M_Floor_Resin'
G, F = 0.12, 2.2  # ground level, raised floor of the villa
LAMPS = []
KIDS = ('M_Paint_Red', 'M_GTT_Yellow', 'M_Paint_Sky', 'M_Paint_Green')


def light(x, y, z, cd=50, reach=10):
    LAMPS.append((x, y, z, cd, reach))


def lamp(a, x, y, top, w=1.3, cd=50, reach=10, drop=0.0):
    span(a, (x - w / 2, x + w / 2), (y - 0.14, y + 0.14), (top - drop - 0.08, top - drop), LIGHT)
    if drop:
        for u in (-w / 2 + 0.1, w / 2 - 0.1):
            a.cyl(0.006, drop, (x + u, y, top - drop / 2), IRON, seg=4)
    light(x, y, top - drop - 0.4, cd, reach)


def room(a, x, y, z, wall, floor, ceil, holes=(), tile=None, thick=0.16):
    """Four walls seen from inside with their collision, floor, ceiling. holes: (side w/e/s/n, from, to, bottom, top)."""
    if floor:
        face(a, [(x[0], y[0], z[0]), (x[1], y[0], z[0]), (x[1], y[1], z[0]), (x[0], y[1], z[0])], (0, 0, 1), floor)
    if ceil:
        face(a, [(x[0], y[0], z[1]), (x[1], y[0], z[1]), (x[1], y[1], z[1]), (x[0], y[1], z[1])], (0, 0, -1), ceil)
    for side, at, out, (u0, u1) in (('w', x[0], (1, 0, 0), y), ('e', x[1], (-1, 0, 0), y), ('s', y[0], (0, 1, 0), x), ('n', y[1], (0, -1, 0), x)):
        def p(u, h, at=at, side=side):
            return (at, u, h) if side in 'we' else (u, at, h)
        mine = [h[1:] for h in holes if h[0] == side]
        us, zs = sorted({u0, u1, *(v for h in mine for v in h[:2])}), sorted({*z, *(v for h in mine for v in h[2:])})
        for b0, b1 in zip(us, us[1:]):
            for h0, h1 in zip(zs, zs[1:]):
                if any(h[0] < (b0 + b1) / 2 < h[1] and h[2] < (h0 + h1) / 2 < h[3] for h in mine):
                    continue
                pts = [p(b0, h0), p(b1, h0), p(b1, h1), p(b0, h1)]
                uvs = [((v - u0) / (u1 - u0) * tile, (h - z[0]) / (z[1] - z[0])) for v, h in ((b0, h0), (b1, h0), (b1, h1), (b0, h1))] if tile else None
                n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[1]))
                if n.dot(Vector(out)) < 0:
                    pts, uvs = pts[::-1], uvs and uvs[::-1]
                a.quad(pts, wall, uvs=uvs)
        doors = sorted(h for h in mine if h[2] < z[0] + 0.05)
        u = u0
        for d0, d1, _z, top in doors + [(u1, u1, 0, 0)]:
            for b0, b1, h0 in ((u, d0, z[0]), (d0, d1, top)):
                if b1 - b0 > 0.03 and (h0 == z[0] or top):
                    q = -out[0] or -out[1]
                    v = sorted((at, at + q * thick))
                    span(a, *((v, (b0, b1)) if side in 'we' else ((b0, b1), v)), (h0, z[1]), None, True)
            u = d1


def door(a, axis, at, c, w, z, h, mat=WOOD, leaf=True):
    """Frame through a wall: at = the two faces of the wall, c the middle; axis: the direction one walks."""
    lo, hi = min(at) - 0.03, max(at) + 0.03

    def b(u, v, zz, m):
        span(a, *((v, u) if axis == 'x' else (u, v)), zz, m)
    for s in (-1, 1):
        b(sorted((c + s * w / 2, c + s * (w / 2 + 0.12))), (lo, hi), (z, z + h + 0.12), mat)
        if leaf:  # open, along the wall of the next room
            b(sorted((c + s * (w / 2 + 0.02), c + s * (w / 2 + 0.07))), (hi, hi + w / 2 - 0.03), (z + 0.02, z + h - 0.02), mat)
    b((c - w / 2 - 0.12, c + w / 2 + 0.12), (lo, hi), (z + h, z + h + 0.12), mat)
    b((c - w / 2, c + w / 2), (lo, hi), (z - 0.03, z + 0.004), PALE)


def window(a, side, at, c, w, z0, z1, mat=FRAME):
    """Window on an inner wall: glass, frame with bars, a light curtain on both sides."""
    s = 1 if side in 'ws' else -1

    def b(u, d, zz, m):
        v = sorted((at + s * d[0], at + s * d[1]))
        span(a, *((v, u) if side in 'we' else (u, v)), zz, m)
    b((c - w / 2, c + w / 2), (0.0, 0.015), (z0, z1), 'M_Glass_Dark')
    for u in ((c - w / 2 - 0.08, c - w / 2), (c - 0.03, c + 0.03), (c + w / 2, c + w / 2 + 0.08)):
        b(u, (0, 0.06), (z0, z1), mat)
    for z in (z0 - 0.06, z0 + (z1 - z0) * 0.5, z1):
        b((c - w / 2 - 0.08, c + w / 2 + 0.08), (0, 0.06), (z, z + 0.05), mat)


def tree_lamp(a, x, y, z, top, r=0.9):
    """The lamp of the hall: chain, iron basket, three rings of bulbs."""
    a.on(x, y)
    a.cyl(0.02, top - z - 0.6, (0, 0, (top + z + 0.6) / 2), IRON, seg=6)
    a.lathe([(0.0, z - 0.75), (0.12, z - 0.65), (0.06, z - 0.5), (0.3, z - 0.35), (0.08, z), (0.05, z + 0.6)], (0, 0, 0), IRON, seg=10)
    for q, h, n in ((r * 0.55, z - 0.35, 8), (r, z, 14), (r * 0.7, z + 0.38, 10)):
        a.tube([(q * math.cos(2 * math.pi * i / 20), q * math.sin(2 * math.pi * i / 20), h) for i in range(20)], 0.02, IRON, seg=4, closed=True)
        for i in range(n):
            c, s = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
            if i % 2 == 0:
                a.tube([(0.05 * c, 0.05 * s, z), (q * c, q * s, h)], 0.012, IRON, seg=4)
            a.lathe([(0.0, h + 0.02), (0.05, h + 0.07), (0.05, h + 0.12), (0.0, h + 0.17)], (q * c, q * s, 0), LIGHT, seg=6)
    a.on()


def desk(a, x, y, z, mat=WOOD):
    span(a, x, y, (z, z + 1.0), mat, True)
    span(a, (x[0] - 0.05, x[1] + 0.05), (y[0] - 0.05, y[1] + 0.05), (z + 1.0, z + 1.05), FRAME)
    for k in (0.3, 0.7):
        u = x[0] + (x[1] - x[0]) * k if x[1] - x[0] > y[1] - y[0] else (x[0] + x[1]) / 2
        v = (y[0] + y[1]) / 2 if x[1] - x[0] > y[1] - y[0] else y[0] + (y[1] - y[0]) * k
        span(a, (u - 0.24, u + 0.24), (v - 0.02, v + 0.02), (z + 1.15, z + 1.48), IRON)
        span(a, (u - 0.04, u + 0.04), (v - 0.04, v + 0.04), (z + 1.05, z + 1.18), IRON)


def low_shelf(a, x, y, z, w, axis='x'):
    """Boxes of picture books, open on top."""
    def b(u, v, zz, m):
        span(a, *((u, v) if axis == 'x' else (v, u)), zz, m)
    cx, cy = (x, y) if axis == 'x' else (y, x)
    n = round(w / 0.6)
    for i in range(n):
        u = cx - w / 2 + 0.6 * i
        b((u + 0.01, u + 0.59), (cy - 0.25, cy + 0.25), (z, z + 0.5), KIDS[i % 4])
        for k in range(7):
            b((u + 0.05 + 0.075 * k, u + 0.1 + 0.075 * k), (cy - 0.2, cy + 0.2), (z + 0.5, z + 0.62 + 0.04 * (k % 3)), KIDS[(i + k) % 4])
    d = ((cx - w / 2, cx + w / 2), (cy - 0.25, cy + 0.25))
    span(a, *(d if axis == 'x' else d[::-1]), (z, z + 0.6), None, True)


def stool(a, x, y, z, mat):
    a.cyl(0.2, 0.32, (x, y, z + 0.16), mat, seg=14)


def villa(a):
    top = 6.6
    # vestibule: cross vault, lantern, the great window of the front
    y0, y1 = 0.46, 5.0
    room(a, (-3.5, 3.5), (y0, y1), (F, 8.95), CREAM, MARBLE, None, [('s', -3.2, 3.2, F, 8.95), ('n', -0.9, 0.9, F, 5.2), ('w', 2.95, 4.05, F, 4.5), ('e', 2.95, 4.05, F, 4.5)])
    m, k = 14, 10
    rows = [[(-3.5 + 7.0 * i / m, y0 + (y1 - y0) * j / k, 6.5 + 2.4 * max(math.sqrt(max(0, 1 - (2 * i / m - 1) ** 2)), math.sqrt(max(0, 1 - (2 * j / k - 1) ** 2))))
             for i in range(m + 1)] for j in range(k + 1)]
    a.grid(rows, CREAM, smooth=False, flip=True)
    for z in (6.35, 6.55):
        for x in (-3.5, 3.46):
            span(a, (x, x + 0.04), (y0, y1), (z, z + 0.06), PALE)
    a.cyl(0.012, 1.6, (0, 2.7, 8.1), IRON, seg=5)
    a.cyl(0.26, 0.5, (0, 2.7, 7.0), LIGHT, seg=6, r2=0.34, smooth=False)
    for i in range(6):
        c, s = math.cos(math.pi * i / 3), math.sin(math.pi * i / 3)
        a.tube([(0.27 * c, 0.27 * s + 2.7, 6.74), (0.36 * c, 0.36 * s + 2.7, 7.27), (0, 2.7, 7.5)], 0.02, IRON, seg=4)
    light(0, 2.7, 6.6, 70, 10)
    for s in (-1, 1):  # leaves of the glass door, open
        span(a, sorted((s * 0.98, s * 1.03)), (0.45, 1.4), (F + 0.02, 4.55), GREY)
    # the hall, two storeys high
    hy = (5.3, 17.2)
    hx = (-6.35, 6.35)
    high = 12.88  # under the eaves of the roofs
    room(a, hx, hy, (F, high), 'M_Hall_Wall', None, None, [('s', -0.9, 0.9, F, 5.2), ('n', -0.9, 0.9, F, 4.6), ('w', 12.0, 13.4, F, 4.6), ('e', 12.0, 13.4, F, 4.6)], tile=3)
    corners = [(hx[0], hy[0]), (hx[1], hy[0]), (hx[1], hy[1]), (hx[0], hy[1])]
    a.quad([(*p, high) for p in corners[::-1]], 'M_Hall_Ceiling', uvs=[(0, 1), (1, 1), (1, 0), (0, 0)])
    face(a, [(*p, F) for p in corners], (0, 0, 1), MARBLE)
    for i in range(6):  # floor: a pale star around a dark ring
        r0, r1 = 0.8 + 0.7 * i, 0.9 + 0.7 * i
        if i % 2 == 0:
            n = 32
            for j in range(n):
                u, v = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                a.quad([(r * math.cos(t), 11.25 + r * math.sin(t), F + 0.004) for r, t in ((r0, u), (r1, u), (r1, v), (r0, v))], 'M_Marble_Green')
    span(a, hx, (hy[0], hy[0] + 0.06), (10.45, 10.6), PALE)
    span(a, hx, (hy[1] - 0.06, hy[1]), (10.45, 10.6), PALE)
    for x in (hx[0], hx[1] - 0.06):
        span(a, (x, x + 0.06), hy, (10.45, 10.6), PALE)
    for i in range(3):  # the upper windows, yellow frames
        u = hx[0] + (hx[1] - hx[0]) * (i + 0.5) / 3
        v = hy[0] + (hy[1] - hy[0]) * (i + 0.5) / 3
        for side, at, c in (('s', hy[0], u), ('n', hy[1], u), ('w', hx[0], v), ('e', hx[1], v)):
            window(a, side, at, c, 1.7, 11.35, 12.75, 'M_Plaster_Yellow')
            s = 1 if side in 'ws' else -1
            q = sorted((at + s * 0.016, at + s * 0.02))
            span(a, *((q, (c - 0.85, c + 0.85)) if side in 'we' else ((c - 0.85, c + 0.85), q)), (11.35, 12.75), LIGHT)
    tree_lamp(a, 0, 11.25, 7.6, high, 1.05)
    light(0, 11.25, 6.6, 220, 17)
    light(0, 11.25, 10.4, 140, 14)
    door(a, 'y', (y1, hy[0]), 0, 1.8, F, 3.0, WOOD, leaf=False)
    # the hall is used for meetings and exhibitions: chairs, stands with pictures, a bust on its base
    for r in range(4):
        for i in range(8):
            x = -4.0 + 0.62 * i + (3.0 if i > 3 else 0)
            sme.chair_at(a, (x, 13.4 + 0.95 * r - 0.4), F, -1)
        for x0, x1 in ((-4.3, -1.8), (1.2, 3.7)):
            span(a, (x0, x1), (12.9 + 0.95 * r, 13.4 + 0.95 * r), (F, F + 0.85), None, True)
    for s in (-1, 1):
        for y in (6.9, 9.3):
            x = s * 5.2
            span(a, (x - 0.03, x + 0.03), (y - 0.75, y + 0.75), (F + 0.5, F + 2.0), FRAME)
            span(a, sorted((x - s * 0.03, x - s * 0.05)), (y - 0.6, y + 0.6), (F + 0.7, F + 1.8), 'M_Paint_Sky' if y < 8 else 'M_Plaster_Ochre')
            for q in (-0.6, 0.6):
                span(a, (x - 0.2, x + 0.2), (y + q - 0.02, y + q + 0.02), (F, F + 0.5), IRON)
            span(a, (x - 0.1, x + 0.1), (y - 0.75, y + 0.75), (F, F + 2), None, True)
    span(a, (-3.0, -2.55), (5.45, 5.9), (F, F + 1.2), WOOD, True)
    a.lathe([(0.17, F + 1.2), (0.16, F + 1.25), (0.09, F + 1.36), (0.08, F + 1.46), (0.13, F + 1.56), (0.12, F + 1.72), (0.0, F + 1.82)], (-2.78, 5.68, 0), 'M_Metal_Bronze', seg=14)
    # rooms at both sides of the vestibule
    for s in (-1, 1):
        x = sorted((s * 3.8, s * 6.65))
        room(a, x, (y0, 5.0), (F, top), CREAM, MARBLE, WHITE, [('e' if s < 0 else 'w', 2.95, 4.05, F, 4.5), ('w' if s < 0 else 'e', 2.95, 4.05, F, 4.5)])
        door(a, 'x', (s * 3.5, s * 3.8), 3.5, 1.1, F, 2.3, leaf=False)
        door(a, 'x', (s * 6.65, s * 6.9), 3.5, 1.1, F, 2.3, leaf=False)
        window(a, 's', y0, s * 5.2, 1.2, 9.95 - 5.0, 6.2)
        lamp(a, s * 5.2, 2.7, top, 0.9, 40, 8, 1.2)
        door(a, 'x', (s * 6.35, s * 6.9), 12.7, 1.4, F, 2.4, leaf=False)
    desk(a, (-6.0, -4.6), (0.9, 1.5), F)
    text(a, 'ACCOGLIENZA', 0.2, (-5.2, 4.985, 4.9), (0, -1, 0), 'M_Paint_Maroon')
    text(a, 'BAMBINI  E  RAGAZZI', 0.16, (-3.485, 3.5, 4.85), (1, 0, 0), 'M_Paint_Maroon')
    text(a, 'SCALONE   PRESTITO', 0.16, (3.485, 3.5, 4.85), (-1, 0, 0), 'M_Paint_Maroon')
    # children's rooms
    room(a, (-15.4, -6.9), (2.35, 10.6), (F, top), 'M_Plaster_Yellow', WOOD, WHITE, [('e', 2.95, 4.05, F, 4.5), ('n', -11.6, -10.4, F, 4.6)])
    room(a, (-15.4, -6.9), (10.9, 19.4), (F, top), CREAM, WOOD, WHITE, [('e', 12.0, 13.4, F, 4.6), ('s', -11.6, -10.4, F, 4.6), ('w', 14.4, 15.6, F, 4.6)])
    room(a, (-25.6, -15.7), (8.95, 19.4), (F, top), 'M_Plaster_Yellow', WOOD, WHITE, [('e', 14.4, 15.6, F, 4.6)])
    door(a, 'y', (10.6, 10.9), -11.0, 1.2, F, 2.4, leaf=False)
    door(a, 'x', (-15.7, -15.4), 15.0, 1.2, F, 2.4, leaf=False)
    for side, at, cs in (('s', 2.35, (-10.2, -13.5)), ('w', -15.4, (3.9, 6.6)), ('n', 19.4, (-14, -11.4)), ('n', 19.4, (-17.5, -20.5, -23.5)), ('s', 8.95, (-18, -21, -23.9)),
                         ('w', -25.6, (11.6, 16.2))):
        for c in cs:
            window(a, side, at, c, 1.15, 2.95, 5.8)
    for x, y in ((-11, 4.4), (-11, 8.2), (-11, 13), (-11, 17), (-20.6, 11.6), (-20.6, 16.6)):
        lamp(a, x, y, top, 1.4, 60, 10, 1.4)
    low_shelf(a, -13.6, 10.3, F, 2.4)
    low_shelf(a, -14.95, 5.2, F, 1.8, 'y')
    a.cyl(1.7, 0.012, (-11.0, 5.6, F + 0.008), 'M_Paint_Sky', seg=32)
    for i in range(7):
        t = 2 * math.pi * i / 7
        stool(a, -11.0 + 1.25 * math.cos(t), 5.6 + 1.25 * math.sin(t), F, KIDS[i % 4])
    for i in range(3):  # a hut of coloured frames where one reads
        x = -14.4 + 0.55 * i
        a.tube([(x, 7.6, F), (x, 7.6, F + 1.1), (x, 8.4, F + 1.75), (x, 9.2, F + 1.1), (x, 9.2, F)], 0.045, KIDS[i], seg=6)
    span(a, (-14.4, -13.3), (7.6, 9.2), (F, F + 0.18), 'M_Paint_Red', True)
    for x in (-13.6, -9.4):
        sme.table(a, a, (x, 16.8), F, 1.9, 0.9, 4)
    sme.shelf(a, -13.6, 12.0, F, 2.2, axis='x', h=1.5)
    low_shelf(a, -11.4, 19.0, F, 1.8)
    for y in (11.0, 17.6):
        sme.shelf(a, -19.4, y, F, 3.0, axis='x', h=1.6)
        sme.shelf(a, -23.4, y, F, 3.0, axis='x', h=1.6)
    sme.table(a, a, (-20.6, 14.4), F, 2.4, 1.0, 6)
    # staircase: two flights, a door at the top that stays closed
    sx = (6.9, 15.4)
    room(a, sx, (2.35, 8.4), (F, 8.95), CREAM, MARBLE, WHITE, [('w', 2.95, 4.05, F, 4.5), ('n', 13.4, 14.6, F, 4.2)])
    n = 13
    a_y, b_y = (4.35, 5.95), (6.05, 7.65)
    for i in range(n):  # first flight along the middle of the room, second one back towards the entrance
        u0, u1 = 8.6 + 3.6 * i / n, 8.6 + 3.6 * (i + 1) / n
        span(a, (u0, u1), a_y, (F, F + 2.2 * (i + 1) / n), PALE)
        v1, v0 = 12.2 - 3.6 * i / n, 12.2 - 3.6 * (i + 1) / n
        z = 4.4 + 2.2 * (i + 1) / n
        span(a, (v0, v1), b_y, (z - 0.3, z), PALE)
    a.collide_hull([(x, y, z) for y in a_y for x, z in ((8.6, F), (12.2, 4.4), (12.2, F))])
    a.collide_hull([(x, y, z) for y in b_y for x, z in ((12.2, 4.4), (8.6, 6.6), (8.6, 6.3), (12.2, 4.1))])
    span(a, (12.2, 13.3), (a_y[0], b_y[1]), (4.15, 4.4), PALE, True)
    span(a, (6.9, 8.6), (6.0, 7.65), (6.35, 6.6), PALE, True)
    span(a, (12.9, 13.2), (a_y[0], a_y[0] + 0.3), (F, 4.15), PALE, True)
    for p, q in (((8.6, a_y[0] + 0.06, F), (12.2, a_y[0] + 0.06, 4.4)), ((12.2, b_y[1] - 0.06, 4.4), (8.6, b_y[1] - 0.06, 6.6)), ((12.2, 6.0, 4.4), (8.6, 6.0, 6.6)),
                 ((12.2, a_y[0] + 0.06, 4.4), (13.25, a_y[0] + 0.06, 4.4)), ((13.25, a_y[0] + 0.06, 4.4), (13.25, b_y[1], 4.4)), ((8.6, 6.02, 6.6), (6.9, 6.02, 6.6))):
        m = max(2, round(math.dist(p, q) / 0.3))
        a.tube([(p[0], p[1], p[2] + 0.95), (q[0], q[1], q[2] + 0.95)], 0.035, WOOD, seg=6)
        for i in range(m + 1):
            u = [p[j] + (q[j] - p[j]) * i / m for j in range(3)]
            a.cyl(0.012, 0.95, (u[0], u[1], u[2] + 0.475), IRON, seg=5)
    span(a, (6.9, 6.96), (6.3, 7.3), (6.6, 8.7), WOOD)
    for c in (10.2, 13.5):
        window(a, 's', 2.35, c, 1.15, 2.95, 5.8)
    light(10.8, 3.6, 7.6, 90, 12)
    a.cyl(0.18, 0.36, (10.8, 3.6, 8.0), LIGHT, seg=6, r2=0.26, smooth=False)
    a.cyl(0.012, 0.8, (10.8, 3.6, 8.55), IRON, seg=5)
    # lending, music and films
    room(a, (6.9, 15.4), (8.7, 19.4), (F, top), CREAM, WOOD, WHITE, [('w', 12.0, 13.4, F, 4.6), ('s', 13.4, 14.6, F, 4.2), ('e', 14.4, 15.6, F, 4.6)])
    room(a, (15.7, 25.6), (8.95, 19.4), (F, top), 'M_Plaster_Ochre', WOOD, WHITE, [('w', 14.4, 15.6, F, 4.6)])
    door(a, 'y', (8.4, 8.7), 14.0, 1.2, F, 2.0, leaf=False)
    door(a, 'x', (15.4, 15.7), 15.0, 1.2, F, 2.4, leaf=False)
    for side, at, cs in (('n', 19.4, (11.4, 14, 17.5, 20.5, 23.5)), ('s', 8.95, (18, 21, 23.9))):
        for c in cs:
            window(a, side, at, c, 1.15, 2.95, 5.8)
    for x, y in ((11, 11), (11, 16.4), (20.6, 11.6), (20.6, 16.6)):
        lamp(a, x, y, top, 1.4, 60, 10, 1.4)
    text(a, 'PRESTITO', 0.26, (9.6, 8.715, 5.2), (0, 1, 0), 'M_Paint_Maroon')
    desk(a, (8.0, 11.0), (9.7, 10.4), F)
    for y in (14.6, 16.2, 17.8):
        sme.shelf(a, 11.4, y, F, 4.4, axis='x', h=2.0)
    text(a, 'MUSICA  E  FILM', 0.26, (15.715, 12.0, 5.2), (1, 0, 0), 'M_Paint_Maroon')
    for x in (18.2, 20.2):
        for y in (10.9, 17.7):
            sme.shelf(a, x, y, F, 2.2, axis='y', h=1.4)
    for i in range(3):  # places to listen
        y = 11.0 + 2.8 * i
        span(a, (24.2, 25.4), (y - 0.7, y + 0.7), (F, F + 0.42), 'M_Paint_Maroon', True, 0.05)
        span(a, (25.15, 25.45), (y - 0.7, y + 0.7), (F + 0.42, F + 0.95), 'M_Paint_Maroon', bevel=0.05)
    # behind the hall: down to street level and out to the glass passage
    room(a, hx, (17.5, 19.4), (F, top), CREAM, None, WHITE, [('s', -0.9, 0.9, F, 4.6), ('n', 5.1, 6.2, F, F + 0.15)])
    for x, y, z, out in (((1.2, 6.35), 17.5, (G, F), (0, 1, 0)), ((1.2, 5.1), 19.4, (G, F), (0, -1, 0)), ((6.2, 6.35), 19.4, (G, F), (0, -1, 0))):
        face(a, [(x[0], y, z[0]), (x[1], y, z[0]), (x[1], y, z[1]), (x[0], y, z[1])], out, CREAM)
    face(a, [(6.35, 17.5, G), (6.35, 19.4, G), (6.35, 19.4, F), (6.35, 17.5, F)], (-1, 0, 0), CREAM)
    span(a, (hx[0], 1.2), (17.5, 19.4), (F - 0.2, F), MARBLE)
    n = 12
    for i in range(n):
        span(a, (1.2 + 3.6 * i / n, 1.2 + 3.6 * (i + 1) / n), (17.5, 19.4), (G - 0.1, F - (F - G) * (i + 1) / n), PALE)
    face(a, [(4.8, 17.5, G), (6.35, 17.5, G), (6.35, 19.4, G), (4.8, 19.4, G)], (0, 0, 1), MARBLE)
    a.collide_hull([(x, y, z) for y in (17.4, 19.5) for x, z in ((1.2, F), (4.8, G), (1.2, 0), (4.8, 0))])
    span(a, (1.0, 6.5), (17.2, 17.45), (0, F), None, True)
    span(a, (6.35, 6.6), (17.3, 19.6), (0, F), None, True)
    door(a, 'y', (17.2, 17.5), 0, 1.8, F, 2.4, leaf=False)
    door(a, 'y', (19.4, 19.85), 5.65, 1.1, G, 2.2, FRAME, leaf=False)
    text(a, 'SALA LETTURA', 0.18, (5.65, 19.385, 2.75), (0, -1, 0), 'M_Paint_Maroon')
    lamp(a, -2.5, 18.4, top, 1.0, 45, 9, 1.4)
    lamp(a, 4.0, 18.4, top, 1.0, 45, 9, 1.4)
    # floors of the raised storey
    for s in (-1, 1):
        for x0, x1, y0 in ((6.35, 15.6, 2.0), (15.6, 25.8, 8.6)):  # the ends stand back
            span(a, sorted((s * x0, s * x1)), (y0, 19.6), (F - 0.3, F), None, True)
    span(a, (-6.36, 6.36), (0.3, 17.45), (F - 0.3, F), None, True)
    span(a, (-7.3, 7.3), (0.0, 5.2), (F - 0.3, F), None, True)
    span(a, (-6.4, 1.2), (17.4, 19.6), (F - 0.3, F), None, True)


def pavilion(a, R):
    # glazed walk around the little court
    face(a, [(-9.9, 19.9, G), (9.5, 19.9, G), (9.5, 30.0, G), (-9.9, 30.0, G)], (0, 0, 1), RESIN)
    x0, x1, y0, y1 = R.COURT
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        for z in (1.1, 2.3):  # the panes are left out: clear glass
            R.upright(a, p, q, z, z + 0.05, 0.06, GREY, solid=False)
        n = 5
        for i in range(n):
            u = [p[k] + (q[k] - p[k]) * i / n for k in (0, 1)]
            span(a, (u[0] - 0.04, u[0] + 0.04), (u[1] - 0.04, u[1] + 0.04), (G, 3.58), GREY)
        R.upright(a, p, q, 0, 0.34, 0.1, GREY, solid=False)
    span(a, (x0, x1), (y0, y1), (0, 3.58), None, True)
    face(a, [(x0, y0, 0.3), (x1, y0, 0.3), (x1, y1, 0.3), (x0, y1, 0.3)], (0, 0, 1), 'M_Gravel_Park')
    for i in range(9):
        x, y = x0 + 0.9 + 1.9 * (i % 3), y0 + 0.9 + 1.7 * (i // 3)
        r = 0.42 + 0.12 * (i * 5 % 3)
        a.lathe([(0.1, 0.3), (r, 0.3 + r * 0.6), (r * 0.9, 0.3 + r * 1.3), (0, 0.3 + r * 1.9)], (x, y, 0), 'M_Grass_Park', seg=9)
    for r in ((-9.9, 9.5, 19.9, y0), (-9.9, 9.5, y1, 30.0), (-9.9, x0, y0, y1), (x1, 9.5, y0, y1)):
        face(a, [(r[0], r[2], 3.57), (r[1], r[2], 3.57), (r[1], r[3], 3.57), (r[0], r[3], 3.57)], (0, 0, -1), WHITE)
    for x in (-7.0, 6.0):
        for y in (22.0, 27.6):
            lamp(a, x, y, 3.56, 1.2, 45, 9)
    for y in (22.4, 25.4):
        span(a, (-9.4, -8.7), (y - 0.9, y + 0.9), (G, G + 0.42), 'M_Paint_Teal', True, 0.04)
    # atrium of the white block: desk, notice board, offices and toilets behind closed doors
    b0, b1, y0, y1, h = -10.3, 9.5, 30.25, 41.75, 3.6
    L = R.LINK
    room(a, (-4.6, 4.0), (y0, y1), (G, h), WHITE, RESIN, WHITE, [('s', *L, G, 2.7), ('n', *L, G, 2.7)])
    for s, x in ((1, -4.6), (-1, 4.0)):
        for y, name in ((32.4, 'UFFICI' if s > 0 else 'WC'), (39.0, 'DIREZIONE' if s > 0 else 'DEPOSITO')):
            span(a, sorted((x, x + s * 0.05)), (y - 0.45, y + 0.45), (G, 2.25), 'M_Paint_Blue')
            text(a, name, 0.14, (x + s * 0.02, y, 2.45), (s, 0, 0), 'M_Paint_Black')
    desk(a, (-4.2, -3.4), (34.0, 37.2), G, FRAME)
    span(a, (3.95, 3.99), (34.4, 37.2), (1.1, 2.4), 'M_Cloth_Green')
    for i in range(8):
        span(a, (3.92, 3.95), (34.6 + 0.32 * i, 34.82 + 0.32 * i), (1.3 + 0.5 * (i % 2), 1.62 + 0.5 * (i % 2)), (FRAME, 'M_GTT_Yellow', 'M_Paint_Sky')[i % 3])
    lamp(a, -0.4, 33, h, 1.6, 55, 9)
    lamp(a, -0.4, 39, h, 1.6, 55, 9)
    face(a, [(L[0], 41.75, G), (L[1], 41.75, G), (L[1], 44.7, G), (L[0], 44.7, G)], (0, 0, 1), RESIN)
    # reading room
    n = 12
    x0, x1 = -16.1, 15.3
    bow = [(x0 + (x1 - x0) * i / n, 42.1 + 2.6 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for p, q in zip(bow, bow[1:]):
        face(a, [(*p, G), (*q, G), (q[0], 65.0, G), (p[0], 65.0, G)], (0, 0, 1), 'M_Cloth_Grey')
        face(a, [(*p, 5.03), (*q, 5.03), (q[0], 65.0, 5.03), (p[0], 65.0, 5.03)], (0, 0, -1), WHITE)
    for i in range(5):
        for s in (-1, 1):
            sme.shelf(a, s * 9.6 - 0.4, 48.2 + 2.0 * i, G, 7.6, axis='x', h=2.0)
    for i in range(6):
        for x in (-11.4, -6.4, 5.6, 10.6):
            if i < 2:
                sme.table(a, a, (x, 60.0 + 2.9 * i), G, 3.2, 1.1, 8)
                for d in (-0.8, 0.8):
                    a.lathe([(0.09, G + 0.75), (0.02, G + 0.8), (0.02, G + 1.1), (0.14, G + 1.12), (0.08, G + 1.24), (0, G + 1.25)], (x + d, 60.0 + 2.9 * i, 0), 'M_Metal_DarkGreen', seg=10)
    for i in range(4):  # catalogue: screens one stands at
        y = 49.0 + 2.2 * i
        span(a, (-0.95, 0.15), (y - 0.3, y + 0.3), (G, G + 1.0), FRAME, True)
        span(a, (-0.7, -0.1), (y - 0.02, y + 0.02), (G + 1.12, G + 1.5), IRON)
        span(a, (-0.44, -0.36), (y - 0.04, y + 0.04), (G + 1.0, G + 1.14), IRON)
    for x in (-11, -4, 3.4, 10.4):
        for y in (49, 54.5, 60.5):
            lamp(a, x, y, 5.03, 2.4, 65, 11, 0.5)
    for x in (-5.4, 4.6):
        for y in (50, 58):
            a.cyl(0.16, 5.0 - G, (x, y, (5.0 + G) / 2), WHITE, seg=14)
            a.collide((0.34, 0.34, 5), (x, y, 2.5))


def arancera(a, R):
    """Newspapers and periodicals: one long curved room."""
    o, r0, r1, n = R.ARC, R.R0 + 0.35, R.R1 - 0.13, 32
    top = 4.45

    def polar(r, t, z):
        return o[0] + r * math.cos(t), o[1] + r * math.sin(t), z
    ts = [-math.pi / 2 + math.pi * i / n for i in range(n + 1)]
    a.grid([[polar(r, t, G + 0.02) for t in ts] for r in (R.R0 - 0.1, r1)], 'M_Marble_Cream', flip=True)
    a.grid([[polar(r, t, top) for t in ts] for r in (R.R0 + 0.1, r1)], WHITE)
    a.grid([[polar(r1, t, z) for t in ts] for z in (G, top)], 'M_Plaster_Yellow', smooth=False, flip=True)
    for s in (-1, 1):  # ends
        t = s * math.pi / 2
        p, q = polar(R.R0, t, 0), polar(R.R1, t, 0)
        a.quad([(p[0], p[1] - s * 0.02, G), (q[0], q[1] - s * 0.02, G), (q[0], q[1] - s * 0.02, top), (p[0], p[1] - s * 0.02, top)], 'M_Plaster_Yellow', both=True)
        span(a, (p[0] - 0.4, p[0]), sorted((p[1], q[1])), (0, top), None, True)
    for i in range(16):  # racks of newspapers on the long wall
        t = -math.pi / 2 + math.pi * (i + 0.5) / 16
        if i in (0, 1):
            continue
        a.on(*polar(r1 - 0.18, t, G)[:2], G, math.degrees(t) - 90)
        a.block(-1.2, 1.2, 0.05, 0.16, 0, 2.0, WOOD)
        for k in range(4):
            z = 0.35 + 0.42 * k
            a.block(-1.15, 1.15, -0.16 + 0.05 * k, 0.05, z - 0.03, z, WOOD)
            for j in range(6):
                u = -1.0 + 0.36 * j
                a.prism([(u, z), (u + 0.29, z), (u + 0.29, z + 0.34), (u, z + 0.34)], 0.015, (FRAME, 'M_Paint_Sky', 'M_Plaster_Cream', 'M_Paint_Red')[(i * 3 + j * 5 + k) % 7 % 4],
                        axis='y', at=(0, -0.05 + 0.04 * k, 0))
    for i in range(8):  # tables between the windows
        t = -math.pi / 2 + math.pi * (i + 0.5) / 8
        if i == 3:
            continue
        rm = 13.6
        c = polar(rm, t, 0)
        a.on(c[0], c[1], G, math.degrees(t) - 90)
        a.block(-1.1, 1.1, -0.42, 0.42, 0.71, 0.75, WOOD)
        for u in (-0.95, 0.9):
            a.block(u, u + 0.05, -0.35, 0.35, 0, 0.71, IRON)
        for u in (-0.55, 0.55):
            for s in (-1, 1):
                a.block(u - 0.21, u + 0.21, *sorted((s * 0.5, s * 0.9)), 0.42, 0.46, 'M_Paint_Teal')
                a.block(u - 0.21, u + 0.21, *sorted((s * 0.86, s * 0.9)), 0.5, 0.86, 'M_Paint_Teal')
                a.block(u - 0.02, u + 0.02, *sorted((s * 0.6, s * 0.8)), 0, 0.42, IRON)
        a.on()
        k = 1.3 / rm
        a.collide_hull([polar(r, t + s * k, z) for r in (rm - 0.85, rm + 0.85) for s in (-1, 1) for z in (0, 0.9)])
        lamp_at = polar(14.2, t, 0)
        a.cyl(0.3, 0.16, (lamp_at[0], lamp_at[1], 3.3), LIGHT, seg=16, r2=0.12)
        a.cyl(0.01, 1.1, (lamp_at[0], lamp_at[1], 3.9), IRON, seg=4)
        light(lamp_at[0], lamp_at[1], 3.0, 50, 9)
    # the corner for coffee at the northern end
    for t in (-1.42, -1.3, -1.18):
        a.on(*polar(15.6, t, 0)[:2], G, math.degrees(t) - 90)
        a.block(-1.0, 1.0, -0.3, 0.3, 0, 1.05, WOOD)
        a.block(-1.02, 1.02, -0.36, 0.36, 1.05, 1.1, 'M_Marble_White')
        a.on()
    a.collide_hull([polar(r, t, z) for r in (15.2, 16.0) for t in (-1.49, -1.11) for z in (0, 1.2)])
    c = polar(15.6, -1.36, 0)
    a.box((0.55, 0.5, 0.45), (c[0], c[1], G + 1.33), 'M_Paint_Silver', bevel=0.03)
    for i in range(5):
        a.lathe([(0.03, 0), (0.045, 0.07), (0.04, 0.07)], polar(15.55, -1.28 + 0.02 * i, G + 1.1), FRAME, seg=8)


def inset(ring, d):
    """The same outline, d metres inside."""
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])) < 0:
        ring = ring[::-1]
    out, n = [], len(ring)
    for i in range(n):
        p, q, r = (Vector(ring[k % n]) for k in (i - 1, i, i + 1))
        e, f = (q - p).normalized(), (r - q).normalized()
        m, k = Vector((-e.y, e.x)) + Vector((-f.y, f.x)), 1 + e.dot(f)
        out.append(tuple(q + m * d / k))
    return out


def meeting(a, ring, way, wall, top, floor):
    """A single room inside a house, with a way through its front door."""
    r = inset(ring, 0.33)
    tri = tessellate_polygon([[Vector((*p, 0)) for p in r]])
    for t in tri:
        face(a, [(*r[i], G) for i in t], (0, 0, 1), floor)
        face(a, [(*r[i], top) for i in t], (0, 0, -1), WHITE)
    (mx, my), out = way
    for p, q in zip(r, r[1:] + r[:1]):
        p, q = Vector(p), Vector(q)
        u = (q - p).normalized()
        inward = (-u.y, u.x, 0)
        s = (Vector((mx, my)) - p).dot(u)
        near = abs((Vector((mx, my)) - p).dot(Vector(inward[:2]))) < 0.6 and 0 < s < (q - p).length
        for b0, b1, z0 in ((0, s - 0.7, G), (s + 0.7, (q - p).length, G), (s - 0.7, s + 0.7, 2.5)) if near else ((0, (q - p).length, G),):
            e, f = p + u * b0, p + u * b1
            face(a, [(*e, z0), (*f, z0), (*f, top), (*e, top)], inward, wall)
            if z0 == G:
                m = (e + f) / 2 + Vector(inward[:2]) * 0.01
                a.box(((f - e).length, 0.03, 0.14), (*m, G + 0.07), WOOD, rot=(0, 0, math.degrees(math.atan2(u.y, u.x))))
        if near:
            for b in (s - 0.74, s + 0.74):
                e = p + u * b - Vector(inward[:2]) * 0.16
                a.box((0.09, 0.42, 2.5 - G), (*e, (2.5 + G) / 2), WOOD, rot=(0, 0, math.degrees(math.atan2(u.y, u.x))))
            e = p + u * s - Vector(inward[:2]) * 0.16
            a.box((1.5, 0.42, 0.08), (*e, 2.5), WOOD, rot=(0, 0, math.degrees(math.atan2(u.y, u.x))))
    return r


def halls(a, R):
    cento, incontro = R.WAYS_IN[0], R.WAYS_IN[1]
    r = meeting(a, R.CENTOMILA, cento, WHITE, 3.9, MARBLE)
    # platform with a screen in the long wing, rows of chairs before it
    span(a, (79.6, 82.0), (-187.6, -177.0), (G, G + 0.4), WOOD, True)
    span(a, (82.05, 82.1), (-185.4, -179.4), (1.3, 3.4), FRAME)
    span(a, (80.4, 81.0), (-183.9, -181.0), (G + 0.4, G + 1.15), WOOD, True)
    for i in range(3):
        sme.chair_at(a, (81.5, -183.4 + 1.0 * i), G + 0.4, 1)
    for row in range(4):
        x = 78.0 - 1.0 * row
        for i in range(12):
            y = -187.2 + 0.62 * i + (1.6 if i > 5 else 0)
            span(a, (x - 0.22, x + 0.22), (y - 0.22, y + 0.22), (G + 0.42, G + 0.46), 'M_Paint_Blue')
            span(a, (x - 0.26, x - 0.22), (y - 0.22, y + 0.22), (G + 0.5, G + 0.88), 'M_Paint_Blue')
            span(a, (x - 0.02, x + 0.02), (y - 0.18, y + 0.18), (G, G + 0.42), IRON)
        for y0, y1 in ((-187.5, -183.8), (-181.9, -178.2)):
            span(a, (x - 0.26, x + 0.22), (y0, y1), (G, G + 0.88), None, True)
    for x, y in ((78, -183), (78, -170), (64, -171.5), (55, -178.5), (52, -189), (59, -196)):
        lamp(a, x, y, 3.9, 1.6, 70, 12, 0.5)
    for x, y in ((57.5, -174.8), (66, -169.4), (52.5, -194.5)):
        sme.table(a, a, (x, y), G, 1.8, 0.9, 4)
    q = R.INCONTRO
    body = [q[2], q[3], q[4], q[5]]
    r = meeting(a, body, incontro, 'M_Plaster_Yellow', 3.0, MARBLE)
    c = (sum(p[0] for p in r) / 4, sum(p[1] for p in r) / 4)
    for d in (-2.2, 2.4):
        sme.table(a, a, (c[0] + d, c[1] - d * 0.4), G, 1.0, 1.0, 2)
        lamp(a, c[0] + d, c[1] - d * 0.4, 3.0, 1.0, 45, 8)
        for i in range(9):  # cards left on the table
            a.box((0.06, 0.09, 0.002), (c[0] + d - 0.3 + 0.075 * i, c[1] - d * 0.4 + 0.12 * math.sin(i * 2.1), G + 0.753), FRAME, rot=(0, 0, 40 * i))


def build(R):
    a = Church(NAME, 'Landmarks', 120000)
    LAMPS.clear()
    global RIGNON
    RIGNON = R
    villa(a)
    pavilion(a, R)
    arancera(a, R)
    halls(a, R)
    a.on()
    return a


def ways():
    R, m = RIGNON, 0.36
    t = -math.pi / 2 + math.pi * 3.5 / 8

    def polar(r, t):
        return R.ARC[0] + r * math.cos(t), R.ARC[1] + r * math.sin(t)

    def through(i, d):
        (x, y), o = R.WAYS_IN[i]
        return [(x + o[0] * k, y + o[1] * k) for k in (1.6, -d)]
    s = R.STAIR
    x = s['land'] + s['wide'] / 2
    return {
        'villa: outer stairs, vestibule, hall': (m, 1.8, G, [(x, -7.0), (x, -s['deep'] / 2), (0, -s['deep'] / 2), (0, 11.0)]),
        'villa: children': (m, 1.8, F, [(0, 3.5), (-8.2, 3.5), (-8.2, 8.6), (-11, 8.9), (-11, 13.4), (-12.4, 15.0)]),
        'villa: from the hall to the children': (m, 1.8, F, [(0, 11.0), (0, 12.2), (-5.0, 12.5), (-8.5, 12.8)]),
        'villa: staircase': (m, 1.8, F, [(0, 3.5), (7.7, 3.5), (7.7, 5.15), (12.7, 5.15), (12.7, 6.85), (7.6, 6.85)]),
        'villa: lending, music': (m, 1.8, F, [(7.7, 3.5), (13.9, 3.4), (13.9, 11.6), (14.4, 13.0), (14.5, 15.0), (16.6, 15.0), (22.4, 14.6)]),
        'villa: down to the passage, court, atrium, reading room': (m, 1.8, F, [(0, 11.0), (0, 12.6), (-0.35, 18.45), (5.65, 18.45), (5.65, 21.2), (3.2, 23), (3.2, 28.9), (-0.4, 29), (-0.4, 46.6), (1.6, 48), (1.6, 58.3), (-0.4, 63)]),
        'Arancera': (m, 1.8, G, [polar(10.5, t), polar(15.35, t), polar(15.35, 0.0), polar(15.35, 0.4), polar(15.35, 0.8), polar(15.35, 1.2)]),
        'Arancera: coffee': (m, 1.8, G, [polar(15.35, t), polar(15.35, -0.5), polar(15.35, -0.75), polar(15.2, -0.97)]),
        'Sala dei Centomila': (m, 1.8, G, through(0, 2.5)),
        "Centro d'incontro": (m, 1.8, G, through(1, 1.6))}


def check(models):
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    print('   ways closed:', pala.check_routes(models))


def placement():
    import json
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    old['props'][NAME] = dict(lights=[[*(round(v, 2) for v in RIGNON.world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS], instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Hall': ((0.8, 14, 7.6), (-4.6, 6.2, 3.9), 15), 'Vestibule': ((0, 0, 5.0), (0.6, 7.5, 3.8), 17), 'Children': ((-12.5, 5.5, 3.0), (-7.5, 9.9, 4.0), 17),
    'Staircase': ((11.6, 6, 4.6), (7.3, 2.8, 3.9), 16), 'Lending': ((12, 18, 3.3), (7.5, 11.2, 4.0), 17), 'Passage': ((-2, 26, 1.4), (8.6, 20.6, 1.9), 17),
    'Reading': ((-6, 60, 1.4), (1.4, 45.4, 2.2), 17), 'Newspapers': ((72, -4, 1.5), (74.6, -17.5, 1.9), 18), 'Meeting': ((82, -182, 1.8), (74.8, -186.5, 2.0), 17),
    'Cards': ((-22.6, -159, 0.8), (-27.6, -154.4, 1.9), 17), 'Entry': ((0, 1.5, 6.6), (-2.6, 4.7, 3.7), 14)}


def pictures(wanted, draft):
    nt.studio((0, 0, 3), (30, 0, 2), 20, sun=(48, 0, -30), ground=False)
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size, lit.color = cd * 2.2, 0.3, (1, 0.9, 0.75)
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Rignon_Inside_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 12 if draft else 24)
