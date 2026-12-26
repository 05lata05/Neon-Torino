"""Piscina Stadio Monumentale, corso Galileo Ferraris 294 (A7): the covered pool of 1933, outside and inside.

    blender --background --python art/tools/build_piscina_monumentale.py -- [draft] [none | views...]
    python tools/street_scene.py --layout                                    (afterwards: lamps, no cars in front of the steps)

Real data: outline from OpenStreetMap (way 49054011, metres [east, south] from the export's origin). Sizes and look from
the booklet "Il Civico Stadio Mussolini in Torino" (1933, digitised by the Politecnico di Torino: only looked at, nothing copied):
marble steps to a wide hall with two ticket offices, offices on one side and the bar on the other, 800 seats along the
two long sides above the changing rooms, pool of 18 x 33.33 m, springboards at 1 and 3 m, platforms at 5 and 10 m at the far
end, concrete arches, skylights in the ceiling, curved front with two wings, three narrow round-headed windows in each, the
canopy over the doors, curved glazing beside them, four flagpoles.
Invented details: today's colours and materials (the photographs are black and white and the building was restored in 2006), all heights (read off
the photographs), thickness of the walls, plan of the wings, their stairs and furniture, the passage from the hall to the
poolside, the stairs to the 10 m platform and the gallery joining the two stands behind it, the annexes at the back
(outline real, windows not), lamps, the sign. The arches spring from the outer walls: wider than the 25 m of the booklet.
The water is 1.15 m deep everywhere, so that who falls in can walk out by the steps in the corner.

Frame: x along the front, y inwards (the street is at -y), pivot = middle of the front.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402

import build_pala_inalpi as pala  # noqa: E402
import build_stadio_recinto as recinto  # noqa: E402
import nt_art as nt  # noqa: E402
from build_san_marino_11 import text  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Piscina_Monumentale'
C, FRONT, ALONG = (461.2, 759.75), (0.90002, 0.43585), (0.43585, -0.90002)
F, D, U = 1.2, 0.6, 5.3  # floors: entrance hall, poolside, upper floor (and back row of the stands)
WATER, BED = 0.42, -0.73
WING, TOP, CEIL = 12.4, 13.6, 13.1
X, X0, Y0, Y1 = 19.6, 12.9, 13.0, 56.3  # half width of the pool hall, half width of the middle front, ends of the hall
PX, PY0, PY1 = 9.0, 18.5, 51.83
ROW, RISE, ROWS, SX = 0.95, 0.46, 5, 12.3  # stands: the first step at SX, the walkway behind the last
BACK = SX + ROW * ROWS
END = 53.4  # the stands stop here, the gallery begins
ARCHES = [15.9 + 5.7 * k for k in range(7)]
CURVE = [(12.9, -0.3), (14.0, 0.6), (15.1, 1.2), (16.6, 1.8), (18.0, 1.9), (19.4, 2.0), (20.9, 1.5), (21.9, 1.0), (22.9, 0.0)]
REAR = [(22.9, 10.5), (22.0, 11.6), (21.0, 12.2), (20.1, 12.6), (19.1, 12.8)]
MIDDLE = [(-X0, 3.6), (-6.0, 3.6), (-4.0, 4.1), (-2.2, 4.5), (2.2, 4.5), (4.0, 4.1), (6.0, 3.6), (X0, 3.6)]
BAY = [(4.4, 4.0), (4.5, 2.6), (5.0, 1.7), (6.0, 1.2), (12.9, 1.2)]
OUT, IN, BASE, TRIM = 'M_Plaster_Cream', 'M_Plaster_White', 'M_Luserna_Stone', 'M_Panel_Dark'
MARBLE, STONE, FRAME, STEEL = 'M_Marble_White', 'M_Travertine', 'M_Metal_Black', 'M_Metal_Grey'
CONCRETE, GLASS, LIGHT, WHITE = 'M_Concrete_Stadium', 'M_Glass_Dark', 'M_Light_White', 'M_Paint_White'
WOOD, BLUE, DEEP, ROOF, SKY = 'M_Wood_Bench', 'M_Paint_Blue', 'M_Water_Deep', 'M_Roof_Flat', 'M_Paint_Sky'
LAMPS = []


def world(x, y):
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def local(e, s):
    d = (e - C[0], s - C[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


def lamp(x, y, z, cd, reach):
    LAMPS.append((x, y, z, cd, reach))


def block(a, x0, x1, y0, y1, z0, z1, mat, hard=True):
    size, at = (abs(x1 - x0), y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    if mat:
        a.box(size, at, mat)
    if hard:
        a.collide(size, at)


def plate(a, pts, z0, z1, mat):
    a.prism(pts, z1 - z0, mat, axis='z', at=(0, 0, (z0 + z1) / 2))


def mirror(pts, s):
    return [(x * s, y) for x, y in pts][::s]


class Wall:
    """A straight wall from p to q, the outside on its right; holes: (s0, s1, z0, z1, kind) with kind 'open', 'grid' (steel frames and
    clear glass) or 'dark'; a sixth value gives a round head."""

    def __init__(self, a, p, q, z0, z1, holes=(), t=0.4, mats=(OUT, IN), base=0.0, cap=False, hard=True):
        self.a, self.p, self.t = a, p, t
        self.len = math.dist(p, q)
        self.d = ((q[0] - p[0]) / self.len, (q[1] - p[1]) / self.len)
        self.deg = math.degrees(math.atan2(self.d[1], self.d[0]))
        cuts = sorted({0.0, self.len, *(v for h in holes for v in h[:2])})
        for s0, s1 in zip(cuts, cuts[1:]):
            z = z0
            for h in sorted((h for h in holes if h[0] < s1 - 1e-4 and h[1] > s0 + 1e-4), key=lambda h: h[2]):
                self.panel(s0, s1, z, h[2], mats, base, hard)
                z = h[3]
            self.panel(s0, s1, z, z1, mats, base, hard)
        for h in holes:
            self.fill(*h[:5], hard)
            if len(h) > 5:
                self.head(h[0], h[1], h[3], mats)
        if cap:
            self.box(-0.12, self.len + 0.12, -t / 2 - 0.14, t / 2 + 0.05, z1, z1 + 0.16, TRIM)

    def at(self, s, v, z):
        """v: metres to the left, inwards."""
        return self.p[0] + self.d[0] * s - self.d[1] * v, self.p[1] + self.d[1] * s + self.d[0] * v, z

    def box(self, s0, s1, v0, v1, z0, z1, mat, hard=False):
        size, at = (s1 - s0, v1 - v0, z1 - z0), self.at((s0 + s1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        if mat:
            self.a.box(size, at, mat, rot=(0, 0, self.deg))
        if hard:
            c = [self.at(s, v, z) for s in (s0, s1) for v in (v0, v1) for z in (z0, z1)]
            self.a.collide_hull(c)

    def panel(self, s0, s1, z0, z1, mats, base, hard):
        if z1 - z0 < 0.01:
            return
        self.box(s0, s1, 0, self.t / 2, z0, z1, mats[1])
        low = min(max(z0, base), z1)
        if low > z0:
            self.box(s0, s1, -self.t / 2 - 0.05, 0, z0, low, BASE)
        if z1 > low:
            self.box(s0, s1, -self.t / 2, 0, low, z1, mats[0])
        if hard:
            self.box(s0, s1, -self.t / 2, self.t / 2, z0, z1, None, True)

    def fill(self, s0, s1, z0, z1, kind, hard):
        if kind == 'open':
            return
        if hard:
            self.box(s0, s1, -0.06, 0.06, z0, z1, None, True)
        if kind == 'dark':
            self.box(s0, s1, -0.05, 0.0, z0, z1, GLASS)
        n, m = max(1, round((s1 - s0) / 0.7)), max(1, round((z1 - z0) / 0.62))
        for i in range(n + 1):
            s, w = s0 + (s1 - s0) * i / n, 0.035 if 0 < i < n else 0.06
            self.box(max(s0, s - w / 2), min(s1, s + w / 2), -0.07, 0.03, z0, z1, FRAME)
        for i in range(m + 1):
            z, w = z0 + (z1 - z0) * i / m, 0.03 if 0 < i < m else 0.06
            self.box(s0, s1, -0.06, 0.02, max(z0, z - w / 2), min(z1, z + w / 2), FRAME)

    def face(self, pts, towards, mat):
        """One face that looks at the point `towards`."""
        v = [Vector(p) for p in pts]
        if (v[1] - v[0]).cross(v[2] - v[0]).dot(Vector(towards) - v[0]) < 0:
            v.reverse()
        self.a.quad(v, mat)

    def head(self, s0, s1, z1, mats):
        """Fills the two upper corners of a hole: a round head."""
        r, m, n = (s1 - s0) / 2, (s0 + s1) / 2, 6
        for side in (-1, 1):
            arc = [(m + side * r * math.cos(k / n * math.pi / 2), z1 - r + r * math.sin(k / n * math.pi / 2)) for k in range(n + 1)]
            for p, q in zip(arc, arc[1:]):
                corner = (m + side * r, z1)
                for v, mat in ((-self.t / 2, mats[0]), (self.t / 2, mats[1])):
                    self.face([self.at(s, v, z) for s, z in (corner, p, q)], self.at(m, v * 9, z1), mat)
                self.face([self.at(p[0], -self.t / 2, p[1]), self.at(q[0], -self.t / 2, q[1]), self.at(q[0], self.t / 2, q[1]), self.at(p[0], self.t / 2, p[1])], self.at(m, 0, z1 - r), mats[1])


def walls(a, pts, z0, z1, holes=None, **kw):
    """A wall along a polyline; holes: {index of the stretch: [...]}."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        Wall(a, p, q, z0, z1, (holes or {}).get(i, ()), **kw)


