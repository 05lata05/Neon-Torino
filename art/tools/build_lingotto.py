"""Lingotto, via Nizza (A8): the car factory of 1916-23 with the test track on its roof, to drive on. From the repository root:
    blender --background --python art/tools/build_lingotto.py      (-- View [View]: only those pictures; -- none: only the files)

Real data (art/refs/Lingotto/STUDY.md): outline, courts, blocks across, ramp towers, dome, helipad and head building from OpenStreetMap (way 23028151,
parts 10543623xx, 10524347xx, courts 1015820491 and others); bays of 6 m, five storeys, roof at 28.45 m, pavilion at 33.55 m, gallery at 37.35 m, its
stair and canopy from the section published by the architects; track: two straights of 427 m, half circles of 20 m inside and 36 m outside read on the
aerial photo of 2010 (one lap 1,030 m; said to be about 1 km); curves banked as a parabola; dome 14 m wide and 8 m high; 28 islands of plants.
Heights of the banking (6.2 m) read on the section: good to about 1 m. Colours and windows from photographs that were looked at and never copied.
Invented: the ramps' exact shape (oval, 5 turns and a quarter, 6.4%), the way in for cars from the east and the way out at the top round the outside of the
curve, the open top of the ramp towers (there is a terrace), the hall of the ground floor (columns, stalls and stairs; the real one is a shopping centre and a
trade fair hall), its passages, the rooms in the gallery box, size and plants of the islands (smaller than the real ones, all on the inner side, so that one
can drive fast), the white line of the timed lap, glass over the courts, ends of the courts. Left out on purpose: names of shops, hotel and car maker, pictures of the art collection
(empty frames). Hotels, offices, the university, cinema and auditorium are closed.

Frame: x along the building towards the north head (via Nizza side of the map), y to the west (railway), z = 0 the street; pivot on the axis, 280 m from
the start of the drawing's bays. x + 280 is the distance used in the study.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nt_art as nt  # noqa: E402
import pool_parts as pp  # noqa: E402
from nt_art import Vector  # noqa: E402
from pool_parts import CONC, DARK, DECK, GREEN, PLASTER, STEEL, TIMBER, WHITE, Place, place, run  # noqa: E402

BODY, TRACK, RAMPS = 'SM_Lingotto', 'SM_Lingotto_Track', 'SM_Lingotto_Ramps'
FRAME = (1466.2, 1598.0), (0.9311, 0.3647)
ALONG = (FRAME[1][1], -FRAME[1][0])
WALL, BAR, ROAD, GRASS, SOIL, LAMP = 'M_Plaster_Cream', 'M_Metal_Grey', 'M_Asphalt_City', 'M_Grass_Park', 'M_Bark_Tilia', 'M_Light_White'
P, FLOOR, TOP = 0.05, 5.69, 28.45
OUT, IN = 40.6, 16.0                          # half widths: outer walls, courts
S0, S1 = 48.0, 475.0                          # centres of the curves
R0, R1, BANK, FADE = 20.0, 36.0, 6.2, 45.0    # track: inside, outside, rise of the outer edge, length over which it fades out
SOUTH, NORTH = 12.0, 512.6
COURTS = [(48, 114.5), (156, 252), (277.7, 359.4), (412, 475)]  # open from 16 to -16
GARDEN = COURTS[2]
HALL = (96.0, 150.0)                          # bays of the ground floor that are open
PASS = (315.0, 321.0)                         # passages to the garden
STAIR = (369.8, 378.0, -1.7, 1.7)             # shaft of the gallery's stair
EXITS = (95.0, 125.0), (398.0, 428.0)         # gaps in the wall of the track where the cars come in
LANE0, LANE1, STRAIGHT = 7.2, 15.2, 3.7       # ramps: radii of the lane, half of the straight piece


def world(s, y):
    (cx, cy), f = FRAME
    return cx + ALONG[0] * s - f[0] * y, cy + ALONG[1] * s - f[1] * y


class Long(Place):
    """Everything is written with the distances of the study; the pivot is 280 m further on."""

    def shift(self, p):
        return (p[0] - 280.0, *p[1:])


def X(s):
    return s - 280.0


def facade(a, p, q, floors=5, holes=(), door=None, top=TOP, bay=6.0, storey=FLOOR, hard=True, crown=0.9):
    """A wall of the factory: pillars every bay, a parapet per floor, wide steel windows. p, q in study metres along x or y, the outside on the right
    of who walks from p to q. holes: (m0, m1) metres from p open on the ground floor (4.6 m high);
    door: the same on the first floor, 3.4 m high."""
    d = math.dist(p, q)
    ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
    nx, ny = uy, -ux

    def slab(m0, m1, z0, z1, v0, v1, mat, solid=False):
        xs = [X(p[0] + ux * m + nx * v) for m in (m0, m1) for v in (v0, v1)]
        ys = [p[1] + uy * m + ny * v for m in (m0, m1) for v in (v0, v1)]
        a.block(min(xs), max(xs), min(ys), max(ys), z0, z1, mat, solid)

    def sheet(m0, m1, z0, z1, v, mat):
        def pt(m, z):
            return X(p[0] + ux * m + nx * v), p[1] + uy * m + ny * v, z
        a.quad([pt(m0, z0), pt(m1, z0), pt(m1, z1), pt(m0, z1)], mat)
    low = 4.6
    runs, m = [], 0.0
    for h0, h1 in sorted(holes):
        runs.append((m, h0))
        m = h1
    runs.append((m, d))
    n = max(1, round(d / bay))
    w = d / n
    for k in range(n + 1):
        c = min(max(k * w, 0.4), d - 0.4)
        inside = any(h0 + 0.3 < c < h1 - 0.3 for h0, h1 in holes)
        slab(c - 0.4, c + 0.4, low if inside else 0, top, -0.33, 0.1, WALL)
    for f in range(floors):
        z = f * storey
        for m0, m1 in (runs if f == 0 else [(0, door[0]), (door[1], d)] if door and f == 1 else [(0, d)]):
            if m1 - m0 < 0.05:
                continue
            slab(m0, m1, z, z + (1.0 if f else 0.7), -0.35, 0.0, WALL)
            sheet(m0, m1, z + 0.7, z + storey, -0.3, DARK)
            for h in (1.95, 2.9, 3.85, 4.8):
                sheet(m0, m1, z + h - 0.03, z + h + 0.03, -0.27, BAR)
            for k in range(int(m0 / w), int(math.ceil(m1 / w))):
                for j in range(1, 6):
                    m = (k + j / 6) * w
                    if m0 < m < m1:
                        sheet(m - 0.03, m + 0.03, z + 0.7, z + storey, -0.265, BAR)
        slab(0, d, z + storey - 0.55, z + storey, -0.35, 0.04, WALL)
    slab(0, d, top, top + crown, -0.35, 0.12, WALL)
    slab(0, d, top + crown, top + crown + 0.12, -0.42, 0.2, CONC)
    if hard:
        for m0, m1 in runs:
            if m1 - m0 > 0.05:
                slab(m0, m1, 0, low, -0.4, 0.1, None, True)
        if door:
            slab(0, d, low, FLOOR, -0.4, 0.1, None, True)
            slab(0, door[0], FLOOR, FLOOR + 3.4, -0.4, 0.1, None, True)
            slab(door[1], d, FLOOR, FLOOR + 3.4, -0.4, 0.1, None, True)
            slab(*door, FLOOR + 3.4, FLOOR * 2, -0.35, 0.0, WALL)
        slab(0, d, FLOOR + 3.4 if door else low, top + crown, -0.4, 0.1, None, True)


def body(a):
    """Walls of the long building, blocks across the courts, courts, hall, passages, garden."""
    h = [(HALL[0] - SOUTH + 6, HALL[1] - SOUTH - 6), (PASS[0] - SOUTH, PASS[1] - SOUTH)]
    facade(a, (SOUTH, -OUT), (506.7, -OUT), holes=h)
    facade(a, (506.7, OUT), (SOUTH, OUT), holes=[(506.7 - m1 - SOUTH, 506.7 - m0 - SOUTH) for m0, m1 in h[::-1]], door=(506.7 - 127.3, 506.7 - 122.1))
    # corners cut towards the ramp towers
    for s in (-1, 1):
        for end, d in ((NORTH, 1), (SOUTH, -1)):
            pts = [(506.7, 40.6), (506.5, 34.5), (512.6, 28.2), (512.8, 23.0)] if d > 0 else [(12.0, 40.6), (12.0, 23.0)]
            for p, q in zip(pts, pts[1:]):
                p, q = (p[0], p[1] * s), (q[0], q[1] * s)
                corner_wall(a, p, q)
    for k, (c0, c1) in enumerate(COURTS):
        garden = (c0, c1) == GARDEN
        g = [(PASS[0] - c0, PASS[1] - c0)] if garden else []
        facade(a, (c1, -IN), (c0, -IN), holes=[(c1 - PASS[1], c1 - PASS[0])] if garden else [], crown=0.0)
        facade(a, (c0, IN), (c1, IN), holes=g, crown=0.0)
        facade(a, (c1, IN), (c1, -IN), holes=[(14.4, 17.6)] if garden else [], crown=0.0)
        facade(a, (c0, -IN), (c0, IN), crown=0.0)
        if not garden:
            glass_roof(a, c0, c1)
    a.block(X(GARDEN[0]), X(GARDEN[1]), -IN, IN, -0.3, P, GRASS)
    lo, hi = GARDEN
    for s0, s1, y0, y1 in ((PASS[0] - 0.5, PASS[1] + 0.5, -IN, IN), (PASS[1], hi, -1.6, 1.6), (lo + 5, PASS[0], -1.2, 1.2)):
        a.block(X(s0), X(s1), y0, y1, P, P + 0.03, 'M_Gravel_Park', True)
    for s0 in range(286, 356, 10):
        for y in (-3.0, 3.0):
            if not PASS[0] - 3 < s0 < PASS[1] + 3:
                a.bench(X(s0), X(s0 + 2), y - 0.25, y + 0.25, P)
    # passages through both wings
    for sgn in (-1, 1):
        y0, y1 = sorted((sgn * IN, sgn * OUT))
        a.block(X(PASS[0]), X(PASS[1]), min(y0, sgn * 41.05), max(y1, sgn * 41.05), -0.3, P + 0.02, DECK)
        a.block(X(PASS[0]), X(PASS[1]), y0, y1, 4.6, 4.8, PLASTER)
        for s, t in ((PASS[0] - 0.2, PASS[0]), (PASS[1], PASS[1] + 0.2)):
            a.block(X(s), X(t), y0 + 0.4, y1 - 0.4, 0, 4.6, WALL)
        for y in (y0 + 6, y1 - 6):
            a.lamp(X(318), y, 4.5, 26, 11)
    hall(a)
    lift_stair(a)


def corner_wall(a, p, q):
    """A plain piece of wall at any angle, windows painted as strips."""
    v = Vector((q[0] - p[0], q[1] - p[1], 0))
    n = Vector((v.y, -v.x, 0)).normalized()
    mid = Vector(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0))
    if (mid - Vector((280, 0, 0))).dot(n) < 0:
        n = -n
    b, c = Vector((X(p[0]), p[1], 0)), Vector((X(q[0]), q[1], 0))
    if v.cross(Vector((0, 0, 1))).dot(n) < 0:
        b, c = c, b
    up = Vector((0, 0, 1))
    a.quad([tuple(b), tuple(c), tuple(c + up * (TOP + 0.9)), tuple(b + up * (TOP + 0.9))], WALL, both=True)
    long = (c - b).length
    for f in range(5):
        z = f * FLOOR
        m0, m1 = b + (c - b) * min(0.45, 0.8 / long), c - (c - b) * min(0.45, 0.8 / long)
        o = n * 0.03
        a.quad([tuple(m0 + o + up * (z + 1)), tuple(m1 + o + up * (z + 1)), tuple(m1 + o + up * (z + 5.1)), tuple(m0 + o + up * (z + 5.1))], DARK)
        for h in (2.0, 3.0, 4.0):
            a.quad([tuple(m0 + o * 2 + up * (z + h)), tuple(m1 + o * 2 + up * (z + h)), tuple(m1 + o * 2 + up * (z + h + 0.06)), tuple(m0 + o * 2 + up * (z + h + 0.06))], BAR)
    a.collide_hull([tuple(e + k + up * z) for e in (b, c) for k in (Vector(), -n * 0.3) for z in (0, TOP + 0.9)])


def glass_roof(a, c0, c1):
    """Glass between the two wings, over the third floor, closed to the public."""
    z = 4 * FLOOR - 0.6
    ridge = z + 1.6
    for y0, y1, z0, z1 in ((-IN, 0, z, ridge), (0, IN, ridge, z)):
        a.face([(X(c0), y0, z0), (X(c1), y0, z0), (X(c1), y1, z1), (X(c0), y1, z1)], DARK)
        a.collide_hull([(X(s), y, w + k) for s in (c0, c1) for y, w in ((y0, z0), (y1, z1)) for k in (0, -0.2)])
    n = round((c1 - c0) / 3)
    for k in range(n + 1):
        s = X(c0 + (c1 - c0) * k / n)
        for y, w in ((-IN, z), (IN, z)):
            a.tube([(s, y, w + 0.06), (s, 0, ridge + 0.06)], 0.07, PLASTER, seg=4)
    for y in (-10.7, -5.35, 0, 5.35, 10.7):
        w = ridge - 1.6 * abs(y) / IN + 0.06
        a.tube([(X(c0), y, w), (X(c1), y, w)], 0.05, PLASTER, seg=4)


def hall(a):
    """Ground floor across both wings and the block between two courts: 54 m along the building, 81 m across, on the columns of the factory."""
    s0, s1 = HALL
    c0, c1 = COURTS[0][1], COURTS[1][0]
    high = FLOOR - 0.35
    zones = [(s0, s1, -41.05, -IN), (c0, s1, -IN, IN), (s0, s1, IN, 41.05)]
    for x0, x1, y0, y1 in zones:
        a.block(X(x0), X(x1), y0, y1, -0.3, P + 0.02, 'M_Floor_Resin')
    a.block(X(s0), X(s1), -OUT, -IN, high, FLOOR, PLASTER)
    a.block(X(c0), X(s1), -IN, IN, high, FLOOR, PLASTER)
    # west wing: open well over the stairs, first floor at the footbridge
    well = (112.0, 122.0, 20.0, 34.6)
    a.block(X(s0), X(well[0]), IN, OUT, high, FLOOR, PLASTER)
    a.block(X(well[1]), X(s1), IN, OUT, high, FLOOR, PLASTER)
    a.block(X(well[0]), X(well[1]), IN, well[2], high, FLOOR, PLASTER)
    a.block(X(well[0]), X(well[1]), well[3], OUT, high, FLOOR, PLASTER)
    # the upper landing: a room from the footbridge to the stairs
    r0, r1 = 109.0, 133.0
    a.block(X(r0), X(r1), IN + 0.5, OUT - 0.4, 2 * FLOOR - 0.35, 2 * FLOOR - 0.1, PLASTER)
    for s in (r0, r1):
        a.block(X(s) - 0.15, X(s) + 0.15, IN, OUT - 0.4, FLOOR, 2 * FLOOR - 0.35, PLASTER)
    a.block(X(r0), X(r1), IN, IN + 0.3, FLOOR, 2 * FLOOR - 0.35, PLASTER)
    a.rail((X(well[0]), well[2]), (X(well[0]), well[3]), FLOOR)
    a.rail((X(well[1]), well[2]), (X(well[1]), well[3]), FLOOR)
    a.rail((X(well[0]), well[2]), (X(well[1]), well[2]), FLOOR)
    a.rail((X(well[0]), well[3]), (X(116.8), well[3]), FLOOR)
    a.rail((X(119.6), well[3]), (X(well[1]), well[3]), FLOOR)
    # stairs: 17 + 17 steps with a landing
    x0, x1 = X(116.9), X(119.5)
    mid = FLOOR / 2 + P / 2
    a.flight(x0, x1, 23.6, 28.4, P + 0.02, mid, 17, 'y', DECK)
    a.block(x0, x1, 28.4, 29.8, mid - 0.25, mid, DECK)
    a.flight(x0, x1, 29.8, well[3], mid, FLOOR, 17, 'y', DECK)
    for x in (x0, x1):
        for (y0, z0), (y1, z1) in (((23.6, P), (28.4, mid)), ((28.4, mid), (29.8, mid)), ((29.8, mid), (34.6, FLOOR))):
            a.tube([(x, y0, z0 + 1.0), (x, y1, z1 + 1.0)], 0.03, STEEL, seg=6)
            a.quad([(x, y0, z0 + 0.1), (x, y1, z1 + 0.1), (x, y1, z1 + 0.95), (x, y0, z0 + 0.95)], 'M_Polycarbonate', both=True)
            a.collide_hull([(x + k, y, z + w) for k in (-0.04, 0.04) for y, z in ((y0, z0), (y1, z1)) for w in (0, 1.0)])
    # closing walls
    for s in (s0, s1):
        for y0, y1 in ((-OUT + 0.4, -IN), (IN, OUT - 0.4)):
            a.block(X(s) - 0.15, X(s) + 0.15, y0, y1, 0, high, PLASTER)
    a.block(X(c1) - 6.15, X(c1) - 5.85, -IN, IN, 0, high, PLASTER)
    a.block(X(c0) - 0.1, X(c0) + 0.2, -IN, IN, 0, high, PLASTER)
    for y in (-IN, IN):                       # the wing goes further south than the block: its wall to the court
        a.block(X(s0), X(c0), y - 0.15, y + 0.15, 0, high, PLASTER)
    # columns of the factory
    for i in range(1, 9):
        s = s0 + 6 * i
        for y in (-34.6, -28.6, -22.4, -16.2, -10, -4, 4, 10, 16.2, 22.4, 28.6, 34.6):
            if abs(y) < IN and not c0 + 2 < s < c1 - 7 or (well[0] - 0.5 < s < well[1] + 0.5 and 19 < y < 35.2):
                continue
            a.box((0.6, 0.6, high), (X(s), y, high / 2), WALL)
            a.box((1.0, 1.0, 0.35), (X(s), y, high - 0.18), WALL)
            a.collide((0.6, 0.6, high), (X(s), y, high / 2))
    # closed stalls along the end walls, without names; colours only
    for y0, y1 in ((-38, -30), (-29, -20), (20, 29), (30, 38)):
        for s, d in ((s0 + 0.2, 1), (s1 - 0.2, -1)):
            front = X(s) + d * 1.6
            a.block(min(X(s), front), max(X(s), front), y0, y1, P, 3.6, WHITE)
            a.block(min(front, front + d * 0.04), max(front, front + d * 0.04), y0 + 0.4, y1 - 0.4, 0.3, 2.9, DARK, False)
            a.block(min(front, front + d * 0.12), max(front, front + d * 0.12), y0, y1, 3.0, 3.5, ('M_Paint_Teal', 'M_Paint_Red', 'M_Paint_Blue', 'M_Paint_Green')[int(abs(y0 + s)) % 4], False)
    for y in (-26, -8, 8, 40.6 - 30):
        a.bench(X(140.2), X(142.2), y - 0.25, y + 0.25, P + 0.02)
    for s in (105, 123, 141):
        for y in (-34, -22, 25, 37.4):
            if not (well[0] < s < well[1]):
                a.lamp(X(s), y, high - 0.1, 24, 12)
    for s in (123, 138):
        for y in (-11, 0, 11):
            a.lamp(X(s), y, high - 0.1, 24, 12)
    a.lamp(X(121), 37.5, 2 * FLOOR - 0.6, 24, 12)
    a.lamp(X(121), 19, 2 * FLOOR - 0.6, 24, 12)


def lift_stair(a):
    """The stair of the gallery, from the garden to the roof (28.45 m) and on to the gallery box (37.35 m): 6.5 storeys in 13 flights."""
    s0, s1, y0, y1 = STAIR
    c1 = GARDEN[1]
    # corridor from the garden's door
    a.block(X(c1), X(s1 + 0.2), y0 - 0.2, y1 + 0.2, -0.3, P + 0.02, DECK)
    for y in (y0 - 0.2, y1):
        a.block(X(c1), X(s0), y, y + 0.2, 0, 3.4, PLASTER)
    a.block(X(c1), X(s0), y0, y1, 3.4, 3.6, PLASTER)
    a.lamp(X(364.5), 0, 3.3, 18, 9)
    halves = 13
    top = 37.35
    levels = [P + (TOP - P) * k / 10 for k in range(11)] + [TOP + (top - TOP) * k / 3 for k in (1, 2, 3)]
    run0, run1 = s0 + 1.55, s1 - 1.55
    # the tenth half flight ends at the roof
    for k in range(halves):
        z0, z1 = levels[k], levels[k + 1]
        up = k % 2 == 0
        w0, w1 = (y0 + 0.05, -0.06) if up else (0.06, y1 - 0.05)
        p, q = (run0, run1) if up else (run1, run0)
        a.flight(X(p), X(q), w0, w1, z0, z1, 17, 'x', DECK)
        e0, e1 = (run1, s1) if up else (s0, run0)
        a.block(X(e0), X(e1), y0, y1, z1 - 0.22, z1, DECK)
        a.quad([(X(p), 0, z0 + 0.05), (X(q), 0, z1 + 0.05), (X(q), 0, z1 + 1.0), (X(p), 0, z0 + 1.0)], 'M_Polycarbonate', both=True)
        a.tube([(X(p), 0, z0 + 1.0), (X(q), 0, z1 + 1.0)], 0.03, STEEL, seg=6)
        a.collide_hull([(X(s), y, z + w) for s, z in ((p, z0), (q, z1)) for y in (-0.03, 0.03) for w in (0, 1.0)])
        if k % 2 == 1:
            a.lamp(X(s0 + 0.5), 0, z1 + 2.4, 15, 8)
    # the level of the landing nearest the roof
    for y in (y0 - 0.2, y1):
        a.block(X(s0 - 0.2), X(s1 + 0.2), y, y + 0.2, 0, TOP - 0.36, PLASTER)
    a.block(X(s1), X(s1 + 0.2), y0, y1, 0, TOP - 0.36, PLASTER)
    a.block(X(s0 - 0.2), X(s0), y0, y1, 3.4, TOP - 0.36, PLASTER)


def height(s):
    """How much of the bank is there, 0 to 1, along a straight."""
    d = S0 - s if s < S0 else s - S1 if s > S1 else 0
    if d:
        return 1.0
    t = 1 - min(s - S0, S1 - s) / FADE
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def bank(r, k):
    return TOP + BANK * k * ((r - R0) / (R1 - R0)) ** 2


RINGS = [20, 24.5, 28.5, 32.5, 36]


def track(a):
    """The lap as sections across it: along the west straight to the north, round, back on the east one, round."""
    sections = []                             # (point on the inner edge, unit vector outwards, how banked)
    straight = [S0 + FADE * k / 7 for k in range(8)] + [170, 210, 250, 290, 330, 370, *EXITS[0], *EXITS[1]] + [S1 - FADE + FADE * k / 7 for k in range(8)]
    straight = sorted(set(straight))
    n = 36
    for s in straight:
        sections.append(((s, 0), (0, 1), height(s)))
    for k in range(1, n):
        t = math.pi / 2 - math.pi * k / n
        sections.append(((S1, 0), (math.cos(t), math.sin(t)), 1.0))
    for s in straight[::-1]:
        sections.append(((s, 0), (0, -1), height(s)))
    for k in range(1, n):
        t = -math.pi / 2 - math.pi * k / n
        sections.append(((S0, 0), (math.cos(t), math.sin(t)), 1.0))
    sections.append(sections[0])

    def pt(sec, r, z=None):
        (s, y), (u, v), k = sec
        return X(s + u * r), y + v * r, bank(r, k) if z is None else z
    a.box((0.6, 11.6, 0.012), (X(300), 30.0, TOP + 0.008), 'M_Road_Paint_White')  # start of the timed lap (Player/RoofTrack)
    fine = [20 + 16 * i / 12 for i in range(13)]
    for p, q in zip(sections, sections[1:]):
        a.grid([[pt(p, r) for r in fine], [pt(q, r) for r in fine]], ROAD, smooth=False, flip=True)
        flat = p[2] == 0 and q[2] == 0
        rings = [20, 36] if flat else RINGS
        for r0, r1 in zip(rings, rings[1:]):
            c = [pt(p, r0), pt(p, r1), pt(q, r1), pt(q, r0)]
            twisted = p[2] != q[2]
            for tri in ((c[:3], [c[0], c[2], c[3]]) if twisted else (c,)):
                a.collide_hull([(x, y, z - w) for x, y, z in tri for w in (0, 0.35)])
        # walls: outside as high as the bank and 1.1 m more, inside 0.9 m
        (s, y), (u, v), _k = p
        straight_ = p[0] != q[0]
        mid = (p[0][0] + q[0][0]) / 2
        gap = straight_ and any(e0 < mid < e1 for e0, e1 in EXITS)
        lines = []
        if not gap:
            lines.append((R1, 0.3, TOP - 0.1, 1.1))
        if p[2] > 0 or q[2] > 0:
            lines.append((R0 - 0.3, 0.3, TOP - 0.1, 0.9))
        for r, t, foot, high in lines:
            ps = [[pt(e, r + d, foot) for d in (0, t)] + [pt(e, r + d, bank(min(max(r, R0), R1), e[2]) + high) for d in (t, 0)] for e in (p, q)]
            a.loft(ps, WALL)
            a.collide_hull([v for ring in ps for v in ring])


def ray(c, t, poly):
    """Distance from c to an open polyline in direction t."""
    best = None
    d = (math.cos(t), math.sin(t))
    for p, q in zip(poly, poly[1:]):
        e = (q[0] - p[0], q[1] - p[1])
        det = d[0] * -e[1] + d[1] * e[0]
        if abs(det) < 1e-9:
            continue
        w = (p[0] - c[0], p[1] - c[1])
        r, u = (w[0] * -e[1] + w[1] * e[0]) / det, (d[0] * w[1] - d[1] * w[0]) / det
        if -1e-6 <= u <= 1 + 1e-6 and r > 0 and (best is None or r < best):
            best = r
    return best


def roof(a):
    """Level parts of the roof, pavilion, gallery box with its canopy, dome, helipad, islands."""
    z0 = TOP - 0.35

    def slab(s0, s1, y0, y1, mat=DECK, z=TOP):
        a.block(X(s0), X(s1), y0, y1, z - 0.35, z, mat)
    for s in (-1, 1):
        for y0, y1 in ((IN, R0), (R1, OUT)):
            y0, y1 = sorted((y0 * s, y1 * s))
            slab(S0, S1, y0, y1)
    for (_a, c0), (c1, _b) in zip(COURTS, COURTS[1:]):  # over the blocks across
        if c0 < STAIR[0] < c1:
            continue
        slab(c0, c1, -IN, IN, 'M_Roof_Flat')
    s0, s1, y0, y1 = STAIR
    slab(359.4, s0, -IN, IN, DECK)
    slab(s1, 412, -IN, IN, DECK)
    slab(s0, s1, -IN, y0, DECK)
    slab(s0, s1, y1, IN, DECK)
    # half discs inside the curves
    for c, d in ((S1, 1), (S0, -1)):
        n = 12
        pts = [(X(c + d * R0 * math.cos(t)), R0 * math.sin(t)) for t in [-math.pi / 2 + math.pi * k / n for k in range(n + 1)]]
        a.face([(x, y, TOP) for x, y in pts], 'M_Roof_Flat')
        a.collide_hull([(x, y, z) for x, y in pts for z in (TOP, z0)])
    # corners outside the curves
    north = [(S1, OUT), (506.7, OUT), (506.5, 34.5), (512.6, 28.2), (512.8, 21.0), (512.8, -21.0), (512.6, -28.2), (506.5, -34.5), (506.7, -OUT), (S1, -OUT)]
    south = [(S0, OUT), (SOUTH, OUT), (SOUTH - 0.2, -OUT), (S0, -OUT)]
    for c, d, poly in ((S1, 1, north), (S0, -1, south)):
        angles = sorted({math.pi * k / 24 for k in range(25)} | {math.atan2(p[1], (p[0] - c) * d) + math.pi / 2 for p in poly})
        prev = None
        for t in angles:
            t -= math.pi / 2
            u = (math.cos(t) * d, math.sin(t))
            far = ray((c, 0), math.atan2(u[1], u[0]), poly)
            if far is None:
                continue
            here = [(X(c + u[0] * r), u[1] * r) for r in (R1, max(far, R1 + 0.02))]
            if prev and math.dist(prev[0], here[0]) > 0.02:
                ring = [prev[0], prev[1], here[1], here[0]]
                a.face([(x, y, TOP) for x, y in ring], DECK)
                a.collide_hull([(x, y, z) for x, y in ring for z in (TOP, z0)])
            prev = here
    # railing round the courts
    for c0, c1 in COURTS:
        for s in (-1, 1):
            a.block(X(max(c0, S0)), X(min(c1, S1)), s * IN - 0.15, s * IN + 0.15, TOP, TOP + 0.75, WALL)
            a.tube([(X(max(c0, S0)), s * IN, TOP + 1.05), (X(min(c1, S1)), s * IN, TOP + 1.05)], 0.035, GREEN, seg=6)
            a.collide((c1 - c0, 0.2, 1.1), (X((c0 + c1) / 2), s * IN, TOP + 0.55))
        for e in (c0, c1):
            a.block(X(e) - 0.15, X(e) + 0.15, -IN, IN, TOP, TOP + 1.0, WALL)
    # block with a storey more between the second court and the garden
    a.block(X(255), X(274), -12, 12, TOP, 33.2, WALL)
    a.block(X(254.6), X(274.4), -12.4, 12.4, 33.2, 33.6, CONC)
    for y in (-12.03, 12.03):
        for s in range(256, 273, 4):
            a.block(X(s), X(s + 3), y - 0.02, y + 0.02, TOP + 1.2, TOP + 3.6, DARK, False)
    # helipad on its ring of columns, and the dome on its stalk
    hx = X(125)
    a.cyl(12.5, 0.5, (hx, 0, 34.0), CONC, seg=48)
    a.cyl(3.4, 0.03, (hx, 0, 34.27), 'M_Road_Paint_White', seg=32)
    a.cyl(3.0, 0.04, (hx, 0, 34.28), CONC, seg=32)
    a.cyl(12.9, 0.12, (hx, 0, 33.8), STEEL, seg=48)
    for k in range(8):
        t = 2 * math.pi * k / 8
        a.cyl(0.18, 34 - TOP, (hx + 9 * math.cos(t), 9 * math.sin(t), (34 + TOP) / 2), STEEL, seg=10)
        a.collide((0.4, 0.4, 5.2), (hx + 9 * math.cos(t), 9 * math.sin(t), TOP + 2.6))
    for t in range(12):
        t = math.pi * t / 6
        p, q = (math.cos(t) * 12.5, math.sin(t) * 12.5), (math.cos(t + math.pi / 6) * 12.5, math.sin(t + math.pi / 6) * 12.5)
        a.collide_hull([(hx + x, y, z) for x, y in ((0, 0), p, q) for z in (33.75, 34.25)])
    bx, rb, zb = X(153.0), 7.0, 38.0
    prof = [(rb * math.cos(math.radians(d)), zb + rb * math.sin(math.radians(d))) for d in range(-10, 91, 10)]
    a.lathe([(max(r, 0.02), z) for r, z in prof], (bx, 0, 0), DARK, seg=36)
    a.lathe([(0.9, 33.2), (3.0, 34.4), (6.2, 36.2), (6.95, 36.8)], (bx, 0, 0), STEEL, seg=36)
    a.cyl(0.9, 5.0, (bx, 0, TOP + 2.4), CONC, seg=20)
    for k in range(18):
        t = 2 * math.pi * k / 18
        a.tube([(bx + (r + 0.05) * math.cos(t), (r + 0.05) * math.sin(t), z) for r, z in prof], 0.045, BAR, seg=4)
    for d in (0, 20, 40, 60):
        r, z = (rb + 0.05) * math.cos(math.radians(d)), zb + rb * math.sin(math.radians(d))
        a.tube([(bx + r * math.cos(t), r * math.sin(t), z) for t in [2 * math.pi * k / 36 for k in range(36)]], 0.045, BAR, seg=4, closed=True)
    a.collide((2, 2, 5), (bx, 0, TOP + 2.5))
    a.collide((11, 11, 9), (bx, 0, 38.5))
    gallery(a)
    islands(a)


def gallery(a):
    """Pavilion on the roof, box of the gallery above it, canopy."""
    s0, s1, y0, y1 = STAIR
    roofed = 33.55
    n0, n1, w = 367.5, 397.0, 6.5
    # pavilion: door to the south (track side of the garden) and to both straights
    a.block(X(n0), X(n1), -w, w, TOP, TOP + 0.02, 'M_Floor_Beech', False)
    for y in (-w, w):
        a.wall((X(n0), y), (X(n1), y), TOP, roofed - 0.4, PLASTER, holes=[(1.0, 9.0, TOP + 0.4, TOP + 3.6, 'dark'), (14.0, 16.4, TOP, TOP + 2.6, 'open'), (18.5, 28.0, TOP + 0.4, TOP + 3.6, 'dark')])
    for s in (n0, n1):
        a.wall((X(s), -w), (X(s), w), TOP, roofed - 0.4, PLASTER, holes=[(2, 11, TOP + 0.4, TOP + 3.6, 'dark')])
    for b in ((n0, s0, -w, w), (s1, n1, -w, w), (s0, s1, -w, y0), (s0, s1, y1, w)):
        a.block(X(b[0]), X(b[1]), b[2], b[3], roofed - 0.4, roofed, CONC)
    # shaft above the roof: open to the pavilion on its south landing
    a.lamps += [(X(388), 0, roofed - 0.6, 24, 12), (X(369.0), 4, roofed - 0.6, 18, 9)]
    g0, g1, gw, gz, gt = 366.0, 403.0, 6.2, 37.35, 42.6
    for y in (y0 - 0.2, y1):
        a.block(X(s0 - 0.2), X(s1 + 0.2), y, y + 0.2, TOP, gz - 0.3, PLASTER)
    a.block(X(s1), X(s1 + 0.2), y0, y1, TOP, gz - 0.3, PLASTER)
    a.block(X(s0 - 0.2), X(s0), y0, y1, TOP + 2.7, gz - 0.3, PLASTER)
    # box
    for b in ((g0, s0, -gw, gw), (s1, g1, -gw, gw), (s0, s1, -gw, y0), (s0, s1, y1, gw)):
        a.block(X(b[0]), X(b[1]), b[2], b[3], gz - 0.3, gz, 'M_Floor_Beech')
    for p, q in (((g0, -gw), (g1, -gw)), ((g0, gw), (g1, gw)), ((g0, -gw), (g0, gw)), ((g1, -gw), (g1, gw))):
        a.wall((X(p[0]), p[1]), (X(q[0]), q[1]), gz - 0.3, gt, PLASTER)
    a.block(X(g0), X(g1), -gw, gw, gt, gt + 0.3, PLASTER)
    for s in (384.5, 393.5):
        a.block(X(s) - 0.12, X(s) + 0.12, -3.6, 3.6, gz, gz + 3.6, PLASTER)
    for s in range(381, 402, 4):              # empty frames
        for y, d in ((-gw + 0.17, 1), (gw - 0.17, -1)):
            wide = 1.0 + 0.3 * (s % 3)
            a.block(X(s), X(s + wide), y, y + 0.05 * d, gz + 1.1, gz + 2.1, 'M_Metal_Bronze', False)
            a.block(X(s + 0.07), X(s + wide - 0.07), y, y + 0.06 * d, gz + 1.17, gz + 2.03, 'M_Cloth_Beige', False)
    for s in range(368, 402, 6):
        a.lamps.append((X(s), 3 if s % 12 else -3, gt - 0.4, 22, 11))
        a.box((3.0, 1.2, 0.04), (X(s), 0, gt - 0.05), LAMP)
    a.rail((X(s0), y1), (X(s1), y1), gz)
    a.rail((X(s0), y0), (X(s1), y0), gz)
    a.rail((X(s0), y0), (X(s0), y1), gz)
    # hull under the box
    lo = 34.6
    for y0_, y1_ in ((-gw, gw),):
        corners = [(g0, y0_, gz - 0.3), (g1, y0_, gz - 0.3), (g1, y1_, gz - 0.3), (g0, y1_, gz - 0.3)]
        low = [(380.0, y0_ * 0.45, lo), (396.0, y0_ * 0.45, lo), (396.0, y1_ * 0.45, lo), (380.0, y1_ * 0.45, lo)]
        for i in range(4):
            c = [corners[i], corners[(i + 1) % 4], low[(i + 1) % 4], low[i]]
            if i != 3:
                a.quad([(X(x), y, z) for x, y, z in c][::-1], STEEL, both=True)
        a.quad([(X(x), y, z) for x, y, z in low][::-1], STEEL)
    # canopy: sheets of glass on steel, a metre above
    c0, c1, cw, cz = 357.5, 409.5, 9.6, 44.0
    a.block(X(c0), X(c1), -cw, cw, cz, cz + 0.05, 'M_Polycarbonate', False)
    for k in range(27):
        s = X(c0 + 2 * k)
        a.box((0.08, 2 * cw + 0.6, 0.22), (s, 0, cz - 0.12), PLASTER)
    for y in (-9.4, -6, -3, 0, 3, 6, 9.4):
        a.box((c1 - c0, 0.1, 0.16), (X((c0 + c1) / 2), y, cz - 0.3), PLASTER)
    for s in range(368, 402, 6):
        for y in (-5.5, 5.5):
            a.cyl(0.08, cz - gt - 0.3, (X(s), y, (cz + gt) / 2), STEEL, seg=8)
    a.collide((c1 - c0, 2 * cw, 0.3), (X((c0 + c1) / 2), 0, cz - 0.1))


ISLANDS = [(100 + 23.0 * k, 100 + 23.0 * k + 18.5, s) for k in range(14) for s in (-1, 1)]


def islands(a):
    """28 beds along the inner side of the straights; the plants are in art/placements.json."""
    for s0, s1, s in ISLANDS:
        y0, y1 = sorted((s * 17.6, s * 23.6))
        a.block(X(s0), X(s1), y0, y1, TOP, TOP + 0.42, CONC)
        a.block(X(s0 + 0.18), X(s1 - 0.18), y0 + 0.18, y1 - 0.18, TOP + 0.42, TOP + 0.5, GRASS, False)
        a.box((s1 - s0 - 3, 0.5, 0.08), (X((s0 + s1) / 2), s * 23.95, TOP + 0.48), TIMBER)
    for s in range(60, 470, 41):
        for y in (-1, 1):
            a.cyl(0.05, 4.2, (X(s + 0.0), y * 39.6, TOP + 2.1), STEEL, seg=8)
            a.box((0.7, 0.25, 0.08), (X(s), y * 39.3, TOP + 4.2), LAMP)
            a.lamps.append((X(s), y * 38.8, TOP + 4.0, 40, 18))


def plants():
    """Bushes and small trees of the islands and the garden: [model, s, y, height, scale, degrees]."""
    import random
    rnd = random.Random(500)
    out = []
    for i, (s0, s1, s) in enumerate(ISLANDS):
        for k in range(4):
            m = s0 + 2.6 + k * 4.4
            out.append((('SM_Hedge_Park', 'SM_Reeds')[(i + k) % 2], m, s * (19.2 + 2.4 * (k % 2)), TOP + 0.45, round(rnd.uniform(0.6, 0.95), 2), rnd.randrange(360)))
        out.append(('SM_Tree_Acer_Japan_A' if i % 3 else 'SM_Tree_Prunus_A', s0 + 9.2, s * 20.6, TOP + 0.45, round(rnd.uniform(0.45, 0.65), 2), rnd.randrange(360)))
    lo, hi = GARDEN
    for k in range(9):
        for y in (-10.5, 10.5):
            s = lo + 5 + 9 * k
            if abs(s - 318) > 5.5:
                out.append((('SM_Tree_Tilia_A', 'SM_Tree_Fagus_A', 'SM_Tree_Acer_Japan_A')[(k + (y > 0)) % 3], s, y + rnd.uniform(-1, 1), P, round(rnd.uniform(0.6, 0.9), 2), rnd.randrange(360)))
    return out


def lane(m):
    """Point m metres along the oval's middle line and the unit vector outwards; from the middle of the outer straight towards the west, then round.
    u: away from the building's middle, y: west."""
    r = (LANE0 + LANE1) / 2
    cap = math.pi * r
    m %= 2 * cap + 4 * STRAIGHT
    if m < STRAIGHT:
        return (r, m), (1, 0)
    m -= STRAIGHT
    if m < cap:
        t = m / r
        return (r * math.cos(t), STRAIGHT + r * math.sin(t)), (math.cos(t), math.sin(t))
    m -= cap
    if m < 2 * STRAIGHT:
        return (-r, STRAIGHT - m), (-1, 0)
    m -= 2 * STRAIGHT
    if m < cap:
        t = math.pi + m / r
        return (r * math.cos(t), -STRAIGHT + r * math.sin(t)), (math.cos(t), math.sin(t))
    return (r, -STRAIGHT + m - cap), (1, 0)


