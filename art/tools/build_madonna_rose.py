"""Church of the Madonna delle Rose (ROADMAP-ART.md, box A7): forecourt, upper church, lower church. Run from the repository root:
    blender --background --python art/tools/build_madonna_rose.py      (-- View [View]: only those pictures; -- none: only the files)
    npm run unreal                                                     (afterwards: hides the generated volume, opens the ground)

What is real: read art/refs/Madonna_delle_Rose/STUDY.md (sources and gaps). Outline and eaves from Arpa Piemonte, roof from the aerial
photo, front, nave, presbytery and lower church from photographs that were looked at and never copied, floor 2.80 m above the street.

Invented, because no source gives it: depth of the folds of the side walls, height of the aisles, exact place of pillars, lamps and pews;
ends of the transept and back front (drawn like the main front); the two stairs that join the churches, the sacristy, the
layout of the ramp (the real one exists, its plan was not found); the small chapel right of the entrance, where the statue of the Madonna del
Mercato stands (the statue is real, its place is not known); depth of the lower church. Ceramics of Angelo Biancini,
glass and paintings are simplified shapes on the real subjects, not copies. The bell tower of the project is in no photograph: left out.
No people, no names on plates, never the place of a crime.

Frame: x to the right of who enters, y inwards, z = 0 the street; pivot in the middle of the front.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402 (first: it makes bmesh importable)

import build_pala_inalpi as pala  # noqa: E402
import nt_art as nt  # noqa: E402
import santuario_inside as si  # noqa: E402
from build_santuario import Church as Base  # noqa: E402
from nt_art import Vector  # noqa: E402

SHELL, INSIDE = 'SM_Madonna_Rose', 'SM_Madonna_Rose_Inside'
C, FRONT = (311.65, 1174.2), (0.621, -0.7838)
ALONG = (FRONT[1], -FRONT[0])
F, CR, CEIL = 2.8, -1.4, 2.35  # upper floor, floor and ceiling of the lower church
RIDGE, EAVE, OUT, MID, TR = 26.2, 22.9, 11.1, 35.0, 14.1
Y0, Y1, T0, T1 = 0.0, 65.0, 25.9, 44.3
PRES = F + 0.6
BRICK, CONC, COPPER, DARK, YELLOW = 'M_Brick_Turin', 'M_Concrete_Fair', 'M_Roof_Copper', 'M_Glass_Dark', 'M_Glass_Yellow'
WHITE, BROWN, CREAM, STONE, GREYM = 'M_Marble_White', 'M_Marble_Brown', 'M_Marble_Cream', 'M_Luserna_Stone', 'M_Marble_Cipollino'
WOOD, IRON, PLASTER, GOLD, BULB = 'M_Wood_Bench', 'M_Metal_Grey', 'M_Plaster_White', 'M_Mosaic_Gold', 'M_Light_White'
DECK, STAINED, SILVER, MAROON = 'M_Panel_Dark', 'M_Stained_Glass', 'M_Paint_Silver', 'M_Paint_Maroon'
# facets of the right side wall in plan: [x, y] from, [x, y] to; the left side is its mirror
FACETS = [((8.3, 0.2), (10.7, 8.5)), ((9.2, 8.5), (10.7, 17.1)), ((9.2, 17.1), (10.7, T0)),
          ((10.7, T1), (9.2, 53.0)), ((10.7, 53.0), (8.3, 64.8))]
LAMPS = []


class Church(Base):
    def quad(self, points, mat, uvs=None, both=False, **kw):
        """Two-sided sheets are two sheets 1.5 cm apart: in the same plane they would shade each other black."""
        super().quad(points, mat, uvs=uvs, **kw)
        if both:
            v = [Vector(p) for p in points]
            n = (v[1] - v[0]).cross(v[2] - v[0]).normalized() * -0.015
            super().quad([tuple(p + n) for p in v][::-1], mat, uvs=uvs[::-1] if uvs else None, **kw)
        return self


def world(x, y):
    return C[0] + ALONG[0] * x - FRONT[0] * y, C[1] + ALONG[1] * x - FRONT[1] * y


def under(x, y=0.0):
    """Lower side of the roof."""
    nave = RIDGE - (RIDGE - EAVE) * abs(x) / OUT
    arm = RIDGE - (RIDGE - EAVE) * abs(y - MID) / 9.7 if abs(y - MID) < 9.7 else 0
    return max(nave, arm) - 0.3


def solid(a, x0, x1, y0, y1, z0, z1, mat, hard=True, **kw):
    si.solid(a, x0, x1, min(y0, y1), max(y0, y1), z0, z1, mat, hard, **kw)


def leaf(a, p, q, z0, z1, mat, t=0.36, hard=True):
    """A wall between two points of the plan; z0 and z1 may be pairs (at p, at q)."""
    z0, z1 = (z if isinstance(z, tuple) else (z, z) for z in (z0, z1))
    d = math.dist(p, q)
    nx, ny = -(q[1] - p[1]) / d * t / 2, (q[0] - p[0]) / d * t / 2
    v = [(p[0] + s * nx, p[1] + s * ny, z) for z in (z0[0], z1[0]) for s in (-1, 1)] + \
        [(q[0] + s * nx, q[1] + s * ny, z) for z in (z0[1], z1[1]) for s in (-1, 1)]
    a.on()
    for f in ((0, 2, 6, 4), (5, 7, 3, 1), (2, 3, 7, 6), (4, 5, 1, 0), (1, 3, 2, 0), (4, 6, 7, 5)):
        a.quad([v[i] for i in f], mat, both=False)
    if hard:
        a.collide_hull(v)


def beam(a, p, q, w, h, mat=CONC):
    """A beam whose top edge runs from p to q (3D), w wide, h deep."""
    d = math.dist(p[:2], q[:2]) or 1
    nx, ny = -(q[1] - p[1]) / d * w / 2, (q[0] - p[0]) / d * w / 2
    v = [(e[0] + s * nx, e[1] + s * ny, e[2] - k) for e in (p, q) for k in (h, 0) for s in (-1, 1)]
    a.on()
    for f in ((0, 2, 6, 4), (5, 7, 3, 1), (2, 3, 7, 6), (4, 5, 1, 0), (1, 3, 2, 0), (4, 6, 7, 5)):
        a.quad([v[i] for i in f], mat)


def stairs(a, x0, x1, y0, z0, z1, n, tread, mat, thin=False):
    """n risers from (y0, z0) to z1, along +y (tread > 0) or -y; the collision is a ramp."""
    rise = (z1 - z0) / n
    for i in range(n):
        top, ya = z0 + rise * (i + 1), y0 + tread * i
        solid(a, x0, x1, ya, ya + tread, top - 0.3 if thin else min(z0, z1) - 0.02, top, mat, hard=False)
    ye = y0 + tread * n
    a.collide_hull([(x, y, z) for x in (x0, x1) for y, z in
                    ((y0 - tread, z0), (ye - tread, z1), (ye, z1), (y0 - tread, z0 - 0.3), (ye, z1 - 0.3))])


def x_at(y, facet):
    (xa, ya), (xb, yb) = facet
    return xa + (xb - xa) * (y - ya) / (yb - ya)


# ---------------------------------------------------------------- outside
def gable_end(a, place, half, glass, portal=False, base=F, inner=BRICK):
    """A front in its own frame: brick panel folded in the middle, strips of glass, piers with concrete heads, band under the gable."""
    def top(x):
        return RIDGE - (RIDGE - EAVE) * abs(x) * (8.3 / half) / OUT - 0.3
    in_, out_ = half - 1.4, half - 0.9
    prow = -0.5
    for s in (-1, 1):
        a.on(*place)
        low = base + 4.9 if portal else 0.0
        pts = [(0, low), (s * in_, low), (s * in_, 19.8), (0, 22.0)]
        x_door = 5.1
        if portal:
            pts = [(0, low), (s * x_door, low), (s * x_door, 0), (s * in_, 0), (s * in_, 19.8), (0, 22.0)]
        for dy, turned in ((0, s > 0), (0.36, s < 0)):
            ring = [(x, prow * (1 - abs(x) / in_) + dy, z) for x, z in pts]
            a.quad(ring if turned else ring[::-1], inner if dy else BRICK)
        a.quad([(0, prow, 22.0), (s * in_, 0, 19.8), (s * in_, 0.36, 19.8), (0, prow + 0.36, 22.0)][::s], CONC)
        n = 7  # the band of windows under the roof
        for i in range(n):
            u0, u1 = in_ * i / n, in_ * (i + 1) / n
            z = [22.0 - 2.2 * u / in_ for u in (u0, u1)]
            y = [prow * (1 - u / in_) + 0.18 for u in (u0, u1)]
            a.quad([(s * u0, y[0], z[0]), (s * u1, y[1], z[1]), (s * u1, y[1], top(u1)), (s * u0, y[0], top(u0))], glass, both=True)
            a.box((0.16, 0.4, top(u1) - z[1]), (s * u1, y[1], (top(u1) + z[1]) / 2), CONC)
        a.quad([(s * in_, 0.18, 1.0), (s * out_, 0.18, 1.0), (s * out_, 0.18, 19.8), (s * in_, 0.18, 19.8)], glass, both=True)
        a.quad([(s * in_, 0.18, 19.8), (s * (out_ + 0.1), 0.18, 19.8), (s * (out_ + 0.1), 0.18, top(out_)), (s * in_, 0.18, top(in_))], CONC, both=True)
        for z in (1.0, 4.6, 8.2, 11.8, 15.4, 19.0):
            a.box((0.5, 0.42, 0.16), (s * (in_ + out_) / 2, 0.18, z), CONC)
        a.box((0.9, 0.9, 17.6), (s * (out_ + 0.45), 0.25, 8.8), BRICK)
        h = top(half) - 17.6
        a.prism([(s * out_, 17.6), (s * half, 17.6), (s * (half + 1.0), 17.6 + h), (s * out_, 17.6 + h + 0.2)], 0.9, CONC, axis='y', at=(0, 0.25, 0))
        a.quad([(0, prow - 0.55, RIDGE - 0.35), (s * (half + 1.2), -0.55, top(half + 1.2) - 0.05),
                (s * (half + 1.2), -0.55, top(half + 1.2) + 0.3), (0, prow - 0.55, RIDGE)], CONC, both=True)
        a.quad([(0, prow - 0.55, RIDGE - 0.32), (s * (half + 1.2), -0.55, top(half + 1.2)), (s * (half + 1.2), 0.6, top(half + 1.2)), (0, 0.6, RIDGE - 0.32)], CONC, both=True)
    a.on()


def shell_collision(a):
    """The fronts: the main one has the middle door open."""
    for x0, x1 in ((-8.3, -1.25), (1.25, 8.3)):
        a.collide((x1 - x0, 0.7, 26), ((x0 + x1) / 2, 0.15, 13))
    a.collide((2.5, 0.9, 20), (0, 0.05, F + 3.4 + 10))
    a.collide((16.6, 0.9, 26), (0, Y1, 13))
    for s in (-1, 1):
        a.collide((0.9, T1 - T0, 26), (s * TR, MID, 13))


def portal(a):
    """Three openings in a zigzag frame of white stone; the leaves are wood, the middle ones stand open."""
    a.on()
    zig = [(-5.05, 4.3), (-3.4, 4.85), (-1.7, 4.35), (0, 4.95), (1.7, 4.35), (3.4, 4.85), (5.05, 4.3)]
    for (xa, za), (xb, zb) in zip(zig, zig[1:]):
        a.prism([(xa, F + za - 0.45), (xb, F + zb - 0.45), (xb, F + zb), (xa, F + za)], 1.3, WHITE, axis='y', at=(0, -0.55, 0))
        a.quad([(xa, 0.3, F + za - 0.4), (xb, 0.3, F + zb - 0.4), (xb, 0.3, F + 5.0), (xa, 0.3, F + 5.0)], BRICK, both=True)
    for x in (-4.85, -1.7, 1.7, 4.85):
        solid(a, x - 0.24, x + 0.24, -1.2, 0.3, F, F + 4.35, WHITE, hard=False)
    for s in (-1, 1):  # side leaves, shut
        x0, x1 = s * 1.94, s * 4.61
        a.quad([(x0, -0.1, F), (x1, -0.1, F), (x1, -0.1, F + 4.0), (s * 3.4, -0.1, F + 4.42), (x0, -0.1, F + 4.0)], WOOD, both=True)
        for k in range(1, 9):
            x = x0 + (x1 - x0) * k / 9
            a.box((0.05, 0.05, 3.95), (x, -0.13, F + 1.98), MAROON)
        solid(a, s * 1.25, s * 1.46, -0.1, 0.1, F, F + 4.0, WOOD, hard=False)
        solid(a, s * 1.17, s * 1.25, 0.1, 1.25, F, F + 2.9, MAROON, hard=False)  # open leaf
        a.box((0.02, 0.8, 2.2), (s * 1.16, 0.68, F + 1.6), 'M_Glass_Bronze')
    solid(a, -1.46, 1.46, -0.1, 0.1, F + 2.95, F + 4.45, 'M_Glass_Bronze', hard=False)
    for x in (-0.73, 0, 0.73):
        a.box((0.07, 0.24, 1.5), (x, 0, F + 3.7), MAROON)
    a.box((2.92, 0.26, 0.1), (0, 0, F + 2.98), MAROON)


def facets(a):
    for s in (-1, 1):
        for i, ((xa, ya), (xb, yb)) in enumerate(FACETS):
            gaps = {(-1, 0): [(6.9, 8.2)], (1, 0): [(1.7, 3.0)], (-1, 4): [(56.0, 57.4)]}.get((s, i), [])
            floor = PRES if i > 2 else F
            y = ya
            for g0, g1 in gaps + [(yb, yb)]:
                p, q = (s * x_at(y, FACETS[i]), y), (s * x_at(g0, FACETS[i]), g0)
                leaf(a, p, q, F - 0.3, (under(p[0]), under(q[0])), BRICK)
                if g1 > g0:
                    r = (s * x_at(g1, FACETS[i]), g1)
                    leaf(a, q, r, floor + 2.3, (under(q[0]), under(r[0])), BRICK)
                y = g1
            # the strip of glass where the wall steps back
            if i in (0, 1, 3):
                nxt = FACETS[i + 1][0]
                p, q = sorted((s * xb, s * nxt[0]))
                a.on()
                a.quad([(p, yb, F + 3.4), (q, yb, F + 3.4), (q, yb, under(q)), (p, yb, under(p))], DARK, both=True)
                leaf(a, (p, yb), (q, yb), F - 0.3, F + 3.4, BRICK)
                a.collide((abs(q - p), 0.2, 20), ((p + q) / 2, yb, F + 13))
                for k in range(1, 6):
                    a.box((abs(q - p), 0.24, 0.14), ((p + q) / 2, yb, F + 3.4 + k * 2.7), CONC)
        for y in (T0, T1):  # sides of the transept
            leaf(a, (s * 10.6, y), (s * (TR - 0.4), y), 0.0, under(TR, y), BRICK)
            inw = y + (0.2 if y == T0 else -0.2)
            a.on().quad([(s * 9.0, inw, F), (s * (TR - 0.3), inw, F), (s * (TR - 0.3), inw, under(TR, y)), (s * 9.0, inw, under(TR, y))], CONC, both=True)
        # base of the building; ledge over it
        for y0, y1 in ((0.3, T0), (T1, 64.8)):
            holes = [(5.4, 7.0), (45.6, 47.2)] if s < 0 else []
            y = y0
            for g0, g1 in [h for h in holes if y0 < h[0] < y1] + [(y1, y1)]:
                solid(a, s * 10.7, s * 10.95, y, g0, CR - 0.2, F - 0.3, BRICK)
                if g1 > g0:
                    solid(a, s * 10.7, s * 10.95, g0, g1, CR + 2.3, F - 0.3, BRICK)
                y = g1
            solid(a, s * 8.4, s * 11.1, y0, y1, F - 0.3, F, STONE, hard=False)
        solid(a, s * 10.7, s * 10.95, T0, T1, CR - 0.2, F - 0.3, PLASTER)
        for y in range(28, 44, 4):  # windows of the lower church, inside only under the arms
            a.quad([(s * 10.96, y, 1.0), (s * 10.96, y + 1.6, 1.0), (s * 10.96, y + 1.6, 1.8), (s * 10.96, y, 1.8)], DARK, both=True)
        solid(a, s * (TR - 0.35), s * (TR + 0.1), T0, T1, 0, F, BRICK, hard=False)
        for y in (12, 15, 20, 23, 48.5, 60) if s > 0 else ():
            a.box((0.06, 1.7, 0.95), (10.96, y, 1.35), WHITE).box((0.08, 1.45, 0.7), (10.97, y, 1.35), DARK)


def roof(a):
    a.on()
    e, r, g = EAVE, RIDGE, 9.7
    for s in (-1, 1):
        parts = [[(0, -1.1, r), (s * OUT, -1.1, e), (s * OUT, MID - g, e), (0, MID, r)],
                 [(0, MID, r), (s * OUT, MID + g, e), (s * OUT, 66.1, e), (0, 66.1, r)],
                 [(0, MID, r), (s * OUT, MID - g, e), (s * 15.2, MID - g, e), (s * 15.2, MID, r)],
                 [(0, MID, r), (s * 15.2, MID, r), (s * 15.2, MID + g, e), (s * OUT, MID + g, e)]]
        for p in parts:
            ring = p if s > 0 else p[::-1]
            a.quad(ring, COPPER)
            a.quad([(x, y, z - 0.28) for x, y, z in ring[::-1]], DECK)
        for p, q in (((OUT, -1.1), (OUT, MID - g)), ((OUT, MID + g), (OUT, 66.1)), ((OUT, MID - g), (15.2, MID - g)), ((OUT, MID + g), (15.2, MID + g))):
            a.quad([(s * p[0], p[1], e - 0.45), (s * q[0], q[1], e - 0.45), (s * q[0], q[1], e + 0.03), (s * p[0], p[1], e + 0.03)], CONC, both=True)
        # eaves from the wall to the edge
        for y0, y1 in ((0.6, MID - g), (MID + g, 64.6)):
            a.quad([(s * 9.0, y0, e - 0.44), (s * OUT, y0, e - 0.44), (s * OUT, y1, e - 0.44), (s * 9.0, y1, e - 0.44)], CONC, both=True)
    a.box((0.07, 0.07, 2.6), (0, -0.6, r + 1.3), IRON).box((1.1, 0.06, 0.06), (0, -0.6, r + 2.0), IRON)


def fence(a, x0, x1, y, high=1.9, base=0.35):
    """Wrought iron painted grey-blue on a low wall: bars, two rails, a row of rings."""
    blue = 'M_Paint_Blue'
    solid(a, x0, x1, y - 0.15, y + 0.15, 0, base, STONE, hard=False)
    a.collide((x1 - x0, 0.2, 2.2), ((x0 + x1) / 2, y, 1.1))
    for z in (base + 0.15, high - 0.32, high - 0.08):
        a.box((x1 - x0, 0.04, 0.04), ((x0 + x1) / 2, y, z), blue)
    n = max(2, round((x1 - x0) / 0.14))
    for i in range(n + 1):
        a.cyl(0.011, high - base, (x0 + (x1 - x0) * i / n, y, (high + base) / 2), blue, seg=4, cap=False)
    for i in range(0, n, 2):
        x = x0 + (x1 - x0) * (i + 1) / n
        a.tube([(x + 0.09 * math.cos(t * math.pi / 4), y, high - 0.2 + 0.09 * math.sin(t * math.pi / 4)) for t in range(8)], 0.009, blue, seg=3, closed=True)


def gate(a, x0, x1, y, high=2.0, cross=True):
    blue = 'M_Paint_Blue'
    for x, s in ((x0, -1), (x1, 1)):
        for d in (0, 0.28):
            a.box((0.06, 0.06, high + 0.35), (x + s * (d + 0.05), y, (high + 0.35) / 2), blue)
        for k in range(5):
            a.tube([(x + s * (0.19 + 0.09 * math.cos(t * math.pi / 3)), y, 0.45 + 0.36 * k + 0.13 * math.sin(t * math.pi / 3)) for t in range(6)], 0.012, blue, seg=3, closed=True)
        a.collide((0.4, 0.2, 2.2), (x + s * 0.2, y, 1.1))
        if cross:
            a.box((0.04, 0.04, 0.6), (x + s * 0.19, y, high + 0.65), blue).box((0.32, 0.04, 0.04), (x + s * 0.19, y, high + 0.75), blue)
        w = min(1.6, (x1 - x0) / 2)  # leaf, open inwards
        for z in (0.12, 1.0, high - 0.1):
            a.box((0.04, w, 0.04), (x + s * 0.02, y + w / 2 + 0.05, z), blue)
        for k in range(int(w / 0.15) + 1):
            a.cyl(0.011, high - 0.1, (x + s * 0.02, y + 0.06 + 0.15 * k, high / 2 + 0.05), blue, seg=4, cap=False)


def forecourt(a):
    """Stairs in two flights, the path to the lower church on the left, the ramp on the right, fence and gates."""
    wide = 8.6
    n, tread = 8, 0.3
    y = -10.3
    for z0 in (0.0, 1.4):
        stairs(a, -wide, wide, y, z0, z0 + 1.4, n, tread, STONE)
        y += n * tread
        end = y + 1.5 if z0 == 0 else 0.0
        solid(a, -wide, wide, y, end, 0, z0 + 1.4, STONE)
        y = end
    solid(a, -wide, wide, -0.2, 0.7, F - 0.3, F, STONE)
    for s in (-1, 1):  # stepped side walls, brick with a white coping
        steps = [(-10.6, -8.0, 0.9), (-8.0, -6.2, 2.0), (-6.2, -4.0, 2.4), (-4.0, 0.0, F + 0.9)]
        for y0, y1, z in steps:
            if s > 0 and y1 == 0.0:
                y1 = -1.5  # way to the ramp
            solid(a, s * wide, s * (wide + 0.35), y0, y1, 0, z, BRICK)
            solid(a, s * (wide - 0.06), s * (wide + 0.41), y0, y1, z, z + 0.08, WHITE, hard=False)
    # the ramp: three runs of 10 m
    runs = [(12.75, 14.15, -11.3, -1.4, 0.0, 0.93), (11.15, 12.55, -1.4, -11.3, 0.93, 1.87), (9.55, 10.95, -11.3, -1.4, 1.87, F)]
    for x0, x1, ya, yb, za, zb in runs:
        a.on()
        a.quad([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)][::1 if yb > ya else -1], STONE)
        for x in (x0, x1):
            a.quad([(x, ya, 0), (x, yb, 0), (x, yb, zb), (x, ya, za)], 'M_Plaster_Grey', both=True)
        a.collide_hull([(x, yy, z) for x in (x0, x1) for yy, z in ((ya, -0.1), (ya, za), (yb, -0.1), (yb, zb))])
        for x in (x0 + 0.06, x1 - 0.06):
            a.tube([(x, ya, za + 0.95), (x, yb, zb + 0.95)], 0.025, IRON, seg=6)
            a.tube([(x, ya, za + 0.5), (x, yb, zb + 0.5)], 0.018, IRON, seg=5)
            for k in range(8):
                t = k / 7
                a.cyl(0.02, 0.95, (x, ya + (yb - ya) * t, za + (zb - za) * t + 0.475), IRON, seg=6)
            a.collide_hull([(x + d, yy, z + h) for d in (-0.03, 0.03) for yy, z in ((ya, za), (yb, zb)) for h in (0, 1.0)])
    solid(a, 11.15, 14.15, -1.4, 0.0, 0, 0.93, STONE)
    solid(a, 9.55, 12.55, -12.65, -11.3, 0, 1.87, STONE)
    solid(a, 8.6, 10.95, -1.4, 0.0, 0, F, STONE)
    for x0, x1, y0, y1, z in ((14.1, 14.16, -1.4, 0, 0.93), (11.15, 14.15, -0.06, 0, 0.93), (9.55, 12.55, -12.65, -12.59, 1.87),
                              (9.55, 9.61, -12.65, -11.3, 1.87), (12.5, 12.56, -12.65, -11.3, 1.87), (10.89, 10.95, -1.4, 0, F)):
        solid(a, x0, x1, y0, y1, z + 0.92, z + 0.98, IRON, hard=False)
        solid(a, x0, x1, y0, y1, z, z + 0.05, IRON, hard=False)
        a.collide((x1 - x0, y1 - y0, 1.0), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.5))
    gates = [(-12.6, -11.0), (-1.7, 1.7), (12.7, 14.1)]
    x = -14.2
    for g0, g1 in gates:
        fence(a, x, g0 - 0.4, -12.9)
        gate(a, g0, g1, -12.9, cross=g0 == -1.7)
        x = g1 + 0.4
    for x0, x1, y0, y1 in ((-8.2, -2.4, -12.5, -10.9), (2.4, 8.2, -12.5, -10.9), (-10.2, -9.2, -12.5, -1.0)):  # planters and hedges
        solid(a, x0, x1, y0, y1, 0, 0.45, STONE)
        solid(a, x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, 0.45, 1.15, 'M_Grass_Park', hard=False, bevel=0.12)
    solid(a, -14.2, 14.2, -12.75, 0.1, -0.1, 0.03, 'M_Paving_Blocks', hard=False)
    for x in (-13.95,):
        solid(a, x - 0.12, x + 0.12, -12.8, 0, 0, 1.5, PLASTER)


def lean_to(a, s, out, y0, y1, top):
    """A copper roof that leans on the folded wall of the church: `out` its low edge, `s` the side."""
    for f in FACETS:
        ya, yb = max(y0, f[0][1] if f[0][1] > 1 else -9), min(y1, f[1][1] if f[1][1] < 64 else 99)
        if yb - ya < 0.1:
            continue
        xa, xb = (max(x_at(max(y, f[0][1]), f), 8.3) + 0.1 for y in (ya, min(yb, f[1][1])))
        za, zb = (top + 0.15 * (out - x) for x in (xa, xb))
        ring = [(s * out, ya, top), (s * xa, ya, za), (s * xb, yb, zb), (s * out, yb, top)][::-s]
        a.on().quad(ring, COPPER)
        a.quad([(x, y, z - 0.2) for x, y, z in ring[::-1]], PLASTER)
        a.quad([(s * out, ya, top - 0.2), (s * out, yb, top - 0.2), (s * out, yb, top), (s * out, ya, top)], CONC, both=True)
        for y, x, z in ((ya, xa, za), (yb, xb, zb)):
            if y in (y0, y1):
                a.quad([(s * out, y, top - 0.2), (s * x, y, z - 0.2), (s * x, y, z), (s * out, y, top)], CONC, both=True)


def low_wings(a):
    """The low buildings along the church: stairs on the left, a small chapel on the right of the entrance."""
    top = 5.6
    for y0, y1, door in ((0.0, 23.5, True), (T1 + 0.2, 64.8, False)):
        solid(a, -14.0, -13.75, y0, y1, CR - 0.2, top, BRICK)
        if door:
            solid(a, -13.75, -13.1, y0, y0 + 0.3, 0, top, BRICK)
            solid(a, -11.8, -8.4, y0, y0 + 0.3, 0, top, BRICK)
            solid(a, -13.1, -11.8, y0, y0 + 0.3, 2.2, top, BRICK)
            solid(a, -13.75, -8.4, y0, y0 + 0.3, CR - 0.2, 0, BRICK, hard=False)
            for x in (-13.16, -11.74):
                a.box((0.12, 0.4, 2.25), (x, y0 + 0.12, 1.12), WHITE)
            solid(a, -13.08, -13.0, 0.3, 1.5, 0.02, 2.15, WOOD, hard=False)
        else:
            solid(a, -13.75, -10.7, y0, y0 + 0.3, CR - 0.2, top, BRICK)
        solid(a, -13.75, -10.35 if door else -8.6, y1 - 0.3, y1, CR - 0.2, top + 0.4, BRICK)
        lean_to(a, -1, 14.4, y0 - 0.4, y1 + 0.3, top)
    # left, front: down to the lower church along the outer wall, up to the aisle along the inner one
    solid(a, -13.75, -10.7, 0.0, 2.4, CR, 0.0, GREYM)
    for i in range(8):
        solid(a, -13.75, -12.45, 2.4 + 0.3 * i, 2.7 + 0.3 * i, CR - 0.1, -0.175 * (i + 1), GREYM, hard=False)
    a.collide_hull([(x, y, z) for x in (-13.75, -12.45) for y, z in ((2.4, 0), (4.8, CR), (2.4, CR - 0.2), (4.8, CR - 0.2))])
    solid(a, -13.75, -10.7, 4.8, 9.0, CR - 0.2, CR, GREYM)
    solid(a, -13.75, -10.7, 9.0, 9.2, CR, F, PLASTER)
    stairs(a, -12.35, -10.95, 2.64, 0.0, F, 16, 0.26, GREYM, thin=True)
    solid(a, -13.75, -10.6, 6.76, 23.2, F - 0.25, F, GREYM)
    for y0, y1, za, zb, x in ((2.4, 6.84, 0.0, F, -12.4), (2.4, 4.8, 0.0, CR, -12.42)):
        a.tube([(x, y0, za + 0.95), (x, y1, zb + 0.95)], 0.025, IRON, seg=6)
        a.collide_hull([(x + d, y, z + h) for d in (-0.03, 0.03) for y, z in ((y0, za), (y1, zb)) for h in (0, 1.0)])
        for k in range(8):
            t = k / 7
            a.cyl(0.015, 0.95, (x, y0 + (y1 - y0) * t, za + (zb - za) * t + 0.475), IRON, seg=5)
    solid(a, -13.75, -12.4, 6.84, 6.9, F, F + 1.0, IRON)
    # left, back: from the lower church up to the presbytery
    solid(a, -13.75, -10.7, T1 + 0.5, 48.0, CR - 0.2, CR, GREYM)
    stairs(a, -13.75, -11.0, 48.25, CR, PRES, 28, 0.27, GREYM)
    solid(a, -13.75, -8.6, 55.55, 64.5, PRES - 0.25, PRES, GREYM)
    solid(a, -11.0, -10.95, T1 + 0.5, 55.5, F, PRES + 1.0, PLASTER)
    # right: the small chapel
    solid(a, 8.6, 14.2, 0.1, 0.4, 0, top, BRICK)
    solid(a, 13.95, 14.2, 0.4, 4.2, 0, top, BRICK)
    solid(a, 9.6, 14.2, 4.2, 4.45, 0, top, BRICK)
    solid(a, 8.6, 13.95, 0.4, 4.2, F - 0.25, F, WHITE)
    lean_to(a, 1, 14.6, -0.3, 4.8, top)
    LAMPS.extend([(-12.4, 1.4, 3.6, 25, 8), (-12.4, 14, 5.0, 25, 9), (-12.4, 47, 0.7, 20, 7), (-12.4, 57, 5.2, 25, 8), (12, 2.3, 5.0, 25, 7)])


def build_shell():
    a = Church(SHELL, 'Landmarks', 60000)
    gable_end(a, (0, 0, 0, 0), 8.3, DARK, portal=True)
    gable_end(a, (0, Y1, 0, 180), 8.3, YELLOW)
    for s in (-1, 1):
        gable_end(a, (s * TR, MID, 0, 90 * s), 9.2, DARK, inner=CONC)
    shell_collision(a)
    portal(a)
    facets(a)
    roof(a)
    forecourt(a)
    low_wings(a)
    return a


# ---------------------------------------------------------------- upper church
def structure(a):
    """Concrete inside: walls hanging over the aisles, pillars, beams that cross over the transept, ribs."""
    bays = [(0.8, 8.5), (8.5, 17.1), (17.1, T0), (T1, 53.0), (53.0, 63.6)]
    for s in (-1, 1):
        for i, (y0, y1) in enumerate(bays):
            floor = F if i < 3 else PRES
            ya, yb = (y0, y1 - 0.9) if i < 3 else (y0 + 0.9, y1)
            ym = (ya + yb) / 2
            low, mid = floor + 3.3, floor + 5.0
            pts = [(7.3, ya, low), (8.3, ym, mid), (7.3, yb, low)]
            for (xa, y_a, za), (xb, y_b, zb) in zip(pts, pts[1:]):
                a.on()
                a.quad([(s * xa, y_a, za), (s * xb, y_b, zb), (s * (xb - 0.2), y_b, under(xb)), (s * (xa - 0.2), y_a, under(xa))], CONC, both=True)
                a.quad([(s * xa, y_a, za), (s * xb, y_b, zb), (s * (x_at(y_b, FACETS[i]) - 0.15), y_b, zb + 0.3), (s * (x_at(y_a, FACETS[i]) - 0.15), y_a, za + 0.3)], CONC, both=True)
            for y in (ya, yb):
                w = x_at(y, FACETS[i]) - 0.15
                a.quad([(s * 7.3, y, low), (s * w, y, low + 0.2), (s * w, y, under(w)), (s * 7.1, y, under(7.1))], CONC, both=True)
        for y, z in ((8.05, F), (16.65, F), (T0 - 0.45, F), (T1 + 0.45, PRES), (53.45, PRES)):
            solid(a, s * 6.95, s * 7.75, y - 0.45, y + 0.45, z - 0.5, z + 3.6, CONC)
            a.lathe([(0.0, 0), (0.2, 0.25), (0.21, 0.27)], (s * 6.8, y, z + 2.6), 'M_Metal_Bronze', seg=10)
        # slanted struts at the crossing, stained glass between strut and wall
        for y, d in ((T0, 1), (T1, -1)):
            beam(a, (s * 7.0, y, F + 3.6), (s * 9.6, y + d * 1.4, 21.6), 0.55, 0.9)
            a.quad([(s * 7.4, y + d * 0.2, F + 3.6), (s * 8.9, y + d * 0.2, F + 3.6), (s * 9.5, y + d * 1.1, 19.0)], STAINED,
                   uvs=[(0, 0), (0.5, 0), (0.3, 3)], both=True)
        # beams along the valleys, up to the crossing
        beam(a, (s * 10.6, MID - 9.3, under(10.6)), (0, MID, RIDGE - 0.3), 0.5, 0.95)
        beam(a, (s * 10.6, MID + 9.3, under(10.6)), (0, MID, RIDGE - 0.3), 0.5, 0.95)
        for y in (4.4, 8.5, 12.8, 17.1, 21.5, T0 - 0.2, 48.5, 53.0, 57.3, 61.5):
            beam(a, (s * 9.6, y, under(9.6)), (0, y, RIDGE - 0.3), 0.45, 0.85)
        for x in (11.6, 13.2):
            for d in (-1, 1):
                beam(a, (s * x, MID + d * 9.2, under(x, MID + d * 9.2)), (s * x, MID, RIDGE - 0.3), 0.4, 0.8)
        for k in range(9):  # ribs along the nave, and along the arms; each stops at the valley
            x = 0.6 + k * 1.05
            yv = 9.7 * x / OUT
            for y0, y1 in ((0.5, MID - yv), (MID + yv, 64.4)):
                beam(a, (s * x, y0, under(x)), (s * x, y1, under(x)), 0.14, 0.42)
            dy = 0.6 + k * 1.0
            xv = OUT * dy / 9.7
            for d in (-1, 1):
                z = under(20, MID + d * dy)
                beam(a, (s * xv, MID + d * dy, z), (s * 13.8, MID + d * dy, z), 0.14, 0.42)
    # floors
    solid(a, -10.75, 10.75, 0.3, T1, F - 0.3, F, CREAM)
    for s in (-1, 1):
        solid(a, s * 10.75, s * 13.9, T0, T1, F - 0.3, F, CREAM)
    solid(a, -1.2, 1.2, 1.3, 43.6, F, F + 0.012, BROWN, hard=False)
    solid(a, -10.75, 10.75, T1 + 0.9, 64.7, F - 0.3, PRES, BROWN)
    stairs(a, -10.6, 10.6, T1 - 0.3, F, PRES, 4, 0.36, BROWN)


def presbytery(a):
    solid(a, -4.6, 4.6, 51.0, 58.0, PRES, PRES + 0.16, BROWN)
    solid(a, -3.2, 3.2, 53.0, 57.6, PRES + 0.16, PRES + 0.32, BROWN)
    z = PRES + 0.32
    solid(a, -1.5, 1.5, 54.6, 55.6, z + 0.86, z + 0.98, WHITE)
    for x in (-0.95, 0.95):
        solid(a, x - 0.22, x + 0.22, 54.8, 55.4, z, z + 0.86, WHITE)
    solid(a, -1.5, 1.5, 54.58, 55.62, z + 0.985, z + 0.99, 'M_Paint_White', hard=False)
    for x in (-1.15, 1.15):
        a.cyl(0.03, 0.3, (x, 55.1, z + 1.14), 'M_Paint_White', seg=8)
    # screen of brick, tabernacle, picture, bar with lamps
    solid(a, -5.7, 5.7, 58.6, 59.0, PRES, PRES + 4.1, BRICK)
    solid(a, -5.75, 5.75, 58.55, 59.05, PRES + 4.1, PRES + 4.2, CONC, hard=False)
    solid(a, -1.2, 1.2, 58.35, 58.6, PRES + 1.3, PRES + 2.9, WHITE, hard=False)
    solid(a, -0.95, 0.95, 58.3, 58.36, PRES + 1.5, PRES + 2.7, GOLD, hard=False)
    solid(a, -0.35, 0.35, 58.22, 58.32, PRES + 1.65, PRES + 2.45, 'M_Metal_Bronze', hard=False)
    solid(a, -3.0, 3.0, 57.9, 57.96, PRES + 3.5, PRES + 3.6, 'M_Metal_Bronze', hard=False)
    for x in (-2.7, -0.9, 0.9, 2.7):
        a.box((0.05, 0.7, 0.05), (x, 58.25, PRES + 3.55), 'M_Metal_Bronze')
        a.lathe([(0.02, 0.3), (0.14, 0.0)], (x, 57.93, PRES + 3.2), 'M_Metal_Bronze', seg=10)
        a.lathe([(0.0, 0.0), (0.06, 0.06), (0.0, 0.12)], (x, 57.93, PRES + 3.18), BULB, seg=8)
    # ambo, lectern, seats, font, paschal candle, processional cross, console
    for x in (-5.4, 5.4):
        solid(a, x - 0.45, x + 0.45, 47.4, 48.0, PRES, PRES + 1.1, WHITE if x < 0 else WOOD)
        a.box((0.8, 0.55, 0.05), (x, 47.75, PRES + 1.2), WOOD, rot=(20, 0, 0))
    for s in (-1, 1):
        for k in range(5):
            x = s * 6.6
            y = 49.2 + 0.8 * k
            solid(a, x - 0.28, x + 0.28, y - 0.3, y + 0.3, PRES, PRES + 0.45, CREAM, hard=False)
            solid(a, x + s * 0.2, x + s * 0.28, y - 0.3, y + 0.3, PRES + 0.45, PRES + 0.95, CREAM, hard=False)
        a.collide((0.6, 4.0, 1.0), (s * 6.6, 50.8, PRES + 0.5))
    a.lathe([(0.3, 0), (0.12, 0.1), (0.1, 0.75), (0.42, 0.9), (0.45, 1.0), (0.2, 1.05), (0, 1.35)], (-3.4, 47.6, PRES), 'M_Metal_Bronze', seg=16)
    a.collide((0.7, 0.7, 1.2), (-3.4, 47.6, PRES + 0.6))
    a.cyl(0.07, 1.5, (-4.2, 48.4, PRES + 1.35), 'M_Paint_White', seg=10).cyl(0.16, 0.6, (-4.2, 48.4, PRES + 0.3), MAROON, seg=10)
    a.cyl(0.025, 2.1, (2.4, 53.6, PRES + 1.2), SILVER, seg=8).box((0.5, 0.04, 0.05), (2.4, 53.6, PRES + 2.0), SILVER)
    solid(a, 3.7, 5.1, 49.2, 49.9, PRES, PRES + 1.05, WOOD)
    solid(a, 3.75, 5.05, 48.95, 49.2, PRES + 0.72, PRES + 0.8, 'M_Paint_White', hard=False)
    solid(a, 3.9, 4.9, 48.1, 48.45, PRES, PRES + 0.5, WOOD)


def ceramics(a):
    """After Biancini's subjects: Virgin and Child in a shrine, Saint Dominic, angels, a ring of roses; crucifix over the presbytery."""
    y = Y1 - 0.02
    clay, white, blue, black = 'M_Paint_Maroon', 'M_Plaster_Cream', 'M_Paint_Teal', 'M_Paint_Black'
    zc = F + 9.6
    for x in (-0.62, 0.62):
        a.box((0.14, 0.5, 3.6), (x, y - 0.3, zc), 'M_Metal_Bronze')
    a.prism([(-1.0, 1.8), (1.0, 1.8), (0, 2.4)], 0.8, 'M_Metal_Bronze', axis='y', at=(0, y - 0.4, zc))
    a.box((1.5, 0.5, 0.5), (0, y - 0.3, zc - 1.65), white)
    si.statue(a, 0, y - 0.35, zc - 1.4, 2.7, blue)
    a.lathe([(0.0, -0.2), (0.16, -0.05), (0.13, 0.2), (0.0, 0.32)], (0.28, y - 0.75, zc + 0.35), white, seg=10)
    a.cyl(0.42, 0.05, (0, y - 0.2, zc + 1.15), GOLD, axis='y', seg=18)
    for x, z in ((1.9, zc + 1.6), (2.1, zc + 0.7)):  # doves
        a.prism([(-0.5, 0), (-0.1, 0.15), (0.0, 0.5), (0.15, 0.15), (0.5, 0.05), (0.1, -0.12)], 0.12, white, axis='y', at=(x, y - 0.12, z))
    a.prism([(0.9, 0.9), (1.5, 0.7), (2.3, -0.6), (2.6, -1.5), (2.3, -1.6), (1.7, -0.6), (1.0, 0.4)], 0.2, blue, axis='y', at=(0, y - 0.15, zc - 0.4))
    a.lathe([(0, 0), (0.17, 0.12), (0.17, 0.3), (0, 0.42)], (1.2, y - 0.2, zc + 0.4), white, seg=10)
    a.prism([(-1.3, 0.3), (-1.7, 0.7), (-2.3, 0.4), (-2.9, -0.5), (-3.0, -1.2), (-1.9, -1.0), (-1.6, -0.3)], 0.2, black, axis='y', at=(0, y - 0.15, zc - 0.4))
    a.prism([(-1.5, 0.2), (-1.9, 0.4), (-2.4, -0.2), (-2.6, -0.9), (-1.95, -0.85), (-1.7, -0.3)], 0.26, white, axis='y', at=(0, y - 0.18, zc - 0.4))
    a.lathe([(0, 0), (0.18, 0.12), (0.18, 0.32), (0, 0.45)], (-1.55, y - 0.2, zc + 0.1), white, seg=10)
    for k in range(14):
        t = k * math.pi / 7
        a.lathe([(0, 0), (0.13, 0.06), (0, 0.24)], (0.6 * math.cos(t), y - 0.12, zc - 2.75 + 0.6 * math.sin(t) - 0.12), clay if k % 2 else blue, seg=8)
    a.cyl(0.4, 0.08, (0, y - 0.08, zc - 2.75), white, axis='y', seg=16)
    # crucifix, hung from the beams
    cy, cz = 47.5, 16.6
    a.box((0.55, 0.12, 3.6), (0, cy, cz), WOOD).box((2.3, 0.12, 0.55), (0, cy, cz + 0.7), WOOD)
    a.lathe([(0.05, -1.4), (0.13, -0.6), (0.17, -0.1), (0.15, 0.2), (0.22, 0.6), (0.06, 0.75)], (0, cy - 0.17, cz), white, seg=10)
    a.lathe([(0, 0), (0.13, 0.1), (0.12, 0.26), (0, 0.36)], (0, cy - 0.24, cz + 0.76), white, seg=10)
    for s in (-1, 1):
        a.tube([(s * 0.17, cy - 0.17, cz + 0.55), (s * 0.95, cy - 0.12, cz + 0.82)], 0.055, white, seg=7)
        a.cyl(0.012, 8.0, (s * 0.7, cy, cz + 5.0), IRON, seg=4)
    # pipes on the right of the screen
    for k in range(27):
        x = 2.5 + 0.115 * k
        h = 1.5 + 0.75 * max(1 - abs(k - 8) / 7, 1 - abs(k - 19) / 6, 0)
        a.cyl(0.048, h, (x, 58.8, PRES + 4.35 + h / 2), SILVER, seg=8)
    solid(a, 2.4, 5.6, 58.62, 59.0, PRES + 4.2, PRES + 4.35, WOOD, hard=False)


