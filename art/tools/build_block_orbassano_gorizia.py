"""The corner block between corso Orbassano and via Gorizia (SM_Block_Orbassano_Gorizia): brick flats over a grey stone base.

    blender --background --python art/tools/build_block_orbassano_gorizia.py                  (files and final renders)
    blender --background --python art/tools/build_block_orbassano_gorizia.py -- draft Photo   (small renders only)

Real data, OpenStreetMap way 250563513 (metres [east, south] from the city's origin): the outline, 10 levels, hipped roof with
one level in it, brick #bb7766. The corner front is the 9.2 m wall P6-P7; via Gorizia is the 19.8 m wall P6-P5, on the left of
who looks at the corner; corso Orbassano is the 46.4 m wall P7-P0, on the right.
From two photos of Wikimedia Commons (looked at and measured, not copied; CC BY 3.0): "Torino 07-2012 - panoramio (6).jpg",
taken at about (-520, 361), and "(5).jpg", which shows the same corner from farther away. Both cameras were solved on the
outline, so these are measures, good to about 10 cm on the corner and 30-50 cm far along the sides:
  - heights: first floor at 3.85 m, storeys of 2.87 m, eaves at 29.4 m that stand out 1.4 m, tip of the roof at about 34.4 m;
  - corner front: brick piers at the ends, a V-shaped loggia up to 1.9 m deep, on each floor two balconies joined by a lower
    rail between two concrete uprights that rest on a concrete beam, three doors; which shutters are down;
  - via Gorizia: a window, a loggia with a balcony 8 m long, a plain end with a window;
  - corso Orbassano: window, long balcony, short balcony, window, two short balconies, window, short, long, window: symmetrical;
    some shutters pushed out at the bottom; six dormers with a gable on the far half of the roof;
  - a terrace with a railing all along the first floor, balcony slabs thicker at the wall, the antenna and the pole;
  - ground floor of grey stone: two dark roller shutters under white panels on the corner, barred windows on the sides, the name
    REALE MUTUA ASSICURAZIONI in plain letters on the three sides (no logo).
From Google Earth, looked at only (allowed by the user; nothing copied or traced, positions judged by eye, about 0.5-1 m): the
side on the courtyard, with a brick bay, pinkish plaster, its balconies, small windows, the slot windows of the stairs; the brick
end of the wing with its balconies; green awnings; three dormers, the squat chimney and the roof windows on that slope.
Adapted: in the two photos the front on corso Orbassano measures about 39 m, the outline says 46.4 m: the outline wins (it has to
fit the map) and the bays are spread over it, windows and doors keep their size.
Invented details (no source shows them): the end wall towards corso Orbassano 46.4 m from the corner (P0-P1), the ground floor of
corso Orbassano behind the trees (shop shutters, entrance of the flats) and of the courtyard, depth of the loggias on the two
streets, which shutters are down where the photo does not show it, the windows in the dormers.
The short jog of the outline at the back has no eaves of its own.
The building cannot be entered: the collision is the whole volume.

Frame: x along the corner front towards corso Orbassano, y into the block, z = 0 the sidewalk; pivot on the outline, in the
middle of the corner front. The script prints the row for art/placements.json and does not write it.
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402, F401 (first: it makes bmesh importable)

import nt_art as nt  # noqa: E402
from build_san_marino_11 import face, text  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

NAME = 'SM_Block_Orbassano_Gorizia'
BUDGET = 90000
OUTLINE = [(-590.06, 447.56), (-580.41, 461.14), (-553.91, 442.11), (-551.68, 442.04), (-551.48, 445.29), (-545.34, 445.4),
           (-543.57, 425.69), (-551.74, 421.4)]  # without the two points that lie on the straight front of corso Orbassano
A, B = OUTLINE[6], OUTLINE[7]
C = (round((A[0] + B[0]) / 2, 2), round((A[1] + B[1]) / 2, 2))  # pivot
ALONG = ((B[0] - A[0]) / math.dist(A, B), (B[1] - A[1]) / math.dist(A, B))  # the model's +X
FRONT = (-ALONG[1], ALONG[0])

BRICK, CONCRETE, STONE, TILES = 'M_Brick_Turin', 'M_Concrete_Stadium', 'M_Luserna_Stone', 'M_RoofTiles_Coppi'
RAIL, SHUTTER, GLASS, WOOD, BLACK = 'M_Seat_Grey', 'M_Paint_White', 'M_Glass_Dark', 'M_Wood_Bench', 'M_Metal_Black'
PLASTER, DARK, GREY, ROSE, AWNING = 'M_Plaster_Grey', 'M_Panel_Dark', 'M_Metal_Grey', 'M_Plaster_Cream', 'M_Paint_Green'

FIRST, STOREY, FLOORS = 3.85, 2.87, 9
SOFFIT, EAVES, OVER, SLOPE = 29.4, 29.68, 1.4, 0.545
FLOOR = [FIRST + STOREY * k for k in range(FLOORS)]
TERRACE = 0.32                  # how far the first-floor terrace stands out
V0, V1, VM0, VM1, VD = 0.87, 8.3, 3.55, 5.55, 1.9  # the loggia of the corner: its ends, its flat middle, its depth


def local(p):
    """[east, south] -> the model's x, y."""
    d = (p[0] - C[0], p[1] - C[1])
    return d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1])