def flight(a, x0, x1, y0, y1, z0, z1, n, axis, mat=MARBLE, solid=True):
    """n steps from z0 to z1; axis 'x' or 'y': climbs from x0 to x1 (or y0 to y1), the other two are the sides."""
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 1) / n
        low = z0 if solid else z - 0.28
        if axis == 'x':
            s0, s1 = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            a.box((abs(s1 - s0), y1 - y0, z - low), ((s0 + s1) / 2, (y0 + y1) / 2, (z + low) / 2), mat)
        else:
            s0, s1 = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
            a.box((x1 - x0, abs(s1 - s0), z - low), ((x0 + x1) / 2, (s0 + s1) / 2, (z + low) / 2), mat)
    drop = z0 - 0.05 if solid else None
    c = []
    for p, z in ((0, z0), (1, z1)):
        for w in (0, 1):
            x = (x0, x1)[p] if axis == 'x' else (x0, x1)[w]
            y = (y0, y1)[w] if axis == 'x' else (y0, y1)[p]
            c += [(x, y, z), (x, y, drop if solid else z - 0.3)]
    a.collide_hull(c)


# ---- outside and the front rooms ----
def front(a):
    plate(a, [(-23.5, -7.0), (23.5, -7.0), (23.5, 0.6), (-23.5, 0.6)], -0.1, 0.09, STONE)
    a.collide((47.0, 7.6, 0.19), (0, -3.2, -0.005))
    for y1, y2, z0, z1 in [(-2.6 + 0.325 * k, 0.0, 0.09 + (F - 0.09) * k / 8, 0.09 + (F - 0.09) * (k + 1) / 8) for k in range(8)]:
        a.box((13.0, y2 - y1, z1 - z0), (0, (y1 + y2) / 2, (z0 + z1) / 2), MARBLE)
    a.collide_hull([(x, y, z) for x in (-6.5, 6.5) for y, z in ((-2.6, 0.0), (-2.6, 0.1), (0.0, 0.0), (0.0, F))])
    block(a, -6.5, 6.5, 0.0, 1.0, 0, F, MARBLE)
    for s in (-1, 1):
        block(a, s * 6.5, s * 7.0, -2.6, 1.0, 0, F + 0.15, BASE)
        for x in (-2.4, 2.4):
            pala.rail(a, (x, -2.5), (x, -2.45), 0.1, 0.9, False) if s > 0 else None
        for x in (8.6, 12.9, 17.2, 21.5):
            a.cyl(0.17, 0.75, (s * x, -5.6, 0.46), WHITE, seg=14)
            a.cyl(0.17, 0.12, (s * x, -5.6, 0.89), WHITE, seg=14, r2=0.06)
            a.collide((0.3, 0.3, 0.9), (s * x, -5.6, 0.5))
    # entrance hall: floor, front wall with the doors, curved glazing
    plate(a, [(-X0, 1.2), (-6.0, 1.2), (-5.0, 1.7), (-4.5, 2.6), (-4.4, 1.0), (4.4, 1.0), (4.5, 2.6), (5.0, 1.7), (6.0, 1.2), (X0, 1.2), (X0, Y0), (-X0, Y0)], F - 0.3, F, MARBLE)
    a.collide((2 * X0, Y0 - 1.0, F), (0, (Y0 + 1.0) / 2, F / 2))
    for s in (-1, 1):
        pts = mirror(BAY, s)
        holes = {}
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            n = math.dist(p, q)
            holes[i] = [(0.04, n - 0.04, 2.0, 4.3, 'grid')]
        walls(a, pts, 0, 4.7, holes, base=1.7, t=0.3)
    Wall(a, (-4.4, 4.0), (4.4, 4.0), F, 4.7, [(0.5, 2.9, F, 3.9, 'open'), (3.2, 5.6, F, 3.9, 'open'), (5.9, 8.3, F, 3.9, 'open')])
    for x in (-3.9, -1.5, -1.2, 1.2, 1.5, 3.9):  # the doors stand open, against the wall
        a.box((0.05, 1.1, 2.6), (x, 4.75, F + 1.3), FRAME)
        a.box((0.055, 0.9, 2.2), (x, 4.75, F + 1.35), GLASS)
    # canopy with its lettering, upper front, roof
    edge = [(-X0, -0.6), (-7.0, -0.6), (-5.0, -1.4), (5.0, -1.4), (7.0, -0.6), (X0, -0.6)]
    plate(a, [*edge, *reversed(MIDDLE)], 4.7, 5.0, OUT)
    plate(a, [(x, y - 0.08) for x, y in edge] + [(x, y + 0.05) for x, y in reversed(edge)], 4.98, 5.1, TRIM)
    a.collide((2 * X0, 5.6, 0.3), (0, 1.4, 4.85))
    text(a, 'PISCINA STADIO MONUMENTALE', 0.27, (0, -1.44, 4.76), (0, -1, 0), TRIM)
    for x in (-9.6, -3.2, 3.2, 9.6):
        a.cyl(0.22, 0.05, (x, 0.4, 4.68), LIGHT, seg=16)
        lamp(x, 0.4, 4.5, 60, 13)
    holes = {0: [(3.2, 5.4, U + 0.7, 10.6, 'grid', 1)], 3: [(0.2, 4.2, U + 0.5, 10.2, 'grid')], 6: [(1.5, 3.7, U + 0.7, 10.6, 'grid', 1)]}
    walls(a, MIDDLE, 5.0, TOP - 0.2, holes, cap=True)
    pala.rail(a, (-X0 + 0.3, -0.35), (-7.0, -0.35), 5.0, 0.9, False)
    pala.rail(a, (7.0, -0.35), (X0 - 0.3, -0.35), 5.0, 0.9, False)
    pala.rail(a, (-5.0, -1.2), (5.0, -1.2), 5.0, 0.9, False)
    plate(a, [*MIDDLE, (X0, Y0), (-X0, Y0)], TOP - 0.4, TOP - 0.2, ROOF)
    plate(a, [*MIDDLE, (X0, Y0), (-X0, Y0)], U - 0.3, U - 0.1, IN)
    plate(a, [*MIDDLE, (X0, Y0), (-X0, Y0)], U - 0.1, U, MARBLE)
    a.collide((2 * X0, Y0 - 3.4, 0.3), (0, (Y0 + 3.4) / 2, U - 0.15))
    plate(a, [*MIDDLE, (X0, Y0), (-X0, Y0)], 11.2, 11.4, IN)
    for s in (-1, 1):
        wing(a, s)


