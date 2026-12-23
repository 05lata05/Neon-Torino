"""Inalpi Arena (Palasport Olimpico, Arata Isozaki 2005), corso Sebastopoli 123: outside, foyers, stands, court (A7).

    blender --background --python art/tools/build_pala_inalpi.py       (-- View [View]: only those pictures; -- none: only the files)
    node tools/export_gltf.mjs                          (afterwards: hides the generated box, opens the ground)

What is real (sources in art/refs/README.md): the outline, 183 x 100 m, is OpenStreetMap way 41753512; the box is 12 m high
and goes 7.5 m below the street (Archweb); the raised roof 13 m in from the long sides and 9 m from the short ones, and its
10 x 27 skylights 5.4 m apart come from the aerial photos of Regione Piemonte (2010) and Geoportale Nazionale (2012). From
photos, looked at and never copied: the steel sheets pressed in relief with staggered slits, the glazed ground floor set back
under them, the bronze band between the two, the fence towards the square; inside, one ring of pale grey seats with cut corners
round the floor, the open gallery above it, four separate upper stands, the white grid of the ceiling with its lit skylights,
rows of floodlights, the hanging scoreboard, the players' tunnel in the middle of a short side; the light blue and grey court.

Invented, because no source gives it: every size inside but the 7.5 m, number and slope of the rows (11,774 seats;
the capacity that sources give goes from 12,300 to 16,600), the height of the raised roof, which slits are lit, the plan of
the foyers with their bars, cloakrooms, columns and stairs, the sector numbers, where the doors are and that they and the
gates of the fence stand open, the steps down to the court. North and south halves are alike; the floor keeps the layout for
tennis all year. Behind the closed doors (dressing rooms, offices, services) there is nothing. The name on the roof is the
arena's, in plain letters; no sponsors, no advertising, no people. A real place: scenery only, never the target of a crime.

Frame: x along the front on the square (towards the stadium), y away from the square, z = 0 the street; the pivot is the middle
of the arena. The three meshes (shell with the foyers, bowl, seats) share it. The lamps are in art/placements.json (`props`).
"""
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)
import bmesh  # noqa: E402

import nt_art as nt  # noqa: E402
from build_circolo_stampa import Frame, bar, bench, block, face, flat, sheet, span, tennis  # noqa: E402
from build_san_marino_11 import text as letters  # noqa: E402
from nt_art import Asset, Vector  # noqa: E402

SHELL, BOWL, SEATS = 'SM_Pala_Inalpi', 'SM_Pala_Inalpi_Bowl', 'SM_Pala_Inalpi_Seats'
C = (422.25, 554.37)  # pivot [east, south]
FRONT = (0.4386, -0.8987)
ALONG = (FRONT[1], -FRONT[0])  # the model's +X

STEEL, BRONZE, DARK, FLOOR = 'M_Steel_Embossed', 'M_Metal_Bronze', 'M_Panel_Dark', 'M_Floor_Resin'
CONCRETE, STONE, WHITE, PLASTER = 'M_Concrete_Stadium', 'M_Luserna_Stone', 'M_Paint_White', 'M_Plaster_White'
GREY, BLACK, GLASS, SEAT = 'M_Metal_Grey', 'M_Metal_Black', 'M_Glass_Dark', 'M_Seat_Grey'
LIGHT, TEAL, NAVY = 'M_Light_White', 'M_Paint_Teal', 'M_Paint_Blue'
COURT, COURT_IN, WOOD, ROOF = 'M_Hard_Court_Blue', 'M_Hard_Court_Grey', 'M_Wood_Bench', 'M_Asphalt_City'

HX, HY = 50.35, 92.3            # half the outline
GX, GY = HX - 2.5, HY - 2.5     # the glazing of the ground floor
F, U, LOW, WAY = 0.12, 4.2, -7.5, -6.3  # foyers, upper ring, court, walkway round the court
SLAB = 0.35                     # thickness of the upper floor
TOP, RAISED = 12.0, 16.0
X0, Y0, L0 = 17.5, 32.5, 6.0    # half the court's floor, and the legs of its cut corners
TREAD, ROWS = 0.8, 15
RISE = (F - WAY) / (ROWS + 1)
EDGE = 1.3 + ROWS * TREAD       # the bowl from the floor to the gallery
WALL = 17.5                     # between gallery and foyer (distance from the floor, like EDGE)
RING, RING2 = 14.0, 15.4        # walkway in front of the upper stands
HALLX, HALLY = 42.0, 64.0       # walls of the hall above
RISE2 = 0.42
SIDE = dict(rows=11, half=38.0, aisles=(-25.2, -12.6, 0, 12.6, 25.2))
END = dict(rows=18, half=23.0, aisles=(-13.0, 0, 13.0))
STAIR = (36.0, 39.0, 52.5, 60.6)  # one in each corner, the top at the smaller y
CORE = (20.0, 58.0, 70.0)
AISLE = 1.2
TUNNEL = 2.0                    # half width of the players' tunnel (south)
CEIL, CEIL2 = 11.6, 15.3        # over the sides, under the raised roof
MAIN_DOORS = (-12.0, -6.0, 0.0, 6.0, 12.0)
FENCE_Y = -99.5
GATES = ((-31, 4), (0, 8), (31, 4))


def text(a, body, size, at, look, mat):
    letters(a, body, size, at, look, mat, smooth=3)


def world(x, y):
    """The model's x, y -> [east, south]."""
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


# ---- the ring of the bowl: eight straight stretches, the four at the corners cut at 45 degrees ----

class Side:
    """One stretch: u along it, d away from the court."""

    def __init__(self, sx, sy):
        k = math.hypot(sx, sy)
        self.sx, self.sy, self.n = sx, sy, (sx / k, sy / k)
        self.t = (-self.n[1], self.n[0])
        self.kind = 'corner' if sx and sy else 'side' if sx else 'end'
        self.o = (X0 * sx, Y0 * sy) if self.kind != 'corner' else ((X0 - L0 / 2) * sx, (Y0 - L0 / 2) * sy)

    def p(self, u, d):
        return self.o[0] + self.n[0] * d + self.t[0] * u, self.o[1] + self.n[1] * d + self.t[1] * u

    def half(self, d):
        leg = L0 + d * (2 - math.sqrt(2))
        return {'side': Y0 + d - leg, 'end': X0 + d - leg, 'corner': leg / math.sqrt(2)}[self.kind]

    def rect(self, u0, u1, d0, d1):
        return [self.p(u0, d0), self.p(u1, d0), self.p(u1, d1), self.p(u0, d1)]