RING = [local(p) for p in OUTLINE]


def cross_lines(p, t, q, s):
    """Where the line p + k t meets the line q + m s."""
    det = t[0] * s[1] - t[1] * s[0]
    k = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / det
    return p[0] + t[0] * k, p[1] + t[1] * k


class Wall:
    """An upright wall at any angle: u from p to q, z up, d out of the building. `back`: the plane lies that far inside."""

    def __init__(self, p, q, inside=None, back=0.0):
        self.a, self.b, self.size = p, q, math.dist(p, q)
        self.t = ((q[0] - p[0]) / self.size, (q[1] - p[1]) / self.size)
        self.n = (self.t[1], -self.t[0])
        if inside and (inside[0] - p[0]) * self.n[0] + (inside[1] - p[1]) * self.n[1] > 0:
            self.n = (-self.n[0], -self.n[1])
        self.back = back

    def at(self, back):
        w = Wall(self.a, self.b, None, back)
        w.n = self.n
        return w

    def p(self, u, z, d=0.0):
        d -= self.back
        return self.a[0] + self.t[0] * u + self.n[0] * d, self.a[1] + self.t[1] * u + self.n[1] * d, z

    def xy(self, u, d=0.0):
        return self.p(u, 0, d)[:2]

    def depth(self, v):
        """How far inside the wall's line a point lies."""
        return -((v[0] - self.a[0]) * self.n[0] + (v[1] - self.a[1]) * self.n[1])

    @property
    def normal(self):
        return self.n[0], self.n[1], 0

    @property
    def turn(self):
        return 0, 0, math.degrees(math.atan2(self.t[1], self.t[0]))

    def poly(self, a, pts, mat, out=None):
        """Flat polygon of points (u, z, d), with the texture laid along the wall."""
        q = [self.p(*v) for v in pts]
        laid(a, q, [(v[0] + v[2], v[1]) for v in pts], mat, out or self.normal)

    def rect(self, a, u0, u1, z0, z1, mat, d=0.0):
        self.poly(a, [(u0, z0, d), (u1, z0, d), (u1, z1, d), (u0, z1, d)], mat)

    def box(self, a, u, z, d, mat, **kw):
        c = self.p((u[0] + u[1]) / 2, (z[0] + z[1]) / 2, (d[0] + d[1]) / 2)
        a.box((abs(u[1] - u[0]), abs(d[1] - d[0]), abs(z[1] - z[0])), c, mat, rot=self.turn, **kw)

    def wall(self, a, u0, u1, z0, z1, holes, mat=BRICK):
        zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        for lo, hi in zip(zs, zs[1:]):
            u = u0
            for b, e in sorted((h[0], h[1]) for h in holes if h[2] < hi - 1e-6 and h[3] > lo + 1e-6) + [(u1, u1)]:
                if b - u > 1e-6:
                    self.rect(a, u, b, lo, hi, mat)
                u = e

    def jamb(self, a, u, z0, z1, d0, d1, side, mat=BRICK):
        """Strip across the thickness of the wall at u, that looks towards +u (side 1) or -u (-1)."""
        self.poly(a, [(u, z0, d0), (u, z0, d1), (u, z1, d1), (u, z1, d0)], mat, (self.t[0] * side, self.t[1] * side, 0))

    def level(self, a, pts, z, mat, up):
        face(a, [self.p(u, z, d) for u, d in pts], (0, 0, 1 if up else -1), mat)

    def hole(self, a, u0, u1, z0, z1, s, mat):
        """Sides, top and glass of a hole s deep."""
        self.jamb(a, u0, z0, z1, -s, 0, 1, mat)
        self.jamb(a, u1, z0, z1, -s, 0, -1, mat)
        self.level(a, [(u0, 0), (u1, 0), (u1, -s), (u0, -s)], z1, mat, False)

    def window(self, a, u0, u1, z0, z1, down, door=False, mat=BRICK, shutter=None):
        """Hole 16 cm deep. down: part covered by the roller shutter, or 'out' when it is pushed out at the bottom."""
        s = 0.16
        self.hole(a, u0, u1, z0, z1, s, mat)
        part = 0.0 if down == 'out' else down
        if part < 0.98:
            self.rect(a, u0, u1, z0, z1, GLASS, -s)
            t, m = 0.07, (u0 + u1) / 2
            low = z0 + (0.3 if door else t)
            bars = [(u0, u0 + t, z0, z1), (u1 - t, u1, z0, z1), (u0 + t, u1 - t, z0, low)] + ([(m - 0.05, m + 0.05, low, z1)] if u1 - u0 > 0.9 else [])
            for b in bars:
                self.rect(a, *b, WOOD, -s + 0.03)
        if part > 0.02:
            self.rect(a, u0, u1, z1 - (z1 - z0) * part, z1, shutter or SHUTTER, -s + 0.07)
        if down == 'out':
            pts = [self.p(u, z, d) for u, z, d in ((u0 + 0.02, z1, -0.04), (u1 - 0.02, z1, -0.04), (u1 - 0.02, z0 + 0.1, 0.5), (u0 + 0.02, z0 + 0.1, 0.5))]
            sheet(a, pts, SHUTTER)
        if not door:
            self.box(a, (u0 - 0.05, u1 + 0.05), (z0 - 0.06, z0), (-s, 0.04), CONCRETE)