def pew(a, x0, x1, y, z):
    solid(a, x0, x1, y, y + 0.38, z + 0.42, z + 0.46, WOOD, hard=False)
    a.box((x1 - x0, 0.03, 0.5), ((x0 + x1) / 2, y - 0.04, z + 0.72), WOOD)
    a.box((x1 - x0, 0.2, 0.03), ((x0 + x1) / 2, y - 0.12, z + 0.95), WOOD)
    a.box((x1 - x0, 0.14, 0.04), ((x0 + x1) / 2, y - 0.32, z + 0.2), WOOD)
    for x in (x0 + 0.03, (x0 + x1) / 2, x1 - 0.03):
        a.box((0.05, 0.42, 0.9), (x, y + 0.08, z + 0.45), WOOD)
    a.collide((x1 - x0, 0.6, 0.95), ((x0 + x1) / 2, y + 0.05, z + 0.48))


def upper(a):
    structure(a)
    presbytery(a)
    ceramics(a)
    for k in range(33):
        y = 6.0 + 1.1 * k
        if 24.6 < y < 27.0:
            continue  # the way across, at the transept
        for s in (-1, 1):
            pew(a, *sorted((s * 1.35, s * 6.2)), y, F)
    for s in (-1, 1):  # confessionals and wooden doors in the aisles, holy water, statues in the arms
        for y in (12.2, 20.6):
            solid(a, s * 9.2, s * 9.55, y - 1.2, y + 1.2, F, F + 2.3, MAROON)
            for d in (-0.75, 0.75):
                solid(a, s * 9.12, s * 9.2, y + d - 0.32, y + d + 0.32, F + 0.1, F + 2.0, 'M_Cloth_Wine', hard=False)
        a.lathe([(0.2, 0), (0.09, 0.1), (0.09, 0.75), (0.3, 0.9), (0.31, 1.0), (0.2, 0.95)], (s * 2.4, 2.6, F), WHITE, seg=14)
        a.collide((0.5, 0.5, 1.0), (s * 2.4, 2.6, F + 0.5))
        solid(a, s * 13.0, s * 13.7, MID - 1.6, MID + 1.6, F, F + 1.0, WHITE)
        solid(a, s * 13.35, s * 13.62, MID - 1.2, MID + 1.2, F + 1.0, F + 4.4, BRICK, hard=False)
        si.statue(a, s * 13.1, MID, F + 1.0, 1.9, 'M_Plaster_Cream', 90 * -s)
        LAMPS.extend([(s * 6.4, y, F + 3.4, 45, 12) for y in (8.0, 16.6)] + [(s * 6.4, 25.4, F + 3.6, 60, 14), (s * 6.4, T1 + 0.5, F + 4.2, 60, 14)])
        LAMPS.extend([(s * 9.0, y, F + 2.9, 14, 6) for y in (5.0, 21.0)] + [(s * 11.5, MID, F + 6.5, 45, 13)])
    # the statue that stood at the general market
    solid(a, 12.6, 13.6, 1.7, 2.9, F, F + 1.0, WHITE)
    si.statue(a, 13.1, 2.3, F + 1.0, 1.6, 'M_Plaster_Cream', -90)
    LAMPS.extend([(0, 57.2, PRES + 3.0, 40, 9), (0, 50.0, F + 9.0, 110, 20), (0, 12, 15.0, 120, 24), (0, 30, 15.0, 140, 26), (0, 62.5, F + 6.5, 35, 10)])