SIDES = [Side(*s) for s in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))]
AISLES = {'side': (-21.0, -10.5, 0.0, 10.5, 21.0), 'end': (-7.0, 7.0), 'corner': (0.0,)}
PORTALS = {'side': (-21.0, 0.0, 21.0), 'end': (-9.0, 9.0), 'corner': (0.0,)}


def ring(d):
    """The cut rectangle at distance d from the court's floor, counterclockwise."""
    x, y, leg = X0 + d, Y0 + d, L0 + d * (2 - math.sqrt(2))
    return [(x, -y + leg), (x, y - leg), (x - leg, y), (-x + leg, y), (-x, y - leg), (-x, -y + leg), (-x + leg, -y), (x - leg, -y)]


def rect(x, y):
    return [(-x, -y), (x, -y), (x, y), (-x, y)]


def stair_ring(sx, sy):
    x0, x1, y0, y1 = STAIR
    return [(sx * x0, sy * y0), (sx * x1, sy * y0), (sx * x1, sy * y1), (sx * x0, sy * y1)]


CORNERS = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]


def prism(a, pts, z0, z1):
    """Collision only: an upright shape over a convex outline."""
    a.collide_hull([(*p, z) for p in pts for z in (z0, z1)])


def rail(a, p, q, z, h=1.05, solid=True):
    """Steel posts with four rails."""
    d = math.dist(p, q)
    if d < 0.15:
        return
    n = max(1, round(d / 1.8))
    for i in range(n + 1):
        t = i / n
        a.box((0.05, 0.05, h), (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z + h / 2), GREY)
    for k, w in ((0.25, 0.025), (0.5, 0.025), (0.75, 0.025), (h, 0.06)):
        bar(a, p, q, z + k - w, z + k, w, GREY)
    if solid:
        bar(a, p, q, z, z + h, 0.1, None, True)


def gaps(half, cuts):
    """The stretches of -half..half left by the cuts (centre, width)."""
    out, s = [], -half
    for c, w in sorted(cuts) + [(half + 1e3, 2e3)]:
        if c - w / 2 - s > 0.05:
            out.append((s, min(half, c - w / 2)))
        s = c + w / 2
    return [(u, v) for u, v in out if v - u > 0.05]


# ---- stands ----

def stand(a, seats, p, half, rows, d0, z0, rise, aisles, tunnel=False, back=0.0):
    """Rows of a stand: treads, risers, half steps in the aisles, seats, collision.
    p(u, d) -> x, y; half(d); row i lies at d0 + TREAD * i, height z0 + rise * (i + 1)."""
    o, n0 = p(0, 0), p(0, 1)
    out = (n0[0] - o[0], n0[1] - o[1])
    look = (-out[0], -out[1], 0)

    def cut(i):
        return tunnel and z0 + rise * (i + 1) < LOW + 2.9

    def spans(d, i):
        return [(-half(d), -TUNNEL), (TUNNEL, half(d))] if cut(i) else [(-half(d), half(d))]
    first = next(i for i in range(rows) if not cut(i))
    for i in range(rows):
        d, z = d0 + TREAD * i, z0 + rise * (i + 1)
        e = d + TREAD + (back if i == rows - 1 else 0)
        for (u0, u1), (v0, v1) in zip(spans(d, i), spans(e, i)):
            flat(a, [p(u0, d), p(u1, d), p(v1, e), p(v0, e)], z, CONCRETE)
            face(a, [(*p(u0, d), z - rise), (*p(u1, d), z - rise), (*p(u1, d), z), (*p(u0, d), z)], look, CONCRETE)
        for c in aisles:
            if cut(i) and abs(c) < TUNNEL:
                continue
            u0, u1, m = c - AISLE / 2, c + AISLE / 2, z - rise / 2
            flat(a, [p(u0, d - 0.4), p(u1, d - 0.4), p(u1, d), p(u0, d)], m, CONCRETE)
            face(a, [(*p(u0, d - 0.4), m - rise / 2), (*p(u1, d - 0.4), m - rise / 2), (*p(u1, d - 0.4), m), (*p(u0, d - 0.4), m)], look, CONCRETE)
            for u, s in ((u0, -1), (u1, 1)):
                side = p(s, 0)[0] - o[0], p(s, 0)[1] - o[1], 0
                face(a, [(*p(u, d - 0.4), m - rise / 2), (*p(u, d), m - rise / 2), (*p(u, d), m), (*p(u, d - 0.4), m)], side, CONCRETE)
            flat(a, [p(u0 + 0.05, d + 0.02), p(u1 - 0.05, d + 0.02), p(u1 - 0.05, d + 0.06), p(u0 + 0.05, d + 0.06)], z + 0.004, 'M_Road_Paint_White')
        cuts = [(c, AISLE) for c in aisles] + ([(0, 2 * TUNNEL + 0.6)] if cut(i) else [])
        for u0, u1 in gaps(half(d) - 0.35, cuts):
            n = int((u1 - u0) / 0.5)
            for k in range(n):
                u = (u0 + u1) / 2 + (k - (n - 1) / 2) * 0.5
                seats.append((*p(u, d), z, out))
    # collision: one slope under all the steps, a higher one over the seats (one walks only in the aisles)
    slope = rise / TREAD
    dz, end = d0 + rows * TREAD, z0 + rise * rows

    def zat(d):
        return z0 + slope * (d - d0) + 0.25
    base = z0 - 1.0
    d1, flat_at = d0 - 0.25 / slope, dz - 0.25 / slope

    def wedge(u0, u1, da, db, lift=0.0, low=None):
        pts = []
        for d in (da, db):
            h = half(d)
            for u in (max(-h, u0), min(h, u1)):
                pts += [(*p(u, d), zat(d) + lift), (*p(u, d), base if low is None else low)]
        a.collide_hull(pts)
    if tunnel:
        dt = d0 + TREAD * first
        wedge(-99, -TUNNEL, d1, dz + 0.05)
        wedge(TUNNEL, 99, d1, dz + 0.05)
        wedge(-TUNNEL, TUNNEL, dt, dz + 0.05, low=z0 + rise * first)
        prism(a, [p(-TUNNEL, dt - 0.1), p(TUNNEL, dt - 0.1), p(TUNNEL, dt + 0.1), p(-TUNNEL, dt + 0.1)], z0 + rise * first, z0 + rise * first + 1.4)
    else:
        wedge(-99, 99, d1, flat_at if back else dz + 0.05)  # 5 cm into the next floor: no seam to fall through
    if back:
        pts = [p(-half(dz), flat_at - 0.05), p(half(dz), flat_at - 0.05), p(half(dz), dz + back), p(-half(dz), dz + back)]
        prism(a, pts, base, end)
    marks = sorted([(c, AISLE) for c in aisles] + ([(0, 2 * TUNNEL + 0.2)] if tunnel else []))
    edges = [-99.0] + [v for c, w in marks for v in (c - w / 2 - 0.05, c + w / 2 + 0.05)] + [99.0]
    for u0, u1 in zip(edges[::2], edges[1::2]):
        wedge(u0, u1, d0 + 0.25, dz - 0.05, 0.65)
    if tunnel:
        wedge(-TUNNEL - 0.1, TUNNEL + 0.1, d0 + TREAD * first + 0.25, dz - 0.05, 0.65, low=z0 + rise * first)