def laid(a, pts, uv, mat, out):
    """Flat polygon that looks towards `out`, with its own texture coordinates in metres."""
    q = [Vector(p) for p in pts]
    flip = (q[1] - q[0]).cross(q[2] - q[1]).dot(Vector(out)) < 0
    a.quad(pts[::-1] if flip else pts, mat, uvs=uv[::-1] if flip else uv)


def sheet(a, pts, mat):
    """Thin sheet seen from both sides, 1.5 cm thick: two faces in the same place would shade each other."""
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[1])).normalized()
    a.quad(pts, mat)
    a.quad([tuple(Vector(p) - n * 0.015) for p in reversed(pts)], mat)


def dress(a, w, u0, u1, z0, z1, holes, mat=BRICK):
    """holes: (centre, width, low, high, shutter, door)."""
    rows = [(c - s / 2, c + s / 2, lo, hi, down, door) for c, s, lo, hi, down, door in holes]
    w.wall(a, u0, u1, z0, z1, [r[:4] for r in rows], mat)
    for r in rows:
        w.window(a, *r, mat=mat)


def door(c, z, down, width=1.0):
    return c, width, z + 0.03, z + 2.2, down, True


def pane(c, z, down, width=1.3, high=1.35):
    return c, width, z + 0.85, z + 0.85 + high, down, False