def ramp(a, centre, out):
    """One ramp tower. centre: distance of the oval's centre; out: +1 at the north end, -1 at the south one (mirrored)."""
    r = (LANE0 + LANE1) / 2
    half = (LANE1 - LANE0) / 2
    cap, lap = math.pi * r, 2 * math.pi * r + 4 * STRAIGHT
    marks = {0.0}
    for turn in range(6):
        b = lap * turn
        marks |= {b, b + STRAIGHT, b + STRAIGHT + cap, b + 3 * STRAIGHT + cap, b + 3 * STRAIGHT + 2 * cap}
        marks |= {b + STRAIGHT + cap * k / 12 for k in range(13)} | {b + 3 * STRAIGHT + cap + cap * k / 12 for k in range(13)}
    start = -STRAIGHT                         # the climb begins at the east end of the outer straight
    end = 5 * lap + STRAIGHT + cap / 2        # and ends heading for the track, at the west
    marks = sorted({round(m, 4) for m in marks if m <= end + 1e-6} | {round(end, 4), start})

    def z(m):
        t = (m - start) / (end - start)
        return P + (TOP - P) * t

    def pt(m, d, dz=0.0):
        (u, y), (nu, ny) = lane(m)
        return X(centre + out * (u + nu * d)), y + ny * d, z(m) + dz

    for m, n in zip(marks, marks[1:]):
        p0, p1, q0, q1 = pt(m, -half), pt(m, half), pt(n, -half), pt(n, half)
        a.face([p0, p1, q1, q0], 'M_Concrete_Fair')
        a.face([(x, y, w - 0.35) for x, y, w in (p0, q0, q1, p1)], WALL, (0, 0, -1))
        for tri in ((p0, p1, q1), (p0, q1, q0)):
            a.collide_hull([(x, y, w - k) for x, y, w in tri for k in (0, 0.35)])
        for d0, d1, skip in ((-half - 0.25, -half, False), (half, half + 0.25, m >= end - 4.5)):
            if skip:
                continue
            rows = [[pt(k, d0, -0.55), pt(k, d1, -0.55), pt(k, d1, 0.95), pt(k, d0, 0.95)] for k in (m, n)]
            a.loft(rows, WALL)
            a.collide_hull([v for row in rows for v in row])
    # columns inside the void and round the lane
    for k in range(14):
        m = lap * k / 14 + 2
        for d in (-half - 0.55, half + 0.55):
            (u, y), (nu, ny) = lane(m)
            x, yy = X(centre + out * (u + nu * d)), y + ny * d
            if d > 0 and (yy < -10 and u > 0 or yy > 8 and u < 6):  # the way in and the way out stay clear
                continue
            a.box((0.5, 0.5, TOP), (x, yy, TOP / 2), WALL)
            a.collide((0.5, 0.5, TOP), (x, yy, TOP / 2))
    x0, x1 = sorted((X(centre - out * 16.0), X(centre + out * 16.0)))
    a.block(x0, x1, -23.45, 23.45, -0.3, P, 'M_Concrete_Fair')
    # landing at the top: west corner towards the track
    s0, s1 = sorted((X(centre), X(centre - out * 16.05)))
    y0 = STRAIGHT + LANE0
    a.block(s0, s1, y0, 22.8, TOP - 0.35, TOP, 'M_Concrete_Fair')
    # parapets round what stays open at the top
    for s2, s3, y2, y3 in ((centre - out * 15.9, centre - out * 16.1, -22.8, y0), (centre - out * 1.0, centre - out * 16.1, y0 - 0.2, y0), (centre + out * 0.1, centre - out * 0.1, STRAIGHT + LANE1 + 0.3, 22.8)):
        a.block(X(s2), X(s3), y2, y3, TOP - 0.35, TOP + 1.0, WALL)
    # outer walls: closed towards the street but for the way in

    def wall(p, q, holes=()):
        facade(a, p, q, holes=holes, bay=5.4)
    if out > 0:
        wall((centre - 16.2, -23.0), (centre + 16.2, -23.0), [(16.2 + 7.0, 16.2 + 15.4)])
        wall((centre + 16.2, 23.0), (centre - 16.2, 23.0))
    else:
        wall((centre - 16.2, -23.0), (centre + 16.2, -23.0), [(16.2 - 15.4, 16.2 - 7.0)])
        wall((centre + 16.2, 23.0), (centre - 16.2, 23.0))
        wall((centre - 16.2, 23.0), (centre - 16.2, -23.0))
    for turn in range(5):
        for m in (STRAIGHT + cap / 2, 3 * STRAIGHT + cap * 1.5, 0):
            q = pt(lap * turn + m, half - 0.4, 4.4)
            a.lamps.append((q[0], q[1], q[2], 22, 13))
            a.box((0.5, 0.5, 0.06), (q[0], q[1], q[2] + 0.05), LAMP)
    return [pt(m, 0) for m in marks]