def wing(a, s):
    narrow = [(0.36, 1.0, 2.4, 9.0, 'grid', 1)]
    pts = mirror(CURVE, s)
    holes = {(2 if s > 0 else 5): narrow, (3 if s > 0 else 4): narrow, (4 if s > 0 else 3): narrow}
    walls(a, pts, 0, WING, holes, base=1.7, cap=True)
    side = [(22.9, 0.0), (22.9, 10.5)]
    big = [(3.2, 6.6, 1.9, 4.3, 'dark'), (3.2, 6.6, 6.4, 9.6, 'grid')]
    if s < 0:
        big = [(10.5 - h[1], 10.5 - h[0], *h[2:]) for h in big]
    walls(a, mirror(side, s), 0, WING, {0: big}, base=1.7, cap=True)
    walls(a, mirror(REAR, s), 0, WING, base=1.7, cap=True)
    shape = [*CURVE, *REAR, (X0, Y0)]
    plate(a, mirror(shape, s), F - 0.3, F, MARBLE)
    block(a, s * X0, s * 22.8, 1.9, 10.6, 0, F, None)
    block(a, s * X0, s * 20.2, 10.6, 12.8, 0, F, None)
    plate(a, mirror(shape, s), WING - 0.3, WING - 0.05, ROOF)
    plate(a, mirror(shape, s), WING - 0.5, WING - 0.3, IN)
    # the wall towards the middle: outside in front of the main front, inside behind it
    p, q = ((s * X0, -0.3), (s * X0, Y0))
    doors = [(4.6, 6.2, F, 3.8, 'open'), (7.6, 9.6, F, 3.8, 'open'), (7.6, 9.8, U, 8.3, 'open')]
    n = Y0 + 0.3
    if s < 0:
        p, q = q, p
        doors = [(n - h[1], n - h[0], *h[2:]) for h in doors]
    Wall(a, p, q, 0, TOP - 0.2, doors, t=0.36, mats=(IN, IN))
    Wall(a, *((s * (X0 - 0.2), -0.3), (s * (X0 - 0.2), 3.5))[::s], 5.0, TOP - 0.2, t=0.06, mats=(OUT, OUT), hard=False)
    # stairs: 24 steps towards the outside, landing, upper floor
    flight(a, s * 13.9, s * 21.1, 3.5, 5.9, F, U, 24, 'x')
    for y in (3.5, 5.9):
        a.tube([(s * 13.9, y, F + 1.0), (s * 21.1, y, U + 1.0)], 0.035, FRAME)
        for k in range(9):
            t = k / 8
            a.box((0.04, 0.04, 0.95), (s * (13.9 + 7.2 * t), y, F + (U - F) * t + 0.5), FRAME)
        a.collide_hull([(s * x, y + d, z) for d in (-0.03, 0.03) for x, z in ((13.9, F), (13.9, F + 1.0), (21.1, U - 0.2), (21.1, U + 1.0))])
    up = [(X0, 5.95), (X0, Y0 - 0.1), (19.1, 12.7), (21.0, 12.1), (22.7, 10.4), (22.7, 2.6), (21.1, 2.6), (21.1, 5.95)]
    plate(a, mirror(up, s), U - 0.3, U - 0.1, IN)
    plate(a, mirror(up, s), U - 0.1, U, MARBLE)
    block(a, s * X0, s * 22.8, 5.95, 10.5, U - 0.3, U, None)
    block(a, s * X0, s * 20.2, 10.5, 12.9, U - 0.3, U, None)
    block(a, s * 21.1, s * 22.8, 2.6, 5.95, U - 0.3, U, None)
    pala.rail(a, (s * 21.1, 2.65), (s * 22.65, 2.65), U)
    pala.rail(a, (s * 21.1, 2.65), (s * 21.1, 3.5), U)
    pala.rail(a, (s * 13.1, 6.0), (s * 21.1, 6.0), U)
    for x, y, z in ((17.0, 8.5, 4.9), (17.0, 9.0, 11.8), (18.0, 4.2, 11.8)):
        a.cyl(0.35, 0.08, (s * x, y, z), LIGHT, seg=20)
        lamp(s * x, y, z - 0.3, 55, 13)
    # ground floor: the bar on the right, an office on the left; no real names
    if s > 0:
        block(a, 15.0, 20.6, 10.0, 10.6, F, F + 1.1, WOOD)
        block(a, 14.9, 20.7, 9.95, 10.65, F + 1.1, F + 1.16, MARBLE)
        block(a, 14.6, 19.0, 12.2, 12.5, F, F + 2.2, WOOD)
        for k in range(18):
            a.cyl(0.04, 0.28, (14.9 + 0.23 * k, 12.12, F + 1.55), ('M_Glass_Bronze', 'M_Paint_Green', 'M_Paint_Red')[k % 3], seg=8)
        text(a, 'BAR', 0.35, (16.8, 12.17, F + 2.35), (0, -1, 0), BLUE)
        for x, y in ((15.2, 7.6), (18.0, 7.6), (20.6, 7.6)):
            a.cyl(0.35, 0.04, (x, y, F + 0.74), MARBLE, seg=20)
            a.cyl(0.04, 0.72, (x, y, F + 0.36), FRAME, seg=8)
            a.collide((0.5, 0.5, 0.75), (x, y, F + 0.37))
            for d in (-0.62, 0.62):
                a.cyl(0.18, 0.05, (x + d, y, F + 0.46), WOOD, seg=14)
                a.cyl(0.025, 0.44, (x + d, y, F + 0.22), FRAME, seg=6)
    else:
        block(a, -20.4, -15.6, 9.4, 10.1, F, F + 0.76, WOOD)
        for x in (-19.0, -17.0):
            a.box((0.5, 0.04, 0.32), (x, 9.8, F + 1.02), FRAME)
            a.box((0.5, 0.5, 0.08), (x, 10.8, F + 0.46), BLUE)
            a.box((0.5, 0.06, 0.5), (x, 11.05, F + 0.8), BLUE)
        for k in range(4):
            block(a, -14.2 - k * 0.95, -15.1 - k * 0.95, 12.3, 12.75, F, F + 1.9, STEEL)
    # flagpoles
    for x, y in ((13.1, 0.1), (22.6, 0.4)):
        a.cyl(0.07, 9.0, (s * x, y, WING + 4.5), FRAME, seg=10, r2=0.035)
        a.lathe([(0.0, 0), (0.09, 0.06), (0.09, 0.14), (0.0, 0.2)], (s * x, y, WING + 9.0), FRAME, seg=10)