def chairs(a, seats):
    """All the seats in one go: pan, front lip, two sides of the back."""
    b = bmesh.new()
    for x, y, z, n in seats:
        t = (-n[1] * 0.225, n[0] * 0.225)

        def v(s, d, h):
            return b.verts.new((x + n[0] * d + t[0] * s, y + n[1] * d + t[1] * s, z + h))
        for q in (((-1, 0.36, 0.42), (-1, 0.72, 0.40), (1, 0.72, 0.40), (1, 0.36, 0.42)),
                  ((-1, 0.36, 0.30), (-1, 0.36, 0.42), (1, 0.36, 0.42), (1, 0.36, 0.30)),
                  ((-1, 0.70, 0.38), (-1, 0.77, 0.80), (1, 0.77, 0.80), (1, 0.70, 0.38)),
                  ((1, 0.74, 0.30), (1, 0.79, 0.80), (-1, 0.79, 0.80), (-1, 0.74, 0.30))):
            b.faces.new([v(*c) for c in q])
    a._add(b, SEAT, smooth=False)


def lower_ring(a, seats):
    """Court floor, walkway with its rail, 15 rows, steps down to the court, players' tunnel."""
    sheet(a, [ring(0)], LOW, FLOOR)
    a.collide((2 * X0 + 4, 2 * Y0 + 28, 0.4), (0, 6, LOW - 0.2))
    for s in SIDES:
        south = s.kind == 'end' and s.sy > 0
        stand(a, seats, s.p, s.half, ROWS, 1.3, WAY, RISE, AISLES[s.kind], tunnel=south)
        holes = [(0, 2.0)] if s.kind == 'corner' else [(0, 2 * TUNNEL)] if south else []
        for u0, u1 in gaps(s.half(0), holes if south else []):
            face(a, [(*s.p(u0, 0), LOW), (*s.p(u1, 0), LOW), (*s.p(u1, 0), WAY), (*s.p(u0, 0), WAY)], (-s.n[0], -s.n[1], 0), DARK)
            v0, v1 = (u0 if abs(u0) <= TUNNEL else -s.half(1.3)), (u1 if abs(u1) <= TUNNEL else s.half(1.3))
            flat(a, [s.p(u0, 0), s.p(u1, 0), s.p(v1, 1.3), s.p(v0, 1.3)], WAY, CONCRETE)
            prism(a, [s.p(u0, 0), s.p(u1, 0), s.p(v1, 1.4), s.p(v0, 1.4)], LOW, WAY)
        for u0, u1 in gaps(s.half(0.06), holes):
            rail(a, s.p(u0, 0.06), s.p(u1, 0.06), WAY)
        if s.kind == 'corner':
            n = 6
            for i in range(n):
                block(a, s.rect(-1, 1, -0.3 * (i + 1), -0.3 * i), LOW, WAY - (WAY - LOW) * (i + 1) / (n + 1), CONCRETE, solid=False)
            a.collide_hull([(*s.p(u, d), z) for u in (-1, 1) for d, z in ((0, LOW), (0, WAY), (-2.1, LOW), (-2.1, LOW + 0.02))])
            for u in (-1.03, 1.03):
                a.tube([(*s.p(u, 0.05), WAY + 1.0), (*s.p(u, -2.0), LOW + 1.0), (*s.p(u, -2.0), LOW)], 0.025, GREY, seg=6)
    # the tunnel
    s = SIDES[2]
    first = next(i for i in range(ROWS) if WAY + RISE * (i + 1) >= LOW + 2.9)
    lid, dl, end = WAY + RISE * first, 1.3 + TREAD * first, EDGE - 0.6
    for u, k in ((-TUNNEL, 1), (TUNNEL, -1)):
        look = (s.t[0] * k, s.t[1] * k, 0)
        d, z = 0.0, WAY
        for i in range(first + 1):
            e = 1.3 + TREAD * i
            face(a, [(*s.p(u, d), LOW), (*s.p(u, e), LOW), (*s.p(u, e), z), (*s.p(u, d), z)], look, PLASTER)
            d, z = e, WAY + RISE * (i + 1)
        face(a, [(*s.p(u, dl), LOW), (*s.p(u, end), LOW), (*s.p(u, end), lid), (*s.p(u, dl), lid)], look, PLASTER)
        prism(a, [s.p(u, 1.3), s.p(u - 0.3 * k, 1.3), s.p(u - 0.3 * k, end), s.p(u, end)], LOW, lid)
        for q0, q1, z0, z1 in ((0, 1.3, WAY, WAY), (1.3, dl, WAY + 0.2, lid)):
            a.tube([(*s.p(u - 0.08 * k, q0), z0 + 1.0), (*s.p(u - 0.08 * k, q1), z1 + 1.0)], 0.03, GREY, seg=6)
        bar(a, s.p(u - 0.05 * k, 0), s.p(u - 0.05 * k, 1.35), WAY, WAY + 1.0, 0.1, None, True)
    flat(a, s.rect(-TUNNEL, TUNNEL, 0, end), LOW, FLOOR)
    flat(a, s.rect(-TUNNEL, TUNNEL, dl, end), lid, WHITE, down=True)
    face(a, [(*s.p(-TUNNEL, end), LOW), (*s.p(TUNNEL, end), LOW), (*s.p(TUNNEL, end), lid), (*s.p(-TUNNEL, end), lid)], (0, -1, 0), PLASTER)
    bar(a, s.p(-TUNNEL, end + 0.1), s.p(TUNNEL, end + 0.1), LOW, lid, 0.2, None, True)
    for u in (-0.62, 0.62):
        bar(a, s.p(u - 0.6, end - 0.03), s.p(u + 0.6, end - 0.03), LOW + 0.02, LOW + 2.3, 0.05, NAVY)
    for d in (6.5, 9.5, 12.0):
        flat(a, s.rect(-0.6, 0.6, d - 0.08, d + 0.08), lid - 0.01, LIGHT, down=True)