def heads(a):
    """The five-storey head building on via Nizza's square and the tower beside it: closed."""
    for s0, s1, y0, y1, top in ((544.4, 576.0, -70.0, 41.2, TOP), (551.0, 577.6, 52.5, 130.0, TOP)):
        facade(a, (s0, y0), (s1, y0), top=top)
        facade(a, (s1, y0), (s1, y1), top=top)
        facade(a, (s1, y1), (s0, y1), top=top)
        facade(a, (s0, y1), (s0, y0), top=top)
        a.block(X(s0 + 0.3), X(s1 - 0.3), y0 + 0.3, y1 - 0.3, top - 0.3, top, 'M_Roof_Flat')
        a.block(X(s0 + 5), X(s1 - 9), y0 + 8, y1 - 8, top, top + 1.6, STEEL, False)
        a.block(X(s0 + 5.4), X(s1 - 9.4), y0 + 8.4, y1 - 8.4, top + 1.6, top + 1.7, DARK, False)
        # slanted blinds of steel on the side of the square
        for k in range(int((y1 - y0) / 6)):
            y = y0 + 3 + 6 * k
            a.quad([(X(s1 + 0.4), y - 2.6, top + 0.4), (X(s1 + 2.6), y - 2.6, top + 1.2), (X(s1 + 2.6), y + 2.6, top + 1.2), (X(s1 + 0.4), y + 2.6, top + 0.4)], BAR, both=True)