# ---------------------------------------------------------------- lower church
def lower(a):
    """Three naves with grey pillars and beams; end wall with the aedicule; sacristy behind it."""
    x1, y0, y1, ya = 10.7, 1.0, 64.0, 59.0
    solid(a, -x1, x1, y0 - 0.5, y1 + 0.5, CR - 0.3, CR, GREYM)
    solid(a, -x1, x1, y0 - 0.25, y0, CR, F - 0.3, PLASTER)
    solid(a, -x1, x1, y1, y1 + 0.25, CR, F - 0.3, PLASTER)
    a.on().quad([(-x1, y0, CEIL), (x1, y0, CEIL), (x1, y1, CEIL), (-x1, y1, CEIL)][::-1], PLASTER)
    for s in (-1, 1):  # white skin on the outer walls, with the doors on the left
        holes = [(5.4, 7.0), (45.6, 47.2)] if s < 0 else []
        y = y0
        for g0, g1 in holes + [(y1, y1)]:
            a.quad([(s * 10.68, y, CR), (s * 10.68, g0, CR), (s * 10.68, g0, CEIL), (s * 10.68, y, CEIL)], PLASTER, both=True)
            a.quad([(s * 10.66, y, CR), (s * 10.66, g0, CR), (s * 10.66, g0, CR + 1.1), (s * 10.66, y, CR + 1.1)], GREYM, both=True)
            if g1 > g0:
                a.quad([(s * 10.68, g0, CR + 2.3), (s * 10.68, g1, CR + 2.3), (s * 10.68, g1, CEIL), (s * 10.68, g0, CEIL)], PLASTER, both=True)
            y = g1
    for k in range(10):
        y = 5.0 + 5.8 * k
        for s in (-1, 1):
            if y < ya:
                solid(a, s * 4.05, s * 4.65, y - 0.3, y + 0.3, CR, CEIL, 'M_Plaster_Grey')
        solid(a, -x1, x1, y - 0.2, y + 0.2, CEIL - 0.42, CEIL, 'M_Plaster_Grey', hard=False)
        LAMPS.append((0, y + 2.9, CEIL - 0.35, 16, 8))
        a.cyl(0.14, 0.06, (0, y + 2.9, CEIL - 0.03), BULB, seg=12)
        for s in (-1, 1) if k % 2 else ():
            a.cyl(0.012, 1.1, (s * 7.5, y + 2.9, CEIL - 0.55), 'M_Metal_Black', seg=5)
            a.lathe([(0, 0), (0.17, 0.12), (0.17, 0.22), (0, 0.34)], (s * 7.5, y + 2.9, CEIL - 1.42), BULB, seg=12)
            LAMPS.append((s * 7.5, y + 2.9, CEIL - 1.5, 14, 8))
    for s in (-1, 1):
        solid(a, s * 4.1, s * 4.6, y0, ya, CEIL - 0.36, CEIL, 'M_Plaster_Grey', hard=False)
    # end wall, with a door on the right to the sacristy
    solid(a, -x1, 7.4, ya, ya + 0.25, CR, CEIL, PLASTER)
    solid(a, 8.8, x1, ya, ya + 0.25, CR, CEIL, PLASTER)
    solid(a, 7.4, 8.8, ya, ya + 0.25, CR + 2.2, CEIL, PLASTER)
    solid(a, 8.8, 8.88, ya + 0.25, ya + 1.5, CR, CR + 2.15, WOOD, hard=False)
    z = CR + 0.3
    solid(a, -4.0, 4.0, 53.6, ya, CR, CR + 0.15, GREYM)
    solid(a, -4.0, 4.0, 54.0, ya, CR + 0.15, z, GREYM)
    solid(a, -3.9, 3.9, ya - 0.12, ya, z, z + 1.15, WHITE, hard=False)
    for k in range(8):
        x = -3.4 + k * 0.97
        solid(a, x - 0.3, x + 0.3, ya - 0.14, ya - 0.1, z + 0.2, z + 0.95, 'M_Paint_Black', hard=False)
        solid(a, x - 0.24, x + 0.24, ya - 0.16, ya - 0.1, z + 0.26, z + 0.89, WHITE, hard=False)
    # aedicule with the icon, over the old altar
    solid(a, -1.5, 1.5, ya - 0.9, ya - 0.12, z, z + 0.95, WHITE)
    for s in (-1, 1):
        solid(a, s * 0.5, s * 0.78, ya - 0.4, ya - 0.05, z + 0.95, z + 2.6, 'M_Paint_Black', hard=False)
        solid(a, s * 0.46, s * 0.82, ya - 0.44, ya - 0.05, z + 2.5, z + 2.62, WHITE, hard=False)
        si.face(a, (s * 2.45, ya - 0.05), (0, -1), 0.9, z + 1.35, z + 2.65, 'M_Church_Paintings', (0.505, 0.505, 0.745, 0.995) if s < 0 else (0.755, 0.505, 0.995, 0.995))
        for x in (1.9, 3.0):
            a.lathe([(0, 0), (0.08, 0.05), (0.08, 0.14), (0, 0.2)], (s * x, ya - 0.2, z + 1.2), BULB, seg=8)
        LAMPS.append((s * 2.4, ya - 0.7, z + 1.5, 9, 5))
        # dark screens and statues at the sides
        solid(a, s * 4.05, s * 4.25, 55.2, ya, CR, CR + 1.9, MAROON)
        solid(a, s * 6.2, s * 7.0, ya - 0.9, ya - 0.1, CR, CR + 0.9, WHITE)
        si.statue(a, s * 6.6, ya - 0.5, CR + 0.9, 1.5, 'M_Plaster_Cream' if s < 0 else 'M_Paint_Red')
    a.on().prism([(-0.95, 2.62), (0.95, 2.62), (0, 3.1)], 0.42, WHITE, axis='y', at=(0, ya - 0.24, z))
    solid(a, -0.5, 0.5, ya - 0.2, ya - 0.05, z + 0.95, z + 2.62, GREYM, hard=False)
    si.face(a, (0, ya - 0.22), (0, -1), 0.66, z + 1.5, z + 2.4, 'M_Church_Paintings', (0.505, 0.505, 0.745, 0.995))
    solid(a, -0.25, 0.25, ya - 0.35, ya - 0.18, z + 0.97, z + 1.42, GOLD, hard=False)
    solid(a, -1.1, 1.1, 55.4, 56.1, z + 0.85, z + 0.95, WHITE)
    for x in (-0.75, 0.75):
        solid(a, x - 0.12, x + 0.12, 55.5, 56.0, z, z + 0.85, WHITE)
    for x in (1.5, 2.2, 2.9):
        solid(a, x - 0.26, x + 0.26, 57.2, 57.7, z, z + 0.45, 'M_Paint_Red', hard=False)
        solid(a, x - 0.26, x + 0.26, 57.66, 57.72, z + 0.45, z + 1.0, 'M_Paint_Red', hard=False)
    a.cyl(0.03, 1.7, (-1.9, 55.6, z + 0.85), WOOD, seg=8).box((0.5, 0.05, 0.06), (-1.9, 55.6, z + 1.4), WOOD)
    for k in range(38):
        y = 8.2 + 1.08 * k
        if 44.6 < y < 48.0:
            continue
        for s in (-1, 1):
            pew(a, *sorted((s * 0.95, s * 3.7)), y, CR)
    # sacristy: cupboards, table
    solid(a, -10.4, 6.5, y1 - 0.6, y1, CR, CR + 2.2, MAROON)
    for k in range(17):
        a.box((0.02, 0.03, 2.0), (-10.0 + k, y1 - 0.61, CR + 1.1), WOOD)
    solid(a, -4.0, -1.6, 61.0, 61.9, CR + 0.72, CR + 0.78, WOOD)
    for x in (-3.9, -1.7):
        solid(a, x - 0.04, x + 0.04, 61.1, 61.8, CR, CR + 0.72, WOOD, hard=False)
    LAMPS.append((0, 61.4, CEIL - 0.3, 22, 9))
    LAMPS.append((8, 61.4, CEIL - 0.3, 14, 7))