def upper_ring(a, seats):
    """Upper floor in the hall, its edge and rails, four stands, walls, ceiling."""
    sheet(a, [rect(HALLX, HALLY), ring(RING)] + [stair_ring(*c) for c in CORNERS], U, FLOOR)
    for p, q in zip(ring(RING), ring(RING)[1:] + ring(RING)[:1]):
        bar(a, p, q, U - SLAB - 0.15, U + 0.06, 0.16, WHITE)
        rail(a, p, q, U + 0.06)
    lit = ring(RING - 0.09)
    for p, q in zip(lit, lit[1:] + lit[:1]):
        bar(a, p, q, U - 0.2, U - 0.12, 0.02, LIGHT)
    # collision of the slab: along the sides, across the ends round the stairs, the corners
    y0, x1 = ring(RING)[1][1], ring(RING)[2][0]
    sx0, sx1, sy0, sy1 = STAIR
    for s in (-1, 1):
        prism(a, [(s * (X0 + RING), -y0), (s * HALLX, -y0), (s * HALLX, y0), (s * (X0 + RING), y0)], U - SLAB, U)
        span(a, (-sx0, sx0), sorted((s * (Y0 + RING - 0.02), s * HALLY)), (U - SLAB, U), None, True)
        for k in (-1, 1):
            prism(a, [(k * (X0 + RING), s * y0), (k * HALLX, s * y0), (k * HALLX, s * (Y0 + RING)), (k * x1, s * (Y0 + RING))], U - SLAB, U)
            for xs, ys in (((sx0, sx1), (Y0 + RING, sy0)), ((sx0, sx1), (sy1, HALLY)), ((sx1, HALLX), (Y0 + RING, HALLY))):
                span(a, sorted((k * xs[0], k * xs[1])), sorted((s * ys[0], s * ys[1])), (U - SLAB, U), None, True)
    for s in (SIDES[0], SIDES[2], SIDES[4], SIDES[6]):
        form = SIDE if s.kind == 'side' else END
        depth = (HALLX - X0 if s.kind == 'side' else HALLY - Y0) - RING2 - form['rows'] * TREAD
        stand(a, seats, s.p, lambda d, h=form['half']: h, form['rows'], RING2, U, RISE2, form['aisles'], back=depth)
        for u, k in ((-form['half'], -1), (form['half'], 1)):
            for i in range(form['rows']):
                d, z = RING2 + TREAD * i, U + RISE2 * (i + 1)
                e = d + TREAD + (depth if i == form['rows'] - 1 else 0)
                face(a, [(*s.p(u, d), U), (*s.p(u, e), U), (*s.p(u, e), z), (*s.p(u, d), z)], (s.t[0] * k, s.t[1] * k, 0), CONCRETE)
            v, top = u - 0.06 * k, U + RISE2 * form['rows']
            far = RING2 + TREAD * form['rows']
            for h in (0.55, 1.0):
                a.tube([(*s.p(v, RING2 + 0.1), U + h), (*s.p(v, far), top + h)], 0.025, GREY, seg=5)
            for i in range(0, form['rows'] + 1, 2):
                z = U + RISE2 * i
                a.box((0.04, 0.04, 1.0 + RISE2), (*s.p(v, RING2 + TREAD * i + 0.1), z + 0.5), GREY)
            bar(a, s.p(v, far - 0.8), s.p(v, far + depth), top, top + 1.05, 0.1, GREY if depth > 1 else None, True)
    for c in CORNERS:  # rails round the stairs
        x0, x1, y0, y1 = STAIR
        for p, q in (((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1))):
            rail(a, (c[0] * (p[0] + (-0.08 if p[0] == x0 and q[0] == x0 else 0.08 if q[0] == x1 and p[0] == x1 else 0)), c[1] * (p[1] + (0.08 if p[1] == q[1] else 0))),
                 (c[0] * (q[0] + (-0.08 if p[0] == x0 and q[0] == x0 else 0.08 if q[0] == x1 and p[0] == x1 else 0)), c[1] * (q[1] + (0.08 if p[1] == q[1] else 0))), U)
    # walls
    rx = 37.0
    for s in (-1, 1):
        face(a, [(s * HALLX, -HALLY, U), (s * HALLX, HALLY, U), (s * HALLX, HALLY, CEIL), (s * HALLX, -HALLY, CEIL)], (-s, 0, 0), DARK)
        face(a, [(-HALLX, s * HALLY, U), (HALLX, s * HALLY, U), (HALLX, s * HALLY, CEIL), (-HALLX, s * HALLY, CEIL)], (0, -s, 0), DARK)
        face(a, [(-rx, s * HALLY, CEIL), (rx, s * HALLY, CEIL), (rx, s * HALLY, CEIL2), (-rx, s * HALLY, CEIL2)], (0, -s, 0), DARK)
        face(a, [(s * rx, -HALLY, CEIL), (s * rx, HALLY, CEIL), (s * rx, HALLY, CEIL2), (s * rx, -HALLY, CEIL2)], (-s, 0, 0), DARK)
        flat(a, [(s * rx, -HALLY), (s * HALLX, -HALLY), (s * HALLX, HALLY), (s * rx, HALLY)], CEIL, DARK, down=True)
        span(a, sorted((s * HALLX, s * (HALLX + 0.4))), (-HALLY, HALLY), (U, CEIL), None, True)
        span(a, (-HALLX, HALLX), sorted((s * HALLY, s * (HALLY + 0.4))), (U, CEIL), None, True)
        for k in (-1, 1):  # closed doors on the corner floors
            span(a, sorted((k * 30.0, k * 32.4)), sorted((s * HALLY, s * (HALLY - 0.05))), (U, U + 2.3), GREY)
            text(a, 'USCITA', 0.28, (k * 31.2, s * (HALLY - 0.07), U + 2.6), (0, -s, 0), 'M_Light_Green')
    flat(a, rect(rx, HALLY), CEIL2, DARK, down=True)