def ways(north, south):
    r, tall = 0.3, 1.85
    s0, s1, y0, y1 = STAIR
    up = [(X(GARDEN[1] - 4), 0), (X(s0 - 1.2), 0), (X(s0 + 0.75), -0.9)]
    for k in range(13):
        y = -0.85 if k % 2 == 0 else 0.85
        up += [(X(s0 + 1.55), y), (X(s1 - 1.55), y), (X(s1 - 0.75), y), (X(s1 - 0.75), -y)] if k % 2 == 0 else [(X(s1 - 1.55), y), (X(s0 + 1.55), y), (X(s0 + 0.75), y), (X(s0 + 0.75), -y)]
    lap = [(X(s), 30.0) for s in (S0 + 0.02, 120, 260, 400, S1)] + [(X(S1 + 30 * math.cos(t)), 30 * math.sin(t)) for t in [math.pi / 2 - math.pi * k / 30 for k in range(1, 30)]] + [
        (X(s), -30.0) for s in (S1, 400, 260, 120, S0)] + [(X(S0 + 30 * math.cos(t)), 30 * math.sin(t)) for t in [-math.pi / 2 - math.pi * k / 30 for k in range(1, 30)]]
    curb = lambda c, d: [(X(c + d * 38.2 * math.cos(t)), 38.2 * math.sin(t)) for t in [math.radians(v) for v in (34, 45, 55, 65, 75, 88)]]  # noqa: E731
    car = (1.15, 1.7)
    entry = {}
    for name, line, c, d, centre in (('north', north, S1, 1, 528.7), ('south', south, S0, -1, -3.7)):
        g = X(centre + d * 11.2)
        merge = [(X(425), 38.2), (X(405), 38.2), (X(399), 31), (X(380), 31)] if d > 0 else [(X(100), 38.2), (X(118), 38.2), (X(128), 32), (X(150), 31)]
        entry['car, %s ramp to the track' % name] = (*car, 0.0, [(g, -30), (g, -8), *[p[:2] for p in line], (X(centre - d * 8), 15.4), (X(centre - d * 14), 17.2), (X(centre - d * 19), 19.0), (X(centre - d * 20.5), 21.5), *curb(c, d), *merge])
    return {
        **entry,
        'lap of the track': (0.85, 1.7, bank(30, 1), lap),
        'street, hall, street': (r, tall, 0.0, [(X(123), -44), (X(123), -38), (X(123), -19.4), (X(129), -19.4), (X(129), 19.4), (X(129), 38), (X(129), 44)]),
        'footbridge, stairs, hall': (r, tall, FLOOR, [(X(124.7), 40.5), (X(124.7), 37.5), (X(118.2), 37), (X(118.2), 34.6), (X(118.2), 23.6), (X(118.2), 19.4), (X(129), 19.2)]),
        'through the garden': (r, tall, 0.0, [(X(318), -44), (X(318), 44)]),
        'garden, stair to the gallery': (r, tall, P, [(X(318), 0), *up[:3], *up[3:-1]]),
    }


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    a, b, c = Place(BODY, 'Landmarks', 200000), Place(TRACK, 'Landmarks', 90000), Place(RAMPS, 'Landmarks', 90000)
    body(a)
    heads(a)
    track(b)
    roof(b)
    north, south = ramp(c, 528.7, 1), ramp(c, -3.7, -1)
    ring = [(-19.6, 23.4), (-19.6, -23.4), (11.7, -23.4), (11.7, -41), (507, -41), (507, -35), (513, -28.5), (513, -23.4), (544.3, -23.4), (544.3, -70.2), (576.2, -70.2), (576.2, 41.4), (544.3, 41.4),
            (544.3, 23.4), (513, 23.4), (513, 28.5), (507, 35), (507, 41), (11.7, 41), (11.7, 23.4)]
    ring = [(X(s), y) for s, y in ring]
    tower = [(X(s), y) for s, y in ((550.8, 52.3), (578, 52.3), (578, 130.4), (550.8, 130.4))]
    parts = (a, b, c)

    def put():
        for p in parts[1:]:
            p.export()
            nt.write_qa('A8_' + p.name[3:], [p])
        place(BODY, FRAME, world, 'Lingotto', [], ring, ring, a.lamps, keep=[((X(540), -30), 6), ((X(-15), -30), 6)])
        place(TRACK, FRAME, world, None, [], None, tower, b.lamps)
        place(RAMPS, FRAME, world, None, [], None, [], c.lamps)
        path = nt.ART / 'placements.json'
        d = json.loads(path.read_text(encoding='utf-8'))
        d['landmarks'][BODY].pop('replacesLandmarks', None)
        d['landmarks'][BODY]['replaces'] = [[round(v, 1) for v in world(X(80), -30)]]
        inst = {}
        for model, s, y, z, k, deg in plants():
            e, n = world(X(s), y)
            inst.setdefault(model, []).append([round(e, 2), round(n, 2), deg, k, round(z, 2)])
        d['props'][BODY]['instances'] = inst
        path.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')
    for p in parts[1:]:
        print('  ', p.name, sum(len(f.verts) - 2 for f in p.bm.faces), 'triangles,', len(p.ucx), 'collision shapes,', len(p.lamps), 'lamps')
    # run() checks one asset; the ways cross three
    check, placed, own = pp.pala.check_routes, a.place, a.lamps
    pp.pala.check_routes = lambda assets: check([*assets, b, c])
    a.place = lambda: (placed(), b.place(), c.place())
    a.lamps = [v for p in parts for v in p.lamps][::3]
    views = {
        'Above': ((-20, 0, 25), (-330, -210, 190), 30),
        'Curve': ((X(500), 0, 32), (X(430), -30, 31.5), 18),
        'Bank': ((X(480), 34, 32), (X(452), -31, 30.4), 20),
        'Track': ((X(300), -30, 29), (X(170), -33, 30.3), 22),
        'Gallery': ((X(384), 0, 37), (X(425), -30, 31), 22),
        'East': ((X(300), -40, 14), (X(180), -120, 6), 24),
        'Ramp': ((X(534), 14, 7), (X(539), -14, 2.6), 16),
        'Hall': ((X(118), 28, 2.6), (X(140), 6, 1.9), 16),
        'Garden': ((X(355), 0, 9), (X(284), 6, 2), 18),
        'Pictures': ((X(400), 0, 38.6), (X(379), -4.5, 39.2), 16),
        'North': ((X(545), 0, 12), (X(640), 60, 30), 28),
        'Exit': ((X(500), 32, 29), (X(520), 14, 31.2), 18),
    }
    outside = [(X(-200), X(800), -160, -41.01), (X(-200), X(800), 41.01, 160), (X(513), X(544), -41, -23.4), (X(-20), X(11.8), -41, -23.4)]
    run(args, a, ways(north, south), outside, views, 'Lingotto', lambda: (setattr(a, 'lamps', own), put()), below=-0.31)


if __name__ == '__main__':
    main()