def hall(a):
    """Entrance hall and the foyer above it: furniture."""
    for s in (-1, 1):
        for y in (6.6, 10.4):
            a.cyl(0.24, U - F - 0.3, (s * 5.4, y, (U - 0.3 + F) / 2), BASE, seg=24)
            a.cyl(0.24, 11.2 - U, (s * 5.4, y, (11.2 + U) / 2), IN, seg=24)
            for z in (F, U):
                a.collide((0.42, 0.42, 3.0), (s * 5.4, y, z + 1.5))
        # ticket office
        block(a, s * 6.6, s * 10.6, 11.2, 12.8, F, F + 1.05, WOOD)
        block(a, s * 6.5, s * 10.7, 11.1, 12.8, F + 1.05, F + 1.1, MARBLE)
        a.box((4.0, 0.03, 1.3), (s * 8.6, 11.3, F + 1.75), GLASS)
        a.box((4.2, 0.3, 0.4), (s * 8.6, 11.3, F + 2.6), BLUE)
        text(a, 'BIGLIETTERIA', 0.24, (s * 8.6, 11.13, F + 2.52), (0, -1, 0), WHITE)
        text(a, 'TRIBUNE', 0.24, (s * (X0 - 0.2), 5.1, 4.0), (-s, 0, 0), BLUE)
        text(a, 'BAR' if s > 0 else 'UFFICI', 0.24, (s * (X0 - 0.2), 8.3, 4.0), (-s, 0, 0), BLUE)
        for y in (5.5, 9.0):
            block(a, s * 1.5, s * 3.6, y, y + 0.5, U, U + 0.46, WOOD)
    # grey bands in the white marble of the two floors
    for z in (F, U):
        for x in (-10.8, -5.4, 0.0, 5.4, 10.8):
            a.box((0.5, 7.2, 0.008), (x, 8.6, z + 0.004), BASE)
        for y in (5.0, 8.5, 12.2):
            a.box((24.0, 0.5, 0.008), (0, y, z + 0.005), BASE)
    # tiles along the end wall of the pool
    for s in (-1, 1):
        a.box((SX - 3.4, 0.03, 2.0), (s * (SX + 3.4) / 2, Y0 + 0.215, D + 1.0), SKY)
    text(a, 'VASCA', 0.32, (0, Y0 - 0.21, 4.1), (0, -1, 0), BLUE)
    for x in (-9.0, 0.0, 9.0):
        for z in (U - 0.34, 11.16):
            a.cyl(0.55, 0.08, (x, 8.4, z), LIGHT, seg=24)
            lamp(x, 8.4, z - 0.35, 70, 14)