def ceiling(a):
    """White steel grid with its trusses, lit skylights, two catwalks with floodlights, scoreboard."""
    ys = [5.4 * (i - 11) for i in range(23)]
    xs = [5.4 * (i - 6) for i in range(13)]
    for y in ys:
        span(a, (-37, 37), (y - 0.07, y + 0.07), (13.9, 14.1), WHITE)
        for i in range(14):
            x = -37 + 74 * i / 14
            z = (14.0, 15.25) if i % 2 else (15.25, 14.0)
            a.tube([(x, y, z[0]), (x + 74 / 14, y, z[1])], 0.05, WHITE, seg=4)
    for x in xs:
        span(a, (x - 0.06, x + 0.06), (-HALLY, HALLY), (13.95, 14.08), WHITE)
    for y in ys[:-1]:
        for i in range(10):
            x = 5.4 * (i - 4.5)
            flat(a, [(x - 0.45, y + 2.25), (x + 0.45, y + 2.25), (x + 0.45, y + 3.15), (x - 0.45, y + 3.15)], CEIL2 - 0.02, LIGHT, down=True)
    for s in (-1, 1):
        x = s * 23.0
        span(a, (x - 0.5, x + 0.5), (-54, 54), (12.9, 12.96), GREY)
        for e in (-0.5, 0.5):
            for h in (0.5, 1.0):
                span(a, (x + e - 0.02, x + e + 0.02), (-54, 54), (12.94 + h, 12.98 + h), GREY)
        for i in range(37):
            y = -54 + 3 * i
            a.box((0.45, 0.6, 0.35), (x - s * 0.75, y, 12.75), BLACK, rot=(0, s * 35, 0))
            a.box((0.38, 0.5, 0.02), (x - s * (0.75 + 0.105), y, 12.60), LIGHT, rot=(0, s * 35, 0))
    # scoreboard
    span(a, (-2.6, 2.6), (-2.6, 2.6), (8.2, 11.6), BLACK, bevel=0.05)
    for sx, sy in CORNERS:
        a.cyl(0.03, 2.4, (sx * 2.3, sy * 2.3, 12.8), BLACK, seg=5)
    for look in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        t = (-look[1], look[0])

        def at(u, z, o=2.66):
            return look[0] * o + t[0] * u, look[1] * o + t[1] * u, z
        face(a, [at(-2.35, 8.5, 2.62), at(2.35, 8.5, 2.62), at(2.35, 11.3, 2.62), at(-2.35, 11.3, 2.62)], look, 'M_Display')
        text(a, 'TORINO', 0.75, at(0, 10.6), look, LIGHT)
        text(a, '6 - 4', 0.95, at(0, 9.6), look, LIGHT)
        text(a, '20:06', 0.5, at(0, 8.8), look, 'M_GTT_Yellow')


def court(a):
    """The court as for the tennis finals, without any sponsor: blue floor, grey court, low boards, benches."""
    flat(a, rect(10.4, 20.0), LOW + 0.012, COURT)
    flat(a, rect(5.485, 11.885), LOW + 0.018, COURT_IN)
    tennis(a, Frame(0, 0, 90), LOW + 0.022)
    for s in (-1, 1):
        for p, q in (((s * 10.5, -18.0), (s * 10.5, 18.0)), ((-8.4, s * 20.1), (8.4, s * 20.1))):
            bar(a, p, q, LOW, LOW + 0.95, 0.12, NAVY, True)
    for x, y in ((-10.0, 19.6), (10.0, -19.6)):
        a.box((0.5, 0.5, 0.9), (x, y, LOW + 0.45), WHITE)


# ---- the shell and the ground floor ----

def foyer(a):
    """Floor, ceiling, gallery wall with its portals, core blocks, columns, stairs, lamps."""
    steps = [ring(EDGE), rect(GX, GY)]
    sheet(a, steps[::-1], F, FLOOR)
    sheet(a, [rect(HX, HY), rect(GX, GY)], F, STONE)
    for p, q in zip(rect(HX, HY), rect(HX, HY)[1:] + rect(HX, HY)[:1]):
        out = (p[0] + q[0], p[1] + q[1], 0)
        face(a, [(*p, -0.1), (*q, -0.1), (*q, F), (*p, F)], out, STONE)
    e = ring(EDGE)
    y0, x1 = e[1][1], e[2][0]
    for s in (-1, 1):
        span(a, sorted((s * (X0 + EDGE), s * HX)), (-y0, y0), (-0.5, F), None, True)
        span(a, (-HX, HX), sorted((s * (Y0 + EDGE - 0.02), s * HY)), (-0.5, F), None, True)
        for k in (-1, 1):
            prism(a, [(k * (X0 + EDGE), s * y0), (k * HX, s * y0), (k * HX, s * (Y0 + EDGE)), (k * x1, s * (Y0 + EDGE))], -0.5, F)
    sheet_down(a, [rect(HX, HY), ring(RING)] + [stair_ring(*c) for c in CORNERS], U - SLAB, PLASTER)
    number = 101
    for s in SIDES:
        cuts = [(c, AISLE) for c in AISLES[s.kind]]
        for u0, u1 in gaps(s.half(EDGE + 0.06), cuts):  # rail of the gallery, open at the aisles
            rail(a, s.p(u0, EDGE + 0.06), s.p(u1, EDGE + 0.06), F)
        half, doors = s.half(WALL + 0.15), [(c, 2.8) for c in PORTALS[s.kind]]
        for u0, u1 in gaps(half, doors):
            bar(a, s.p(u0, WALL + 0.15), s.p(u1, WALL + 0.15), F, U - SLAB, 0.3, CONCRETE, True)
        for c, w in doors:
            bar(a, s.p(c - w / 2, WALL + 0.15), s.p(c + w / 2, WALL + 0.15), 2.9, U - SLAB, 0.3, CONCRETE, True)
            for u in (c - w / 2 + 0.04, c + w / 2 - 0.04):
                bar(a, s.p(u, WALL - 0.03), s.p(u, WALL + 0.33), F, 2.9, 0.08, TEAL)
            bar(a, s.p(c - w / 2, WALL + 0.15), s.p(c + w / 2, WALL + 0.15), 2.84, 2.92, 0.36, TEAL)
            for d, look, dd in ((WALL + 0.33, s.n, 0.05), (WALL - 0.03, (-s.n[0], -s.n[1]), -0.05)):
                bar(a, s.p(c - 0.9, d), s.p(c + 0.9, d), 3.05, 3.65, 0.06, BLACK)
                text(a, str(number), 0.42, (*s.p(c, d + dd), 3.35), (*look, 0), LIGHT)
            number += 1
    for s in (-1, 1):  # cloakrooms and bars under the upper stands of the short sides
        x, ya, yb = CORE
        lo, hi = sorted((s * ya, s * yb))
        span(a, (-x, x), (lo, hi), (F, U - SLAB), PLASTER, True)
        front = s * yb
        for c in (-10.0, 10.0):
            span(a, (c - 6, c + 6), sorted((front, front + s * 0.04)), (F + 0.95, 2.9), DARK)
            for z in (1.7, 2.2):
                span(a, (c - 5.8, c + 5.8), sorted((front, front + s * 0.3)), (z, z + 0.04), WOOD)
                for i in range(22):
                    a.cyl(0.04, 0.26, (c - 5.5 + 0.52 * i, front + s * 0.16, z + 0.17), (GLASS, TEAL, BRONZE, 'M_Metal_DarkGreen')[i % 4], seg=6)
            span(a, (c - 6, c + 6), sorted((front + s * 1.5, front + s * 2.2)), (F, F + 1.05), WOOD, True)
            span(a, (c - 6.1, c + 6.1), sorted((front + s * 1.4, front + s * 2.3)), (F + 1.05, F + 1.11), GREY)
            span(a, (c - 6, c + 6), sorted((front + s * 1.6, front + s * 1.75)), (3.0, 3.6), BLACK)
            text(a, 'BAR', 0.45, (c, front + s * (1.6 if s < 0 else 1.75) + s * 0.02 - (0.15 if s < 0 else 0), 3.3), (0, s, 0), LIGHT)
        back = s * ya
        for c, label in ((-14.0, 'GUARDAROBA'), (0.0, 'WC DONNE'), (14.0, 'WC UOMINI')):
            for u in (-0.55, 0.55):
                span(a, (c + u - 0.5, c + u + 0.5), sorted((back, back - s * 0.05)), (F, F + 2.2), TEAL)
            text(a, label, 0.32, (c, back - s * 0.03, 2.75), (0, -s, 0), BLACK)
    for x, y in columns():
        a.cyl(0.35, U - SLAB - F, (x, y, (U - SLAB + F) / 2), CONCRETE, seg=16, cap=False)
        a.collide((0.62, 0.62, U - SLAB - F), (x, y, (U - SLAB + F) / 2))
    x0, x1, y0, y1 = STAIR
    n = 24
    for sx, sy in CORNERS:
        for i in range(n):
            t = (y1 - y0) / n
            z = F + (U - F) * (i + 1) / n
            ya, yb = y1 - t * (i + 1), y1 - t * i
            span(a, sorted((sx * x0, sx * x1)), sorted((sy * ya, sy * yb)), (max(F, z - 0.45), z), CONCRETE)
        a.collide_hull([(sx * x, sy * y, z) for x in (x0, x1) for y, z in ((y1 + 0.3, F - 0.1), (y1 + 0.3, F), (y0, U), (y0, U - 0.5))])
        for x in (x0 + 0.06, x1 - 0.06):
            for h in (0.5, 1.0):
                a.tube([(sx * x, sy * y1, F + h), (sx * x, sy * y0, U + h)], 0.025, GREY, seg=6)
            for i in range(9):
                f = i / 8
                a.box((0.04, 0.04, 1.0), (sx * x, sy * (y1 + (y0 - y1) * f), F + (U - F) * f + 0.5), GREY)
        for x in (x0, x1):  # nobody falls off the side, or walks into it from below
            a.collide_hull([(sx * (x + e), sy * y, z) for e in (-0.05, 0.05) for y, z in ((y1, F), (y1, F + 1.0), (y0, U + 1.0), (y0, F))])
    for x, y, along in lamps():
        w, d = (1.5, 0.16) if along == 'x' else (0.16, 1.5)
        span(a, (x - w, x + w) if along == 'x' else (x - w / 2, x + w / 2), (y - d / 2, y + d / 2) if along == 'x' else (y - d, y + d), (U - SLAB - 0.04, U - SLAB - 0.005), LIGHT)
    for s in (-1, 1):
        for y in (-32, -16, 16, 32):
            bench(a, Frame(s * 39.6, y, 90), 0, 0, F, 2.4)
        for x in (-30, 30):
            bench(a, Frame(x, s * 80, 0), 0, 0, F, 2.4)