def build_inside():
    a = Church(INSIDE, 'Landmarks', 90000)
    upper(a)
    lower(a)
    return a


# ---------------------------------------------------------------- checks, files, pictures
def ways():
    r, tall = 0.3, 1.8
    return {
        'stairs, middle door, nave, presbytery': (r, tall, 0.0, [(0, -14), (0, 4.4), (0, 43), (0, 50), (-4.9, 50.5), (-4.9, 57), (-7.4, 59.8), (0, 61.5), (7.4, 59.8), (4.9, 57)]),
        'ramp': (r, tall, 0.0, [(13.4, -14), (13.4, -0.7), (11.85, -0.7), (11.85, -12), (10.25, -12), (10.25, -0.7), (0, -0.7), (0, 4)]),
        'right aisle, small chapel': (r, tall, F, [(0, 4.4), (6.6, 4.4), (8.0, 2.35), (12, 2.35), (8.0, 2.35), (8.3, 6), (8.4, 25), (9, 30), (12.2, 30), (12.2, 41)]),
        'left aisle': (r, tall, F, [(0, 4.4), (-6.6, 4.4), (-8.3, 6), (-8.4, 25), (-9, 30), (-12.2, 30), (-12.2, 41)]),
        'path, side door, lower church, sacristy': (r, tall, 0.0, [(-11.8, -14), (-12.45, -2), (-12.45, 1.4), (-13.1, 1.8), (-13.1, 6.2), (-9, 6.2), (-7.4, 7), (0, 7), (0, 52.4), (5.5, 52.4), (8.1, 57), (8.1, 61.4), (4, 61.4), (4, 62.6), (-5, 62.6)]),
        'side aisles of the lower church': (r, tall, CR, [(7.4, 7), (7.4, 52), (0, 52.8), (-7.4, 52), (-7.4, 7)]),
        'altar of the lower church': (r, tall, CR, [(0, 52), (0, 54.8), (-1.5, 54.8), (-2.6, 55.6), (-2.6, 57.2), (0, 57.2)]),
        'inner stairs, front': (r, tall, 0.0, [(-12.45, 1.4), (-11.65, 1.7), (-11.65, 7.4), (-9.0, 7.5), (-8.3, 9.5)]),
        'left low building, far end': (r, tall, F, [(-11.65, 7.6), (-12, 22.5)]),
        'inner stairs, back': (r, tall, CR, [(-7.4, 46.4), (-12.4, 46.4), (-12.4, 56.7), (-8.4, 56.7), (-7.4, 59.6)]),
    }