# ---- the pool hall ----
def shell(a):
    r = 2.7
    window = (0.75, 4.95)
    for s in (-1, 1):
        p, q = (s * (X - 0.2), Y0 + 0.2), (s * (X - 0.2), Y1 - r)
        cuts = []
        for y in ARCHES[:-1]:
            u0, u1 = y + window[0] - p[1], y + window[1] - p[1]
            cuts += [(u0, u1, U + 1.3, 10.6, 'grid'), (u0 + 0.5, u1 - 0.5, 1.5, 4.0, 'dark')]
        n = q[1] - p[1]
        if s < 0:
            p, q = q, p
            cuts = [(n - h[1], n - h[0], *h[2:]) for h in cuts]
        w = Wall(a, p, q, 0, TOP, cuts, base=0.6, cap=True)
        w.box(0, n, -0.27, -0.2, 4.9, 5.1, TRIM)
        for y in ARCHES:  # pilasters of the lower floor
            block(a, s * X, s * (X + 0.22), y - 0.25, y + 0.25, 0, 4.9, OUT, False)
        arc = [(X - 0.2 - r + r * math.cos(k * math.pi / 12), Y1 - r + (r - 0.2) * math.sin(k * math.pi / 12)) for k in range(7)]
        walls(a, mirror(arc, s), 0, TOP, base=0.6, cap=True)
    half = X - 0.2 - r
    Wall(a, (half, Y1 - 0.2), (-half, Y1 - 0.2), 0, TOP, [(m - 1.7 + half, m + 1.7 + half, 6.4, 10.6, 'grid') for m in (-8.6, 8.6)], base=0.6, cap=True)
    m = X - 0.05
    Wall(a, (m, Y0), (-m, Y0), 0, TOP - 0.02, [(m - 3, m + 3, F, 3.9, 'open'), (m - 8, m + 8, U + 0.9, 9.6, 'grid'), (m - 18.45, m - 17.2, U, 7.6, 'open'),
                                            (m + 17.2, m + 18.45, U, 7.6, 'open')], mats=(IN, IN))
    roof = [(-X, Y0), (X, Y0), (X, Y1 - r), *[(X - r + r * math.cos(k * math.pi / 12), Y1 - r + r * math.sin(k * math.pi / 12)) for k in range(1, 7)]]
    roof += [(-x, y) for x, y in reversed(roof[2:])]
    plate(a, roof, TOP - 0.25, TOP, ROOF)
    plate(a, roof, CEIL, CEIL + 0.15, IN)
    # floor round the water
    for x0, x1, y0, y1 in ((-X + 0.2, X - 0.2, Y0 + 0.2, PY0), (-X + 0.2, X - 0.2, PY1, Y1 - 0.4), (-X + 0.2, -PX, PY0, PY1), (PX, X - 0.2, PY0, PY1)):
        block(a, x0, x1, y0, y1, BED - 0.3, D, None)
        x0, x1 = PX + 0.1 if x0 == PX else x0, -PX - 0.1 if x1 == -PX else x1
        y0, y1 = PY1 + 0.1 if y0 == PY1 else y0, PY0 - 0.1 if y1 == PY0 else y1
        a.box((x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, D - 0.1), STONE)
    # annexes behind, as long as in the outline
    for x0, x1, y0, y1, h in ((-20.5, 13.2, Y1, 60.0, 5.6), (-8.1, 7.1, 60.0, 64.4, 4.2)):
        block(a, x0, x1, y0, y1, 0, h, OUT)
        block(a, x0 - 0.1, x1 + 0.1, y0, y1 + 0.1, h, h + 0.16, TRIM)
        for k in range(int((x1 - x0) / 3.2)):
            block(a, x0 + 1.0 + 3.2 * k, x0 + 2.6 + 3.2 * k, y1, y1 + 0.03, 1.6, 3.2, GLASS, False)