def sheet_down(a, rings, z, mat):
    from mathutils.geometry import tessellate_polygon
    pts = [p for r in rings for p in r]
    for t in tessellate_polygon([[Vector((*p, 0)) for p in r] for r in rings]):
        flat(a, [pts[i] for i in t], z, mat, down=True)


def columns():
    out = [(s * 41.5, 10.8 * k) for s in (-1, 1) for k in range(-4, 5) if k]
    for s in (-1, 1):
        out += [(x, s * y) for x in (-41.5, -27, 27, 41.5) for y in (54.5, 65.5, 76)]
        out += [(x, s * 78) for x in (-15, 15)]
    return out


def lamps():
    """Strips of light in the ceiling: x, y, direction."""
    out = [(s * x, 8.0 * k, 'y') for s in (-1, 1) for x in (33.0, 38.5, 44.5) for k in range(-4, 5)]
    for s in (-1, 1):
        out += [(9.0 * k, s * y, 'x') for k in range(-5, 6) for y in (54.0, 76.0, 82.0, 87.0) if abs(k) < 5 or y > 60]
        out += [(9.0 * k, s * 48.0, 'x') for k in (-1, 0, 1)]
        out += [(x, s * 91.1, 'x') for x in (-40, -24, -8, 8, 24, 40)]
    return out


def glazing(a, p, q, doors):
    """Steel frames all along one side; doors: middle of each double door. The panes are left out: one sees through."""
    d = math.dist(p, q)
    u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
    out = (u[1], -u[0])
    top = U - SLAB

    def at(s, o=0.0):
        return p[0] + u[0] * s + out[0] * o, p[1] + u[1] * s + out[1] * o
    mid = d / 2
    cuts = sorted((mid + c - 1.3, mid + c + 1.3) for c in doors)
    s = 0.0
    for b, e in cuts + [(d, d)]:
        n = max(1, round((b - s) / 3.2))
        for i in range(n + 1):
            x = s + (b - s) * i / n
            bar(a, at(x - 0.05), at(x + 0.05), F, top, 0.16, GREY)
        for z, h in ((F, 0.12), (2.6, 0.08), (top - 0.12, 0.12)):
            bar(a, at(s), at(b), z, z + h, 0.12, GREY)
        bar(a, at(s), at(b), F, top, 0.16, None, True)
        if e > b:
            bar(a, at(b), at(e), 2.6, 2.72, 0.16, GREY)
            bar(a, at(b), at(e), top - 0.12, top, 0.12, GREY)
            bar(a, at(b), at(e), 2.6, top, 0.16, None, True)
            for x in (b + 0.03, e - 0.03):  # the two leaves, open outwards
                for z in (F + 0.03, F + 1.0, 2.5):
                    bar(a, at(x, 0.08), at(x, 1.3), z, z + 0.07, 0.05, GREY)
                for o in (0.08, 1.27):
                    bar(a, at(x - 0.025, o), at(x + 0.025, o), F + 0.03, 2.57, 0.05, GREY)
        s = e