def placement():
    places = nt.ART / 'placements.json'
    old = json.loads(places.read_text(encoding='utf-8'))

    def out(points):
        return [[round(v, 2) for v in world(*p)] for p in points]
    old['landmarks'][SHELL] = dict(at=list(C), front=list(FRONT), hides='Madonna_Rose', replaces=out([(0, 33)])[0],
                                   opening=out([(-13.9, 0.2), (10.9, 0.2), (10.9, 64.7), (-13.9, 64.7)]))
    old['landmarks'][INSIDE] = dict(at=list(C), front=list(FRONT))
    lights = [[*(round(v, 2) for v in world(x, y)), round(z, 2), cd, reach] for x, y, z, cd, reach in LAMPS]
    old['props'][SHELL] = dict(instead=out([(-15.5, -13.2), (15.5, -13.2), (15.5, 67), (-15.5, 67)]), lights=lights, instances={})
    places.write_text(json.dumps(old, indent=2) + '\n', encoding='utf-8')


VIEWS = {  # target, eye, lens
    'Front': ((0, 0, 11), (-3, -38, 1.8), 24),
    'Corner': ((4, 14, 10), (34, -26, 1.8), 22),
    'Above': ((0, 32, 8), (62, -44, 62), 32),
    'Nave': ((0, 50, 9.5), (0, 3.5, 4.6), 17),
    'Presbytery': ((0, 62, 8.5), (3, 41, 4.6), 20),
    'Crossing': ((0, 36, 24), (0, 22, 4.6), 15),
    'Entrance': ((0, 0, 9), (0, 40, 4.6), 18),
    'Lower': ((0, 58, 0.6), (0, 36, 0.3), 20),
    'Lower_Door': ((-10, 6, 0), (6, 14, 0.4), 18),
}


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    nt.reset()
    models = [build_shell(), build_inside()]
    for a in models:
        print('  ', a.name, sum(len(f.verts) - 2 for f in a.bm.faces), 'triangles,', len(a.ucx), 'collision shapes')
    print('  ', len(LAMPS), 'lamps')
    pala.ROUTES, pala.HX, pala.HY = ways(), 1e3, 1e3
    # outside the model the ground of the city is at 0: a floor for the check, open where the ground is open
    ground = Church('Ground_Check', 'Landmarks', 1)
    ground.collide((60, 20, 0.2), (0, -9.9, -0.1))
    bad = pala.check_routes(models + [ground])
    assert not bad or 'draft' in args, bad
    wanted, draft = [v for v in args if v not in ('draft', 'none')], 'draft' in args
    write = not draft and not wanted
    if write:
        for a in models:
            a.export()
        placement()
        nt.write_qa('A7_Madonna_Rose', models)
    for a in models:
        a.place()
    if write:
        nt.save('Madonna_Rose')
    if 'none' in args:
        return
    nt.studio((0, 0, 0), (0, -40, 5), 30, sun=(48, 0, 35), ground=False)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, -200.0, -0.03))
    for x, y, z, cd, _r in LAMPS:
        lit = bpy.data.lights.new('Lamp', 'POINT')
        lit.energy, lit.shadow_soft_size = cd * 6, 0.3
        o = bpy.data.objects.new('Lamp', lit)
        o.location = (x, y, z)
        bpy.context.scene.collection.objects.link(o)
    for name, (target, eye, lens) in VIEWS.items():
        if not wanted or name in wanted:
            nt.camera(target, eye, lens)
            nt.render(nt.ART / 'renders' / 'A7_Madonna_Rose_{}.jpg'.format(name), (720, 480) if draft else (1200, 800), 8 if draft else 16)


if __name__ == '__main__':
    main()