def arches(a):
    """Seven concrete frames: tapered legs, haunches, beam; between them the skylights and the lamps."""
    under = [(18.75, U), (18.35, 8.6), (17.9, 10.0), (16.9, 11.1), (15.2, 11.8), (12.5, 12.15), (6.5, 12.4), (0.0, 12.5)]
    for y in ARCHES:
        for s in (-1, 1):
            for (x0, z0), (x1, z1) in zip(under, under[1:]):
                o0, o1 = (X - 0.4, z0) if z0 < 11.2 else (x0, CEIL), (X - 0.4, z1) if z1 < 11.2 else (x1, CEIL)
                pts = [(s * x0, z0), (s * x1, z1), (s * o1[0], o1[1]), (s * o0[0], o0[1])]
                if o0[0] != x0 and o1[0] == x1:
                    pts.insert(3, (s * (X - 0.4), CEIL))
                a.prism(pts, 0.5, IN, axis='y', at=(0, y, 0))
            a.collide((0.8, 0.5, 3.0), (s * 18.95, y, U + 1.5))
    for y in ARCHES[:-1]:
        m = y + 2.85
        for x in (-5.0, 5.0):
            a.box((5.6, 3.0, 0.06), (x, m, CEIL - 0.03), LIGHT)
            for k in range(5):
                a.box((0.06, 3.1, 0.1), (x - 2.8 + 1.4 * k, m, CEIL - 0.05), IN)
            for k in range(3):
                a.box((5.7, 0.06, 0.1), (x, m - 1.5 + 1.5 * k, CEIL - 0.05), IN)
            lamp(x, m, CEIL - 0.6, 420, 26)


def stands(a):
    y0, y1 = Y0 + 0.2, END
    aisles = [18.75, 27.3, 35.85, 44.4]
    for s in (-1, 1):
        block(a, s * SX, s * (SX + 0.2), y0, y1, D, U - RISE * (ROWS - 1) + 0.03, SKY)  # the changing rooms are behind this wall
        for k in range(ROWS + 1):
            z = U - RISE * (ROWS - 1 - k) if k < ROWS else U
            x0, x1 = SX + ROW * k, SX + ROW * (k + 1) if k < ROWS else X - 0.4
            if k == ROWS:
                z = U
            block(a, s * (x0 if k else x0 + 0.02), s * x1, y0, y1, z - 0.5 if k else D, z, CONCRETE)
            if k < ROWS:
                block(a, s * (x0 + 0.5), s * x1, y0, y1, z, z + 0.02, MARBLE, False)
        for y in aisles:
            for k in range(ROWS - 1):
                x, z = SX + ROW * (k + 1), U - RISE * (ROWS - 1 - k)
                a.box((0.32, 1.2, RISE / 2), (s * (x - 0.16), y, z + RISE / 4), MARBLE)
                a.collide_hull([(s * (x - 0.75), y + d, z) for d in (-0.6, 0.6)] + [(s * x, y + d, z + h) for d in (-0.6, 0.6) for h in (0, RISE)])
            for d in (-0.68, 0.68):
                a.tube([(s * (SX + 0.6), y + d, U - 4 * RISE), (s * (SX + 0.6), y + d, U - 4 * RISE + 0.95), (s * (SX + 1.5), y + d, U - 3 * RISE + 0.95), (s * (SX + 1.5), y + d, U - 3 * RISE)], 0.025, STEEL, seg=6)
        pala.rail(a, (s * (SX + 0.08), y0), (s * (SX + 0.08), y1), U - 4 * RISE, 1.0)
        block(a, s * SX, s * (X - 0.4), y1 - 0.15, y1, D, U - 0.3, IN)
        pala.rail(a, (s * SX, y1 - 0.06), (s * (BACK - 0.05), y1 - 0.06), U)
        a.box((0.05, y1 - y0, 0.25), (s * (SX - 0.03), (y0 + y1) / 2, D + 2.45), BLUE)
        for i, y in enumerate((20.0, 25.0, 37.0, 42.0, 48.0)):
            a.box((0.06, 1.0, 2.1), (s * (SX - 0.02), y, D + 1.05), WHITE)
            a.box((0.08, 0.12, 0.03), (s * (SX - 0.05), y + 0.38, D + 1.05), STEEL)
            a.box((0.45, 2.4, 0.06), (s * (SX - 0.3), y + 2.4, D + 0.45), WOOD)
            for d in (-1.0, 1.0):
                a.box((0.4, 0.06, 0.42), (s * (SX - 0.3), y + 2.4 + d, D + 0.21), STEEL)
            a.collide((0.45, 2.4, 0.48), (s * (SX - 0.3), y + 2.4, D + 0.24))