def outside(a):
    rnd = random.Random(2006)
    low, band = U - SLAB, 4.7
    corners = rect(HX, HY)
    for p, q in zip(corners, corners[1:] + corners[:1]):
        d = math.dist(p, q)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        out = (u[1], -u[0])

        def at(s, z, o=0.0):
            return p[0] + u[0] * s + out[0] * o, p[1] + u[1] * s + out[1] * o, z
        face(a, [at(0, band), at(d, band), at(d, TOP), at(0, TOP)], (*out, 0), STEEL)
        bar(a, at(-0.12, 0, 0.0)[:2], at(d + 0.12, 0, 0.0)[:2], low, band, 0.24, BRONZE)
        bar(a, at(-0.1, 0, -0.1)[:2], at(d + 0.1, 0, -0.1)[:2], TOP, TOP + 0.35, 0.4, GREY)
        bar(a, at(0, 0, -0.2)[:2], at(d, 0, -0.2)[:2], low, TOP + 0.3, 0.4, None, True)
        for row in range(6):  # the slits, staggered
            z = 5.35 + 1.1 * row
            s = 1.6 + (row * 2.9) % 7.4
            while s < d - 3.2:
                w, x = 2.1, s + rnd.uniform(-0.5, 0.5)
                pane = TEAL if rnd.random() < 0.07 else GLASS
                face(a, [at(x, z, 0.02), at(x + w, z, 0.02), at(x + w, z + 0.42, 0.02), at(x, z + 0.42, 0.02)], (*out, 0), pane)
                for h0, h1 in ((z - 0.05, z), (z + 0.42, z + 0.47)):
                    bar(a, at(x - 0.04, 0, 0.05)[:2], at(x + w + 0.04, 0, 0.05)[:2], h0, h1, 0.1, GREY)
                s += 7.4
    rx, ry = HX - 13.0, HY - 9.0
    sheet(a, [rect(HX, HY), rect(rx, ry)], TOP, ROOF)
    for p, q in zip(rect(rx, ry), rect(rx, ry)[1:] + rect(rx, ry)[:1]):
        face(a, [(*p, TOP), (*q, TOP), (*q, RAISED), (*p, RAISED)], (p[0] + q[0], p[1] + q[1], 0), DARK)
        bar(a, p, q, RAISED - 0.1, RAISED + 0.3, 0.3, GREY)
    sheet(a, [rect(rx, ry)], RAISED, ROOF)
    for i in range(10):
        for k in range(27):
            a.box((0.95, 0.95, 0.4), (5.4 * (i - 4.5), 5.4 * (k - 13), RAISED + 0.2), WHITE)
    for o, look in (((-14.0, -ry + 0.4), (0, -1)), ((rx - 0.4, -58.0), (1, 0))):  # the name stands on the edge of the raised roof
        t = (-look[1], look[0])
        text(a, 'INALPI ARENA', 3.0, (o[0] + look[0] * 0.1, o[1] + look[1] * 0.1, RAISED + 2.0), (*look, 0), LIGHT)
        ends = [(o[0] + t[0] * u - look[0] * 0.02, o[1] + t[1] * u - look[1] * 0.02) for u in (-11.5, 11.5)]
        bar(a, *ends, RAISED + 0.35, RAISED + 3.65, 0.08, DARK)  # a dark board: white letters are lost against the sky
        for i in range(8):
            u = -10.5 + 3 * i
            a.box((0.08, 0.08, 3.4), (o[0] + t[0] * u - look[0] * 0.12, o[1] + t[1] * u - look[1] * 0.12, RAISED + 1.7), BLACK)
    glazing(a, (-GX, -GY), (GX, -GY), MAIN_DOORS)
    glazing(a, (GX, -GY), (GX, GY), (-62, 0, 62))
    glazing(a, (GX, GY), (-GX, GY), (-25, 25))
    glazing(a, (-GX, GY), (-GX, -GY), (-62, 0, 62))
    text(a, 'INGRESSO', 0.5, (0, -HY - 0.14, 4.27), (0, -1, 0), LIGHT)


def fence(a):
    """Towards the square: pale steel bars 2.6 m high, three open gates."""
    x0, x1, h = -57.8, 50.0, 2.6
    s = x0
    for c, w in list(GATES) + [(x1 + 1, 2)]:
        e = c - w / 2
        n = max(1, round((e - s) / 2.7))
        for i in range(n + 1):
            a.box((0.08, 0.08, h), (s + (e - s) * i / n, FENCE_Y, h / 2), GREY)
        for z in (0.18, 1.3, h - 0.1):
            span(a, (s, e), (FENCE_Y - 0.02, FENCE_Y + 0.02), (z, z + 0.05), GREY)
        for i in range(int((e - s) / 0.15)):
            a.cyl(0.011, h - 0.3, (s + 0.15 * (i + 0.5), FENCE_Y, h / 2), GREY, seg=4, cap=False)
        span(a, (s, e), (FENCE_Y - 0.06, FENCE_Y + 0.06), (0, h), None, True)
        s = c + w / 2
        if s < x1:
            for x, k in ((e, 1), (s, -1)):  # the leaves, folded in
                span(a, (x - 0.03, x + 0.03), (FENCE_Y, FENCE_Y + w / 2 - 0.1), (0.12, 0.18), GREY)
                span(a, (x - 0.03, x + 0.03), (FENCE_Y, FENCE_Y + w / 2 - 0.1), (h - 0.12, h - 0.06), GREY)
                for i in range(int(w / 2 / 0.15)):
                    a.cyl(0.011, h - 0.2, (x, FENCE_Y + 0.12 + 0.15 * i, h / 2), GREY, seg=4, cap=False)
                span(a, (x - 0.05, x + 0.05), (FENCE_Y, FENCE_Y + w / 2 - 0.1), (0, h), None, True)


def lights():
    """[east, south, height, candelas, reach]."""
    out = []

    def put(x, y, z, cd, reach):
        out.append([*(round(v, 2) for v in world(x, y)), z, cd, reach])
    for x in (-19, 19):
        for y in (-48, -24, 0, 24, 48):
            put(x, y, 12.2, 620, 42)
    for x in (-37.5, 37.5):
        for y in (-32, -16, 0, 16, 32):
            put(x, y, 3.5, 60, 17)
    for s in (-1, 1):
        for x in (-14, 14):
            put(x, s * 54.5, 3.5, 60, 18)
        for x in (-32, 32):  # not over the stairs, whose top is at x = 36..39
            put(x, s * 58, 3.5, 75, 20)
        for x in (-44, 44):
            put(x, s * 62, 3.5, 60, 18)
        for x in (-36, -18, 0, 18, 36):
            put(x, s * 80, 3.5, 65, 19)
    put(0, 41, -5.0, 14, 9)
    return out


def corner(d, sx, sy, u=0.0):
    return next(s for s in SIDES if (s.sx, s.sy) == (sx, sy)).p(u, d)