def railing(a, p, q, z, high=1.0, step=0.14, ends=(True, True), bars=True):
    """Handrail, a second rail under it, one at the bottom, upright bars between them."""
    d = math.dist(p, q)
    if d < 0.15:
        return
    turn = (0, 0, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    for h, s in ((high - 0.02, 0.045), (high - 0.13, 0.025), (0.16, 0.03)):
        a.box((d, s, s), (*mid, z + h), RAIL, rot=turn)
    for at, on in ((p, ends[0]), (q, ends[1])):
        if on:
            a.box((0.05, 0.05, high), (*at, z + high / 2), RAIL, rot=turn)
    if bars:
        n = max(1, round(d / step))
        for i in range(1, n):
            heavy = i % 11 == 0
            x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
            lo, hi = (0.0 if heavy else 0.16), high - 0.13
            a.cyl(0.025 if heavy else 0.016, hi - lo, (x, y, z + (lo + hi) / 2), RAIL, seg=4 if heavy else 3, cap=False)


def balcony(a, w, u0, u1, z, depth, inner=0.0, step=0.14):
    """Concrete slab, thicker at the wall, that goes `inner` into the loggia; railing on three sides."""
    thin, thick = 0.26, 0.46
    for u, s in ((u0, -1), (u1, 1)):
        w.poly(a, [(u, z - thick, 0), (u, z - thin, depth), (u, z, depth), (u, z, 0)], CONCRETE, (w.t[0] * s, w.t[1] * s, 0))
    w.rect(a, u0, u1, z - thin, z, CONCRETE, depth)
    w.level(a, [(u0, depth), (u1, depth), (u1, -inner), (u0, -inner)], z, CONCRETE, True)
    face(a, [w.p(u0, z - thick, 0), w.p(u1, z - thick, 0), w.p(u1, z - thin, depth), w.p(u0, z - thin, depth)], (0, 0, -1), CONCRETE)
    if inner:
        w.level(a, [(u0, 0), (u1, 0), (u1, -inner), (u0, -inner)], z - thick, CONCRETE, False)
    e = depth - 0.05
    railing(a, w.xy(u0 + 0.03, 0.03), w.xy(u0 + 0.03, e), z, step=step, ends=(False, True))
    railing(a, w.xy(u0 + 0.03, e), w.xy(u1 - 0.03, e), z, step=step, ends=(False, True))
    railing(a, w.xy(u1 - 0.03, e), w.xy(u1 - 0.03, 0.03), z, step=step, ends=(False, False))


def awning(a, w, u0, u1, z, depth):
    """Green cloth from the wall to over the railing."""
    for lo, hi in (((2.0, depth + 0.1), (2.5, 0.05)), ((1.8, depth + 0.1), (2.0, depth + 0.1))):
        sheet(a, [w.p(u0, z + lo[0], lo[1]), w.p(u1, z + lo[0], lo[1]), w.p(u1, z + hi[0], hi[1]), w.p(u0, z + hi[0], hi[1])], AWNING)


def street_side(a, w, loggias, plain, deep, depth, shutters):
    """Floors of a side with loggias. loggias: (u0, u1, centres of the doors); plain: centres of the windows."""
    inner = w.at(deep)
    for k, z in enumerate(FLOOR):
        top = z + STOREY if k < FLOORS - 1 else SOFFIT
        u = 0.0
        for u0, u1, doors in loggias + [(w.size, w.size, ())]:
            dress(a, w, u, u0, z, top, [pane(c, z, shutters(k, 'w', c)) for c in plain if u < c < u0])
            if u1 > u0:
                dress(a, inner, u0, u1, z, top, [door(c, z, shutters(k, 'd', c)) for c in doors])
                w.jamb(a, u0, z, top, -deep, 0, 1)
                w.jamb(a, u1, z, top, -deep, 0, -1)
                if k:
                    balcony(a, w, u0, u1, z, depth, deep)
                else:
                    w.level(a, [(u0, 0), (u1, 0), (u1, -deep), (u0, -deep)], z, CONCRETE, True)
            u = u1


# ---- the sides ----

def walls():
    r, mid = RING, (0, 9)
    return dict(front=Wall(r[6], r[7], mid), orbassano=Wall(r[7], r[0], mid), gorizia=Wall(r[6], r[5], mid), end=Wall(r[0], r[1], mid),
                court=Wall(r[1], r[2], mid), jog=Wall(r[2], r[3], mid), wing=Wall(r[3], r[4], r[5]), south=Wall(r[4], r[5], r[6]))


# shutters of the corner, from the first floor up: left, middle, right (1 = down), as in the photo
CORNER = [(1, 0.55, 1), (1, 0.3, 0.2), (1, 1, 0.0), (1, 0.6, 1), (1, 0.5, 1), (1, 1, 1), (0.0, 1, 0.15), (1, 1, 1), (1, 0.0, 0.2)]
NEAR_WINDOW = [1, 0.35, 0.4, 'out', 'out', 'out', 1, 0.5, 0.35]  # the first window on corso Orbassano


CLOTHS = ((), (1, 2, 4, 5), (5,), (1, 7, 8), (1, 2, 6, 7, 8))  # floors with an awning: courtyard balconies, end of the wing


def corner(a, w):
    left, middle, right = (Wall(w.xy(V0), w.xy(VM0, -VD), (0, 9)), Wall(w.xy(VM0, -VD), w.xy(VM1, -VD), (0, 9)),
                           Wall(w.xy(VM1, -VD), w.xy(V1), (0, 9)))
    plan = [(V0, 0), (VM0, -VD), (VM1, -VD), (V1, 0)]
    for k, z in enumerate(FLOOR):
        last = k == FLOORS - 1
        top = SOFFIT if last else z + STOREY
        for u0, u1 in ((0, V0), (V1, w.size)):
            w.wall(a, u0, u1, z, top, [])
        for v, c, down in zip((left, middle, right), (1.75, (VM1 - VM0) / 2, right.size - 1.75), CORNER[k]):
            dress(a, v, 0, v.size, z, top, [door(c, z, down, 1.05)])
        w.level(a, plan, z, CONCRETE, True)
        for u in ((3.84, 4.16), (4.94, 5.26)):
            w.box(a, u, (z, top - (0 if last else 0.5)), (-0.34, -0.04), CONCRETE)
        if not k:
            continue
        w.level(a, plan, z - 0.26, CONCRETE, False)
        w.box(a, (3.86, 5.24), (z - 0.52, z), (-0.36, 0.05), CONCRETE)
        for u0, u1 in ((0.77, 3.86), (5.24, 8.4)):
            w.box(a, (u0, u1), (z - 0.26, z), (0.0, 0.27), CONCRETE)
            railing(a, w.xy(u0 + 0.03, 0.23), w.xy(u1 - 0.03, 0.23), z)
        for u in (0.8, 8.37):
            railing(a, w.xy(u, 0.0), w.xy(u, 0.23), z, bars=False)
        railing(a, w.xy(3.89, 0.0), w.xy(5.21, 0.0), z, high=0.86)


def mostly_down(seed, fixed=None):
    rnd = random.Random(seed)

    def pick(k, kind, c):
        if fixed and kind == 'w' and c < 4:
            return fixed[k]
        return rnd.choice((1, 1, 1, 1, 0.75, 0.4, 0.2, 0.0))
    return pick


def orbassano(a, w):
    """Bays measured on a front of 39.25 m, spread over the 46.4 m of the outline; the second half mirrors the first."""
    k = w.size / 39.25
    half = [(3.76, 9.45, (5.2, 8.3)), (10.1, 13.06, (11.9,)), (16.38, 19.3, (17.6,))]
    loggias = [(u0 * k, u1 * k, tuple(c * k for c in doors)) for u0, u1, doors in half]
    loggias += [(w.size - u1, w.size - u0, tuple(w.size - c for c in doors)) for u0, u1, doors in loggias[::-1]]
    plain = [2.05 * k, 14.75 * k]
    street_side(a, w, loggias, plain + [w.size - c for c in plain], 0.6, 1.2, mostly_down(5, NEAR_WINDOW))
    awning(a, w, loggias[-1][0] + 0.3, loggias[-1][1] - 1.2, FLOOR[5], 1.2)
    for i in range(6):
        dormer(a, w, 21.4 + 3.7 * i)


def gorizia(a, w):
    street_side(a, w, [(4.3, 12.5, (5.4, 7.5, 9.6, 11.6))], [2.9, 15.6], 0.9, 1.1, mostly_down(7))


def courtyard(a, w):
    pick, rnd = mostly_down(9), random.Random(4)
    c, s, e = w['court'], w['south'], w['end']
    slabs = [(4.4, 10.3, (5.6, 8.9)), (12.3, 17.9, (13.6, 16.5)), (18.5, 21.4, (19.9,)), (28.2, 30.8, (29.5,))]
    for k, z in enumerate(FLOOR):
        top = z + STOREY if k < FLOORS - 1 else SOFFIT
        # the long side: a brick bay, then plaster
        dress(a, c, 0, 2.7, z, top, [pane(1.45, z, pick(k, 'x', 1), 1.2)])
        holes = [door(u, z, pick(k, 'd', u)) for _a, _b, doors in slabs for u in doors]
        holes += [pane(11.3, z, pick(k, 'x', 1), 1.0)] + [pane(u, z, rnd.choice((0, 0, 1)), 0.7, 1.1) for u in (22.6, 27.0)]
        holes.append((24.7, 0.4, z + 0.3, z + 1.7, 0.0, False))  # slot of the stairs
        dress(a, c, 2.7, c.size, z, top, holes, ROSE)
        for i, (u0, u1, _doors) in enumerate(slabs):
            if k:
                balcony(a, c, u0, u1, z, 1.15, step=0.2)
                if k in CLOTHS[i]:
                    awning(a, c, u0 + 0.1, u1 - 0.1, z, 1.15)
        # end of the wing: brick, a balcony as wide as two rooms
        dress(a, s, 0, s.size, z, top, [door(u, z, pick(k, 'd', u)) for u in (1.5, 3.7)])
        if k:
            balcony(a, s, 0.3, 5.1, z, 1.2, step=0.2)
        if k in CLOTHS[4]:
            awning(a, s, 0.5, 4.9, z, 1.2)
        # the inner corner: a narrow balcony, a window beside it
        dress(a, w['jog'], 0, w['jog'].size, z, top, [door(1.1, z, pick(k, 'd', 1))], ROSE)
        dress(a, w['wing'], 0, w['wing'].size, z, top, [pane(2.1, z, pick(k, 'x', 1), 0.9)], ROSE)
        if k:
            balcony(a, w['jog'], 0.3, 2.0, z, 0.95, step=0.2)
        # invented: the end wall towards the next block
        dress(a, e, 0, e.size, z, top, [pane(u, z, pick(k, 'x', u), 1.2) for u in (3.0, 8.35, 13.7)])
    for name, panes in (('court', (1.45, 7.3, 11.3, 15.1, 20.0, 27.0, 30.0)), ('south', ()), ('end', (3.0, 8.35, 13.7)), ('jog', ()), ('wing', ())):
        v = w[name]
        dress(a, v, 0, v.size, 0, FIRST, [(u, 1.2, 1.3, 2.6, i % 2, False) for i, u in enumerate(panes)], PLASTER)
        v.box(a, (0, v.size), (FIRST - 0.3, FIRST), (0.0, 0.04), CONCRETE)
    for u in (8.0, 15.4, 21.0):  # the centres of the dormers
        dormer(a, c, u)
    # squat chimney by the eaves, roof windows, vents
    c.box(a, (2.6, 4.0), (30.0, 32.2), (-1.3, -0.3), ROSE)
    c.box(a, (2.5, 4.1), (32.2, 32.32), (-1.4, -0.2), CONCRETE)
    lie = math.atan(SLOPE)
    for u, d in ((9.0, 6.6), (17.4, 4.1), (18.8, 4.1), (26.0, 4.3), (28.4, 4.3)):
        pts = [(u + i * 0.35, j * 0.5) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for grow, mat, up in ((1.25, GREY, 0.05), (1.0, GLASS, 0.07)):
            q = [(u + (x - u) * grow, d + y * grow * math.cos(lie)) for x, y in pts]
            face(a, [c.p(x, EAVES + SLOPE * (OVER + y) + up, -y) for x, y in q], (0, 0, 1), mat)


# ---- ground floor and terrace ----

def grille(a, w, u0, u1, z0, z1):
    """Barred window of the offices."""
    s = 0.18
    w.hole(a, u0, u1, z0, z1, s, STONE)
    w.rect(a, u0, u1, z0, z1, GLASS, -s)
    w.box(a, (u0 - 0.06, u1 + 0.06), (z0 - 0.08, z0), (-s, 0.05), CONCRETE)
    for u in (u0 + 0.04, (u0 + u1) / 2, u1 - 0.04):
        w.rect(a, u - 0.04, u + 0.04, z0, z1, GREY, -s + 0.03)
    for i in range(1, 5):
        z = z0 + (z1 - z0) * i / 5
        w.rect(a, u0, u1, z - 0.012, z + 0.012, BLACK, -0.06)


def shop(a, w, u0, u1, z1, panel=True):
    """Dark roller shutter; panel: the white band over it."""
    s, top = 0.2, z1 - (0.5 if panel else 0.0)
    w.hole(a, u0, u1, 0, z1, s, STONE)
    w.rect(a, u0, u1, 0, z1, DARK, -s)
    for i in range(1, 14):
        z = top * i / 14
        w.rect(a, u0, u1, z - 0.012, z + 0.012, BLACK, -s + 0.012)
    w.box(a, (u0, u1), (0.0, 0.1), (-s, -s + 0.04), GREY)
    if panel:
        w.box(a, (u0, u1), (top, z1), (-s, -0.03), SHUTTER)


def ground(a, w):
    sign = 'REALE MUTUA ASSICURAZIONI'
    f, o, g = w['front'], w['orbassano'], w['gorizia']
    gaps = [(1.38, 3.43), (5.72, 7.76)]
    f.wall(a, 0, f.size, 0, FIRST, [(*u, 0, 2.66) for u in gaps], STONE)
    for u in gaps:
        shop(a, f, *u, 2.66)
    for u, d in ((4.56, 0.03), (4.59, 0.036)):  # twice, a little apart: bolder letters
        text(a, sign, 0.45, f.p(u, 3.05, d), f.normal, SHUTTER)
    # corso Orbassano: the first three windows are in the photo, the rest is invented
    panes = [(0.85, 2.6), (3.55, 5.4), (6.2, 8.0), (43.0, 44.8)]
    shops, hall = [(10.0, 13.2), (14.6, 17.8), (29.0, 32.2), (33.6, 36.8), (38.2, 41.4)], (22.0, 24.4)
    o.wall(a, 0, o.size, 0, FIRST, [(*u, 1.24, 2.72) for u in panes] + [(*u, 0, 2.72) for u in shops + [hall]], STONE)
    for u in panes:
        grille(a, o, *u, 1.24, 2.72)
    for u in shops:
        shop(a, o, *u, 2.72, False)
    o.hole(a, *hall, 0, 2.72, 0.5, STONE)
    o.rect(a, *hall, 0, 2.72, GLASS, -0.5)
    for i in range(5):
        u = hall[0] + 0.04 + (hall[1] - hall[0] - 0.08) * i / 4
        o.box(a, (u - 0.04, u + 0.04), (0, 2.72), (-0.5, -0.44), GREY)
    o.box(a, hall, (2.2, 2.28), (-0.5, -0.44), GREY)
    text(a, sign, 0.38, o.p(4.5, 2.99, 0.03), o.normal, GREY)
    # via Gorizia
    panes = [(1.05, 3.1), (5.0, 7.0), (8.5, 10.6), (12.9, 14.9), (16.9, 18.9)]
    g.wall(a, 0, g.size, 0, FIRST, [(*u, 1.22, 2.72) for u in panes], STONE)
    for u in panes:
        grille(a, g, *u, 1.22, 2.72)
    text(a, sign, 0.38, g.p(6.0, 2.99, 0.03), g.normal, GREY)
    for u in (0.75, 8.45):  # the two small lamps of the corner
        f.box(a, (u - 0.1, u + 0.1), (2.9, 3.1), (0.0, 0.25), BLACK)
    # the terrace: one slab round the corner, the railing on its edge
    line = [RING[i] for i in (5, 6, 7, 0)]
    out, edge = offset(line, TERRACE), offset(line, TERRACE - 0.06)
    for p, q, r, s in zip(line, line[1:], out, out[1:]):
        a.prism([p, q, s, r], 0.52, CONCRETE, axis='z', at=(0, 0, FIRST - 0.26))
    for p, q in zip(edge, edge[1:]):
        railing(a, p, q, FIRST, high=0.98, step=0.15)
    for p, q in ((line[0], edge[0]), (line[-1], edge[-1])):
        railing(a, p, q, FIRST, high=0.98, bars=False)


# ---- roof ----

def offset(line, by, closed=False, still=None, mid=None):
    """A line of points, in the order of RING, moved outwards by `by`; the side `still` stays."""
    sides = list(zip(line, line[1:] + line[:1]))[:None if closed else -1]
    left = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(RING, RING[1:] + RING[:1])) > 0  # which way RING turns
    moved = []
    for i, (p, q) in enumerate(sides):
        d = math.dist(p, q)
        t = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        k = 0 if i == still else by if left else -by
        moved.append(((p[0] + t[1] * k, p[1] - t[0] * k), t, d))
    corners = [cross_lines(*moved[i - 1][:2], *moved[i][:2]) for i in range(0 if closed else 1, len(moved))]
    if closed:
        return corners
    (p, _t, _d), (q, t, d) = moved[0], moved[-1]
    return [p, *corners, (q[0] + t[0] * d, q[1] + t[1] * d)]


def clip(poly, f):
    """Part of a polygon where the linear function f(point) >= 0."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = f(p), f(q)
        if a >= -1e-9:
            out.append(p)
        if (a > 1e-9 and b < -1e-9) or (a < -1e-9 and b > 1e-9):
            out.append((p[0] + (q[0] - p[0]) * a / (a - b), p[1] + (q[1] - p[1]) * a / (a - b)))
    return out


def hips(a, poly, open_edge=None):
    """Roof of a convex outline: every side rises with the same slope and covers what is nearest to it."""
    mid = (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    lines = [Wall(p, q, mid) for i, (p, q) in enumerate(zip(poly, poly[1:] + poly[:1])) if i != open_edge]
    for w in lines:
        part = poly
        for e in lines:
            if e is not w:
                part = clip(part, lambda v, w=w, e=e: e.depth(v) - w.depth(v))
        pts = [(v[0], v[1], EAVES + SLOPE * w.depth(v)) for v in part]
        uv = [((v[0] - w.a[0]) * w.t[0] + (v[1] - w.a[1]) * w.t[1], w.depth(v) * math.hypot(1, SLOPE)) for v in part]
        laid(a, pts, uv, TILES, (0, 0, 1))


def bodies(w):
    """The two convex outlines that make the building: the long body, and the wing on via Gorizia that runs into it."""
    r, g = RING, w['gorizia']
    far = cross_lines(w['court'].a, w['court'].t, r[6], g.t)
    return [r[0], r[1], far, r[6], r[7]], [w['wing'].xy(-8.5), r[4], r[5], g.xy(g.size - 13.0)]


def roof(a, w):
    r = RING
    knee = cross_lines(w['court'].a, w['court'].t, w['wing'].b, w['wing'].t)  # inner corner without the jog
    eaves = offset([r[0], r[1], knee, r[4], r[5], r[6], r[7]], OVER, True)
    face(a, [(*p, SOFFIT) for p in eaves], (0, 0, -1), CONCRETE)
    for p, q in zip(eaves, eaves[1:] + eaves[:1]):
        v = Wall(p, q)
        v.box(a, (0, v.size), (SOFFIT - 0.01, EAVES + 0.02), (-0.03, 0.03), PLASTER)
    body, wing = bodies(w)
    hips(a, offset(body, OVER, True))
    hips(a, offset(wing, OVER, True, still=3), open_edge=3)
    # the tip: pole and antenna
    a.cyl(0.05, 1.0, (0.1, 7.3, 34.7), GREY, seg=6)
    a.cyl(0.025, 2.6, (2.6, 9.4, 35.9), GREY, seg=5)
    for h, s in ((37.0, 1.1), (36.7, 0.8), (36.4, 0.5)):
        a.box((s, 0.02, 0.02), (2.6, 9.4, h), GREY, rot=(0, 0, 25))


def dormer(a, w, u):
    """Brick dormer with a tiled gable, its front 1.3 m behind the wall."""
    d, half, lip = -1.3, 1.0, 0.22
    base, side, ridge = EAVES + SLOPE * (OVER - d) - 0.1, 33.0, 33.75

    def reach(z):  # how far back the roof is at height z
        return OVER - (z - EAVES) / SLOPE - 0.1
    hole, v = (u - 0.55, u + 0.55, 31.45, 32.75), w.at(-d)
    v.wall(a, u - half, u + half, base, side, [hole])
    v.window(a, *hole, 0.3)
    v.poly(a, [(u - half, side, 0), (u + half, side, 0), (u, ridge - 0.08, 0)], BRICK)
    for s in (-1, 1):
        x, out = u + s * half, (w.t[0] * s, w.t[1] * s, 0)
        w.poly(a, [(x, base, d), (x, side, d), (x, side, reach(side))], BRICK, out)
        e, low, f = u + s * (half + lip), side - lip * 0.75, d + 0.25
        pts = [w.p(u, ridge, f), w.p(e, low, f), w.p(e, low, reach(low)), w.p(u, ridge, reach(ridge))]
        long = math.hypot(half + lip, ridge - low)
        laid(a, pts, [(0, long), (0, 0), (f - reach(low), 0), (f - reach(ridge), long)], TILES, (0, 0, 1))
        under = [(p[0], p[1], p[2] - 0.1) for p in pts]
        face(a, under, (0, 0, -1), CONCRETE)
        w.poly(a, [(u, ridge, f), (e, low, f), (e, low - 0.1, f), (u, ridge - 0.1, f)], CONCRETE)
        face(a, [pts[1], pts[2], under[2], under[1]], out, CONCRETE)


# ---- assembly ----

def collision(a, w):
    body, wing = bodies(w)
    for poly in (body, wing):
        a.collide_hull([(*p, z) for p in poly for z in (0.0, SOFFIT)])
    o = w['orbassano']
    a.collide_hull([(*p, EAVES) for p in offset(body, OVER, True)] + [o.p(u, 34.9, -8.3) for u in (1.5, 38.0)])


def block():
    a, w = Asset(NAME, 'Landmarks', BUDGET), walls()
    parts = dict(corner=w['front'], orbassano=w['orbassano'], gorizia=w['gorizia'], courtyard=w, ground=w, roof=w)
    for name, sides in parts.items():
        before = sum(len(f.verts) - 2 for f in a.bm.faces)
        globals()[name](a, sides)
        print('   {:10s} {:6d} tris'.format(name, sum(len(f.verts) - 2 for f in a.bm.faces) - before))
    brick = a.slot(BRICK)
    for f in a.bm.faces:  # the real bricks are thin: the texture at 60% of its size, as in via San Marino 11
        if f.material_index == brick:
            for loop in f.loops:
                loop[a.uv].uv *= 1.65
    collision(a, w)
    return a


def view(eye, yaw, pitch):
    """Camera of a photo: eye [east, south, height], degrees from east towards south, degrees up -> target, eye."""
    y, p = math.radians(yaw), math.radians(pitch)
    far = (eye[0] + 50 * math.cos(y), eye[1] + 50 * math.sin(y))
    return (*local(far), eye[2] + 50 * math.tan(p)), (*local(eye[:2]), eye[2])


VIEWS = {  # (target, eye), lens
    'Photo': (view((-519.61, 360.94, 1.6), 114.7, 3.5), 32),
    'Courtyard': (((*local((-563, 440)), 15), (*local((-548, 516)), 46)), 34),
    'Above': (((*local((-565, 437)), 20), (*local((-512, 385)), 62)), 30),
    'Orbassano': (((*local((-572, 434)), 14), (*local((-590, 380)), 9)), 24),
    'Base': (((*local((-547, 424)), 5), (*local((-531, 396)), 1.7)), 28),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    draft = 'draft' in args  # nothing is written but the pictures; `to <folder>`: where
    names = [n for n in args if n in VIEWS] or ['Photo', 'Courtyard']
    nt.reset()
    a = block()
    print('total', sum(len(f.verts) - 2 for f in a.bm.faces))
    if not draft:
        a.export()
    a.place()
    if not draft:
        nt.save('Block_Orbassano_Gorizia')
        nt.write_qa('Block_Orbassano_Gorizia', [a])
    inside = [round(C[i] - FRONT[i] * 8, 2) for i in (0, 1)]
    print('placement', json.dumps({NAME: dict(at=list(C), front=[round(v, 4) for v in FRONT], replaces=inside)}))
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(28, 0, -102))  # the sun of the photo: 7 July, 12:19
    for name in names:
        (target, eye), lens = VIEWS[name]
        nt.camera(target, eye, lens)
        folder = Path(args[args.index('to') + 1]) if 'to' in args else nt.ART / 'renders'
        nt.render(folder / 'Block_Orbassano_Gorizia_{}.jpg'.format(name), (800, 600) if draft else (1280, 960), 12 if draft else 24)


if __name__ == '__main__':
    main()