def pool(a):
    a.quad([(-PX, PY0, WATER), (PX, PY0, WATER), (PX, PY1, WATER), (-PX, PY1, WATER)], 'M_Water_Pool')
    a.collide((2 * PX, PY1 - PY0, 0.3), (0, (PY0 + PY1) / 2, BED - 0.15))
    for x0, x1, y0, y1 in ((-PX - 0.4, PX + 0.4, PY0 - 0.4, PY0), (-PX - 0.4, PX + 0.4, PY1, PY1 + 0.4), (-PX - 0.4, -PX, PY0, PY1), (PX, PX + 0.4, PY0, PY1)):
        block(a, x0, x1, y0, y1, WATER - 0.3, D + 0.03, MARBLE, False)
        a.box((x1 - x0 - 0.1, y1 - y0 - 0.1, 0.01), ((x0 + x1) / 2, (y0 + y1) / 2, D + 0.035), BLUE)
    # the way out of the water
    a.collide_hull([(x, y, z) for x in (-PX, -PX + 2.4) for y, z in ((PY0, BED), (PY0, D), (PY0 + 2.6, BED), (PY0 + 2.6, BED + 0.02))])
    for k in range(2):
        a.box((2.4, 0.34, 0.05), (-PX + 1.2, PY0 + 0.17 + 0.34 * k, WATER + 0.10 - 0.09 * k), MARBLE)
    for x in (-PX + 0.05, -PX + 2.35):
        a.tube([(x, PY0 - 0.3, D), (x, PY0 - 0.3, D + 0.9), (x, PY0 + 0.6, D + 0.75), (x, PY0 + 1.0, WATER - 0.1)], 0.025, STEEL)
    lanes = 7
    for i in range(1, lanes + 1):
        x = -PX + 2 * PX * i / lanes
        c = x - PX / lanes
        a.box((0.24, PY1 - PY0 - 4, 0.004), (c, (PY0 + PY1) / 2, WATER + 0.004), DEEP)
        for y in (PY0 + 2, PY1 - 2):
            a.box((0.9, 0.24, 0.004), (c, y, WATER + 0.004), DEEP)
        if i > 1:
            block(a, c - 0.27, c + 0.27, PY0 - 0.6, PY0 - 0.05, D, D + 0.42, WHITE)
            text(a, str(i), 0.26, (c, PY0 - 0.62, D + 0.08), (0, -1, 0), BLUE)
        if i < lanes:
            for k in range(24):
                a.cyl(0.05, 1.2, (x, PY0 + 1.0 + 1.36 * k, WATER + 0.01), ('M_Paint_Red', WHITE)[k % 2], axis='y', seg=6)
    # passage from the entrance hall
    block(a, -3.4, 3.4, Y0 + 0.2, Y0 + 1.4, D, F, MARBLE)
    flight(a, -3.4, 3.4, Y0 + 2.6, Y0 + 1.4, D, F, 4, 'y')