ROUTES = {  # half width, height, height at the start, points
    'square, main door, foyer, gallery, court': (0.36, 1.8, 0.02, [
        (0, -103), (0, -88), (0, -74.5), (-24, -74), (-24, -54.2), (-9, -53.5), (-9, -48), (-7, -47.2), (-7, -33.2), (-11.6, -33.15), corner(0.65, -1, -1), corner(-3.0, -1, -1),
        (-9.4, -19.0), (-6, -16), (-6, -2)]),
    'up the stairs, side stand': (0.36, 1.8, F, [(-24, -74), (-37.5, -72), (-37.5, -61), (-37.5, -51), (-32.0, -42), (-32.1, -31), (-32.2, -25.2), (-32.6, -25.2), (-41.0, -25.2)]),
    'up the stairs, end stand': (0.36, 1.8, F, [(37.5, 72), (37.5, 61), (37.5, 51), (26, 47.8), (17.4, 47.2), (13, 47.2), (13, 63.2)]),
    'upper ring': (0.36, 1.8, U, [s.p(u, 14.7) for s in SIDES for u in (-s.half(14.7), s.half(14.7))]),
    'gallery': (0.36, 1.8, F, [s.p(u, 15.6) for s in SIDES for u in (-s.half(15.6), s.half(15.6))]),
    'door towards the stadium': (0.36, 1.8, 0.0, [(54, 0), (43, 0), (33.2, 0), (31, 0), (18.3, 0)]),
    'door on the east side': (0.36, 1.8, 0.0, [(-54, 62), (-44.5, 62), (-44.5, 12.5), (-37.5, 12.5), (-36.8, 21), (-33, 21), (-18.2, 21)]),
    'south doors': (0.36, 1.8, 0.0, [(-25, 97), (-25, 84), (-23.5, 74), (-23.5, 54.2), (-9, 53.5), (-9, 48)]),
    'corner portal': (0.36, 1.8, F, [corner(21, 1, -1), corner(12, 1, -1), corner(0.7, 1, -1), corner(-3, 1, -1)]),
    "players' tunnel": (0.36, 1.8, LOW, [(0, 21.5), (0, 43.5)]),
    'round the court': (0.36, 1.8, LOW, [(-13.5, -22), (13.5, -22), (13.5, 22), (-13.5, 22), (-13.5, -22)]),
}


def check_routes(assets):
    """Walks every way of ROUTES through the UCX_ shapes: a floor without holes or high steps, room around."""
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

    def walk(half, tall, z, points):
        for p, q in zip(points, points[1:]):
            n = max(1, int(math.dist(p, q) / 0.1))
            along = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized()
            for i in range(n + 1):
                at = Vector((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, z + 0.45))
                where = tuple(round(v, 2) for v in at)
                hit = tree.ray_cast(at, down, 0.9)[0]
                floor = hit.z if hit else None if abs(at.x) < HX and abs(at.y) < HY else 0.0  # outside: the city's own ground
                if floor is None or abs(floor - z) > 0.25:
                    return 'no floor at {} ({})'.format(where, floor)
                z = floor
                over = tree.ray_cast(Vector((at.x, at.y, z + 0.3)), up, tall - 0.3)[0]
                if over:
                    return 'only {:.2f} m high at {}'.format(over.z - z, where)
                for h in (0.5, 1.0, tall - 0.1):
                    for side in (Vector((-along.y, along.x, 0)), Vector((along.y, -along.x, 0)), along):
                        near = tree.ray_cast(Vector((at.x, at.y, z + h)), side, half)
                        if near[0]:
                            return '{:.2f} m from a wall at {}, height {}'.format(near[3], where, h)
    for name, way in ROUTES.items():
        wrong = walk(*way)
        print('   ' + ('BLOCKED ' + name + ': ' + wrong if wrong else 'way open: ' + name))
        bad += [name] if wrong else []
    return bad


def shell():
    a = Asset(SHELL, 'Landmarks', 120000)
    outside(a)
    foyer(a)
    fence(a)
    return a


def bowl():
    a, seats = Asset(BOWL, 'Landmarks', 90000), []
    lower_ring(a, seats)
    upper_ring(a, seats)
    ceiling(a)
    court(a)
    b = Asset(SEATS, 'Landmarks', 140000, collision=False)
    chairs(b, seats)
    print('   seats:', len(seats))
    return a, b


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))
    at = dict(at=list(C), front=list(FRONT))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][SHELL] = dict(at, hides='Inalpi', replacesLandmarks=['arena'])
    old['landmarks'][BOWL] = dict(at, opening=out(ring(EDGE + 0.3)))
    old['landmarks'][SEATS] = dict(at)
    yard = [(-57.8, FENCE_Y - 1), (50.4, FENCE_Y - 1), (50.4, HY), (-50.4, HY)]
    old['props'][SHELL] = dict(instead=out(yard), lights=lights(), instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Above': ((0, 0, 0), (110, -190, 120), 32),
    'Front': ((0, -80, 6), (48, -150, 1.8), 24),
    'Entrance': ((0, -92, 2.6), (3, -108, 1.7), 22),
    'Facade': ((50, -20, 7), (68, -52, 1.7), 26),
    'Foyer': ((-14, -70, 1.8), (6, -86, 1.8), 20),
    'Side_Foyer': ((38, 30, 1.8), (43.5, -30, 1.8), 22),
    'Stairs': ((37.5, -54, 2.6), (32, -70, 1.7), 22),
    'Gallery': ((0, 20, -3), (-7, -47.6, 1.8), 18),
    'Hall': ((0, 6, -2), (13, -62.8, 13.4), 18),
    'Side_Stand': ((8, 2, -1), (-40.8, -12.6, 10.4), 18),
    'Court': ((0, 6, 0), (8, -29, -5.6), 18),
    'Tunnel': ((0, 32, -5), (3, 16, -5.8), 24),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []  # views to draw; `none`: only the files
    nt.reset()
    a = shell()
    b, c = bowl()
    made = [a, b, c]
    for o in made:
        print('  ', o.name, sum(len(f.verts) - 2 for f in o.bm.faces), 'triangles,', len(o.ucx), 'collision shapes')
    bad = check_routes(made)
    assert not bad or 'draft' in args, bad
    if not args or 'none' in args:  # with a list of views nothing is written but the pictures
        for o in made:
            o.export()
        placement()
    for o in made:
        o.place()
    if not args or 'none' in args:
        nt.save('Pala_Inalpi')
        nt.write_qa('A7_Pala_Inalpi', made)
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 150), ground=False)
    for e, s, z, cd, _r in lights():
        light = bpy.data.lights.new('Lamp', 'POINT')
        light.energy, light.shadow_soft_size = cd * 8, 0.3
        o = bpy.data.objects.new('Lamp', light)
        d = (e - C[0], s - C[1])
        o.location = (d[0] * ALONG[0] + d[1] * ALONG[1], -(d[0] * FRONT[0] + d[1] * FRONT[1]), z - 0.2)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not [v for v in args if v != 'draft'] or name in args:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Pala_Inalpi_{}.jpg'.format(name), (1200, 800), 16)


if __name__ == '__main__':
    main()