def diving(a):
    five, ten = U, WATER + 10
    plate(a, [(-X + 0.4, END), (X - 0.4, END), (X - 0.4, 55.0), (16.2, 55.9), (-16.2, 55.9), (-X + 0.4, 55.0)], five - 0.25, five, STONE)
    a.collide((2 * X - 0.8, 55.9 - END, 0.25), (0, (END + 55.9) / 2, five - 0.125))
    block(a, -1.2, 1.2, 50.4, END, five - 0.25, five, STONE)
    for s in (-1, 1):
        pala.rail(a, (s * 1.2, END), (s * BACK, END), five)
        pala.rail(a, (s * 1.17, 50.5), (s * 1.17, END), five)
        a.tube([(s * 1.0, 50.9, five - 0.2), (s * 1.0, END + 0.6, D)], 0.11, IN, seg=10)
        # 10 m: legs like a V upside down
        a.tube([(s * 1.05, 52.0, ten - 0.2), (s * 1.9, END + 0.35, five)], 0.12, IN, seg=10)
        a.collide((0.3, 0.3, 3.0), (s * 1.75, END + 0.2, five + 1.5))
        for x, up in ((4.0, 1.0), (7.0, 3.0)):  # springboards
            z = WATER + up
            a.box((0.5, 4.4, 0.05), (s * x, 52.0, z), 'M_Paint_Sky')
            a.box((0.42, 3.0, 0.012), (s * x, 51.4, z + 0.03), WHITE)
            for y in (52.4, 54.0):
                a.box((0.6, 0.12, max(0.1, z - D - 0.02)), (s * x, y, (z + D) / 2 - 0.02), STEEL)
            a.collide((0.6, 4.4, 0.08), (s * x, 52.0, z))
            a.collide((0.6, 1.8, z - D), (s * x, 53.2, (z + D) / 2))
            if up > 2:
                for k in range(8):
                    a.box((0.5, 0.05, 0.04), (s * x, 54.3 + 0.04 * k, z - 0.3 - 0.3 * k), STEEL)
    block(a, -0.55, 0.55, 55.2, 55.9, D, ten - 0.25, IN)
    block(a, -1.3, 1.3, 50.3, 55.9, ten - 0.25, ten, STONE)
    pala.rail(a, (-1.27, 50.5), (-1.27, 55.85), ten)
    pala.rail(a, (1.27, 50.5), (1.27, 54.85), ten)
    # stairs along the back wall, from the gallery to the 10 m platform
    flight(a, 8.6, 1.3, 54.95, 55.85, five, ten, 28, 'x', STEEL, solid=False)
    a.tube([(8.6, 54.98, five + 1.0), (1.3, 54.98, ten + 1.0)], 0.03, STEEL)
    for k in range(10):
        a.box((0.03, 0.03, 1.0), (8.6 - 7.3 * k / 9, 54.98, five + (ten - five) * k / 9 + 0.5), STEEL)
    a.collide_hull([(x, y, z + h) for y in (54.94, 55.0) for h in (0.0, 1.0) for x, z in ((8.6, five), (1.3, ten))])
    for x, z, label in ((0, five - 0.2, '5 m'), (0, ten - 0.2, '10 m')):
        text(a, label, 0.16, (x, 50.38 if z < 6 else 50.28, z), (0, -1, 0), BLUE)


FENCES = [[(471.2, 739.1), (475.2, 741.0), (469.5, 752.0)], [(455.3, 782.3), (461.3, 770.5)]]


def build():
    a = Asset(NAME, 'Landmarks', 140000)
    front(a)
    hall(a)
    shell(a)
    arches(a)
    stands(a)
    pool(a)
    diving(a)
    return a


def ways():
    tall = 1.8
    out = {'steps, entrance hall, poolside, round the water': (0.36, tall, 0.09, [
        (0, -6), (0, -2.7), (0, 3), (0, 8), (0, 14), (0, 16.6), (10.7, 16.8), (10.7, 54.8), (-10.7, 54.8), (-10.7, 16.8), (0, 16.6)]),
        'the way out of the water': (0.36, tall, BED, [(0, 30), (-7.8, 24), (-7.8, 17.2)]),
        'up to the 10 m platform': (0.36, tall, U, [(17.7, 40), (17.7, 54.15), (9.6, 54.15), (9.6, 55.4), (8.8, 55.4), (0.75, 55.4), (0.75, 54.6), (0, 52)]),
        'along the gallery': (0.36, tall, U, [(17.7, 54.15), (-17.7, 54.15), (0, 54.15), (0, 51)]),
        'upper foyer': (0.36, tall, U, [(17, 8.7), (9, 8.2), (0, 7.4), (-9, 8.2), (-17, 8.7)])}
    for s, side in ((-1, 'left'), (1, 'right')):
        out['stairs, stand on the ' + side] = (0.36, tall, F, [
            (0, 5.6), (s * 11, 5.1), (s * 13.6, 4.7), (s * 21.4, 4.7), (s * 21.8, 7.5), (s * 17.8, 9), (s * 17.8, 13), (s * 17.8, 27.3), (s * 12.9, 27.3)])
        out['room on the ' + side] = (0.36, tall, F, [(s * 11, 8.3), (s * 14, 8.3), (s * 14.2, 8.9), (s * 21.5, 8.9)])
    return out


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][NAME] = dict(at=list(C), front=list(FRONT), hides='Piscina_Monumentale', replacesLandmarks=['piscinaMonumentale'],
                                  opening=out([(-PX, PY0), (PX, PY0), (PX, PY1), (-PX, PY1)]))
    lights = [[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS]
    old['props'][NAME] = dict(instead=out([(-23.6, -7.2), (23.6, -7.2), (23.6, 64.6), (-23.6, 64.6)]),
                              keepClear=[[*(round(v, 2) for v in world(0, y)), r] for y, r in ((-6, 8.0), (-14, 7.0))], lights=lights, instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Front': ((0, 0, 6), (0, -46, 1.8), 26),
    'Corner': ((14, 10, 6), (44, -22, 1.8), 24),
    'Back': ((4, 40, 5), (46, 84, 9), 26),
    'Entrance': ((0, 6, 3), (5, -9, 1.8), 20),
    'Hall': ((3, 13, 2.8), (-9.5, 4.6, 2.9), 17),
    'Stairs': ((19, 5, 4), (13.3, 3.0, 2.9), 16),
    'Stand': ((0, 42, 4), (17.6, 15, 7.0), 16),
    'Poolside': ((0, 52, 6), (-10.4, 16.6, 2.3), 16),
    'Platform': ((0, 22, 1), (0.3, 54.6, 12.2), 16),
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
        nt.write_qa('A7_Piscina_Monumentale', [a])
    a.place()
    if not draft and not wanted:
        nt.save('Piscina_Monumentale')
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, -35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.9))
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Piscina_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 8 if draft else 16)


if __name__ == '__main__':
    main()
